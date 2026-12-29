"""Reporting and promotion oracles with invented outcomes only."""

import csv
from pathlib import Path
import tempfile
import unittest

import numpy as np

from scripts.interventions.report import _gate, _uniform_total, write


# Enumerate the observational supports independently by response and radius.
def roots(goals):
    result = []
    for goal in goals:
        for history, responses in enumerate(((0,) * 4, (5, 4, 3, 2), (7, 6, 4, 4),
                                             (5, 4, 3, 2), (7, 6, 4, 4))):
            readings = {}
            for body in range(8):
                key = (responses[body % 4], body // 4 if history >= 3 else 0)
                readings[key] = readings.get(key, 0) | 1 << body
            result.extend((goal, history, mask) for mask in readings.values())
    return np.asarray(result, dtype=np.uint32)


def invented(keys):
    # Each candidate policy gets independent synthetic totals. Joint alone
    # reaches the reference. No outcomes come from the physical simulator.
    n = np.asarray([int(m).bit_count() for m in keys[:, 2]])[:, None, None]
    v = np.zeros((len(keys), 3, 45, 10))
    v[:, :, 18:23, 0] = n
    v[:, :, 43, 0] = n[:, :, 0]
    v[..., 1] = v[..., 0]
    v[..., 2] = n - v[..., 0]
    v[..., 3] = n
    v[..., 4] = n * 100
    v[..., 8] = v[..., 0] / n
    v[..., 9] = np.array([1, 2, 4])[None, :, None]
    v[:, :, 43, 9] = 4
    facts = np.tile([4, 6, 3, 6, 1, 2, 10], (len(keys), 1))
    return v, facts, np.zeros((7, 5), bool)


class Reports(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name) / "reports"

    def row(self, table, **where):
        with (self.directory / (table + ".tsv")).open() as source:
            matches = [r for r in csv.DictReader(source, delimiter="\t")
                       if all(r[k] == str(v) for k, v in where.items())]
        self.assertEqual(len(matches), 1, (table, where))
        return matches[0]

    def test_partial_two_state_uniform_denominators(self):
        keys = np.array([[1, 2, 204], [1, 1, 17]])
        v, facts, failed = invented(keys)
        v[0, 1, 44] = [11/3, 11/3, 1.5, 41/6, 148, 5/3, 5.5, 1150, 5/6, 2]
        facts[1] = 0
        v[1] = [0, 0, 2, 0, 90, 0, 0, 0, 1, 0]
        self.assertFalse(write(self.directory, keys, v, facts, failed, 0))
        opts = dict(stratum=0, width=2, method=10)
        r = self.row("summary", **opts)
        expected = dict(states=2, trials=6, best_total=4, declared_total=11/3,
                        accepted=11/18, loss=1/18, coverage=8/9, physical=11/18,
                        W_mean=3.5/6, V_mean=0, steps_mean=41/36, probes_mean=5/18,
                        cuts_mean=31/36, optional_mean=238/6, cal_optional_total=234,
                        later_optional_mean=4/6, cal_cuts_total=6, cal_probes_total=0,
                        surveys_total=6)
        for field, value in expected.items():
            self.assertAlmostEqual(float(r[field]), value, places=8, msg=field)
        effort = self.row("effort", **opts)
        for field, value in (("expanded_total", 2), ("expanded_mean", 4/3),
                             ("branches_total", 5.5), ("branches_mean", 11/3),
                             ("second_requests_total", 1150), ("second_requests_mean", 2300/3),
                             ("representatives_total", 4), ("representatives_mean", 8/3),
                             ("opening_branches_total", 10), ("extra_scans_total", 0)):
            self.assertAlmostEqual(float(effort[field]), value, places=8, msg=field)
        for method, extra in ((7, 3), (8, 6)):
            row = self.row("effort", stratum=0, width=2, method=method)
            self.assertEqual(float(row["extra_scans_total"]), extra)
            self.assertEqual(float(row["extra_scans_mean"]), extra * 4 / 6)
        for subset, trials in ((1, 4), (2, 4), (3, 2), (4, 0), (5, 6), (6, 4)):
            self.assertEqual(int(self.row("subsets", subset=subset, **opts)["trials"]), trials)
        self.assertEqual(self.row("subsets", subset=4, **opts)["coverage"], "")
        self.assertAlmostEqual(float(self.row("subsets", subset=2, **opts)["coverage"]), 5/6)
        self.assertEqual(self.row("subsets", subset=3, **opts)["coverage"], "1")

    def test_small_calibration_and_seed_margins_and_first_counterexample(self):
        keys = roots(range(1, 13))
        v, facts, failed = invented(keys)
        failed[2, 3] = True
        v[:, 1, 21, 0] = 0
        self.assertFalse(write(self.directory, keys, v, facts, failed, 1))
        for stratum, states, trials, paid in ((0, 96, 288, 0), (1, 168, 192, 192)):
            common = dict(stratum=stratum, method=13)
            r = self.row("summary", width=2, **common)
            self.assertEqual(int(r["states"]), states)
            self.assertEqual(int(r["trials"]), trials)
            self.assertEqual(int(r["cal_optional_total"]), 12 * 630)
            self.assertEqual(int(r["cal_cuts_total"]), 192)
            self.assertEqual(int(r["cal_probes_total"]), paid)
            self.assertAlmostEqual(float(r["accepted"]), .8)
            self.assertAlmostEqual(float(r["loss"]), .2)
            for history in ((0, 1, 2) if stratum == 0 else (3, 4)):
                detail = self.row("breakdown", family=1, history=history, seed=53, **common)
                self.assertEqual(int(detail["trials"]), 96)
                self.assertEqual(int(detail["declared_total"]), 0)
                self.assertEqual(int(detail["failed_models"]), 1)
            mean = self.row("breakdown", family=0, history=-1, seed=0, **common)
            self.assertAlmostEqual(float(mean["declared_total"]), .8 * trials)
        h = self.row("headroom", stratum=0, family=1, method=6)
        self.assertEqual(int(h["gap_total"]), 288)
        self.assertEqual([int(h[k]) for k in ("first_goal", "first_history", "first_mask")],
                         [1, 0, 255])
        r = self.row("gate")
        self.assertEqual([int(r[k]) for k in ("complete", "failed_models", "replay_errors",
                                               "promote")], [0, 1, 1, 0])
        before = {p.name: p.read_bytes() for p in self.directory.iterdir()}
        write(self.directory, keys[::-1], v[::-1], facts[::-1], failed, 1)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.directory.iterdir()})

    def test_only_complete_support_can_promote(self):
        # Broadcast invented scores to exercise full dimensions with no real records.
        keys = roots(range(901, 1621))
        v, facts, failed = invented(keys[0:1])
        v[:] = v / 8
        v[..., 8] *= 8
        v[..., 9] *= 8
        values = np.broadcast_to(v, (len(keys), *v.shape[1:]))
        all_facts = np.broadcast_to(facts, (len(keys), 7))
        self.assertTrue(write(self.directory, keys, values, all_facts, failed, 0))
        self.assertEqual(int(self.row("gate")["primary_trials"]), 17280)
        self.assertLess(sum(p.stat().st_size for p in self.directory.glob("*.tsv")), 1000000)
        self.assertFalse(write(self.directory, keys[:-1], values[:-1], all_facts[:-1], failed, 0))

    def test_a_restricted_method_cannot_exceed_full_search(self):
        keys = roots([1])
        v, facts, failed = invented(keys)
        v[0, 1, 43, 0] = 7
        with self.assertRaises(ValueError):
            write(self.directory, keys, v, facts, failed, 0)

    def test_reject_duplicate_observer_and_nonfinite_observation(self):
        keys = roots([1])
        v, facts, failed = invented(keys)
        with self.assertRaises(ValueError):
            write(self.directory, keys[[0, 0]], v[:2], facts[:2], failed, 0)
        v[0, 0, 0, 1] = np.nan
        with self.assertRaises(ValueError):
            write(self.directory, keys, v, facts, failed, 0)


