"""Verify local IPL archive refreshes without touching the real snapshot."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import warnings
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import refresh_data


class RefreshArchiveTests(unittest.TestCase):
    def run_fixture(self, repeat=None):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            matches = root / "json"
            matches.mkdir()
            previous = matches / "9999.json"
            previous.write_text("previous snapshot")
            manifest = root / "data_manifest.json"
            manifest.write_text("previous manifest")
            archive = root / "fixture.zip"
            match = json.dumps({
                "info": {"event": {"name": "Indian Premier League"},
                         "dates": ["2020-10-01"]},
                "meta": {"data_version": "1.1.0"},
                "innings": [],
            })
            with ZipFile(archive, "w") as fixture:
                fixture.writestr("README.txt", "fixture")
                for index in range(1000):
                    fixture.writestr(f"{index}.json", match)
                if repeat:
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", UserWarning)
                        fixture.writestr(repeat, match if repeat.endswith(".json") else "duplicate")
            with patch.object(refresh_data, "ROOT", root):
                if repeat:
                    with self.assertRaisesRegex(ValueError, f"Duplicate archive member: {repeat}"):
                        refresh_data.refresh(archive)
                    self.assertEqual(previous.read_text(), "previous snapshot")
                    self.assertEqual(manifest.read_text(), "previous manifest")
                else:
                    result = refresh_data.refresh(archive)
                    self.assertEqual(result["matches"], 1000)
                    self.assertEqual(len(list(matches.glob("*.json"))), 1000)
                    self.assertFalse(previous.exists())

    def test_duplicate_match_members_do_not_inflate_the_snapshot(self):
        self.run_fixture(repeat="0.json")

    def test_duplicate_readme_is_not_silently_selected(self):
        self.run_fixture(repeat="README.txt")

    def test_unique_matches_refresh_the_snapshot(self):
        self.run_fixture()


if __name__ == "__main__":
    unittest.main()
