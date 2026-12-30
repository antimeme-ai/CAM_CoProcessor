"""Which answer belongs to each earlier mark?"""

import unittest
from types import SimpleNamespace

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.marks import fidelity
from scripts.marks.contact import calibrated
from scripts.marks.forecast import Questions
from tests.marks_examples import paid, patches


class Donors(unittest.TestCase):
    def setUp(self):
        q = Questions(patches()[0][2:3])
        self.t, self.u = calibrated(q.bits, paid())
        self.w = SimpleNamespace(reachable=np.zeros(self.u.shape[:-1], dtype=np.int32))
        self.perm = np.broadcast_to(np.arange(112), self.t.shape[:3]).copy()
        self.a, self.b = 36, 4
        self.perm[0, 0, [36, 4]] = [4, 36]
        self.w.reachable[0, 0, 36, 81] = 3
        self.w.reachable[0, 0, 4, 81] = 1
        same(self.u[0, 0, [36, 4], 81], [[0, 0, 2, 5], [0, 0, 2, 2]])

    def rows(self, predicted):
        idx = (np.arange(1)[:, None, None], np.arange(8)[None, :, None], self.perm)
        changes = fidelity.swap(
            self.perm, self.t, self.u, self.t, predicted, predicted[idx], self.w
        )
        return fidelity.donors(self.perm, self.t, self.u, predicted, self.w, changes)

    def test_move_or_reverse(self):
        for outer in range(3):
            for inner in range(3):
                u = self.u.copy()
                for j, k, x in [(36, 4, outer), (4, 36, inner)]:
                    if x == 1:
                        u[0, 0, j, 81] = self.u[0, 0, k, 81]
                    elif x == 2:
                        u[0, 0, j, 81, 3] = 7 + j // 16
                r = self.rows(u)
                # (live,kind,differ,old,new,number,changed)
                self.assertEqual(r.shape, (2 * 3 * 2 * 3 * 3, 7))
                s = r[:, 5].reshape(2, 3, 2, 3, 3)
                total = np.zeros((3, 3), int)
                # Each label is relative to that answer's *own* history.
                as_donor = [1, 0, 2]
                total[outer, as_donor[inner]] += 3
                total[inner, as_donor[outer]] += 1
                same(s[1, 0, 1], total)
                self.assertEqual(s[0].sum(), 224)
                self.assertEqual(
                    s[0, 0, 0, 0, 0],
                    (self.u[0, 0, 36] == self.u[0, 0, 4]).all(axis=-1).sum() * 2,
                )
                self.assertEqual(
                    r.reshape(2, -1, 7)[1, :, 6].sum(),
                    4 * int((u[0, 0, 36, 81] != u[0, 0, 4, 81]).any()),
                )

    def test_silent_exchanges(self):
        self.perm[0, 3, :2] = [1, 0]
        self.perm[0, 2, 2:4] = [3, 2]
        same(self.t[0, 3, 0], self.t[0, 3, 1])
        same(self.t[0, 2, 2], self.t[0, 2, 3])
        r = self.rows(self.u)[:, 5].reshape(2, 3, 2, 3, 3)
        same(r[0, 1:, 0, 0, 0], [224, 224])
        same(r[:, 1:, 1], np.zeros_like(r[:, 1:, 1]))
        self.perm[0, 2, 2] = 2
        with self.assertRaises(ValueError):
            fidelity.donors(
                self.perm, self.t, self.u, self.u, self.w, np.zeros((6, 10), int)
            )

    def test_corrupted_summary(self):
        with self.assertRaises(ValueError):
            fidelity.donors(
                self.perm, self.t, self.u, self.u, self.w, np.zeros((6, 10), int)
            )
