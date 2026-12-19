"""refresh_data should report a bad local archive without a traceback."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "refresh_data.py"


def run_refresh(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )


class RefreshArchiveErrorTests(unittest.TestCase):
    def assert_clean(self, result: subprocess.CompletedProcess[str], needle: str) -> None:
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertTrue(result.stderr.startswith("refresh_data: "), result.stderr)
        self.assertIn(needle, result.stderr)

    def test_missing_archive(self) -> None:
        result = run_refresh("--archive", "/tmp/wicket-missing-archive.zip")
        self.assert_clean(result, "No such file or directory")

    def test_archive_that_is_not_a_zip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "not-a-zip.zip"
            path.write_text("not a zip\n")
            result = run_refresh("--archive", str(path))
        self.assert_clean(result, "File is not a zip file")

    def test_archive_path_that_is_a_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = run_refresh("--archive", tmp)
        self.assert_clean(result, "Is a directory")


if __name__ == "__main__":
    unittest.main()
