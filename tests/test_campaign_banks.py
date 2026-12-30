"""Reference assignments always name actual, distinct source pieces."""

import unittest
from itertools import combinations, product

import numpy as np

from scripts.campaign import banks, layout, plans, probability


def full_data():
    values = [(1, 0)] + list(product([2, 3], [1, 2, 3]))
    return np.array(list(product(values, repeat=4)), np.uint8)


def single_campaign(pieces):
    one = np.zeros((84, 6))
    pair = np.zeros((28, 21))
    eligible = [j for j, (w, _) in enumerate(pieces) if w != 1]
    result = [3 * (int(w) - 2) + int(n) - 1 for w, n in pieces]
    for width in [1, 2]:
        for target in combinations(eligible, width):
            left = sorted(set(eligible) - set(target))
            for d in range(len(left) + 1):
                for earlier in combinations(left, d):
                    h = layout.INDEX[tuple(sorted(result[j] for j in earlier))]
                    if width == 1:
                        one[h, result[target[0]]] += 1
                    else:
                        t = tuple(sorted(result[j] for j in target))
                        pair[h, layout.INDEX[t] - 7] += 1
    return one, pair


class Banks(unittest.TestCase):
    def test_assignment_counts_match_every_four_piece_multiset(self):
        data = full_data()
        got = banks.full(data[:, None])
        self.assertEqual(got.one.shape, (2401, 84, 6))
        self.assertEqual(got.pair.shape, (2401, 28, 21))
        for i, pieces in enumerate(data):
            x, y = single_campaign(pieces)
            np.testing.assert_array_equal(got.one[i], x)
            np.testing.assert_array_equal(got.pair[i], y)
        one = got.one[-1]
        pair = got.pair[-1]
        for k, expected in [(one, [4, 12, 12, 4]), (pair, [6, 12, 6])]:
            self.assertEqual(
                [
                    k[layout.COUNTS[: len(k)].sum(1) == i].sum()
                    for i in range(len(expected))
                ],
                expected,
            )

    def test_the_group_is_the_unit_even_for_repeated_values(self):
        a = np.array([[[2, 1]] * 4, [[3, 3]] * 4], np.uint8)
        b = np.array([[[2, 1], [3, 3]] * 2] * 2, np.uint8)
        raw = banks.full(np.stack([a, b]))
        np.testing.assert_array_equal(raw.one[0, 0], raw.one[1, 0])
        self.assertEqual(raw.pair[0, 0, 5], 0)
        self.assertEqual(raw.pair[1, 0, 5], 8)
        self.assertEqual(raw.pair[0, 0, 0], 6)
        np.testing.assert_array_equal(
            raw.pair[1], banks.full(b[None, ::-1, ::-1]).pair[0]
        )
        partial = a.copy()
        partial[0, 1:, 1] = 0
        with self.assertRaises(ValueError):
            banks.full(partial[None])
        hist = banks.grouped(partial[None], 2)
        self.assertEqual(hist[0, 1], 1)
        self.assertEqual(hist[0, -1], 1)
        self.assertEqual(hist.sum(), 2)

    def test_probability_bank_recovers_the_exact_row_and_column_laws(self):
        t = np.array(
            [
                [
                    [[0.25, 0.25, 0.5], [0.25, 0.5, 0.25]],
                    [[0.05, 0.05, 0.90], [0.90, 0.04, 0.06]],
                ]
            ]
        )
        m = probability.masses(t, np.array([[0.7, 0.3]]))
        raw = banks.expected(m)
        np.testing.assert_allclose(
            banks.single(raw.one), probability.one(m), atol=1.0e-14
        )
        # Give every ordered outcome its actual probability, including
        # multiplicity of repeated values and a west failure anywhere.
        pr = np.zeros(2401)
        for factors, p in zip(t[0], [0.7, 0.3], strict=True):
            mass = np.r_[0.2, 0.4 * factors.ravel()]
            pr += p * np.array([np.prod(seq) for seq in product(mass, repeat=4)])
        assignments = banks.full(full_data()[:, None])
        for a, b in [(raw.one, assignments.one), (raw.pair, assignments.pair)]:
            np.testing.assert_allclose(
                a[0], np.einsum("i,ijk->jk", pr, b), atol=1.0e-14
            )
        x = raw.pair[0]
        np.testing.assert_allclose(x.sum(0) / x.sum(), x[0] / x[0].sum(), atol=1.0e-14)

    def test_dirichlet_prior_is_a_shared_draw_inside_one_campaign(self):
        m = banks.PRIOR
        self.assertEqual(m.shape, (210,))
        for i, h in enumerate(layout.H):
            value = 1.0
            for w in range(2):
                counts = [h.count(3 * w + j) for j in range(3)]
                for b, k in zip([0.5, 0.25, 0.25], counts, strict=True):
                    value *= np.prod(b + np.arange(k))
                value /= np.prod(1 + np.arange(sum(counts)))
            self.assertAlmostEqual(m[i], value)
        b = banks.expected(m[None])
        for x, mass in [
            (b.one, [3.2, 7.68, 6.144, 1.6384]),
            (b.pair, [3.84, 6.144, 2.4576]),
        ]:
            for i, y in enumerate(mass):
                self.assertAlmostEqual(
                    x[0, layout.COUNTS[: x.shape[1]].sum(1) == i].sum(), y
                )
        p = plans.solve(banks.single(b.one), 13)
        self.assertAlmostEqual(p.offers[0, 4, 0], 0.75)
        self.assertAlmostEqual(p.offers[0, 3, 0], -0.5)
        self.assertEqual(p.code[0, 3], 0)
        empty = np.tile(np.array([1, 0], np.uint8), (2, 13, 4, 1))
        raw = banks.full(empty)
        self.assertFalse(raw.pair.any())
        for strength in [2, 16, 128]:
            smooth = banks.smooth(raw, strength)
            np.testing.assert_allclose(
                smooth.pair, np.repeat(strength * b.pair, 2, axis=0)
            )
            np.testing.assert_array_equal(
                plans.solve(banks.single(smooth.one), 13).code[0], p.code[0]
            )
        with self.assertRaises(ValueError):
            banks.single(raw.one)

    def test_deletion_backoff_counts_repeated_history_positions(self):
        freq = np.zeros((1, 84, 6))
        freq[0, 0, 0] = 4
        freq[0, 1, 1] = 4
        freq[0, 2, 2] = 4
        # No higher exposures. Removing an observation at each level
        # propagates the average of three distinct positions in 001.
        q = banks.backoff(freq, False)
        np.testing.assert_allclose(q[0, 0, 0], [0.75, 0.125, 0.125])
        np.testing.assert_allclose(q[0, 1, 0], [0.375, 0.5625, 0.0625])
        np.testing.assert_allclose(q[0, 2, 0], [0.375, 0.0625, 0.5625])
        np.testing.assert_allclose(
            q[0, layout.INDEX[(0, 0, 1)], 0], (2 * q[0, 1, 0] + q[0, 2, 0]) / 3
        )
        np.testing.assert_allclose(q[0, 0, 1], [0.5, 0.25, 0.25])
        pair = banks.backoff(np.zeros((1, 28, 21)), True)
        np.testing.assert_allclose(pair.sum(-1), 1)
        self.assertAlmostEqual(pair[0, 0, 0], 0.25**2)
        self.assertAlmostEqual(pair[0, 0, 5], 2 * 0.25 * 0.125)
