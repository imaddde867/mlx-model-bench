import json
import sys
import unittest
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from experimental.industrial.analysis import summarize


def matrix():
    return [dict(model=m, case=c, family=f, arm=a, repeat=r, status="finished",
                 strict=True, verified=None if a == "direct" else True, elapsed_s=1.5)
            for m, (c, f), r, a in product(("A", "B"), (("1", "telemetry"), ("2", "count")),
                                          (1, 2), ("direct", "raw", "repaired"))]


class Analysis(unittest.TestCase):
    def test_paired_contrast_and_bounds(self):
        rows = matrix()
        rows[1].update(status="timeout", strict=False, verified=False)
        rows[4].update(verified=False)
        rows[8].update(status="infrastructure", strict=False, verified=False, elapsed_s=None)
        result = summarize(rows)
        self.assertEqual(result, summarize(reversed(rows)))
        json.dumps(result, allow_nan=False)
        a = result["models"]["A"]
        paired = a["all"]["repaired_minus_raw"]["verified"]
        self.assertEqual(paired["delta"], .25)
        self.assertEqual(paired["case_deltas"], {"1": 1.0, "2": -.5})
        self.assertEqual(paired["leave_one_case_out_range"], [-.5, 1.0])
        self.assertEqual(paired["missingness_bounds"], [0.0, .5])
        self.assertEqual(paired["complete_pairs"], 2)
        self.assertEqual(paired["complete_pair_delta"], .5)
        self.assertEqual((paired["repaired_only"], paired["raw_only"], paired["both"],
                          paired["neither"]), (2, 1, 1, 0))
        self.assertEqual(a["all"]["repaired_minus_raw"]["strict"]["delta"], 0)
        self.assertEqual(a["all"]["arms"]["raw"]["strict_without_evidence"], 1)
        self.assertEqual(a["all"]["arms"]["repaired"]["durations_recorded"], 3)
        self.assertNotIn("verified", a["all"]["arms"]["direct"])
        self.assertEqual(a["families"]["telemetry"]["repaired_minus_raw"]["verified"]["delta"], 1)
        self.assertEqual(result["models"]["B"]["all"]["repaired_minus_raw"]["verified"]["delta"], 0)

    def test_no_complete_pairs_or_elapsed_times(self):
        rows = matrix()[:3]
        for r in rows:
            r.update(status="interrupted", strict=False, elapsed_s=None,
                     verified=False if r["arm"] != "direct" else None)
        a = summarize(rows)["models"]["A"]["all"]
        self.assertIsNone(a["arms"]["direct"]["strict_per_finished"])
        self.assertIsNone(a["arms"]["direct"]["observed_seconds"])
        paired = a["repaired_minus_raw"]["strict"]
        self.assertIsNone(paired["complete_pair_delta"])
        self.assertIsNone(paired["leave_one_case_out_range"])
        self.assertEqual(paired["missingness_bounds"], [-1, 1])

    def test_limits_and_invalid_are_observed_failures(self):
        rows = matrix()[:3]
        rows[0].update(status="invalid", strict=False)
        rows[1].update(status="limit", strict=False, verified=False)
        p = summarize(rows)["models"]["A"]["all"]["repaired_minus_raw"]["strict"]
        self.assertEqual(p["missingness_bounds"], [1, 1])
        self.assertEqual(p["complete_pairs"], 1)

    def test_balance_and_record_validation(self):
        rows = matrix()
        for bad in ([], rows[:-1], rows + rows[:1], rows[3:6]):
            with self.assertRaises(ValueError):
                summarize(bad)
        for changes in (dict(verified=None), dict(strict=1), dict(strict=False),
                        dict(status="timeout"), dict(arm="direct"), dict(repeat=True),
                        dict(family="other"), dict(elapsed_s=float("nan")), dict(elapsed_s=-1)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                summarize([rows[0], dict(rows[1], **changes), *rows[2:]])
