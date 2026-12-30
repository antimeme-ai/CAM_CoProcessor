"""Replay a proposed two-action tree under a different set of outcomes."""

import os
import unittest
from collections import Counter, defaultdict
from dataclasses import fields
from pathlib import Path

import numpy as np

from scripts.advance.data import MASKS
from scripts.marks.contact import calibrated
from scripts.marks.search import Plans, menu
from scripts.marks.virtual import replay
from tests.marks_examples import paid, patches

PAIR = int(np.flatnonzero(MASKS == 17)[0])


class Routing(unittest.TestCase):
    def setUp(self):
        self.t = np.zeros((1, 8, 112, 17), np.uint8)
        self.u = np.zeros((1, 8, 112, 112, 4), np.uint8)
        self.u[0, [0, 4], 0, 1] = [5, 2, 2, 2]
        self.actual_t, self.actual_u = self.t.copy(), self.u.copy()
        self.cap = np.full((1, 2, 7), 5, np.uint8)
        self.need = np.uint8([[5, 2]])
        self.plan = Plans(np.zeros((1, 21, 10), np.uint8))
        self.row = self.plan.rows[0, PAIR]
        self.row[[0, 1, 2, 6]] = [2, 1, 2, 2]

    def result(self, **kw):
        return replay(
            self.plan,
            self.t,
            self.u,
            self.actual_t,
            self.actual_u,
            self.cap,
            self.need,
            np.array([0]),
            **kw,
        )

    def check(self, **expected):
        r = self.result()
        for field in fields(r):
            arr = getattr(r, field.name)
            self.assertEqual(arr.shape, (1, 21))
            self.assertEqual(arr.dtype.kind, "i")
            self.assertFalse(np.delete(arr, PAIR, axis=1).any())
            self.assertEqual(arr[0, PAIR], expected.get(field.name, 0), field.name)

    def test_change_branch_for_the_same_member(self):
        # Forecast 0 -> request two and 1 -> request three. Actual 0 on both.
        self.t[0, 4, 0, 3] = 1
        self.row[6] = 3
        self.u[0, 4, 0, 2] = [5, 2, 2, 2]
        self.actual_u[0, 4, 0, 1] = [0, 2, 2, 2]
        self.actual_u[0, 4, 0, 2] = [5, 2, 2, 2]  # a privileged rescue
        self.check(
            branches=1,
            continued=1,
            first_paid=2,
            first_changed=1,
            support_changed=2,
            rerouted=1,
            second_paid=2,
            last_checked=1,
            fabricated=1,
            passes=1,
            pass_changed=1,
            false_positive=2,
        )
        # Swap roles. No change of support despite both readings changing.
        self.actual_t[0, 0, 0, 3] = 1
        self.actual_u[0, 0, 0, 2] = [5, 2, 2, 2]
        self.check(
            count=1,
            passes=1,
            branches=2,
            continued=2,
            first_paid=2,
            first_changed=2,
            rerouted=2,
            second_paid=2,
            pass_changed=1,
            false_positive=1,
        )

    def test_immediate_completion_overrides_a_missing_reply(self):
        self.actual_t[0, :, 0, 3] = 16
        self.actual_t[0, 0, 0, :2] = [5, 2]
        self.check(
            branches=1,
            missing=1,
            fabricated=1,
            first_paid=2,
            first_changed=2,
            passes=1,
            pass_changed=1,
            false_positive=2,
        )
        self.actual_t[0, 4, 0, :2] = [5, 2]
        self.check(
            branches=1,
            completed=1,
            fabricated=1,
            first_paid=2,
            first_changed=2,
            passes=2,
            count=2,
        )

    def test_legal_stop_differs_from_absence(self):
        self.row[[0, 2, 6]] = 0
        self.check(first_paid=2, branches=1, stopped=1)

    def test_permission_requires_every_survivor(self):
        self.actual_t[0, 0, 0, :2] = [5, 2]
        self.actual_t[0, 4, 0, 10] = 6
        self.check(illegal_first=1, false_positive=2, pass_changed=2)
        self.actual_t[0, 4, 0, 10] = 5
        self.actual_u[0, 4, 0, 1, 2] = 6
        self.check(
            first_paid=2,
            branches=1,
            illegal_next=1,
            passes=1,
            pass_changed=1,
            false_positive=2,
        )

    def test_equal_totals_hide_two_different_declarations(self):
        self.row[0] = 1
        self.actual_t[0, 4, 0, 3] = self.t[0, 4, 0, 3] = 1
        self.u[0, 4, 0, 1, 0] = 0
        self.actual_u[0, 0, 0, 1, 0] = 0
        self.check(
            count=1,
            passes=1,
            branches=2,
            continued=2,
            first_paid=2,
            second_paid=2,
            last_checked=2,
            false_positive=1,
            false_negative=1,
            pass_changed=2,
        )

    def test_probes_in_both_positions(self):
        for j in range(3):
            self.row[[0, 1, 2, 6]] = [1, 1, 113 + j, 113 + j]
            self.t[0, 0, 0, :3] = [5, 2, 7]
            self.actual_t[:] = self.t
            self.actual_t[0, 4, 0, j] = self.t[0, 0, 0, j]
            self.check(
                first_paid=2,
                second_paid=2,
                last_checked=2,
                last_changed=1,
                branches=1,
                continued=1,
                passes=1,
                false_positive=1,
            )
            self.row[[0, 1, 2, 6]] = [2, 113 + j, 112, 112]
            self.t[0, :, 111, :2] = [5, 2]
            self.actual_t[:] = self.t
            self.actual_t[0, 4, 111, 9] = 16
            self.check(
                first_paid=2,
                second_paid=2,
                last_checked=2,
                last_changed=1,
                count=2,
                passes=2,
                branches=1,
                continued=1,
            )

    def test_reject_inconsistent_plan_and_inputs(self):
        for at, val in ((0, 1), (1, 0), (1, 116), (3, 2), (6, 3)):
            before = self.row[at]
            self.row[at] = val
            with self.assertRaises(ValueError):
                self.result()
            self.row[at] = before
        for array, key, wrong in (
            (self.t, (0, 0, 0, 10), 6),
            (self.u, (0, 4, 0, 1, 2), 6),
            (self.t, (0, slice(None), 0, slice(2)), 5),
            (self.actual_t, (0, 5, 111, 16), 17),
            (self.cap, (0, 1, 1), 17),
            (self.need, (0, 1), 5),
        ):
            before = array[key].copy()
            array[key] = wrong
            with self.assertRaises(ValueError):
                self.result()
            array[key] = before
        self.u[0, 4, 0, 4] = 255
        with self.assertRaises(ValueError):
            self.result()
        self.assertEqual(self.result(missing=True).count.sum(), 2)
        self.u[0, 4, 0, 1] = 255
        with self.assertRaises(ValueError):
            self.result(missing=True)
        self.u[0, 4, 0, 1] = [5, 2, 2, 2]
        self.u[0, 4, 0, 4, 2] = 0
        with self.assertRaises(ValueError):
            self.result(missing=True)


