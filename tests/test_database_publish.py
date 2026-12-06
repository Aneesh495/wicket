"""A rebuild must not claim temporary files it did not create."""

from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_database


class DatabasePublishTests(unittest.TestCase):
    def test_failed_rebuild_keeps_previous_database_and_unrelated_scratch(self):
        with TemporaryDirectory() as root:
            root = Path(root)
            (root / "json").mkdir()
            (root / "data_manifest.json").write_text(json.dumps({"matches": 1, "deliveries": 0}))
            destination = root / "matches.db"
            with closing(sqlite3.connect(destination)) as previous:
                previous.execute("CREATE TABLE preserved (id INTEGER)")
                previous.execute("INSERT INTO preserved VALUES (99)")
                previous.commit()
            unrelated = destination.with_suffix(".tmp.sqlite")
            unrelated.write_bytes(b"not a file owned by this rebuild")

            with patch.object(build_database, "ROOT", root):
                with self.assertRaises(AssertionError):
                    build_database.build_database(destination)

            with closing(sqlite3.connect(destination)) as live:
                self.assertEqual(live.execute("SELECT id FROM preserved").fetchall(), [(99,)])
            self.assertEqual(unrelated.read_bytes(), b"not a file owned by this rebuild")
            self.assertEqual({p.name for p in root.iterdir()},
                             {"matches.db", "matches.tmp.sqlite", "data_manifest.json", "json"})
