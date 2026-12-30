"""Independent forced histories, reply weights and paid decision losses."""

import unittest
from itertools import product

import numpy as np

from scripts.campaign import (
    banks,
    common,
    controls,
    decoder,
    exact,
    issue,
    layout,
    plans,
    population,
    probability,
)
from tests.test_campaign_account import arbitrary
from tests.test_campaign_moments import direct


def literal(law, redraw=False):
    weights = population.weights(law, redraw)
    counts = np.zeros((28, 2, 2, 3, 3), np.int64)
    for w, row in zip(weights, population.CASES, strict=True):
        highs = [int(x) - 1 for x in row if x]
        if len(highs) < 2:
            continue
        a, b = highs[-2:]
        h = layout.INDEX[tuple(sorted(highs[:-2]))]
        counts[h, a // 3, b // 3, a % 3, b % 3] += w
    return counts / weights.sum()


def decision(cases, code, fee):
    result = np.zeros(4)
    for h, i, j in np.ndindex(28, 2, 2):
        price = plans.gains(fee)
        table = cases[h, i, j]
        w = table.sum()
        entries = {}
        for t, q in [(i, table), (j, table.T)]:
            first = q.sum(1) @ price
            branches = q @ price
            actions = [
                first + sum(b for bit, b in zip(selected, branches, strict=True) if bit)
                for selected in product((0, 1), repeat=3)
            ]
            entries[t + 2] = (max(actions), first, branches, q)
        best = max([0] + [v[0] for v in entries.values()])
        x = int(code[layout.ROW[h, 2 - i - j, i + j]])
        chosen = continuation = bad = 0.0
        if x:
            chosen, first, branch, q = entries[x & 3]
            for k, b in enumerate(branch):
                buys = bool(x & (4 << k))
                if (b > 1.0e-13 and not buys) or (b < -1.0e-13 and buys):
                    continuation += abs(b)
                    bad += q[k].sum()
        result += np.array(
            [best - chosen, continuation, w * (best - chosen > 1.0e-13), bad]
        )
    return result


class Forced(unittest.TestCase):
    def test_exact_conditional_on_the_last_two_distinct_pieces(self):
        for f, redraw in product([0, 1], [False, True]):
            law = population.task(0, f, 3)
            x = common.forced(law, 13, redraw)
            cases = literal(law, redraw)
            np.testing.assert_allclose(
                x.mass[..., None, None] * x.joint, cases, atol=2.0e-15
            )
            np.testing.assert_allclose(
                [x.mass[0].sum(), x.mass[1:7].sum(), x.mass[7:].sum()],
                [0.1536, 0.4096, 0.4096],
            )
            self.assertAlmostEqual(x.mass.sum(), 0.9728)
            truth = plans.quote(x.joint[None], 13)
            np.testing.assert_allclose(x.first, truth.first[0], atol=1.0e-14)
            np.testing.assert_allclose(x.branch, truth.branch[0], atol=1.0e-14)
            np.testing.assert_allclose(x.joint.sum((-1, -2)), 1)

    def test_decisions_match_literal_west_north_cases_and_all_plans(self):
        for fee in (13, 14):
            law = population.study(0, 1)[0]
            x = common.forced(law, fee)
            oracle = exact.oracle(law, fee)
            test = np.vstack([oracle.code, arbitrary(9)])
            y = x.loss(test)
            cases = literal(law)
            reference = np.stack([decision(cases, c, fee) for c in test])
            np.testing.assert_allclose(np.column_stack(y[:4]), reference, atol=1.0e-13)
            self.assertAlmostEqual(y.first[0] + y.branch[0], 0.0)
            np.testing.assert_allclose(
                x.loss(
                    controls.informed(law, fee, controls.Know.OPTIMAL).code
                ).bad_reply,
                0.0,
            )

    def test_observation_cost_survives_erasure_only_if_actually_useful(self):
        law = np.repeat(np.array([[90, 5, 5], [10, 45, 45]], np.uint8), 4, axis=0)
        law = np.stack([law, law], axis=1)
        code = np.zeros((1, 285), np.uint8)
        row = layout.ROW[0, 1, 1]
        code[0, row] = 26
        for redraw, y, z in [(False, 0.0768, 0.089856), (True, 0, 0)]:
            x = common.forced(law, 13, redraw).loss(code)
            self.assertAlmostEqual(x.investment[0], y)
            self.assertAlmostEqual(x.savings[0], z)

    def test_changed_bits_mean_the_same_first_question(self):
        law = population.study(1, 1)[0]
        x = common.forced(law, 13)
        a, b = np.zeros((2, 2, 285), np.uint8)
        r = layout.ROW[0, 1, 1]
        a[:, r] = [2, 2]
        b[:, r] = [10, 31]
        a[:, layout.ROW[2, 1, 0]] = 2  # uncalled singleton
        a[:, layout.ROW[0, 1, 3]] = 3
        d = x.changed(a, b)
        np.testing.assert_array_equal(d.active, 2)
        np.testing.assert_array_equal(d.earlier, 1)
        np.testing.assert_array_equal(d.first, [0, 1])
        np.testing.assert_array_equal(d.bits, [1, 0])
        np.testing.assert_allclose(d.first_mass, [0, 0.0768])
        np.testing.assert_allclose(
            d.reply_mass, [0.0768 * law[:, 0, 1].mean() / 100, 0]
        )

    def test_actual_law_has_zero_loss_in_each_defined_prediction_unit(self):
        law = population.study(1, 1)[0]
        for fee in (13, 14):
            x = common.forced(law, fee)
            m = exact.masses(law)[None] / 8.0e8
            one = probability.one(m)
            pair = probability.pair(m)
            rates = plans.quote(pair, fee)
            p = x.error(rates, pair=pair, one=one)
            np.testing.assert_allclose(np.array(p), 0, atol=1.0e-14)
            for signed in (True, False):
                q = direct(law / 100, signed)[None]
                weighted = x.products(q, signed)
                np.testing.assert_allclose(np.array(weighted), 0, atol=1.0e-14)
                z = x.products(-q, signed)
                self.assertGreater(z.branch[0], 0)
            a = banks.expected(m)
            cells = a.pair / a.pair.sum(2, keepdims=True)
            signed = decoder.signed(cells)
            forecast = decoder.reprice(signed, one, fee)
            no_pair = x.error(forecast.terms, receipt=forecast.receipt)
            np.testing.assert_allclose(np.array(no_pair[:4]), 0, atol=1.0e-14)
            self.assertTrue(np.isnan(no_pair.joint).all())
            self.assertTrue(np.isnan(no_pair.drift).all())
            self.assertAlmostEqual(x.cell_error(cells)[0], 0.0)

    def test_unconditional_j_shift_is_visible_in_both_ordered_controls(self):
        law = population.study(0, 1)[0]
        one = np.full((1, 84, 2, 3), 1 / 3)
        one[:, 1:7, :] = [0.5, 0.3, 0.2]
        model = issue.single(one)
        x = common.forced(law, 13)
        for v in (issue.View.COMPLETE, issue.View.ERASE, issue.View.SIMULTANEOUS):
            q = model.pairs(v)
            err = x.error(model.terms(one, 13, v), pair=q, one=one)
            expected = 0.0 if v == issue.View.SIMULTANEOUS else (0.1536 + 0.4096) / 6
            self.assertAlmostEqual(err.drift[0], expected)
        with self.assertRaises(ValueError):
            x.error(plans.quote(q, 14), pair=q, one=one)

    def test_require_matched_estimates_in_every_field(self):
        x = common.forced(population.study(1, 1)[0], 14)
        p = np.tile(x.joint[None], (2, 1, 1, 1, 1, 1))
        q = np.full((2, 84, 2, 3), 1 / 3)
        terms = plans.quote(p, 14)
        with self.assertRaises(ValueError):
            x.error(terms, pair=p[:1], one=q)
        with self.assertRaises(ValueError):
            x.error(terms, pair=p, one=q[:1])
        with self.assertRaises(ValueError):
            x.error(plans.quote(plans.simultaneous(q), 14), pair=p, one=q)
        with self.assertRaises(ValueError):
            x.error(terms, receipt=-q[:, :28])
        with self.assertRaises(ValueError):
            x.error(terms, pair=-p, one=q)
        with self.assertRaises(ValueError):
            x.error(terms, receipt=q[:1, :28])

    def test_continuation_can_change_at_no_cost_and_credit_only_the_information(self):
        law = np.array(
            [[[2, 8, 90], [2, 49, 49]]] * 4 + [[[90, 7, 3], [87, 6, 7]]] * 4, np.uint8
        )
        code = np.zeros((2, 285), np.uint8)
        code[:, layout.ROW[0, 1, 1]] = [18, 26]
        x = common.forced(law, 14)
        change = x.changed(code[:1], code[1:])
        self.assertAlmostEqual(change.reply_mass[0], 0.00576)
        q = x.loss(code)
        self.assertEqual(q.branch[0], q.branch[1])
        np.testing.assert_allclose(q.savings, 0.11830272)
        law[4, 1] = [2, 49, 49]
        self.assertAlmostEqual(common.forced(law, 14).loss(code).savings[1], 0.05628672)
        np.testing.assert_array_equal(
            common.forced(law, 14, True).loss(code).savings, 0
        )
