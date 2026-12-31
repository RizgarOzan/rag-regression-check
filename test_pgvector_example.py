"""Contract tests for the offline pgvector export."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from check import compare
from examples.pgvector.export import rankings


class PgvectorExampleTests(unittest.TestCase):
    directory = Path(__file__).parent / "examples" / "pgvector"

    def setUp(self):
        self.queries = json.loads((self.directory / "queries.json").read_text())
        self.baseline = json.loads((self.directory / "baseline.json").read_text())
        self.candidate = json.loads((self.directory / "candidate.json").read_text())

    def test_distance_ties_and_duplicate_chunks(self):
        result = rankings(self.queries, self.baseline)
        self.assertEqual(result[0]["retrieved"], ["doc-a", "doc-b", "doc-c"])
        self.assertEqual(result, rankings(self.queries, list(reversed(self.baseline))))

    def test_no_hits_keeps_ground_truth(self):
        self.assertEqual(rankings(self.queries, self.baseline)[-1], {
            "id": "query-empty", "relevant": ["doc-d"], "retrieved": []})

    def test_real_comparator_detects_regression(self):
        base = rankings(self.queries, self.baseline)
        candidate = rankings(self.queries, self.candidate)
        scores = compare(base, candidate, 1)
        self.assertGreater(scores["recall"][0], scores["recall"][1])
        self.assertEqual(compare(base, base, 1)["recall"], (2/3, 2/3))

    def test_bad_rows_report_location_without_values(self):
        for row in (None, {}, {"query_id": "unlisted", "document_id": "doc-a", "distance": 1},
                    *({"query_id": "query-tie", "document_id": "doc-a", "distance": value}
                      for value in (True, "0.1", None, float("inf"), float("nan"))),
                    {"query_id": "query-tie", "document_id": " ", "distance": 1}):
            with self.subTest(row=row):
                with self.assertRaisesRegex(ValueError, "^Result row 1:"):
                    rankings(self.queries, [row])

    def test_malformed_query_sets(self):
        for queries in ([], {}, [{"id": "q", "relevant": []}], [{"id": "q", "relevant": ["a", "a"]}],
                        [{"id": "q", "relevant": ["a"]}, {"id": "q", "relevant": ["b"]}]):
            with self.subTest(queries=queries), self.assertRaises(ValueError):
                rankings(queries, [])
        with self.assertRaises(ValueError):
            rankings(self.queries, {})

    def test_cli_and_invalid_input(self):
        command = [sys.executable, str(self.directory / "export.py")]
        args = [str(self.directory / "baseline.json"), str(self.directory / "queries.json")]
        result = subprocess.run(command + args, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), rankings(self.queries, self.baseline))
        with tempfile.TemporaryDirectory() as directory:
            broken = Path(directory) / "rows.json"
            broken.write_text('{"not":"rows"}')
            result = subprocess.run(command + [str(broken), args[1]], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertIn("Cannot convert saved rows", result.stderr)


if __name__ == "__main__":
    unittest.main()
