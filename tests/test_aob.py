"""AssetOpsBench pilot: schedule and analysis logic, no models or services."""

import csv
import json
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "aob"))
sys.path.insert(0, str(ROOT))

import analyze
import driver


def traj(run_id, sid, answer, calls):
    return {"run_id": run_id, "scenario_id": sid, "runner": "x", "model": "m",
            "question": "q", "answer": answer,
            "trajectory": {"turns": [{"index": 0, "text": "", "tool_calls": calls}]}}


def write(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc))


def make_session(out, model, sess, runs):
    """runs: list of (agent, sid, passed, calls, status)."""
    folder = out / model / sess
    results = []
    for agent, sid, passed, calls, status in runs:
        run_id = f"{agent}_{sid}"
        write(folder / "runs" / f"{run_id}.json",
              {"run_id": run_id, "agent": agent, "scenario": sid, "status": status,
               "wall_s": 1.0, "before": {"warnings": []}, "after": {"warnings": []}})
        if status == "done":
            write(folder / "trajectories" / f"{run_id}.json", traj(run_id, sid, "2", calls))
            results.append({"run_id": run_id, "score": {"passed": passed}})
    write(folder / "reports" / "_aggregate.json", {"results": results})


WO_OK = [{"name": "wo__list_workorders", "input": {}, "output": '{"count": 2}'}]
WO_ERR = [{"name": "wo__list_workorders", "input": {}, "output": '{"error": "no db"}'}]


class TestSchedule(unittest.TestCase):
    def test_counterbalanced(self):
        plan = driver.schedule()
        self.assertEqual([p["session"] for p in plan], ["s1", "s2", "s3"])
        self.assertNotEqual(plan[0]["models"], plan[1]["models"])
        self.assertEqual(sorted(plan[1]["scenarios"]), ["1", "2", "3"])
        firsts = {p["scenarios"][0] for p in plan}
        self.assertEqual(firsts, {"1", "2", "3"})
        self.assertNotEqual(plan[0]["agents"], plan[1]["agents"])


