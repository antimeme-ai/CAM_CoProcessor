"""Post-release physical diagnostics developed on published hand examples."""

import unittest
from types import SimpleNamespace

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.marks.contact import calibrated, patterns
from scripts.marks.fidelity import contrasts, first, last, slices, substitute, swap
from scripts.marks.forecast import Questions
from scripts.marks.grids import make
from tests.marks_examples import paid, patches


def exposure(t, u):
    n = len(t)
    rng = np.random.default_rng(59)
    a = rng.integers(0, 5, (n, 8, 112), dtype=np.int32)
    b = rng.integers(0, 5, (n, 8, 112, 112), dtype=np.int32)
    return SimpleNamespace(
        single_first=a,
        single_completed=np.zeros_like(a),
        first=2 * a,
        completed=a,
        before=a,
        individual=b,
        live=b,
        admitted=3 * b,
        reachable=2 * b,
    )


class Audit(unittest.TestCase):
    def test_numeric_novelty_uses_inputs_only(self):
        bank = make()
        fit = Questions(bank.grid[bank.fold == 1])
        rel = Questions(bank.grid[(bank.fold == 3) & (bank.panel == 1)])
        targets = contrasts(fit.bits, rel.bits)
        self.assertEqual(targets.pair.sum(), 398)
        self.assertEqual(targets.combo.sum(), 250)
        self.assertEqual(targets.rare.sum(), 48)
        self.assertEqual(targets.indexed.sum(), 60)
        self.assertTrue((~targets.rare | targets.combo).all())
        self.assertTrue((~targets.combo | targets.pair).all())
        same(
            np.unique(targets.pattern[targets.rare], return_counts=True),
            [[14, 50, 51], [24, 12, 12]],
        )
        self.assertFalse(targets.rare[:, 1].any())
        for relation in [targets.rare, targets.combo, targets.pair]:
            total = substitute(
                np.zeros((14, 8, 112, 112, 4), np.uint8),
                np.ones((14, 8, 112, 112, 4), np.uint8),
                relation,
            )
            self.assertEqual(total[..., 0].sum(), 1024 * relation.sum())
            for m, r, f, g in zip(*np.where(relation), strict=True):
                self.assertEqual(total[m, 4 * r, 16 * f, 16 * g, 0], 1)
                self.assertEqual(total[m, 4 * r + 3, 16 * f + 15, 16 * g + 15, 0], 1)
        same(
            slices(targets)[1] @ np.ones(1372, int),
            [1372, 398, 250, 48, 974, 1122, 1324, 60, 24, 12, 12],
        )

    def setUp(self):
        self.q = Questions(patches()[0])
        self.t, self.u = calibrated(self.q.bits, paid())
        self.novel = contrasts(self.q.bits[:1], self.q.bits)
        self.ex = exposure(self.t, self.u)

    def test_bad_exposure_axes_and_novelty_type(self):
        from copy import copy
        from dataclasses import replace

        w = copy(self.ex)
        w.reachable = w.reachable.swapaxes(1, 2)
        with self.assertRaises(ValueError):
            last(self.q.bits, self.t, self.u, self.u, w, self.novel)
        w = copy(self.ex)
        w.single_completed = w.single_first + 1
        with self.assertRaises(ValueError):
            first(self.q.bits, self.t, self.t, w)
        with self.assertRaises(ValueError):
            slices(replace(self.novel, rare=self.novel.rare.astype(np.uint8)))

    def test_one_first_record(self):
        got = first(self.q.bits, self.t, self.t, self.ex)
        self.assertEqual(len(got), 5)
        self.assertEqual(got[0, 1], 3 * 896)
        self.assertFalse(got[:, 2:].any())
        bad = self.t.copy()
        bad[1, 2, 36, 0] += 1
        m = first(self.q.bits, bad, self.t, self.ex)
        self.assertEqual(m[0, 2], 1)
        self.assertEqual(m[3, 2], self.ex.first[1, 2, 36])
        self.assertEqual(m[0, 3], 1)
        self.assertEqual(m[0, -1], 1)

    def test_weighted_terminal_errors_and_unavailable(self):
        raw = last(self.q.bits, self.t, self.u, self.u, self.ex, self.novel)
        self.assertEqual(raw[0, 0, 2], 3 * 100352)
        self.assertFalse(raw[:, :, 3:].any())
        # Row x is a hole, not four wrong depths. Row y has a retained endpoint
        # and a wrong reply. All other fields agree.
        got = self.u.copy()
        x = (1, 3, 24, 28)
        got[x] = 255
        y = np.argwhere(self.u[..., 3] > self.u[..., 2])[3]
        y = tuple(y)
        got[y + (3,)] = 0
        z = last(self.q.bits, self.t, got, self.u, self.ex, self.novel)
        same(z[0, 0, 3:9], [1, 1, 0, 0, 0, 1])
        self.assertGreater(z[0, 0, -1], 0)
        self.assertEqual(z[4, 0, 3], self.ex.reachable[x])
        self.assertEqual(z[4, 0, 4], self.ex.reachable[y])
        self.assertEqual(z[2, 0, 2], self.ex.live.sum())
        for i in [1, 2, 3]:
            same(z[:, 0, 2:], z[:, i, 2:] + z[:, i + 3, 2:])
        bad = got.copy()
        bad[x + (2,)] = 0
        with self.assertRaises(ValueError):
            last(self.q.bits, self.t, bad, self.u, self.ex, self.novel)

    def test_true_endpoint_and_minimum_control(self):
        p = patterns(self.q.bits)
        for mask, option in [
            (p % 4 == 2, "forget_minimum"),
            (p % 4 == 3, "forget_endpoint"),
        ]:
            _, z = calibrated(self.q.bits, paid(), **{option: True})
            same(substitute(self.u, z, mask), self.u)
        with self.assertRaises(ValueError):
            substitute(self.u, self.u, p.astype(np.uint8))

    def test_malformed_swaps(self):
        every = np.broadcast_to((np.arange(112) + 16) % 112, self.t.shape[:3])
        bad = self.u.copy()
        bad[0, 0, 10, 5, 2] = 255
        for wrong in [self.u[:1], self.u[..., :1], bad]:
            with self.assertRaises(ValueError):
                swap(every, self.t, self.u, self.t, self.u, wrong, self.ex)
        with self.assertRaises(ValueError):
            swap(every, self.t, self.u, self.t[..., :1], self.u, self.u, self.ex)

    def test_first_floor_above_request(self):
        x = self.t.copy()
        x[0, 0, 0] = 16 * self.q.bits[0, 0, 0]
        row = first(self.q.bits, x, self.t, self.ex)[0]
        self.assertEqual(row[-2], 1)
        self.assertEqual(row[-1], 0)

    def test_equal_mark_different_live_prefix(self):
        from scripts.marks import reach

        q = self.q
        w = reach.weights(self.t, self.u, q.caps, q.needs, q.index)
        i = int(q.index[1])  # Far, first witness requests three and four
        same(self.t[i, 2, 2], self.t[i, 2, 3])
        same(self.u[i, 2, 3, 8], [0, 0, 6, 6])
        same(self.u[i, 2, 2, 8], self.u[i, 2, 3, 8])
        donor = np.broadcast_to(np.arange(112), self.t.shape[:3]).copy()
        donor[i, 2, [2, 3]] = [3, 2]
        corrupted = self.u.copy()
        corrupted[i, 2, 3, 8, 3] = 7
        altered = corrupted.copy()
        altered[i, 2, [2, 3]] = corrupted[i, 2, [3, 2]]
        row = swap(donor, self.t, self.u, self.t, corrupted, altered, w)[0]
        same(row[[1, 2, 3, 4, 5, 8, 9]], [2, 2, 2, 1, 1, 9, 5])

    def test_swaps_only_in_a_real_class(self):
        every = np.broadcast_to((np.arange(112) + 16) % 112, self.t.shape[:3])
        z = swap(every, self.t, self.u, self.t, self.u, self.u, self.ex)
        self.assertEqual(z[0, 1], len(self.t) * 896)
        self.assertEqual(z[0, 1], z[1:4, 1].sum())
        self.assertEqual(z[0, 1], z[4:6, 1].sum())
        self.assertGreater(z[1, 1], 0)
        self.assertGreater(z[2, 1], 0)
        self.assertFalse(z[0, [2, 3, 4, 5, 7, 8, 9]].any())
        self.assertEqual(z[0, 6], self.ex.reachable.sum())
        alias = np.broadcast_to(np.arange(112), every.shape).copy()
        alias[0, 3, :2] = [1, 0]
        same(self.t[0, 3, 0], self.t[0, 3, 1])
        changed = self.u.copy()
        changed[0, 3, 1, 4, 0] += 1
        result = swap(alias, self.t, self.u, self.t, self.u, changed, self.ex)
        same(result[:, 1], [2, 0, 2, 0, 2, 0])
        self.assertEqual(result[0, 2], 1)
        self.assertEqual(result[0, 3], 1)
        self.assertEqual(result[0, 5], 1)
        alias[0, 3, 1] = 1
        with self.assertRaises(ValueError):
            swap(alias, self.t, self.u, self.t, self.u, changed, self.ex)
