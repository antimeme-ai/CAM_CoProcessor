"""Specification checks for the two-intervention scorer, using invented offers only."""

from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

import numpy as np

from scripts.interventions import learner as L
from scripts.interventions.learner import Arm, Training


def fixture():
    # A strict-pair state, one tied state, and a singleton body state.
    rng = np.random.default_rng(3871)
    return Training(
        rng.random((3, 12)), rng.random((9, 9)), np.array([8, 2, 1]),
        np.array([0, 4, 7, 9]), np.array([0, 0, 1, 2, 0, 0, 0, 0, 1]),
        np.array([0, 3, 4, 5, 6, 8, 9, 10, 11, 12]),
        np.array([4, 6, 7, 3, 0, 6, 0, 4, 0, 1, 2, 0]),
        np.array([4, 2, 2, 8, 8, 8, 1, 1, 2, 2, 1, 1]),
        rng.random((12, 12)),
    )


def oracle(layers, batch, ranking):
    # Scalar reduction over candidate and branch records, independently of backpropagation.
    total = 0.0
    count = len(batch.x) // (2 if ranking else 1)
    values = []
    features = []
    for x, u in zip(batch.x, batch.u):
        p = x.copy()
        for i, (w, b) in enumerate(layers[:4]):
            if i == 1:
                p = np.concatenate((p, u))
            p = p @ w + b
            if i < 2:
                p = np.tanh(p)
            if i == 2:
                features.append(p)
        values.append(p.item())
    for i in range(count):
        if ranking:
            if batch.labels[i] < batch.labels[i + count]:
                total += np.log1p(np.exp(values[i] - values[i + count]))
        else:
            total += (values[i] - batch.labels[i]) ** 2
    if batch.aux is not None:
        for i, y, mass, target in zip(*batch.aux):
            z = np.append(features[i], y)
            w, b = layers[4]
            h = np.tanh(z @ w + b)
            w, b = layers[5]
            total += mass * np.mean((h @ w + b - target) ** 2)
    return total / count


class Sampling(unittest.TestCase):
    def test_bad_input_rejected_before_sampling(self):
        data = fixture()
        for changes in (dict(offsets=[0, 0, 7, 9]), dict(masses=data.masses + 1),
                        dict(declarations=data.declarations + 1), dict(sizes=[8, 2, 0]),
                        dict(branches=data.branches.astype(float)), dict(x=data.x[:, :11]),
                        dict(readings=data.readings[::-1]), dict(successor=data.successor[:-1])):
            with self.assertRaises(ValueError):
                replace(data, **changes)

    def test_draws_do_not_depend_on_arm_or_pair_multiplicity(self):
        data = fixture()
        base = L._sample(data, Arm.DIRECT, 11)
        self.assertEqual(len(base.states), 2400 * 128)
        np.testing.assert_allclose(np.bincount(base.states) / len(base.states),
                                   np.array([8, 2, 1]) / 11, atol=0.004)
        self.assertTrue(np.all((base.reps >= data.offsets[base.states]) &
                               (base.reps < data.offsets[base.states + 1])))
        for arm in Arm:
            schedule = L._sample(data, arm, 11)
            np.testing.assert_array_equal(schedule.states, base.states)
            np.testing.assert_array_equal(schedule.reps, base.reps)
        modified = replace(data, declarations=np.zeros(9, dtype='u4'))
        rank = L._sample(modified, Arm.RANKING, 11)
        np.testing.assert_array_equal(rank.states, base.states)

    def test_each_strict_pair_can_be_drawn_once(self):
        # The six unordered pairs have one tie and five strict pairs.
        left, right = L._unrank(np.array([2, 0, 1, 0]), np.arange(5))
        self.assertEqual(set(zip(left, right)), {(1, 2), (3, 2), (1, 0), (3, 0), (2, 0)})

    def test_full_branch_bundles_move_together_within_state(self):
        data = fixture()
        s = L._sample(data, Arm.SHUFFLED, 11)
        for start, end in zip(data.offsets[:-1], data.offsets[1:]):
            self.assertEqual(sorted(s.shuffle[start:end]), list(range(start, end)))
        _, teacher = L._initialize(Arm.SHUFFLED, 11)
        batch = L._batch(data, s, 0, 50, Arm.SHUFFLED, teacher)
        for i in range(50):
            j = s.reps[i]
            k = s.shuffle[j]
            block = slice(data.branches[k], data.branches[k + 1])
            rows = batch.aux.rows == i
            np.testing.assert_array_equal(batch.u[i], data.u[j])
            self.assertEqual(batch.labels[i], data.declarations[j] / data.sizes[s.states[i]])
            np.testing.assert_array_equal(batch.aux.reading[rows], data.readings[block] / 16)
            np.testing.assert_array_equal(batch.aux.weight[rows],
                                          data.masses[block] / data.sizes[s.states[i]])
            w, b = teacher
            np.testing.assert_allclose(batch.aux.target[rows], np.tanh(data.successor[block] @ w + b))
        # Equal contents can survive a permutation with no fixed points in that state.
        data.readings[-1] = data.readings[-2]
        data.successor[-1] = data.successor[-2]
        identity, equal = L._shuffle_rates(data, np.array([1, 0, 2, 3, 4, 5, 6, 8, 7]))
        self.assertAlmostEqual(identity, 5 / 9)
        self.assertAlmostEqual(equal, 7 / 9)


