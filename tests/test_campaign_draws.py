"""Frequencies, histories and the law on a four-blank campaign."""

import unittest
from itertools import combinations_with_replacement, product
from math import comb

import numpy as np

from scripts.campaign import layout as grid
from scripts.campaign import population as pop


def example():
    # A joint draw is quite different from four independent redraws.
    a = [[90, 6, 4], [4, 5, 91]]
    b = [[2, 20, 78], [91, 4, 5]]
    return np.array([a] * 4 + [b] * 4, np.uint8)


class Indices(unittest.TestCase):
    def test_histories_are_exactly_the_210_distinct_count_vectors(self):
        for d in range(5):
            n = sum(comb(k + 5, 5) for k in range(d + 1))
            self.assertEqual(len(set(map(tuple, grid.COUNTS[:n]))), n)
            self.assertTrue(np.all(grid.COUNTS[:n].sum(1) <= d))
        self.assertEqual(grid.COUNTS.shape, (210, 6))
        for h, row in enumerate(grid.NEXT):
            for outcome, child in enumerate(row):
                add = np.eye(6, dtype=int)[outcome]
                np.testing.assert_array_equal(grid.COUNTS[child], grid.COUNTS[h] + add)
        self.assertEqual(grid.NEXT.shape, (84, 6))
        np.testing.assert_array_equal(
            grid.PAIRS, list(combinations_with_replacement(range(6), 2))
        )

    def test_routing_counts_and_legal_action_bytes(self):
        self.assertEqual(grid.ROW.shape, (84, 5, 5))
        seen = set()
        for h, counts in enumerate(grid.COUNTS[:84]):
            d = counts.sum()
            for a, b in product(range(5), repeat=2):
                i = grid.ROW[h, a, b]
                if not 0 < a + b <= 4 - d:
                    self.assertEqual(i, -1)
                    continue
                self.assertNotIn(i, seen)
                seen.add(i)
                self.assertEqual(tuple(grid.STATES[i]), (h, a, b))
                self.assertEqual(grid.ACTIVE[i], d == 0 or a + b > 1)
        self.assertEqual(seen, set(range(285)))
        self.assertEqual(grid.ACTIVE.sum(), 119)
        batch = np.zeros((2, 285), np.uint8)
        grid.validate_policy(batch)
        batch[1, 2] = 3 + 28
        grid.validate_policy(batch)
        for i, b in [(0, 2), (1, 3), (2, 1), (3, 4), (1, 6), (0, 128), (284, 255)]:
            data = batch.copy()
            data[1, i] = b
            with self.assertRaises(ValueError):
                grid.validate_policy(data)
        for bad in [batch[:, :284], batch.astype(float), batch.astype(np.uint16) + 256]:
            with self.assertRaises(ValueError):
                grid.validate_policy(bad)


class Population(unittest.TestCase):
    def test_separate_purposes_and_no_reuse_of_study_51(self):
        reference = pop.study(0, 2)
        np.testing.assert_array_equal(
            reference[0, :, 0, 0], [11, 8, 91, 92, 92, 9, 4, 96]
        )
        for family in range(2):
            laws = np.stack([pop.task(0, family, k) for k in range(12)])
            np.testing.assert_array_equal(laws[2], pop.task(0, family, 2))
            self.assertEqual(laws.shape, (12, 8, 2, 3))
            self.assertTrue(np.all(laws.sum(-1) == 100))
            self.assertTrue(np.all(laws >= 2))
            low = laws[..., 0]
            self.assertTrue(np.all((low <= 12) | (low >= 86)))
            self.assertEqual(bool(np.all((low <= 12).sum(axis=1) == 4)), family == 0)
            pop.distinct(laws, reference)
            with self.assertRaises(ValueError):
                pop.distinct(laws, laws[1:2, ::-1])
            with self.assertRaises(ValueError):
                pop.distinct(np.concatenate([laws, laws[:1]]))
        a, b = [pop.stream(i, 0, 0, 1, 1).integers(9999, size=8) for i in [1, 2]]
        self.assertFalse(np.array_equal(a, b))
        for invalid in [
            np.ones((8, 2, 3), np.uint8),
            example()[None],
            example().astype(float),
            np.array(example(), int) + 256,
        ]:
            with self.assertRaises(ValueError):
                pop.weights(invalid)

    def test_each_of_the_ordered_cases_has_its_integer_probability(self):
        law = example()
        for redraw in [False, True]:
            weights = pop.weights(law, redraw)
            self.assertEqual(weights.dtype, np.int64)
            self.assertEqual(weights.shape, (2401,))
            self.assertEqual(weights.sum(), 4000**4 if redraw else 8 * 500**4)
            # A and B have four copies apiece. 0 is a collapsed west failure.
            a = [100, 180, 12, 8, 8, 10, 182]
            b = [100, 4, 40, 156, 182, 8, 10]
            for i, seq in enumerate(product(range(7), repeat=4)):
                if redraw:
                    expected = np.prod([4 * (a[j] + b[j]) for j in seq])
                else:
                    expected = 4 * sum(np.prod([row[j] for j in seq]) for row in [a, b])
                self.assertEqual(weights[i], expected)
        e = sum(7**k for k in range(4))
        ratio = (
            pop.weights(law)[e] / (8 * 500**4) / (pop.weights(law, True)[e] / 4000**4)
        )
        self.assertGreater(ratio, 7)

    def test_actual_class_sampler_uses_one_fresh_slot_per_campaign(self):
        law = example()
        draw = lambda n, rep: pop.sample(law, n, pop.stream(2, 0, 1, 2, rep))
        profile = draw(100_000, 0)
        self.assertEqual(profile.shape, (100_000, 4))
        self.assertEqual(profile.dtype, np.uint8)
        self.assertTrue(np.all(profile < 25))
        np.testing.assert_array_equal(draw(120, 1), draw(120, 1))
        self.assertFalse(np.array_equal(profile[:120], draw(120, 1)))
        # Count all 25 marginal physical profiles, including within-grade splits.
        expected = []
        for a, b in product(range(5), repeat=2):
            w, n = a // 2, b // 2
            nw, nn = [2, 2, 1][w], [2, 2, 1][n]
            pr = [0.34, 0.33, 0.33][n] if w == 0 else law[:, w - 1, n].mean() / 100
            expected.append([0.2, 0.4, 0.4][w] * pr / nw / nn)
        np.testing.assert_allclose(
            np.bincount(profile.ravel(), minlength=25) / 400_000, expected, atol=0.0025
        )
        w = profile // 5 // 2
        n = profile % 5 // 2
        hits = (w == 1) & (n == 0)
        joint = np.mean(hits[:, 0] & hits[:, 1])
        self.assertAlmostEqual(joint, (0.36**2 + 0.008**2) / 2, delta=0.003)
        lag = np.mean(hits[1:, 0] & hits[:-1, 1])
        self.assertAlmostEqual(lag, 0.184**2, delta=0.003)
