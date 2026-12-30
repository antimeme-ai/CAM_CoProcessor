"""A drawing and a label, with no price or body on the wire."""

import os
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.advance.data import table
from scripts.marks.forecast import Answer, Questions, comparison
from scripts.workbench import protocol as lab

MARKS = Path("docs/results/marks")


def original(a, b):
    request = lab.pair(a, b)
    request = request[:4] + bytes([4]) + request[5:]
    return request, lab.run(request)


def send(a, b, bands):
    return struct.pack("<4sBHHI", b"CW01", 5, 1, a, b) + bands


@unittest.skipUnless(shutil.which("cargo"), "needs the Rust engines")
class NewPair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lab.build()
        cls.bank = comparison()
        cls.full = table(MARKS / "assessment/support.tsv", 22)

    def source(self, b):
        i = np.searchsorted(self.bank.ids, b)
        self.assertEqual(self.bank.ids[i], b)
        return self.bank.grid[i].tobytes()

    def solve(self, a, b):
        bands = self.source(b)
        raw = send(a, b, bands)
        reply = lab.run(raw)
        self.assertEqual(lab.drawn(a, b, bands), raw)
        result = lab.Experiment.read(raw, reply)
        self.assertIsNone(result.forecast)
        self.assertEqual((result.b, result.original), (bands, bands[1::2]))
        return result

    def test_existing_trees_and_positive_labels(self):
        old, complete = original(3929, 4517)
        start = len(old) + 2 * 52 + 2 * 225
        drawing = complete[start + 450 : start + 900]
        for label in (4517, 100000, 2**32 - 1):
            request = send(3929, label, drawing)
            answer = lab.run(request)
            self.assertEqual(answer, b"CR01" + request[4:] + complete[start:])

    def test_corrupt_touch(self):
        req, complete = original(3929, 4517)
        altered = bytearray(complete)
        self.assertEqual(altered[1728], 87)
        altered[1728] = 0
        with self.assertRaises(ValueError):
            lab.Experiment.read(req, bytes(altered))

    def test_same_sums_different_stock(self):
        req, complete = original(3929, 4517)
        altered = bytearray(complete)
        i, j = 1736 + 87, 1736 + 104
        self.assertEqual((altered[i], altered[j]), (3, 0))
        altered[i], altered[j] = altered[j], altered[i]
        with self.assertRaises(ValueError):
            lab.Experiment.read(req, bytes(altered))

    def test_fees_and_masks(self):
        x = self.solve(3929, 12052)
        self.assertEqual([x.total(k) for k in (1, 2)], [9, 12])
        self.assertEqual([s.remaining for s in x.joined(1, 7)], [2, 1])
        self.assertEqual([s.mask for s in x.joined(1, 7)], [96, 64])
        self.assertEqual([s.mask for s in x.joined(2, 7)], [68, 64])
        self.assertTrue(all(s.declared for s in x.joined(2, 7)))
        y = self.solve(3932, 12052)
        self.assertEqual(y.after, x.after)
        self.assertEqual([y.joined(k, 1)[1].declared for k in (1, 2)], [1, 0])
        z = self.solve(4329, 10945)
        self.assertEqual([z.joined(k, 5)[0].declared for k in (0, 2)], [0, 1])
        self.assertTrue(
            all(s.remaining for tree in z.after.values() for s in tree.trials.values())
        )

    def test_hidden_pass(self):
        result = self.solve(3921, 249795)

        def trace(k, h):
            return [
                (s.code, s.reading, s.mask)
                for t in result.joined(k, h)
                for s in t.steps
            ]

        self.assertEqual(trace(4, 3), trace(4, 7))
        self.assertEqual([r[1] for r in trace(2, 7)], [2, 2, 2, 11])
        self.assertEqual([r[1] for r in trace(4, 7)], [2, 2, 2, 11])
        self.assertEqual([r[2] for r in trace(2, 7)], [102, 96, 64, 64])
        self.assertEqual([r[2] for r in trace(4, 7)], [102, 68, 68, 68])
        self.assertEqual([result.joined(4, h)[1].remaining for h in (3, 7)], [13, 0])
        self.assertEqual([result.joined(k, 7)[1].declared for k in (4, 2)], [0, 1])

    def test_independent_support_and_member_bank(self):
        where = os.environ.get("CAM_MARKS_RUN")
        if where:
            bank = table(Path(where) / "physical/compare/tracks.tsv", 18)
        for a, b in [
            (3929, 12052),
            (3921, 249795),
            (4329, 10945),
            (3932, 20302),
            (3933, 154461),
        ]:
            result = self.solve(a, b)
            keys = result.after.items()
            d = [sum(t.declared for t in tree.trials.values()) for _, tree in keys]
            actual = self.full[self.full[:, 0] == b][0]
            self.assertEqual([b, *d], actual.tolist())
            if where:
                tracks = [
                    [b, 4, prior, *t.track(h)]
                    for prior, tree in keys
                    for h, t in tree.trials.items()
                ]
                np.testing.assert_array_equal(tracks, bank[bank[:, 0] == b])

    def test_no_work_and_unreachable_corner(self):
        for lo in (0, 1):
            bands = bytes([lo, 1]) + bytes(448)
            request = send(3921, 65536, bands)
            x = lab.Experiment.read(request, lab.run(request))
            for m, tree in x.after.items():
                self.assertEqual(tree.first, 0)
                for trial in tree.trials.values():
                    self.assertEqual(
                        (trial.steps, trial.mask, trial.declared, trial.remaining),
                        ((), m, 1 - lo, lo),
                    )

    def test_only_the_two_different_echo_prefixes(self):
        req = lab.pair(3929, 4517, (0, 1))
        req = req[:4] + bytes([4]) + req[5:]
        data = lab.run(req)
        old = data[len(req) + 554 :]
        bands = old[450:900]
        ask = send(3929, 4517, bands)
        direct = lab.run(ask)[len(ask) :]
        self.assertNotEqual(old[900:1125], direct[900:1125])
        self.assertEqual(old[:900] + old[1125:], direct[:900] + direct[1125:])

    def test_verify_every_old_drawing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "bands"
            subprocess.run([lab.EXE, "bands", out], check=True)
            data = (out / "bands.bin").read_bytes()
            for i, job in enumerate(table(out / "goals.tsv", 10)[:, 0]):
                if job in lab.GOALS or 7001 <= job <= 7096:
                    self.assertEqual(
                        lab.standard(int(job)), data[i * 450 : (i + 1) * 450], job
                    )

    def test_substitute_first_piece(self):
        bands = self.source(12052)
        request = send(3929, 12052, bands)
        good = lab.run(request)
        other = lab.run(send(3932, 12052, bands))
        with self.assertRaises(ValueError):
            lab.Experiment.read(request, good[:463] + other[463:])
        with self.assertRaises(ValueError):
            lab.Experiment.read(request, good[:464] + b"\x01" + good[465:])

    def test_switch_price_histories(self):
        req = send(3929, 12052, self.source(12052))
        data = lab.run(req)
        self.assertEqual(len(data), 54750)
        start, end = 5129, 9128
        for key, i, j in [(2, 9129, 13132), (8, 27757, 31760)]:
            self.assertEqual((data[start - 1], data[i - 1]), (1, key))
            switched = (
                data[:start] + data[i:j] + data[end:i] + data[start:end] + data[j:]
            )
            with self.subTest(key=key), self.assertRaises(ValueError):
                lab.Experiment.read(req, switched)

    def test_command_file_against_native(self):
        ids = [a for a in range(3921, 5073) if (a - 3921) % 384 < 192] + list(
            range(7001, 7097)
        )
        data = subprocess.check_output(
            [lab.EXE, "plans", lab.BASE / "311.bin"],
            input="".join(f"{i}\n" for i in ids).encode(),
        )
        expected = []
        for i, row in enumerate(data.splitlines()[1:]):
            a, k, _, *values = map(int, row.split())
            self.assertEqual((a, k), (ids[i // 7], lab.CODES[i % 7]))
            expected.extend(values[:5])
        self.assertEqual(len(expected), 672 * 7 * 5)
        self.assertEqual(
            (lab.BASE / "commands.bin").read_bytes(), struct.pack("<23520H", *expected)
        )

    def test_invalid_magic(self):
        req, reply = original(3929, 4517)
        with self.assertRaises(ValueError):
            lab.Experiment.read(b"ABCD" + req[4:], reply)

    def test_inert_ceiling_still_belongs_to_input(self):
        req, reply = original(3929, 4517)
        with self.assertRaises(ValueError):
            lab.Experiment.read(req, reply[:1020] + b"\x01" + reply[1021:])

    def test_validate_at_both_ends(self):
        bands = self.source(249795)
        request = send(3921, 249795, bands)
        reply = lab.run(request)
        for bad in [
            request[:-1],
            request + b"\0",
            request[:5] + bytes([2]) + request[6:],
            send(7001, 1, bands),
            send(4113, 1, bands),
            send(3921, 0, bands),
            send(3921, 1, bytes([1, 0]) + bands[2:]),
            send(3921, 1, bytes([0, 17]) + bands[2:]),
        ]:
            p = subprocess.run(
                [lab.EXE, "lab"], input=bad, capture_output=True, check=False
            )
            self.assertEqual((p.returncode, p.stdout), (1, b""))
        for bad in [
            reply[:-1],
            reply + b"\0",
            reply[: len(request) + 450] + bytes([0, 1]) + reply[len(request) + 452 :],
        ]:
            with self.assertRaises(ValueError):
                lab.Experiment.read(request, bad)

    @unittest.skipUnless(
        shutil.which("node") and os.environ.get("CAM_WASM_MARKS"),
        "needs WASI menu and Node",
    )
    def test_menu_in_the_same_worker(self):
        g = np.frombuffer(self.source(12052), np.uint8)
        q = Questions(g.reshape(1, 225, 2))
        a = Answer.read(MARKS / "learned/answers/411.npz")
        z = table(MARKS / "learned/matrices.tsv", 2)
        i = z[z[:, 0] == 12052, 1].item()
        t, u = a.t[[i, i]], a.u[[i, i]]
        js = (
            "globalThis.self=globalThis;\n"
            + Path("scripts/workbench/worker.js").read_text()
            + """
const fs=require("node:fs");
execute(fs.readFileSync(0), fs.readFileSync(process.env.CAM_WASM_MARKS)).then(out=>process.stdout.write(out));
"""
        )
        for depth in (3, 0, 2, 16):
            u[1, 4, 34, 81, 3] = depth
            data = (
                struct.pack("<3I", 1, 2, 2)
                + t.tobytes()
                + u.tobytes()
                + struct.pack("<II", 0, 1)
                + q.caps.tobytes() * 2
                + q.needs.tobytes() * 2
            )
            native = subprocess.check_output(
                [lab.EXE.with_name("cam-marks")], input=data
            )
            self.assertEqual(len(native), 420)
            self.assertEqual(native[70], 0)
            self.assertEqual(native[280], int(depth != 2))
            browser = subprocess.check_output(["node", "-e", js], input=data)
            self.assertEqual(browser, native)
