"""A regulation chase must involve exactly the declared match opponents."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from build_database import exclusion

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
