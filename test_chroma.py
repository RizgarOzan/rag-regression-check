import json
import unittest
from pathlib import Path

from check import compare
from examples.chroma.export import rankings


class ChromaTests(unittest.TestCase):
    def test_saved_batches_score_in_query_and_rank_order(self):
        folder = Path(__file__).parent / "examples" / "chroma"

        def load(name):
            return json.loads((folder / (name + ".json")).read_text(encoding="utf8"))

        labels = load("queries")
        base = rankings(labels, load("baseline"))
        candidate = rankings(labels, load("candidate"))
        self.assertEqual([r["retrieved"] for r in base], [["payments", "refunds"], [], ["地下鉄"]])
        self.assertEqual(compare(base, candidate, 1)["recall"], (1 / 3, 1.0))
        self.assertEqual(compare(base, candidate, 2)["mrr"], (0.5, 1.0))

    def test_empty_ranking_and_extra_fields(self):
        labels = [{"id": "q", "relevant": ["a"], "text": "private"}]
        result = {"ids": [[]], "documents": [[]], "distances": [[]]}
        self.assertEqual(rankings(labels, result), [{"id": "q", "relevant": ["a"], "retrieved": []}])

    def test_missing_flat_or_misaligned_batch_fails(self):
        labels = [{"id": "q", "relevant": ["a"]}]
        for ids in (None, [], ["a"], [["a"], ["b"]], [None], [[""]], [["a", "a"]]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                rankings(labels, {"ids": ids})
        with self.assertRaises(ValueError):
            rankings(labels, {})

    def test_bad_labels_fail(self):
        q = {"id": "q", "relevant": ["a"]}
        for labels in ([], [q, q], [{}], [dict(q, relevant=[])], [dict(q, relevant="a")]):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                rankings(labels, {"ids": [[] for _ in labels]})
