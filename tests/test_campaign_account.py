"""What the issued bytes really buy, under both versions of the work."""

import unittest
from pathlib import Path

import numpy as np

from scripts.campaign import account, bridge, controls, exact, layout, population


def arbitrary(n):
    rng = np.random.default_rng(945)
    acts = np.zeros((n, 285), np.uint8)
    for r, (_, a, b) in enumerate(layout.STATES):
        choices = [0] + [k for k, m in zip([2, 3], (a, b), strict=True) if m]
        acts[:, r] = rng.choice(choices, n)
        if a + b == 2:
            acts[:, r] += (
                4 * rng.integers(8, size=n, dtype=np.uint8) * (acts[:, r] != 0)
            )
    return acts


class Costs(unittest.TestCase):
    def test_loss_of_exact_actions_and_opening_weights(self):
        for law in [population.study(i, 1)[0] for i in [0, 1]]:
            for fee in (13, 14):
                for redraw in (False, True):
                    which = controls.Know.REDRAW if redraw else controls.Know.OPTIMAL
                    truth = controls.informed(law, fee, which)
                    acted = np.vstack(
                        [
                            truth.code,
                            controls.schedule(0, fee),
                            controls.schedule(1, fee),
                        ]
                    )
                    flow = account.follow(acted, law, fee, redraw)
                    self.assertEqual(
                        flow.den, int(population.weights(law, redraw).sum())
                    )
                    self.assertEqual(flow.half[0], flow.ceiling)
                    np.testing.assert_array_equal(flow.loss[0], 0)
                    self.assertAlmostEqual(
                        flow.ceiling / flow.den / 2, exact.net(truth.value[0], fee)
                    )
                    self.assertAlmostEqual(flow.half[1] / flow.den / 2, 92.8 - 2 * fee)
                    np.testing.assert_allclose(
                        flow.reach[1] / flow.den, [0.0256, 0.1536, 0.4096, 0.4096]
                    )
                    self.assertAlmostEqual(flow.reach[2, 1] / flow.den, 0.9728)
                    self.assertAlmostEqual(flow.last[2] / flow.den, 0.9728)
                    self.assertEqual(flow.last[1], 0)

    def test_a_profitable_unconditional_companion_does_not_make_information_valuable(
        self,
    ):
        law = np.broadcast_to(
            np.array([[86, 7, 7], [2, 49, 49]], np.uint8), (8, 2, 3)
        ).copy()
        code = np.zeros((2, 285), np.uint8)
        code[:, layout.ROW[0, 1, 1]] = [30, 3]
        for redraw in (False, True):
            x = account.follow(code, law, 13, redraw)
            np.testing.assert_allclose(x.half / x.den / 2, [66.833792, 67.203968])
            self.assertGreater(x.negative[0, 1], 0)
            np.testing.assert_array_equal(x.investment, 0)
            np.testing.assert_array_equal(x.savings, 0)

    def test_first_purchase_loses_on_its_own_piece_and_earns_on_the_next(self):
        law = np.repeat(np.array([[90, 5, 5], [10, 45, 45]], np.uint8), 4, axis=0)
        law = np.stack([law, law], axis=1)
        code = np.zeros((1, 285), np.uint8)
        code[0, layout.ROW[0, 1, 1]] = 26
        for redraw, y, z, net in [
            (False, 0.0768, 0.089856, 66.889856),
            (True, 0, 0, 66.7424),
        ]:
            x = account.follow(code, law, 13, redraw)
            self.assertAlmostEqual(x.investment[0] / x.den, y)
            self.assertAlmostEqual(x.savings[0] / x.den / 2, z)
            self.assertAlmostEqual(x.half[0] / x.den / 2, net)

    def test_no_opportunity_and_exact_zero_branches(self):
        law = np.broadcast_to(np.array([90, 5, 5], np.uint8), (8, 2, 3)).copy()
        code = np.stack([controls.schedule(k, 13) for k in (0, 1, 2)])
        x = account.follow(code, law, 13, False)
        self.assertEqual(x.ceiling, x.half[0])
        self.assertEqual(x.loss[0].sum(), 0)
        self.assertEqual(x.investment.sum(), 0)
        lost = 6.5 - 1.2
        self.assertAlmostEqual(x.loss[1, 4] / x.den / 2, 0.9728 * lost)
        self.assertAlmostEqual(x.loss[1].sum() / x.den / 2, 3.2 * lost)
        # Flip a branch tied at zero in the binary grade example. Its
        # charge and saving offset in expectation, not case by case.
        toy = np.array(
            [[[4, 94, 2], [9, 40, 51]]] * 5 + [[[2, 2, 96], [95, 2, 3]]] * 3, np.uint8
        )
        # Flip both high bits on that order in the graded population.
        a = controls.informed(toy, 14, controls.Know.MERGED).code
        b = a.copy()
        b[0, layout.ROW[0, 1, 1]] ^= 24
        out = account.follow(np.vstack([a, b]), toy, 14, False)
        self.assertEqual(out.half[0], out.half[1])
        self.assertLess(out.last[0], out.last[1])

    @unittest.skipUnless(
        Path("target/release/cam-campaign").is_file(), "build cam-campaign"
    )
    def test_random_stops_earlier_orders_and_latched_decisions(self):
        code = arbitrary(37)
        for f in [0, 1]:
            law = population.task(0, f, 5)
            for fee in (13, 14):
                rows = bridge.audit(code, fee)
                for redraw in (True, False):
                    w = population.weights(law, redraw)
                    flow = account.follow(code, law, fee, redraw)
                    np.testing.assert_array_equal(
                        flow.half, bridge.bills(rows, fee) @ w
                    )
                    np.testing.assert_array_equal(
                        flow.asked.sum(1) + flow.last,
                        (rows[:, :, 1].astype(np.int64) - 4) @ w,
                    )
                    np.testing.assert_array_equal(
                        flow.half + flow.loss.sum(1), flow.ceiling
                    )
                    self.assertTrue(np.all(flow.loss >= 0))
                    self.assertTrue(np.all(flow.asked <= flow.reach))
                    self.assertTrue(np.all(flow.negative <= flow.asked))
                    self.assertTrue(np.all(flow.investment <= flow.negative[:, 1]))
                    if redraw:
                        np.testing.assert_array_equal(flow.investment, 0)
                    self.assertTrue(np.all(flow.savings >= 0))
                    self.assertTrue(
                        np.array_equal(flow.savings > 0, flow.investment > 0)
                    )
                    for c, row in enumerate(rows):
                        # With high count K at least two, a final pair is
                        # reached if the first K−2 inspections happened.
                        k = row[:, 2].astype(int)
                        reached = (k >= 2) & (row[:, 1] - 2 >= k)
                        self.assertEqual(flow.reach[c, 1], w[reached].sum())
                        self.assertEqual(
                            flow.last[c], w[reached & (row[:, 1] == 4 + k)].sum()
                        )

    @unittest.skipUnless(
        Path("target/release/cam-campaign").is_file(), "build cam-campaign"
    )
    def test_active_deduplication_does_not_remove_orders_or_unreached_entries(self):
        code = arbitrary(7)
        data = np.vstack([code, code])
        data[7:, ~layout.ACTIVE] = 0
        data = np.vstack([data, np.zeros(285, np.uint8), np.zeros(285, np.uint8)])
        data[-1, layout.ROW[0, 1, 1]] = 2
        data[-2, layout.ROW[0, 1, 1]] = 3
        law = np.broadcast_to(np.array([50, 25, 25], np.uint8), (8, 2, 3)).copy()
        counted = account.evaluate(data, law, 13)
        self.assertEqual(counted.unique, 9)
        for draw, x in enumerate(counted.scores):
            w = population.weights(law, bool(draw))
            direct = bridge.score(bridge.audit(data, 13), w, 13, data)
            for key in (
                "net",
                "points",
                "strokes",
                "removed",
                "declarations",
                "passes",
            ):
                np.testing.assert_array_equal(getattr(x, key), getattr(direct, key))
            np.testing.assert_array_equal(x.net[-2], x.net[-1])
            np.testing.assert_allclose(x.net, counted.flows[draw].half / w.sum() / 2)
        data[-1, 0] = 1
        with self.assertRaises(ValueError):
            account.evaluate(data, law, 13)
