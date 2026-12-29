"""Forecast from bands and a deployment directory lacking every trial bank."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.advance.data import MASKS, Fold, Goals, prices
from scripts.advance.fit import SEEDS, write
from scripts.advance.footprints import features
from scripts.advance.forecast import (
    BANDS,
    GEOMETRY,
    MODELS,
    PUBLISHED_RULE,
    evaluate,
    evaluate_hybrid,
    export,
    hybrid,
    ordinary,
    read,
    read_hybrid,
)
from scripts.advance.network import Arm, initial
from tests.test_advance_fit import toy


def dummy(root):
    root.mkdir()
    v = toy().bundle
    v.features = features_on_valid(v.bands)
    v.save(root / "prices.npz")
    rows = []
    for arm in Arm:
        for seed in SEEDS:
            index = 100 * int(arm) + seed
            failed = arm == Arm.SPREAD and seed == 71
            aux = int(arm.auxiliary)
            rows.append(
                (
                    index,
                    arm,
                    seed,
                    arm * 100000 + aux * 100 + seed,
                    0,
                    0,
                    aux,
                    2400,
                    failed,
                )
            )
            if not failed:
                np.savez(root / f"{index}.npz", *initial(seed, arm)[:4])
    write(
        root / "selected.tsv", "model arm seed run ranking rate aux steps failed", rows
    )


def features_on_valid(g):
    return features(g)


@unittest.skipUnless(shutil.which("cargo"), "needs Rust")
class Test(unittest.TestCase):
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
        cls.g = Goals(cls.root)
        cls.ids = cls.g.jobs(Fold.DEVELOPMENT)[1]
        cls.deploy = cls.root / "deploy"
        dummy(cls.deploy)

    def test_isolated_forecast(self):
        folder = self.root / "output"
        side = self.root / "side"
        with self.assertRaises((ValueError, FileNotFoundError)):
            hybrid(self.root, self.deploy, folder, side, development=True)
        self.assertFalse(side.exists())
        ordinary(self.root, self.deploy, folder, development=True)
        with self.assertRaises(FileExistsError):
            ordinary(self.root, self.deploy, folder, development=True)
        result = read(folder, self.ids)
        np.testing.assert_array_equal(result.code(PUBLISHED_RULE)[4:8], [1] * 4)
        self.assertTrue(np.all(result.code(871) == 1))
        self.assertEqual(len(result.wide), 7)
        self.assertEqual(len(result.codes), 78)
        self.assertTrue((folder / "normal.tsv").exists())
        self.assertFalse((folder / "support.tsv").exists())
        hybrid(self.root, self.deploy, folder, side, development=True)
        full = read_hybrid(side, self.ids)
        self.assertEqual(full.d.shape, (9, 21))
        self.assertEqual(full.d[4:8, MASKS.tolist().index(6)].tolist(), [1, 2, 2, 2])
        self.assertEqual(full.d[4:8, MASKS.tolist().index(17)].tolist(), [0] * 4)
        self.assertFalse(full.d[0].any())
        self.assertEqual(full.codes[0], result.code(GEOMETRY)[0])
        _, loss = prices(full.d)
        np.testing.assert_array_equal(full.wide.h[4:], loss[4:])
        self.assertEqual(int(full.work[:, 0].min()), 0)
        with self.assertRaises(ValueError):
            read(folder, self.ids[::-1])
        with self.assertRaises(ValueError):
            read_hybrid(side, self.ids[::-1])

    def test_without_numbers_under_reordering(self):
        g = self.g.bands(self.ids)
        before = evaluate(g, self.deploy)[0]
        self.assertEqual(len(MODELS), 75)
        for k in (BANDS, GEOMETRY, 111, 311, 1571):
            self.assertEqual(before.code(k).shape, (len(g),))
        order = np.array([0, 5, 4, 0, 7])
        after = evaluate(g[order], self.deploy)[0]
        for k in before.codes:
            np.testing.assert_array_equal(before.code(k)[order], after.code(k))
        for k in before.wide:
            np.testing.assert_array_equal(before.wide[k].h[order], after.wide[k].h)
            np.testing.assert_array_equal(before.wide[k].n[order], after.wide[k].n)
        a = evaluate_hybrid(g, self.deploy)[0]
        b = evaluate_hybrid(g[order], self.deploy)[0]
        np.testing.assert_array_equal(a.d[order], b.d)
        np.testing.assert_array_equal(a.codes[order], b.codes)

    def test_broken_deployment(self):
        bad = self.root / "bad"
        shutil.copytree(self.deploy, bad)
        path = bad / "selected.tsv"
        source = path.read_text().splitlines()
        for lines in (source[:-1], source + source[-1:], source[:2] + source[3:]):
            path.write_text("\n".join(lines) + "\n")
            with self.assertRaises(ValueError):
                evaluate(self.g.bands(self.ids[:1]), bad)
        path.write_text("\n".join(source) + "\n")
        (bad / "311.npz").unlink()
        with self.assertRaises(FileNotFoundError):
            evaluate(self.g.bands(self.ids[:1]), bad)

    def test_damaged_messages_and_prices(self):
        main = self.root / "clean"
        side = self.root / "explicit"
        ordinary(self.root, self.deploy, main, development=True)
        hybrid(self.root, self.deploy, main, side, development=True)
        for folder, file, row, key, value in [
            (main, "normal", 1, "311", "3"),
            (main, "normal", 1, "11", "1"),
            (main, "wide", 0, "L17", "L34"),
            (side, "hybrid", 5, "n", "9"),
            (side, "hybrid", 1, "code", "3"),
            (side, "support", 5, "d0", "99"),
            (side, "support", 5, "first", "0"),
        ]:
            with (
                self.subTest(file=file, row=row, key=key),
                tempfile.TemporaryDirectory() as d,
            ):
                bad = shutil.copytree(folder, Path(d) / "wrong")
                path = bad / (file + ".tsv")
                lines = path.read_text().splitlines()
                i = lines[0].split().index(key)
                fields = lines[row].split()
                self.assertNotEqual(fields[i], value)
                fields[i] = value
                lines[row] = "\t".join(fields)
                path.write_text("\n".join(lines) + "\n")
                with self.assertRaises(ValueError):
                    if folder == main:
                        hybrid(
                            self.root, self.deploy, bad, bad / "other", development=True
                        )
                    else:
                        read_hybrid(bad, self.ids)

    def test_declared_fallback_and_malformed_weights(self):
        bad = self.root / "untrusted"
        shutil.copytree(self.deploy, bad)
        path = bad / "selected.tsv"
        source = path.read_text().splitlines()
        for row in [0, 1]:
            changed = source.copy()
            fields = changed[row].split()
            if row:
                fields[4] = "1"
                fields[3] = str(int(fields[3]) + 10000)
            else:
                fields[1] = "seed"
            changed[row] = "\t".join(fields)
            path.write_text("\n".join(changed) + "\n")
            with self.assertRaises(ValueError):
                export(bad, bad / f"{row}.bin")
        path.write_text("\n".join(source) + "\n")
        weights = list(initial(11, Arm.JOINT))[:4]
        weights[1] = weights[1].astype(np.complex128)
        weights[1][0] = complex(1, np.inf)
        np.savez(bad / "311.npz", *weights)
        with self.assertRaises(ValueError):
            export(bad, bad / "bad.bin")

    def test_independent_work_bound(self):
        from scripts.advance.forecast import signature

        main = self.root / "prior"
        side = self.root / "counter"
        ordinary(self.root, self.deploy, main, development=True)
        hybrid(self.root, self.deploy, main, side, development=True)
        path = side / "support.tsv"
        rows = path.read_text().splitlines()
        values = rows[5].split()
        values[-1] = "9999999"
        rows[5] = "\t".join(values)
        path.write_text("\n".join(rows) + "\n")
        (side / "sha256.txt").write_text(signature(side, True))
        with self.assertRaises(ValueError):
            read_hybrid(side, self.ids)

    def test_changed_student(self):
        bad = self.root / "changed"
        frozen = self.root / "frozen"
        shutil.copytree(self.deploy, bad)
        ordinary(self.root, bad, frozen, development=True)
        np.savez(bad / "311.npz", *initial(71, Arm.JOINT)[:4])
        with self.assertRaises(ValueError):
            hybrid(self.root, bad, frozen, bad / "other", development=True)

    def test_model_layout(self):
        path = self.root / "311.bin"
        export(self.deploy, path)
        data = path.read_bytes()
        self.assertEqual(data[:8], b"CAMADV01")
        self.assertEqual(len(data), 8 + 9 * 4 + 8 * 13 * 4 + 29096 * 8)
        words = np.frombuffer(data, "<u4", 9, 8)
        self.assertEqual(words.tolist(), [25, 9, 16, 900, 32, 8, 12, 0, 1])
        raw = np.frombuffer(data, "<f8", 29096, 8 + 9 * 4 + 8 * 13 * 4)
        np.testing.assert_array_equal(
            raw, np.concatenate([m.ravel() for m in initial(11, Arm.JOINT)[:4]])
        )
        with self.assertRaises(FileExistsError):
            export(self.deploy, path)
