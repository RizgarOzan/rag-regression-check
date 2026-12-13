"""Contract tests for the offline Qdrant example."""
import json
import unittest
from pathlib import Path

from check import compare
from examples.qdrant.export import rankings


class QdrantExampleTests(unittest.TestCase):
    def setUp(self):
        directory = Path(__file__).parent / "examples" / "qdrant"
        self.queries = json.loads((directory / "queries.json").read_text(encoding="utf-8"))
        self.responses = json.loads((directory / "responses.json").read_text(encoding="utf-8"))
        self.rows = rankings(self.queries, self.responses)

    def test_numeric_ids_become_strings_in_point_order(self):
        self.assertEqual(self.rows[0]["retrieved"], ["42", "7", "0"])

    def test_uuid_ids_are_preserved(self):
        self.assertEqual(self.rows[1]["retrieved"], [
            "5c56c793-69f3-4fbf-87e6-c4bf54c28c26",
            "a2d4e9b0-1f3c-4c6e-9b8a-7d2f0e5c3a11",
        ])

    def test_empty_points_keep_query_and_relevance(self):
        self.assertEqual(self.rows[2], {"id": "query-empty", "relevant": ["17"], "retrieved": []})

    def test_missing_response_raises_clear_error(self):
        del self.responses["query-empty"]
        with self.assertRaisesRegex(ValueError, "^No saved Qdrant response at row 3$"):
            rankings(self.queries, self.responses)

    def test_duplicate_error_omits_ids(self):
        queries = [{"id": "private-query", "relevant": ["a"]}]
        responses = {"private-query": {"result": {"points": [{"id": 123456}] * 2}}}
        with self.assertRaisesRegex(ValueError, "^Duplicate point ID at row 1$"):
            rankings(queries, responses)

    def test_invalid_point_ids_are_rejected(self):
        queries = [{"id": "q", "relevant": ["1"]}]
        for value in (True, -1, 1.5, "", None):
            with self.subTest(value=value):
                responses = {"q": {"result": {"points": [{"id": value}]}}}
                with self.assertRaisesRegex(ValueError, "Point IDs must be"):
                    rankings(queries, responses)

    def test_output_is_accepted_by_compare(self):
        scores = compare(self.rows, self.rows, 2)
        self.assertEqual(set(scores), {"ndcg", "recall", "mrr"})
        for baseline, candidate in scores.values():
            self.assertEqual(baseline, candidate)
        self.assertAlmostEqual(scores["recall"][0], 0.5)


if __name__ == "__main__":
    unittest.main()