class Promotion(unittest.TestCase):
    def setUp(self):
        self.by_family = np.full((4, 45), 9, dtype=float)
        self.by_family[:, 18:23] = 10
        self.by_family[:, 43] = 12
        self.failed = np.zeros((7, 5), dtype=bool)

    def evaluate(self, complete=True, replay=0):
        return _gate(complete, self.by_family, self.failed, replay).promote

    def test_same_seeds_and_families_must_beat_both(self):
        self.assertTrue(self.evaluate())
        self.by_family[:, 8] = 10
        self.by_family[:, 27] = 10
        self.assertFalse(self.evaluate())  # seed wins 2:5 and 1:4 overlap on three
        self.by_family[:, (8, 27)] = 9
        self.by_family[0, 8:13] = 10
        self.by_family[3, 23:28] = 10
        self.assertFalse(self.evaluate())  # only families 7 and 8 coincide
        self.by_family[3, 23:28] = 9
        self.assertTrue(self.evaluate())

    def test_exact_uniform_tie_despite_rounded_subset_means(self):
        # 120 means of 1/3 tie exactly with Joint at 40. Repeated binary64
        # addition may put the sum on either side of the strict gate.
        uniform = _uniform_total([1/3] * 120, [3] * 120)
        self.assertEqual(uniform, 40)
        self.assertFalse(_gate(True, self.by_family, self.failed, 0, uniform).promote)
        with self.assertRaises(ValueError):
            _uniform_total([0.75], [3])

    def test_any_tied_reference_failure_or_incomplete_audit_blocks(self):
        for j in (*range(8), 44, 13, 28, 33, 38):
            stop = j + (5 if 8 <= j < 43 else 1)
            self.by_family[:, j:stop] = 10
            self.assertFalse(self.evaluate(), j)
            self.by_family[:, j:stop] = 9
        self.assertFalse(self.evaluate(complete=False))
        self.assertFalse(self.evaluate(replay=1))
        self.failed[-1, -1] = True
        self.assertFalse(self.evaluate())
