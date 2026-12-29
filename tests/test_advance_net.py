"""Independent algebra, numerical differentiation and deterministic deployment."""

import math
import unittest

import numpy as np

from scripts.advance.network import (
    Adam,
    Arm,
    Batch,
    Streams,
    Training,
    batch,
    edits,
    encode,
    initial,
    loss,
    ordered,
    predict,
    sample,
    scales,
    select,
    spread,
    supervise,
)
from scripts.advance.questions import Questions


def synthetic():
    # Three questions sharing siblings. Unequal conditional masses, zero
    # responses, tied active scores and a very large inactive target.
    rng = np.random.default_rng(411)
    q = Questions(
        pair=np.array([[0, 1], [0, 2], [1, 2]]),
        settings=np.zeros((3, 5), int),
        geometry=np.zeros((1, 5), int),
        q0=rng.random((3, 2, 18)),
        q1=rng.random((3, 4, 2, 18)),
        counts=np.zeros((3, 7), int),
        cold=rng.normal(size=(3, 2, 32)),
        mixed=rng.normal(size=(3, 4, 32)),
        mass=np.array(
            [[1 / 3, 2 / 3, 0.0, 0.0], [1, 0.0, 0.0, 0.0], [0.25, 0.25, 0.5, 0.0]]
        ),
    )
    q.cold[0, 0] = 0
    q.mixed[1, 0] = 0
    q.q0[:, :, 12:] = 0
    q.q1[:, :, :, :17] = q.q1[:, :1, :, :17]
    x = rng.normal(size=(3, 900)) * 0.3
    y = rng.normal(size=(3, 8))
    active = np.array([1, 1, 1, 0, 1, 1, 0, 0], bool)
    y[:, ~active] = 1e20
    y[0, 0] = y[0, 1]
    return Training(x, y, active, q)


