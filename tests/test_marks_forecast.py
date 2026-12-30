"""Independent deployment checks using only documented development drawings."""

import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from numpy.testing import assert_array_equal as same

from scripts.marks.calibration import load
from scripts.marks.forecast import (
    Answer,
    Questions,
    from_weights,
    issued,
    learned,
    reference,
    references,
)
from scripts.marks.grids import make
from scripts.marks.material import build
from scripts.marks.train import Deployment
from scripts.marks.value import ACTIVE, BASE

try:
    from scripts.marks import neural
except ModuleNotFoundError as e:
    if e.name != "torch":
        raise
    neural = None


class ReleasedAnswers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not Path(os.getenv("CAM_MARKS", "target/release/cam-marks")).exists():
            raise unittest.SkipTest("cargo build --release --bin cam-marks")
        cls.b = make().take(slice(0, 5))
        cls.q = Questions(cls.b.grid)
        cls.fit, cls.marks, _ = build(cls.b, load(BASE / "marks/calibration"), 1)

    def test_exact_rivals_and_repeated_order(self):
        ref = references(self.fit, self.marks)
        self.assertEqual(len(self.q.bits), 3)
        same(self.q.bits[self.q.index], self.marks.bits[self.fit.index])
        repeated = Questions(self.b.grid[[3, 0, 2, 2, 0]])
        for i in range(1, 15):
            a = reference(i, self.q, ref, 1)
            b = reference(i, repeated, ref, 2)
            same(b.codes, a.codes[[3, 0, 2, 2, 0]])
            if i >= 7:
                self.assertEqual(a.scale, 1)
                same(b.counts, a.counts[[3, 0, 2, 2, 0]])
                if i == 8:
                    same(a.counts.sum(axis=1), [15, 6, 6, 6, 6])
                elif i == 9:
                    same(a.counts.sum(axis=1), [12, 12, 14, 14, 14])
                else:
                    same(a.counts.sum(axis=1), [21, 12, 14, 23, 14])
                    same(a.codes, [6, 6, 0, 2, 0])
            self.assertTrue(np.isin(a.codes, ACTIVE).all())

    def test_exact_lookup_cannot_use_nonzero_neighbor(self):
        from dataclasses import replace

        altered = replace(
            self.fit, geometry=self.fit.geometry.copy(), x=self.fit.x.copy()
        )
        altered.geometry[:, :98] += 1
        altered.x[:, 238:252] = 0
        ref = references(altered, self.marks)
        fixed = reference(1, self.q, ref, 1)
        for i in [2, 3]:
            chosen = reference(i, self.q, ref, 1)
            same(chosen.codes, fixed.codes)
            self.assertTrue((chosen.near.distance > 0).all())

    def test_untouched_corners(self):
        edits = self.b.grid[[2, 2]].copy()
        edits[:, [0, 200], 1] = [[1, 4], [4, 1]]
        q = Questions(edits)
        ref = references(self.fit, self.marks)
        same(q.c.reduced[0], q.c.reduced[1])
        for i in range(1, 15):
            z = reference(i, q, ref, 1)
            self.assertEqual(z.codes[0], z.codes[1])

    @unittest.skipUnless(neural is not None, "optional Torch")
    def test_one_geometry_with_more_than_one_permission(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            q = Questions(self.b.grid[[2, 3, 4, 2]])
            for arm, model in [
                (1, neural.Dynamics(1, neural.Encoder(11), 11)),
                (5, neural.Direct(1, 11)),
                (10, neural.Direct(3, 11)),
            ]:
                entry = Deployment(arm, arm, 11, 1, 1, 0, 2, root / f"{arm}.npz")
                neural.save(entry.path, model)
                answer = from_weights(entry, q, 1)
                again = learned(model, Questions(self.b.grid[2:3]), 1)
                same(answer.codes[[0, 3]], np.repeat(again.codes, 2))
                answer.save(root / "result.npz")
                replay = Answer.read(root / "result.npz")
                same(replay.codes, answer.codes)
                if arm in (1, 5):
                    same(replay.counts, answer.counts)
                    self.assertEqual(answer.scale, 1 if arm == 1 else 1024)
                if arm == 1:
                    self.assertEqual(replay.t.shape, (1, 8, 112, 17))
                    same(replay.u, answer.u)
                    same(replay.t, answer.t)
                if arm == 10:
                    self.assertEqual(answer.scale, 0)
                    same(answer.codes, ACTIVE[answer.scores.argmax(axis=1)])
                (root / "result.npz").unlink()
            # Mislabeled heads must not silently become another comparator.
            with self.assertRaises(ValueError):
                from_weights(Deployment(1, 1, 11, 1, 1, 0, 2, root / "5.npz"), q, 1)
            deferred = Deployment(1, 1, 11, 1, 1, 1, 6, root / "absent.npz")
            same(from_weights(deferred, q, 1).codes, [6] * 4)

    def test_corrupt_rows(self):
        with TemporaryDirectory() as td:
            path = Path(td) / "codes.tsv"
            for bad in ([2, 3], [6, 8]):
                path.write_text(f"id\t111\n1\t{bad[0]}\n2\t{bad[1]}\n")
                with self.assertRaises(ValueError):
                    issued(path, np.array([1, 2]))
            path.write_text("id\t111\n1\t4\n2\t6\n")
            labels, choices = issued(path, np.array([1, 2]))
            same(labels, [111])
            same(choices, [[4, 6]])
            with self.assertRaises(ValueError):
                issued(path, np.array([2, 1]))

    def test_reference_release(self):
        from scripts.marks.forecast import publish

        ref = references(self.fit, self.marks)
        with TemporaryDirectory() as td:
            out = Path(td) / "test"
            publish(self.b, out, 2, ref=ref)
            labels, codes = issued(out / "codes.tsv", self.b.ids)
            same(labels, np.arange(1, 15))
            for i, choice in zip(labels, codes, strict=True):
                a = Answer.read(out / "answers" / f"{i}.npz")
                same(a.codes, choice)
                if i >= 7:
                    same(a.counts, reference(i, self.q, ref, 1).counts)
                if 7 <= i <= 12:
                    same(a.t, self.marks.t)
                    self.assertEqual(len(a.u), 3)
            with self.assertRaises(FileExistsError):
                publish(self.b, out, 1, ref=ref)

    @unittest.skipUnless(neural is not None, "optional Torch")
    def test_learner_release(self):
        from scripts.marks.forecast import publish

        with TemporaryDirectory() as td:
            root = Path(td)
            entries = []
            for arm, model in [
                (4, neural.Dynamics(4, None, 11)),
                (5, neural.Direct(1, 11)),
                (6, neural.Direct(2, 11)),
            ]:
                e = Deployment(arm, arm, 11, 1, 1, 0, 2, root / f"{arm}.npz")
                neural.save(e.path, model)
                entries.append(e)
            out = root / "test"
            publish(self.b, out, 1, entries=entries, device="cpu")
            labels, choices = issued(out / "codes.tsv", self.b.ids)
            same(labels, [411, 511, 611])
            for i, c in zip(labels, choices, strict=True):
                a = Answer.read(out / "answers" / f"{i}.npz")
                same(a.codes, c)
            device = np.loadtxt(out / "devices.tsv", skiprows=1)
            same(device[:, -3:], np.zeros((3, 3)))
            from scripts.marks.records import check_binding

            check_binding(out, entries[::-1])
            neural.save(entries[-1].path, neural.Direct(2, 23))
            with self.assertRaisesRegex(ValueError, "deployment"):
                check_binding(out, entries)

    @unittest.skipUnless(neural is not None, "optional Torch")
    def test_fallback_nonfinite_output(self):
        from scripts.marks.forecast import publish

        with TemporaryDirectory() as td:
            base = Path(td)
            e = Deployment(6, 6, 11, 1, 1, 0, 6, base / "611.npz")
            model = neural.Direct(2, 11)
            with neural.torch.no_grad():
                for v in model.parameters():
                    v.fill_(1e30)
            neural.save(e.path, model)
            out = base / "result"
            publish(self.b, out, 1, entries=[e])
            same(issued(out / "codes.tsv", self.b.ids)[1], np.full((1, 5), 6))
            same(np.loadtxt(out / "failures.tsv", skiprows=1), [611, 0, 1, 0])

    def test_bind_configuration_and_weights(self):
        from scripts.marks.forecast import freeze, frozen
        from scripts.marks.material import tsv

        with TemporaryDirectory() as td:
            base = Path(td)
            out = base / "frozen"
            specs = []
            for arm, source in enumerate([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 2, 4, 6], 1):
                specs.append([arm, source, 11, 1, 1, 0, 2])
                (base / f"{100 * arm + 11}.npz").write_bytes(bytes([arm]))
            tsv(
                base / "models.tsv", "arm source seed rate steps failed fallback", specs
            )
            freeze(base, out, seeds=[11])
            self.assertEqual(len(frozen(out, seeds=[11])), 13)
            first = out / "111.npz"
            first.write_bytes(bytes([3]))
            with self.assertRaises(ValueError):
                frozen(out, seeds=[11])
            first.write_bytes(bytes([1]))
            path = out / "models.tsv"
            path.write_text(path.read_text().replace("\t11\t1\t", "\t11\t2\t"))
            with self.assertRaises(ValueError):
                frozen(out, seeds=[11])

    def test_bad_archive(self):
        with TemporaryDirectory() as td:
            path = Path(td) / "answer.npz"
            code = np.ones(1, np.uint8)
            header = np.array([1, 1], "<u2")
            raw = np.zeros((1, 21), np.uint8)
            np.savez(path, header, raw, code)
            with self.assertRaises(ValueError):
                Answer.read(path)
            raw[:] = 9
            np.savez(path, header, raw, code)
            with self.assertRaises(ValueError):
                Answer.read(path)

    def test_no_physical_observer(self):
        subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import sys; from scripts.marks.forecast import Questions; "
                    "assert not set(('scripts.marks.observer', 'scripts.advance.footprints')) & set(sys.modules)"
                ),
            ],
            check=True,
        )
