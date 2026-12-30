"""Assessment integration on original hand drawings and invented repeated work."""

import os
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.advance.data import table
from scripts.marks.calibration import load
from scripts.marks.evaluate import (
    check_bank,
    check_trials,
    contacts,
    equivalent,
    observe,
)
from scripts.marks.forecast import Questions, reference, references
from scripts.marks.grids import make
from scripts.marks.material import build
from scripts.marks.records import Group
from scripts.marks.value import BASE


@unittest.skipUnless(
    Path(os.getenv("CAM_MARKS", "target/release/cam-marks")).exists()
    and (
        Path(os.getenv("CARGO_TARGET_DIR", "target")) / "release/cam-advance"
    ).exists(),
    "build cam-marks and cam-advance",
)
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.b = make().take(slice(0, 5))
        cls.q = Questions(cls.b.grid)
        fit, marks, _ = build(cls.b, load(BASE / "marks/calibration"), 2)
        ref = references(fit, marks)
        answers = tuple(reference(i, cls.q, ref, 1) for i in [11, 12, 13, 14])
        cls.g = Group(np.arange(11, 15), np.stack([a.codes for a in answers]), answers)
        cls.disk = cls.root / "physical"
        observe(cls.b, cls.disk, threads=2)

    def test_solver_and_binding(self):
        bank = check_bank(self.b, self.disk)
        same(bank.d.sum(axis=1), [21, 12, 14, 23, 14])
        check_trials(self.b, bank, self.g)
        bad = replace(self.g.answer(13), counts=self.g.answer(13).counts.copy())
        bad.counts[0, 0] = 0
        with self.assertRaises(ValueError):
            check_trials(
                self.b,
                bank,
                Group(
                    self.g.labels,
                    self.g.codes,
                    (*self.g.answers[:2], bad, self.g.answer(14)),
                ),
            )
        with self.assertRaises(FileExistsError):
            observe(self.b, self.disk, threads=1)

    def test_artifact_substitution(self):
        import shutil

        copy_to = self.root / "other"
        shutil.copytree(self.disk, copy_to)
        path = copy_to / "compare/tracks.tsv"
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaises(ValueError):
            check_bank(self.b, copy_to)
        with self.assertRaises(ValueError):
            check_bank(self.b.take([1, 0, 2, 3, 4]), self.disk)

    def test_eligibility_counts(self):
        for workers in [1, 2]:
            out = self.root / f"audit{workers}"
            out.mkdir()
            contacts(self.b, self.q, self.g.answer(11), out, workers)
            counts = table(out / "admissions.tsv", 16)
            same(counts[:, 0], self.b.ids)
            same(counts[:, 7], [11072, 11072, 13156, 16372, 14896])
            self.assertEqual(counts[:, 6].sum(), 281281)
            self.assertEqual(counts[:, 13].sum(), 237118)
        self.assertEqual(
            (self.root / "audit1/admissions.tsv").read_bytes(),
            (self.root / "audit2/admissions.tsv").read_bytes(),
        )

    def test_parent_cannot_cross_groups(self):
        from types import SimpleNamespace

        from scripts.marks.evaluate import _edits

        b = self.b.take([3, 3, 0, 0])
        b.ids[:] = np.arange(20000, 20004)
        b.parent[:] = b.ids[::2].repeat(2)
        b.group[:] = [0, 1, 1, 0]
        b.panel[:] = 3
        data = SimpleNamespace(batch=b, inputs=Questions(b.grid).x)
        with self.assertRaisesRegex(ValueError, "split detached"):
            _edits(data, np.array([1]), np.zeros((1, 4), int), self.root / "test")

    def test_physical_equivalence(self):
        b = self.b.take([2, 2])
        b.ids[:] = [9003, 30001]
        b.parent[:] = 9003
        b.panel[:] = [2, 4]
        b.grid[1, 0, 1] = 1
        disk = self.root / "edited"
        observe(b, disk, threads=2)
        bank = check_bank(b, disk)
        good = np.ones((3, 2), np.int64)
        equivalent(b, bank, good, np.full((2, 7), 11))
        with self.assertRaises(ValueError):
            equivalent(b, bank, np.array([[1, 2]]), np.full((2, 7), 11))
        with self.assertRaises(ValueError):
            equivalent(b, bank, good, np.arange(14).reshape(2, 7))
        bank.bt[1, 0, 9] += 1
        with self.assertRaises(ValueError):
            equivalent(b, bank, good, np.full((2, 7), 11))