class Objectives(unittest.TestCase):
    def test_hand_branch_loss_weighting_and_split_invariance(self):
        layers, _ = L._initialize(Arm.RAW, 37)
        for layer in layers:
            for a in layer:
                a.fill(0)
        for group in ([4, 2, 2], [2, 2, 2, 2]):
            t = np.zeros((len(group), 12))
            t[:-2, 0] = 1
            aux = L.Auxiliary(np.zeros(len(group), dtype=int), np.zeros(len(group)),
                              np.array(group) / 8, t)
            batch = L.Batch(np.zeros((1, 12)), np.zeros((1, 9)), np.zeros(1), aux)
            loss, gradients = L._gradient(layers, batch, Arm.RAW)
            self.assertAlmostEqual(loss, 1 / 24)
            self.assertAlmostEqual(gradients[-1].bias[0], -1 / 12)

    def test_softplus_on_contradictions_ties_and_large_gaps(self):
        layers, _ = L._initialize(Arm.RANKING, 23)
        n = 128
        labels = np.zeros(2 * n)
        x = np.tile(np.arange(12.0), (2 * n, 1))
        u = np.tile(np.arange(9.0), (2 * n, 1))
        for strict in (False, True):
            labels[n] = int(strict)
            loss, grad = L._gradient(layers, L.Batch(x, u, labels, None), Arm.RANKING)
            self.assertAlmostEqual(loss, np.log(2) / n if strict else 0)
            for layer in grad:
                for a in layer:
                    np.testing.assert_array_equal(a, np.zeros_like(a))
        loss, delta = L._pair_loss(np.array([1000., -1000., 0., 0.]), np.array([True, True]))
        self.assertEqual(loss, 500)
        np.testing.assert_array_equal(delta, [0.5, 0, -0.5, 0])

    def test_strict_pairs_cancel_common_linear_offsets_before_adam(self):
        # Both biases shift every score by the same amount. Even a reduction
        # residual in a mixed batch can move Adam enough to change a tie.
        data = fixture()
        arm = Arm.RANKING
        layers, teacher = L._initialize(arm, 11)
        batch = L._batch(data, L._sample(data, arm, 11), 0, 128, arm, teacher)
        _, grad = L._gradient(layers, batch, arm)
        self.assertTrue(np.any(grad[2].weight))
        for g in grad[2:4]:
            np.testing.assert_array_equal(g.bias, 0)
        L._update(layers, grad, L._Adam(layers), teacher, arm)
        for layer in layers[2:4]:
            np.testing.assert_array_equal(layer.bias, 0)

    def test_independent_derivatives_and_shared_initialization(self):
        rng = np.random.default_rng(397)
        data = fixture()
        base, _ = L._initialize(Arm.DIRECT, 53)
        for arm in Arm:
            layers, teacher = L._initialize(arm, 53)
            for got, expected in zip(layers[:4], base):
                for a, b in zip(got, expected):
                    np.testing.assert_array_equal(a, b)
            batch = L._batch(data, L._sample(data, arm, 53), 0, 7, arm, teacher)
            if arm == Arm.BLIND:
                self.assertFalse(batch.aux.reading.any())
            loss, grad = L._gradient(layers, batch, arm)
            self.assertAlmostEqual(loss, oracle(layers, batch, arm == Arm.RANKING))
            for layer, g in zip(layers, grad, strict=True):
                for a, da in zip(layer, g):
                    d = rng.normal(size=a.shape)
                    d /= np.linalg.norm(d)
                    original = a.copy()
                    delta = 1e-5
                    a[:] = original + delta * d
                    plus = oracle(layers, batch, arm == Arm.RANKING)
                    a[:] = original - delta * d
                    minus = oracle(layers, batch, arm == Arm.RANKING)
                    a[:] = original
                    self.assertAlmostEqual((plus - minus) / (2 * delta), np.sum(d * da),
                                           delta=1e-8, msg=arm.name)

    def test_adam_then_ema_and_frozen_copy(self):
        for arm in (Arm.JOINT, Arm.FROZEN):
            layers, teacher = L._initialize(arm, 71)
            initial = [v.copy() for v in layers[0]]
            adam = L._Adam(layers)
            grad = tuple(L.Layer(np.ones_like(w), np.ones_like(b)) for w, b in layers)
            L._update(layers, grad, adam, teacher, arm)
            for start, got, shadow in zip(initial, layers[0], teacher):
                expected = start - 0.001 / (1 + 1e-8)
                np.testing.assert_allclose(got, expected, atol=1e-14)
                if arm == Arm.FROZEN:
                    np.testing.assert_array_equal(shadow, start)
                else:
                    np.testing.assert_allclose(shadow, 0.99 * start + 0.01 * expected, atol=1e-14)
            # Zero next gradient still leaves nonzero momentum.
            zeros = tuple(L.Layer(np.zeros_like(w), np.zeros_like(b)) for w, b in layers)
            L._update(layers, zeros, adam, teacher, arm)
            decrement = 0.001 * (0.09 / (1 - 0.9**2)) / (np.sqrt(0.000999 / (1 - 0.999**2)) + 1e-8)
            np.testing.assert_allclose(layers[0].bias, -0.001 / (1 + 1e-8) - decrement, atol=1e-14)


