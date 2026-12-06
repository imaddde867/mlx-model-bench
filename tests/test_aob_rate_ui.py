"""CSV persistence for the blind rating page."""

import csv
import tempfile
import unittest
from pathlib import Path

from aob.rate_ui import save_rating


class TestBlindRatingWrite(unittest.TestCase):
    def test_replaces_only_the_requested_score_and_note(self):
        with tempfile.TemporaryDirectory() as directory:
            sheet = Path(directory) / "ratings_blind.csv"
            header = ["item", "scenario", "answer", "tool_calls", "servers_ok", "effort", "note"]
            rows = [
                ["item02", "1", "2", "1", "wo", "", ""],
                ["item01", "2", 'a,"quoted"\nanswer', "0", "", "2", "old note"],
            ]
            with sheet.open("w", newline="", encoding="utf-8") as file:
                csv.writer(file).writerows([header, *rows])

            note = 'checked, "twice"\nwith Unicode ✓'
            save_rating(sheet, "item01", "0", note)
            with sheet.open(newline="", encoding="utf-8") as file:
                self.assertEqual(list(csv.reader(file)), [header, rows[0], rows[1][:-2] + ["0", note]])

            before = sheet.read_bytes()
            for item, score in (("item01", "4"), ("item99", "2")):
                with self.assertRaises(ValueError):
                    save_rating(sheet, item, score, "")
            self.assertEqual(sheet.read_bytes(), before)
