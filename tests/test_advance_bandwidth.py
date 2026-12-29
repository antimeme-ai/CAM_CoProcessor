"""Exhaustive set partitions check the retrospective message bound."""

import os
import unittest
from pathlib import Path

import numpy as np

from scripts.advance.bandwidth import build, partition, pure
from scripts.advance.data import Bank, Fold, Goals


def oracle(best):
    # Enumerate assignments as restricted growth strings, without a graph.
    n = best.shape[1]
    result = n

    def extend(prefix, k):
        nonlocal result
        if k >= result:
            return
        if len(prefix) == n:
            for j in range(k):
                members = [i for i, c in enumerate(prefix) if c == j]
                if (np.bitwise_and.reduce(best[:, members], axis=1) == 0).any():
                    return
            result = k
            return
        for c in range(k + 1):
            extend((*prefix, c), max(k, c + 1))

    extend((0,), 1)
    return result


class Messages(unittest.TestCase):
    def test_pairwise_does_not_suffice(self):
        matrix = np.array([[3, 5, 6], [1, 1, 1]])
        q = partition(matrix)
        self.assertEqual(len(q.clique), 1)
        self.assertEqual(len(set(q.assign)), 2)
        q = partition(np.array([[1, 2, 4, 8]]))
        self.assertEqual(len(q.clique), 4)
        self.assertEqual(len(set(q.assign)), 4)
        with self.assertRaises(ValueError):
            partition(np.array([[1, 2, 0]]))

    def test_arbitrary_cases(self):
        rnd = np.random.default_rng(2781)
        for _ in range(75):
            m, n = rnd.integers(1, 5), rnd.integers(1, 8)
            best = rnd.integers(1, 32, size=(m, n))
            q = partition(best)
            self.assertEqual(len(set(q.assign)), oracle(best))
            for j in set(q.assign):
                cells = best[:, q.assign == j]
                self.assertTrue(np.bitwise_and.reduce(cells, axis=1).all())

    @unittest.skipUnless(os.environ.get("CAM_ADVANCE"), "needs development bank")
    def test_development_intersection_and_real_decisions(self):
        base = Path(os.environ["CAM_ADVANCE"])
        g = Goals(base)
        dev = Bank(base, g, Fold.DEVELOPMENT)
        m = dev.menu.subset(np.array([901]))
        b = dev.b_ids[4:8]
        h = dev.loss[4:8]
        q = build(m, b, h)
        self.assertEqual(len(q.rows.n), 2)
        self.assertEqual(len(q.witness), 1)
        self.assertEqual(q.witness[0][2], 901)
        self.assertEqual(q.witness[0][-1], 1)
        self.assertEqual(q.assign[1:].tolist(), [q.assign[1]] * 3)
        self.assertNotEqual(q.assign[0], q.assign[1])
        old = pure(m, h, b, h)
        self.assertEqual(len(set(old)), 2)
        self.assertIsNone(pure(m, h, b[1:], h[1:]))
        self.assertIsNone(pure(m, h, b[:1], h[:1]))
