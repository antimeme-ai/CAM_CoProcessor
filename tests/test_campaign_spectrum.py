"""Independent checks for finite joint prediction, before any optimization."""

import unittest
from unittest.mock import patch

import numpy as np

from scripts.campaign import banks, decoder, plans, population, probability, spectrum


def expected():
    law = np.stack([population.study(i, 1)[0] for i in [0, 1]])
    m = probability.masses(law / 100, np.full((2, 8), 1 / 8))
    return banks.expected(m)


class Decomposition(unittest.TestCase):
    def test_loss_identity_for_every_width_and_zero_intercept(self):
        raw = np.random.default_rng(59).exponential(size=(3, 28, 21))
        fit = spectrum.fit(raw)
        p = raw / raw.sum((1, 2), keepdims=True)
        r, c = p.sum(2), p.sum(1)
        empirical = p / r[..., None]
        np.testing.assert_allclose(fit.p, p)
        np.testing.assert_allclose(
            fit.z.swapaxes(1, 2) @ (c[..., None] * fit.z),
            np.tile(np.eye(20), (3, 1, 1)),
            atol=5.0e-14,
        )
        np.testing.assert_allclose(c[:, None] @ fit.z, 0, atol=2.0e-15)
        np.testing.assert_allclose(fit.f, empirical @ fit.z, atol=1.0e-14)
        total = (p**2 / r[..., None] / c[:, None]).sum((1, 2)) - 1
        for d in (0, 1, 2, 7, 9, 20):
            q = fit.cells(d)
            raw_decode = c[:, None] * (
                1 + fit.f[:, :, :d] @ fit.z[:, :, :d].swapaxes(1, 2)
            )
            np.testing.assert_allclose(q, raw_decode, atol=2.0e-14)
            err = fit.f[:, :, :d, None] - fit.z.transpose(0, 2, 1)[:, None, :d]
            loss = (p * (err**2).sum(2)).sum((1, 2))
            score = (r[..., None] * (empirical - q) ** 2 / c[:, None]).sum((1, 2))
            np.testing.assert_allclose(loss, fit.optimum(d), atol=5.0e-14)
            np.testing.assert_allclose(loss, d - total + score, atol=5.0e-14)
        np.testing.assert_allclose(fit.cells(20), empirical, atol=2.0e-14)
        np.testing.assert_allclose(fit.cells(0), np.repeat(c[:, None], 28, axis=1))
        for d in (-1, 21, 1.5, True):
            with self.assertRaises(ValueError):
                fit.cells(d)

    def test_zero_rank_has_twenty_genuine_nonconstant_columns(self):
        p = np.arange(1, 29, dtype=float)[:, None] * np.arange(1, 22, dtype=float)
        fit = spectrum.fit(p[None])
        self.assertAlmostEqual(fit.s.max(), 0)
        np.testing.assert_allclose(
            fit.cells(20)[0], p / p.sum(1, keepdims=True), atol=1.0e-14
        )
        np.testing.assert_allclose(fit.f, 0, atol=2.0e-15)
        # First pivot in the null block has least column mass.
        v = (np.eye(21) - np.sqrt(fit.c.T @ fit.c))[:, 0]
        np.testing.assert_allclose(
            np.sqrt(fit.c[0]) * fit.z[0, :, 0], v / np.linalg.norm(v), atol=2.0e-14
        )

    def test_cut_inside_a_tied_pair_invariant_to_rotating_the_svd(self):
        a, b = np.eye(28)[:4].reshape(2, 2, 28).transpose(1, 0, 2)
        u = (a - b).T / np.sqrt(2)
        v = u[:21]
        table = (1 / 588 + 0.0007 * (u @ v.T))[None]
        reference = spectrum.fit(table)
        np.testing.assert_allclose(reference.s[0, :2], 0.0007 * np.sqrt(588))
        np.testing.assert_allclose(reference.s[0, 2:], 0, atol=2.0e-15)
        np.testing.assert_allclose(reference.z[0, :, :2], np.sqrt(21) * v, atol=5.0e-14)
        svd = np.linalg.svd

        def twist(*args, **kwargs):
            left, s, right = svd(*args, **kwargs)
            rot = np.eye(20)
            rot[:2, :2] = [[0.8, 0.6], [-0.6, 0.8]]
            rot[2:, 2:] = np.linalg.qr(np.random.default_rng(48).normal(size=(18, 18)))[
                0
            ]
            return left @ rot, s, rot.T @ right

        with patch.object(np.linalg, "svd", side_effect=twist):
            other = spectrum.fit(table)
        np.testing.assert_allclose(other.z, reference.z, atol=1.0e-13)
        np.testing.assert_allclose(other.cells(1), reference.cells(1), atol=1.0e-14)

    def test_spectrum_with_missing_and_empty_support(self):
        raw = np.zeros((3, 28, 21))
        raw[1, 2, 5] = 3
        raw[2, :3, :3] = np.diag([1.0, 2.0, 3.0])
        subset = spectrum.observed(raw)
        np.testing.assert_array_equal(subset.rows, [0, 1, 3])
        np.testing.assert_array_equal(subset.cols, [0, 1, 3])
        self.assertTrue(np.isnan(subset.s[0]).all())
        np.testing.assert_allclose(subset.s[1], 0, atol=2.0e-15)
        np.testing.assert_allclose(subset.s[2, :2], 1, atol=2.0e-15)
        np.testing.assert_allclose(subset.s[2, 2:], 0, atol=2.0e-15)
        with self.assertRaises(ValueError):
            spectrum.fit(raw[1:])
        for invalid in [np.ones((28, 21)), np.full_like(raw, np.nan), -raw, raw[:0]]:
            with self.assertRaises(ValueError):
                spectrum.observed(invalid)

    def test_population_bound_prior_and_empirical_rank(self):
        target = expected()
        data = np.random.default_rng(32)
        w = data.choice([1, 2, 3], size=(2, 512, 4), p=[0.2, 0.4, 0.4])
        n = data.integers(1, 4, size=w.shape) * (w > 1)
        sample = banks.full(np.stack((w, n), axis=-1).astype(np.uint8))
        fitted = banks.smooth(sample, 128)
        prior = banks.expected(banks.PRIOR[None])
        for table, wanted in [(prior, 14), (sample, 20), (fitted, 20)] + [
            (banks.smooth(target, 128 / k), 14) for k in (64, 512, 4096)
        ]:
            s = spectrum.observed(table.pair).s
            np.testing.assert_array_equal((s > 1.0e-10).sum(1), wanted)
        fit = spectrum.fit(target.pair)
        self.assertLessEqual(np.max((fit.s > 1.0e-10).sum(1)), 7)
        np.testing.assert_allclose(fit.cells(7), fit.cells(20), atol=1.0e-13)
        np.testing.assert_allclose(
            fit.s, spectrum.observed(target.pair).s, atol=2.0e-15
        )
        # Replacing the complete empirical table by all directions must
        # survive both reconciliation and compilation.
        one = banks.single(fitted.one)
        a = decoder.reconcile(spectrum.fit(fitted.pair).cells(20), one)
        b = decoder.reconcile(fitted.pair / fitted.pair.sum(2, keepdims=True), one)
        for fee in (13, 14):

            def action(x, fee=fee):
                return plans.solve(x.one, fee, plans.quote(x.joint, fee)).code

            np.testing.assert_array_equal(action(a), action(b))

    def test_roundoff_in_rare_type_conditioning(self):
        for pat, width, fee, row, expected in [
            ([[2, 2], [2, 3], [3, 2], [3, 3]], 20, 14, 100, 0),
            ([[2, 1], [3, 1], [2, 2], [3, 2]], 7, 13, 11, 2),
        ]:
            group = np.repeat(np.array(pat, np.uint8), 128, axis=0)[
                None, :, None, :
            ].repeat(4, 2)
            bank = banks.smooth(banks.full(group), 2)
            one = banks.single(bank.one)
            decisions = []
            for a in [np.ascontiguousarray(bank.pair), np.asfortranarray(bank.pair)]:
                q = decoder.reconcile(spectrum.fit(a).cells(width), one)
                plan = plans.solve(one, fee, plans.quote(q.joint, fee))
                decisions.append(plan.code)
                self.assertEqual(plan.code[0, row], expected)
            np.testing.assert_array_equal(*decisions)
