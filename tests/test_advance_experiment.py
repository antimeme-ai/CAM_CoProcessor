"""Frozen material and tuning bookkeeping without any real forecasts."""

import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.advance.experiment import check_prefix, freeze, report_round, selected
from scripts.advance.fit import (
    FitData,
    Result,
    arrays,
    extra_grid,
    main_grid,
    predictive_grid,
    select_setting,
)
from scripts.advance.network import Arm, initial
from tests.test_advance_fit import toy


class Frozen(unittest.TestCase):
    def test_selection_and_export(self):
        def simulate(q):
            return Result(q, 2 - q.rate, False, 0.5, 1.0, 0.1, 0.2)

        results = list(map(simulate, main_grid()))
        base = select_setting(results, Arm.DIRECT)
        results.extend(map(simulate, predictive_grid(base)))
        joint = select_setting(results, Arm.JOINT)
        results.extend(map(simulate, extra_grid(base, joint, 3000)))
        final = selected(results)
        self.assertEqual(len(final), 75)
        self.assertEqual(len({s.setting.model for s in final}), 75)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "deploy").mkdir()
            (root / "runs").mkdir()
            toy().save(root)
            a = FitData.load(root)
            np.testing.assert_array_equal(a.q.cold, toy().q.cold)
            report_round(root, results, 3)
            for record in final:
                s = record.setting
                path = root / "runs" / str(s.id)
                path.mkdir()
                if s.arm == Arm.RAW and s.seed == 71:
                    record.failed = True
                    continue
                params = initial(s.seed, s.arm)
                np.savez(path / "student.npz", *params[:4])
                np.savez(path / "weights.npz", *params)
            freeze(root, final)
            ready = root / "deploy"
            self.assertEqual(len(list(ready.iterdir())), 76)
            self.assertFalse((ready / "471.npz").exists())
            saved = arrays(ready / "311.npz")
            self.assertEqual(len(saved), 4)
            self.assertEqual(sum(m.size for m in saved), 29096)
            self.assertTrue((ready / "selected.tsv").exists())
            self.assertFalse((ready / "questions.npz").exists())

    def test_reject_altered_trajectory(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a", Path(d) / "b"
            a.mkdir()
            b.mkdir()
            small = np.arange(128, dtype=float).reshape(16, 8)
            large = np.vstack([small, small])
            np.save(a / "curve.npy", small)
            np.save(b / "curve.npy", large)
            check_prefix(a, b, 16)
            large[7, 1] += 1e-10
            np.save(b / "curve.npy", large)
            with self.assertRaises(ValueError):
                check_prefix(a, b, 16)
