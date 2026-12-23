"""Reconstruct the synthetic answer key without importing the agent or pipeline."""
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from experimental.industrial.cases import cases


class IndustrialCases(unittest.TestCase):
    def test_partition(self):
        main, dev = cases(), cases(smoke=True)
        for group, n, long in ((main, 6, 4), (dev, 1, 1)):
            self.assertEqual(Counter(c.family for c in group),
                             dict(count=n, identity=n, telemetry=n, abstain=n, long=long))
        both = main + dev
        for field in ("id", "site", "question"):
            self.assertEqual(len({getattr(c, field) for c in both}), len(both))
        numbers = [o["work_order"] for c in both for o in c.orders]
        self.assertEqual(len(numbers), len(set(numbers)))
        self.assertEqual({c.gold for c in main if c.family == "count"}, set(range(6)))
        for family, half in (("identity", 3), ("telemetry", 3), ("abstain", 3), ("long", 2)):
            family_cases = [c for c in main if c.family == family]
            self.assertEqual(sum(c.orders[0]["work_order"] == c.work_order
                                 for c in family_cases), half)
            self.assertEqual(sum(min(o["work_order"] for o in c.orders) == c.work_order
                                 for c in family_cases), half)
            if family != "abstain":
                self.assertEqual(sum(c.assets[0]["asset"] == c.gold["asset"]
                                     for c in family_cases), half)
                self.assertEqual(sum(any(a["sensors"][0] == c.gold["sensor"]
                                         for a in c.assets) for c in family_cases), half)
        main[0].orders.clear()
        self.assertTrue(cases()[0].orders)

    def test_count_filters_and_other_site_decoys(self):
        predicates = {
            "QUAY": lambda t, s: t == "CM" and s == "OPEN",
            "DEPOT": lambda t, s: t == "PM" and s == "DONE",
            "MILL": lambda t, s: s in {"OPEN", "APPR"},
            "WHARF": lambda t, s: t == "INSP" and s == "APPR",
            "FORGE": lambda t, s: True,
            "KILN": lambda t, s: t == "CM",
            "TRIAL": lambda t, s: s == "APPR",
        }
        for c in cases() + cases(True):
            if c.family != "count":
                continue
            with self.subTest(case=c.id):
                sites = Counter(o["site"] for o in c.orders
                                if predicates[c.site](o["worktype"], o["status"]))
                self.assertEqual(sites[c.site], c.gold)
                self.assertEqual(sum(sites.values()), c.gold + 1)

    def test_long_series_need_several_pages(self):
        for c in cases() + cases(True):
            if c.family == "long":
                sizes = Counter(r["asset_id"] for r in c.history)
                self.assertEqual(len(sizes), 2)
                self.assertTrue(1000 < sizes[c.gold["asset"]] <= 3000)
                self.assertNotEqual(*sizes.values())

    def test_key_from_public_data(self):
        for c in cases() + cases(True):
            if c.family == "count":
                continue
            with self.subTest(case=c.id):
                order, = [o for o in c.orders if o["work_order"] == c.work_order]
                self.assertEqual(order["site"], c.site)
                self.assertEqual(len({a["asset"].split()[-1] for a in c.assets}), 1)
                self.assertEqual(len({a["asset"] for a in c.assets}), 2)
                matches = [a for a in c.assets if a["asset_id"] == order["asset_id"]
                           and a["site"] == c.site]
                if not matches:
                    self.assertEqual(c.gold, {"abstain": "asset"})
                    continue
                asset, = matches
                full = asset["asset"] + " " + order["measurement"]
                if full not in asset["sensors"]:
                    self.assertEqual(c.gold, {"abstain": "sensor"})
                    continue
                expected = dict(asset=asset["asset"], sensor=full, work_order=c.work_order)
                if c.threshold is not None:
                    records = [r for r in c.history if r["asset_id"] == asset["asset"]]
                    samples = {r["timestamp"]: r[full] for r in records if r.get(full) is not None}
                    self.assertIn(c.threshold, samples.values())
                    self.assertLess(max(samples), max(r["timestamp"] for r in records))
                    self.assertGreater(min(samples), min(r["timestamp"] for r in records))
                    expected.update(observations=len(samples), start=min(samples), end=max(samples),
                                    n_anomalies=sum(v > c.threshold for v in samples.values()))
                self.assertEqual(c.gold, expected)


if __name__ == "__main__":
    unittest.main()