class Deployment(unittest.TestCase):
    def test_exact_ties_rows_and_quantization(self):
        values = np.array([1, -1, 3, -3], dtype=float) / 512
        np.testing.assert_array_equal(L.quantize(values), [195312, -195312, 585938, -585938])
        np.testing.assert_array_equal(L.quantize(np.nextafter(values, np.inf)),
                                      [195313, -195312, 585938, -585937])
        np.testing.assert_array_equal(L.quantize(np.nextafter(values, -np.inf)),
                                      [195312, -195313, 585937, -585938])
        for bad in (np.nan, np.inf, 1e14):
            with self.assertRaises(FloatingPointError):
                L.quantize([bad])
        student = L.Student(L._initialize(Arm.DIRECT, 11)[0])
        rng = np.random.default_rng(15)
        for n in (5, 199, 10003):
            x, u = rng.normal(size=(n, 12)), rng.normal(size=(n, 9))
            x[-1], u[-1] = x[0], u[0]
            s = student.score(x, u)
            self.assertEqual(s[0], s[-1])
            np.testing.assert_array_equal(s, student.score(x[::-1], u[::-1])[::-1])

    def test_quantized_keys_stay_inside_exact_integer_range(self):
        for sign in (-1, 1):
            bound = sign * 2.0**53 / 100000000.0
            with self.assertRaises(FloatingPointError):
                L.quantize([bound])
            inside = np.nextafter(bound, 0)
            self.assertLessEqual(abs(int(L.quantize([inside])[0])), 2**53 - 1)

    def test_model_file_numeric_order_and_rejection(self):
        student = L.Student(L._initialize(Arm.DIRECT, 11)[0])
        buf = student.to_bytes()
        self.assertEqual((buf[:8], len(buf)), (b'CAMNET01', 6320))
        expected = np.concatenate([a.ravel() for layer in student.layers for a in layer])
        np.testing.assert_array_equal(np.frombuffer(buf[8:], '<f8'), expected)
        with tempfile.TemporaryDirectory() as path:
            target = Path(path) / 'student.bin'
            student.export(target)
            self.assertEqual(L.load(target).to_bytes(), buf)
        for bad in (buf[:-1], b'x' + buf[1:], buf + b'x',
                    buf[:8] + np.array([np.nan], '<f8').tobytes() + buf[16:]):
            with self.assertRaises(ValueError):
                L.Student.from_bytes(bad)

    def test_weighted_geometry_and_constant_rank(self):
        m = L._Moments(2)
        m.add(np.full((21, 2), 0.1))
        self.assertEqual(m.result(), (0.0, 0.0))
        m = L._Moments(2)
        m.add(np.array([[1., 0.], [-1., 0.]]), np.ones(2))
        m.add(np.array([[0., 1.], [0., -1.]]), np.ones(2))
        np.testing.assert_allclose(m.result(), [1., 2.])

    def test_full_training_and_offline_head_removal(self):
        data = fixture()
        model = L.fit(data, Arm.JOINT, 23)
        self.assertEqual(model.diagnostics.steps, 2400)
        self.assertGreater(model.diagnostics.bottleneck_rank, 0)
        self.assertGreater(model.diagnostics.target_variance, 0)
        self.assertTrue(np.isfinite(model.diagnostics.auxiliary_mse))
        self.assertEqual(len(model.layers), 4)
        scores = model.score_catalogue(data.x, data.u, data.offsets)
        x = np.repeat(data.x, np.diff(data.offsets), axis=0)
        truth = data.declarations / np.repeat(data.sizes, np.diff(data.offsets))
        self.assertLess(np.mean((scores - truth) ** 2), 0.003)
        data.declarations[:] = 0
        data.successor[:] = 2
        data.readings[:] = 0
        np.testing.assert_array_equal(scores, model.score(x, data.u))
        scorer = L.Student.from_bytes(model.to_bytes())
        np.testing.assert_array_equal(scores, scorer.score(x, data.u))
        self.assertEqual(scorer.bottleneck(x, data.u).shape, (len(scores), 4))
        with self.assertRaises(FloatingPointError):
            scorer.score(x, np.full_like(data.u, np.nan))


if __name__ == "__main__":
    unittest.main()
