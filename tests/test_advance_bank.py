"""Execute a development bank and price the four cap placements by hand."""

import csv
import os
import shutil
import subprocess
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

import numpy as np

from scripts.pairs import advance, layout

SUPPORTS = {
    1,
    2,
    4,
    8,
    16,
    32,
    64,
    128,
    6,
    12,
    17,
    34,
    68,
    96,
    102,
    136,
    192,
    196,
    204,
    238,
    255,
}


def csvrows(path):
    with path.open() as f:
        return [
            {k: int(v) for k, v in row.items()}
            for row in csv.DictReader(f, delimiter="\t")
        ]


def command(name, *args):
    return ["cargo", "run", "--quiet", "--release", "--bin", name, "--", *args]


@unittest.skipUnless(shutil.which("cargo"), "needs Rust")
class Bank(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.dest = cls.root / "examples"
        subprocess.run(
            command("cam-advance", "bank", "development", cls.dest),
            env={**os.environ, "CAM_THREADS": "1"},
            check=True,
        )
        grids = cls.root / "grids"
        subprocess.run(command("cam-advance", "bands", grids), check=True)
        cls.ends, old = layout(subprocess.check_output(command("cam-life", "layout")))
        blocks = (
            np.fromfile(grids / "bands.bin", np.uint8).reshape(-1, 225, 2).astype(int)
        )
        cls.bands = {
            r["goal"]: b
            for r, b in zip(csvrows(grids / "goals.tsv"), blocks, strict=True)
        }
        np.testing.assert_array_equal(old, blocks[900:1620].transpose(0, 2, 1))
        cls.a = csvrows(cls.dest / "a.tsv")
        cls.b = csvrows(cls.dest / "b.tsv")
        cls.traces = defaultdict(list)
        for t in csvrows(cls.dest / "tracks.tsv"):
            cls.traces[t["goal"], t["kind"], t["entry"]].append(t)

    def test_worker_count_and_partial_output(self):
        other = self.root / "repeat"
        subprocess.run(
            command("cam-advance", "bank", "development", other),
            env={**os.environ, "CAM_THREADS": "3"},
            check=True,
        )
        self.assertEqual(
            {p.name for p in other.iterdir()},
            {"a.tsv", "b.tsv", "tracks.tsv", "open.tsv", "effort.tsv"},
        )
        for path in other.iterdir():
            self.assertEqual(path.read_bytes(), (self.dest / path.name).read_bytes())
        for bank, path, threads in [
            ("development", other, "1"),
            ("hello", self.root / "invalid", "2"),
            ("development", self.root / "zero", "0"),
        ]:
            result = subprocess.run(
                command("cam-advance", "bank", bank, path),
                env={**os.environ, "CAM_THREADS": threads},
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            if path != other:
                self.assertFalse(path.exists())

    def test_hand_quartet(self):
        d = {(r["goal"], r["mask"]): r["D"] for r in self.b}
        self.assertTrue({8003, 901, 902, 912, 1102}.issubset({g for g, _ in d}))
        for g in range(2193, 2197):
            self.assertEqual({m for j, m in d if j == g}, SUPPORTS)
            self.assertEqual(sum(d[g, 1 << i] for i in range(8)), 8)
            self.assertEqual(
                1 + sum(d[g, m] for m in (1, 6, 8, 16, 96, 128)), 7 if g == 2193 else 9
            )
            self.assertEqual(d[g, 6], 1 if g == 2193 else 2)
            self.assertEqual(d[g, 96], d[g, 6])
        self.assertEqual(
            (d[8003, 1], d[8003, 16], d[8003, 17], d[8003, 34]), (1, 1, 0, 0)
        )
        for g in (8001, 8002):
            best = -1
            for r in self.a:
                if r["goal"] == g and r["kind"] == 0:
                    masks = {t["mask"] for t in self.traces[g, 0, r["partition"]]}
                    best = max(best, r["D"] + sum(d[8003, m] for m in masks))
            self.assertEqual(best, 3 if g == 8001 else 6)

    def test_first_actions_and_counts(self):
        op = csvrows(self.dest / "open.tsv")
        by_code = defaultdict(dict)
        for r in op:
            if r["goal"] == 901:
                by_code[r["code"]][r["partition"]] = r["D"]
        self.assertEqual(len(by_code[1]), 5)
        self.assertEqual(by_code[0], {0: 0})
        self.assertEqual(by_code[2003][0xF6C648], 1)
        rows = [
            r
            for r in csvrows(self.dest / "effort.tsv")
            if r["goal"] == 901 and r["role"] == 1
        ]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["admitted"], 235)
        self.assertEqual(rows[0]["partitions"], 35)
        self.assertGreater(rows[0]["seconds"], 0)
        self.assertEqual(len([r for r in self.b if r["goal"] == 901]), 21)
        self.assertEqual(sum(len(self.traces[901, 4, m]) for m in SUPPORTS), 49)
        control = {r["kind"]: r for r in self.a if r["goal"] == 901 and r["kind"] > 0}
        self.assertEqual(set(control), {1, 2, 3})
        self.assertEqual(
            [control[1][k] for k in ("first", "next1", "next2", "next3")],
            [2003, 3373, 2688, 63],
        )
        self.assertEqual(
            [
                control[2][k]
                for k in ("first", "next1", "next2", "next3", "I", "O", "probes")
            ],
            [2632, 55, 55, 55, 16, 198, 8],
        )

    def test_reconstruct_every_body_and_every_command_from_geometry(self):
        goals = {901, 970, 1081, 1221, 8001, 8002}
        seconds = {901, 902, 912, 1102, 2193, 2194, 2195, 2196, 8003}
        self.assertEqual(
            {(r["goal"], r["mask"]) for r in self.b},
            {(g, m) for g in seconds for m in SUPPORTS},
        )
        self.assertEqual({r["goal"] for r in self.a}, goals)
        self.assertEqual(
            sorted((r["goal"], r["kind"]) for r in self.a if r["kind"]),
            sorted((g, k) for g in goals for k in (1, 2, 3)),
        )
        options = defaultdict(list)
        for r in csvrows(self.dest / "open.tsv"):
            options[r["goal"], r["partition"]].append(r["D"])
        self.assertEqual(
            {(r["goal"], r["partition"]): r["D"] for r in self.a if not r["kind"]},
            {k: max(v) for k, v in options.items()},
        )
        keys = set()
        for row in self.a + self.b:
            g = row["goal"]
            kind = row.get("kind", 4)
            entry = row["mask"] if kind == 4 else row["partition"]
            prior = entry if kind == 4 else 255
            key = (g, kind, entry)
            self.assertNotIn(key, keys)
            keys.add(key)
            tracks = self.traces[key]
            self.assertEqual(
                [t["body"] for t in tracks], [i + 1 for i in range(8) if prior >> i & 1]
            )
            for field in ("D", "P", "W", "O", "probes"):
                self.assertEqual(sum(t[field] for t in tracks), row[field])
            self.assertEqual(sum(t["steps"] for t in tracks), row["I"])
            readings = sorted({t["y1"] for t in tracks})
            partition = 0
            next_count = len(readings) if row["first"] else 0
            for k in range(next_count + 1, 5):
                self.assertEqual(row[f"next{k}"], 0)
            incomplete = set()
            for t in tracks:
                if t["first"]:
                    opened, _ = advance(
                        self.ends, np.zeros(225, dtype=int), t["body"] - 1, t["first"]
                    )
                    self.assertFalse((opened > self.bands[g][:, 1]).any())
                    if (opened < self.bands[g][:, 0]).any():
                        incomplete.add(t["y1"])
            for t in tracks:
                if t["last"]:
                    self.assertIn(t["y1"], incomplete)
                i = t["body"] - 1
                self.assertEqual(t["first"], row["first"])
                self.assertEqual(
                    t["last"], row["next" + str(1 + readings.index(t["y1"]))]
                )
                z = np.zeros(225, dtype=int)
                survivors = tracks
                commands = (t["first"], t["last"])
                self.assertEqual(sum(c > 0 for c in commands), t["steps"])
                self.assertEqual(sum(0 < c <= 225 for c in commands), t["probes"])
                for step, c in enumerate(commands, 1):
                    if not c:
                        self.assertEqual(t[f"y{step}"], 0)
                        self.assertEqual(t[f"m{step}"], 0)
                        self.assertLess(t["steps"], step)
                        continue
                    self.assertTrue(
                        all(j["first" if step == 1 else "last"] == c for j in survivors)
                    )
                    z, y = advance(self.ends, z, i, c)
                    self.assertEqual(t[f"y{step}"], y)
                    survivors = [u for u in survivors if u[f"y{step}"] == y]
                    self.assertEqual(
                        t[f"m{step}"], sum(1 << (u["body"] - 1) for u in survivors)
                    )
                self.assertEqual(
                    t["mask"], sum(1 << (u["body"] - 1) for u in survivors)
                )
                partition |= (min(u["body"] for u in survivors) - 1) << (3 * i)
                low, high = self.bands[g].T
                self.assertFalse((z > high).any())
                self.assertEqual(t["V"], 0)
                self.assertEqual(t["W"], int(np.maximum(low - z, 0).sum()))
                self.assertEqual(t["O"], int(np.maximum(z - low, 0).sum()))
                self.assertEqual(t["P"], int((z >= low).all()))
                self.assertEqual(t["D"], int(all(u["P"] for u in survivors)))
            if kind != 4:
                self.assertEqual(partition, entry)
        self.assertEqual(keys, set(self.traces))
