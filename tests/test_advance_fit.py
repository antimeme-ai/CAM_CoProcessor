"""Tuning and failure paths use synthetic questionnaires and a single code per B."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts.advance.data import MAX_COST
from scripts.advance.fit import (
    SEEDS,
    Bundle,
    FitData,
    Result,
    Setting,
    choose,
    extra_grid,
    main_grid,
    matched_steps,
    predictive_grid,
    select_setting,
    spectrum,
    train,
    within,
)
from scripts.advance.network import Arm, Training, encode, initial
from scripts.advance.prices import Rows
from tests.test_advance_net import synthetic


def toy():
    g = np.zeros((3, 225, 2), np.uint8)
    g[:, 1] = [1, 2]
    g[0, 16] = [0, 1]
    g[1:, 12] = [0, 1]
    a = synthetic()
    n = a.active.astype(int)
    book = Rows(n, np.zeros((8, 12), int))
    loss = np.array([MAX_COST, 0 * MAX_COST, MAX_COST])
    v = Bundle(
        book,
        book,
        book,
        np.array([4, 3, 2, 0, 1, 1, 0, 0]),
        np.ones((8, 12), int),
        g,
        loss,
        np.zeros((3, 98), int),
        np.zeros(225, bool),
        1,
    )
    totals = np.array(
        [[9, 8, 2, 0, 1, 4, 0, 0], [1, 1, 1, 0, 6, 3, 0, 0], [4, 2, 4, 0, 4, 4, 0, 0]]
    )
    return FitData(v, a.q, a.y, np.ones((3, 2), int), g, totals)


class Rounds(unittest.TestCase):
    def test_select_whole_round(self):
        group = main_grid()
        self.assertEqual(len(group), 45)

        def simulate(q):
            # One seed points in the opposite direction. Two MSE settings
            # and one ranking setting tie over all five seeds.
            base = 5 if q.rate == 2 else (0 if q.seed == 11 else 7)
            total = base if not q.ranking or q.rate == 0 else 0
            return Result(q, total, False, 4.0, 7.0, 3.0, 1.0)

        reports = list(map(simulate, group))
        best = select_setting(reports, Arm.DIRECT)
        self.assertEqual((best.rate, best.ranking, best.aux), (0, False, 0))
        with self.assertRaises(ValueError):
            select_setting(reports[1:], Arm.DIRECT)
        with self.assertRaises(ValueError):
            select_setting(reports + [reports[0]], Arm.DIRECT)
        trial = predictive_grid(best)
        self.assertEqual(len(trial), 90)
        j = select_setting(list(map(simulate, trial)), Arm.JOINT)
        self.assertEqual(j.aux, 1)
        rest = extra_grid(best, j, 3517)
        self.assertEqual(len(rest), 35)
        self.assertEqual(len({s.id for s in group + trial + rest}), 170)
        for setting in rest:
            self.assertEqual(
                setting.steps, 3517 if setting.arm == Arm.EXTENDED else 2400
            )
            self.assertEqual(setting.aux, 1 if setting.arm.auxiliary else 0)
        self.assertEqual(matched_steps([1, 1, 1, 8, 8], [1, 2, 2.001, 2.001, 3]), 4803)
        self.assertEqual(matched_steps([10] * 5, [1] * 5), 2400)
        self.assertEqual(list(SEEDS), [11, 23, 37, 53, 71])

    def test_order_and_paired_training(self):
        data = toy()
        a = Setting(Arm.DIRECT, False, 0, 0, 11, 5)
        b = Setting(Arm.EXTENDED, False, 0, 0, 11, 7)
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            first = train(data, a, base)
            later = train(data, b, base)
            self.assertFalse(first.failed or later.failed)
            with self.assertRaises(FileExistsError):
                train(data, a, base)
            small = np.load(base / str(a.id) / "curve.npy")
            large = np.load(base / str(b.id) / "curve.npy")
            np.testing.assert_array_equal(small, large[:5])
            z = np.load(base / str(a.id) / "student.npz")
            student = tuple(z[k] for k in z)
            self.assertEqual(len(student), 4)
            items = choose(data.bundle, data.tune, student, Arm.DIRECT)
            self.assertEqual(first.total, int(data.actual[np.arange(3), items].sum()))
            np.testing.assert_array_equal(
                choose(data.bundle, data.tune[::-1], student, Arm.DIRECT), items[::-1]
            )
            self.assertTrue(data.bundle.rows.active[items].all())
            data.actual[:] = 0
            np.testing.assert_array_equal(
                choose(data.bundle, data.tune, student, Arm.DIRECT), items
            )
            data.bundle.save(base / "deploy.npz")
            z = Bundle.load(base / "deploy.npz")
            np.testing.assert_array_equal(
                choose(z, data.tune, student, Arm.DIRECT), items
            )

    def test_failed_seed_uses_allowed_code(self):
        with tempfile.TemporaryDirectory() as d:
            data = toy()
            setting = Setting(Arm.JOINT, False, 0, 1, 11, 2)
            bad = initial(11, Arm.JOINT)
            bad.weight[0, 1] = np.nan
            with patch("scripts.advance.fit.initial", return_value=bad):
                result = train(data, setting, Path(d))
            self.assertTrue(result.failed)
            self.assertEqual(result.total, data.actual[:, 1].sum())
            output = Path(d) / str(setting.id)
            self.assertFalse((output / "student.npz").exists())
            np.testing.assert_array_equal(np.load(output / "messages.npy"), [1] * 3)

    def test_score_side_and_trajectory(self):
        data = toy()
        d = data.for_arm(Arm.PRICE)
        self.assertIsInstance(d, Training)
        np.testing.assert_array_equal(d.x, encode(data.bundle.bands))
        np.testing.assert_array_equal(d.y[0], np.ones(12))
        self.assertEqual(d.active.sum(), 12)
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            for arm in (
                Arm.RAW,
                Arm.BLIND,
                Arm.PRICE,
                Arm.FIXED,
                Arm.SPREAD,
                Arm.HISTOGRAM,
                Arm.FULL,
            ):
                s = Setting(arm, False, 0, int(arm.auxiliary), 11, 2)
                self.assertFalse(train(data, s, base).failed)
                model = base / str(s.id)
                self.assertEqual(len(np.load(model / "messages.npy")), 3)
                diag = np.loadtxt(model / "diagnostics.tsv", skiprows=1, ndmin=2)
                self.assertTrue(np.all(diag[diag[:, 0] != 2, 7] == -1))
                if arm == Arm.BLIND:
                    self.assertTrue(
                        np.all(diag[(diag[:, 0] == 2) & (diag[:, 1] == 1), 7] == 0)
                    )

    def test_spoiled_scale(self):
        data = toy()
        data.q.mixed[0, 3, :] = np.nan
        with tempfile.TemporaryDirectory() as d:
            result = train(data, Setting(Arm.RAW, False, 0, 1, 11, 2), Path(d))
            self.assertTrue(result.failed)

    def test_projection_limits(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.npz"
            bundle = toy().bundle
            bundle.c[0] = np.iinfo(np.int64).max
            bundle.save(p)
            with self.assertRaises(ValueError):
                Bundle.load(p)

    def test_timing_limits(self):
        with self.assertRaises(ValueError):
            matched_steps([1, 1, 1, np.nan, 1], [1] * 5)

    def test_constant_columns_and_conditionals(self):
        x = np.tile([0.1, -0.2, 0.3, 0.99], (3, 1))
        w = np.ones(3) / 3
        eig, rank = spectrum(x, w)
        self.assertEqual(rank, 0.0)
        self.assertFalse(eig.any())
        self.assertEqual(within(x, w, np.zeros(3, int)), 0.0)

    def test_spectrum_and_branch_variation(self):
        x = np.array([[1.0, 0.0], [-1.0, 0.0], [0.0, 0.0]])
        w = np.array([0.25, 0.25, 0.5])
        eig, rank = spectrum(x, w)
        np.testing.assert_allclose(eig, [0, 0.5])
        self.assertAlmostEqual(rank, 1)
        _, rank = spectrum(x * 0, w)
        self.assertEqual(rank, 0.0)
        # Weighted average per-coordinate conditional variance.
        self.assertAlmostEqual(within(x, w, np.array([0, 0, 1])), 0.25)
        self.assertEqual(within(x, w, np.array([0, 1, 2])), 0.0)
