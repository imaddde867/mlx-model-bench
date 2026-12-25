import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from experimental.industrial import agent, study, mac, __main__ as cli
from experimental.industrial.cases import cases


class Industrial(unittest.TestCase):
    def test_schedule(self):
        self.assertEqual(study.controls(), 99)
        rows = list(study.schedule(False))
        self.assertEqual(len(rows), 504)
        self.assertEqual(len(list(study.schedule(True))), 30)
        for model in study.MODELS:
            for family, half in (("count", 9), ("identity", 9), ("telemetry", 9), ("abstain", 9), ("long", 6)):
                selected = [r for r in rows if r["model"] == model and r["family"] == family]
                triples = [[r["arm"] for r in group] for _, group in groupby(
                    selected, key=lambda r: (r["repeat"], r["case"]))]
                self.assertEqual(sum(a.index("raw") < a.index("repaired") for a in triples), half)
                for case in {r["case"] for r in selected}:
                    seq = [r["arm"] for r in selected if r["case"] == case]
                    for i in range(3):
                        self.assertEqual(set(seq[i::3]), set(agent.ARMS))

    def test_wrong_sensor_and_termination(self):
        c = next(c for c in cases() if c.family == "telemetry")
        actions = list(agent.scripted(c, "raw"))
        actions[2]["sensor"] = next(s for a in c.assets for s in a["sensors"]
                                    if a["asset"] == c.gold["asset"] and s != c.gold["sensor"])
        events = []
        with TemporaryDirectory() as work:
            status = agent.run(c, "raw", lambda _: agent.reply("raw", actions.pop(0)),
                               Path(work), events)
        score = agent.grade(c, "raw", events, status)
        self.assertTrue(score["strict"])
        self.assertFalse(score["verified"])
        for bad in (events[:-1], events + events[-1:]):
            with self.assertRaises(ValueError):
                agent.grade(c, "raw", bad, status)
        events[2]["result"]["sensor"] = c.gold["sensor"]
        with self.assertRaises(ValueError):
            agent.grade(c, "raw", events, status)

    def test_long_history_paging(self):
        c = next(c for c in cases(True) if c.family == "long")
        names = {a: [t["function"]["name"] for t in agent.tools(c, a)] for a in ("raw", "repaired")}
        self.assertEqual(names["raw"], ["orders", "assets", "history", "finish"])
        self.assertEqual(names["repaired"], ["orders", "assets", "history", "inspect", "finish"])
        self.assertIsNone(agent.tools(c, "direct"))
        oracle = list(agent.scripted(c, "raw"))
        pages = [a for a in oracle if a["tool"] == "history"]
        self.assertEqual(len(pages), 3)
        target = {k: pages[0][k] for k in ("site", "asset", "sensor")}

        def grade(actions, arm="raw"):
            actions, events = iter(actions), []
            with TemporaryDirectory() as work:
                status = agent.run(c, arm, lambda _: agent.reply(arm, next(actions)), Path(work), events)
            return agent.grade(c, arm, events, status), events

        full, events = grade(oracle)
        self.assertTrue(full["verified"])
        self.assertEqual([len(e["result"]["observations"]) for e in events[2:5]], [1000, 1000, 402])
        self.assertTrue(grade(oracle, "repaired")[0]["verified"])
        self.assertTrue(grade([*oracle[:2], *pages[::-1], oracle[-1]])[0]["verified"])
        other = next(s for a in c.assets for s in a["sensors"]
                     if a["asset"] == target["asset"] and s != target["sensor"])
        wrong = [dict(a, sensor=other) if a["tool"] == "history" else a for a in oracle]
        self.assertFalse(grade(wrong)[0]["verified"])
        # Page 2 of the wrong sensor must not complete pages 1 and 3 of the right one.
        mixed = [dict(a, sensor=other) if a == pages[1] else a for a in oracle]
        for incomplete in (mixed, [a for a in oracle if a != pages[1]]):
            result, _ = grade(incomplete)
            self.assertEqual((result["strict"], result["verified"], result["missing"]),
                             (True, False, ["inspection"]))
        for bad in (dict(tool="history", **target, cursor="x"), dict(tool="history", **target, cursor="7"),
                    dict(tool="history", **target, cursor="9000"), dict(tool="inspect", **target),
                    dict(tool="inspect_order", work_order=c.work_order)):
            self.assertIn("error", agent.dispatch(c, "raw", bad, None))
        short = next(c for c in cases(True) if c.family == "telemetry")
        self.assertIn("error", agent.dispatch(short, "raw", dict(
            tool="history", **agent.resolve(short, short.work_order)), None))

    def test_untrusted_output(self):
        for text in ('{"tool":"finish","tool":"orders"}', 'not 2', '1e500', 'NaN'):
            self.assertIsNone(agent.parse(text))
        c = next(c for c in cases() if c.family == "count")
        wrong = [agent.reply("raw", dict(tool="finish", count=f"{c.gold} orders"))]
        self.assertFalse(agent.grade(c, "raw", wrong, "finished")["strict"])
        self.assertFalse(agent.grade(c, "raw",
                         [{"text": "?", "tool_calls": [], "result": {"error": "no valid tool call"}}] * 8, "limit")["verified"])

    def test_completion_keeps_truncated_reasoning(self):
        message = dict(role="assistant", content=None, reasoning="still thinking")
        payload = dict(choices=[dict(message=message, finish_reason="length")],
                       usage=dict(prompt_tokens=5, completion_tokens=agent.MAX_TOKENS))
        for expected in ("still thinking", ""):
            with patch.object(mac.urllib.request, "urlopen",
                              return_value=io.BytesIO(json.dumps(payload).encode())):
                event = mac.completion([dict(role="user", content="q")], {}, agent.MAX_TOKENS)
            self.assertEqual((event["text"], event["reasoning"], event["finish_reason"]),
                             ("", expected, "length"))
            self.assertEqual(event["tool_calls"], message.get("tool_calls", []))
            message.pop("reasoning", None)
            message["tool_calls"] = [dict(type="function", function=dict(name="orders", arguments="{}"))]

    def test_smoke_gate(self):
        host = dict(checkpoints={m: dict(template={}, tag=t) for m, t in study.MODELS.items()},
                    versions={"engine": "test"})
        for status, allowed in (("timeout", True), ("infrastructure", False), ("interrupted", False)):
            with self.subTest(status=status), TemporaryDirectory() as tmp:
                root = Path(tmp)
                manifest = dict(**host, condition="clean", design=study.design(True))
                fixtures = {c.id: c for c in cases(smoke=True)}
                (root / "smoke").mkdir()
                cli.save(root / "smoke/manifest.json", manifest)
                cli.save(root / "smoke/fixtures.json", [cli.asdict(c) for c in fixtures.values()])
                for i, spec in enumerate(study.schedule(True)):
                    row = dict(**spec, manifest=study.digest(manifest), versions=host["versions"],
                               checkpoint=host["checkpoints"][spec["model"]], events=[],
                               status=status, elapsed_s=300.0)
                    row.update(study.score(fixtures[spec["case"]], spec["arm"], status, []))
                    slot = root / f"smoke/{i:04d}"
                    slot.mkdir()
                    cli.save(slot / "result.json", row)
                    cli.save(slot / "seal.json", study.digest(row))
                if allowed:
                    cli.batch(root, False, "clean", host, 0)
                    self.assertTrue((root / "study/manifest.json").exists())
                else:
                    with self.assertRaisesRegex(ValueError, "incomplete smoke"):
                        cli.batch(root, False, "clean", host, 0)

    def test_native_calls(self):
        c = next(c for c in cases() if c.family == "count")
        call = agent.reply("raw", dict(tool="orders"))
        def broken(arguments):
            bad = agent.reply("raw", dict(tool="orders"))
            bad["tool_calls"][0]["function"]["arguments"] = arguments
            return bad
        for bad in (dict(text='{"tool":"orders"}', tool_calls=[]), broken("{"), broken("[]"),
                    broken('{"tool":"finish"}')):
            messages = []
            status, result = agent.step(c, "raw", bad, None)
            self.assertEqual((status, result), ("continue", {"error": "no valid tool call"}))
            agent.append_result(messages, dict(bad, result=result))
            self.assertNotIn("tool_calls", messages[0])
        twice = dict(call, tool_calls=call["tool_calls"] + agent.reply(
            "raw", dict(tool="finish", count=9))["tool_calls"])
        status, result = agent.step(c, "raw", twice, None)
        self.assertEqual((status, list(result)), ("continue", ["orders"]))
        messages = []
        agent.append_result(messages, dict(twice, result=result))
        self.assertEqual([len(messages[0]["tool_calls"]), messages[1]["role"]], [1, "tool"])
        def submit(case, **fields):
            return agent.step(case, "repaired", agent.reply("repaired", dict(fields, tool="finish")), None)
        for count in (c.gold, str(c.gold)):
            self.assertEqual(submit(c, count=count), ("finished", c.gold))
        self.assertEqual(submit(c, count="two"), ("finished", "two"))
        self.assertIs(submit(c, count=True)[1], True)
        for fields in ({}, dict(answer="2"), dict(count=2, note="x"), dict(count="")):
            self.assertEqual(submit(c, **fields), ("continue", {"error": "invalid finish fields"}))
        t = next(c for c in cases() if c.family == "telemetry")
        loose = dict(t.gold, work_order=int(t.work_order), observations=str(t.gold["observations"]), abstain="")
        self.assertEqual(submit(t, **loose), ("finished", t.gold))
        self.assertEqual(submit(t, abstain="asset", asset="")[1], {"abstain": "asset"})
        fields = agent.tools(t, "raw")[-1]["function"]["parameters"]["properties"]
        self.assertEqual({k for k, v in fields.items() if v["type"] == "integer"}, {"observations", "n_anomalies"})
        self.assertIn("abstain", fields)

    def test_shortcut_evidence_and_target(self):
        c = next(c for c in cases() if c.family == "telemetry")
        def grade(*actions):
            actions, events = iter(actions), []
            with TemporaryDirectory() as work:
                status = agent.run(c, "repaired", lambda _: agent.reply("repaired", next(actions)), Path(work), events)
            return agent.grade(c, "repaired", events, status)
        done = dict(c.gold, tool="finish")
        full = grade(dict(tool="inspect_order", work_order=c.work_order), done)
        self.assertEqual((full["verified"], full["target"]), (True, True))
        peer = next(o["work_order"] for o in c.orders if o["work_order"] != c.work_order)
        other = grade(dict(tool="inspect_order", work_order=peer), done)
        self.assertEqual((other["strict"], other["verified"]), (True, False))
        near = grade(dict(tool="inspect_order", work_order=c.work_order), dict(done, n_anomalies=99))
        self.assertEqual((near["strict"], near["verified"], near["target"]), (False, False, True))
        self.assertFalse(grade(dict(done, asset="Pump 6"))["target"])
        count = next(c for c in cases() if c.family == "count")
        self.assertIsNone(agent.target(count, count.gold))

    def test_batch(self):
        host = dict(checkpoints={m: dict(template={}, tag=t) for m, t in study.MODELS.items()},
                    versions={"engine": "test"})
        def fake(spec, case, manifest, directory):
            actions = agent.scripted(case, spec["arm"])
            def completion(messages, template, tokens, tools=None):
                body = study.body(messages, template, tokens, "mock", tools)
                event = (agent.reply(spec["arm"], next(actions)) if tokens != 16
                         else dict(text="1", tool_calls=[]))
                return dict(event, request_sha256=study.digest(body), nonce="mock",
                            usage=dict(prompt_tokens=5, completion_tokens=1))
            with patch.object(mac, "completion", completion):
                return original(spec, case, manifest, directory)

        original = mac.attempt
        with TemporaryDirectory() as tmp, patch.object(mac.driver, "Server") as server, \
                patch.object(mac, "RssSampler"), patch.object(mac.driver, "snapshot", return_value={}), \
                patch.object(cli.sysinfo, "snapshot", return_value=dict(power="ac", low_power_mode=0)), \
                patch.object(mac, "attempt", fake), redirect_stdout(io.StringIO()):
            root = Path(tmp)
            self.addCleanup(setattr, mac.driver, "LOGS", mac.driver.LOGS)
            mac.RssSampler.return_value.stop.return_value = 1.0
            server.return_value.flags = dict(chat_template_args={}, ready_s=1)
            with self.assertRaises(FileNotFoundError):
                cli.batch(root, False, "clean", host)
            cli.batch(root, True, "clean", host, 2)
            with self.assertRaises(ValueError):
                study.report(root / "smoke", True)
            cli.batch(root, True, "clean", host)
            cli.batch(root, False, "clean", host)
            self.assertEqual(server.call_count, 534)
            result = study.report(root / "study", False)
            for summary in result["models"].values():
                self.assertEqual(summary["all"]["arms"]["raw"]["verified"], 84)
                self.assertNotIn("target", summary["all"]["repaired_minus_raw"])
                self.assertEqual(summary["families"]["telemetry"]["arms"]["raw"]["target"], 18)
                self.assertEqual(summary["families"]["telemetry"]["repaired_minus_raw"]["target"]["both"], 18)
                self.assertNotIn("target", summary["families"]["abstain"]["repaired_minus_raw"])
            path = root / "study/0000/result.json"
            row = study.read(path)
            row["events"][0]["nonce"] = "changed"
            path.write_text(json.dumps(row))
            with self.assertRaises(ValueError):
                cli.batch(root, False, "clean", host)
            (path.parent / "seal.json").write_text(json.dumps(study.digest(row)))
            with self.assertRaisesRegex(ValueError, "request mismatch"):
                study.report(root / "study", False)
