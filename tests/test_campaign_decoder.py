"""Symmetric outcome probabilities, common marginals and priceable targets."""

import unittest

import numpy as np

from scripts.campaign import banks, decoder, examples, layout, plans, probability


def conditional(bank):
    return bank.pair / bank.pair.sum(-1, keepdims=True)


def simplex_fallback(n):
    return np.full((n, 84, 2, 3), 1 / 3)


class Recovery(unittest.TestCase):
    def test_population_joint_prediction_needs_no_transport(self):
        m = np.concatenate((examples.earned(), banks.PRIOR[None]))
        p = conditional(banks.expected(m))
        q = probability.one(m)
        actual = probability.pair(m)
        got = decoder.reconcile(p, q)
        np.testing.assert_allclose(got.joint, actual, atol=2.0e-15)
        np.testing.assert_allclose(got.local, actual, atol=2.0e-15)
        np.testing.assert_allclose(got.one[:, :28], q[:, :28], atol=2.0e-15)
        np.testing.assert_allclose(got.one[:, 28:], q[:, 28:], atol=2.0e-15)
        self.assertFalse(got.negative.any())
        self.assertFalse(got.missing.any())
        self.assertLess(float(got.block_error.max()), 1.0e-14)
        self.assertLess(float(got.drift.max()), 1.0e-14)

    def test_transport_assigns_excess_proportionally_for_both_marginals(self):
        s = np.array([[0.70, 0.30, 0], [0.1, 0.4, 0.5]])
        t = np.array([[0.10, 0.5, 0.4], [0.4, 0.4, 0.2]])
        moved = decoder.transport(s, t)
        np.testing.assert_allclose(moved.sum(-1), 1)
        np.testing.assert_allclose(s[:, None, :] @ moved, t[:, None, :], atol=5.0e-16)
        np.testing.assert_allclose(
            moved[0], [[1 / 7, 2 / 7, 4 / 7], [0, 1, 0], [0, 0, 1]], atol=5.0e-16
        )
        np.testing.assert_allclose(
            moved[1], [[1, 0, 0], [0, 1, 0], [0.6, 0, 0.4]], atol=5.0e-16
        )

    def test_a_missing_block_uses_only_the_common_fitted_forecasts(self):
        # Concentrate on one repeated same-grade pair. The other three
        # type blocks are missing. A negative same-type cell is clipped.
        cell = np.zeros((1, 28, 21))
        cell[:, :, 0] = 1.25
        cell[:, :, 1] = -0.25
        q = simplex_fallback(1)
        q[:, :, 0] = [0.5, 0.1, 0.4]
        q[:, :, 1] = [0.1, 0.6, 0.3]
        q0 = q.copy()
        got = decoder.reconcile(cell, q)
        np.testing.assert_array_equal(q, q0)
        self.assertEqual(got.missing.sum(), 28 * 3)
        self.assertEqual(got.negative.sum(), 28)
        self.assertGreater(float(got.block_error.max()), 0.5)
        np.testing.assert_allclose(got.local[0, 0, 0, 0], np.diag([1, 0, 0]))
        np.testing.assert_allclose(
            got.local[0, 0, 0, 1], np.outer(q[0, 0, 0], q[0, 0, 1])
        )
        np.testing.assert_allclose(got.one[0, 0, 0], [0.75, 0.05, 0.20])
        np.testing.assert_allclose(got.one[0, 0, 1], [0.1, 0.6, 0.3])
        self.assertGreater(float(got.drift.max()), 0.49)

    def test_adversarial_decoders_return_coherent_finite_pair_quotes(self):
        rng = np.random.default_rng(358)
        q = rng.dirichlet([0.5, 0.2, 0.3], size=(31, 84, 2))
        raw = rng.normal(size=(31, 28, 21))
        raw -= (raw.sum(-1, keepdims=True) - 1) / 21
        got = decoder.reconcile(raw, q)
        self.assertTrue(np.all(got.joint >= 0))
        np.testing.assert_allclose(got.joint.sum((-1, -2)), 1, atol=5.0e-14)
        np.testing.assert_allclose(
            got.joint, got.joint.transpose(0, 1, 3, 2, 5, 4), atol=5.0e-14
        )
        for t in (0, 1):
            np.testing.assert_allclose(
                got.joint[:, :, :, t].sum(-1), got.one[:, :28], atol=5.0e-14
            )
        for invalid in [raw * 1.1, raw[:, :27], raw * np.nan]:
            with self.assertRaises(ValueError):
                decoder.reconcile(invalid, q)
        quotes = plans.quote(got.joint, 13)
        np.testing.assert_allclose(
            quotes.first[:, :, :, 0], quotes.first[:, :, :, 1], atol=2.0e-13
        )


