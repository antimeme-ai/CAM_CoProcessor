"""Independent values from actual leaves, hand scores and input-only ties."""

import os
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.advance.data import LEAVES, MASKS, SIZE, Menu, table
from scripts.marks.contact import calibrated, patterns
from scripts.marks.grids import compile_grid, make
from scripts.marks.search import menu
from scripts.marks.value import (
    ACTIVE,
    Local,
    codes,
    columns,
    fit_rows,
    inputs,
    key,
    matrix_scores,
    nearest,
    normalized,
    rounded,
    weights,
)
from tests.marks_examples import paid, patches


class Prices(unittest.TestCase):
    def test_no_spread_at_rounded_mean(self):
        with self.assertRaises(ValueError):
            normalized(np.full((1, 7), 0.1, np.float32), np.ones(1, int))

    def test_projection_stays_integer(self):
        q = matrix_scores(
            np.zeros((1, 21), np.int64), np.uint64(1024), population=np.uint64(768)
        )
        self.assertEqual(q.dtype, np.int64)

    def test_local_rejects_missing_or_negative_first(self):
        bits = patches()[3][:2]
        t, u = calibrated(bits, paid())
        learned = Local.fit(bits, t, u)
        q = t.astype(np.int16)
        q[0, 0, 0, 3] = -1
        for bad in (t[:1], q, np.full_like(t, 255)):
            with self.subTest(sample=bad.shape), self.assertRaises(ValueError):
                learned.answers(bits, bad)

    def test_exact_hand_and_rotated_answer(self):
        _, _, _, bits, caps = patches()
        t, u = calibrated(bits, paid())
        needs = np.tile(np.array([5, 2], np.uint8), (5, 1))
        if not Path(os.getenv("CAM_MARKS", "target/release/cam-marks")).exists():
            self.skipTest("build cam-marks")
        d = menu(t, u, caps, needs).count
        same(codes(matrix_scores(d)), [6, 6, 0, 2, 0])
        base = d[2].astype(int)
        adjusted = base + np.arange(3)[:, None] * np.isin(MASKS, [17, 255])
        score = matrix_scores(adjusted) - 768 * 8
        same(score[:, [0, 2, 5]], [[543, 433, 542], [556, 529, 569], [569, 625, 596]])
        same(codes(score), [0, 6, 2])
        same(ACTIVE, [0, 1, 2, 4, 5, 6, 7])
        same(codes(np.zeros((2, 7))), [0, 0])

    @unittest.skipUnless(
        os.environ.get("CAM_ADVANCE"),
        "use the original fitting A bank for explicit trials",
    )
    def test_projection_by_actual_leaves(self):
        bank = Menu(table(Path(os.environ["CAM_ADVANCE"]) / "fit/a.tsv", 14))
        winners = bank.select(fit_rows())[:, ACTIVE]
        self.assertEqual(len(winners), 768)
        current = np.take_along_axis(bank.r, winners, axis=1).sum(axis=0)
        visits = np.zeros((7, 21), int)
        for i, col in enumerate(winners.T):
            for p in col:
                for m in set(LEAVES[p]):
                    visits[i, np.where(MASKS == m)[0][0]] += 1
        z = np.random.default_rng(1083).integers(SIZE + 1, size=(97, 21))
        z[0] = 0
        z[0, ~(SIZE == 1)] = SIZE[~(SIZE == 1)]
        for scale in (1, 1024):
            cut = z * scale
            if scale > 1:
                cut[3:] = np.random.default_rng(3).integers(
                    scale * SIZE + 1, size=cut[3:].shape
                )
            same(matrix_scores(cut, scale), current * scale + cut @ visits.T)
        same(columns().shape, (7, 13))

    def test_clip_and_tie(self):
        fractions = (
            np.tile(np.array([-2.5, 0.5, 1.5, 2.5, 1023.5, 2048, 33], np.float32), 3)[
                None, :
            ]
            / 1024
        )
        same(
            rounded(fractions), SIZE * np.tile([0, 0, 2, 2, 1024, 1024, 33], 3)[None, :]
        )
        with self.assertRaises((ValueError, FloatingPointError)):
            rounded(np.full((1, 21), np.nan))
        with self.assertRaises(ValueError):
            matrix_scores(np.full((1, 21), 2))
        with self.assertRaises(ValueError):
            normalized(np.zeros((2, 7)), np.ones(2, int))
        y = np.arange(21).reshape(3, 7) ** 2
        w = np.array([5, 2, 9])
        target = normalized(y, w)
        self.assertEqual(target.dtype, np.float32)
        replicated = np.repeat(y, w, axis=0)
        scale = np.std(replicated - replicated.mean(axis=1, keepdims=True))
        np.testing.assert_allclose(
            target, (y - y.mean(axis=1, keepdims=True)) / scale, atol=1e-6
        )


