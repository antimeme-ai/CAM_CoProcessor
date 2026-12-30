"""Parse independently of the builder and match the actual answers."""

import io
import shutil
import struct
import subprocess
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

import numpy as np

from scripts.advance.data import COLUMNS, MASKS, table
from scripts.answer import payload
from scripts.marks import value
from scripts.marks.forecast import Answer, comparison

ROOT = Path("docs/results/marks")


@unittest.skipUnless(shutil.which("cargo"), "needs the numerical search")
class Source(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run(
            ["cargo", "build", "--release", "--bin", "cam-marks"], check=True
        )
        cls.raw = payload.prepare(ROOT, threads=6)

    def test_wire_and_all_expected_questions(self):
        src = io.BytesIO(self.raw)

        def read(fmt):
            return struct.unpack("<" + fmt, src.read(struct.calcsize("<" + fmt)))

        self.assertEqual(read("8s7H"), (b"CAMONE01", 576, 1960, 17, 3, 411, 111, 11))
        self.assertEqual(read("21B"), tuple(MASKS))
        self.assertEqual(read("7B"), (0, 1, 2, 4, 5, 6, 7))
        self.assertEqual(read("12B"), tuple(COLUMNS))
        self.assertEqual(read("91H"), tuple(value.columns().ravel()))
        self.assertEqual(
            read("576H"), tuple(a for a in range(3921, 5073) if (a - 3921) % 384 < 192)
        )
        bank = comparison()
        sel = np.flatnonzero(bank.panel != 4)
        matrix = table(ROOT / "learned/matrices.tsv", 2)
        jobs = []
        for i in sel:
            b, p, s, m, hi, lo, *fields = read("I35B")
            self.assertEqual((b, p, m), (bank.ids[i], bank.panel[i], matrix[i, 1]))
            bands = src.read(450)
            self.assertEqual(bands, bank.grid[i].tobytes())
            self.assertEqual(fields[-2:], [bands[2 * hi], bands[2 * lo]])
            if b == 12052:
                self.assertEqual((hi, lo), (137, 161))
                self.assertEqual(
                    fields[:14],
                    [104, 104, 112, 112, 87, 87, 87, 112, 136, 136, 111, 111, 111, 136],
                )
                self.assertEqual(
                    fields[14:-2], [7, 3, 3, 3, 3, 3, 3, 7, 0, 3, 0, 0, 2, 0]
                )
            jobs.append((b, p, s, m))
        self.assertEqual({row[3] for row in jobs}, set(range(17)))
        self.assertEqual(
            [sum(s == k for _, _, s, _ in jobs) for k in range(3)], [1876, 42, 42]
        )
        answers = []
        for k in (411, 111, 11):
            a = Answer.read(
                ROOT / ("learned" if k > 11 else "references") / f"answers/{k}.npz"
            )
            for t, u in zip(a.t, a.u, strict=True):
                self.assertEqual(src.read(8 * 112 * 17), t.tobytes())
                self.assertEqual(src.read(8 * 112 * 112 * 4), u.tobytes())
            answers.append(a)
        real = table(ROOT / "assessment/support.tsv", 22)
        paid = np.vstack(
            [table(ROOT / f"assessment/{p}/values.tsv", 19) for p in (1, 2, 3)]
        )
        paid = paid.reshape(-1, 7, 19)
        for i in sel:
            for a in answers:
                self.assertEqual(read("21B"), tuple(a.counts[i]))
                self.assertEqual(read("B7h"), (int(a.codes[i]), *a.scores[i]))
            self.assertEqual(read("21B"), tuple(real[i, 1:]))
            expected = paid[paid[:, 0, 0] == bank.ids[i]].reshape(7, 19)
            self.assertEqual(read("28H"), tuple(expected[:, [5, 6, 11, 12]].ravel()))
        self.assertEqual(src.read(), b"")

    def test_wrong_range(self):
        for x, t in (
            (-1, "u1"),
            (256, "u1"),
            (65536, "<u2"),
            (32768, "<i2"),
            (-32769, "<i2"),
            (1.25, "<i2"),
        ):
            with self.assertRaises(ValueError):
                payload.narrow(np.array([x]), t)
        self.assertEqual(
            payload.narrow(np.array([-32768, 32767]), "<i2").tobytes(),
            bytes([0, 128, 255, 127]),
        )

    def test_reject_unchosen_change(self):
        # The opening at this address is refused on 12052. A maximum test misses it.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            for name in (
                "learned",
                "references",
                "deploy",
                "calibration",
                "assessment",
                "physical",
            ):
                (root / name).mkdir(parents=True)
                for f in (ROOT / name).iterdir():
                    if name != "learned" or f.name not in ("answers", "inventory.tsv"):
                        (root / name / f.name).symlink_to(f.resolve())
            original = (ROOT / "learned/inventory.tsv").read_text()
            inventory = root / "learned/inventory.tsv"
            inventory.write_text(original)
            path = root / "learned/answers"
            path.mkdir()
            for f in (ROOT / "learned/answers").iterdir():
                if f.name != "411.npz":
                    (path / f.name).symlink_to(f.resolve())
            raw = Answer.read(ROOT / "learned/answers/411.npz")
            raw.u[9, 0, 15, 0, 0] ^= 1
            raw.save(path / "411.npz")
            with self.assertRaisesRegex(ValueError, "digest"):
                payload.prepare(root, threads=4)

            # Even a complete, internally coherent new issue must be distinct.
            altered = (path / "411.npz").read_bytes()
            old = next(
                line for line in original.splitlines() if line.startswith("411\t")
            )
            new = f"411\t1\t1\t{len(altered)}\t{sha256(altered).hexdigest()}"
            inventory.write_text(original.replace(old, new))
            with self.assertRaisesRegex(ValueError, "release"):
                payload.prepare(root, threads=6)

    def test_wrong_payment_on_same_code(self):
        raw = table(ROOT / "assessment/1/values.tsv", 19).reshape(-1, 7, 19)
        ids = raw[:, 0, 0].copy()
        for col in (0, 1, 2, 5, 6, 11, 12):
            other = raw.copy()
            other[2, 0, col] = 99999
            with self.assertRaises(ValueError):
                payload.payments(ids, other)
        bent = raw.copy()
        bent[0, 0, 12] += 1
        with self.assertRaisesRegex(ValueError, "survey"):
            payload.payments(ids, bent)
        self.assertEqual(payload.payments(ids, raw).shape, (448, 7, 4))
