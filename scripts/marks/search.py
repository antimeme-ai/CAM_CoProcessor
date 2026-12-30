"""Numeric interface to the standalone declaration forecaster."""

import os
import struct
import subprocess
from dataclasses import dataclass

import numpy as np

from scripts.advance.data import require


@dataclass(frozen=True)
class Plans:
    """Rows in prior order. Stop=0, cuts=1..112, probes=113..115."""

    rows: np.ndarray

    @property
    def count(self):
        return self.rows[:, :, 0]

    @property
    def first(self):
        return self.rows[:, :, 1]

    @property
    def next(self):
        return self.rows[:, :, 2:]


def _run(op, m, n, arrays, threads, size):
    require(isinstance(threads, int) and 1 <= threads <= 256, "worker count")
    require(1 <= n <= 200000, "number of drawings")
    header = struct.pack("<III", op, m, n)
    data = b"".join([header] + [a.tobytes() for a in arrays])
    run = subprocess.run(
        [os.environ.get("CAM_MARKS", "target/release/cam-marks")],
        env={**os.environ, "CAM_THREADS": str(threads)},
        input=data,
        capture_output=True,
        check=False,
    )
    require(run.returncode == 0, run.stderr.decode(errors="replace").strip())
    require(len(run.stdout) == n * size, "truncated plan")
    return np.frombuffer(run.stdout, np.uint8)


def menu(t, u, caps, needs, index=None, *, central=False, missing=False, threads=1):
    m, n = len(t), len(caps)
    require(
        1 <= m <= 512 and t.shape == (m, 8, 112, 17) and u.shape == (m, 8, 112, 112, 4),
        "mark arrays",
    )
    require(caps.shape == (n, 2, 7) and needs.shape == (n, 2), "limits")
    require(all(a.dtype == np.uint8 for a in (t, u, caps, needs)), "mark storage")
    index = np.arange(n) if index is None else np.asarray(index)
    require(
        index.shape == (n,)
        and index.dtype.kind in "iu"
        and np.all((0 <= index) & (index < m)),
        "matrix index",
    )
    raw = _run(
        (2 if central else 1) + (4 if missing else 0),
        m,
        n,
        [t, u, index.astype("<u4"), caps, needs],
        threads,
        210,
    )
    return Plans(raw.reshape(n, 21, 10))


@dataclass(frozen=True)
class FullPlans(Plans):
    """Literal physical action codes. Primary counts only break ties here."""

    effort: np.ndarray


def _physical(grid, table):
    from .contact import _response

    _response(table)
    require(grid.dtype == np.uint8 and grid.shape == (len(grid), 225, 2), "band array")


def full(grid, table, *, threads=1):
    """Study 32 with measured R. Work counts precede the twenty-one plans."""
    _physical(grid, table)
    raw = _run(3, 0, len(grid), [table, grid], threads, 436).reshape(len(grid), 436)
    return FullPlans(
        raw[:, 16:].view("<u2").reshape(-1, 21, 10), raw[:, :16].view("<u4")
    )


def named(grid, table, actions, *, threads=1):
    """A named cut and one response on the same body, before admission.

    Each record contains (fits, meets lower bounds, reading) twice, then the second
    cut's old and new minima. The latter two fields are zero for probe/stop.
    An imagined finish after a refused cut is never a physical pass.
    """
    _physical(grid, table)
    require(
        actions.shape == (len(grid), 2)
        and actions.dtype.kind in "iu"
        and np.all((0 <= actions) & (actions <= 11185)),
        "command pair",
    )
    raw = _run(4, 0, len(grid), [table, grid, actions.astype("<u2")], threads, 64)
    return raw.reshape(-1, 8, 8)
