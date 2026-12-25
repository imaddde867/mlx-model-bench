"""Small independent transport controls. No model or AOB install required."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from experimental.industrial import pipeline as p


class Pipeline(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.directory = Path(work.name)
        self.target = dict(site="MAIN", asset="Pump 7", sensor="Pump 7 Flow")
        self.records = [dict(asset_id="Pump 7", timestamp=f"2026-03-04T08:{i:02}:00",
                             **{"Pump 7 Flow": v, "Pump 7 Pressure": 90})
                        for i, v in enumerate([0, None, 2, 3, 5, 6])]
        del self.records[3]["Pump 7 Flow"]
        self.records.extend([dict(self.records[0], site="OTHER"),
                             dict(self.records[0], asset_id="Chiller 7")])
        self.records.reverse()
        self.history = p.history_adapter(self.records, **self.target, page_size=2)
        self.digest = p.source_digest(self.records, **self.target)

    def series(self, history=None):
        return p.materialize(history or self.history, directory=self.directory,
                             expected_digest=self.digest, **self.target)

    def test_exact_projection_and_threshold(self):
        series = self.series()
        self.assertEqual(series["pages"], 3)
        self.assertEqual(series["observations"], 4)
        self.assertEqual(series["start"], "2026-03-04T08:00:00")
        self.assertEqual(series["end"], "2026-03-04T08:05:00")
        flags = p.detect(series, threshold=5)
        self.assertEqual(flags["labels_sha256"], hashlib.sha256(bytes([0, 0, 0, 1])).hexdigest())
        self.assertEqual(flags["n_anomalies"], 1)
        self.assertFalse(p.detect(series, threshold=6)["anomalies_found"])
        with self.assertRaises(FileExistsError):
            self.series()
        with self.assertRaises(ValueError):
            p.detect(dict(series, sensor="Pump 7 Pressure"), threshold=5)
        Path(series["dataset_path"]).write_text("wrong")
        with self.assertRaises(ValueError):
            p.detect(series, threshold=5)

    def test_damaged_pages(self):
        for changes in (dict(asset_id="Fan 7"), dict(site_name="OTHER"), dict(returned=1),
                        dict(error="bad"), dict(next_cursor=None), dict(next_cursor="2"),
                        dict(has_more=False, next_cursor=None)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.series(lambda **q: {**self.history(**q), **changes})
        self.assertFalse((self.directory / "series.csv").exists())

    def test_monotonicity_and_source_check(self):
        def changed(**query):
            page = self.history(**query)
            page["observations"][0]["Pump 7 Flow"] = 100
            return page

        with self.assertRaisesRegex(ValueError, "source projection"):
            self.series(changed)
        with self.assertRaisesRegex(ValueError, "out-of-order"):
            self.series(lambda **q: self.history(**{**q, "cursor": None}))

    def test_non_numeric(self):
        for value in (True, "2", float("inf"), float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                p.source_digest([dict(self.records[-1], **{"Pump 7 Flow": value})], **self.target)

    def test_dense_labels_must_be_binary_and_complete(self):
        for labels in ([0], [1, 0, 0], [True, 1], [1, 2], [1, 1.0], None):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                p._summary(labels, 2)

    def test_recipe_contract_and_file_agreement(self):
        series = self.series()
        path = self.directory / "labels.json"
        labels = [1, 0, 0, 0]
        path.write_text(json.dumps(dict(anomaly_label=labels, n_anomalies=1)))
        details = dict(task="tsfm_anomaly_detection", run_id="a", n_observations=4,
                       n_anomalies=1, labels=labels)
        result = dict(status="success", results=details, results_file=path.as_uri(),
                      run_id="a", n_observations=4, n_anomalies=1)
        content = SimpleNamespace(text=json.dumps(dict(result=result)))
        server = SimpleNamespace(call_tool=AsyncMock(return_value=([content], {})))
        self.assertEqual(p._tsfm(series, server)["n_anomalies"], 1)
        name, args = server.call_tool.call_args.args
        self.assertEqual(name, "run_recipe")
        self.assertEqual(args["target_columns"], ["Pump 7 Flow"])
        self.assertEqual(args["dataset_path"], series["dataset_path"])
        path.write_text(json.dumps(dict(anomaly_label=[0, 1, 0, 0], n_anomalies=1)))
        with self.assertRaisesRegex(ValueError, "inconsistent labels file"):
            p._tsfm(series, server)
        result["n_anomalies"] = 0
        content.text = json.dumps(result)
        with self.assertRaisesRegex(ValueError, "inconsistent n_anomalies"):
            p._tsfm(series, server)
