from pathlib import Path
import unittest

from check import compare
from examples.beir.export import load_scores, rankings


HERE = Path(__file__).parent / "examples" / "beir"
QRELS = HERE / "qrels.tsv"


class BeirTests(unittest.TestCase):
    def test_trec_ties_missing_query_and_json_comparison(self):
        before = rankings(QRELS, load_scores(HERE / "baseline.run.trec"))
        after = rankings(QRELS, load_scores(HERE / "candidate.json"))
        self.assertEqual(before[0]["retrieved"], ["paper-c", "paper-a", "paper-b"])
        self.assertEqual(before[1]["retrieved"], [])
        self.assertEqual(after[1]["retrieved"], ["文書"])
        metrics = compare(before, after, 2)
        self.assertEqual(metrics["recall"], (0.25, 1.0))
        self.assertEqual(metrics["mrr"], (0.25, 1.0))

    def test_threshold_changes_only_the_judgments(self):
        scores = {"q1": {"paper-b": 1.0}}
        self.assertEqual(rankings(QRELS, scores)[0]["relevant"], ["paper-a", "paper-b"])
        row = rankings(QRELS, scores, 2)[0]
        self.assertEqual(row["relevant"], ["paper-a"])
        self.assertEqual(row["retrieved"], ["paper-b"])
        for grade in (0, 3):
            with self.assertRaises(ValueError):
                rankings(QRELS, scores, grade)

    def test_reject_summary_wrong_split_and_invalid_scores(self):
        for scores in ({"ndcg": {"NDCG@10": 1}}, {"q3": {}}, {"q1": {"a": float("nan")}},
                       {"q1": {"a": True}}, {"q1": ["a"]}):
            with self.subTest(scores=scores), self.assertRaises(ValueError):
                rankings(QRELS, scores)
