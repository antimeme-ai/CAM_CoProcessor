"""Compare every producible native transcript and informed control."""

import unittest
from pathlib import Path

import numpy as np

from scripts.campaign import bridge, controls, exact, layout, logs, plans, population
from tests.test_campaign_plans import forecasts


class Schedules(unittest.TestCase):
    @unittest.skipUnless(
        Path("target/release/cam-campaign").is_file(), "build cam-campaign"
    )
    def test_orders_and_final_pair_commitments_match_all_native_paths(self):
        for fee in (13, 14):
            for rule in (logs.Rule.DIRECT, logs.Rule.FULL, logs.Rule.PRODUCTIVE):
                code = controls.schedule(rule, fee)[None]
                real = bridge.audit(code, fee)
                _, expected = bridge.collect(population.REPRESENTATIVES, rule, fee)
                np.testing.assert_array_equal(real[0], expected)
                bridge.score(
                    real, population.weights(population.study(0, 1)[0]), fee, code
                )
        for rule in (3, 4, 5):
            with self.assertRaises(ValueError):
                controls.schedule(rule, 13)

    def test_all_forced_last_two_uses_of_the_four_piece_exception(self):
        for fee in (13, 14):
            p = controls.schedule(2, fee)
            for s in (0, 1, 2):
                for t in (s, 1, 2):
                    for w in (0, 1):
                        h = layout.INDEX[tuple(sorted([3 * w + s, 3 * w + t]))]
                        k = layout.ROW[h, 2 - 2 * w, 2 * w]
                        lows = int(s == 0) + int(t == 0)
                        expected = (
                            2 + w + 28
                            if lows == 0
                            else (2 + w + 24 if lows == 1 and fee == 13 else 0)
                        )
                        self.assertEqual(p[k], expected)


class Known(unittest.TestCase):
    def test_merged_removes_grade_information_even_from_history(self):
        for i in [0, 1]:
            for law in population.study(i, 3):
                low = law[:, :, 0] / 100
                reduced = np.stack((low, (1 - low) / 2, (1 - low) / 2), axis=-1)
                one, _ = forecasts(reduced, np.ones(8))
                for fee in (13, 14):
                    merged = controls.informed(law, fee, controls.Know.MERGED)
                    np.testing.assert_array_equal(
                        merged.code, plans.solve(one, fee).code
                    )
                    for j, (h, a, b) in enumerate(layout.STATES):
                        collapsed = tuple(
                            3 * (t // 3) + int(t % 3 > 0) for t in layout.H[h]
                        )
                        k = layout.ROW[layout.INDEX[collapsed], a, b]
                        self.assertEqual(merged.code[0, j], merged.code[0, k])
                        self.assertIn((merged.code[0, j] >> 3) & 3, [0, 3])

    @unittest.skipUnless(
        Path("target/release/cam-campaign").is_file(), "build cam-campaign"
    )
    def test_redraw_solution_and_merged_return_in_a_graded_population(self):
        for i in [0, 1]:
            for law in population.study(i, 3):
                for fee in (13, 14):
                    computed = [controls.informed(law, fee, k) for k in controls.Know]
                    code = np.vstack([q.code for q in computed])
                    reports = bridge.audit(code, fee)
                    mean = bridge.score(reports, population.weights(law), fee, code).net
                    redraw = bridge.score(
                        reports, population.weights(law, True), fee, code
                    ).net
                    value = lambda k, computed=computed, fee=fee: exact.net(
                        computed[k].value[0], fee
                    )
                    for k in [controls.Know.OPTIMAL, controls.Know.MERGED]:
                        self.assertAlmostEqual(mean[k], value(k), places=11)
                    self.assertGreaterEqual(
                        mean[controls.Know.OPTIMAL], mean.max() - 1.0e-12
                    )
                    k = controls.Know.REDRAW
                    self.assertAlmostEqual(redraw[k], value(k), places=11)
                    base = 4 * (44 * 0.8 - 12 - fee / 2)
                    delta = (
                        1.6
                        * np.maximum(
                            12 * (1 - law[:, :, 0].mean(0) / 100) - fee / 2, 0
                        ).sum()
                    )
                    self.assertAlmostEqual(redraw[k], base + delta, places=11)
                    self.assertGreaterEqual(redraw[k], redraw.max() - 1.0e-12)

    def test_exact_ties_when_combining_high_grades(self):
        law = np.array(
            [[[4, 94, 2], [9, 40, 51]]] * 5 + [[[2, 2, 96], [95, 2, 3]]] * 3, np.uint8
        )
        row = layout.ROW[0, 1, 1]
        for kind, offers, code in [
            (controls.Know.MERGED, [4.66, 4.66], 6),
            (controls.Know.REDRAW, [4.66, 4.66], 30),
            (controls.Know.OPTIMAL, [6.915, 4.66], 14),
        ]:
            q = controls.informed(law, 14, kind)
            np.testing.assert_array_equal(q.offers[0, row], offers)
            self.assertEqual(q.code[0, row], code)
