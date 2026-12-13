import importlib.util
import unittest
from pathlib import Path

from check import compare

spec = importlib.util.spec_from_file_location("replay", Path(__file__).parent / "examples/duplicate-ids/replay.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


search_spec = importlib.util.spec_from_file_location("title_ties", Path(__file__).parent / "examples/duplicate-ids/search.py")
engine = importlib.util.module_from_spec(search_spec)
search_spec.loader.exec_module(engine)


class DuplicateReplayTests(unittest.TestCase):
    def setUp(self):
        self.docs = [{"_id": i, "title": title, "text": body} for i, title, body in
                     [("z", "İ", "same"), ("a", "İ", "same"), ("b", "Other", "same"),
                      ("c", "İ", "same ")]]
        self.labels = [{"query-id": "q" + i, "corpus-id": i, "score": 1} for i in ("z", "b", "c")]

    def test_swap_only_exact_copies(self):
        base, swaps, canonical, control = module.replay(self.docs, self.labels)
        self.assertEqual([r["retrieved"] for r in swaps], [["a"], ["b"], ["c"]])
        self.assertEqual(compare(base, swaps, 10)["ndcg"], (1, 2 / 3))
        self.assertEqual(canonical[0]["relevant"], ["a"])
        self.assertEqual(compare(canonical, control, 10)["ndcg"], (1, 1))
        self.assertEqual(module.replay(self.docs[::-1], self.labels)[1], swaps)

    def test_tie_changes_rank_but_not_recall(self):
        labels = module.replay(self.docs[:2], self.labels[:1])[0]
        a, b = engine.search(self.docs[:2], {"qz": "same"}, labels)
        self.assertEqual(a[0]["retrieved"], ["a", "z"])
        self.assertEqual(b[0]["retrieved"], ["z", "a"])
        self.assertEqual(compare(a, b, 2)["recall"], (1, 1))
        self.assertEqual(compare(a, b, 2)["mrr"], (0.5, 1))

    def test_invalid_labels(self):
        for rows in (self.labels * 2, [dict(self.labels[0], score=0)],
                     [dict(self.labels[0], **{"corpus-id": "missing"})]):
            with self.assertRaises(ValueError):
                module.replay(self.docs, rows)
