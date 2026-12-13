"""Contract tests for the offline Elasticsearch example."""
import json
import unittest
from pathlib import Path

from check import compare
from examples.elasticsearch.export import rankings


class ElasticsearchExampleTests(unittest.TestCase):
    def setUp(self):
        directory = Path(__file__).parent / "examples" / "elasticsearch"
        self.queries = json.loads((directory / "queries.json").read_text(encoding="utf-8"))
        self.responses = json.loads((directory / "responses.json").read_text(encoding="utf-8"))
        self.rows = rankings(self.queries, self.responses)

    def test_repeated_chunks_keep_first_document_rank(self):
        self.assertEqual(self.rows[0]["retrieved"], ["document-b", "document-a", "document-c"])

    def test_empty_hits_keep_query_and_relevance(self):
        self.assertEqual(self.rows[1], {
            "id": "query-empty", "relevant": ["document-missing"], "retrieved": [],
        })

    def test_document_hits_fall_back_to_unicode_id(self):
        self.assertEqual(self.rows[2]["retrieved"], ["文書-一"])

    def test_document_id_works_without_hit_id(self):
        queries = [{"id": "q", "relevant": ["article-7"]}]
        responses = {"q": {"hits": {"hits": [{"_source": {"document_id": "article-7"}}]}}}

        self.assertEqual(rankings(queries, responses)[0]["retrieved"], ["article-7"])

    def test_invalid_document_id_does_not_fall_back(self):
        queries = [{"id": "q", "relevant": ["article-7"]}]
        for document_id in ("", " ", None, 7):
            with self.subTest(document_id=document_id):
                hit = {"_id": "article-7", "_source": {"document_id": document_id}}
                responses = {"q": {"hits": {"hits": [hit]}}}
                with self.assertRaisesRegex(ValueError, "Document IDs must be nonempty strings"):
                    rankings(queries, responses)

    def test_hit_without_either_id_is_rejected(self):
        queries = [{"id": "q", "relevant": ["article-7"]}]
        responses = {"q": {"hits": {"hits": [{"_source": {}}]}}}

        with self.assertRaises(KeyError):
            rankings(queries, responses)

    def test_output_is_accepted_by_compare(self):
        scores = compare(self.rows, self.rows, 2)
        for baseline, candidate in scores.values():
            self.assertAlmostEqual(baseline, 2 / 3)
            self.assertEqual(baseline, candidate)

    def test_missing_response_is_not_silently_dropped(self):
        del self.responses["query-empty"]
        with self.assertRaises(KeyError):
            rankings(self.queries, self.responses)
