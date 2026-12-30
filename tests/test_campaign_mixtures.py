"""Independent completion probabilities and explicit component responsibilities."""

import unittest
from itertools import product
from pathlib import Path

import numpy as np

from scripts.campaign import banks, bridge, layout, mixtures, population, probability
from tests.test_campaign_draws import example


def enumerated(rows, h):
    return np.array([np.prod([r[j // 3, j % 3] for j in layout.H[h]]) for r in rows])


def update(x, counts):
    k = len(x)
    terms = np.full((k, 2, 3), 0.1)
    for h in np.flatnonzero(counts):
        post = enumerated(x, h)
        post /= post.sum()
        for digit in layout.H[h]:
            terms[:, digit // 3, digit % 3] += post * counts[h]
    return terms / terms.sum(2, keepdims=True)


def objective(x, counts):
    value = 0.1 * np.log(x).sum()
    for h in np.flatnonzero(counts):
        value += counts[h] * np.log(enumerated(x, h).mean())
    return value


class GroupLikelihood(unittest.TestCase):
    @unittest.skipUnless(
        Path("target/release/cam-campaign").is_file(), "build cam-campaign"
    )
    def test_selective_likelihood_sums_all_consistent_hidden_completions(self):
        law = example()
        w = population.weights(law)
        for id in range(6):
            log, _ = bridge.collect(population.REPRESENTATIVES, id)
            unique, reverse = np.unique(log, axis=0, return_inverse=True)
            marginal = np.bincount(reverse.ravel(), weights=w) / w.sum()
            grouped = banks.grouped(unique[:, None], id)
            h = np.argmax(grouped, axis=-1)
            integral = mixtures.likelihood(law[None] / 100)[0].mean(-1)
            acquired = np.prod(np.where(unique[:, :, 0] == 1, 0.2, 0.4), axis=1)
            np.testing.assert_allclose(
                marginal, acquired * integral[h], rtol=2.0e-14, atol=1.0e-16
            )
        # One complete group is not four independent component draws.
        high = layout.INDEX[(0,) * 4]
        self.assertAlmostEqual(integral[high], (0.9**4 + 0.02**4) / 2)
        self.assertGreater(integral[high], 7 * ((0.9 + 0.02) / 2) ** 4)

    def test_single_em_step_preserves_groups_and_all_replies(self):
        x = example()[[0, 4]] / 100
        h = np.zeros(210, int)
        for key, n in [
            ((), 10),
            ((0,), 1),
            ((0, 0, 1, 3), 7),
            ((2, 2, 4, 5), 4),
            ((1, 5), 2),
        ]:
            h[layout.INDEX[key]] = n
        got = mixtures.fit(h[None], x[None, None], steps=1)
        expected = update(x, h)
        np.testing.assert_allclose(got.rows[0], expected, atol=1.0e-14)
        self.assertAlmostEqual(got.initial[0, 0], objective(x, h))
        self.assertAlmostEqual(got.final[0, 0], objective(expected, h))
        self.assertGreater(got.final[0, 0], got.initial[0, 0])
        h[0] = 100000
        reverse = mixtures.fit(h[None], x[None, None, ::-1], steps=1)
        np.testing.assert_allclose(reverse.rows[0, ::-1], expected, atol=1.0e-14)
        np.testing.assert_allclose(got.mass, reverse.mass, atol=1.0e-14)

    def test_empty_groups_and_one_type_only_retain_the_cell_prior(self):
        h = np.zeros((2, 210), int)
        h[:, 0] = 9
        h[1, layout.INDEX[(0, 0, 1, 2)]] = 3
        starts = np.full((2, 1, 1, 2, 3), 1 / 3)
        f = mixtures.fit(h, starts, steps=2)
        np.testing.assert_allclose(f.rows[0], 1 / 3)
        np.testing.assert_allclose(f.rows[1, 0, 0], np.array([6.1, 3.1, 3.1]) / 12.3)
        np.testing.assert_allclose(f.rows[1, 0, 1], 1 / 3)
        np.testing.assert_allclose(f.mass, probability.masses(f.rows, np.ones((2, 1))))
        for bad in [h[:, :209], -h, h.astype(float) * 0.5]:
            with self.assertRaises(ValueError):
                mixtures.fit(bad, starts, steps=1)
        for bad in [starts[:1], starts * 2, starts * np.nan]:
            with self.assertRaises(ValueError):
                mixtures.fit(h, bad, steps=1)

    def test_model_selection_stays_within_each_fit_and_uses_penalized_likelihood(self):
        rng = np.random.default_rng(35864)
        h = rng.integers(0, 40, size=(4, 210))
        ids = np.array([[0, 1, i, 0] for i in range(4)])
        starts = mixtures.starts(ids, 8)
        self.assertEqual(starts.shape, (4, 4, 8, 2, 3))
        np.testing.assert_array_equal(mixtures.starts(ids[::-1], 8), starts[::-1])
        a = mixtures.fit(h, starts, steps=15)
        self.assertTrue(np.all(a.final >= a.initial - 1.0e-9))
        for i, k in enumerate(np.argmax(a.final, axis=1)):
            single = mixtures.fit(h[i : i + 1], starts[i : i + 1, k : k + 1], steps=15)
            self.assertAlmostEqual(a.final[i, k], objective(a.rows[i], h[i]), places=9)
            np.testing.assert_allclose(a.rows[i], single.rows[0], atol=1.0e-14)
            np.testing.assert_allclose(a.mass[i], single.mass[0], atol=1.0e-14)

    def test_merging_grades_erases_even_a_perfect_high_grade_assignment(self):
        groups = np.zeros((2, 210), int)
        for i in range(2):
            groups[i, layout.INDEX[(1 + i,) * 4]] = 300
            groups[i, layout.INDEX[(0, 4 + i)]] = 80
        starts = mixtures.starts(np.zeros((2, 4), int), 8)
        binary = mixtures.fit(groups, starts, binary=True, steps=12)
        detailed = mixtures.fit(groups, starts, steps=12)
        self.assertGreater(float(abs(detailed.mass[0] - detailed.mass[1]).max()), 0.6)
        np.testing.assert_allclose(binary.mass[0], binary.mass[1], atol=1.0e-14)
        np.testing.assert_allclose(
            binary.rows[:, :, :, 1], binary.rows[:, :, :, 2], atol=1.0e-14
        )
        np.testing.assert_allclose(binary.rows.sum(-1), 1)
        self.assertTrue(np.all(binary.final >= binary.initial - 1.0e-10))


class KnownGenerator(unittest.TestCase):
    def test_quantile_grid_and_a_hand_weight_update(self):
        grid = mixtures.grid()
        self.assertEqual(grid.shape, (1024, 2, 3))
        rows = []
        for start in [2, 86]:
            for i, j in product(range(4), repeat=2):
                x = start + ((2 * i + 1) * 11) // 8
                y = 2 + ((2 * j + 1) * (97 - x)) // 8
                rows.append([x, y, 100 - x - y])
        np.testing.assert_array_equal(
            grid, np.array(list(product(rows, repeat=2))) / 100
        )
        h = np.zeros((2, 210), int)
        h[:, 0] = 10000
        h[1, layout.INDEX[(0, 0, 5)]] = 11
        h[1, layout.INDEX[(2,)]] = 5
        a = mixtures.fit_grid(h, steps=1)
        self.assertEqual(a.weights.shape, (2, 1024))
        np.testing.assert_allclose(a.weights[0], 1 / 1024, atol=1.0e-14)
        v = np.full(1024, 16 / 1024)
        for k in np.flatnonzero(h[1, 1:]) + 1:
            likelihood = enumerated(grid, k)
            v += h[1, k] * likelihood / likelihood.sum()
        np.testing.assert_allclose(a.weights[1], v / 32, atol=1.0e-14)
        np.testing.assert_allclose(
            a.mass, probability.masses(np.stack([grid, grid]), a.weights), atol=1.0e-14
        )
        self.assertTrue(np.all(a.final >= a.initial - 1.0e-9))


class Isolation(unittest.TestCase):
    def test_an_unrelated_group_cannot_select_another_solution_on_a_tie(self):
        h = np.zeros(210, int)
        h[0] = 36
        for i in [0, 1, 3, 4]:
            h[layout.INDEX[(i,) * 4]] = 7
        init = mixtures.starts(np.array([[0, 0, 5, 1]]), 8)
        a = mixtures.fit(h[None], init)
        b = mixtures.fit(np.stack([h, np.ones(210, int)]), np.concatenate([init, init]))
        np.testing.assert_array_equal(a.rows[0], b.rows[0])
        np.testing.assert_array_equal(a.mass[0], b.mass[0])


class GridIsolation(unittest.TestCase):
    def test_grid_weights_are_the_same_for_a_singleton_or_batched_experiment(self):
        h = np.zeros(210, int)
        for i in [0, 1, 3, 4]:
            h[layout.INDEX[(i,) * 4]] = 7
        h[0] = 36
        other = np.zeros_like(h)
        other[0] = 60
        other[1:5] = 1
        a = mixtures.fit_grid(h[None])
        b = mixtures.fit_grid(np.stack([h, other]))
        np.testing.assert_array_equal(a.weights[0], b.weights[0])
        np.testing.assert_array_equal(a.mass[0], b.mass[0])


class BinaryAblation(unittest.TestCase):
    def test_within_campaign_grade_relabeling_cannot_change_even_a_tied_binary_fit(
        self,
    ):
        h = np.zeros(210, int)
        for i in [0, 1, 3, 4]:
            h[layout.INDEX[(i,) * 4]] = 7
        h[0] = 36
        twin = h.copy()
        for i in [1, 4]:
            twin[layout.INDEX[(i,) * 4]] -= 4
            twin[layout.INDEX[(i + 1,) * 4]] += 4
        init = mixtures.starts(np.array([[0, 0, 1, 1]] * 2), 8)
        f = mixtures.fit(np.stack([h, twin]), init, binary=True)
        for out in (f.rows, f.mass, f.initial, f.final):
            np.testing.assert_array_equal(out[0], out[1])


class SelectionRounding(unittest.TestCase):
    def test_compare_final_scores_on_normalized_rows_near_the_tie_boundary(self):
        from scripts.campaign import banks, bridge, population
        from scripts.campaign.streams import Purpose, stream

        if not bridge.executable().is_file():
            self.skipTest("build cam-campaign")
        key = [0, 1, 2, 1]
        rng = stream(Purpose.PIECES, *key)
        law = population.task(*key[:3])
        data, _ = bridge.collect(population.sample(law, 4096, rng), 5)
        groups = banks.grouped(data[None], 5)
        init = mixtures.starts(np.array([key]), 2)
        rows = mixtures.fit(groups, init)
        # Compare starts by explicit normalized likelihoods rather
        # than logged matrix products. All four are tied at 1e-11.
        trials = mixtures.fit(np.repeat(groups, 4, 0), init.reshape(4, 1, 2, 2, 3))
        q = trials.rows.astype(np.longdouble)
        q /= q.sum(-1, keepdims=True)
        likelihood = np.array(
            [enumerated(t, k) for t in q for k in range(210)]
        ).reshape(4, 210, 2)
        score = (np.log(likelihood.mean(2)) * groups).sum(1) + np.longdouble(
            0.1
        ) * np.log(q).sum((1, 2, 3))
        self.assertLess(float(np.ptp(score)), 1.0e-11)
        np.testing.assert_array_equal(rows.rows, trials.rows[:1])
