import json
import unittest
from pathlib import Path

from check import compare
from report import render_report


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.base = json.loads(Path("examples/baseline.json").read_text(encoding="utf-8"))
        self.candidate = json.loads(Path("examples/candidate.json").read_text(encoding="utf-8"))

    def test_reverse_fixture_fails_and_matches_core_scores(self):
        document, failed = render_report(self.candidate, self.base, 2, .01)
        self.assertTrue(failed)
        self.assertIn("Regression detected", document)
        for old, new in compare(self.candidate, self.base, 2).values():
            for value in (f"{old:.6f}", f"{new:.6f}", f"{new-old:+.6f}"):
                self.assertIn(value, document)

    def test_checked_in_example_is_reproducible(self):
        document, _ = render_report(self.candidate, self.base, 2, .01)
        self.assertEqual(document, Path("examples/visual-report/report.html").read_text(encoding="utf-8"))

    def test_forward_fixture_passes(self):
        document, failed = render_report(self.base, self.candidate, 2, .01)
        self.assertFalse(failed)
        self.assertIn("Within tolerance", document)
        self.assertIn("İstanbul", document)
        self.assertIn("東京", document)
        self.assertIn("القاهرة", document)

    def test_tolerance_boundary_matches_core(self):
        _, failed = render_report(self.candidate, self.base, 2, .26)
        self.assertFalse(failed)

    def test_escapes_untrusted_query_id(self):
        rows = [{"id": "<script>alert(1)</script>", "relevant": ["a"], "retrieved": ["a"]}]
        document, failed = render_report(rows, rows, 1)
        self.assertFalse(failed)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", document)
        self.assertNotIn("<script>", document)

    def test_invalid_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            render_report(self.base, self.candidate, 0)
        with self.assertRaises(ValueError):
            render_report(self.base, self.candidate, 2, float("nan"))
        with self.assertRaises(ValueError):
            render_report(self.base, self.candidate[:1], 2)


if __name__ == "__main__":
    unittest.main()
