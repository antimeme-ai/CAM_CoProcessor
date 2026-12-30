"""Independent check of tuning and the signed payment of a proposed price."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.marks import selection as s
from scripts.marks.train import SEEDS


class Selection(unittest.TestCase):
    def setUp(self):
        rows = []
        models = []
        for seed in SEEDS:
            rows.append([0, 0, seed, 0, 4900, 0, 0])
            for arm in range(1, 14):
                source = arm if arm <= 10 else [2, 4, 8][arm - 11]
                steps = (9800 if arm <= 4 else 4900) if arm <= 10 else 11 + arm
                for rate in range(1, 4):
                    # An exceptional run wins the mean despite four paired losses.
                    leader = (
                        (100 if seed == 11 else -3) if arm == 1 and rate == 2 else 0
                    )
                    rows.append(
                        [arm, source, seed, rate, steps, 0, 30 + leader + int(arm == 8)]
                    )
                models.append([arm, source, seed, 2 if arm == 1 else 1, steps, 0, 0])
        self.f = np.array(rows)[::-1]
        self.m = np.array(models)
        self.b = np.array([[11, 2, 22, 0], [12, 4, 23, 0], [13, 8, 24, 0]])

    def test_equal_rate_paired_results(self):
        audit, pair = s.selection(self.f, self.m, self.b)
        self.assertEqual(len(audit), 39)
        same(np.asarray(audit)[1], [1, 1, 2, 9800, 5, 0, 238, 1])
        same(pair, [[1, 0, 0, 5, 0], [2, 88, 1, 0, 4], [3, 0, 0, 5, 0]])
        # A complete tie among Direct sources uses the lowest source number.
        f = self.f.copy()
        f[f[:, 0] == 8, 6] -= 1
        with self.assertRaises(ValueError):
            s.selection(f, self.m, self.b)

    def test_duplicate_row_bad_selection_or_budget(self):
        for i, j, z in [(0, 2, 11), (0, 3, 2), (0, 4, 0), (0, 5, 1)]:
            m = self.m.copy()
            if m[i, j] == z:
                z = 23
            m[i, j] = z
            with self.assertRaises(ValueError):
                s.selection(self.f, m, self.b)
        with self.assertRaises(ValueError):
            s.selection(np.concatenate([self.f[1:], self.f[1:2]]), self.m, self.b)
        with self.assertRaises(ValueError):
            s.selection(self.f, self.m, self.b[:2])

    def test_failed_inputs(self):
        for arm, rate in [(0, 0), (1, 2), (4, 1), (8, 1)]:
            f, m, b = self.f.copy(), self.m.copy(), self.b.copy()
            f[(f[:, 0] == arm) & (f[:, 2] == 11) & (f[:, 3] == rate), 5] = 1
            m[(m[:, 0] == arm) & (m[:, 2] == 11), 5] = 1
            with self.assertRaises(ValueError):
                s.selection(f, m, b)

    def test_messages(self):
        scores = np.array(
            [[0, 1, 2, 4, 5, 6, 7], [10, 11, 12, 14, 15, 16, 17]], np.int64
        )
        weights = np.array([3, 5])
        with TemporaryDirectory() as d:
            f = Path(d) / "row"
            f.write_bytes(bytes([7, 4]))
            same(s.check(f, scores, weights, 91), [7, 4])
            with self.assertRaises(ValueError):
                s.check(f, scores, weights, 92)
            for raw in [[7, 3], [7, 4, 1], [7], [0, 255]]:
                f.write_bytes(bytes(raw))
                with self.assertRaises(ValueError):
                    s.check(f, scores, weights, 91)
