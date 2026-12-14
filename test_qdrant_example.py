"""Contract tests for the offline Qdrant Query Points example."""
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

    def test_numeric_ids_including_zero_convert_to_strings_in_order(self):
        self.assertEqual(self.rows[0]["retrieved"], ["0", "42"])

    def test_uuid_strings_are_preserved(self):
        self.assertEqual(
            self.rows[1]["retrieved"],
            ["11111111-1111-4111-8111-111111111111", "550e8400-e29b-41d4-a716-446655440000"],
        )

    def test_empty_points_keep_query_and_relevance(self):
        self.assertEqual(
            self.rows[2],
            {"id": "query-empty", "relevant": ["100"], "retrieved": []},
        )

    def test_output_is_accepted_by_compare(self):
        scores = compare(self.rows, self.rows, 2)
        for baseline, candidate in scores.values():
            self.assertEqual(baseline, candidate)

    def test_missing_response_raises_clear_error(self):
        del self.responses["query-empty"]
        with self.assertRaises(KeyError):
            rankings(self.queries, self.responses)
