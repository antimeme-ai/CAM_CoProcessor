"""Physical B trials from original bands. Use after releasing forecasts."""

import os
import subprocess
from pathlib import Path

import numpy as np


def solve(ids, grid, output, threads=1):
    """Write an Advance-format B bank to a new directory.

    Each goal uses all 21 priors and 49 individual trials. No generator,
    learned model, price, inferred contact or calibration enters this call.
    """
    ids = np.asarray(ids)
    grid = np.asarray(grid)
    if (
        ids.ndim != 1
        or not 1 <= ids.size <= 20_000
        or ids.dtype.kind not in "iu"
        or ids.min() < 1
        or ids.max() > 0xFFFF_FFFF
        or np.any(ids[1:] <= ids[:-1])
    ):
        raise ValueError("expected 1 to 20000 increasing positive uint32 IDs")
    if (
        grid.dtype != np.uint8
        or grid.shape != (ids.size, 225, 2)
        or np.any(grid[..., 0] > grid[..., 1])
        or grid[..., 1].max() > 16
        or not grid[..., 0].any(axis=1).all()
    ):
        raise ValueError("invalid or empty drawing bands")
    if type(threads) is not int or not 1 <= threads <= 256:
        raise ValueError("expected 1 to 256 workers")

    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    records = np.empty((len(ids), 454), np.uint8)
    records[:, :4] = (
        np.ascontiguousarray(ids, dtype="<u4").view(np.uint8).reshape(-1, 4)
    )
    records[:, 4:] = grid.reshape(-1, 450)
    exe = Path(os.environ.get("CARGO_TARGET_DIR", "target")) / "release/cam-advance"
    subprocess.run(
        [exe, "drawn", output],
        input=records.tobytes(),
        env={**os.environ, "CAM_THREADS": str(threads)},
        check=True,
    )
