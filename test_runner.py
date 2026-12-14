import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class RunnerTests(unittest.TestCase):
    def report(self, before, after, show="true"):
        def rows(ranks):
            return [{"id": f"secret-{i}", "relevant": ["private"],
                     "retrieved": ["miss"] * (r == 2) + (["private"] if r else [])}
                    for i, r in enumerate(ranks)]

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = dict(os.environ, BASELINE=str(root / "base"), CANDIDATE=str(root / "new"),
                       CUTOFF="2", LIMIT="0", GITHUB_OUTPUT=str(root / "out"),
                       GITHUB_STEP_SUMMARY=str(root / "summary"), SHOW_REGRESSIONS=show)
            (root / "base").write_text(json.dumps(rows(before)))
            (root / "new").write_text(json.dumps(rows(after)[::-1]))
            result = subprocess.run([sys.executable, "-I", "check.py"], env=env,
                                    capture_output=True, text=True)
            summary = (root / "summary").read_text(encoding="utf8")
            self.assertEqual(result.stdout.strip(), summary.strip())
            self.assertNotIn("secret", summary)
            self.assertNotIn("private", summary)
            return result.returncode, summary, (root / "out").read_text()

    def test_hidden_drop_preserves_aggregate_result(self):
        old, new = [2, 1], [1, 2]
        code, report, output = self.report(old, new)
        self.assertEqual(code, 0)
        self.assertIn("| 2 | 1 | 2 | -0.369070 |", report)
        self.assertNotIn("\n| 1 |", report)
        self.assertEqual(self.report(old, new, "false"), (0, report.split("\n\n###")[0] + "\n", output))

    def test_five_largest_drops_use_baseline_order_for_ties(self):
        code, report, _ = self.report([1] * 7, [2, 0, 0, 0, 0, 0, 0])
        self.assertEqual(code, 1)
        self.assertEqual(report.splitlines()[-5:], [
            f"| {i} | 1 | no hit | -1.000000 |" for i in range(2, 7)])

    def test_no_drops(self):
        self.assertIn("No per-query nDCG drops", self.report([0], [1])[1])

    def test_threshold_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for limit, expected in (("0.26", 0), ("0.21", 1), ("0", 1), ("NaN", 2), ("-1", 2)):
                with self.subTest(limit=limit):
                    output = Path(tmp, limit)
                    env = dict(os.environ, BASELINE="examples/candidate.json",
                               CANDIDATE="examples/baseline.json", LIMIT=limit, CUTOFF="2",
                               GITHUB_OUTPUT=str(output), GITHUB_STEP_SUMMARY=tmp + "/report")
                    result = subprocess.run([sys.executable, "-I", "check.py"], env=env,
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, expected, result.stderr)
                    if expected != 2:
                        self.assertIn("regressed=" + str(bool(expected)).lower(), output.read_text())
                        self.assertIn("mrr-delta=-0.166666666667", output.read_text())

    def test_invalid_lists_report_location_without_ids(self):
        query, doc = "private-query", "private-document"
        rows = [{"id": "first", "relevant": ["a"], "retrieved": []},
                {"id": query, "relevant": [doc], "retrieved": [doc]}]
        with tempfile.TemporaryDirectory() as tmp:
            valid, invalid = Path(tmp, "valid.json"), Path(tmp, "invalid.json")
            valid.write_text(json.dumps(rows), encoding="utf8")
            for role, field, values in (
                ("candidate", "retrieved", [doc, doc]),
                ("baseline", "relevant", [doc, ""]),
                ("candidate", "relevant", []),
            ):
                with self.subTest(role=role, field=field):
                    bad = [rows[0], {**rows[1], field: values}]
                    invalid.write_text(json.dumps(bad, indent=2), encoding="utf8")
                    env = dict(os.environ, BASELINE=str(valid), CANDIDATE=str(valid),
                               LIMIT="0", CUTOFF="2", GITHUB_OUTPUT=tmp + "/output",
                               GITHUB_STEP_SUMMARY=tmp + "/report")
                    env[role.upper()] = str(invalid)
                    result = subprocess.run([sys.executable, "-I", "check.py"], env=env,
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(f"{role} row 2", result.stderr)
                    self.assertIn(field, result.stderr)
                    for stream in (result.stdout, result.stderr):
                        self.assertNotIn(query, stream)
                        self.assertNotIn(doc, stream)
