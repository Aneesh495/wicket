"""Calibration and match-level scores require aligned observations."""
import itertools
import pathlib
import sys
import unittest
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from train_models import score_classifier, match_bootstrap_brier, paired_brier_delta, reliability, transition_audit, FEATURES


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

    def test_transition_audit_retains_empty_cohorts_without_inventing_metrics(self):
        features = np.zeros((3, len(FEATURES)))
        features[:, 2] = [10, 10, 14]
        features[:, 4] = [1, 2, 3]
        features[:, 5] = [119, 118, 117]
        p = np.array([.4, .35, .5])
        audit = transition_audit(features, p, np.array([1, 1, 1]), np.array([2026] * 3))
        self.assertEqual(audit["early_dot"]["count"], 1)
        self.assertEqual(audit["early_dot"]["p99_abs_pp"], 5.0)
        self.assertEqual(audit["early_four"]["p99_abs_pp"], 15.0)
        for name in ("middle_dot", "middle_four"):
            self.assertEqual(audit[name], {
                "count": 0, "p95_abs_pp": None, "p99_abs_pp": None,
                "max_abs_pp": None, "wrong_direction_over_half_point": 0,
            })
        empty = transition_audit(features[:0], p[:0], np.array([], dtype=int), np.array([], dtype=int))
        self.assertEqual(len(empty), 4)
        self.assertTrue(all(row["count"] == 0 and row["p99_abs_pp"] is None for row in empty.values()))

    def test_transition_audit_rejects_unaligned_arrays(self):
        features = np.zeros((3, len(FEATURES)))
        ids = np.array([1, 1, 1])
        years = np.array([2026] * 3)
        for f, p, i, y in ((features, [.4, .5], ids, years),
                            (features[:, :3], [.4, .5, .6], ids, years),
                            (features, [.4, np.nan, .6], ids, years),
                            (features, [.4, .5, .6], ids[:2], years)):
            with self.assertRaises(ValueError):
                transition_audit(f, p, i, y)

    def test_seeded_match_bootstrap_is_invariant_to_observation_order(self):
        # Distinct means and unequal match sizes make index-order dependence visible.
        y = np.array([0, 1, 1, 0, 0, 1, 0])
        candidate = np.array([.02, .15, .92, .7, .35, .38, .95])
        previous = np.array([.35, .75, .64, .12, .82, .52, .1])
        ids = np.array([10, 21, 21, 35, 35, 35, 49])
        expected_brier = match_bootstrap_brier(y, candidate, ids, repeats=31)
        expected_delta = paired_brier_delta(y, candidate, previous, ids, repeats=31)
        # Independent explicit cohort means and seeded draw matrix.
        brier_means = np.array([.02**2, ((.15-1)**2+(.92-1)**2)/2,
                                (.7**2+.35**2+(.38-1)**2)/3, .95**2])
        old_means = np.array([.35**2, ((.75-1)**2+(.64-1)**2)/2,
                              (.12**2+.82**2+(.52-1)**2)/3, .1**2])
        sample_ids = np.random.default_rng(42).integers(0, 4, size=(31, 4))
        for actual, means in [(expected_brier,brier_means),(expected_delta,brier_means-old_means)]:
            self.assertEqual(actual, [round(float(v),5) for v in np.quantile(means[sample_ids].mean(axis=1), [.025,.975])])
        for match_order in itertools.permutations(np.unique(ids)):
            order = np.concatenate([np.flatnonzero(ids == match)[::-1] for match in match_order])
            self.assertEqual(match_bootstrap_brier(y[order], candidate[order], ids[order], repeats=31), expected_brier)
            self.assertEqual(paired_brier_delta(y[order], candidate[order], previous[order], ids[order], repeats=31), expected_delta)

    def test_reliability_requires_positive_integral_bin_count(self):
        for bins in (0, -1, 1.5, True):
            with self.subTest(bins=bins):
                with self.assertRaisesRegex(ValueError, "positive integer"):
                    reliability([0, 1], [0., 1.], bins=bins)
        for bins in (1, 2, np.int64(10)):
            result = reliability([0, 1, 0], [0., 1., .5], bins=bins)
            self.assertEqual(sum(row["states"] for row in result), 3)
