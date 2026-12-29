"""Synthetic batches and independent loss calculations for the pocket learner."""

import math
import unittest

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from scripts.pockets import learner
from scripts.pockets.learner import Arm


def sample(rows=128, width=8):
    rng = np.random.default_rng(42)
    return tuple(rng.normal(size=(rows, size)) for size in (8, width, 4))


def penalty(z):
    # Independent calculation with sample standard deviations and covariances.
    variance = z.var(axis=0, ddof=1)
    off = np.cov(z.T)[~np.eye(4, dtype=bool)]
    return (0.1 * np.maximum(0, 1 - np.sqrt(variance + 0.0001)).mean()
            + 0.02 * (off @ off) / 4)


def reference(arm, layers, c, x, patch, order=None):
    """The scalar objective alone, with no learner forward or backward calls."""
    def at(i, inputs):
        w, b = layers[i]
        return inputs @ w + b

    context = np.tanh(at(0, c))
    hidden = np.tanh(at(1, np.column_stack((context, x))))
    p = at(2, hidden)
    scores = at(3, p).ravel()
    loss = np.mean((scores - abs(patch[:, 0])) ** 2)
    if arm in (Arm.DIRECT_REG, Arm.RAW_REG, Arm.JOINT, Arm.SHUFFLED):
        loss += penalty(p)
    if arm in (Arm.RAW, Arm.RAW_REG):
        loss += 0.25 * np.mean((at(4, p) - patch) ** 2)
    if arm in (Arm.JOINT, Arm.SHUFFLED):
        target = patch[order] if arm == Arm.SHUFFLED else patch
        v = at(5, np.tanh(at(4, target)))
        loss += 0.25 * np.mean((p - v) ** 2) + penalty(v)
    return loss


class ObjectiveTests(unittest.TestCase):
    def test_constant_and_correlated_channels(self):
        value, gradient = learner._regularizer(np.full((64, 4), 3.0))
        self.assertAlmostEqual(value, 0.099)
        assert_array_equal(gradient, np.zeros((64, 4)))
        # Sample covariance off-diagonals +2 and +2. Last two channels are constant.
        z = np.array([[-1., -2, 5, 0], [0, 0, 5, 0], [1, 2, 5, 0]])
        value, gradient = learner._regularizer(z)
        self.assertAlmostEqual(value, 0.1 * 1.98 / 4 + 0.02 * 8 / 4)
        assert_allclose(gradient, [[-.04, -.02, 0, 0], [0, 0, 0, 0], [.04, .02, 0, 0]],
                        atol=1e-14)
        # One channel now falls below the floor with a nonzero spread.
        z[:, 0] /= 2
        value, gradient = learner._regularizer(z)
        self.assertAlmostEqual(value, penalty(z))
        self.assertAlmostEqual(gradient[2, 0], .02 - .1 * .5 / (8 * math.sqrt(.2501)))

    def test_constant_network_loss_terms(self):
        c, x, patch = sample(64)
        patch[:] = [-2., 1., -3., 4.]
        for arm, expected in ((Arm.DIRECT, 4.), (Arm.DIRECT_REG, 4.099),
                              (Arm.RAW, 4 + 30/16), (Arm.RAW_REG, 4.099 + 30/16),
                              (Arm.JOINT, 4.198)):
            layers = learner._initialize(arm, 11, 8)
            for layer in layers:
                for a in layer:
                    a.fill(0.)
            value, gradients = learner._loss_and_gradient(arm, layers, c, x, patch)
            self.assertAlmostEqual(value, expected)
            self.assertEqual(gradients[3][1][0], -4.)
            if arm in (Arm.RAW, Arm.RAW_REG):
                assert_array_equal(gradients[4][1], [0.25, -0.125, 0.375, -0.5])

    def test_central_differences_include_every_layer_and_both_target_gradients(self):
        data = sample(7, width=3)
        epsilon = 1e-6
        for arm in (Arm.DIRECT, Arm.DIRECT_REG, Arm.RAW, Arm.RAW_REG, Arm.JOINT, Arm.SHUFFLED):
            with self.subTest(arm=arm):
                layers = learner._initialize(arm, 11, 3)
                order = np.arange(6, -1, -1) if arm == Arm.SHUFFLED else None
                loss, gradient = learner._loss_and_gradient(arm, layers, *data, order)
                self.assertAlmostEqual(loss, reference(arm, layers, *data, order))
                for layer, grad in zip(layers, gradient, strict=True):
                    for a, g in zip(layer, grad, strict=True):
                        self.assertEqual(a.shape, g.shape)
                        # All coordinates of both compound objectives. One per
                        # weight matrix and bias for the other ablations.
                        indices = np.ndindex(a.shape) if arm in (Arm.JOINT, Arm.RAW_REG) else [
                            np.unravel_index(abs(g).argmax(), a.shape)]
                        for idx in indices:
                            saved = a[idx]
                            a[idx] = saved + epsilon
                            plus = reference(arm, layers, *data, order)
                            a[idx] = saved - epsilon
                            minus = reference(arm, layers, *data, order)
                            a[idx] = saved
                            self.assertAlmostEqual(g[idx], (plus - minus) / (2 * epsilon),
                                                   delta=2e-8)


