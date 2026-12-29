"""Independent counterfactuals from literal member-specific stock updates."""

import os
import shutil
import subprocess
import tempfile
import unittest
from itertools import combinations
from pathlib import Path

import numpy as np

from scripts.advance.data import Fold, Goals
from scripts.advance.footprints import END, FRESH, HIT
from scripts.advance.questions import ask, generate, schedule, trials
from scripts.pairs import advance


def path(x, y=3, to=5):
    return int(np.flatnonzero((END == [25 * y + x, 25 * to + x]).all(axis=1))[0])


def proposal(g, bodies, states, segment):
    """Stop when the entire reading group has conformed. Try each d afresh."""
    required = g[:, 0].astype(int)
    out = np.zeros(32, int)
    if np.all(states >= required):
        return out
    before = np.minimum(required, states).sum()
    for i in range(16):
        z = [
            advance(END, s, b, 226 + segment + 685 * i)[0]
            for s, b in zip(states, bodies, strict=True)
        ]
        if np.all(z <= g[:, 1]):
            out[i] = 1
            out[i + 16] = np.minimum(required, z).sum() - before
    return out


def literal(pair, setting):
    m, u, w, d, v = map(int, setting)
    members = [i for i in range(8) if m >> i & 1]
    blank = np.zeros((len(members), 225), int)
    cold = []
    parts = {}
    freq = {}
    for sign, seg in [(1, u), (-1, w)]:
        initial = proposal(pair[0], members, blank, seg) - proposal(
            pair[1], members, blank, seg
        )
        cold.append(initial)
        z, y = zip(
            *(
                advance(END, s, b, 226 + seg + 685 * (d - 1))
                for s, b in zip(blank, members, strict=True)
            ),
            strict=True,
        )
        for reading in sorted(set(y)):
            i = np.flatnonzero(np.array(y) == reading)
            post = [members[k] for k in i]
            after = np.array(z)[i]
            change = proposal(pair[0], post, after, v) - proposal(
                pair[1], post, after, v
            )
            parts[reading] = parts.get(reading, 0) + sign * change
            freq[reading] = len(i)
    count = np.array(list(freq.values()))
    mixed = np.array(list(parts.values()), float)
    work = int(pair[0, :, 0].sum())
    mixed[:, 16:] /= count[:, None] * work
    cold = np.array(cold, float)
    cold[:, 16:] /= len(members) * work
    return cold, mixed, count / len(members), list(parts)


