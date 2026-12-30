"""Parameter addressing, target whitening and independent one-fit scores."""

import unittest
from math import sqrt

import numpy as np

from scripts.campaign import banks, decoder, nets, spectrum
from scripts.campaign.layout import COUNTS
from scripts.campaign.streams import Purpose, stream


def example(n=3):
    rng = np.random.default_rng(451)
    raw = banks.Bank(
        rng.exponential(size=(n, 84, 6)), rng.exponential(size=(n, 28, 21))
    )
    address = np.array([[0, 1, 1, 0, i] for i in range(n)])
    return banks.smooth(raw, 5), address


class Nets(unittest.TestCase):
    def test_scaled_history_and_shared_initialization(self):
        bank, ids = example()
        init = []
        for arch in nets.Arch:
            info = nets.prepare(bank, arch)
            theta = nets.initialize(info, arch, ids)
            w = nets.unpack(theta, arch)
            np.testing.assert_array_equal(
                info.x[2], COUNTS[: 84 if arch == nets.Arch.SINGLE else 28] / 3
            )
            np.testing.assert_array_equal(w.shift1, 0)
            np.testing.assert_array_equal(w.shift2, 0)
            np.testing.assert_array_equal(w.shift3, 0)
            rng = stream(Purpose.WEIGHTS, *ids[2])
            for matrix in (w.layer1, w.layer2, w.layer3):
                a, b = matrix.shape[1:]
                limit = sqrt(6 / (a + b))
                np.testing.assert_array_equal(
                    matrix[2], rng.uniform(-limit, limit, size=(a, b))
                )
            self.assertEqual(theta.shape, (3, arch.size))
            self.assertFalse(np.array_equal(w.layer1[1], w.layer1[2]))
            if arch.width == 7:
                self.assertEqual(arch.size, 1090)
                self.assertEqual(
                    arch.trainable,
                    943 if arch in (nets.Arch.FIXED, nets.Arch.SVD) else 1090,
                )
                init.append(theta)
            if arch == nets.Arch.SVD:
                np.testing.assert_allclose(
                    w.target, spectrum.fit(bank.pair).z[:, :, :7]
                )
        self.assertEqual(len(init), 4)
        np.testing.assert_array_equal(
            np.stack(init)[:, :, :943], np.tile(init[0][:, :943], (4, 1, 1))
        )

    def test_losses_from_elementary_observations(self):
        bank, ids = example()
        for arch in nets.Arch:
            info = nets.prepare(bank, arch)
            p, c = info.p, info.c
            theta = nets.initialize(info, arch, ids)
            result = nets.forecast(info, arch, theta)
            self.assertTrue(result.valid.all())
            q = result.out
            if arch.aligned:
                # A sum over individual purchased target distances, and
                # independently the weighted probability error.
                df = result.f[:, :, None] - result.z[:, None]
                obj = ((df**2).sum(-1) * p).sum((1, 2))
                self.assertLess(result.center.max(), 1.0e-13)
                self.assertLess(result.white.max(), 1.0e-13)
                r = p.sum(2, keepdims=True)
                m2 = ((p - r * c[:, None]) ** 2 / r / c[:, None]).sum((1, 2))
                err = (r * (p / r - q) ** 2 / c[:, None]).sum((1, 2))
                np.testing.assert_allclose(obj, arch.width - m2 + err, atol=5.0e-14)
                self.assertTrue(
                    (obj >= spectrum.fit(bank.pair).optimum(arch.width) - 1.0e-11).all()
                )
            elif arch == nets.Arch.DIRECT:
                r = p.sum(2, keepdims=True)
                obj = (r * (decoder.signed(p / r) - q) ** 2).sum((1, 2))
            else:
                np.testing.assert_allclose(q.sum(-1), 1)
                obj = -(np.log(q.reshape(p.shape)) * p).sum((1, 2))
            np.testing.assert_allclose(obj, result.loss, atol=5.0e-14)

    def test_bad_rows_do_not_change_neighbors(self):
        bank, ids = example()
        for arch in nets.Arch:
            first = nets.prepare(bank, arch)
            theta = nets.initialize(first, arch, ids)
            before = nets.forecast(first, arch, theta)
            limited = banks.Bank(bank.one.copy(), bank.pair.copy())
            limited.one[1, 7, 0] = np.inf
            limited.pair[1, 7, 0] = np.nan
            info = nets.prepare(limited, arch)
            damaged = theta.copy()
            damaged[2, 0] = np.nan
            after = nets.forecast(info, arch, damaged)
            np.testing.assert_array_equal(after.valid, [True, False, False])
            np.testing.assert_array_equal(before.out[0], after.out[0])
            self.assertTrue(np.isfinite(after.out).all())
            with self.assertRaises(ValueError):
                nets.forecast(info, arch, theta[:, :-1])
            with self.assertRaises(ValueError):
                nets.initialize(info, arch, ids[:, :-1])

    def test_cholesky_failure_is_specific_to_the_fit(self):
        bank, ids = example()
        for arch in (nets.Arch.JEPA7, nets.Arch.JEPA9, nets.Arch.FIXED, nets.Arch.SVD):
            info = nets.prepare(bank, arch)
            theta = nets.initialize(info, arch, ids)
            target = nets.unpack(theta, arch).target
            target[1, :, 0] = 0
            answer = nets.forecast(info, arch, theta)
            np.testing.assert_array_equal(answer.valid, [True, False, True])

    def test_zero_heads_for_categorical_and_signed_models(self):
        bank, ids = example()
        for arch in (nets.Arch.CATEGORICAL, nets.Arch.SINGLE, nets.Arch.DIRECT):
            info = nets.prepare(bank, arch)
            theta = nets.initialize(info, arch, ids)
            theta[:, 768:] = 0
            ans = nets.forecast(info, arch, theta)
            if arch == nets.Arch.CATEGORICAL:
                expected = np.tile(info.c[:, None], (1, 28, 1))
            else:
                expected = 0 if arch == nets.Arch.DIRECT else 1 / 3
            np.testing.assert_allclose(ans.out, expected)

    def test_fixed_target_has_reference_orientation_without_renormalization(self):
        raw = np.repeat(
            np.array([[2, 2], [2, 3], [3, 2], [3, 3]], np.uint8), 128, axis=0
        )[None, :, None, :].repeat(4, 2)
        raw[:, :, 3, :] = [1, 0]
        bank = banks.smooth(banks.full(raw), 128)
        arch = nets.Arch.SVD
        x = nets.prepare(bank, arch)
        init = nets.initialize(x, arch, np.array([[0, 0, 1, 1, 0]]))
        np.testing.assert_array_equal(
            nets.unpack(init, arch).target, spectrum.fit(bank.pair).z[:, :, :7]
        )

        with self.assertRaises(ValueError):
            spectrum.fit(bank.pair, normalized=True)
