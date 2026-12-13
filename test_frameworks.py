import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as Item

from check import compare
from examples.frameworks.export import haystack, llama_index, save


class FrameworkTests(unittest.TestCase):
    def test_same_rank_and_no_passages(self):
        label = Item(id="東京", content="private")
        a = haystack("q", [label], [Item(id="other"), label])
        b = llama_index("q", Item(expected_ids=["東京"], retrieved_ids=["other", "東京"], query="private"))
        self.assertEqual(a, b)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "run.json")
            save([a], path)
            self.assertNotIn("private", path.read_text())
            self.assertEqual(compare(json.loads(path.read_text()), [b], 2)["mrr"], (0.5, 0.5))

    def test_empty_results(self):
        a = haystack("q", [Item(id="x")], [])
        b = llama_index("q", Item(expected_ids=["x"], retrieved_ids=[]))
        self.assertEqual(compare([a], [b], 1)["recall"], (0, 0))
