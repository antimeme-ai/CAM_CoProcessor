"""Published calibration schedules, the literal law and damaged transcripts."""

import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.marks.calibration import load, verify


def oracle(h, m, d):
    """Evaluator only. One-based body, zero or positive old minimum."""
    gain = (3, 3, 2, 2)[(h - 1) % 4]
    return m + gain * max(0, d - m - (h - 1) % 2) // 3


@unittest.skipUnless(shutil.which("cargo"), "requires Rust")
class Calibration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name) / "measurements"
        subprocess.run(
            ["cargo", "build", "--release", "--bin", "cam-calibrate"], check=True
        )
        cls.exe = (
            Path(os.environ.get("CARGO_TARGET_DIR", "target")) / "release/cam-calibrate"
        )
        cls.command = [sys.executable, "-m", "scripts.marks.calibration", cls.root]
        subprocess.run(cls.command, check=True, capture_output=True)

    def copy(self, short=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        name = "short.tsv" if short else "direct.tsv"
        target = Path(tmp.name) / name
        shutil.copyfile(self.root / name, target)
        return target

    def test_tables_and_all_translated_minima(self):
        tables = []
        for short in (False, True):
            # Each transcript must suffice on its own, without a summary or executable.
            actual = load(self.copy(short).parent, short=short)
            self.assertEqual(actual.dtype, np.uint8)
            expected = np.full((8, 17, 16), 255, dtype=np.uint8)
            for h in range(1, 9):
                reachable = {0, *(oracle(h, 0, d) for d in range(1, 17))}
                for m in range(17):
                    if short or m in reachable:
                        expected[h - 1, m] = [oracle(h, m, d) for d in range(1, 17)]
            np.testing.assert_array_equal(actual, expected)
            tables.append(actual)
        self.assertEqual(np.count_nonzero(tables[0] != 255), 1760)

    def test_reports_and_recorded_observations(self):
        stats = np.loadtxt(
            self.root / "summary.tsv", delimiter="\t", skiprows=1, dtype=int
        )
        self.assertEqual(stats.shape, (16, 8))
        for short, name in enumerate(("direct.tsv", "short.tsv")):
            data = np.loadtxt(self.root / name, delimiter="\t", skiprows=1, dtype=int)
            self.assertEqual(data.shape, ((3288, 136)[short], 7))
            summary = stats[stats[:, 0] == short]
            self.assertEqual(summary[:, 6].sum(), (140922, 7488)[short])
            self.assertEqual(summary[:, 4].sum(), (1646, 72)[short])
            self.assertEqual(summary[:, 5].sum(), len(data))
            np.testing.assert_array_equal(summary[:, 1], np.arange(1, 9))
            for sid in np.unique(data[:, 0]):
                t = data[data[:, 0] == sid, 1:]
                y, ring = t[:2, -1]
                h = 6 - y + (4 if ring else 0)
                self.assertEqual(
                    t[:2].tolist(), [[1, 1, 1, 104, 5, y], [1, 2, 2, 106, 0, ring]]
                )
                self.assertEqual(ring, y if h > 4 else 0)
                idx = (h - 1) % 4
                blanks = 9 if short else (257, 242, 162, 162)[idx]
                paid = 17 if short else (514, 483, 323, 324)[idx]
                cells = 16 if short else (272, 256, 176, 176)[idx]
                self.assertEqual(len(t), paid)
                self.assertEqual(t[-1, 0], blanks)
                if short:
                    self.assertEqual(
                        t[2:, 4].tolist(), [d for d in range(16, 0, -1) if d != 5]
                    )
                    self.assertEqual(t[2:, 3].tolist(), [104, 112] * 7 + [104])
                else:
                    # The repeated fresh D5 and row setup requests all cost tickets.
                    self.assertGreaterEqual(((t[:, 1] == 1) & (t[:, 4] == 5)).sum(), 2)
                    self.assertTrue(np.all(t[2:, 3] == 104))
                removal = 0
                first = {}
                for blank, slot, kind, site, d, reading in t:
                    self.assertEqual(slot, 1 + (blank in first))
                    if kind == 2:
                        continue
                    old = first.get(blank, 0) if site == 104 else 0
                    self.assertEqual(reading, oracle(h, old, d))
                    removal += (reading - old) * (5 if h <= 4 else 13)
                    first[blank] = reading
                self.assertEqual(
                    summary[h - 1].tolist(),
                    [short, h, y, ring, blanks, paid, removal, cells],
                )

    def test_arbitrary_session_handles_and_arrival(self):
        file = self.copy()
        header, *rows = file.read_text().splitlines()
        sessions = {}
        for line in rows:
            key, body = line.split("\t", 1)
            sessions.setdefault(int(key), []).append(body)
        renamed = [
            f"{30001 + i}\t{line}"
            for i, block in enumerate(reversed(list(sessions.values())))
            for line in block
        ]
        file.write_text("\n".join([header, *renamed]) + "\n")
        np.testing.assert_array_equal(load(file.parent), load(self.root))

    def test_bad_evidence(self):
        for short in (False, True):
            file = self.copy(short)
            rows = file.read_text().splitlines()
            for i, col, new in [
                (1, 1, "2"),
                (2, 2, "1"),
                (2, 3, "1"),
                (2, 4, "54"),
                (1, 5, "6"),
                (2, 6, "16"),
                (1, 6, "17"),
                (3, 6, "-1"),
                (3, 6, "0.0"),
                (1, 6, "0"),
                (1, 0, "0"),
            ]:
                with self.subTest(short=short, row=i, column=col):
                    corrupt = rows.copy()
                    cells = corrupt[i].split("\t")
                    cells[col] = new
                    corrupt[i] = "\t".join(cells)
                    file.write_text("\n".join(corrupt) + "\n")
                    with self.assertRaises(ValueError):
                        load(file.parent, short)
            for corrupt in (
                rows[:-1],
                rows + [rows[-1]],
                rows[:2] + rows[3:],
                rows + [rows[1]],
                rows[1:],
                rows + [""],
                rows + ["x\ty"],
            ):
                file.write_text("\n".join(corrupt) + "\n")
                with self.assertRaises(ValueError):
                    load(file.parent, short)

    def test_repeated_five_and_plausible_substitution(self):
        file = self.copy()
        header, *rows = file.read_text().splitlines()
        data = np.array([line.split("\t") for line in rows], dtype=int)
        body = next(
            row[0]
            for i, row in enumerate(data)
            if list(row[1:]) == [1, 1, 1, 104, 5, 3] and data[i + 1, 6] == 0
        )
        index = np.flatnonzero(data[:, 0] == body)
        duplicate = next(i for i in index[2:] if tuple(data[i, 2:6]) == (1, 1, 104, 5))
        np.savetxt(
            file,
            np.delete(data, duplicate, axis=0),
            fmt="%i",
            delimiter="\t",
            header=header,
            comments="",
        )
        with self.assertRaises(ValueError):
            load(file.parent)
        data[duplicate, 6] = 2
        np.savetxt(file, data, fmt="%i", delimiter="\t", header=header, comments="")
        with self.assertRaises(ValueError):
            load(file.parent)
        data[duplicate, 6] = 3
        i = next(
            i
            for i in index
            if data[i, 2] == 2 and data[i, 5] == 16 and data[i - 1, 6] == 10
        )
        data[i, 6] = 13
        np.savetxt(file, data, fmt="%i", delimiter="\t", header=header, comments="")
        self.assertEqual(load(file.parent)[2, 10, 15], 13)
        with self.assertRaises(ValueError):
            verify(file.parent)

    def test_service_rejects_bad_requests_without_hidden_replies(self):
        for wrong in (
            (1, 2, 2, 54, 0),
            (1, 1, 1, 104, 5),
            (1, 2, 2, 106, 5),
            (1, 2, 2, 226, 0),
            (2, 1, 1, 104, 16),
            (1, 3, 2, 106, 0),
            None,
        ):
            with (
                self.subTest(wrong=wrong),
                subprocess.Popen(
                    [self.exe, "collect", "0"],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                ) as proc,
            ):
                handles = struct.unpack("<8I", proc.stdout.read(32))
                self.assertEqual(len(set(handles)), 8)
                token = handles[0]
                initial = struct.pack("<6I", token, 1, 1, 1, 104, 5)
                if wrong is None:
                    bad = struct.pack("<6I", token, 1, 2, 2, 106, 0)[:-1]
                else:
                    bad = struct.pack("<6I", token, *wrong)
                out, _ = proc.communicate(initial + bad, timeout=5)
                self.assertNotEqual(proc.returncode, 0)
                self.assertEqual(out[:24], initial)
                self.assertIn(struct.unpack("<I", out[24:])[0], [2, 3, 4, 5])

    def test_existing_directory_untouched(self):
        expected = {p.name: p.read_bytes() for p in self.root.iterdir()}
        self.assertNotEqual(
            subprocess.run(self.command, check=False, capture_output=True).returncode, 0
        )
        self.assertEqual(
            expected, {p.name: p.read_bytes() for p in self.root.iterdir()}
        )
