"""Small independent oracles for the two-intervention experiment."""

from itertools import combinations
from math import comb
import unittest

import numpy as np
from numpy.testing import assert_array_equal

from scripts.interventions.metrics import assess, shortlist


WIDTHS = (1, 2, 4)
EMPTY = np.empty((0, 4), dtype=np.uint32)


def table(n, info, outcomes, learned=EMPTY, *, components=1, dual=0, cert=0, stop=(100, 0)):
    return assess(n, components, np.asarray(info, dtype=np.uint32).reshape(-1, 5),
                  dual, cert, stop, np.asarray(outcomes, dtype=np.uint32).reshape(-1, 8),
                  np.asarray(learned, dtype=np.uint32).reshape(-1, 4))


class LearnedOrder(unittest.TestCase):
    def test_ties_use_numeric_code_and_short_rows_have_zero_tail(self):
        codes = [981, 1, 226, 225, 7, 4]
        assert_array_equal(shortlist(codes, np.zeros(6)), [1, 4, 7, 225])
        assert_array_equal(shortlist([7, 3], [0.2, 0.2 + 1e-10]), [3, 7, 0, 0])
        assert_array_equal(shortlist([3, 7], [0.2, 0.2 + 1e-10]), [3, 7, 0, 0])
        assert_array_equal(shortlist([], []), [0, 0, 0, 0])

    def test_even_quantization_with_adjacent_binary64_values(self):
        for p in (1, 3, -1, -3):
            mid = p / 512
            scores = [np.nextafter(mid, np.inf), mid, np.nextafter(mid, -np.inf)]
            # At 1/512 the lower integer is 195312, at 3/512 it is 585937.
            expected = [9, 1, 5, 0] if p in (1, -3) else [5, 9, 1, 0]
            assert_array_equal(shortlist([9, 5, 1], scores), expected)

    def test_scaled_keys_are_consecutive_binary64_integers(self):
        for sign in (-1, 1):
            limit = sign * (2**53 - 1) / 1e8
            assert_array_equal(shortlist([1], [limit]), [1, 0, 0, 0])
            with self.subTest(sign=sign), self.assertRaises(ValueError):
                shortlist([1], [sign * 2**53 / 1e8])

    def test_invalid_learned_input(self):
        for codes, scores in (([0], [1]), ([11186], [1]), ([10, 10], [0, 1]),
                              ([1, 2], [1]), ([1], [[1]]), ([1], [float("inf")]),
                              ([1], [float("nan")]), ([1], [1e308])):
            with self.subTest(codes=codes, scores=scores), self.assertRaises(ValueError):
                shortlist(codes, scores)


class ReferenceOrder(unittest.TestCase):
    def test_all_promotions_ties_permutations_and_fallbacks(self):
        # A lower code loses the progress tie on worst-body gain. It wins
        # the two-patch tie on connected, split and summed gain alone.
        info = np.array([
            [55, 0, 0, 3, 0], [61, 0, 0, 4, 0], [71, 0, 0, 4, 0],
            [301, 8, 0, 3, 4], [302, 8, 1, 3, 4], [303, 11, 1, 6, 2],
            [304, 9, 1, 5, 3], [305, 11, 2, 4, 3],
        ], dtype=np.uint32)
        learned = [[71, 305, 61, 303], [0, 0, 0, 0]]
        progress = [305, 303, 304, 302]
        expected = np.array([
            [55, 61, 71, 301], progress, [303, 304, 305, 61],
            [302, 301, 305, 304], [305, 61, 303, 304], [305, 301, 303, 304],
            [71, 305, 303, 304], [303, 305, 304, 302], learned[0], progress,
        ])
        rng = np.random.default_rng(413)
        for _ in range(10):
            perm = rng.permutation(len(info))
            results = np.tile([0, 0, 93, 7, 5, 0, 2, 800], (len(info), 1))
            a = table(4, info[perm], results, learned, components=2, dual=71, cert=303)
            assert_array_equal(a.proposals, expected)
            self.assertEqual(a.winners.shape, (3, 12))
            self.assertEqual(a.values.shape, (3, 12, 10))
            b = table(4, info[perm], results[::-1], learned)
            assert_array_equal(b.proposals[5], expected[4])
            assert_array_equal(b.proposals[6:8], [progress, progress])

    def test_information_skips_the_progress_leader_without_a_probe(self):
        info = [[226, 12, 3, 6, 4], [227, 11, 1, 3, 4],
                [228, 10, 1, 4, 4], [229, 10, 2, 4, 4]]
        a = table(4, info, [[0, 0, 80, 8, 0, 0, 2, 500]] * 4)
        assert_array_equal(a.proposals[4], [226, 227, 229, 228])
        assert_array_equal(a.proposals[5], [226, 228, 227, 229])

    def test_unavailable_or_malformed_proposals(self):
        info = [[2, 0, 0, 1, 2], [226, 2, 1, 0, 2]]
        outcomes = [[0, 0, 98, 4, 0, 0, 1, 298]] * 2
        for kwargs in (dict(dual=1), dict(cert=100), dict(learned=[[2, 2, 0, 0]]),
                       dict(learned=[[0, 2, 0, 0]]), dict(learned=[[226, 0, 0, 0]]),
                       dict(learned=[[226, 5, 0, 0]])):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                table(2, info, outcomes, **kwargs)
        with self.assertRaises(ValueError):
            table(2, [info[0]] * 2, outcomes)


