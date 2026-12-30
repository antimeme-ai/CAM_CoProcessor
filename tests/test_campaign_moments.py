"""Independent product and exposure calculations, including unbought replies."""

import unittest
from itertools import permutations
from pathlib import Path

import numpy as np

from scripts.campaign import (
    banks,
    bridge,
    exact,
    layout,
    moments,
    plans,
    population,
)


def direct(law, signed):
    if signed:
        g = plans.gains(13) / 12
        vals = np.stack((law @ g, law[:, :, 1] - law[:, :, 2]), axis=-1).reshape(
            len(law), 4
        )
    else:
        vals = law[:, :, 1:].reshape(len(law), 4)
    return np.array([np.prod(vals[:, t], axis=1).mean() for t in moments.TERMS])


def term(a, b, c, d):
    return moments.TERMS.index((0,) * a + (1,) * b + (2,) * c + (3,) * d)


def assigned(letters, t):
    # Ordered samples without replacement given a named west category.
    coefs = []
    for ids in permutations(range(len(letters)), len(t)):
        if all(2 + j // 2 == letters[i][0] for i, j in zip(ids, t, strict=True)):
            coefs.append(
                np.prod(
                    [
                        (
                            plans.gains(13)[letters[i][1] - 1] / 12
                            if j % 2 == 0
                            else {1: 0, 2: 1, 3: -1}[letters[i][1]]
                        )
                        for i, j in zip(ids, t, strict=True)
                    ]
                )
            )
    return np.mean(coefs) if coefs else None


class Products(unittest.TestCase):
    def test_exact_basis_pricing_and_repricing(self):
        self.assertEqual(len(moments.TERMS), 70)
        for i in [0, 1]:
            law = population.study(i, 1)[0]
            m = exact.masses(law) / 8.0e8
            for signed in (True, False):
                coordinates = direct(law / 100, signed)[None]
                np.testing.assert_allclose(
                    moments.likelihoods(coordinates, signed)[0], m, atol=2.0e-15
                )
                for fee in (13, 14):
                    expected = (12 - fee / 2) * m[:84, None] - 12 * m[
                        layout.NEXT[:, [0, 3]]
                    ]
                    predicted = moments.gains(coordinates, fee, signed)
                    np.testing.assert_allclose(predicted[0], expected, atol=1.0e-14)
                    if signed:
                        # Erase pure contrasts not used at this price.
                        keep = np.array(
                            [
                                0 in t or 2 in t or (fee == 14 and len(t) <= 3)
                                for t in moments.TERMS
                            ]
                        )
                        self.assertEqual(keep.sum(), 55 if fee == 13 else 65)
                        pruned = coordinates * keep
                        np.testing.assert_allclose(
                            moments.gains(pruned, fee, True), predicted, atol=1.0e-14
                        )
                    chosen = moments.decide(coordinates, fee, signed)
                    np.testing.assert_array_equal(
                        chosen.code, exact.oracle(law, fee).code
                    )

    def test_the_signed_maps_have_the_required_dimensions(self):
        coefficients = moments.gains(np.eye(70), 13, True).reshape(70, -1)
        self.assertEqual(np.linalg.matrix_rank(coefficients), 55)
        self.assertEqual(
            np.count_nonzero(np.any(abs(coefficients) > 1.0e-12, axis=1)), 55
        )
        updated = moments.gains(np.eye(70), 14, True).reshape(70, -1)
        self.assertEqual(
            np.linalg.matrix_rank(np.column_stack([coefficients, updated])), 65
        )

    def test_full_moment_averages_distinct_assignments_within_each_campaign(self):
        data = np.array(
            [
                [
                    [[2, 1], [2, 2], [2, 3], [3, 2]],
                    [[2, 1], [3, 2], [2, 2], [3, 3]],
                    [[1, 0], [1, 0], [1, 0], [2, 3]],
                ]
            ],
            np.uint8,
        )
        estimate = moments.measure(data, 1, True)
        for i, t in enumerate(moments.TERMS):
            values = [assigned([(int(w), int(n)) for w, n in p], t) for p in data[0]]
            paid = [x for x in values if x is not None]
            self.assertEqual(estimate.count[0, i], len(paid))
            self.assertAlmostEqual(estimate.numerator[0, i], sum(paid))
        with self.assertRaises(ValueError):
            estimate.recover(0)
        only_empty = np.tile([1, 0], (1, 7, 4, 1)).astype(np.uint8)
        for signed in (True, False):
            back = moments.measure(only_empty, 1, signed).recover(128)
            np.testing.assert_allclose(
                moments.likelihoods(back, signed)[0], banks.PRIOR, atol=1.0e-14
            )

    def test_degree_specific_averages_reverse_an_action(self):
        data = np.array(
            [[[[2, 2]] + [[1, 0]] * 3] * 25 + [[[2, 1]] * 2 + [[1, 0]] * 2] * 39],
            np.uint8,
        )
        row = layout.ROW[0, 2, 0]
        for signed, offer, code in [(False, -1.178781249, 0), (True, 0.733856230, 26)]:
            q = moments.measure(data, 1, signed).recover(16)
            plan = moments.decide(q, 13, signed)
            self.assertAlmostEqual(plan.offers[0, row, 0], offer, places=8)
            self.assertEqual(plan.code[0, row], code)


class Selective(unittest.TestCase):
    def test_prior_only_lower_and_observed_upper_terms(self):
        data = np.array([[[[2, 2], [2, 2], [2, 1], [3, 2]]]], np.uint8)
        raw = moments.measure(data, 4)
        lower, cube = term(2, 0, 1, 0), term(3, 0, 1, 0)
        self.assertEqual(raw.count[0, lower], 0)
        self.assertEqual(raw.count[0, cube], 1)
        q = raw.recover(16)
        self.assertAlmostEqual(q[0, lower], 5 / 128)
        self.assertAlmostEqual(q[0, cube], 5 / 128 - 1905 / 4947)

    def test_recover_the_four_top_powers_in_both_orientations(self):
        for w in [2, 3]:
            v = 5 - w
            # 231 is paid. 321 has no singleton and does not double the rate.
            cases = []
            for triple in [
                (2, 2, 1),
                (2, 3, 1),
                (3, 2, 1),
                (3, 3, 1),
                (2, 2, 3),
                (3, 2, 2),
            ]:
                paid = triple in [(2, 2, 1), (2, 3, 1), (3, 3, 1), (2, 2, 3)]
                cases.append([[v, 2 if paid else 0], *[[w, x] for x in triple]])
            # 2+2 sources for L0,L1,L2. The two mixed orders count half.
            for pair in [(2, 2), (2, 3), (3, 3)]:
                cases.append([[w, pair[0]], [w, pair[1]], [v, 2], [v, 1]])
            data = np.array([cases], np.uint8)
            s = moments.measure(data, 4)
            slot = lambda j, w=w: (
                term(3 - j, j, 1, 0) if w == 2 else term(1, 0, 3 - j, j)
            )
            lower = lambda j, w=w: (
                term(2 - j, j, 1, 0) if w == 2 else term(1, 0, 2 - j, j)
            )
            for k in range(4):
                i = slot(k)
                self.assertEqual(s.count[0, i], 6)
                self.assertEqual(s.numerator[0, i], 1)
                self.assertAlmostEqual(s.chance[i], 0.1024)
            low = s.recover(1.0e-15)[0]
            np.testing.assert_allclose(
                low[[lower(k) for k in range(3)]], [1 / 3, 1 / 6, 1 / 3], atol=1.0e-14
            )
            np.testing.assert_allclose(
                low[[slot(k) for k in range(4)]],
                [0, 1 / 6, -1 / 6, 1 / 3],
                atol=1.0e-14,
            )
            self.assertTrue((moments.likelihoods(low[None], False) < -1.0e-4).any())

    def test_an_eligible_zero_is_different_from_no_exposure(self):
        none = np.array([[[[1, 0]] * 4]], np.uint8)
        eligible = np.array([[[[2, 1], [2, 0], [2, 0], [3, 0]]]], np.uint8)
        x = moments.measure(np.concatenate([none, eligible]), 4)
        i = term(2, 1, 1, 0)
        np.testing.assert_array_equal(x.numerator[:, i], [0, 0])
        np.testing.assert_array_equal(x.count[:, i], [0, 1])
        q = x.recover(128)
        self.assertGreater(q[0, i], q[1, i])
        self.assertAlmostEqual(q[0, i], banks.PRIOR[layout.INDEX[(1, 1, 2, 4)]])
        self.assertAlmostEqual(q[1, i], q[0, i] * 128 * 0.1024 / (1 + 128 * 0.1024))
        np.testing.assert_allclose(
            moments.likelihoods(q[:1], False)[0], banks.PRIOR, atol=1.0e-14
        )
        for rule in [2, 0]:
            with self.assertRaises(ValueError):
                moments.measure(none, rule)
        with self.assertRaises(ValueError):
            moments.measure(eligible, 4, True)
        bad = np.array([[[[2, 2], [2, 3], [2, 1], [3, 0]]]], np.uint8)
        with self.assertRaises(ValueError):
            moments.measure(bad, 4)

    @unittest.skipUnless(
        Path("target/release/cam-campaign").is_file(), "build cam-campaign"
    )
    def test_every_primitive_event_matches_the_exact_joint_distribution(self):
        laws = [population.study(f, 1)[0] for f in (0, 1)]
        for rule, signed in [(1, True), (1, False), (3, False), (4, False), (5, False)]:
            data, _ = bridge.collect(population.REPRESENTATIVES, rule)
            # One row per possible outcome, then exact law weights. These
            # weights never enter an actual fitted campaign.
            exact_terms = moments.measure(data[:, None], rule, signed)
            for law in laws:
                w = population.weights(law)
                first = w / w.sum()
                numer = first @ exact_terms.numerator
                observed = first @ exact_terms.count
                np.testing.assert_allclose(observed, exact_terms.chance, atol=2.0e-15)
                q = exact_terms.transform(numer / observed)
                np.testing.assert_allclose(q, direct(law / 100, signed), atol=1.0e-14)
