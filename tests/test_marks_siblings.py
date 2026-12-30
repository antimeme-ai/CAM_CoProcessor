"""One common opening, one whole plan and one shared price can cost different amounts."""

import csv
import os
import tempfile
import unittest
from collections import Counter
from itertools import combinations
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.advance.data import CHARGE, MASKS, Bank, Fold, Goals, prices
from scripts.advance.decisions import First, Pairs
from scripts.marks.grids import make
from scripts.marks.siblings import _emit, bounds, edges, report
from scripts.marks.value import ACTIVE, fit_rows
from tests.marks_examples import patches


def read(folder, stem):
    with (folder / f"{stem}.tsv").open() as f:
        return [
            {k: float(v) for k, v in row.items()}
            for row in csv.DictReader(f, delimiter="\t")
        ]


class Drawings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = make()
        cls.panels = [b.take((b.fold == 3) & (b.panel == p)) for p in (1, 2)]

    def test_only_one_changed_coordinate(self):
        for batch, shape, n, totals in zip(
            self.panels,
            [(2, 2), (3, 2, 3)],
            [112, 60],
            [[224, 224], [1080, 540, 1080]],
            strict=True,
        ):
            e = edges(batch)
            self.assertEqual(len(e.parents), n)
            self.assertEqual(len(e.x), sum(totals))
            self.assertEqual(np.bincount(e.axis)[1:].tolist(), totals)
            dims = np.prod(shape)
            expected = set()
            for start in range(0, len(batch.ids), dims):
                for i, j in combinations(range(dims), 2):
                    a, z = (np.unravel_index(i, shape), np.unravel_index(j, shape))
                    change = np.flatnonzero(np.array(a) != z)
                    if len(change) == 1:
                        k = int(change[0])
                        expected.add((start + i, start + j, k + 1, a[k], z[k]))
            self.assertEqual(set(zip(e.x, e.y, e.axis, e.lo, e.hi)), expected)
            same(batch.parent[e.x], batch.parent[e.y])
            self.assertEqual(Counter(e.axis[e.equal]), {2: 88} if n == 112 else {1: 36})
        s = self.panels[1]
        e = edges(s)
        k = (s.ids[e.x] == 143964) & (s.ids[e.y] == 143976)
        same(e.equal[k], [True])

    def test_fail_incomplete_mixed_and_repeated(self):
        b = self.panels[0]
        for bad in (b.take(slice(1, None)), b.take([0, 2, 1, 3]), b.take([0, 1, 1, 3])):
            with self.assertRaises(ValueError):
                edges(bad)
        bad = b.take(np.arange(4))
        bad.group[1] += 1
        with self.assertRaises(ValueError):
            edges(bad)
        bad = b.take(np.arange(4))
        bad.parent[1] += 1
        with self.assertRaises(ValueError):
            edges(bad)
        bad = b.take(np.arange(4))
        bad.fold[2] = 1
        with self.assertRaises(ValueError):
            edges(bad)


def toy():
    # Three first jobs. Two can select among three rows. Only the second
    # requires different first commands for those rows. The third cannot switch.
    h = np.array(
        [
            [0, 1, 1],
            [1, 0, 1],
            [0, 0, 1],
            [0, 0, 0],
            [0, 2, 2],
            [2, 0, 2],
            [2, 0, 2],
            [0, 2, 2],
            [0, 1, 1],
            [0, 0, 1],
            [0, 1, 0],
            [0, 0, 0],
            [0, 0, 1],
            [1, 0, 0],
            [0, 1, 0],
            [0, 0, 0],
        ],
        np.int64,
    )
    r = np.array([[1, 1, 1], [1, 1, 1], [1, -1, -1]], np.int64)
    ids = np.arange(501, 517)
    a = np.zeros((7, 14), np.int64)
    a[:, 0] = [1, 1, 1, 2, 2, 2, 3]
    a[:, 3] = [10, 10, 10, 10, 11, 12, 10]
    a[:, 4] = [0, 1, 2, 0, 0, 0, 0]
    a[:, 8] = 1

    def optimal(cost):
        return np.where(r[:, None, :] < 0, -100, r[:, None, :] - cost).max(axis=2)

    first = SimpleNamespace(
        ids=np.arange(1, 4),
        menu=SimpleNamespace(a=a, r=r, values=optimal),
        part=np.arange(7) % 3,
        openings=lambda i: [r[:1], np.eye(3, dtype=int) * 2 - 1, r[2:]][i],
    )
    second = SimpleNamespace(ids=ids, k=np.full(len(h), 2), loss=h, h=h)
    pairs = Pairs(first, second)
    choices = np.array([[0, 1, 2, 0, 1, 2, 1], [3, 4, 5, 3, 4, 5, 4], [6] * 7])
    # Compute independently without Pairs.value.
    j = np.column_stack([9 - 2 * h[:, col] - h[:, 0] for col in [0, 1, 2, 0, 1, 2, 1]])
    batch = SimpleNamespace(
        ids=ids,
        panel=np.ones(16, int),
        fold=np.full(16, 3),
        parent=np.repeat(ids[::4], 4),
        group=np.repeat([1, 1, 1, 2], 4),
        grid=np.tile(patches()[0][:4], (4, 1, 1)),
    )
    sent = np.array([0, 7, 7, 0, 0, 0, 0, 0, 0, 7, 2, 6, 0, 7, 0, 0])
    return batch, pairs, choices, j, sent


