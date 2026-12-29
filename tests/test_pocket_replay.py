from unittest import TestCase

import numpy as np
from numpy.testing import assert_array_equal

from scripts.pockets import baselines
from scripts.pockets.data import Exposure, Key, Scale, Specimen
from scripts.pockets.learner import Arm, fit
from scripts.pockets.replay import (
    Method,
    Survey,
    conventional,
    learned,
    miss,
    replay,
    select,
    start,
)


def catalogue(n=5):
    xyz = np.column_stack((np.arange(n, dtype=float), np.zeros((n, 2))))
    specimen = Specimen(Key(1, 0, 1, 0), xyz, np.zeros((n, 5)), np.zeros(n))
    scale = Scale(Exposure.XYZ, np.zeros(3), np.ones(3), 2.0, 2.0)
    return scale.public(specimen), scale


class Evaluation(TestCase):
    def test_difference_from_best_found_has_a_different_winner(self):
        a, b = [100, 99, -1], [10, 1, 0]
        self.assertEqual((miss(a, [0])[0] + miss(b, [1])[0]) / 2, 4.5)
        self.assertEqual((miss(a, [2])[0] + miss(b, [0])[0]) / 2, 49.5)
        # Replacing the metric with the largest unpurchased magnitude reverses this.
        self.assertGreater((99 + 10) / 2, (100 + 1) / 2)
        assert_array_equal(miss([1, -3, 3], [0, 1, 2]), [2, 0, 0])

    def test_duplicate_invalid_and_over_budget_purchase(self):
        survey = Survey([0.0, 1.0, 2.0], 2)
        for bad in (-1, 3, 1.0, True):
            with self.assertRaises(ValueError):
                survey.purchase(bad)
        self.assertEqual(survey.purchase(2), 2)
        with self.assertRaises(ValueError):
            survey.purchase(2)
        ids, values = survey.prefix()
        assert_array_equal(ids, [2])
        assert_array_equal(values, [2.0])
        for a in (ids, values):
            self.assertIsNone(a.base)
            self.assertFalse(a.flags.writeable)
        self.assertEqual(survey.purchase(1), 1)
        with self.assertRaises(ValueError):
            survey.purchase(0)

    def test_shared_opening_is_paid_and_static_order_precedes_any_observation(self):
        public, _ = catalogue()
        y = [-10.0, 4.0, 1.0, 3.0, 9.0]
        seen = []

        def policy(tab, ids, values):
            self.assertIs(tab, public)
            seen.append((ids.tolist(), values.tolist()))
            return np.array([3, 1, 5, 0, 4]) if not ids.size else np.array([5, 1, 3, 2, 0])

        self.assertEqual(start(public), 2)
        frozen = replay(policy, public, y, 3, common=True, frozen=True)
        assert_array_equal(frozen.ids, [2, 4, 0])
        assert_array_equal(frozen.misses, [9.0, 1.0, 0.0])
        self.assertEqual(seen, [([], [])])
        seen.clear()
        adaptive = replay(policy, public, y, 3, common=True)
        assert_array_equal(adaptive.ids, [2, 0, 3])
        self.assertEqual(seen[-1], ([2, 0], [1.0, -10.0]))
        assert_array_equal(adaptive.misses, [9.0, 0.0, 0.0])
        self.assertEqual(replay(policy, public, y, 1, common=True).misses[0], 9.0)

    def test_learned_scores_keep_sign_and_only_unpaid_sites_can_win(self):
        tab, _ = catalogue()
        score = np.array([-100.0, -4.0, -3.0, -3.0, -2.0])
        out = replay(lambda *_: score, tab, [2.0, 3.0, 1.0, 0.0, -2.0], 5)
        assert_array_equal(out.ids, [4, 2, 3, 1, 0])
        self.assertEqual(select(score, [4]), 2)
        for bad in (np.zeros(6), np.zeros((5, 1)), [0, 1, 2, 3, np.inf], [np.nan] * 5):
            with self.assertRaises(ValueError):
                replay(lambda *_, response=bad: response, tab, np.ones(5), 1)
        with self.assertRaises(ValueError):
            replay(lambda *_: score, tab, np.ones(4), 2)

    def test_contiguous_candidate_shuffle_charges_the_shared_start(self):
        tab, _ = catalogue(24)
        scores = np.arange(24)
        y = np.arange(24)
        control = replay(lambda *_: scores, tab, y, 16, common=True, shuffle=[71, 4, 1, 1])
        self.assertEqual(control.ids[0], 11)
        self.assertEqual(len(set(control.ids)), 16)
        self.assertNotEqual(control.ids[1], 23)
        self.assertEqual(control.misses[0], 12)
        repeat = replay(lambda *_: scores, tab, y, 16, common=True, shuffle=[71, 4, 1, 1])
        assert_array_equal(control.ids, repeat.ids)

    def test_all_methods_have_same_next_scores_when_only_unpaid_answers_change(self):
        tab, scale = catalogue(24)
        rng = np.random.default_rng(42)
        train = (rng.normal(size=(64, 8)), rng.normal(size=(64, 3)), rng.normal(size=(64, 4)))
        model = baselines.fit(tab.x, np.arange(24), np.ones(24) / 24, 2.0)
        methods = [conventional(rule, model) for rule in Method if rule.conventional()]
        methods += [learned(fit(arm, 11, *train), scale) for arm in Arm]
        for policy in methods:
            a = np.arange(24, dtype=float)
            b = -a - 70
            ids = [8, 2, 12]
            b[ids] = a[ids]

            def at(y, ids=ids, policy=policy):
                s = Survey(y, 4)
                for i in ids:
                    s.purchase(i)
                return policy(tab, *s.prefix())

            before = at(a)
            assert_array_equal(before, at(b))
            first = replay(policy, tab, a, 16)
            replay(policy, tab, b, 16)
            again = replay(policy, tab, a, 16)
            assert_array_equal(first.ids, again.ids)
            assert_array_equal(first.misses, again.misses)

    def test_fixed_reading_change_can_move_the_next_choice(self):
        tab, _ = catalogue()
        model = baselines.ResidualModel(0.0, np.zeros(3), 1.0, 1.0)
        policy = conventional(Method.GP_MEAN, model)
        first = replay(policy, tab, [0, 0, 0, 0, 0], 2, common=True)
        second = replay(policy, tab, [0, 0, 7, 0, 0], 2, common=True)
        assert_array_equal(first.ids, [2, 0])
        assert_array_equal(second.ids, [2, 1])

    def test_terminal_score_uses_same_measurements_as_purchases(self):
        tab, _ = catalogue()
        readings = np.array([100.0, 1.0, 5.0, -4.0, 1.0])

        def edit_external_copy(tab, ids, values):
            if len(ids):
                readings[0] = 0.0
                self.assertEqual(values[0], 100.0)
            return -np.arange(5)

        path = replay(edit_external_copy, tab, readings, 2)
        assert_array_equal(path.misses, [0.0, 0.0])

    def test_blind_predictor_never_receives_reading_summaries(self):
        tab, scale = catalogue()
        observed = []

        class Blind:
            blind = True

            def predict(self, context, x):
                observed.append(context)
                return np.ones(len(x)), np.ones((len(x), 4))

        learned(Blind(), scale)(tab, np.array([0]), np.array([-14.0]))
        assert_array_equal(observed[0][:, 2:7], 0.0)
        assert_array_equal(observed[0][:, 0], 1.0)
        self.assertGreater(observed[0][-1, 7], 0.0)

    def test_gp_choice_is_independent_of_prefix_order(self):
        tab, scale = catalogue(4)
        loc = np.array([-2.0, -1.0, 1.0, 2.0])
        xyz = np.column_stack((loc, np.zeros((4, 2))))
        tab = scale.public(Specimen(Key(1, 0, 1, 0), xyz, np.zeros((4, 5)), np.zeros(4)))
        model = baselines.ResidualModel(0.0, np.zeros(3), 1.0, 2.0)
        for method in (Method.GP_MEAN, Method.GP_BONUS, Method.GP_EI):
            rule = conventional(method, model)
            ids = np.array([1, 2])
            for vals in (np.ones(2), np.array([2.0, -3.0])):
                a, b = rule(tab, ids, vals), rule(tab, ids[::-1], vals[::-1])
                self.assertEqual(select(a, ids), select(b, ids))
                assert_array_equal(a, b)