class Algebra(unittest.TestCase):
    def test_population_covariance(self):
        a = np.zeros((3, 4))
        a[:, :2] = [[0, 2], [3, 0], [1, 1]]
        w = np.array([1 / 6, 1 / 3, 1 / 2])
        loss, g = spread(a, w)
        expected = (1 - math.sqrt(17 / 36 + 0.0001) + 2 * (1 - 0.01)) / 4 + 9 / 800
        self.assertAlmostEqual(loss, expected)
        self.assertAlmostEqual(g[0, 0], -7 / 1200)
        q = np.zeros((3, 4))
        value, g = spread(q, w)
        self.assertAlmostEqual(value, 0.99)
        self.assertFalse(g.any())
        a[:2] *= -1
        self.assertAlmostEqual(spread(a, w)[0], 2 * 0.99 / 4 + 2 * (7 / 12) ** 2 / 100)

    def test_scores(self):
        s = np.array([[-3.0, 0.0, 2.0, 400.0]])
        y = np.array([[0.0, 1.0, 1.0, 2.0]])
        active = np.array([1, 1, 1, 0], bool)
        value, grad = supervise(s, y, active, True)
        self.assertAlmostEqual(
            value, (math.log1p(math.exp(-3)) + math.log1p(math.exp(-5))) / 3
        )
        self.assertAlmostEqual(
            grad[0, 0], (1 / (1 + math.exp(3)) + 1 / (1 + math.exp(5))) / 3
        )
        self.assertEqual(grad[0, -1], 0)
        self.assertAlmostEqual(grad.sum(), 0, delta=1e-16)
        l, g = supervise(s, y, active, False)
        self.assertAlmostEqual(l, 11 / 3)
        self.assertEqual(g[0, 0], -2.0)
        l, g = supervise(s, np.zeros_like(y), active, True)
        self.assertFalse(g.any() or l)
        with np.errstate(over="raise"):
            l, g = supervise(-s * 1e3, y, active, True)
        self.assertAlmostEqual(l, 8000 / 3)
        self.assertTrue(np.all(np.isfinite(g)))

    def test_init_and_adam(self):
        base = initial(11, Arm.DIRECT)
        self.assertEqual(sum(m.size for m in base), 29096)
        for arm, cost in [
            (Arm.JOINT, 2048),
            (Arm.RAW, 2048),
            (Arm.FULL, 2656),
            (Arm.PRICE, 132),
        ]:
            weights = initial(11, arm)
            self.assertEqual(sum(m.size for m in weights), 29096 + cost)
            for x, y in zip(base[: 2 if arm == Arm.PRICE else 4], weights):
                np.testing.assert_array_equal(x, y)
        optimizer = Adam(base)
        for j in range(2):
            grad = tuple(np.ones_like(a) * (1 - 3 * j) for a in base)
            before = base.weight.copy()
            optimizer.step(base, grad, 0.003)
            if j == 0:
                num = den = 1
            else:
                num = (0.9 - 2) / 1.9
                den = math.sqrt((0.999 + 4) / 1.999)
            np.testing.assert_allclose(
                base.weight, before - 0.003 * num / (den + 1e-8), rtol=0, atol=2e-16
            )

    def test_question_sampling_and_weights(self):
        train = synthetic()
        r1, r2 = Streams(13), Streams(13)
        for _ in range(4):
            one = sample(r1, train, Arm.SHUFFLED)
            two = sample(r2, train, Arm.DIRECT)
            np.testing.assert_array_equal(one.x, two.x)
            self.assertEqual(one.x.shape, (256, 900))
        i = np.array([0, 1])
        flip = np.zeros((2, 2), int)
        fixed = np.zeros(2, int)
        a = batch(train, i, flip, fixed, Arm.JOINT)
        self.assertIsInstance(a, Batch)
        np.testing.assert_array_equal(a.cold.weight, [0.25] * 4)
        np.testing.assert_array_equal(a.mixed.weight, [1 / 6, 1 / 3, 0.5])
        np.testing.assert_array_equal(a.mixed.raw[1], train.q.mixed[0, 1])
        b = batch(train, i, 1 - flip, fixed, Arm.JOINT)
        np.testing.assert_array_equal(a.mixed.raw, b.mixed.raw)
        np.testing.assert_array_equal(a.cold.raw, -b.cold.raw[[1, 0, 3, 2]])
        np.testing.assert_array_equal(a.x, b.x[[1, 0, 3, 2]])
        flip[:, 1] = 1
        c = batch(train, i, flip, fixed, Arm.JOINT)
        np.testing.assert_array_equal(a.mixed.raw, -c.mixed.raw)
        np.testing.assert_array_equal(a.cold.raw, c.cold.raw[[1, 0, 3, 2]])
        blank = batch(train, i, flip, fixed, Arm.BLIND)
        self.assertFalse(blank.mixed.paths[:, :, -1].any())
        np.testing.assert_array_equal(blank.mixed.paths[0], blank.mixed.paths[1])
        masked = batch(train, i, flip, fixed, Arm.ADMISSION)
        self.assertFalse(
            masked.mixed.raw[:, 16:].any() or masked.cold.raw[:, 16:].any()
        )
        np.testing.assert_array_equal(masked.mixed.raw[:, :16], c.mixed.raw[:, :16])
        shuffled = batch(train, i, flip, np.array([1, 0]), Arm.SHUFFLED)
        np.testing.assert_array_equal(shuffled.mixed.raw[:2], -c.mixed.raw[:2])
        np.testing.assert_array_equal(shuffled.cold.raw[:2], -c.cold.raw[:2])
        np.testing.assert_array_equal(shuffled.cold.raw[2:], c.cold.raw[2:])

    def test_branch_orientations_stored_as_bits(self):
        q = synthetic()
        ix = np.array([0, 2])
        for arm in (Arm.JOINT, Arm.SHUFFLED):
            flip = np.array([[1, 0], [0, 1]])
            sign = np.array([0, 1])
            s = batch(q, ix, flip, sign, arm)
            u = batch(q, ix, flip.astype(np.uint8), sign.astype(np.uint8), arm)
            np.testing.assert_array_equal(s.cold.raw, u.cold.raw)
            np.testing.assert_array_equal(s.mixed.raw, u.mixed.raw)

    def test_scales(self):
        train = synthetic()
        net = initial(11, Arm.RAW)
        a, b = scales(net, train.q, Arm.RAW)
        self.assertAlmostEqual(a, np.sqrt(np.mean(train.q.cold**2)))
        self.assertAlmostEqual(
            b, np.sqrt(np.sum(train.q.mixed**2 * train.q.mass[:, :, None]) / (3 * 32))
        )
        fixed = initial(11, Arm.FIXED)
        c, d = scales(fixed, train.q, Arm.FIXED)
        raw = np.tanh(train.q.mixed @ fixed.a) @ fixed.b
        np.testing.assert_allclose(
            d, np.sqrt(np.sum(raw**2 * train.q.mass[:, :, None], axis=(0, 1)) / 3)
        )
        self.assertEqual(c.shape, (4,))

    def test_derivatives_through_every_arm(self):
        rng = np.random.default_rng(570)
        for arm in (
            Arm.DIRECT,
            Arm.PRICE,
            Arm.JOINT,
            Arm.RAW,
            Arm.FULL,
            Arm.FIXED,
            Arm.SHUFFLED,
            Arm.SPREAD,
            Arm.BLANK,
            Arm.CONDITIONAL,
            Arm.ADMISSION,
            Arm.BLIND,
        ):
            with self.subTest(arm=arm):
                data = synthetic()
                net = initial(53, arm)
                if arm == Arm.PRICE:
                    data = Training(
                        data.x, rng.random((3, 12)), np.ones(12, bool), data.q
                    )
                group = batch(
                    data,
                    np.array([0, 0, 1, 2]),
                    np.array([[0, 1], [1, 1], [0, 0], [0, 1]]),
                    np.array([0, 1, 0, 0]),
                    arm,
                )
                scale = scales(net, data.q, arm)
                args = (group, arm, arm != Arm.PRICE, 0.3, scale)
                before = tuple(v.copy() for v in net)
                f, grad, detail = loss(net, *args)
                self.assertTrue(math.isfinite(f))
                for a, g, b in zip(net, grad, before, strict=True):
                    np.testing.assert_array_equal(a, b)
                    self.assertEqual(a.shape, g.shape)
                    if not a.size:
                        continue
                    if arm == Arm.FIXED and (a is net.a or a is net.b):
                        self.assertFalse(g.any())
                        continue
                    h = 1e-5
                    for direction in (np.sign(g), rng.normal(size=a.shape)):
                        direction /= max(np.linalg.norm(direction), 1)
                        a[:] = b + h * direction
                        plus = loss(net, *args)[0]
                        a[:] = b - h * direction
                        minus = loss(net, *args)[0]
                        a[:] = b
                        self.assertAlmostEqual(
                            (plus - minus) / (2 * h),
                            np.sum(direction * g),
                            delta=4e-7,
                            msg=(arm, a.shape),
                        )
                if arm == Arm.FIXED:
                    Adam(net).step(net, grad, 0.001)
                    np.testing.assert_array_equal(net.a, before[-2])
                    np.testing.assert_array_equal(net.b, before[-1])
                if arm == Arm.BLIND:
                    np.testing.assert_array_equal(detail.mixed.x[0], detail.mixed.x[1])