@unittest.skipUnless(shutil.which("cargo"), "needs Rust")
class Questions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        subprocess.run(
            [
                "cargo",
                "run",
                "--quiet",
                "--release",
                "--bin",
                "cam-advance",
                "--",
                "bands",
                cls.root / "grids",
            ],
            check=True,
        )
        cls.goals = Goals(cls.root)
        cls.pair = cls.goals.bands([2196, 2193])
        cls.u, cls.w = path(12), path(20)
        cls.setting = [6, cls.u, cls.w, 4, cls.u]

    def test_quartet(self):
        for pair in (self.pair, self.goals.bands([2195, 2193])):
            c = ask(pair, self.setting)
            self.assertEqual(c.mass.tolist(), [0.5, 0.5, 0, 0])
            self.assertEqual(c.mixed[:2, 4].tolist(), [1, 0])
            self.assertEqual(c.mixed[:2, 20].tolist(), [1 / 6, -0.5])
            self.assertAlmostEqual(
                np.var(c.mixed[:2][:, [4, 20]], axis=0).sum(), 13 / 36
            )
            self.assertEqual(c.cold[0, [4, 20]].tolist(), [1, 0.5])
            self.assertEqual(c.q1[:2, :, 17].tolist(), [[2 / 16] * 2, [3 / 16] * 2])
            self.assertEqual(c.q1[0, 0, :8].tolist(), [0, 1, 1, 0, 0, 0, 0, 0])
            self.assertEqual(
                c.q1[0, 0, 8:17].tolist(),
                [0.5, 3 / 8, 0.5, 5 / 8, 0.5, 3 / 8, 0.5, 5 / 8, 0.25],
            )
            np.testing.assert_array_equal(c.q1[0, :, :17], c.q1[1, :, :17])
            np.testing.assert_array_equal(c.q0, c.q1[0] * np.array([1] * 12 + [0] * 6))
            np.testing.assert_array_equal(c.q1[0, 0, 12:16], c.q1[0, 1, 12:16])
        self.assertEqual(c.cold[1, [4, 20]].tolist(), [0, 0])
        zero = ask(pair, [6, self.u, self.w, 1, self.u])
        self.assertEqual(zero.mass.tolist(), [1, 0, 0, 0])
        self.assertEqual(zero.q1[0, 1, 17], 0)
        self.assertTrue(zero.cold.any())
        self.assertFalse(zero.mixed.any())

    def test_orientation_null_and_depth_order(self):
        c = ask(self.pair, self.setting)
        rev = ask(self.pair[::-1], self.setting)
        change = ask(self.pair, [6, self.w, self.u, 4, self.u])
        repeat = ask(self.pair, self.setting, np.arange(16, 0, -1))
        np.testing.assert_array_equal(c.mixed, -rev.mixed)
        np.testing.assert_array_equal(c.cold, -rev.cold)
        np.testing.assert_array_equal(c.mixed, -change.mixed)
        np.testing.assert_array_equal(c.cold[::-1], change.cold)
        np.testing.assert_array_equal(c.mixed, repeat.mixed)
        np.testing.assert_array_equal(c.cold, repeat.cold)
        same = self.pair[[0, 0]]
        null = ask(same, self.setting)
        self.assertFalse(null.mixed.any() or null.cold.any())
        with self.assertRaises(ValueError):
            ask(self.pair, [6, self.u, self.w, 5, self.u])

    def test_completed_and_incomplete_groups(self):
        center = path(12, 4, 4)
        bodies = np.array([0, 4])
        stock = 3 * HIT[center, [0, 1]]
        for k, admitted in [(901, 1), (1081, 0)]:
            p = self.goals.bands([k, k])
            result = trials(p, bodies, stock, center)
            self.assertEqual(result.done, not admitted)
            self.assertEqual(result.y[:, 2].tolist(), [admitted] * 2)
            self.assertFalse(result.y[:, 16:].any())
            self.assertEqual(result.y[:, 3:].sum(), 0)

    def test_sampling_without_labels(self):
        numbers = self.goals.jobs(Fold.FIT)[1]
        g = self.goals.bands(numbers)
        draws = schedule(g)
        self.assertEqual(draws.pair.shape, (4596, 2))
        self.assertEqual(draws.settings.shape, (4596, 5))
        self.assertEqual(
            draws.settings[[0, 1, -1]].tolist(),
            [
                [192, 414, 407, 5, 414],
                [17, 408, 414, 2, 407],
                [12, 166, 419, 15, 419],
            ],
        )
        self.assertEqual(
            draws.pair[:12].tolist(),
            [list(z) for z in combinations(range(4), 2) for _ in range(2)],
        )
        np.testing.assert_array_equal(
            draws.pair // 4,
            np.repeat(np.arange(383), 12)[:, None] * np.ones((1, 2), int),
        )
        self.assertEqual(
            set(draws.settings[:, 0]),
            {6, 12, 17, 34, 68, 96, 102, 136, 192, 196, 204, 238, 255},
        )
        self.assertTrue(np.all(draws.settings[:, 1] != draws.settings[:, 2]))
        np.testing.assert_array_equal(draws.settings[::2, 1], draws.settings[::2, 4])
        np.testing.assert_array_equal(draws.settings, schedule(g).settings)
        optional = False
        for i, (ij, setting) in enumerate(zip(draws.pair, draws.settings, strict=True)):
            m, u, w, d, v = setting
            members = np.flatnonzero((m >> np.arange(8)) & 1)
            work = g[ij[0], :, 1].copy()
            work[np.arange(225) % 25 < 8] = 0
            limit = work[work > 0].min()
            maximum = 1 + int(
                np.flatnonzero((FRESH[:, members] <= limit).all(axis=1))[-1]
            )
            self.assertTrue(1 <= d <= maximum)
            if i % 2 == 0:
                self.assertEqual(d, maximum)
            hit = HIT[[u, w, v]][:, np.unique(members // 4)]
            self.assertTrue(np.all(~hit | (work > 0)))
            optional |= not (hit[0] & (g[ij[0], :, 0] > 0)).any()
        self.assertTrue(optional)
        for i in np.linspace(0, len(draws.pair) - 1, 37, dtype=int):
            pair, setting = g[draws.pair[i]], draws.settings[i]
            expected, mixed, mass, ys = literal(pair, setting)
            c = ask(pair, setting)
            np.testing.assert_array_equal(c.cold, expected)
            np.testing.assert_array_equal(c.mixed[: len(ys)], mixed)
            np.testing.assert_array_equal(c.mass[: len(ys)], mass)
            self.assertEqual((c.q1[: len(ys), 1, 17] * 16).tolist(), ys)

    @unittest.skipUnless(os.getenv("CAM_ADVANCE"), "all questions")
    def test_all_questions(self):
        g = self.goals.bands(self.goals.jobs(Fold.FIT)[1])
        q = generate(g)
        self.assertEqual(q.cold.shape, (4596, 2, 32))
        self.assertEqual(q.mixed.shape, (4596, 4, 32))
        self.assertTrue(np.allclose(q.mass.sum(axis=1), 1))
        self.assertFalse(q.mixed[q.mass == 0].any())
        self.assertGreater(np.count_nonzero(q.mixed), 0)
        self.assertGreater(np.count_nonzero(q.cold), 0)
        self.assertLessEqual(q.counts[:, 0].sum(), 4706304)
        self.assertEqual(
            q.counts[:, 0].sum(),
            128 * sum(int(m).bit_count() for m in q.settings[:, 0]),
        )
        with self.assertRaises(ValueError):
            schedule(g[:-1])
