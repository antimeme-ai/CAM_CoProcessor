"""Independent geometry and split checks, before requesting a single action."""

import itertools
import shutil
import subprocess
import tempfile
import unittest
from collections import Counter
from pathlib import Path

O, E, W, N, S, NE, NW = (0, 0), (1, 0), (-1, 0), (0, -1), (0, 1), (1, -1), (-1, -1)
SEEDS = (
    (O, E),
    (O, E, W),
    (O, E, N),
    (O, E, N, NE),
    (O, E, W, N),
    (O, E, N, NW),
    (O, E, W, N, NE),
    (O, E, W, N, S),
)
MARKS = (((0, -2), (0, 2)), (W, (1, 1)), ((-2, 0), (2, 0)), ((0, -2), (-2, 0), (1, 1)))
PATCHES = tuple(
    {
        (i, j)
        for i in range(-3, 4)
        for j in range(-3, 4)
        if min(abs(i - x) + abs(j - y) for x, y in seeds) <= 2
    }
    for seeds in SEEDS
)
WITNESS = {(x, y) for x in range(9) for y in range(9) if abs(x - 4) + abs(y - 4) <= 2}
DEMANDS = (3, 5, 7, 10, 12, 14)


def maps(blob):
    # Sparse keys are physical coordinates. Include every optional site.
    out = {}
    for i, (l, h) in enumerate(zip(blob[::2], blob[1::2], strict=True)):
        if not 0 <= l <= h <= 16:
            raise ValueError("inverted band")
        if h:
            out[i % 25, i // 25] = (l, h)
    return out


def canon(piece):
    variants = []
    for transpose, rx, ry in itertools.product((0, 1), (1, -1), (1, -1)):
        pts = [
            (rx * x, ry * y, band) if not transpose else (rx * y, ry * x, band)
            for (x, y), band in piece.items()
        ]
        x0 = min(x for x, _, _ in pts)
        y0 = min(y for _, y, _ in pts)
        variants.append(tuple(sorted((x - x0, y - y0, band) for x, y, band in pts)))
    return min(variants)


def workclass(piece):
    components = (
        {k: v for k, v in piece.items() if a <= k[0] < b}
        for a, b in [(9, 16), (17, 24)]
    )
    return tuple(sorted(canon(m) for m in components if m))


def expect(family, patches, demand, marker, delta, v, uniform=False):
    first = MARKS[marker - 1] if patches == 1 else MARKS[(marker - 1) // 2]
    targets = [first] if patches == 1 else [first, MARKS[0] if marker % 2 else (E,)]
    result = {k: (0, 7) for k in WITNESS}
    for i, markers in enumerate(targets):
        req = demand - delta * i
        cap = (3, 0) if v & (2 >> i) else O
        other = (1, 2) if v & 1 else NE
        for x, y in PATCHES[family - 1]:
            lo = req if (x, y) in markers else 0
            hi = req + 1
            if (x, y) == cap or uniform:
                hi = req
            if patches == 1 and (x, y) == other:
                hi = req - delta
            result[x + 12 + 8 * i, y + 4] = (lo, hi)
    return result


@unittest.skipUnless(shutil.which("cargo"), "needs Rust")
class Population(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.dest = Path(temp.name) / "grids"
        cls.cmd = [
            "cargo",
            "run",
            "--release",
            "--quiet",
            "--bin",
            "cam-advance",
            "--",
            "bands",
            str(cls.dest),
        ]
        subprocess.run(cls.cmd, check=True)
        lines = (cls.dest / "goals.tsv").read_text().splitlines()
        cls.header = lines[0]
        rows = [tuple(map(int, line.split("\t"))) for line in lines[1:]]
        raw = (cls.dest / "bands.bin").read_bytes()
        if len(raw) != len(rows) * 450:
            raise ValueError("unexpected grid count")
        cls.ids = [r[0] for r in rows]
        cls.meta = {r[0]: r[1:] for r in rows}
        cls.pieces = {
            k: maps(raw[450 * i : 450 * (i + 1)]) for i, k in enumerate(cls.ids)
        }

    def test_ranges_order_layout_and_protection(self):
        self.assertEqual(
            self.header.split(),
            [
                "goal",
                "fold",
                "family",
                "patches",
                "demand",
                "marker",
                "delta",
                "variant",
                "parent",
                "ordinary",
            ],
        )
        self.assertEqual(
            self.ids,
            [
                *range(1, 1621),
                *range(2001, 5073),
                *range(6001, 6025),
                *range(7001, 7097),
                8001,
                8002,
                8003,
            ],
        )
        self.assertEqual(
            Counter(row[0] for row in self.meta.values()),
            {0: 1620, 1: 1532, 2: 384, 3: 1152, 4: 96, 5: 24, 6: 7},
        )
        raw = (self.dest / "bands.bin").read_bytes()
        self.assertEqual(raw[208:210], b"\x00\x07")
        self.assertEqual(self.pieces[901][10, 4], (3, 3))
        self.assertEqual(self.pieces[912][20, 4], (3, 4))
        for k, m in self.pieces.items():
            h = 4 if 7001 <= k <= 7096 else 7
            self.assertEqual(
                {q: v for q, v in m.items() if q[0] < 9},
                {q: (0, h) for q in WITNESS},
                k,
            )
            if k >= 2001:
                self.assertFalse(any(q[0] in (16, 24) for q in m), k)
        sentinel = self.dest / "keep"
        sentinel.write_text("first")
        self.assertNotEqual(
            subprocess.run(self.cmd, check=False, capture_output=True).returncode, 0
        )
        self.assertEqual(sentinel.read_text(), "first")
        self.assertEqual((self.dest / "bands.bin").read_bytes(), raw)

    def test_all_limits_and_assignments(self):
        choices = itertools.product(
            range(1, 9), (1, 2), DEMANDS, range(1, 5), (0, 1), range(4)
        )
        for k, params in enumerate(choices, 2001):
            family, *_, v = params
            fold = (
                6
                if 2193 <= k <= 2196
                else (1 if family < 5 else 2 if family == 5 else 3)
            )
            self.assertEqual(self.meta[k], (fold, *params, k - v, 0), k)
            self.assertEqual(self.pieces[k], expect(*params), k)
            m = self.pieces[k]
            for bit in (1, 2):
                moved = self.pieces[k - v + (v ^ bit)]
                self.assertEqual(Counter(m.values()), Counter(moved.values()))
                self.assertEqual(sum(m[q] != moved[q] for q in m), 2)
                self.assertEqual(
                    {q: l for q, (l, _) in m.items()},
                    {q: l for q, (l, _) in moved.items()},
                )

    def test_challenges(self):
        ordinary = [base + i for base in (3921, 4305, 4689) for i in range(32)]
        for k, j in enumerate(ordinary, 7001):
            v = (k - 7001) % 4
            self.assertEqual(self.meta[k], (4, *self.meta[j][1:7], k - v, j))
            expected = self.pieces[j] | dict.fromkeys(WITNESS, (0, 4))
            self.assertEqual(self.pieces[k], expected, k)
        for k, (f, m, t) in enumerate(
            itertools.product((6, 7, 8), range(1, 5), (15, 16)), 6001
        ):
            self.assertEqual(self.meta[k], (5, f, 2, t, m, 0, 0, k - (t - 15), 0))
            self.assertEqual(self.pieces[k], expect(f, 2, t, m, 0, 0, True), k)
        for k in (8001, 8002, 8003):
            high = 16 if k == 8003 else k - 7996
            low = 16 if k == 8003 else 5
            centers = [(12, 4), (20, 4)] if k == 8003 else [(12, 4), (13, 5)]
            need = {(12, 2), (12, 6), (20, 2), (20, 6)} if k == 8003 else set(centers)
            expected = dict.fromkeys(WITNESS, (0, 7))
            for x, y in itertools.product(range(25), range(9)):
                if min((x - i) ** 2 + (y - j) ** 2 for i, j in centers) <= 4:
                    expected[x, y] = (low if (x, y) in need else 0, high)
            self.assertEqual(self.pieces[k], expected, k)
            self.assertEqual(
                self.meta[k], (6, 0, 2 if k == 8003 else 1, low, 0, 0, 0, 0, 0)
            )

    def test_congruences(self):
        self.assertEqual([len(s) for s in PATCHES], [18, 23, 21, 24, 24, 24, 27, 25])
        self.assertEqual(len({canon(dict.fromkeys(shape, 1)) for shape in PATCHES}), 8)
        prior = {canon(self.pieces[k]) for k in range(1, 1621)}
        grids = {canon(self.pieces[k]) for k in range(2001, 5073)}
        self.assertEqual(len(grids), 3072)
        self.assertFalse(grids & prior)
        all_work = Counter(workclass(self.pieces[k]) for k in range(2001, 5073))
        self.assertEqual(Counter(all_work.values()), {1: 2904, 2: 84})
        disjoint = set()
        for fold, a, b in ((1, 744, 1485), (2, 192, 378), (3, 564, 1122)):
            selected = [k for k in range(2001, 5073) if self.meta[k][0] == fold]
            work = {workclass(self.pieces[k]) for k in selected}
            self.assertEqual(len(work), b)
            self.assertEqual(sum(len(x) == 1 for x in work), a)
            self.assertFalse(disjoint & work)
            disjoint.update(work)