class SignedTargets(unittest.TestCase):
    def test_nine_signed_targets_match_true_plan_contributions_at_both_prices(self):
        # Include the 47 example and a random positive mixture.
        rng = np.random.default_rng(25)
        mixture = rng.dirichlet([0.1, 0.3, 0.2], size=(3, 8, 2))
        m = np.concatenate(
            (
                examples.earned(),
                banks.PRIOR[None],
                probability.masses(mixture, np.ones((3, 8)) / 8),
            )
        )
        q = probability.one(m)
        actual = probability.pair(m)
        values = decoder.signed(conditional(banks.expected(m)))
        self.assertEqual(values.shape, (5, 28, 9))
        # One h, per-component signed product, no products of marginals.
        gain = np.array([-6.5, 5.5, 5.5]) / 12
        h = layout.INDEX[(0, 5)]
        for i, law in enumerate(mixture):
            prior = law[:, 0, 0] * law[:, 1, 2]
            prior /= prior.sum()
            y = law @ gain
            d = law[:, :, 1] - law[:, :, 2]
            target = np.hstack(
                [
                    y,
                    (y[:, :, None] * y[:, None, :])[:, [0, 0, 1], [0, 1, 1]],
                    (d[:, :, None] * y[:, None, :]).reshape(8, 4),
                ]
            )
            np.testing.assert_allclose(values[i + 2, h], prior @ target, atol=5.0e-16)
        for fee in (13, 14):
            expected = plans.quote(actual, fee)
            got = decoder.reprice(values, q, fee)
            np.testing.assert_allclose(got.terms.first, expected.first, atol=2.0e-14)
            np.testing.assert_allclose(got.terms.branch, expected.branch, atol=2.0e-14)
            np.testing.assert_allclose(
                got.terms.branch.sum(-1), expected.first.swapaxes(2, 3), atol=2.0e-14
            )
            self.assertFalse(got.repaired.any())
            np.testing.assert_array_equal(
                plans.solve(q, fee, got.terms).code, plans.solve(q, fee, expected).code
            )

    def test_fixed_price_needs_no_contrast_information_but_repricing_uses_it(self):
        m = examples.earned()
        values = decoder.signed(conditional(banks.expected(m)))
        q = probability.one(m)
        other = q[:, :, :, [0, 2, 1]]
        primary = decoder.reprice(values, q, 13)
        swapped = decoder.reprice(values, other, 13)
        np.testing.assert_array_equal(primary.terms.branch, swapped.terms.branch)
        a, b = (decoder.reprice(values, x, 14) for x in (q, other))
        self.assertGreater(float(np.max(abs(a.terms.branch - b.terms.branch))), 0.14)
        # Impossible first means require an explicit projection for transfer.
        values[0, 0, 0] = 1.5
        got = decoder.reprice(values, q, 14)
        self.assertEqual(got.repaired.sum(), 1)
        self.assertTrue(np.all(got.receipt >= 0))
        np.testing.assert_allclose(got.receipt.sum(-1), 1, atol=1.0e-14)
        np.testing.assert_allclose(
            got.terms.branch.sum(-1), got.terms.first.swapaxes(2, 3), atol=2.0e-14
        )


class SharedPopulation(unittest.TestCase):
    def test_equal_marginals_can_still_violate_nonnegative_variance(self):
        q = np.broadcast_to(np.array([0.5, 0.25, 0.25]), (1, 28, 2, 3))
        joint = q[:, :, :, None, :, None] * q[:, :, None, :, None, :]
        joint[0, 0, 0, 0] = [
            [0.05, 0.225, 0.225],
            [0.225, 0.0125, 0.0125],
            [0.225, 0.0125, 0.0125],
        ]
        np.testing.assert_allclose(joint[0, 0, 0, 0].sum(-1), q[0, 0, 0])
        x = decoder.variance_gap(joint)
        self.assertAlmostEqual(x[0, 0], 0.075)
        self.assertLess(float(x[0, 1:].max()), 1.0e-14)
        valid = probability.pair(np.concatenate((examples.earned(), banks.PRIOR[None])))
        self.assertLess(float(decoder.variance_gap(valid).max()), 1.0e-14)
