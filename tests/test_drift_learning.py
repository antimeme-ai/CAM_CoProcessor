"""Independent fits and small decision traps for the two-stage policy."""

import math
import unittest
from dataclasses import replace

import numpy as np

from scripts.drift import inputs as i
from scripts.drift import learning as l


def history(k=0.0, plate=0.0, available=True):
    return i.History((k,) + (0.0,) * (i.T - 2) + (float(available),), 1.0, plate)


def example(run, x, y, k=0.0, ready=True, month=202311):
    return i.Example(run, month, history(k, available=ready), x, y)


def independent(x, y, test):
    # Solve the penalized least-squares problem directly with a free intercept.
    x = np.asarray(x, float)
    test = np.asarray(test, float)
    y = np.asarray(y, float)
    keep = np.std(x, axis=0) > 1.0e-12
    mu = np.mean(x[:, keep], axis=0)
    sigma = np.std(x[:, keep], axis=0)

    def prepare(z):
        return np.column_stack(
            (np.ones(len(z)), np.clip((z[:, keep] - mu) / sigma, -4.0, 4.0))
        )

    base = prepare(x)
    extra = np.eye(len(mu) + 1)[1:] * 4.0
    A = np.vstack([base, extra])
    B = np.vstack([y, np.zeros((len(mu), y.shape[1]))])
    beta = np.linalg.lstsq(A, B, rcond=None)[0]
    return prepare(test) @ beta


