"""The Rust runner's public and private records must tell compatible stories."""

import subprocess
import unittest
from itertools import product
from math import comb
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts.campaign import bridge, logs
from scripts.campaign import population as pop
from scripts.campaign.layout import STATES
from tests.test_campaign_draws import example


def rule_value(law, rule, p):
    extra = 0.0
    for table in law / 100:
        for i in [0, 1]:
            z, x, y = table[i]
            s = x + y
            for k in range(5):
                mass = comb(4, k) * 0.4**k * 0.6 ** (4 - k)
                checks = [
                    0,
                    0,
                    1 + s,
                    1 + s + s * s,
                    1 + 2 * s + s * (1 - z * z) if p == 6.5 else 1 + s + 2 * s * s,
                ][k]
                gain = (12 * s - p) * [0, k, checks, checks, checks, checks][rule]
                extra += mass * gain
            singleton = 12 * (1 - table[1 - i, 0]) - p
            t = [
                0,
                0,
                0,
                s**3,
                (x * x + x * y + y * y) * z + x * x * y,
                (x * x + y * y) * z + x * x * y + x * y * y,
            ][rule]
            extra += 0.1024 * t * singleton
    return 4 * (0.8 * 44 - 12 - p) + extra / 8


class Acquisition(unittest.TestCase):
    def test_selective_schedule_accepts_only_the_designated_measurements(self):
        sparse = np.array(
            [[[3, 2], [2, 2], [2, 3], [2, 1]], [[3, 0], [2, 3], [2, 2], [2, 1]]],
            np.uint8,
        )
        np.testing.assert_array_equal(logs.validate(sparse, 4), [57, 57])
        # Slot zero is the fourth purchase in only one row, packed code identical.
        self.assertEqual(list(sparse[:, :, 1].astype(bool).sum(1)), [4, 3])
        for r, i, value in [(0, 0, 0), (1, 0, 1), (0, 1, 0), (0, 3, 7)]:
            data = sparse.copy()
            data[r, i, 1] = value
            with self.assertRaises(ValueError):
                logs.validate(data, 4)
        for args in [
            (sparse, 3),
            (sparse, 1),
            (sparse, 6),
            (sparse, 4, 0),
            (sparse.astype(float), 4),
            (sparse[0, 1:], 4),
            (sparse.astype(np.uint16) + 256, 4),
            (sparse[:0], 4),
        ]:
            with self.assertRaises(ValueError):
                logs.validate(*args)

    def test_the_first_unused_position_is_not_the_next_training_label(self):
        full = np.array([[[2, 1], [2, 2], [3, 3], [3, 1]]], np.uint8)
        logs.validate(full, 1)
        with self.assertRaises(ValueError):
            logs.validate(full, 2)
        full[0, 1, 1] = 0
        logs.validate(full, 2)
        with self.assertRaises(ValueError):
            logs.validate(full, 1)
        full[0, 3, 0] = 1
        with self.assertRaises(ValueError):
            logs.validate(full, 2)

    @unittest.skipUnless(
        Path("target/release/cam-campaign").is_file(), "build cam-campaign"
    )
    def test_every_trigger_price_and_account_matches_the_population_formula(self):
        law = example()
        weights = pop.weights(law)
        for fee, rule in product((13, 14), range(6)):
            log, rows = bridge.collect(pop.REPRESENTATIVES, rule, fee)
            self.assertEqual(log.shape, (2401, 4, 2))
            self.assertEqual(rows.shape, (2401, 6))
            np.testing.assert_array_equal(rows[:, 5], logs.validate(log, rule, fee))
            v = bridge.bills(rows, fee) @ weights / weights.sum() / 2
            self.assertAlmostEqual(v, rule_value(law, rule, fee / 2), places=11)
            np.testing.assert_array_equal(log[:, :, 0], pop.REPRESENTATIVES // 10 + 1)
            self.assertTrue(
                np.all(
                    (log[:, :, 1] == 0)
                    | (log[:, :, 1] == pop.REPRESENTATIVES % 5 // 2 + 1)
                )
            )
            if rule == 0:
                self.assertFalse(log[:, :, 1].any())
            if rule == 1:
                self.assertTrue(np.all((log[:, :, 1] != 0) == (log[:, :, 0] > 1)))

    def test_bad_output_cannot_look_like_a_shorter_campaign(self):
        profiles = np.array([[10, 10, 10, 10]], np.uint8)

        def fake(cmd, **kwargs):
            Path(cmd[-1]).write_bytes(bytes([8, 4, 4, 4, 68, 0]))
            return subprocess.CompletedProcess(cmd, 0, bytes([2, 0] * 3))

        with patch("subprocess.run", fake), self.assertRaises(ValueError):
            bridge.collect(profiles, 0)

        def failed(cmd, **kwargs):
            Path(cmd[-1]).write_bytes(bytes([8, 4, 4, 4, 68, 0]))
            return subprocess.CompletedProcess(cmd, 1, bytes([2, 0] * 4))

        with (
            patch("subprocess.run", failed),
            self.assertRaises(subprocess.CalledProcessError),
        ):
            bridge.collect(profiles, 0)
        for bad in [
            profiles + 15,
            profiles.squeeze(),
            profiles[0:0],
            profiles.astype(int) + 256,
        ]:
            with self.assertRaises(ValueError):
                bridge.collect(bad, 1)


@unittest.skipUnless(
    Path("target/release/cam-campaign").is_file(), "build cam-campaign"
)
class Delivery(unittest.TestCase):
    def test_reconstruct_private_audit_and_adjust_only_collapsed_failures(self):
        policies = np.zeros((3, 285), np.uint8)
        for i, (_, a, b) in enumerate(STATES):
            policies[1, i] = (2 if a else 3) + (28 if a + b == 2 else 0)
        policies[2, 3] = 11
        rows = bridge.audit(policies, 13)
        self.assertEqual(rows.shape, (3, 2401, 6))
        np.testing.assert_array_equal(rows[2, 588], [5, 6, 2, 2, 44, 1])
        x = example()
        for redraw in [True, False]:
            # Average material per piece under every slot, before collapsing.
            base = total = 0.0
            for table in x / 100:
                for w in range(1, 4):
                    for n in range(1, 4):
                        pr = (
                            (0.2 if w == 1 else 0.4)
                            * (
                                [0.34, 0.33, 0.33][n - 1]
                                if w == 1
                                else table[w - 2, n - 1]
                            )
                            / 8
                        )
                        c = 6 + w + n
                        treatment = 4 + w + max(n, 2)
                        base += pr * (c + treatment * (w > 1))
                        total += pr * (c + treatment * (w > 1 and n == 1))
            for fee in (13, 14):
                result = bridge.score(rows, pop.weights(x, redraw), fee, policies)
                np.testing.assert_allclose(
                    result.removed[:2], 4 * np.array([base, total]), atol=1e-12
                )
                np.testing.assert_allclose(result.passes, [3.2] * 3, atol=1e-12)
                self.assertAlmostEqual(result.net[0], rule_value(x, 0, fee / 2))
                self.assertAlmostEqual(result.net[1], rule_value(x, 1, fee / 2))
                if not redraw:
                    self.assertAlmostEqual(result.points[0], 4)
                    self.assertAlmostEqual(result.strokes[0], 7.2)
        for field in range(6):
            bad = rows.copy()
            bad[2, 588, field] += 1
            with self.assertRaises(ValueError):
                bridge.score(bad, pop.weights(x), 13, policies)
        for bad in [rows.astype(np.int16) + 256, rows[:, :2400], rows[:0]]:
            with self.assertRaises(ValueError):
                bridge.score(bad, pop.weights(x), 13, policies)

    def test_an_extra_plausible_low_reading_was_never_chosen(self):
        decisions = np.zeros((1, 285), np.uint8)
        bad = bridge.audit(decisions, 13).copy()
        np.testing.assert_array_equal(bad[0, 392], [6, 4, 2, 2, 50, 0])
        bad[0, 392, 1] = 5
        with self.assertRaises(ValueError):
            bridge.score(bad, pop.weights(example()), 13, decisions)

    def test_inspecting_the_later_equal_profile_changes_no_survey(self):
        decisions = np.zeros((1, 285), np.uint8)
        decisions[0, 4] = 2
        bad = bridge.audit(decisions, 13).copy()
        np.testing.assert_array_equal(bad[0, 392], [6, 5, 2, 2, 50, 0])
        bad[0, 392, 5] = 1
        with self.assertRaises(ValueError):
            bridge.score(bad, pop.weights(example()), 13, decisions)
