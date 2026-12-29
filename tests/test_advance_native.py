"""Exercise the actual simulator from a small, synthetic two-price message book."""

import os
import shutil
import subprocess
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

import numpy as np

from scripts.advance.data import MASKS, MAX_COST, Bank, Fold, Goals
from scripts.advance.network import Arm, initial, predict, select
from scripts.advance.prices import Rows


def book(student, failed=0, rows=None):
    if rows is None:
        rows = np.zeros((8, 13), int)
        rows[:2, 0] = 1
        rows[1, 1:] = MAX_COST
    header = np.array([25, 9, 16, 900, 32, 8, 12, failed, 1], "<u4")
    return (
        b"CAMADV01"
        + header.tobytes()
        + rows.astype("<u4").tobytes()
        + b"".join(x.astype("<f8").tobytes() for x in student)
    )


@unittest.skipUnless(shutil.which("cargo"), "needs Rust")
class Native(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        subprocess.run(
            ["cargo", "build", "--quiet", "--release", "--bin", "cam-advance"],
            check=True,
        )
        cls.exe = (
            Path(os.environ.get("CARGO_TARGET_DIR", "target"))
            / "release"
            / "cam-advance"
        )
        subprocess.run([cls.exe, "bands", cls.root / "grids"], check=True)
        subprocess.run(
            [cls.exe, "bank", "development", cls.root / "development"],
            env={**os.environ, "CAM_THREADS": "3"},
            check=True,
        )
        cls.g = Goals(cls.root)
        cls.dev = Bank(cls.root, cls.g, Fold.DEVELOPMENT)
        cls.raw = cls.g.bands(cls.dev.b_ids)
        cls.parameters = [np.zeros_like(x) for x in initial(11, Arm.JOINT)[:4]]
        cls.parameters[0][4 * 112 + 1, 0] = 1.0
        cls.parameters[1][0] = -3.5 / 16
        cls.parameters[2][0, 1] = 1.0
        cls.model = cls.root / "student.bin"
        cls.model.write_bytes(book(cls.parameters))

    def test_cap_placement_changes_the_live_message(self):
        codes = subprocess.check_output(
            [self.exe, "infer", self.model], input=self.raw[4:8].tobytes()
        )
        self.assertEqual(list(map(int, codes.split())), [0, 0, 1, 1])

    def test_fractional_rows(self):
        rng = np.random.default_rng(411)
        m = self.dev.menu
        query = "\n".join(map(str, m.ids)) + "\n"
        for t in range(3):
            values = np.zeros((8, 13), int)
            n = values[:, 0] = np.array([3, 5, 7, 9, 83, 100, 1009, 1000000])
            values[:, 1:] = rng.integers(1 + n[:, None] * MAX_COST)
            other = self.root / f"fraction{t}.bin"
            other.write_bytes(book(initial(37, Arm.JOINT)[:4], rows=values))
            run = subprocess.check_output(
                [self.exe, "plans", other], input=query.encode()
            )
            plans = np.loadtxt(BytesIO(run), skiprows=1, dtype=int, ndmin=2)
            sel = m.select(Rows(n, values[:, 1:]))
            expected = m.a[np.take_along_axis(m.entry, sel, axis=1).ravel()].copy()
            expected[:, 1] = np.tile(np.arange(8), len(m.ids))
            np.testing.assert_array_equal(plans, expected)
            predicted = select(predict(self.raw, initial(37, Arm.JOINT)[:4]), n > 0)
            output = subprocess.check_output(
                [self.exe, "infer", other], input=self.raw.tobytes()
            )
            self.assertEqual(list(map(int, output.split())), predicted.tolist())

    def test_joint_price_charged_once(self):
        rows = np.zeros((8, 13), int)
        rows[:2, 0] = 3
        rows[:2, 1:] = 3 * MAX_COST
        rows[:2, 1] = [3, 4]
        path = self.root / "joint.bin"
        path.write_bytes(book(self.parameters, rows=rows))
        response = subprocess.check_output([self.exe, "plans", path], input=b"901\n")
        plans = np.loadtxt(BytesIO(response), skiprows=1, dtype=int, ndmin=2)
        self.assertEqual(plans[:, 2].tolist(), [16172616, 16434824])

    def test_demo_declares_fixed_fallback(self):
        stub = self.root / "fixed.bin"
        stub.write_bytes(book([], 1))
        for path, failed in ((stub, True), (self.model, False)):
            data = subprocess.check_output([self.exe, "demo", path, "901", "2194", "1"])
            self.assertEqual(b"fixed fallback" in data.lower(), failed)

    def test_numeric_agreement(self):
        for ix in [
            np.arange(9),
            np.array([3, 5, 7, 5, 8]),
            np.array([0]),
            np.arange(8, -1, -1),
        ]:
            data = self.raw[ix]
            codes = select(predict(data, self.parameters), np.arange(8) < 2)
            result = subprocess.check_output(
                [self.exe, "infer", self.model], input=data.tobytes()
            )
            self.assertEqual(list(map(int, result.split())), codes.tolist())

    def test_exact_ties_fallback_and_rejections(self):
        other = self.root / "other.bin"
        student = [np.zeros_like(x) for x in self.parameters]

        def run(content, raw=None):
            other.write_bytes(content)
            return subprocess.run(
                [self.exe, "infer", other],
                input=self.raw[0].tobytes() if raw is None else raw,
                capture_output=True,
                check=False,
            )

        student[3][2:] = 1e6
        for a, b, winner in [(0, 0.5, 0), (0, 0.6, 1), (1.5, 2, 0)]:
            student[3][:2] = [a * 2**-32, b * 2**-32]
            self.assertEqual(run(book(student)).stdout.strip(), str(winner).encode())
        self.assertEqual(run(book([], 1)).stdout.strip(), b"1")
        original = bytearray(book(student))
        bad = bytearray(original)
        bad[:8] = b"CAMADV02"
        for content in [
            bad,
            original[:-1],
            original + b"1",
            book(student, 1),
            book([], 2),
            book([], 0),
        ]:
            self.assertNotEqual(run(content).returncode, 0)
        for word, new in [
            (0, 26),
            (1, 8),
            (2, 0),
            (3, 225),
            (4, 31),
            (5, 9),
            (6, 13),
            (7, 2),
            (8, 2),
            (9, 2**32 - 1),
            (9 + 13, 0),
            (9 + 14, 5),
            (9 + 27, 1),
        ]:
            damaged = original.copy()
            damaged[8 + 4 * word : 12 + 4 * word] = int(new).to_bytes(4, "little")
            self.assertNotEqual(run(damaged).returncode, 0, msg=word)
        for bad in (b"", b"0", bytes([1, 0]) * 225, bytes([1, 17]) * 225):
            self.assertNotEqual(run(original, bad).returncode, 0)
        for bad in (np.nan, np.inf, 2**31, -(2**32)):
            student[3][0] = bad
            self.assertNotEqual(run(book(student)).returncode, 0)
        student = [np.zeros_like(x) for x in self.parameters]
        student[1][:3] = 1
        z = np.tanh(1.0)
        student[2][:3, 1] = np.array([2**21, 2.0**-32, -(2**21)]) / z
        self.assertEqual(run(book(student)).stdout.strip(), b"0")
        student[0][:] = np.finfo(float).max
        self.assertNotEqual(run(book(student), bytes([16, 16]) * 225).returncode, 0)

    def test_plans_and_live_cases(self):
        m = self.dev.menu
        query = "\n".join(map(str, m.ids)) + "\n"
        run = subprocess.check_output(
            [self.exe, "plans", self.model], input=query.encode()
        )
        plans = np.loadtxt(BytesIO(run), skiprows=1, dtype=int, ndmin=2)
        chosen = m.select(
            Rows(np.ones(2, int), np.array([np.zeros(12, int), MAX_COST]))
        )
        self.assertEqual(plans.shape, (len(m.ids) * 2, 14))
        expected = m.a[np.take_along_axis(m.entry, chosen, axis=1).ravel()].copy()
        expected[:, 1] = np.tile(np.arange(2), len(m.ids))
        np.testing.assert_array_equal(plans, expected)
        for ai, bi in [(0, 4), (0, 7), (4, 8), (5, 8), (0, 0)]:
            a = m.ids[ai]
            b = self.dev.b_ids[bi]
            code = select(predict(self.raw[[bi]], self.parameters), np.arange(8) < 2)[0]
            row = m.entry[ai, chosen[ai, code]]
            for body in range(1, 9):
                first = self.dev.at[row, body - 1]
                prior = first[11]
                self.assertIn(prior, MASKS)
                all_b = self.dev.bt[bi]
                second = all_b[(all_b[:, 2] == prior) & (all_b[:, 3] == body)][0]
                out = subprocess.check_output(
                    [self.exe, "live", self.model, str(a), str(b), str(body)]
                )
                data = np.loadtxt(BytesIO(out), dtype=int, skiprows=1)
                self.assertEqual(data[:, 0].tolist(), [code, code])
                np.testing.assert_array_equal(data[:, 1:], np.stack((first, second)))
        for args in (
            ["901", "2193", "0"],
            ["901", "2193", "9"],
            ["0", "2193", "1"],
            ["901", "9000", "1"],
        ):
            result = subprocess.run(
                [self.exe, "live", self.model, *args], capture_output=True, check=False
            )
            self.assertNotEqual(result.returncode, 0)
