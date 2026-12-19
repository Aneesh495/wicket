"""Check that pipeline scripts answer --help and reject unknown arguments without running."""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ("build_database.py", "train_models.py", "build_site_data.py")
OUTPUTS = ("build", "docs/data", "docs/index.html")


def snapshot():
    state = {}
    for name in OUTPUTS:
        path = ROOT / name
        files = sorted(path.rglob("*")) if path.is_dir() else [path]
        for f in files:
            if f.is_file():
                state[str(f)] = (f.stat().st_mtime_ns, f.stat().st_size)
    return state


class PipelineScriptArgumentTests(unittest.TestCase):
    def run_script(self, script, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts" / script), *args],
                              cwd=ROOT, capture_output=True, text=True, timeout=120)

    def test_help_prints_usage_without_running_the_pipeline(self):
        for script in SCRIPTS:
            with self.subTest(script=script):
                before = snapshot()
                result = self.run_script(script, "--help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("usage:", result.stdout)
                self.assertEqual(snapshot(), before)

    def test_unknown_arguments_are_rejected_without_running_the_pipeline(self):
        for script in SCRIPTS:
            for args in (("--bogus",), ("unexpected",)):
                with self.subTest(script=script, args=args):
                    before = snapshot()
                    result = self.run_script(script, *args)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertIn("unrecognized arguments", result.stderr)
                    self.assertEqual(snapshot(), before)


if __name__ == "__main__":
    unittest.main()
