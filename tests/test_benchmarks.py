"""Regression tests for benchmark dataset generation validity."""

import csv
import json
import unittest

from benchmarks.run_benchmarks import generate_datasets


class TestBenchmarkDatasets(unittest.TestCase):
    def test_generated_json_and_csv_datasets_are_syntactically_valid(self) -> None:
        datasets = generate_datasets()
        json_checked = 0
        csv_checked = 0

        for dtype, _, path in datasets:
            raw = path.read_bytes()
            if dtype == "structured_json":
                parsed = json.loads(raw.decode("utf-8"))
                self.assertIsInstance(parsed, list)
                self.assertGreater(len(parsed), 0)
                self.assertIn("id", parsed[0])
                json_checked += 1
            elif dtype == "structured_csv":
                text = raw.decode("utf-8")
                self.assertTrue(text.endswith("\n"))
                rows = list(csv.reader(text.splitlines()))
                self.assertGreater(len(rows), 1)
                expected_cols = len(rows[0])
                for row in rows:
                    self.assertEqual(len(row), expected_cols)
                csv_checked += 1

        self.assertEqual(json_checked, 2)
        self.assertEqual(csv_checked, 2)


if __name__ == "__main__":
    unittest.main()
