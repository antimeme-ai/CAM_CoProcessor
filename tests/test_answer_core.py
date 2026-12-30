"""Exercise the browser's exact numerical programs under Node."""

import os
import shutil
import struct
import subprocess
import tempfile
import unittest
import zlib
from pathlib import Path

import numpy as np

from scripts.advance.data import table
from scripts.answer import payload
from scripts.marks.forecast import Answer, Questions, comparison
from scripts.workbench import build
from scripts.workbench.protocol import EXE, drawn

SCRIPTS = Path("scripts/answer")
ROOT = Path("docs/results/marks")


@unittest.skipUnless(
    shutil.which("node") and shutil.which("cargo"), "needs the local searches"
)
class Numerics(unittest.TestCase):
    def test_nodes(self):
        subprocess.run(
            ["cargo", "build", "--release", "--bin", "cam-marks"], check=True
        )
        program = "\n".join(
            [
                "globalThis.self=globalThis;",
                Path("scripts/workbench/worker.js").read_text(),
                build.physical_source(),
                *(
                    (SCRIPTS / f"{name}.js").read_text()
                    for name in ("commands", "archive", "menu", "branch")
                ),
                Path("tests/answer_core.js").read_text(),
            ]
        )
        if path := os.environ.get("CAM_ANSWER_RAW"):
            raw = Path(path).read_bytes()
        else:
            raw = payload.prepare(threads=6)
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            script = base / "check.cjs"
            script.write_text(program)
            samples = [
                *((12052, 411, 5, 35, 82, 3, v) for v in range(17)),
                (249795, 111, 3, 50, 69, 0, 1),
                (10945, 111, 5, 81, 6, 0, 1),
                (12052, 11, 5, 35, 83, 2, 2),
                (12051, 411, 1, 1, 1, 0, 16),
                (12053, 411, 8, 112, 112, 1, 0),
                (12054, 411, 7, 112, 1, 2, 15),
                (10320, 11, 3, 1, 112, 3, 9),
                (10064, 111, 5, 35, 1, 3, 0),
            ]
            batch = comparison()
            q = Questions(batch.grid)
            positions = table(ROOT / "learned/matrices.tsv", 2)
            models = {
                i: Answer.read(
                    ROOT / ("learned" if i > 11 else "references") / f"answers/{i}.npz"
                )
                for i in [411, 111, 11]
            }
            # Recheck every offered unmodified winner via one native batch per model.
            select = np.flatnonzero(batch.panel != 4)
            for k, model in models.items():
                request = (
                    struct.pack("<3I", 1, len(model.t), len(select))
                    + model.t.tobytes()
                    + model.u.tobytes()
                    + positions[select, 1].astype("<u4").tobytes()
                    + q.caps[select].tobytes()
                    + q.needs[select].tobytes()
                )
                reply = subprocess.check_output(
                    [EXE.with_name("cam-marks")], input=request
                )
                (base / f"{k}.bin").write_bytes(request + reply)
            with (base / "cases.bin").open("wb") as f:
                for b, k, h, a, c, field, v in samples:
                    i = int(np.searchsorted(batch.ids, b))
                    j = positions[i, 1]
                    x = models[k]
                    t, u = x.t[[j, j]], x.u[[j, j]]
                    u[1, h - 1, a - 1, c - 1, field] = v
                    request = (
                        struct.pack("<3I", 1, 2, 2)
                        + t.tobytes()
                        + u.tobytes()
                        + struct.pack("<2I", 0, 1)
                        + q.caps[i].tobytes() * 2
                        + q.needs[i].tobytes() * 2
                    )
                    reply = subprocess.check_output(
                        [EXE.with_name("cam-marks")], input=request
                    )
                    f.write(struct.pack("<IH5B", b, k, h, a, c, field, v))
                    f.write(request)
                    f.write(reply)
                    f.write(drawn(3929, b, batch.grid[i].tobytes()))
            result = subprocess.check_output(
                ["node", script, base, payload.IDENTITY], input=zlib.compress(raw, 1)
            )
            self.assertEqual(result, b"5880 970 25 17 2\n")
