"""Calibration and match-level scores require aligned observations."""
import pathlib
import sys
import unittest
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from train_models import score_classifier, match_bootstrap_brier, paired_brier_delta, reliability


class ScoreAlignmentTests(unittest.TestCase):
    def test_mismatched_match_ids_or_paired_scores_are_not_truncated(self):
        y=np.array([0, 1, 1])
        p=np.array([.1,.7,.9])
        for check in (
            lambda: score_classifier(y,p,[1,1]),
            lambda: match_bootstrap_brier(y,p,[1,1]),
            lambda: paired_brier_delta(y,p,[.2,.6],[1,1,2]),
            lambda: reliability(y,p[:1]),
        ):
            with self.assertRaises(ValueError):
                check()

    def test_valid_scores_keep_match_and_state_dimensions(self):
        y=np.array([0,1,1])
        p=np.array([.1,.7,.9])
        score=score_classifier(y,p,[1,1,2])
        self.assertEqual(score["states"],3)
        self.assertEqual(score["matches"],2)
        self.assertAlmostEqual(score["brier"],.03667)
        self.assertAlmostEqual(score["match_weighted_brier"],.03)
        self.assertEqual(sum(row["states"] for row in reliability([0,1],[0.,1.])),2)
        for invalid in ([.1,np.nan,.9],[.1,1.1,.9]):
            with self.assertRaises(ValueError):
                score_classifier(y,invalid,[1,1,2])

    def test_auc_preserves_probability_order_near_endpoints(self):
        # Distinct probabilities stay distinct for ranking. Clipping is
        # a log-loss policy, not a threshold for discriminability.
        for p in ([0., 1e-6], [1. - 1e-6, 1.]):
            self.assertEqual(score_classifier([0, 1], p, [1, 2])["auc"], 1.)
            self.assertEqual(score_classifier([1, 0], p, [1, 2])["auc"], 0.)
        self.assertEqual(score_classifier([0, 1], [0., 0.], [1, 2])["auc"], .5)
        self.assertEqual(score_classifier([0, 1], [0., 1.], [1, 2])["brier"], 0.)
        self.assertEqual(score_classifier([0, 1], [0., 1.], [1, 2])["ece_10"], 0.)
