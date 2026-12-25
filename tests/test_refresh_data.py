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
from build_database import exclusion


class RefreshArchiveTests(unittest.TestCase):
    def run_fixture(self, repeat=None, invalid_date=None, invalid_match=None):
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
                    content = match
                    if index == 999 and invalid_date is not None:
                        content = json.loads(match)
                        content["info"]["dates"] = [invalid_date]
                        content = json.dumps(content)
                    if index == 999 and invalid_match is not None:
                        content = invalid_match
                    fixture.writestr(f"{index}.json", content)
                if repeat:
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", UserWarning)
                        fixture.writestr(repeat, match if repeat.endswith(".json") else "duplicate")
            with patch.object(refresh_data, "ROOT", root):
                if repeat or invalid_date is not None or invalid_match is not None:
                    error = (f"Duplicate archive member: {repeat}" if repeat else
                             r"Invalid match date in 999\.json" if invalid_date is not None else
                             r"Invalid match record in 999\.json")
                    with self.assertRaisesRegex(ValueError, error):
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

    def test_invalid_calendar_dates_do_not_replace_the_snapshot(self):
        for value in ("2026-02-30", "20261218", 20261218):
            with self.subTest(value=value):
                self.run_fixture(invalid_date=value)

    def test_structurally_invalid_match_leaves_snapshot_untouched(self):
        missing_innings = {
            "info": {"event": {"name": "Indian Premier League"},
                     "dates": ["2020-10-01"]},
            "meta": {"data_version": "1.1.0"},
        }
        for value in ("{bad json", "[]", json.dumps(missing_innings),
                      json.dumps({**missing_innings, "innings": {}})):
            with self.subTest(value=value):
                self.run_fixture(invalid_match=value)

    def test_unique_matches_refresh_the_snapshot(self):
        self.run_fixture()


class ChaseEligibility(unittest.TestCase):
    def test_innings_team_must_match_declared_opponents(self):
        info={"teams":["A","B"],"outcome":{"winner":"B"}}
        for first,second in (("C","B"),("A","C"),("A","A"),("C","D")):
            innings=[{"team":first},{"team":second,"target":{"runs":101,"overs":20}}]
            with self.subTest(first=first,second=second):
                self.assertEqual(exclusion(info,innings,100,101),"invalid_innings_teams")
        for first,second in (("A","B"),("B","A")):
            innings=[{"team":first},{"team":second,"target":{"runs":101,"overs":20}}]
            self.assertIsNone(exclusion(info,innings,100,101))

    def test_duplicate_declared_team_is_not_regulation_match(self):
        info={"teams":["A","A"],"outcome":{"winner":"A"}}
        innings=[{"team":"A"},{"team":"B","target":{"runs":101,"overs":20}}]
        self.assertEqual(exclusion(info,innings,100,101),"invalid_innings_teams")


if __name__ == "__main__":
    unittest.main()
