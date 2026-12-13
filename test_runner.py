import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class RunnerTests(unittest.TestCase):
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
