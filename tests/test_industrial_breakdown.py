import json
import unittest

from experimental.industrial import agent, breakdown
from experimental.industrial.cases import cases


def batch(repeats=1):
    """Every family and arm for one model: repaired passes all telemetry, raw passes none."""
    out = []
    snap = {"snap": {"swap_used_gb": 0.5}, "warnings": []}
    for c in cases():
        for arm in agent.ARMS:
            for n in range(repeats):
                good = arm == "repaired" and c.family == "telemetry"
                if arm == "direct":
                    r = dict(case=c.id, arm=arm, status="finished", strict=False, verified=None,
                             events=[dict(agent.reply(arm, {"abstain": "asset"}))])
                else:
                    r = row(c, arm, {"tool": "orders"}, {"tool": "assets"},
                            dict(tool="finish", **({"count": 0} if c.family == "count" else
                                                   {"observations": 0, "n_anomalies": 0}
                                                   if c.threshold is not None else {"asset": "x"})),
                            verified=good, strict=good)
                for i, e in enumerate(r["events"]):
                    e.update(usage={"prompt_tokens": 100 + i, "completion_tokens": 10 + i},
                             finish_reason="length" if i == 2 else "stop")
                out.append(dict(r, model="m", family=c.family, before=snap, after=dict(snap, warnings=["busy"])))
    return out


def row(case, arm, *actions, verified=False, strict=False, status="finished"):
    events = [agent.reply(arm, a) for a in actions]
    for e in events:
        status_, value = agent.step(case, arm, e, None) if agent.action_of(e)["tool"] in (
            "orders", "assets", "finish") else ("continue", {"observations": 1})
        if status_ == "continue":
            e["result"] = value
    return dict(case=case.id, arm=arm, status=status, strict=strict, verified=verified, events=events)


