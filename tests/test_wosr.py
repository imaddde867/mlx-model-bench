import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from aob.audit_wosr import comparison, load, scheduled
from aob.wosr import compare, controls, corroborates, execution, telemetry, tool_error

OUT = ROOT / "results/wosr-audit"
GOLD = load(OUT / "reference.json")["reference"]


def read_csv(name):
    with (OUT / name).open() as stream:
        return list(csv.DictReader(stream))


class Contracts(unittest.TestCase):
    def test_control_matrix(self):
        saved = read_csv("controls.csv")
        for (case, s, answer, expected), rec in zip(controls(GOLD), saved, strict=True):
            with self.subTest(case=case):
                self.assertEqual((case, s), (rec["case"], rec["scenario"]))
                actual, content, errors = compare(answer, {"1": 2, "2": 1, "3": GOLD}[s])
                self.assertEqual(actual, expected)
                self.assertEqual(str(actual), rec["strict"])
                self.assertEqual("" if content is None else str(content), rec["count_content"])
                self.assertEqual(errors, rec["errors"])

    def test_no_number_mining(self):
        for text in ("not 1", "1 or 2", "1.0", "1e0", "1\n1", "True", r"\boxed{1} extra"):
            self.assertEqual(compare(text, 1)[:2], (False, False))
        self.assertEqual(compare(r"\boxed{1}", 1)[:2], (False, True))
        self.assertEqual(compare(" 1\n", 1)[:2], (True, True))

    def test_type_and_structure(self):
        for text in ('{"n":true}', '{"n":1.0}', '{"n":1,"n":1}', '{"n":NaN}', '[1]', '{}'):
            self.assertFalse(compare(text, {"n": 1})[0])

    def test_project_before_taking_extent(self):
        rows = [dict(asset_id=a, timestamp=f"2020-01-0{d}", flow=v)
                for a, d, v in [("A", 4, 0), ("A", 1, 5), ("B", 5, 6), ("A", 3, None)]]
        gold = dict(asset="A", sensor="flow", end="2020-01-03")
        result = telemetry(rows, gold)
        self.assertEqual(result["observations"], 2)
        self.assertEqual(result["end"], "2020-01-04T00:00:00")
        self.assertEqual(result["after_reference_end"], 1)
        self.assertEqual(result["at_reference_end"], 0)
        with self.assertRaises(ValueError):
            telemetry(rows, dict(gold, sensor="other"))


class Evidence(unittest.TestCase):
    def setUp(self):
        self.trace = load(ROOT / "results/aob-pilot-r2/lfm2.5-8b-a1b/s1/trajectories/stirrup_no_code_1.json")
        self.last = self.trace["trajectory"]["turns"][-1]["tool_calls"]

    def test_no_finish_does_not_change_answer(self):
        self.assertEqual(execution(self.trace, {})["finish"], "consistent")
        self.last.pop()
        self.assertEqual(execution(self.trace, {})["finish"], "absent")
        self.assertTrue(compare(self.trace["answer"], 2)[0])
        self.trace["runner"] = "direct-llm-agent"
        self.assertEqual(execution(self.trace, {})["finish"], "n/a")

    def test_failed_duplicate_or_early_finish(self):
        finish = self.last[0]
        finish["output"] = "Cannot finish"
        self.assertEqual(execution(self.trace, {})["finish"], "review")
        finish["output"] = "2"
        self.last.append(finish)
        self.assertEqual(execution(self.trace, {})["finish"], "review")
        self.last.pop()
        self.trace["trajectory"]["turns"].append(dict(tool_calls=[], input_tokens=0, output_tokens=0))
        self.assertEqual(execution(self.trace, {})["finish"], "review")

    def test_records_must_match(self):
        call = self.trace["trajectory"]["turns"][1]["tool_calls"][0]
        doc = json.loads(call["output"])
        a, b = doc["work_orders"]
        orders = {r["wonum"]: {k: v or "" for k, v in r.items()} for r in (a, b)}
        self.assertTrue(corroborates(call, orders))
        for change in (dict(error="oops"), dict(total=3), dict(site_id="NORTH"),
                       dict(work_orders=[a, a]), dict(work_orders=[a, dict(b, worktype="CM")])):
            call["output"] = json.dumps({**doc, **change})
            self.assertFalse(corroborates(call, orders))
        self.assertTrue(tool_error({"output": '{"error":"unavailable"}'}))
        self.assertFalse(tool_error({"output": '{"error":null}'}))

    def test_saved_verdicts_and_comparison(self):
        records = read_csv("runs.csv")
        replay = []
        for number, name in enumerate(("aob-pilot", "aob-pilot-r2"), 1):
            for row, trace in scheduled(ROOT / "results" / name):
                saved = records[len(replay)]
                item = dict(row, round=number)
                replay.append(item)
                for k in ("agent", "model", "session", "scenario", "status", "round"):
                    self.assertEqual(saved[k], str(item[k]))
                if trace is None:
                    self.assertEqual((saved["official"], saved["finish"]), ("", ""))
                    continue
                gold = {"1": 2, "2": 1, "3": GOLD}[row["scenario"]]
                strict, content, errors = compare(trace["answer"], gold)
                item.update(official=row["passed"], strict=strict, count_content=content,
                            **execution(trace, {}))
                self.assertEqual(errors, saved["errors"])
                for k in ("official", "strict", "finish", "turns", "tool_errors", "invalid_calls",
                          "history_calls", "tsfm_calls", "tokens_in", "tokens_out"):
                    self.assertEqual(saved[k], str(item[k]))
        self.assertEqual(len(replay), len(records))
        for computed, stored in zip(comparison(replay), read_csv("comparison.csv"), strict=True):
            self.assertEqual({k: "" if computed.get(k) is None else str(computed[k])
                              for k in stored}, stored)


if __name__ == "__main__":
    unittest.main()