class InputPrices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = make()
        cls.fit = b.take(b.fold == 1)
        cls.tune = b.take(b.fold == 2)
        cls.tests = b.take((b.fold == 3) & (b.panel <= 2))
        cls.fc = compile_grid(cls.fit.grid)
        cls.testc = compile_grid(cls.tests.grid)

    def test_balanced_prior(self):
        for batch, unit in [(self.fit, 89856), (self.tune, 62208)]:
            weights0 = weights(batch)
            for panel in [1, 2]:
                where = batch.panel == panel
                self.assertEqual(weights0[where].sum(), unit)
                groups, ix = np.unique(batch.group[where], return_inverse=True)
                same(np.bincount(ix, weights=weights0[where]), unit // len(groups))

    def test_no_hidden_decision_metadata(self):
        k = key(self.fc)
        x = inputs(self.fc)
        self.assertEqual(x.shape, (4744, 254))
        self.assertEqual(x.dtype, np.float32)
        same(x[:, :238], self.fc.bits.reshape(len(x), -1))
        same(x[:, 238:252] * 16, self.fc.caps.reshape(len(x), -1))
        same(x[:, 252:] * 16, self.fc.needs)
        same(x * 16, k)
        w = weights(self.fit)
        out = np.zeros((len(k), 7), np.int64)
        out[self.fit.ids == 11480, 6] = 1
        for kind, nkeys, new in [(0, 1430, 0), (1, 324, 388), (2, 412, 344)]:
            prior = key(self.fc, kind)
            model = nearest(prior, out, w, key(self.testc, kind))
            self.assertEqual(len(np.unique(prior, axis=0)), nkeys)
            self.assertEqual((model.distance[self.tests.panel == 1] == 0).sum(), new)
            same(model.distance[self.tests.panel == 2], 0)
            if kind == 0:
                i = (self.tests.ids == 11128).nonzero()[0].item()
                self.assertEqual(model.distance[i], 32)
                self.assertEqual(model.mass[i], 1096)
                self.assertEqual(model.total[i, 6], 156)
                self.assertEqual(model.drawings[i], 30)
                self.assertEqual(model.keys[i], 2)
                self.assertEqual((model.keys[self.tests.panel == 1] > 1).sum(), 126)
                self.assertEqual(codes(model.total)[i], 7)

    def test_six_bits(self):
        train = np.unique(self.fc.bits, axis=0)
        r = paid()
        t, u = calibrated(train, r)
        learned = Local.fit(train, t, u)
        test = np.unique(self.testc.bits, axis=0)
        seen, missing = learned.answers(train, t)
        same(seen, u)
        self.assertFalse(missing.any())
        p = patterns(test)
        miss = learned.substitute[np.arange(2)[None, :, None, None], p] != p
        self.assertEqual(int(miss.sum()), 48)
        self.assertFalse(miss[:, 1].any())
        same(learned.substitute[0, [14, 50, 51]], [6, 18, 19])
        u[0, 0, 0, 0, 0] = 16
        with self.assertRaises(ValueError):
            Local.fit(train, t, u)
