"""A single portable refit and one drawing without the evaluation bank."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.marks import one
from scripts.marks.contact import calibrated
from scripts.marks.forecast import Questions
from scripts.marks.material import Marks
from scripts.marks.train import Deployment
from tests.marks_examples import paid, patches

try:
    from scripts.marks import neural
except ModuleNotFoundError as e:
    if e.name != "torch":
        raise
    neural = None


class Single(unittest.TestCase):
    def test_numeric_input(self):
        row = patches()[0][2]
        with TemporaryDirectory() as d:
            path = Path(d) / "job"
            np.savetxt(path, row, fmt="%d")
            q = one.read(path)
            same(q.c.sites, [[64, 165]])
            same(q.c.needs, [[5, 2]])
            same(q.x, Questions(row[None]).x)
            original = path.read_text()
            for bad in ["0 256", "-1 16", "1.25 14", "2 1", "1e0 4", "0 0 0"]:
                path.write_text(bad + original[3:])
                with self.assertRaises(ValueError):
                    one.read(path)
            for bad in [original[:-5], original + "0 0\n", "0 1\n" * 225]:
                path.write_text(bad)
                with self.assertRaises(ValueError):
                    one.read(path)
        with self.assertRaises(ValueError):
            one.drawing(8001)

    @unittest.skipUnless(
        Path(os.getenv("CAM_MARKS", "target/release/cam-marks")).exists(),
        "build cam-marks",
    )
    def test_named_answers_and_contact_pair(self):
        for i, (grid, total, code) in enumerate(
            zip(patches()[0], [21, 12, 14, 23, 14], [6, 6, 0, 2, 0], strict=True)
        ):
            q = one.drawing(9001 + i)
            same(q.x, Questions(grid[None]).x)
            answer = one.measured(q)
            self.assertEqual(answer.counts.sum(), total)
            same(answer.codes, [code])
            if i == 2:
                p = one.proposed(answer.t, answer.u, 37, 82)
                # (one-based registration, marks at high and low, first reading,
                # old minimum and old endpoint at the upcoming path, four final fields)
                same(p[0], [1, 0, 0, 5, 0, 5, 0, 0, 2, 5])
                same(p[4], [5, 5, 0, 5, 0, 5, 5, 2, 2, 5])
                for a, b in [(0, 82), (37, 113), (113, 0)]:
                    with self.assertRaises(ValueError):
                        one.proposed(answer.t, answer.u, a, b)

    def test_standalone_material(self):
        from hashlib import sha256

        marks = one.targets()
        self.assertEqual(marks.t.size, 44800 * 17)
        self.assertEqual(marks.u.size, 5017600 * 4)
        self.assertEqual(
            sha256(
                marks.bits.tobytes() + marks.t.tobytes() + marks.u.tobytes()
            ).hexdigest(),
            "ae37bea0665081ebeb0a2c9ba2e33be353f3d20c5cce8e852484820e1b9c4fce",
        )

    @unittest.skipUnless(neural, "optional Torch")
    def test_registered_failure_policy(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from types import SimpleNamespace
        from unittest.mock import patch

        q = Questions(patches()[0][2:3])
        with TemporaryDirectory() as d:
            path = Path(d) / "611.npz"
            dep = Deployment(6, 6, 11, 1, 1, 0, 6, path)
            model = neural.Direct(neural.Head.REGRESSION, 11)
            with neural.torch.no_grad():
                for p in model.parameters():
                    p.fill_(1e30)
            neural.save(path, model)
            args = SimpleNamespace(calibrated=False, weights=None, method=611)
            report = StringIO()
            with patch.object(one, "_pick", return_value=dep):
                with redirect_stdout(report):
                    one._show(args, q)
                self.assertIn("failure", report.getvalue())
                self.assertIn("message to planner 110", report.getvalue())
                args.weights = path
                with self.assertRaises(FloatingPointError):
                    one._show(args, q)
                args.weights = None
                path.write_bytes(b"bad")
                with self.assertRaises(ValueError):
                    one._show(args, q)

    @unittest.skipUnless(neural, "optional Torch")
    def test_one_run(self):
        q = Questions(patches()[0][2:3])
        material = Marks(q.bits, *calibrated(q.bits, paid()))
        with TemporaryDirectory() as d:
            root = Path(d)
            for arm, source, n in [(1, 1, 1), (12, 4, 2)]:
                dep = Deployment(arm, source, 11, 2, n, 0, 0, root / "unused")
                output = root / str(arm)
                path, stats = one.refit(
                    material, dep, output, "cpu", False, encoder_steps=1
                )
                self.assertEqual([x.steps for x in stats], [1, 1] if arm == 1 else [2])
                model = neural.load(path)
                self.assertEqual(model.arm, source)
                self.assertIsNotNone(neural.predict(model, q.bits))
                self.assertEqual(model.encoder is None, arm == 12)
                if arm == 1:
                    encoder, _ = neural.fit_encoder(
                        q.bits, material.t, material.u, 11, steps=1
                    )
                    separate, _ = neural.fit_dynamics(
                        1, q.bits, material.t, material.u, 11, 0.001, encoder, steps=1
                    )
                    for k, v in model.state_dict().items():
                        same(separate.state_dict()[k].numpy(), v.numpy())
                with self.assertRaises(FileExistsError):
                    one.refit(material, dep, output, "cpu", False, encoder_steps=1)
            for arm, src, failed in [(5, 5, 0), (1, 1, 1), (13, 8, 0)]:
                with self.assertRaises(ValueError):
                    one.refit(
                        material,
                        Deployment(arm, src, 11, 1, 1, failed, 0, root / "unused"),
                        root / "bad",
                        "cpu",
                        False,
                        encoder_steps=1,
                    )
                self.assertFalse((root / "bad").exists())
