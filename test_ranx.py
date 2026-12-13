from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "examples" / "ranx" / "ranx-results"


class RanxExampleTests(unittest.TestCase):
    def test_saved_runs_pass_forward_and_fail_in_reverse(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in ("baseline", "candidate"):
                result = subprocess.check_output([
                    sys.executable, ROOT / "examples/beir/export.py", "--trec-qrels",
                    DATA / "qrels.trec", DATA / f"{name}.trec",
                ])
                (folder / name).write_bytes(result)

            for old, new, code in (("baseline", "candidate", 0), ("candidate", "baseline", 1)):
                with self.subTest(baseline=old):
                    output = folder / f"{old}.out"
                    env = dict(os.environ, BASELINE=str(folder / old), CANDIDATE=str(folder / new),
                               CUTOFF="1", LIMIT="0", GITHUB_OUTPUT=str(output),
                               GITHUB_STEP_SUMMARY=str(folder / "summary"))
                    run = subprocess.run([sys.executable, "-I", ROOT / "check.py"],
                                         env=env, capture_output=True, text=True)
                    self.assertEqual(run.returncode, code, run.stderr)
                    values = dict(line.split("=") for line in output.read_text().splitlines())
                    self.assertEqual(values["regressed"], "true" if code else "false")
                    self.assertEqual(float(values["recall-delta"]), -0.5 if code else 0.5)
