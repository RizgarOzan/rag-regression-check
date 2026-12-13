import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from check import compare
from examples.csv.export import convert

ROOT = Path(__file__).parent / "examples"
SPEC = importlib.util.spec_from_file_location("search", ROOT / "docs-search/search.py")
search = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(search)


class Examples(unittest.TestCase):
    def test_csv(self):
        a, b = convert(ROOT / "csv/search.csv")
        self.assertEqual(compare(a, b, 1)["recall"], (0.0, 1.0))

    def test_bad_rank_or_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "hits.csv")
            header = "query_id,document_id,relevant,baseline_rank,candidate_rank\n"
            for bad in ("q,x,1,2,1", "q,x,0,1,1", "q,x,1,1,1\nq,y,0,1,2", "q,x,1,1,1\nq,x,1,2,2"):
                path.write_text(header + bad)
                with self.assertRaises(ValueError):
                    convert(path)

    def test_documentation(self):
        labels = json.loads((ROOT / "docs-search/queries.json").read_text(encoding="utf8"))
        rows = search.rank(ROOT, labels, 3)
        self.assertEqual(len(rows), 4)
        self.assertEqual(compare(rows, rows, 1)["recall"], (1, 1))

    def test_missing_document_and_empty_hits(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            labels = [{"id": "q", "query": "missing", "relevant": ["a.md"]}]
            with self.assertRaises(ValueError):
                search.rank(folder, labels, 3)
            (folder / "a.md").write_text("# Welcome")
            self.assertEqual(search.rank(folder, labels, 3)[0]["retrieved"], [])
