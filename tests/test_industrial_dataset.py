import json
import re
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from experimental.industrial import dataset, reference_grader

ROWS = [json.loads(line) for line in (dataset.EVIDENCE / "attempts.jsonl").read_text().splitlines()]


class DatasetTest(unittest.TestCase):
    def altered(self, change):
        """Verify a copy whose rows were changed and whose checksums were then recomputed."""
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "evidence"
            shutil.copytree(dataset.EVIDENCE, folder)
            rows = json.loads(json.dumps(ROWS))
            change(rows)
            (folder / "attempts.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
            (folder / "SHA256SUMS").write_text(dataset.sums(folder))
            dataset.verify(folder)

    def test_published_files_replay(self):
        dataset.verify()

    def test_changed_records_are_refused(self):
        passed = next(i for i, r in enumerate(ROWS) if r["verified"])
        failed = next(i for i, r in enumerate(ROWS) if r["verified"] is False)
        timeout = next(i for i, r in enumerate(ROWS) if r["status"] == "timeout")

        def answer(rows):
            rows[passed]["events"][-1]["tool_calls"][0]["function"]["arguments"] = "{}"

        def grade(rows):
            rows[failed]["verified"] = rows[failed]["strict"] = True

        def result(rows):
            rows[timeout]["events"][0]["result"] = {"error": "forged"}

        def request(rows):
            rows[passed]["events"][0]["nonce"] = "0"

        def drop(rows):
            rows.pop()

        def reorder(rows):
            rows[0], rows[1] = rows[1], rows[0]

        for change in (answer, grade, result, request, drop, reorder):
            with self.subTest(change.__name__), self.assertRaises(ValueError):
                self.altered(change)
        self.altered(lambda rows: None)

    def test_independent_grader_agrees_on_every_attempt(self):
        fixtures = json.loads((dataset.EVIDENCE / "fixtures.json").read_text())
        for case in fixtures:
            del case["gold"]
        grades = reference_grader.grade_all(ROWS, fixtures)
        for i, (row, grade) in enumerate(zip(ROWS, grades, strict=True)):
            with self.subTest(i):
                self.assertEqual(grade["problems"], [])
                for key in ("strict", "verified", "target", "evidence"):
                    if key in row:  # timeouts carry no evidence list
                        self.assertEqual(grade[key], row[key])
        self.assertEqual(sum(g["rule_dependent"] for g in grades), 6)

    def test_checksum_mismatch_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "evidence"
            shutil.copytree(dataset.EVIDENCE, folder)
            with (folder / "summary.json").open("a") as stream:
                stream.write("\n")
            with self.assertRaisesRegex(ValueError, "checksum"):
                dataset.verify(folder)

    def test_export_keeps_only_listed_fields(self):
        when = {"at": "x", "snap": dict.fromkeys(dataset.SNAPSHOT, 0) | {"top_cpu": [{"proc": "secretd"}]},
                "warnings": ["busy: secretd 90%"]}
        raw = dict(ROWS[0], started="2026-01-01T00:00:09+00:00", before=when, after=when, host="secret",
                   events=[dict(ROWS[0]["events"][0], reasoning="secret", path="/Users/secret")])
        out = dataset.public(raw, datetime(2026, 1, 1, tzinfo=timezone.utc))
        self.assertEqual((out["start_offset_s"], out["before"]["warnings"]), (9, ["busy"]))
        self.assertNotIn("secret", json.dumps(out))

    def test_no_private_strings(self):
        text = "".join((dataset.EVIDENCE / f).read_text() for f in dataset.FILES)
        self.assertIsNone(re.search(r"/Users/|/private/|/var/folders|/home/|file://|@|top_cpu|busy:", text))


if __name__ == "__main__":
    unittest.main()