class Outcomes(unittest.TestCase):
    def test_lexicographic_winner_and_stop_use_only_the_five_physical_fields(self):
        # Use the same two choices for every coordinate. Costlier search and
        # extra probe counts cannot override a tie broken by code.
        for left, right, winner in (
                ([1, 2, 1, 5, 0], [2, 2, 4, 6, 1], 306),
                ([1, 2, 3, 6, 2], [1, 1, 2, 5, 0], 305),
                ([1, 1, 5, 5, 0], [1, 1, 4, 6, 1], 306),
                ([1, 1, 4, 6, 0], [1, 1, 4, 5, 3], 306),
                ([1, 1, 4, 6, 3], [1, 1, 4, 6, 2], 306),
                ([1, 1, 4, 6, 3], [1, 1, 4, 6, 3], 305)):
            info = [[306, 6, 2, 0, 3], [305, 3, 1, 2, 3]]
            results = [right + [0, 1, 225], left + [3, 2, 471]]
            a = table(3, info, results, learned=[[306, 305, 0, 0]])
            assert_array_equal(a.winners[:, 8], [306, winner, winner])
            assert_array_equal(a.winners[:, -2], [winner] * 3)
            assert_array_equal(a.winners[:, -1], [0] * 3)
            assert_array_equal(a.values[1, 8, 6:], [3, 696, 1, 2])
            self.assertEqual(a.values[0, 8, 8], right[0] >= left[0])
            assert_array_equal(a.values[1, 8, :6], results[int(winner == 305)][:6])

    def test_free_stop_competes_even_on_a_forced_expansion(self):
        a = table(2, [[30, 0, 0, 1, 2], [400, 0, 0, 0, 2]],
                  [[0, 0, 7, 2, 10, 2, 2, 454], [0, 0, 7, 2, 24, 0, 1, 301]],
                  stop=(7, 10))
        assert_array_equal(a.winners, np.zeros_like(a.winners))
        assert_array_equal(a.values[0, 0], [0, 0, 7, 0, 10, 0, 2, 454, 1, 1])
        assert_array_equal(a.values[0, -1], [0, 0, 7, 0, 10, 0, 1.5, 377.5, 1, 1])

    def test_empty_catalogue_both_finished_and_stalled(self):
        for work, done in ((6, 0), (0, 4)):
            a = table(4, [], [], [[0, 0, 0, 0]], components=int(bool(work)), stop=(work, 91))
            assert_array_equal(a.proposals, np.zeros((9, 4)))
            assert_array_equal(a.winners, np.zeros((3, 11)))
            expected = [done, done, work, 0, 91, 0, 0, 0, 1, 0]
            assert_array_equal(a.values, np.tile(expected, (3, 11, 1)))

    def test_more_identical_features_than_available_slots(self):
        codes = [310, 307, 305]
        info = [[i, 1, 0, 0, 2] for i in codes]
        outcomes = [[2, 2, 0, 4, 0, 0, 1, 226]] + [[0, 0, 2, 3, 1, 0, 1, 225]] * 2
        a = table(2, info, outcomes, [shortlist(codes, [0.1] * 3)])
        assert_array_equal(a.winners[:, 8], [305, 305, 310])
        assert_array_equal(a.values[:, 8, 8], [0, 0, 1])
        assert_array_equal(a.values[:, 8, 9], [1, 2, 3])


class UniformAccounting(unittest.TestCase):
    def test_manual_example_separates_winner_cost_from_total_search(self):
        info = [[300 + i, 0, 0, 0, 4] for i in range(4)]
        outcomes = [[4, 4, 0, 6, 12, 0, 2, 230], [4, 4, 0, 8, 2, 4, 2, 460],
                    [2, 2, 9, 7, 3, 2, 3, 690], [0, 0, 10, 5, 7, 2, 4, 920]]
        a = table(4, info, outcomes)
        assert_array_equal(a.values[1, -1],
                           [11/3, 11/3, 3/2, 41/6, 43/6, 5/3, 5.5, 1150, 5/6, 2])
        assert_array_equal(a.values[2, -1], a.values[2, -2])

    def test_every_metric_against_explicit_subsets(self):
        rng = np.random.default_rng(119)
        stop = (0, 0, 12, 0, 5, 0, 0, 0)
        for m in range(1, 11):
            codes = rng.choice(np.arange(226, 11000), m, replace=False).tolist()
            info = [[i, 0, 0, 0, 4] for i in codes]
            rows = [[0, 0, 12, 4, 5, 0, 1, 225]]
            for d, w, cost in rng.integers([0, 1, 225], [3, 12, 950], size=(m - 1, 3)):
                rows.append([int(d), int(d), int(w), 7, 8, 3, 3, int(cost)])
            lookup = dict(zip([0] + codes, [stop] + rows))
            def key(i):
                d, p, w, h, extra = lookup[i][:5]
                return -d, -p, w, h, extra, i
            optimum = lookup[min(lookup, key=key)][0]
            a = table(4, info, rows, stop=(12, 5))
            for j, width in enumerate(WIDTHS):
                records = []
                for pool in combinations(codes, min(width, m)):
                    winner = lookup[min((0, *pool), key=key)]
                    effort = [sum(lookup[i][k] for i in pool) for k in (6, 7)]
                    records.append([*winner[:6], *effort, int(winner[0] == optimum), len(pool)])
                expected = np.sum(records, axis=0).tolist()
                assert_array_equal(a.values[j, -1], [v / len(records) for v in expected])

    def test_large_combinations_and_64_bit_scan_totals(self):
        m = 1000
        info = [[i + 226, 1, 0, 1, 4] for i in range(m)]
        results = [[1, 1, 10, 7, 15, 2, 2, 5000000] for _ in range(m)]
        results[1][0:2] = [2, 2]
        a = table(4, info, results)
        self.assertGreater(comb(m, 4), 2**32)
        self.assertEqual(a.values[2, -1, 8], 4/m)
        self.assertEqual(a.values[2, -2, 7], 5000000000)