class TestServerPerRun(unittest.TestCase):
    """Round 3 (#44): a fresh server per run, same order, earlier rounds protected."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.saved = (driver.OUT, driver.LOGS, driver.Server, driver.one_run,
                      driver.wait_http, driver.iot_gate)
        driver.OUT, driver.LOGS = self.tmp, self.tmp / "logs"
        self.events = []
        events = self.events

        class FakeServer:
            def __init__(self, mid, ckpt, log):
                self.mid, self.log, self.flags = mid, log, {}

            def start(self):
                events.append(("start", self.mid, self.log.name))
                return self

            def stop(self):
                events.append(("stop", self.mid))

        def fake_run(folder, agent, sid, srv):
            events.append(("run", srv.mid, agent, sid, srv.flags.get("server_per_run")))

        driver.Server, driver.one_run = FakeServer, fake_run
        driver.wait_http = lambda *a, **k: None
        driver.iot_gate = lambda: None

    def tearDown(self):
        (driver.OUT, driver.LOGS, driver.Server, driver.one_run,
         driver.wait_http, driver.iot_gate) = self.saved
        shutil.rmtree(self.tmp)

    def args(self, **kw):
        base = {"session": None, "model": "minicpm5-2b", "server_per_run": True}
        base.update(kw)
        return type("A", (), base)()

    def test_fresh_server_around_every_run_in_schedule_order(self):
        driver.stage_sessions(self.args())
        runs = [e for e in self.events if e[0] == "run"]
        self.assertEqual(len(runs), 18)
        self.assertTrue(all(e[1] == "minicpm5-2b" and e[4] for e in runs))
        expected = [(agent, sid) for b in driver.schedule() for sid, agent in driver.run_order(b)]
        self.assertEqual([(e[2], e[3]) for e in runs], expected)
        kinds = [e[0] for e in self.events]
        self.assertEqual(kinds, ["start", "run", "stop"] * 18)
        logs = {e[2] for e in self.events if e[0] == "start"}
        self.assertEqual(len(logs), 18)

    def test_recorded_runs_skip_without_starting_a_server(self):
        folder = self.tmp / "minicpm5-2b" / "s1" / "runs"
        folder.mkdir(parents=True)
        (folder / "stirrup_no_code_1.json").write_text(json.dumps(
            {"status": "timeout", "server": {"server_per_run": True}}))
        driver.stage_sessions(self.args(session="s1"))
        self.assertEqual(sum(1 for e in self.events if e[0] == "start"), 5)

    def test_resume_rejects_mixed_modes_before_gate(self):
        folder = self.tmp / "minicpm5-2b" / "s3" / "runs"
        folder.mkdir(parents=True)
        for per_run in (True, False):
            (folder / "direct_llm_1.json").write_text(json.dumps(
                {"status": "done", "server": {"server_per_run": not per_run}}))
            with patch.object(driver, "iot_gate") as gate, self.assertRaisesRegex(SystemExit, "mode"):
                driver.stage_sessions(self.args(server_per_run=per_run))
            gate.assert_not_called()

    def test_resume_refuses_orphan_trajectory_or_log(self):
        for path in (self.tmp / "minicpm5-2b/s3/trajectories/direct_llm_1.json",
                     driver.LOGS / "minicpm5-2b-s3-direct_llm_1.txt"):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("partial")
            with self.assertRaisesRegex(SystemExit, "interrupted"):
                driver.stage_sessions(self.args())
            self.assertFalse(self.events)
            path.unlink()

    def test_resume_preserves_changed_schedule(self):
        path = self.tmp / "schedule.json"
        path.write_text("[]")
        with self.assertRaisesRegex(SystemExit, "schedule"):
            driver.stage_sessions(self.args())
        self.assertEqual(path.read_text(), "[]")

    def test_shared_server_mode_unchanged(self):
        driver.stage_sessions(self.args(model=None, server_per_run=False, session="s1"))
        self.assertEqual(sum(1 for e in self.events if e[0] == "start"), 2)
        self.assertEqual(sum(1 for e in self.events if e[0] == "run"), 12)

    def test_cli_refuses_earlier_round_folders(self):
        for argv in (["sessions", "--server-per-run"],
                     ["sessions", "--server-per-run", "--out", "results/aob-pilot-r2"],
                     ["smoke", "--server-per-run", "--out", "results/aob-pilot-r3"]):
            with self.assertRaises(SystemExit):
                driver.main(argv)

    def test_cli_refuses_unknown_model(self):
        with self.assertRaises(SystemExit):
            driver.main(["sessions", "--model", "minicpm5", "--server-per-run",
                         "--out", "results/aob-pilot-r3"])


class TestServerLifecycle(unittest.TestCase):
    def setUp(self):
        self.saved = (driver.http_get, driver.subprocess.Popen)
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        driver.http_get, driver.subprocess.Popen = self.saved
        shutil.rmtree(self.tmp)

    def bare_server(self):
        srv = driver.Server.__new__(driver.Server)
        ckpt = type("C", (), {"available": True, "tag": "mlx-4bit"})()
        srv.model = type("M", (), {"id": "m1", "template_kwargs": {}})()
        srv.ckpt, srv.path, srv.log = ckpt, "/models/m1", self.tmp / "server.txt"
        srv.proc, srv.fh, srv.flags = None, None, {}
        srv.help_text = lambda: ""
        return srv

    def test_refuses_when_port_already_answers(self):
        """A leftover server would pass the readiness check for the new one."""
        started = []
        driver.http_get = lambda *a, **k: '{"data": []}'
        driver.subprocess.Popen = lambda *a, **k: started.append(a)
        with self.assertRaises(SystemExit):
            self.bare_server().start()
        self.assertEqual(started, [])


class TestAnalysis(unittest.TestCase):
    def test_is_error(self):
        self.assertTrue(analyze.is_error(None))
        self.assertTrue(analyze.is_error(""))
        self.assertTrue(analyze.is_error('{"error": "x"}'))
        self.assertTrue(analyze.is_error({"error": "x"}))
        self.assertTrue(analyze.is_error("Error: boom"))
        self.assertFalse(analyze.is_error('{"count": 2}'))
        self.assertFalse(analyze.is_error("Chiller 6"))

    def test_verdicts_and_unsupported(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            for s in ("s1", "s2", "s3"):
                make_session(out, "m1", s, [
                    ("stirrup_no_code", "1", True, WO_OK, "done"),
                    ("direct_llm", "1", s == "s2", [], "done"),
                    ("stirrup_no_code", "2", True, WO_ERR, "done"),
                    ("direct_llm", "2", False, [], "done"),
                    ("stirrup_no_code", "3", False, WO_OK, "done" if s != "s3" else "timeout"),
                    ("direct_llm", "3", False, [], "done"),
                ])
            rows = analyze.collect(out)
            self.assertEqual(len(rows), 18)
            v = analyze.verdicts(rows)["m1"]
            self.assertFalse(v["device_rung_agent"])  # one timeout
            self.assertEqual(v["timeouts_or_errors"], 1)
            self.assertTrue(v["stability"]["stirrup_no_code/1"]["stable"])
            self.assertFalse(v["stability"]["direct_llm/1"]["stable"])
            runs = {u["run"]: u["why"] for u in v["unsupported_scores"]}
            self.assertEqual(runs["s2/stirrup_no_code_1"], ["no-tool baseline also passed"])
            self.assertIn("required tools not executed", runs["s1/stirrup_no_code_2"])
            self.assertNotIn("s1/stirrup_no_code_1", runs)
            # scenario 3 needs iot and tsfm too: wo alone is not enough
            s3 = [r for r in rows if r["scenario"] == "3" and r["agent"] == "stirrup_no_code"]
            self.assertTrue(all(r["tools_executed"] is False for r in s3))

    def test_post_hoc_server_dead(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            runs = out / "m1" / "s1" / "runs"
            # (run_id, status, wall_s, 404 in log): order = start order
            spec = [("direct_llm_1", "error", 2.0, True),        # before the timeout
                    ("stirrup_no_code_3", "timeout", 900.0, False),
                    ("direct_llm_3", "error", 86.0, True),       # too slow to count
                    ("stirrup_no_code_1", "error", 7.5, True),   # labelled
                    ("direct_llm_2", "error", 1.1, False),       # no 404 in log
                    ("stirrup_no_code_2", "done", 5.0, False)]
            for n, (run_id, status, wall, has_404) in enumerate(spec):
                agent, sid = run_id.rsplit("_", 1)
                write(runs / f"{run_id}.json",
                      {"run_id": run_id, "agent": agent, "scenario": sid, "status": status,
                       "wall_s": wall, "started": f"2026-12-04T20:0{n}:00+00:00",
                       "ended": f"2026-12-04T20:0{n}:30+00:00"})
                log = out / "logs" / f"m1-s1-{run_id}.txt"
                log.parent.mkdir(exist_ok=True)
                log.write_text("openai.NotFoundError: Error code: 404 - {}" if has_404 else "x")
            # server access log is in local time; one 404 inside stirrup_no_code_1's window
            local = datetime(2026, 12, 4, 20, 3, 10, tzinfo=timezone.utc).astimezone()
            (out / "logs" / "m1-s1-server.txt").write_text(
                f'127.0.0.1 - - [{local:%d/%b/%Y %H:%M:%S}] "POST /v1/chat/completions HTTP/1.1" 404 -\n')
            ev = analyze.extract_evidence(out)
            self.assertEqual(len(ev), 5)  # errors and the timeout, not the done run
            self.assertEqual([h["at_utc"] for h in ev["m1/s1/stirrup_no_code_1"]["server_404"]],
                             ["2026-12-04T20:03:10+00:00"])
            shutil.rmtree(out / "logs")  # labels must come from the committed evidence file
            rows = analyze.collect(out)
            labelled = {r["run_id"] for r in rows if r["post_hoc"] == analyze.SERVER_DEAD}
            self.assertEqual(labelled, {"stirrup_no_code_1"})
            v = analyze.verdicts(rows)["m1"]
            self.assertEqual(v["timeouts_or_errors"], 5)  # primary count unchanged
            self.assertEqual(v["post_hoc"]["tool_agent_runs_measured"], 2)
            self.assertIn("Post hoc", analyze.markdown(rows, analyze.verdicts(rows), {}))

    def test_evidence_reads_per_run_server_log(self):
        """Round 3 (--server-per-run) writes one server log per run, not per session."""
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            write(out / "m1" / "s1" / "runs" / "direct_llm_1.json",
                  {"run_id": "direct_llm_1", "agent": "direct_llm", "scenario": "1",
                   "status": "error", "wall_s": 2.0, "started": "2026-12-04T20:00:00+00:00",
                   "ended": "2026-12-04T20:00:30+00:00"})
            (out / "logs").mkdir()
            (out / "logs" / "m1-s1-direct_llm_1.txt").write_text("Error code: 404")
            local = datetime(2026, 12, 4, 20, 0, 10, tzinfo=timezone.utc).astimezone()
            (out / "logs" / "m1-s1-direct_llm_1-server.txt").write_text(
                f'127.0.0.1 - - [{local:%d/%b/%Y %H:%M:%S}] "POST /v1/chat/completions HTTP/1.1" 404 -\n')
            ev = analyze.extract_evidence(out)["m1/s1/direct_llm_1"]
            self.assertEqual(ev["server_log"], "logs/m1-s1-direct_llm_1-server.txt")
            self.assertEqual(len(ev["server_404"]), 1)

    def test_blind_sheet_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            make_session(out, "m1", "s1", [("stirrup_no_code", "1", True, WO_OK, "done"),
                                           ("stirrup_no_code", "2", False, WO_OK, "done")])
            rows = analyze.collect(out)
            analyze.rating_sheet(rows, out)
            with patch.object(analyze, "load") as read_key:
                self.assertEqual(analyze.ratings(out), {})
                read_key.assert_not_called()
            text = (out / "ratings_blind.csv").read_text()
            self.assertNotIn("m1", text)
            with open(out / "ratings_blind.csv") as fh:
                items = list(csv.DictReader(fh))
            for it in items:
                it["effort"] = "1"
            with open(out / "ratings_blind.csv", "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(items[0].keys()))
                w.writeheader()
                w.writerows(items)
            rated = analyze.ratings(out)
            self.assertEqual(sorted(rated.values()), [1, 1])
            md = analyze.markdown(rows, analyze.verdicts(rows), rated)
            self.assertIn("Correction effort", md)

    def test_effort_split_completed_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            make_session(out, "m1", "s1", [("stirrup_no_code", "1", True, WO_OK, "done"),
                                           ("stirrup_no_code", "2", False, WO_OK, "done"),
                                           ("stirrup_no_code", "3", False, [], "timeout")])
            rows = analyze.collect(out)
            rated = {"m1/s1/stirrup_no_code_1": 0, "m1/s1/stirrup_no_code_2": 2,
                     "m1/s1/stirrup_no_code_3": 3}
            self.assertEqual(analyze.effort_summary(rows, rated),
                             {"m1": {"completed": [1, 0, 1, 0], "incomplete": [0, 0, 0, 1]}})
            md = analyze.markdown(rows, analyze.verdicts(rows), rated)
            self.assertIn("m1, completed runs: n=2, 0: 1, 1: 0, 2: 1, 3: 0", md)
            self.assertIn("m1, incomplete runs: n=1, 0: 0, 1: 0, 2: 0, 3: 1", md)


class RunKillsProcessGroupTest(unittest.TestCase):
    """A timeout must kill the agent that `uv run` started, not only `uv` (issue #44)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        # run() appends to driver.LOGS, which otherwise is the private round-1 log.
        self.addCleanup(setattr, driver, "LOGS", driver.LOGS)
        driver.LOGS = Path(tmp.name)

    def test_timeout_kills_grandchild(self):
        import os
        import subprocess
        import time
        import driver
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = Path(tmp) / "child.pid"
            # parent shell starts a long-lived grandchild, records its pid, then waits
            script = f"sleep 60 & echo $! > {pidfile}; wait"
            with self.assertRaises(subprocess.TimeoutExpired):
                driver.run(["sh", "-c", script], log=Path(tmp) / "log.txt", timeout=1, check=False)
            pid = int(pidfile.read_text().strip())
            deadline = time.time() + 5
            alive = True
            while time.time() < deadline:
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    alive = False
                    break
                time.sleep(0.1)
            self.assertFalse(alive, "grandchild survived the timeout")

    def test_normal_exit_returns_output(self):
        import driver
        res = driver.run(["sh", "-c", "echo hi"], check=False)
        self.assertEqual(res.returncode, 0)
        self.assertIn("hi", res.stdout)


if __name__ == "__main__":
    unittest.main()
