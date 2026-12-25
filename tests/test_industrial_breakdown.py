import unittest

from experimental.industrial import agent, breakdown
from experimental.industrial.cases import cases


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

    def test_code_as_name(self):
        c, asset = self.telemetry, self.telemetry.assets[0]
        call = dict(tool="inspect", site=asset["site"], sensor=asset["sensors"][0])
        self.assertTrue(breakdown.code_as_name(c, row(c, "raw", dict(call, asset=asset["asset_id"]))))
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
