import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from scripts.interventions.driver import (
    check_pass,
    compare_public,
    conflicts,
    fit_score,
    mse,
    verify_counts,
)
from scripts.interventions.learner import Arm
from scripts.interventions.metrics import assess


def public():
    # A pair of wide-or-narrow dilemmas with distinguishable labels but tied features.
    u = np.zeros((6, 9))
    u[3:, 0] = 1.0
    x = np.zeros((2, 12))
    x[:, 0] = 0.25
    return SimpleNamespace(
        keys=np.array([[181, 1, 17], [182, 1, 17]], dtype="u4"),
        sizes=np.array([2, 2]),
        offsets=np.array([0, 3, 6]),
        x=x,
        info=np.array([[i, 1, 0, 1, 1] for i in [3, 6, 9, 3, 6, 9]], dtype="u4"),
        u=u,
    )


class TestInterventionDriver(unittest.TestCase):
    def test_feature_equality_can_make_the_optimum_unselectable(self):
        p = public()
        d = np.array([0, 0, 1, 2, 2, 2])
        result = conflicts(p, d)
        self.assertEqual((result.unique_inputs, result.conflicting_inputs), (2, 1))
        self.assertEqual(result.tied_states, 1)
        self.assertEqual(result.unreachable_1, 2)  # Two physical trials, one state
        self.assertEqual(result.unreachable_2, 2)
        p.u[2] = p.u[3]
        result = conflicts(p, d)
        self.assertEqual((result.unique_inputs, result.conflicting_inputs), (2, 1))
        self.assertEqual(result.tied_states, 0)
        self.assertEqual((result.unreachable_1, result.unreachable_2), (0, 0))

    def test_scalar_error_counts_states_by_physical_exposure(self):
        p = public()
        p.offsets = np.array([0, 1, 6])
        p.sizes = np.array([2, 4])
        d = np.array([1, 4, 4, 4, 4, 4])
        scores = np.zeros(6)
        self.assertEqual(mse(p, d, scores), 0.75)  # (2 × 1/4 + 4 × 1) / 6

    def test_audit_cannot_replace_the_offers_after_predictions(self):
        a, b = public(), public()
        compare_public(a, b)
        for field in ("keys", "x", "u", "offsets", "info"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                b = public()
                getattr(b, field).flat[-1] += 1
                compare_public(a, b)

    def test_same_score_different_probe_fails_and_cost_of_losing_opening_counts(self):
        key = np.array([181, 1, 17])
        info = np.array(
            [[2003, 3, 0, 0, 2], [2004, 0, 0, 0, 2], [2005, 6, 3, 1, 2]],
            dtype=np.uint32,
        )
        rows = np.zeros((3, 16), dtype=np.uint32)
        rows[0, :8] = [1, 1, 3, 4, 141, 2, 1, 235]
        rows[0, 8] = 526052
        rows[0, 12] = 19924708
        rows[1, :8] = [0, 0, 6, 2, 92, 0, 1, 100]
        rows[2, :8] = [2, 2, 0, 2, 138, 0, 2, 0]
        learned = np.array([[2003, 2004, 2005, 0]])
        result = assess(2, 1, info, 2003, 2003, (6, 90), rows[:, :8], learned)
        record = np.array([*key, 3, 2003, 2004, 2003, 2, 335, *rows[0]])
        check_pass(record, key, info, rows, (6, 90), result, 8)
        full = np.array([*key, 3, 0, 0, 2005, 4, 335, *rows[2]])
        check_pass(full, key, info, rows, (6, 90), result, None)
        for i in (0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 17, 21):
            altered = record.copy()
            altered[i] += 1
            with self.subTest(i=i), self.assertRaises(ValueError):
                check_pass(altered, key, info, rows, (6, 90), result, 8)

    def test_an_infinite_tail_invalidates_the_whole_model(self):
        class Broken:
            def score_catalogue(self, x, u, offsets):
                return np.array([4.0, 1.0, 3.0, 1.0, 0.0, np.inf])

        with (
            TemporaryDirectory() as tmp,
            patch("scripts.interventions.driver.fit", return_value=Broken()),
        ):
            status = fit_score(None, public(), Arm.JOINT, 11, Path(tmp))
            self.assertTrue(status.failed)
            self.assertTrue((status.proposals == 0).all())
            self.assertFalse(any(Path(tmp).glob("*.bin")))

    def test_only_zero_support_mass_is_an_independent_identity(self):
        for fold, counts in [
            (2, [4608, 4992, 4976, 2172, 2136]),
            (3, [4032, 4296, 4288, 1836, 1808]),
        ]:
            verify_counts(fold, np.array(counts))
            counts[1] -= 1
            with self.assertRaises(ValueError):
                verify_counts(fold, np.array(counts))

    def test_repeating_after_a_failed_fit_cannot_reuse_old_weights(self):
        from scripts.interventions.__main__ import main

        def fake_run(engine, base, tables, fold, jobs):
            tables.mkdir(exist_ok=True, parents=True)
            (tables / "marker.tsv").write_text("new")

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            old = root / "small"
            (old / "models").mkdir(parents=True)
            weights = old / "models/1311.bin"
            weights.write_bytes(b"old model")
            with (
                patch(
                    "sys.argv",
                    ["interventions", "--small", "--out", tmp, "--engine", __file__],
                ),
                patch("scripts.interventions.__main__.run", side_effect=fake_run),
            ):
                main()
            (marker,) = root.rglob("marker.tsv")
            self.assertTrue(weights.is_file())
            self.assertNotEqual(marker.parent.parent, old)
            self.assertFalse((marker.parent.parent / "models/1311.bin").exists())

    def test_change_in_order_is_different_from_a_change_in_outcome(self):
        from scripts.interventions import driver

        # The first state reverses only the ordering. The second gains a declaration.
        proposed = np.array([[[1, 2], [2, 1]], [[2, 3], [2, 4]]])
        winners = np.array([[1, 1], [2, 4]])
        declared = np.array([[2, 2], [0, 1]])
        sizes = np.array([2, 4])
        self.assertEqual(
            driver.change_counts(sizes, proposed, winners, declared),
            (6, 2, 4, 4, 4, 0, 1),
        )

    def test_missing_fixture_options_cannot_borrow_the_next_goal_outcome(self):
        p = public()
        p.offsets = np.array([0, 0, 6])
        with self.assertRaises(ValueError):
            mse(p, np.arange(6), np.zeros(6))
        with self.assertRaises(ValueError):
            compare_public(p, p)


if __name__ == "__main__":
    unittest.main()
