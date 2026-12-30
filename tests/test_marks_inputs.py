"""Drawing oracles for the two contact populations. No observations or scores."""

import itertools
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import numpy as np

from scripts.marks.grids import compile_grid, make


def drawing(centers, demands, caps=()):
    """Maximum over discs at each individual site, then explicit tip assignments."""
    out = np.zeros((225, 2), np.uint8)
    for i in range(225):
        out[i, 1] = max(
            (
                v
                for x, y, v in [(4, 4, 7), *centers]
                if (i % 25 - x) ** 2 + (i // 25 - y) ** 2 <= 4
            ),
            default=0,
        )
    for site, value in caps:
        out[site, 1] = value
    for site, value in demands:
        out[site, 0] = value
    return out


def footprint(a, b, r):
    # Euclidean distance to a finite horizontal or vertical segment.
    return {
        i
        for i in range(225)
        if max(0, a % 25 - i % 25, i % 25 - b % 25) ** 2
        + max(0, a // 25 - i // 25, i // 25 - b // 25) ** 2
        <= r * r
    }


def menu(h, l):
    paths = [(104, 104)]
    for site in (h, l):
        x, y = divmod(int(site), 25)[::-1]
        step = 25 if y < 4 else -25 if y > 4 else 1 if x < 14 else -1
        a, b = site + step, site + 2 * step
        paths.extend([(a, a), (b, b), (min(a, b), max(a, b))])
    return paths


def key(c, i):
    return tuple(a[i].tobytes() for a in (c.bits, c.caps, c.needs))


class Inputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = make()
        cls.idx = {int(k): i for i, k in enumerate(cls.b.ids)}
        cls.c = compile_grid(cls.b.grid)

    def test_population(self):
        b = self.b
        self.assertEqual(len(b.ids), 12481)
        self.assertTrue((np.diff(b.ids.astype(int)) > 0).all())
        self.assertGreaterEqual(b.ids.dtype.itemsize, 4)
        self.assertEqual(b.grid.dtype, np.uint8)
        self.assertEqual(b.grid.shape, (12481, 225, 2))
        self.assertEqual(len(np.unique(b.grid.reshape(len(b.ids), -1), axis=0)), 12481)
        for panel, start, end in [
            (0, 9001, 9005),
            (1, 10000, 12431),
            (3, 20000, 20431),
            (4, 30000, 34319),
        ]:
            np.testing.assert_array_equal(
                b.ids[b.panel == panel], np.arange(start, end + 1)
            )
        shape = b.ids[b.panel == 2]
        self.assertEqual(
            (len(shape), int(shape.min()), int(shape.max())), (5292, 140508, 262979)
        )
        for panel, folds in [
            (0, [(0, 5, 0)]),
            (1, [(1, 1504, 18), (2, 480, 6), (3, 448, 6)]),
            (2, [(1, 3240, 26), (2, 972, 9), (3, 1080, 10)]),
            (3, [(3, 432, 6)]),
            (4, [(3, 4320, 10)]),
        ]:
            for fold, count, ng in folds:
                sel = (b.panel == panel) & (b.fold == fold)
                self.assertEqual(sel.sum(), count)
                if ng:
                    self.assertEqual(len(set(b.group[sel])), ng)
        for panel, n in [(1, 4), (2, 18), (3, 2)]:
            sub = b.take(b.panel == panel)
            self.assertEqual(set(Counter(sub.parent).values()), {n})
            np.testing.assert_array_equal(sub.parent, np.repeat(sub.ids[::n], n))
        np.testing.assert_array_equal(
            b.parent[b.panel == 4], np.repeat(b.ids[(b.panel == 2) & (b.fold == 3)], 4)
        )
        for duplicate, base in [(1310, 1301), (1330, 1303), (1332, 1314), (2333, 1433)]:
            self.assertEqual(b.group[self.idx[108 * duplicate]], base)
        self.assertEqual(b.matrix[:5].tolist(), [77, 78, 76, 76, 76])
        np.testing.assert_array_equal(
            b.matrix[b.panel == 1], np.repeat(np.arange(76), 32)
        )
        self.assertEqual(b.ids[self.idx[141480]] - b.ids[self.idx[10408]], 131072)

    def test_hands(self):
        c = self.c
        for j in range(5):
            if j < 2:
                centers = [(11, 4, 2), (14, 4, 5), (16, 4, 2)]
                low = 166 if j == 0 else 161
                caps = []
            else:
                centers = [(11, 4, 3), (14, 4, 5), (15, 4, 3)] + [
                    [],
                    [(14, 3, 5)],
                    [(13, 2, 5)],
                ][j - 2]
                low = 165
                caps = [(117, 2)]
            np.testing.assert_array_equal(
                self.b.grid[j], drawing(centers, [(64, 5), (low, 2)], caps)
            )
        self.assertEqual(c.paths[2].tolist(), [351, 275, 421, 280, 552, 428, 433])
        self.assertEqual(
            c.caps[:5, 0].tolist(),
            [[7, 5, 5, 5, 2, 2, 2]] * 2 + [[7, 5, 5, 5, 3, 5, 3]] * 3,
        )
        self.assertEqual(
            c.caps[:5, 1].tolist(), [[7, x, 5, x, 0, 2, 0] for x in (0, 0, 0, 5, 3)]
        )
        self.assertEqual(c.bits[3, 1, 2, 11], 0)
        self.assertEqual(c.bits[3, 1, 3, 11], 1)

    def test_orientation_caps_and_marker_order(self):
        b, c = self.b, self.c
        i, j = self.idx[10140], self.idx[12381]
        first = drawing(
            [(12, 4, 5), (12, 5, 5), (14, 4, 3)], [(62, 5), (112, 2)], [(64, 2)]
        )
        np.testing.assert_array_equal(b.grid[i], first)
        rotated = np.zeros_like(first)
        for site in range(225):
            x, y = site % 25, site // 25
            if x <= 6:
                rotated[site] = first[site]
            elif 7 <= x <= 19:
                rotated[(8 - y) * 25 + 26 - x] = first[site]
        np.testing.assert_array_equal(b.grid[j], rotated)
        np.testing.assert_array_equal(c.caps[i], c.caps[j])
        self.assertEqual(c.bits[[i, j], 0, 4, 6].tolist(), [1, 0])
        self.assertEqual(c.sites[j].tolist(), [164, 114])
        k = self.idx[10195]
        self.assertEqual(c.effective[k, 62], 3)
        self.assertEqual(c.caps[k][c.bits[k, :, :, 0] > 0].max(), 1)
        self.assertEqual(len(set(b.group[(b.panel == 1) & (b.fold == 3)])), 6)
        self.assertEqual(
            set(b.group[(b.panel == 1) & (b.fold == 3)]), {3, 6, 14, 18, 25, 26}
        )
        self.assertEqual(
            set(b.group[(b.panel == 1) & (b.fold == 2)]), {4, 8, 13, 19, 23, 28}
        )

    def test_menu_from_bands_and_segment_distance(self):
        from scripts.advance.shape import END, HIT

        centers = [i for i in range(225) if 2 <= i // 25 <= 6 and 2 <= i % 25 <= 22]
        paths = [
            (i, j)
            for i, j in itertools.combinations_with_replacement(centers, 2)
            if (i // 25 == j // 25 and j - i <= 4)
            or (i % 25 == j % 25 and j - i <= 100)
        ]
        self.assertEqual(len(paths), 685)
        np.testing.assert_array_equal(END, paths)
        for k, path in enumerate(paths):
            for r in (1, 2):
                self.assertEqual(
                    set(np.flatnonzero(HIT[k, r - 1])), footprint(*path, r)
                )
        b, c = self.b, self.c
        for i in np.unique(c.sites, axis=0, return_index=True)[1]:
            sites = list(map(int, c.sites[i]))
            geom = menu(*sites)
            self.assertEqual(c.paths[i].tolist(), [paths.index(p) for p in geom])
            for r in (1, 2):
                fs = [footprint(*p, r) for p in geom]
                points = [*sites, 106, *[p[1] for p in geom]]
                for j, f in enumerate(fs):
                    row = [p in f for p in points] + [g <= f for g in fs]
                    self.assertEqual(c.bits[i, r - 1, j].tolist(), row)
                    self.assertEqual(c.caps[i, r - 1, j], min(b.grid[i, list(f), 1]))

    def test_reduction_and_denominators(self):
        from scripts.effective.drawings import effective

        b, c = self.b, self.c
        for name, tail in [
            ("bits", (2, 7, 17)),
            ("effective", (225,)),
            ("caps", (2, 7)),
            ("needs", (2,)),
            ("reduced", (225, 2)),
        ]:
            data = getattr(c, name)
            self.assertEqual(data.dtype, np.uint8)
            self.assertEqual(data.shape, (len(b.ids), *tail))
        np.testing.assert_array_equal(
            c.effective, np.stack(list(map(effective, b.grid)))
        )
        np.testing.assert_array_equal(
            c.reduced[:, :, 1], np.maximum(c.effective, b.grid[:, :, 0])
        )
        np.testing.assert_array_equal(c.reduced[:, :, 0], b.grid[:, :, 0])
        self.assertEqual((c.reduced[b.panel == 1] != b.grid[b.panel == 1]).sum(), 2171)
        impossible = (c.effective < b.grid[:, :, 0]).any(1)
        limited = ~(
            (c.bits[:, :, :, :2] > 0)
            & (c.caps[:, :, :, None] >= c.needs[:, None, None, :])
        ).any((1, 2)).all(1)
        for fold, counts in enumerate(
            [(432, 141, 18), (220, 96, 64), (136, 42, 42)], 1
        ):
            s = (b.panel == 1) & (b.fold == fold)
            self.assertEqual(
                (
                    (c.reduced[s] != b.grid[s]).any((1, 2)).sum(),
                    impossible[s].sum(),
                    (limited[s] & ~impossible[s]).sum(),
                ),
                counts,
            )
        self.assertTrue(limited[impossible].all())
        self.assertFalse(limited[b.panel != 1].any())
        for panel, counts in [(1, [1160, 464, 360]), (2, [270, 270, 270])]:
            folds = [
                {key(c, i) for i in np.flatnonzero((b.panel == panel) & (b.fold == f))}
                for f in (1, 2, 3)
            ]
            self.assertEqual(list(map(len, folds)), counts)
            self.assertEqual(len(set.union(*folds)), sum(counts) if panel == 1 else 270)

    def test_shapes_and_equivalence(self):
        b, c = self.b, self.c
        i = self.idx[140508]
        np.testing.assert_array_equal(
            b.grid[i],
            drawing(
                [(14, 4, 5), (15, 4, 2), (15, 3, 2), (11, 4, 2)],
                [(64, 5), (161, 1)],
                [(109, 1)],
            ),
        )
        u, v = self.idx[143964], self.idx[143976]
        self.assertEqual(key(c, u), key(c, v))
        self.assertEqual(
            c.features[[u, v]][:, [8, 11, 14]].tolist(), [[0, 0, 0], [3, 4, 5]]
        )
        eq = np.where(b.panel == 4)[0]
        base = np.searchsorted(b.ids, b.parent[eq])
        np.testing.assert_array_equal(c.reduced[eq], b.grid[base])
        np.testing.assert_array_equal(c.features[eq], c.features[base])
        first = self.idx[30000]
        self.assertEqual(
            b.grid[first : first + 4][:, [114, 89, 0, 200], 1].tolist(),
            [[6, 7, 0, 0], [7, 6, 0, 0], [5, 5, 1, 4], [5, 5, 4, 1]],
        )
        for i in np.flatnonzero(b.panel == 3)[::2]:
            self.assertEqual(key(c, i), key(c, i + 1))
            self.assertEqual(c.sites[i : i + 2].tolist(), [[64, 170], [70, 160]])
            np.testing.assert_array_equal(c.features[i, :48], c.features[i + 1, 48:96])
            np.testing.assert_array_equal(c.features[i, 48:96], c.features[i + 1, :48])
            np.testing.assert_array_equal(
                c.features[i, 96:], c.features[i + 1, 97:95:-1]
            )
            moved = b.grid[i].copy()
            for a, r in zip(
                moved.reshape(9, 25, 2), b.grid[i].reshape(9, 25, 2), strict=True
            ):
                a[7:] = 0
                a[13:23] = r[7:17]
                a[8:13] = r[18:23]
            np.testing.assert_array_equal(moved, b.grid[i + 1])

    def test_compile_is_independent_of_order_and_metadata(self):
        b, c = self.b, self.c
        rows = np.array([self.idx[k] for k in (141696, 9003, 10195, 9003, 20001)])
        subset = b.take(rows)
        np.testing.assert_array_equal(subset.grid, b.grid[rows])
        for pick in (rows, rows[:1], b.ids == 9001):
            sub = compile_grid(b.grid[pick].astype(int))
            ref = c.take(pick)
            for field in (
                "sites",
                "paths",
                "bits",
                "caps",
                "needs",
                "reduced",
                "effective",
                "wide_only",
                "features",
            ):
                np.testing.assert_array_equal(getattr(sub, field), getattr(ref, field))
        grid = b.grid[:1].astype(int)
        for bad in [grid[:0], grid[0], grid.astype(float), grid[:, :, :1]]:
            with self.assertRaises(ValueError):
                compile_grid(bad)
        for k, lo, hi in [
            (0, -1, 0),
            (1, 0, 256),
            (64, 5, 3),
            (15, 1, 2),
            (64, 2, 5),
            (64, 0, 5),
        ]:
            bad = grid.copy()
            bad[0, k] = lo, hi
            with self.assertRaises(ValueError):
                compile_grid(bad)
        for move in [0, 64, 164]:
            bad = grid.copy()
            bad[0, 166] = 0
            bad[0, move] = [2, 2]
            with self.assertRaises(ValueError):
                compile_grid(bad)

    def test_cli_and_import_boundary(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "generated"
            cmd = [sys.executable, "-m", "scripts.marks.grids", str(out)]
            subprocess.run(cmd, check=True)
            index = np.loadtxt(out / "index.tsv", skiprows=1, dtype=np.int64)
            for j, name in enumerate(
                ("ids", "panel", "fold", "group", "parent", "matrix")
            ):
                np.testing.assert_array_equal(index[:, j], getattr(self.b, name))
            cover = np.loadtxt(out / "coverage.tsv", skiprows=1, dtype=np.int64)
            self.assertEqual(
                cover[cover[:, 1] == 3].tolist(),
                [
                    [1, 3, 106, 67, 5, 196, 12, 0],
                    [2, 3, 1552, 679, 239, 1372, 398, 250],
                    [3, 3, 390, 264, 11, 1372, 60, 0],
                    [4, 3, 38, 36, 3, 1372, 48, 0],
                ],
            )
            unseen = np.loadtxt(out / "unseen.tsv", skiprows=1, dtype=np.int64)
            self.assertEqual(Counter(unseen[:, 4]), {14: 24, 50: 12, 51: 12})
            self.assertEqual(unseen[:, 5:].sum(axis=0).tolist(), [1536, 864])
            profiles = np.loadtxt(out / "stencils.tsv", skiprows=1, dtype=np.int64)
            self.assertEqual(
                profiles.tolist(),
                [
                    [1, 138, 108, 108, 1080],
                    [2, 1068, 618, 546, 966],
                    [3, 3168, 954, 1008, 0],
                    [4, 2970, 936, 1050, 168],
                    [5, 3240, 972, 1080, 0],
                ],
            )
            panels = np.loadtxt(out / "panels.tsv", skiprows=1, dtype=np.int64)
            self.assertEqual(
                panels[(panels[:, 0] == 1) & (panels[:, 1] == 3), -3:].tolist(),
                [[0, 388, 344]],
            )
            overlap = np.loadtxt(out / "overlap.tsv", skiprows=1, dtype=np.int64)
            shared = {tuple(row[:4]): row[4:].tolist() for row in overlap}
            self.assertEqual(shared[1, 3, 1, 3][:3], [8, 12, 8])
            self.assertEqual(shared[1, 1, 1, 3][:4], [5, 0, 5, 0])
            self.assertEqual(shared[3, 3, 3, 3][2], 24)
            for fold in (1, 2, 3):
                self.assertEqual(shared[2, fold, 3, 3][2], 0)
                self.assertEqual(shared[0, 0, 2, fold][4], 0)
            edges = np.loadtxt(out / "edges.tsv", skiprows=1, dtype=np.int64)
            for panel, total, same in ((1, 448, 88), (2, 2700, 36)):
                selected = edges[(edges[:, 0] == panel) & (edges[:, 1] == 3)]
                self.assertEqual(selected[:, 5:7].sum(0).tolist(), [total, same])
            self.assertNotEqual(
                subprocess.run(cmd, check=False, capture_output=True).returncode, 0
            )
        subprocess.run(
            [
                sys.executable,
                "-c",
                """import sys
from scripts.marks.grids import make, compile_grid
compile_grid(make().grid[:1])
for name in ('scripts.advance.footprints','scripts.advance.questions','scripts.effective.drawings'):
    if name in sys.modules:
        raise RuntimeError(name)
""",
            ],
            check=True,
        )


if __name__ == "__main__":
    unittest.main()
