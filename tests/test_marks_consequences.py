"""Off-policy errors, checked before any candidate is selected."""

import unittest
from itertools import product

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.advance.data import MASKS, SIZE
from scripts.marks import consequences as errors
from scripts.marks.contact import calibrated
from scripts.marks.physical_check import check
from tests.marks_examples import paid, patches


def blank():
    t = np.zeros((1, 8, 112, 17), np.uint8)
    u = np.zeros((1, 8, 112, 112, 4), np.uint8)
    return (
        t.copy(),
        u.copy(),
        t,
        u,
        np.full((1, 2, 7), 5, np.uint8),
        np.uint8([[5, 2]]),
        np.array([0]),
    )


def oracle(t, u, at, au, caps, needs, index):
    """Literal sets on three distinguished cuts plus 109 equivalent defaults.

    In this fixture all other cuts have equal caps and all-zero replies.
    Enumerate once per member and compare the two lists of observations.
    """
    assert len(index) == 1 and index[0] == 0
    assert (caps == 5).all() and needs.tolist() == [[5, 2]]
    result = np.zeros((14, 2, 5), np.int64)
    commands = [(0, 1), (17, 1), (51, 1), (111, 109)]

    def branch(first, last, h, step, prior, f, g):
        slot = f // 16
        x = first[0, :, f].tolist()
        z = last[0, :, f, g].tolist()
        group = {k for k in prior if x[k][3 + slot] == x[h][3 + slot]}
        entered = all(x[k][10 + slot] <= 5 for k in prior)
        active = entered and not all(x[k][0] >= 5 and x[k][1] >= 2 for k in group)
        if step:
            records = z
            missing = any(z[k][2] == 255 for k in group)
            permitted = entered and all(z[k][2] <= 5 for k in group)
            survivors = {k for k in group if z[k][3] == z[h][3]}
            read = [x[h][3 + slot], z[h][3]]
            local = z[h][2] <= 5
        else:
            records = x
            active = True
            missing = False
            permitted = entered
            survivors = group
            read = [x[h][3 + slot]]
            local = x[h][10 + slot] <= 5
        done = {k for k in prior if records[k][0] >= 5 and records[k][1] >= 2}
        return (
            step and z[h][2] == 255,
            missing,
            local,
            permitted,
            h in done,
            survivors <= done,
            read,
            survivors,
            active,
        )

    for mask in MASKS:
        prior = {h for h in range(8) if mask & (1 << h)}
        for (f, nf), (g, ng) in product(commands, repeat=2):
            for h in prior:
                for step in (0, 1):
                    if not step and g:
                        continue
                    miss, absent, local, ok, done, end, read, group, _ = branch(
                        t, u, h, step, prior, f, g
                    )
                    _, _, fits, allowed, complete, stop, actual, peers, live = branch(
                        at, au, h, step, prior, f, g
                    )
                    events = [
                        True,
                        miss,
                        absent,
                        not miss and local and not fits,
                        not miss and fits and not local,
                        not absent and ok and not allowed,
                        not absent and allowed and not ok,
                        not miss and done and not complete,
                        not miss and complete and not done,
                        not absent and end and not stop,
                        not absent and stop and not end,
                        not miss and read[-1] != actual[-1],
                        not miss and read != actual,
                        not absent and group != peers,
                    ]
                    use = [
                        1,
                        len(prior) == 1 and allowed,
                        allowed,
                        live and allowed,
                        live,
                    ]
                    result[:, step] += np.outer(events, use) * nf * (ng if step else 1)
    return result