def scalar(t, u, at, au, caps, need, mask, first, choose):
    """Literal dictionaries indexed by readings, one independent trial per body."""
    members = [h for h in range(8) if mask >> h & 1]

    def observe(h, T, U, action=None):
        g = first if action is None else action
        if not g or g > 112:
            old = (
                T[h, first - 1]
                if action is not None and 1 <= first <= 112
                else np.zeros(17)
            )
            return True, bool((old[:2] >= need).all()), int(old[g - 113]) if g else 0
        j = (g - 1) // 16
        if action is None or first > 112:
            cell = T[h, g - 1]
            floor, y = cell[10 + j], cell[3 + j]
        else:
            cell = U[h, first - 1, g - 1]
            floor, y = cell[2:]
        return floor <= caps[h // 4, j], bool((cell[:2] >= need).all()), int(y)

    def paths(T, U):
        by = defaultdict(list)
        for h in members:
            good, done, y = observe(h, T, U)
            if not good:
                return {}
            by[y].append((h, done))
        return by

    predicted, actual = paths(t, u), paths(at, au)
    program = {}
    claimed = set()
    earned = set()
    if not first:
        return [0] * 10, Counter()
    for y, group in predicted.items():
        program[y] = 0 if all(done for h, done in group) else choose(y)
        collected = defaultdict(list)
        for h, _ in group:
            allowed, passed, last = observe(h, t, u, program[y])
            assert allowed
            collected[last].append((h, passed))
        for leaf in collected.values():
            if all(p for h, p in leaf):
                claimed.update(h for h, p in leaf)
    next_codes = [0] * 8
    for y, group in predicted.items():
        for h, _ in group:
            next_codes[h] = program[y]
    metrics = Counter(illegal_first=int(not actual), branches=len(actual))
    for y, group in actual.items():
        if all(done for h, done in group):
            metrics["completed"] += 1
            earned.update(h for h, _ in group)
        elif y not in program:
            metrics["missing"] += 1
        elif not program[y]:
            metrics["stopped"] += 1
        else:
            cells = {h: observe(h, at, au, program[y]) for h, _ in group}
            if not all(cell[0] for cell in cells.values()):
                metrics["illegal_next"] += 1
                continue
            metrics["continued"] += 1
            for h, (_, _, last) in cells.items():
                if all(done for _, done, r in cells.values() if last == r):
                    earned.add(h)
    metrics.update(
        count=len(earned),
        false_positive=len(claimed - earned),
        false_negative=len(earned - claimed),
    )
    return [len(claimed), first, *next_codes], metrics


class Independent(unittest.TestCase):
    @unittest.skipUnless(
        Path(os.getenv("CAM_MARKS", "target/release/cam-marks")).exists(),
        "requires native menu",
    )
    def test_hand_controls_and_false_certainty(self):
        _, _, _, bits, caps = patches()
        t, u = calibrated(bits, paid())
        needs = np.tile(np.uint8([5, 2]), (5, 1))
        p = menu(t, u, caps, needs)
        a = replay(p, t, u, t, u, caps, needs, np.arange(5))
        np.testing.assert_array_equal(a.count, p.count)
        np.testing.assert_array_equal(a.count.sum(axis=1), [21, 12, 14, 23, 14])
        self.assertEqual(
            (
                a.false_positive
                + a.false_negative
                + a.illegal_first
                + a.illegal_next
                + a.first_changed
                + a.last_changed
                + a.support_changed
                + a.missing
            ).sum(),
            0,
        )
        altered = u.copy()
        altered[2, 0, 36, 81, :2] = [5, 2]
        p = menu(t, altered, caps, needs)
        a = replay(p, t, altered, t, u, caps, needs, np.arange(5))
        self.assertEqual(p.count[2, PAIR], 2)
        self.assertEqual(a.count[2, PAIR], 0)
        self.assertEqual(a.passes[2, PAIR], 1)
        self.assertEqual(a.false_positive[2, PAIR], 2)

    def test_observed_tree_enumeration(self):
        rng = np.random.default_rng(108)
        index = np.array([1, 1, 0, 1, 0, 0], dtype=">u4")
        n = len(index)
        t = rng.integers(0, 5, (2, 8, 112, 17), dtype=np.uint8)
        u = rng.integers(0, 5, (2, 8, 112, 112, 4), dtype=np.uint8)
        at = rng.integers(0, 6, t.shape, dtype=np.uint8)
        au = rng.integers(0, 6, u.shape, dtype=np.uint8)
        caps = rng.integers(4, 6, (n, 2, 7), dtype=np.uint8)
        need = np.tile(np.uint8([3, 1]), (n, 1))
        rows = np.zeros((n, 21, 10), np.uint8)
        expected = {}
        for i, k in np.ndindex(n, 21):
            j = index[i]
            first = int(rng.integers(0, 116))
            row, c = scalar(
                t[j],
                u[j],
                at[j],
                au[j],
                caps[i],
                need[i],
                int(MASKS[k]),
                first,
                lambda y: int(rng.choice([0, 113, 114, 115, rng.integers(1, 113)])),
            )
            rows[i, k] = row
            expected[i, k] = c
        result = replay(Plans(rows), t, u, at, au, caps, need, index)
        for ix, want in expected.items():
            for name in (
                "count",
                "false_positive",
                "false_negative",
                "illegal_first",
                "branches",
                "completed",
                "missing",
                "stopped",
                "illegal_next",
                "continued",
            ):
                self.assertEqual(getattr(result, name)[ix], want[name], (ix, name))