class BreakdownTest(unittest.TestCase):
    def setUp(self):
        self.telemetry = next(c for c in cases() if c.family == "telemetry")
        self.abstain = next(c for c in cases() if c.family == "abstain")
        self.shortcut = {"tool": "inspect_order", "work_order": self.telemetry.work_order}

    def test_rule_dependence(self):
        c, both = self.telemetry, [{"tool": "orders"}, {"tool": "assets"}]
        self.assertTrue(breakdown.needs_rule(row(c, "repaired", self.shortcut, verified=True)))
        self.assertTrue(breakdown.needs_rule(row(c, "repaired", both[1], self.shortcut, verified=True)))
        self.assertFalse(breakdown.needs_rule(row(c, "repaired", *both, self.shortcut, verified=True)))
        self.assertFalse(breakdown.needs_rule(row(c, "repaired", self.shortcut)))

    def test_without_rule_drops_only_dependent_passes(self):
        both = [{"tool": "orders"}, {"tool": "assets"}]
        rows = []
        for c in [c for c in cases() if c.family == "telemetry"][:2]:
            rows += [row(c, "raw", *both, verified=True), row(c, "repaired", self.shortcut, verified=True)]
        self.assertEqual(breakdown.without_rule(rows), {"delta": -1.0, "leave_one_case_out_range": [-1.0, -1.0]})

    def test_without_rule_averages_repeats_within_cases(self):
        c, both = self.telemetry, [{"tool": "orders"}, {"tool": "assets"}]
        d = [c for c in cases() if c.family == "telemetry"][1]
        rows = [row(x, arm, *both, verified=(x is c and arm == "repaired" and n == 0))
                for x in (c, d) for arm in ("raw", "repaired") for n in range(3)]
        got = breakdown.without_rule(rows)
        self.assertAlmostEqual(got["delta"], 1 / 6)
        self.assertEqual(got["leave_one_case_out_range"][0], 0)
        self.assertAlmostEqual(got["leave_one_case_out_range"][1], 1 / 3)

    def test_whole_breakdown(self):
        rows, fixtures = batch(repeats=3), {c.id: c for c in cases()}
        next(r for r in rows if r["family"] == "count" and r["arm"] == "raw")["verified"] = True
        next(r for r in rows if r["family"] == "abstain" and r["arm"] == "raw"
             and fixtures[r["case"]].threshold is not None)["status"] = "limit"
        got = breakdown.breakdown(rows, fixtures)
        self.assertEqual((got["warnings"], got["max_swap_gb"]), (28 * 9, 0.5))
        m = got["models"]["m"]
        self.assertEqual(m["telemetry_passes_needing_shortcut_rule"], 0)
        self.assertEqual(m["telemetry_without_shortcut_rule"],
                         {"delta": 1.0, "leave_one_case_out_range": [1.0, 1.0]})
        self.assertEqual(m["telemetry_unverified_empty_claims"], {"raw": 18, "repaired": 0})
        self.assertEqual(m["telemetry_shortcut_attempts"], {"attempts": 0, "verified": 0})
        self.assertEqual(m["count_calls"]["raw"], {"orders": 18, "assets": 18, "finish": 18})
        self.assertEqual(m["count_attempts_trying_inspection"], {"raw": 0, "repaired": 0})
        self.assertEqual(m["long_successful_routes"], {"raw": {"none": 12}, "repaired": {"none": 12}})
        self.assertEqual(m["abstain"]["raw, threshold"], {"named a target": 8, "limit": 1, "inspected some sensor": 0})
        self.assertEqual(m["abstain"]["raw, identity only"], {"named a target": 9, "inspected some sensor": 0})
        self.assertEqual(m["direct_abstain_reasons"], {"asset": 18})
        self.assertEqual(m["cases_with_one_verdict"], {"raw": [27, 28], "repaired": [28, 28]})
        self.assertEqual(m["tokens"]["count"]["raw"],
                         {"prompt_range": [100, 102], "generated_median": 11, "generated_max": 12})
        self.assertEqual(m["responses_at_token_cap"], [28 * 6, 28 * 3 * 7])

    def test_abstention_written_as_text(self):
        c = self.abstain
        r = row(c, "raw", {"tool": "finish", "asset": "Pump 1"})
        r["events"].insert(0, dict(text=json.dumps(c.gold), tool_calls=[], result={"error": "no valid tool call"}))
        self.assertTrue(breakdown.abstained_in_text(c, r))
        r["events"][0]["text"] = "I will abstain."
        self.assertFalse(breakdown.abstained_in_text(c, r))

    def test_failed_calls_are_not_successes(self):
        c, failed = self.telemetry, row(self.telemetry, "repaired", {"tool": "orders"}, {"tool": "assets"},
                                        self.shortcut, verified=True)
        failed["events"][0]["result"] = {"error": "x"}
        self.assertEqual([ok for _, ok in breakdown.calls(failed)], [False, True, True])
        self.assertTrue(breakdown.used(failed, "orders"))
        self.assertFalse(breakdown.used(failed, "orders", succeeded=True))
        self.assertTrue(breakdown.needs_rule(failed))
        rows = batch()
        r = next(r for r in rows if r["family"] == "abstain" and r["arm"] == "raw")
        r["events"].insert(0, dict(r["events"][0], result={"error": "x"},
                                   tool_calls=agent.reply("raw", self.shortcut)["tool_calls"]))
        got = breakdown.breakdown(rows, {c.id: c for c in cases()})["models"]["m"]["abstain"]
        self.assertEqual(sum(v["inspected some sensor"] for v in got.values()), 0)

    def test_code_as_name(self):
        c, asset = self.telemetry, self.telemetry.assets[0]
        call = dict(tool="inspect", site=asset["site"], sensor=asset["sensors"][0])
        self.assertTrue(breakdown.code_as_name(c, row(c, "raw", dict(call, asset=asset["asset_id"]))))
        self.assertTrue(breakdown.code_as_name(c, row(c, "raw", dict(call, tool="history", asset=asset["asset_id"]))))
        self.assertFalse(breakdown.code_as_name(c, row(c, "raw", dict(call, asset=asset["asset"]))))

    def test_abstention_labels(self):
        c, reason = self.abstain, self.abstain.gold["abstain"]
        other = {"asset": "sensor", "sensor": "asset"}[reason]

        def label(strict=False, **fields):
            return breakdown.abstention(c, row(c, "raw", dict(fields, tool="finish"), strict=strict))
        self.assertEqual(label(abstain=reason, strict=True), "correct")
        self.assertEqual(label(abstain=reason, asset="Pump 1"), "right reason, extra fields")
        self.assertEqual(label(abstain=other), "wrong reason")
        self.assertEqual(label(asset="Pump 1"), "named a target")
        self.assertEqual(breakdown.abstention(c, row(c, "raw", {"tool": "orders"}, status="limit")), "limit")


if __name__ == "__main__":
    unittest.main()