class Consequences(unittest.TestCase):
    def test_literal_permissions_and_identity(self):
        grid, _, _, bits, caps = patches()
        t, u = calibrated(bits[[2, 0, 1]], paid())
        needs = np.tile(np.uint8([5, 2]), (5, 1))
        index = np.array([1, 2, 0, 0, 0], dtype=">u4")
        ref = check(grid, t, u, caps, needs, index).cuts
        c = errors.counts(t, u, t, u, caps, needs, index)
        singles = SIZE == 1
        same(
            c.n,
            [
                [
                    5 * 49 * 112,
                    ref.first[:, singles].sum(),
                    ref.first.sum(),
                    ref.first.sum(),
                    5 * 49 * 112,
                ],
                [
                    ref.proposals.sum(),
                    ref.individual.sum(),
                    ref.admitted.sum(),
                    ref.reachable.sum(),
                    (ref.first - ref.completed).sum() * 112,
                ],
            ],
        )
        self.assertEqual(c.n[1, errors.INDIVIDUAL], 57556)
        self.assertEqual(c.n[1, errors.REACHABLE], 237118)
        self.assertEqual(len(errors.FIELDS), 14)
        for key in errors.FIELDS:
            a = getattr(c, key)
            self.assertEqual(a.dtype, np.int64)
            self.assertEqual(a.shape, (2, 5))
            if key != "n":
                self.assertFalse(a.any(), key)

    def test_prior_admission_contrasted_with_local_cap(self):
        t, u, at, au, caps, needs, index = blank()
        # Member 1 occurs in supports 1,17,255 with 11 members between them.
        t[0, 0, 17, 11] = 6
        c = errors.counts(t, u, at, au, caps, needs, index)
        same(c.member_false_refuse[:, errors.ALL], [3, 0])
        same(c.false_refuse[:, errors.ALL], [11, 11 * 112])
        same(c.false_refuse[:, errors.INDIVIDUAL], [1, 112])
        d = errors.counts(at, au, t, u, caps, needs, index)
        same(d.false_admit[:, errors.ALL], [11, 11 * 112])
        same(d.false_admit[:, errors.LIVE], [11, 0])
        same(d.false_admit[:, errors.ADMITTED], [0, 0])

    def test_prefix_and_membership(self):
        t, u, at, au, caps, needs, index = blank()
        t[0, 0, 0, 3] = 1
        c = errors.counts(t, u, at, au, caps, needs, index)
        same(c.reading[:, errors.ALL], [3, 0])
        same(c.prefix[:, errors.ALL], [3, 3 * 112])
        same(c.survivor[:, errors.ALL], [10, 10 * 112])
        t[0, :, 0, 3] = 1  # Same partition as the true zero readings.
        d = errors.counts(t, u, at, au, caps, needs, index)
        same(d.prefix[:, errors.ALL], [49, 49 * 112])
        self.assertFalse(d.survivor.any())

    def test_finish_is_unanimous_and_stops_before_second_cut(self):
        t, u, at, au, caps, needs, index = blank()
        at[0, 0, 0, :2] = [5, 2]
        c = errors.counts(t, u, at, au, caps, needs, index)
        self.assertEqual(c.missed_finish[0, errors.ALL], 3)
        self.assertEqual(c.missed_complete[0, errors.ALL], 1)
        self.assertEqual(c.n[1, errors.ADMITTED] - c.n[1, errors.REACHABLE], 112)
        self.assertEqual(c.n[1, errors.ALL] - c.n[1, errors.LIVE], 112)
        # Now each member of support 17 finishes on the first cut.
        at[0, 4, 0, :2] = [5, 2]
        c = errors.counts(t, u, at, au, caps, needs, index)
        self.assertEqual(c.missed_complete[0, errors.ALL], 4)
        self.assertEqual(c.n[1, errors.ADMITTED] - c.n[1, errors.REACHABLE], 448)

    def test_missing_excludes_exactly_the_affected_group(self):
        t, u, at, au, caps, needs, index = blank()
        u[0, 0, 0, 0] = 255
        u[0, 4, 0, 0, 3] = 2
        c = errors.counts(t, u, at, au, caps, needs, index)
        same(c.missing[:, errors.ALL], [0, 3])
        same(c.group_missing[:, errors.ALL], [0, 11])
        same(c.reading[:, errors.ALL], [0, 3])
        self.assertFalse(c.survivor.any())
        self.assertFalse(c.false_refuse.any())
        self.assertFalse(c.false_complete.any())
        t[0, 0, 0, 3] = 1
        d = errors.counts(t, u, at, au, caps, needs, index)
        same(d.group_missing[:, errors.ALL], [0, 3])

    def test_literal_set_oracle_and_duplicate_weight(self):
        rng = np.random.default_rng(23)
        t, u, at, au, caps, needs, index = blank()
        for f in [0, 17, 51]:
            for x in (t, at):
                x[0, :, f] = rng.integers(8, size=(8, 17))
            for g in [0, 17, 51]:
                for z in (u, au):
                    z[0, :, f, g] = rng.integers(8, size=(8, 4))
        u[0, 1, 0, 17] = 255
        expected = oracle(t, u, at, au, caps, needs, index)
        five = [np.repeat(row, 5, axis=0) for row in (caps, needs, index)]
        c = errors.counts(t, u, at, au, *five)
        same([getattr(c, name) for name in errors.FIELDS], 5 * expected)

    def test_reject_invalid(self):
        args = blank()
        for j, bad in [
            (0, args[0].astype(int)),
            (0, args[0][:, :, :, :16]),
            (1, args[1][:, :, :, :111]),
            (2, args[2][:0]),
            (3, np.full_like(args[3], 255)),
            (4, np.full_like(args[4], 17)),
            (5, np.uint8([[2, 2]])),
            (6, [-1]),
            (6, [1]),
            (6, [0.0]),
        ]:
            with self.subTest(field=j), self.assertRaises(ValueError):
                errors.counts(*args[:j], bad, *args[j + 1 :])
        for bad in ([0, 0, 255, 0], [17] * 4):
            args[1][0, 0, 0, 0] = bad
            with self.assertRaises(ValueError):
                errors.counts(*args)
