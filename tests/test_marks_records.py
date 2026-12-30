"""Score earlier hand work using physical records, including altered submissions."""

import contextlib
import io
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.advance.data import Bank, Fold, Goals
from scripts.advance.decisions import First, Pairs, Second
from scripts.marks.calibration import load
from scripts.marks.forecast import Questions, publish, references
from scripts.marks.grids import make
from scripts.marks.material import build
from scripts.marks.observer import solve
from scripts.marks.records import HandOff, archive_group, check_answers, measured
from scripts.marks.value import ACTIVE, BASE, fit_rows


class Hand(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not Path(os.getenv("CAM_MARKS", "target/release/cam-marks")).exists():
            raise unittest.SkipTest("cargo build --release --bin cam-marks")
        cls.b = make().take(slice(0, 5))
        cls.q = Questions(cls.b.grid)
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.folder = cls.root / "references"
        fit, marks, _ = build(cls.b, load(BASE / "marks/calibration"), 2)
        with contextlib.redirect_stdout(io.StringIO()):
            publish(cls.b, cls.folder, 1, ref=references(fit, marks))
        cls.marks = marks

    def test_pairing(self):
        group = archive_group(self.folder, self.b, self.q, np.arange(1, 15), threads=1)
        same(group.labels, np.arange(1, 15))
        same(group.codes[10], [6, 6, 0, 2, 0])
        same(group.answer(11).counts.sum(axis=1), [21, 12, 14, 23, 14])
        self.assertEqual(group.answer(5).scale, 0)
        with self.assertRaises(ValueError):
            group.answer(15)
        with self.assertRaises(ValueError):
            archive_group(self.folder, self.b, self.q, np.arange(1, 14), threads=1)

    def test_changed_drawing_same_matrix(self):
        from dataclasses import replace

        altered = replace(self.b, grid=self.b.grid.copy())
        altered.grid[3, 0, 1] = 1
        with self.assertRaises(ValueError):
            archive_group(
                self.folder,
                altered,
                Questions(altered.grid),
                np.arange(1, 15),
                threads=1,
            )

    def test_stale_mark_and_counts(self):
        from dataclasses import replace

        group = archive_group(self.folder, self.b, self.q, np.arange(1, 15), threads=1)
        a = group.answer(11)
        for bad in [
            replace(a, u=np.zeros_like(a.u)),
            replace(a, t=a.t[:1], u=a.u[:1]),
            replace(a, counts=a.counts[::-1]),
        ]:
            with self.assertRaises(ValueError):
                check_answers(11, bad, self.q, 1)
        with TemporaryDirectory() as td:
            import shutil

            copy = Path(td) / "test"
            shutil.copytree(self.folder, copy)
            path = copy / "answers/11.npz"
            path.write_bytes(path.read_bytes() + b"1")
            with self.assertRaisesRegex(ValueError, "digest"):
                archive_group(copy, self.b, self.q, np.arange(1, 15), threads=1)


@unittest.skipUnless(os.environ.get("CAM_ADVANCE"), "needs the Advance A bank")
class Work(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = make().take(slice(0, 5))
        root = Path(os.environ["CAM_ADVANCE"])
        cls.a = Bank(root, Goals(root), Fold.COMPARE)
        cls.first = First(cls.a)
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        solve(cls.b.ids, cls.b.grid, cls.root / "compare", threads=2)
        cls.bank = measured(cls.root, cls.b.ids)
        cls.choices = cls.first.choose(fit_rows())[:, ACTIVE]

    def test_each_body_once(self):
        p = Pairs(self.first, Second(self.bank))
        earned = HandOff(self.a, self.bank)
        j = []
        for c in self.choices.T:
            v = p.physical(c[:, None])
            expected = np.column_stack(
                (
                    v.current.sum(axis=0),
                    v.later.sum(axis=0),
                    v.both.sum(axis=0),
                    v.known.sum(axis=0),
                )
            )
            totals = earned.count(c)
            same(totals, expected)
            j.append(totals[:, 0] + totals[:, 6])
        same(
            np.stack(j, axis=1)[2:4],
            [
                [5076, 5015, 4906, 2378, 3386, 5076, 4913],
                [5363, 5276, 5450, 4273, 4595, 5402, 5365],
            ],
        )
        same(p.exact[:, 2:4].sum(), 10574)

    def test_replay_rejects_consistently_altered_ledger(self):
        from copy import copy

        from scripts.marks.records import inspect

        inspect(self.bank, self.b.ids, self.b.grid)
        # One singleton B trial. The actual reply is five on a cap-seven cut.
        for field in [9, 16]:
            other = copy(self.bank)
            other.bt = self.bank.bt.copy()
            other.b = self.bank.b.copy()
            other.bt[0, 0, field] += 1 if field == 16 else 11
            if field == 16:
                other.b[0, 0, -2] += 1
            HandOff(self.a, other)
            with self.assertRaisesRegex(ValueError, "sensor|optional"):
                inspect(other, self.b.ids, self.b.grid)
        altered = self.b.grid.copy()
        altered[0, :, 1] = altered[0, :, 0]
        with self.assertRaises(ValueError):
            inspect(self.bank, self.b.ids, altered)

    def test_replay_original_first_tracks(self):
        from scripts.marks.records import inspect

        g = Goals(os.environ["CAM_ADVANCE"])
        ids = self.a.menu.ids
        inspect(self.a, ids, g.bands(ids), first=True)

    def test_tampering(self):
        from copy import copy

        b = copy(self.bank)
        b.bt = self.bank.bt.copy()
        b.bt[3, 6, 3] = 8 if b.bt[3, 6, 3] != 8 else 7
        with self.assertRaises(ValueError):
            HandOff(self.a, b)
        a = copy(self.a)
        a.at = self.a.at.copy()
        a.at[self.choices[0, 0], 0, 11] = 0
        with self.assertRaises(ValueError):
            HandOff(a, self.bank).count(self.choices[:, 0])
        with self.assertRaises(ValueError):
            HandOff(self.a, self.bank).count(self.choices[::-1, 0])
        with self.assertRaises(ValueError):
            measured(self.root, self.b.ids[::-1])