class Execution(unittest.TestCase):
    def test_features(self):
        g = np.zeros((4, 225, 2), np.uint8)
        g[:, 17] = [4, 6]
        g[:, 23:25, 1] = 6
        g[::2, 23, 1] = 3
        g[1::2, 24, 1] = 3
        e = edits(g)
        self.assertEqual(np.flatnonzero(e).tolist(), [23, 24])
        f = encode(g)
        self.assertEqual(f.shape, (4, 900))
        self.assertEqual(f[0, 68:72].tolist(), [0.25, 0.375, 1.0, 1.0])
        sorted_x = encode(g, np.zeros(225, bool))
        np.testing.assert_array_equal(sorted_x[0], sorted_x[1])
        partly = encode(g, e)
        self.assertFalse(np.array_equal(partly[0], partly[1]))
        np.testing.assert_array_equal(partly[:, 92:100], f[:, 92:100])
        np.testing.assert_array_equal(encode(g[1:2], e)[0], partly[1])

    def test_order_and_scalar_rules(self):
        row = np.array([[2**21, 2.0**-32, -(2**21)]])
        self.assertEqual(ordered(row, np.ones((3, 1)), np.zeros(1))[0, 0], 0.0)
        scores = np.array(
            [
                [0, 0, 1],
                [0, 0.5 / 2**32, 1],
                [0, 0.51 / 2**32, 1],
                [1.5 / 2**32, 2 / 2**32, 1],
            ]
        )
        active = np.array([True, True, False])
        self.assertEqual(select(scores, active).tolist(), [0, 0, 1, 0])
        for bad in (np.nan, np.inf, 2.0**31, -(2.0**32)):
            with self.assertRaises((ValueError, FloatingPointError)):
                select(np.array([[bad, 0.0, 0.0]]), active)
        with self.assertRaises(ValueError):
            select(scores, ~np.ones(3, bool))
        with self.assertRaises(FloatingPointError):
            ordered(np.array([[1e300, 1e300]]), np.full((2, 1), 1e300), np.zeros(1))

    def test_inference_inputs_and_reduction(self):
        net = initial(71, Arm.JOINT)
        rng = np.random.default_rng(10)
        g = rng.integers(0, 17, (11, 225, 2), dtype=np.uint8)
        g.sort(axis=2)
        expected = predict(g, net[:4])

        # Recompute literally. New Python versions can compensate sum(float).
        def dot(x, y):
            total = 0.0
            for a, b in zip(x, y, strict=True):
                total += float(a) * float(b)
            return total

        h = [
            math.tanh(dot(encode(g[:1])[0], col) + float(b))
            for b, col in zip(net.bias, net.weight.T, strict=True)
        ]
        target = [
            dot(h, col) + float(b)
            for b, col in zip(net.offset, net.head.T, strict=True)
        ]
        np.testing.assert_array_equal(expected[0], target)
        for size in (1, 3, 6, 12):
            i = rng.integers(0, len(g), size=size)
            np.testing.assert_array_equal(predict(g[i], net[:4]), expected[i])
        for p in net[4:]:
            p[:] = np.nan
        np.testing.assert_array_equal(expected, predict(g, net[:4]))