class Toy(unittest.TestCase):
    def test_inflated_unrestricted_score(self):
        batch, pairs, chosen, j, _ = toy()
        e = edges(batch)
        pairs.exact[0, 0] += 1
        with self.assertRaisesRegex(ValueError, "unrestricted"):
            bounds(pairs, chosen, j, e.x, e.y)

    def test_rates_and_family_intersection(self):
        b, p, chosen, j, sent = toy()
        e = edges(b)
        limits = bounds(p, chosen, j, e.x, e.y)
        self.assertEqual(Counter(limits.tree.ravel()), {0: 38, 1: 2, 2: 8})
        self.assertEqual(Counter(limits.opening.ravel()), {0: 43, 1: 1, 2: 4})
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "toy"
            labels = np.array([41, 30])
            issued = np.stack([sent, np.full_like(sent, 7)])
            _emit(e, limits, labels, issued, root)
            summary = {(r["method"], r["group"]): r for r in read(root, "summary")}
            row = summary[41, 0]
            self.assertEqual(len(summary), 6)
            self.assertEqual(
                [
                    row[k]
                    for k in (
                        "edges",
                        "cases",
                        "both",
                        "tree",
                        "tree_hits",
                        "opening",
                        "opening_hits",
                    )
                ],
                [16, 48, 40, 10, 2, 5, 1],
            )
            # Both rates are 1/2 over eligible families, not the pooled 1/5.
            for field in ("tree", "opening"):
                self.assertEqual(row[field + "_rate"], 0.5)
                self.assertEqual(row[field + "_families"], 2)
                self.assertEqual(summary[41, 2][field + "_rate"], -1)
                self.assertEqual(summary[41, 2][field + "_families"], 0)
                self.assertEqual(summary[30, 0][field + "_rate"], 0)
            self.assertEqual(
                [
                    row[k]
                    for k in (
                        "code",
                        "code_hits",
                        "over_common",
                        "swap",
                        "weak",
                        "weak_hits",
                    )
                ],
                [5, 1, 2, 18, 1, 1],
            )
            self.assertEqual(summary[30, 0]["weak_hits"], 0)
            self.assertEqual(summary[30, 0]["changed"], 0)
            self.assertEqual(row["opening_changes"], row["later_changes"])
            self.assertEqual(row["tree_changes"], 2 * row["opening_changes"])
            family = {
                v["parent"]: v for v in read(root, "families") if v["method"] == 41
            }
            # Every pair in family 513 admits a common code. All four do not.
            self.assertEqual(family[513]["code"], 0)
            self.assertEqual(family[513]["weak"], 0)
            self.assertEqual(family[513]["best"] - family[513]["common"], 2)
            self.assertEqual(family[509]["weak"], 1)
            self.assertEqual(family[509]["weak_hits"], 1)
            self.assertEqual(family[509]["swap"], 6)
            self.assertEqual(family[509]["over_common"], 0)
            self.assertEqual(len(read(root, "edges")), 16)
            for k in (
                "edges",
                "cases",
                "tree_hits",
                "opening_hits",
                "both",
                "over_common",
                "swap",
            ):
                self.assertEqual(
                    sum(r[k] for r in read(root, "edits") if r["method"] == 41), row[k]
                )
            with self.assertRaises(FileExistsError):
                _emit(e, limits, labels, issued, root)

    def test_reject_unregistered_inputs(self):
        b, p, chosen, j, sent = toy()
        e = edges(b)
        for choice, totals in [
            (chosen[::-1], j),
            (chosen, j[:, ::-1]),
            (chosen[:, :6], j),
        ]:
            with self.assertRaises(ValueError):
                bounds(p, choice, totals, e.x, e.y)
        limits = bounds(p, chosen, j, e.x, e.y)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "bad"
            for labels, codes in [
                ([1], sent.astype(float)[None]),
                ([0], sent[None]),
                ([1], np.full((1, 16), 3)),
                ([1], np.full((1, 16), 8)),
                ([1], sent[None, :15]),
                ([1, 1], np.stack([sent, sent])),
            ]:
                with self.assertRaises(ValueError):
                    _emit(e, limits, np.array(labels), codes, out)
                self.assertFalse(out.exists())
            with self.assertRaises(ValueError):
                report(b, p, chosen, j, np.array([1]), sent[None], out)
            self.assertFalse(out.exists())


@unittest.skipUnless(os.environ.get("CAM_ADVANCE"), "requires prior Advance A trials")
class Published(unittest.TestCase):
    def test_base_plus(self):
        root = Path(os.environ["CAM_ADVANCE"])
        first = First(Bank(root, Goals(root), Fold.COMPARE))
        self.assertEqual(len(first.ids), 576)
        d = np.zeros((2, 21), int)
        d[:, np.isin(MASKS, [1, 2, 4, 8, 16, 32, 64, 128, 96, 192])] = 1
        d[:, np.isin(MASKS, [6, 12])] = 2
        d[1, d[0] == 0] = 1
        k, h = prices(d)
        p = Pairs(
            first,
            SimpleNamespace(ids=np.array([9003, 9004]), k=k, loss=h, h=h @ CHARGE.T),
        )
        chosen = first.choose(fit_rows())[:, ACTIVE]
        j = np.array(
            [
                [5076, 5015, 4906, 2378, 3386, 5076, 4913],
                [5363, 5276, 5450, 4273, 4595, 5402, 5365],
            ]
        )
        bound = bounds(p, chosen, j, np.array([0]), np.array([1]))
        self.assertEqual(Counter(bound.tree.ravel()), {0: 528, 1: 46, 2: 2})
        self.assertEqual(Counter(bound.opening.ravel()), {0: 528, 1: 47, 2: 1})
        same(bound.code, [48])
        same(bound.common, [10478])
        same(bound.exact, [10574])
        same(bound.tree > 0, bound.opening > 0)
        i = int(np.flatnonzero(first.ids == 4699)[0])
        self.assertEqual((bound.tree[i, 0], bound.opening[i, 0]), (2, 1))


if __name__ == "__main__":
    unittest.main()
