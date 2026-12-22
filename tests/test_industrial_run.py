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
        self.assertEqual(study.controls(), 84)
        rows = list(study.schedule(False))
        self.assertEqual(len(rows), 432)
        self.assertEqual(len(list(study.schedule(True))), 24)
        for model in study.MODELS:
            for family in ("count", "identity", "telemetry", "abstain"):
                selected = [r for r in rows if r["model"] == model and r["family"] == family]
                triples = [[r["arm"] for r in group] for _, group in groupby(
                    selected, key=lambda r: (r["repeat"], r["case"]))]
                self.assertEqual(sum(a.index("raw") < a.index("repaired") for a in triples), 9)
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
            status = agent.run(c, "raw", lambda _: dict(text=json.dumps(actions.pop(0))),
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

    def test_untrusted_output(self):
        for text in ('{"tool":"finish","tool":"orders"}', 'not 2', '1e500', 'NaN'):
            self.assertIsNone(agent.parse(text))
        c = next(c for c in cases() if c.family == "count")
        wrong = [{"text": json.dumps(dict(tool="finish", answer=str(c.gold)))}]
        self.assertFalse(agent.grade(c, "raw", wrong, "finished")["strict"])
        self.assertFalse(agent.grade(c, "raw",
                         [{"text": "?", "result": {"error": "invalid action"}}] * 8, "limit")["verified"])

    def test_batch(self):
        host = dict(checkpoints={m: dict(template={}, tag=t) for m, t in study.MODELS.items()},
                    versions={"engine": "test"})
        def fake(spec, case, manifest, directory):
            actions = agent.scripted(case, spec["arm"])
            def completion(messages, template, tokens):
                body = study.body(messages, template, tokens, "mock")
                text = json.dumps(next(actions)) if tokens != 16 else "1"
                return dict(text=text, request_sha256=study.digest(body), nonce="mock",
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
            self.assertEqual(server.call_count, 456)
            result = study.report(root / "study", False)
            for summary in result["models"].values():
                self.assertEqual(summary["all"]["arms"]["raw"]["verified"], 72)
            path = root / "study/0000/result.json"
            row = study.read(path)
            row["events"][0]["nonce"] = "changed"
            path.write_text(json.dumps(row))
            with self.assertRaises(ValueError):
                cli.batch(root, False, "clean", host)
            (path.parent / "seal.json").write_text(json.dumps(study.digest(row)))
            with self.assertRaisesRegex(ValueError, "request mismatch"):
                study.report(root / "study", False)
