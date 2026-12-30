import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.marks.calibration import load
from scripts.marks.grids import make
from scripts.marks.material import Marks, Samples, build, prepare
from scripts.marks.value import BASE
from tests.marks_examples import paid, patches


class Material(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not Path("target/release/cam-marks").exists():
            raise unittest.SkipTest("cargo build --release --bin cam-marks")
        cls.archive = load(BASE / "marks/calibration")
        cls.hands = make().take(slice(0, 5))

    def test_build_only_from_measurements(self):
        same(self.archive, paid())
        b = self.hands
        data, marks, _ = build(b, self.archive, threads=1)
        same(b.grid, patches()[0])
        same(marks.bits[data.index], patches()[3])
        self.assertEqual(len(marks.bits), 3)
        same(data.full.sum(axis=1), [21, 12, 14, 23, 14])
        same(data.restricted, data.full)
        self.assertEqual(data.x.shape, (5, 254))
        same(data.x[:, 238:252] * 16, patches()[4].reshape(5, 14))
        alternate = self.archive.copy()
        alternate[6, 2, 7] = 5
        after, changed, _ = build(b, alternate, threads=2)
        same(after.full.sum(axis=1)[3], 24)
        self.assertFalse(np.array_equal(after.direct(True, 1), data.direct(True, 1)))
        self.assertFalse(np.array_equal(after.direct(True, 2), data.direct(True, 2)))
        self.assertFalse(np.array_equal(marks.u, changed.u))
        same(after.direct(True, 3), after.direct(True, 2))
        same(after.x, data.x)
        self.assertEqual(data.direct(False, 2).dtype, np.float32)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            data.save(root / "fit.npz")
            marks.save(root / "marks.npz")
            model = Samples.load(root / "fit.npz")
            response = Marks.load(root / "marks.npz")
            same(model.direct(False, 3), data.direct(False, 3))
            same(model.weights, data.weights)
            same(model.caps, data.caps)
            same(model.bits, marks.bits)
            same(response.u, marks.u)
            same(response.t, marks.t)
            with self.assertRaises((ValueError, TypeError)):
                Marks.load(root / "fit.npz")
            with self.assertRaises(FileExistsError):
                prepare(root, threads=1)

    def test_no_cache_broadcast_or_invalid_depth(self):
        from dataclasses import replace
        from types import SimpleNamespace
        from unittest.mock import patch

        sample, _, _ = build(self.hands, self.archive, 1)
        x = sample.x.copy()
        x[0, -2:] = 0
        for changes in (
            {"x": x},
            {"bits": np.concatenate([sample.bits, sample.bits[-1:]])},
            {"geometry": -np.ones_like(sample.geometry)},
        ):
            with self.subTest(field=next(iter(changes))), self.assertRaises(ValueError):
                replace(sample, **changes)
        with (
            patch(
                "scripts.marks.material.full",
                return_value=SimpleNamespace(
                    count=sample.full.astype(np.uint16) + 256, effort=np.zeros((5, 4))
                ),
            ),
            self.assertRaises(ValueError),
        ):
            build(self.hands, self.archive, 1)

    def test_no_physics_import(self):
        subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import sys; from scripts.marks.material import build; "
                    "assert 'scripts.advance.footprints' not in sys.modules and "
                    "'scripts.advance.prices' not in sys.modules and "
                    "'scripts.marks.observer' not in sys.modules and 'torch' not in sys.modules"
                ),
            ],
            check=True,
        )
