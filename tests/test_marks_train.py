"""Selection, timing and the narrow numerical training boundary."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts.marks.train import (
    SEEDS,
    Fit,
    deployments,
    evaluate,
    fixed,
    lengths,
    pick,
    prepared,
    train,
)

try:
    from scripts.marks import neural
except ModuleNotFoundError as e:
    if e.name != "torch":
        raise
    neural = None


class Schedule(unittest.TestCase):
    def fits(self):
        results = []
        for seed in SEEDS:
            results.append(Fit(0, 0, seed, 0, 100, 0, 0, 1.0, 1.0, 0.0, 0.0))
            for arm in range(1, 11):
                for rate in range(1, 4):
                    # Only the second rate wins overall, and only on one arm.
                    score = 1_000_000_000 + int(arm == 7 and rate == 2 and seed == 71)
                    setup = 50 if arm == 4 else 0
                    sec = 3 if arm == 1 else 2
                    results.append(
                        Fit(
                            arm,
                            arm,
                            seed,
                            rate,
                            100,
                            0,
                            score,
                            float(setup),
                            sec,
                            0.0,
                            0.0,
                        )
                    )
        return results

    def test_select_recompute_cost(self):
        results = self.fits()
        chosen = pick(results, range(1, 11))
        self.assertEqual(chosen[7], 2)
        self.assertEqual(chosen[2], 1)
        matched = lengths(results, chosen, np.zeros(11))
        # JEPA takes 5 s, including 2 s for the shared encoder.
        # Direct needs no encoder. Wide setup already exceeds the budget.
        self.assertEqual(
            [(v.arm, v.source, v.steps, v.overrun) for v in matched],
            [(11, 2, 150, False), (12, 4, 1, True), (13, 7, 250, False)],
        )
        with self.assertRaises(ValueError):
            pick(results[:-1], range(1, 11))
        with self.assertRaises(ValueError):
            pick(results + [results[-1]], range(1, 11))
        # A supplied count affects work, never the result used for selection.
        forced = lengths(results, chosen, np.zeros(11), [21, 22, 23])
        self.assertEqual([x.steps for x in forced], [21, 22, 23])

    def test_bad_timing_does_not_scale_failure_duration(self):
        from dataclasses import replace

        results = [
            replace(r, failed=1, elapsed=1e-5) if r.arm == 7 else r for r in self.fits()
        ]
        chosen = pick(results, range(1, 11))
        tr = lengths(results, chosen, np.zeros(11))[2]
        self.assertEqual((tr.steps, tr.overrun), (1, True))

    def test_deployment_must_have_one_configuration_per_arm(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            source = root / "models.tsv"
            source.write_text("arm source seed rate steps failed fallback\n")
            with self.assertRaises(ValueError):
                deployments(root)
            with source.open("a") as out:
                for arm in range(1, 14):
                    for seed in SEEDS:
                        method = arm if arm <= 10 else [2, 4, 7][arm - 11]
                        if arm == 13 and seed == 71:
                            method = 8
                        print(arm, method, seed, 1, 1, 1, 2, sep="\t", file=out)
            with self.assertRaises(ValueError):
                deployments(root)

    def test_lengths_preserve_reference_source(self):
        results = self.fits()
        chosen = pick(results, range(1, 11))
        with self.assertRaises(ValueError):
            lengths(results, chosen, np.zeros(11), [21, 22, 23], expected=[2, 4, 8])

    @unittest.skipUnless(
        os.environ.get("CAM_MATERIAL"), "generate the paid fitting material first"
    )
    def test_material_identity(self):
        root = Path(os.environ["CAM_MATERIAL"])
        a, b, m, t = prepared(root)
        self.assertEqual([len(a.x), len(b.x), len(m.bits)], [4744, 1452, 50])
        self.assertTrue(t[2] > 0 and t[8] > 0)
        self.assertEqual(t[1], t[4])
        self.assertGreater(t[5], t[1])
        self.assertIn(fixed(a), [0, 1, 2, 4, 5, 6, 7])
        with TemporaryDirectory() as d:
            folder = Path(d)
            for name in ("marks.npz", "tune.npz", "preparation.tsv"):
                (folder / name).symlink_to((root / name).resolve())
            (folder / "fit.npz").symlink_to((root / "tune.npz").resolve())
            with self.assertRaises(ValueError):
                prepared(folder)


@unittest.skipUnless(neural is not None, "optional Torch")
class Rehearsal(unittest.TestCase):
    def test_zero_spread_retains_the_fallback(self):
        from types import SimpleNamespace

        from scripts.marks.train import _run
        from scripts.marks.value import normalized

        def zero(*args):
            return normalized(np.zeros((1, 7)), np.ones(1, int))

        data = SimpleNamespace(
            x=np.ones((3, 254)),
            full=np.zeros((3, 21), int),
            weights=np.ones(3, int),
            direct=zero,
        )
        with TemporaryDirectory() as d:
            m, run = _run(
                data, data, None, None, Path(d), 1, "cpu", False, 6, (6, 6, 11, 1, 1)
            )
            self.assertIsNone(m)
            self.assertEqual(run.failed, 1)
            saved = next(Path(d).rglob("*.u8")).read_bytes()
            self.assertEqual(saved, bytes([6, 6, 6]))

    def test_cpu_arms_reload_tuning_codes(self):
        from scripts.marks.calibration import load
        from scripts.marks.grids import make
        from scripts.marks.material import build
        from scripts.marks.value import ACTIVE, BASE, matrix_scores

        if not Path("target/release/cam-marks").exists():
            self.skipTest("build cam-marks")
        data, marks, _ = build(
            make().take([2, 3, 4]), load(BASE / "marks/calibration"), 1
        )
        # One matrix, three different permission sets, short rehearsal only.
        with TemporaryDirectory() as d:
            dest = Path(d) / "run"
            train(
                data,
                data,
                marks,
                np.zeros(11),
                dest,
                device="cpu",
                graph=False,
                workers=1,
                override=[1, 1, 1],
                steps=(1, 1, 1),
                seeds=(11,),
                rates=(1,),
            )
            selected = deployments(dest / "deploy", seeds=(11,))
            self.assertEqual(len(selected), 13)
            for entry in selected:
                self.assertEqual(entry.seed, 11)
                self.assertEqual(entry.steps, 1)
                self.assertEqual(entry.failed, 0)
                model = neural.load(entry.path)
                chosen = evaluate(model, data, 1)
                self.assertTrue(np.isin(chosen, ACTIVE).all())
                raw = matrix_scores(data.full)
                numeric = 0
                for c, w, scores in zip(chosen, data.weights, raw):
                    numeric += int(w) * int(scores[np.flatnonzero(ACTIVE == c)[0]])
                saved = np.loadtxt(dest / "fits.tsv", dtype=np.int64, skiprows=1)
                self.assertEqual(saved[saved[:, 0] == entry.arm, 6].item(), numeric)
            self.assertFalse(any((dest / "deploy").rglob("*fit.npz")))
