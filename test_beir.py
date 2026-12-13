from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check import compare
from examples.beir.export import load_scores, rankings


HERE = Path(__file__).parent / "examples" / "beir"
QRELS = HERE / "qrels.tsv"


class BeirTests(unittest.TestCase):
    def test_trec_judgments_match_beir(self):
        scores = load_scores(HERE / "baseline.run.trec")
        path = HERE / "qrels.trec"
        for grade in (1, 2):
            self.assertEqual(rankings(path, scores, grade, trec=True),
                             rankings(QRELS, scores, grade))
        with self.assertRaisesRegex(ValueError, "header"):
            rankings(path, scores)

    def test_invalid_trec_judgments_report_line(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "qrels"
            for row in ("q 0 d 2", "q d 1", "q 0 other invalid", "q Q0 x 1 2 run"):
                path.write_text("q 0 d 1\n" + row, encoding="utf-8")
                with self.subTest(row=row), self.assertRaisesRegex(ValueError, "line 2"):
                    rankings(path, {}, trec=True)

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