class FitTests(unittest.TestCase):
    def test_student_initialization_and_separate_head_streams(self):
        for arm in Arm:
            for width in (3, 8):
                student = [(8, 16), (16 + width, 24), (24, 4), (4, 1)]
                heads = []
                if arm in (Arm.JOINT, Arm.BLIND_JOINT, Arm.SHUFFLED):
                    heads = [(4, 12), (12, 4)]
                elif arm in (Arm.RAW, Arm.RAW_REG):
                    heads = [(4, 4)]
                fitted = learner._initialize(arm, 23, width)
                for stream, shapes, layers in ((1, student, fitted[:4]), (2, heads, fitted[4:])):
                    rng = np.random.Generator(np.random.PCG64([23, stream]))
                    for shape, (w, b) in zip(shapes, layers, strict=True):
                        radius = math.sqrt(6 / sum(shape))
                        assert_array_equal(w, rng.uniform(-radius, radius, shape))
                        assert_array_equal(b, np.zeros(shape[1]))
                        self.assertEqual(w.dtype, np.float64)

    def test_adam_two_steps_and_epsilon_placement(self):
        weights = np.array([1., 0.])
        m, v = np.zeros(2), np.zeros(2)
        first = np.array([1e-10, -2.])
        second = np.array([-3e-10, 4.])
        learner._adam([weights], [first], [m], [v], 1)
        expected = np.array([1., 0.]) - .003 * first / (abs(first) + 1e-8)
        assert_allclose(weights, expected, rtol=0, atol=1e-15)
        learner._adam([weights], [second], [m], [v], 2)
        mean = (.9 * first + second) / 1.9
        square = (.999 * first**2 + second**2) / 1.999
        expected -= .003 * mean / (np.sqrt(square) + 1e-8)
        assert_allclose(weights, expected, rtol=0, atol=1e-15)

    def test_blind_training_and_prediction_exclude_only_the_readings(self):
        c, x, patch = sample()
        masked = c.copy()
        masked[:, 2:7] = 0.
        for full, blind in ((Arm.DIRECT, Arm.BLIND_DIRECT), (Arm.JOINT, Arm.BLIND_JOINT)):
            a = learner.fit(full, 37, masked, x, patch)
            b = learner.fit(blind, 37, c, x, patch)
            for layer_a, layer_b in zip(a.layers, b.layers, strict=True):
                for left, right in zip(layer_a, layer_b, strict=True):
                    assert_array_equal(left, right)
            for expected, actual in zip(a.predict(masked, x), b.predict(c * [1,1,2,3,4,5,6,1], x)):
                assert_array_equal(actual, expected)

    def test_shuffle_stream_and_final_update(self):
        c, x, patch = sample()
        for value in (c, x, patch):
            value.flags.writeable = False
        actual = learner.fit(Arm.SHUFFLED, 53, c, x, patch)
        layers = learner._initialize(Arm.JOINT, 53, 8)
        params = [a for layer in layers for a in layer]
        m = [np.zeros_like(a) for a in params]
        v = [np.zeros_like(a) for a in params]
        rng = np.random.default_rng([53, 3])
        for t, start in enumerate((0, 64), 1):
            sl = slice(start, start + 64)
            order = rng.permutation(64)
            _, gradients = learner._loss_and_gradient(
                Arm.SHUFFLED, layers, c[sl], x[sl], patch[sl], order)
            for w, g, a, b in zip(params, [u for layer in gradients for u in layer], m, v):
                a[:] = .9 * a + .1 * g
                b[:] = .999 * b + .001 * g**2
                w -= .003 * (a / (1 - .9**t)) / (np.sqrt(b / (1 - .999**t)) + 1e-8)
        for layer, expected in zip(actual.layers, layers[:4], strict=True):
            for value, reference_value in zip(layer, expected):
                assert_allclose(value, reference_value, rtol=0, atol=1e-14)

    def test_stateless_student_has_no_training_head_or_input_views(self):
        c, x, patch = sample(64, width=3)
        for arm in Arm:
            model = learner.fit(arm, 71, c, x, patch)
            self.assertEqual(len(model.layers), 4)
            self.assertEqual(sum(a.size for layer in model.layers for a in layer), 729)
            for layer in model.layers:
                for a in layer:
                    self.assertFalse(a.flags.writeable)
                    self.assertIsNone(a.base)
            scores, p = model.predict(c, x)
            self.assertEqual((scores.shape, p.shape), ((64,), (64, 4)))
            model.predict(c[::-1] + 10, x[::-1])
            single, one = model.predict(c[:1], x[:1])
            self.assertAlmostEqual(single[0], scores[0])
            assert_allclose(one, p[:1], atol=1e-14)
        layers = learner._initialize(Arm.DIRECT, 11, 3)
        layers[-1][0].fill(0.)
        layers[-1][1].fill(-2.)
        scores, _ = learner.Student(layers, False).predict(c, x)
        assert_array_equal(scores, np.full(len(c), -2.))

    def test_dimensions_and_nonfinite_data_fail_loudly(self):
        c, x, patch = sample(64)
        for invalid in [(c[:0], x[:0], patch[:0]), (c[:63], x[:63], patch[:63]),
                        (c[:, :7], x, patch), (c, x[:, :6], patch), (c, x, patch[:, :3]),
                        (c, x[:63], patch), (c * np.nan, x, patch), (c, x, patch * np.inf)]:
            with self.assertRaises(ValueError):
                learner.fit(Arm.JOINT, 11, *invalid)
        model = learner.fit(Arm.JOINT, 11, c, x, patch)
        for invalid in ((c, x[:, :3]), (c[0], x), (c[:1], x), (c, x * np.nan)):
            with self.assertRaises(ValueError):
                model.predict(*invalid)

    def test_equal_candidate_rows_keep_exact_ties_at_batch_edges(self):
        for width, seed, indices in ((3, 1, [0, 18, 10, 11, 0]),
                                     (8, 4, [0, 25, 2, 47, 0])):
            rng = np.random.default_rng(seed)
            x, c, patch = (rng.normal(size=(64, k)) for k in (width, 8, 4))
            model = learner.fit(Arm.JOINT, 11, c, x, patch)
            with self.subTest(width=width, rows=5):
                scores, p = model.predict(np.zeros((5, 8)), x[indices])
                assert_array_equal(p[0], p[-1])
                self.assertEqual(scores[0], scores[-1])
                self.assertEqual(scores.argmax(), 0)
            for context in (np.zeros((1, 8)), c[:1]):
                with self.subTest(width=width, rows=199):
                    scores, p = model.predict(np.tile(context, (199, 1)), np.tile(x[:1], (199, 1)))
                    assert_array_equal(p, np.tile(p[:1], (199, 1)))
                    assert_array_equal(scores, np.full(199, scores[0]))