class Predictor(unittest.TestCase):
    def test_ridge(self):
        gen = np.random.default_rng(2023)
        for n in [1, 2, 63, 94]:
            x = gen.normal(size=(n, 19))
            x[0, :] = 100.0
            x[:, 3] = x[:, 0] * 3
            x[:, 4] = 0.1
            x[:, 5] = gen.normal(size=n) * 1.0e-14
            y = gen.normal(size=(n, 3)) * 12.0
            test = np.vstack([x, gen.normal(size=(10, 19)), np.full((2, 19), 1e4)])
            model = l.ridge(x, y)
            self.assertEqual(model.n, n)
            self.assertFalse(model.keep[4] or model.keep[5])
            np.testing.assert_allclose(
                np.stack([model(z) for z in test]),
                independent(x, y, test),
                atol=2e-12,
                rtol=0.0,
            )
            np.testing.assert_allclose(
                np.mean([model(z) for z in x], axis=0), y.mean(axis=0), atol=1.0e-12
            )
        for x, y in [
            (np.ones((2, 3)), np.ones((3, 1))),
            (np.full((2, 3), np.nan), np.ones((2, 1))),
            (np.empty((0, 2)), np.empty((0, 2))),
        ]:
            with self.assertRaises(ValueError):
                l.ridge(x, y)
        with self.assertRaises(ValueError):
            model((1.0, 2.0, 3.0))
        with self.assertRaises(ValueError):
            model((float("nan"),) * 19)

    def test_raw_zero_is_not_the_mean(self):
        records = [example(1, 1.0, 2.5), example(1, 2.0, 4.5)]
        model = l.fit(records)
        q = history()
        self.assertAlmostEqual(model.measures.matched(q).risk, 3.5)
        self.assertAlmostEqual(model.measures.after(q, 0.0).risk, 2.9)
        self.assertAlmostEqual(model.measures.after(q, 1.5).risk, 3.5)
        self.assertAlmostEqual(model.measures.after(q, 5.0).risk, 4.3)
        self.assertAlmostEqual(model.measures.after(q, -1.0).risk, 3.0)
        self.assertEqual(model.measures.slope, 2.3)
        self.assertEqual(model.measures.november, 2.3)
        self.assertEqual(model.mean_gain, (0.0, 0.0, 0.0))
        self.assertEqual(model.predict_gain(q), (0.0, 0.0, 0.0))

    def test_magnitude(self):
        records = [example(1, 0.0, 4.0), example(2, 0.0, -4.0)]
        model = l.fit(records).measures
        self.assertIsNone(model.slope)
        self.assertIsNone(model.november)
        for f in [
            *(model.base(history())),
            model.matched(history()),
            model.after(history(), 0.0),
        ]:
            self.assertEqual(f.risk, 4.0)
            self.assertEqual(f.signed, 0.0)
        records = [example(1, -1.0, 2.0), example(2, 1.0, 4.0, month=202312)]
        model = l.fit(records).measures
        self.assertEqual(model.slope, 1.0)
        self.assertEqual(model.november, -2.0)

    def test_very_negative_risk(self):
        # The signed and risk predictors have independent response columns.
        rows = [
            example(j + 1, 0.0, max(0.0, 2.0 - j / 10), k=float(j)) for j in range(22)
        ]
        f = l.fit(rows).measures.base(history(k=1.0e4))[1]
        self.assertEqual(f.risk, 0.0)
        self.assertLess(f.signed, 0.0)

    def test_matched_filter_and_failure(self):
        rows = [
            example(1, 3.0, 1.0),
            example(2, None, -5.0),
            example(3, None, 12.0, ready=False),
            example(4, 4.0, None),
        ]
        trained = l.fit(rows)
        model = trained.measures
        self.assertEqual([m.n for m in model.unpaid], [3] * 4)
        self.assertEqual((model.before.n, model.fresh.n), (1, 1))
        self.assertEqual(model.matched(history()).risk, 1.0)
        self.assertEqual(model.after(history(), None), model.matched(history()))
        q = history(available=False)
        self.assertEqual(model.matched(q), model.base(q)[-1])
        self.assertEqual(trained.selector.n, 2)
        self.assertEqual(trained.folds[1].gain, (0.0, 0.0, 0.0))
        with self.assertRaises(ValueError):
            model.after(q, 2.0)
        empty = l.fit([])
        self.assertIsNone(empty.selector)
        self.assertIsNone(empty.measures.before)
        self.assertEqual(empty.measures.matched(history()).risk, 0.0)
        self.assertEqual(empty.measures.after(history(), 4.0).risk, 0.0)
        self.assertEqual(empty.predict_gain(history()), (0.0, 0.0, 0.0))
        zero = l.fit([example(5, None, 7.0, ready=False)])
        self.assertEqual(zero.measures.after(history(), -12.0).risk, 7.0)

    def test_run_exclusion(self):
        rows = [
            example(1, 1.0, 2.5),
            example(1, 2.0, 4.5),
            example(2, 0.0, 1.0),
            example(2, 1.0, 10.0, k=6.0),
        ]
        a = l.fit(rows)
        self.assertEqual(a.folds[2].gain, (0.0, 2.0, 0.0))
        self.assertEqual(a.folds[2].disagreements, (0, 1, 0))
        b = l.fit(rows[:-1] + [example(2, 5000.0, -600.0, k=700.0)])
        self.assertEqual(a.folds[2], b.folds[2])
        self.assertNotEqual(
            a.measures.matched(history()), b.measures.matched(history())
        )
        # Duplicate a failed paid measurement. Neither held action may use it.
        c = l.fit([*rows, example(2, None, 77.0, k=6.0)])
        self.assertEqual(a.folds[2], c.folds[2])
        self.assertEqual(c.folds[-1].gain, (0.0, 0.0, 0.0))

    def test_tiny_variation_is_removed(self):
        x = 10000.1
        z = math.nextafter(x, math.inf)
        m = l.fit([example(1, x, 2.7)] * 19 + [example(1, z, 8.0)]).measures
        self.assertAlmostEqual(m.fresh.scale[-1] / math.ulp(x), math.sqrt(19) / 20.0)
        self.assertFalse(m.fresh.keep[-1])
        self.assertAlmostEqual(m.after(history(), z).risk, 2.965)

    def test_constant_columns_on_a_strict_tie(self):
        h = math.ulp(3.0)
        a = [example(1, 1.0, 2.5), example(1, 2.0, 4.5)]
        b = [example(2, 0.0, y) for y in (0.25 + 2 * h, 0.25, 0.25, 9.75, 2.75 - 2 * h)]
        for order in (b, b[::-1]):
            model = l.fit(a + order)
            self.assertEqual(model.mean_gain[1], 0.25)
            self.assertEqual(model.predict_gain(history())[1], 0.25)
        m = l.fit([example(1, 0.0, 3.0 + h * j) for j in (-7, -3, 0, 3, 7)]).measures
        self.assertEqual(m.typical.risk, 3.0)
        self.assertEqual([x.risk for x in m.base(history())], [3.0] * 5)
        self.assertEqual(m.matched(history()).risk, 3.0)
        self.assertEqual(m.after(history(), 0.0).risk, 3.0)

    def test_whole_fit(self):
        gen = np.random.default_rng(1004)
        rows = [
            example(1 + j % 10, float(x), float(y), float(k))
            for j, (x, y, k) in enumerate(gen.normal(size=(121, 3)) * 4.0)
        ]
        model = l.fit(rows)

        def design(batch, with_plate):
            return [
                r.history.features(i.Q, r.x) if with_plate else r.history.features(i.P)
                for r in batch
            ]

        expected = []
        for row in rows:
            train = [r for r in rows if r.run != row.run]
            y = [(abs(r.y), r.y) for r in train]
            a, b = (
                independent(design(train, k), y, design([row], k))[0]
                for k in (False, True)
            )
            expected.append(
                [
                    (int(b[0] > fee) - int(a[0] > fee)) * (abs(row.y) - fee)
                    for fee in (1, 3, 5)
                ]
            )
        np.testing.assert_array_equal([r.gain for r in model.folds], expected)
        np.testing.assert_allclose(
            model.mean_gain, np.mean(expected, axis=0), atol=1.0e-12
        )
        forecast = independent(design(rows, False), expected, design(rows[:16], False))
        np.testing.assert_allclose(
            [model.predict_gain(r.history) for r in rows[:16]],
            forecast,
            rtol=0.0,
            atol=1.0e-12,
        )

    def test_which_values_can_be_used(self):
        r = example(1, 5.0, 1.0)
        for invalid in [
            replace(r, month=202405),
            replace(r, month=202407),
            replace(r, x=np.inf),
            replace(r, y=np.nan),
            replace(r, history=history(available=False)),
            replace(r, history=replace(r.history, laser=None), x=None),
            replace(r, run=0),
        ]:
            with self.assertRaises(ValueError):
                l.fit([invalid])
