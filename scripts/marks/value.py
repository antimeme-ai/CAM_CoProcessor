"""What the existing A planners can earn from B's 21 predicted counts."""

from dataclasses import dataclass
from math import lcm
from pathlib import Path

import numpy as np

from scripts.advance.data import COLUMNS, MASKS, MEMBER, SIZE, locate, require, same

from .contact import RADIUS_INDEX, _first, patterns

BASE = Path(__file__).resolve().parents[2] / "docs/results"
ACTIVE = np.array([0, 1, 2, 4, 5, 6, 7])
_SIX = locate(MASKS, COLUMNS)
_EXTRA = locate(MASKS, 96)


def fit_rows():
    """Only for reselecting A trees during independent physical checks."""
    from scripts.advance.prices import Rows

    raw = (BASE / "advance/311.bin").read_bytes()
    require(raw[:8] == b"CAMADV01", "price header")
    a = np.frombuffer(raw, "<u4", count=104, offset=44).reshape(8, 13)
    rows = Rows(a[:, 0], a[:, 1:])
    same(np.flatnonzero(rows.active), ACTIVE, "active prices")
    return rows


def columns():
    """Read only the eight projection rows, ignoring the old B descriptors."""
    with (BASE / "advance/geometry.bin").open("rb") as f:
        require(f.read(12) == b"CAMGEO01\x40\x02\xfc\x05", "fitting geometry")
        packed = f.read(208)
    a = np.frombuffer(packed, "<u2").reshape(8, 13).astype(np.int64)
    same(a[3], np.zeros(13), "inactive code")
    return a[ACTIVE]


def matrix_scores(counts, scale=1, projection=None, population=768):
    """Absolute fitting values in integral units of 1/scale.

    Even a physically impossible Direct estimate pays each leaf exactly once.
    Its uncertainty cost can be negative.
    """
    require(
        isinstance(scale, (int, np.integer))
        and scale in (1, 1024)
        and isinstance(population, (int, np.integer))
        and 0 < population <= 1_000_000,
        "price scale",
    )
    scale, population = int(scale), int(population)
    require(
        counts.ndim == 2
        and counts.shape[1] == 21
        and counts.dtype.kind in "iu"
        and np.all((0 <= counts) & (counts <= SIZE * scale)),
        "invalid declaration counts",
    )
    c = columns() if projection is None else projection
    require(c.shape == (7, 13) and c.dtype == np.int64, "price columns")
    one = counts[:, SIZE == 1].astype(np.int64)
    gap = one @ MEMBER.T - counts.astype(np.int64)
    loss = gap[:, _SIX].copy()
    loss[:, 0] += gap[:, _EXTRA]
    return (
        one.sum(axis=1, keepdims=True) * population
        + scale * c[:, 0]
        - loss @ c[:, 1:].T
    )


def codes(scores):
    require(
        scores.ndim == 2 and scores.shape[1] == 7 and np.all(np.isfinite(scores)),
        "invalid scores",
    )
    return ACTIVE[scores.argmax(axis=1)]


def rounded(fractions):
    require(
        fractions.ndim == 2
        and fractions.shape[1] == 21
        and np.isfinite(fractions).all(),
        "invalid fractions",
    )
    return np.rint(np.clip(fractions, 0, 1) * 1024).astype(np.int64) * SIZE


class NoSpread(ValueError):
    """The score data contain no usable contrast."""


def normalized(values, w):
    require(values.shape == (len(w), 7) and np.all(w > 0), "score dimensions")
    v = values.astype(np.float64) - values[:, :1].astype(np.float64)
    v -= v.mean(axis=1, keepdims=True)
    spread = np.sqrt(np.average((v * v).mean(axis=1), weights=w))
    if not (spread > 0 and np.isfinite(spread)):
        raise NoSpread("zero or invalid score RMS")
    return (v / spread).astype(np.float32)


def weights(batch):
    """Small integral masses for equal panels, then groups, then drawings."""
    den = np.empty(len(batch.ids), np.int64)
    for panel in np.unique(batch.panel):
        where = batch.panel == panel
        _, back, n = np.unique(
            batch.group[where], return_inverse=True, return_counts=True
        )
        den[where] = len(n) * n[back]
    return lcm(*map(int, np.unique(den))) // den


def key(c, kind=0):
    if kind == 0:
        n = len(c.bits)
        return np.column_stack(
            (16 * c.bits.reshape(n, 238), c.caps.reshape(n, 14), c.needs)
        ).astype(np.int16)
    if kind == 1:
        return c.features.astype(np.int16)
    if kind == 2:
        return np.column_stack((c.features, c.wide_only)).astype(np.int16)
    raise ValueError("unknown geometry key")


def inputs(c):
    return key(c).astype(np.float32) / 16


@dataclass(frozen=True)
class Neighbors:
    total: np.ndarray
    mass: np.ndarray
    distance: np.ndarray
    keys: np.ndarray
    drawings: np.ndarray


def nearest(x, values, w, query):
    """Preserve every tied row and its original mass before choosing the price."""
    require(
        x.ndim == query.ndim == 2
        and x.shape[1] == query.shape[1]
        and x.dtype == query.dtype == np.int16
        and len(x) > 0
        and len(query) > 0
        and x.min() >= 0
        and query.min() >= 0
        and values.shape == (len(x), 7)
        and values.dtype.kind in "iu"
        and w.shape == (len(x),)
        and w.dtype.kind in "iu"
        and w.min() > 0,
        "neighbor arrays",
    )
    distinct, back, n = np.unique(x, axis=0, return_inverse=True, return_counts=True)
    back = back.ravel()
    total = np.zeros((len(distinct), 8), np.int64)
    np.add.at(
        total,
        back,
        np.column_stack((values.astype(np.int64), np.ones(len(x), np.int64)))
        * w.astype(np.int64)[:, None],
    )
    targets, rows = np.unique(query, axis=0, return_inverse=True)
    rows = rows.ravel()
    retrieved = np.empty((len(targets), 11), np.int64)
    for start in range(0, len(targets), 32):
        sl = slice(start, start + 32)
        d = np.abs(distinct[None, :, :] - targets[sl, None, :]).sum(
            axis=2, dtype=np.int32
        )
        nearest = d.min(axis=1)
        accept = (d == nearest[:, None]).astype(np.int64)
        retrieved[sl, :8] = accept @ total
        retrieved[sl, 8] = nearest
        retrieved[sl, 9] = accept.sum(axis=1)
        retrieved[sl, 10] = accept @ n
    got = retrieved[rows]
    return Neighbors(got[:, :7], *got[:, 7:].T)


def _address(pattern, t):
    # The first endpoint gives the measured y. Index only by its value,
    # registration and the local six bits, then store all 16 second requests.
    y = np.take_along_axis(
        t[..., 3:10], (np.arange(112) // 16)[None, None, :, None], axis=-1
    )
    y = y.reshape(len(t), 8, 7, 16, 1)
    return (
        np.arange(8)[None, :, None, None, None],
        pattern[:, RADIUS_INDEX][:, :, :, None, :],
        y,
    )


@dataclass(frozen=True)
class Local:
    data: np.ndarray
    substitute: np.ndarray

    @classmethod
    def fit(cls, bits, t, u):
        p = patterns(bits)
        require(
            t.shape == (len(p), 8, 112, 17)
            and u.shape == (len(p), 8, 112, 112, 4)
            and t.dtype == u.dtype == np.uint8
            and t.max() <= 16
            and u.max() <= 16,
            "local fitting records",
        )
        data = np.full((8, 64, 17, 16, 4), 255, np.uint8)
        at = _address(p, t)
        records = u.reshape(len(p), 8, 7, 16, 7, 16, 4)
        data[at] = records
        same(data[at], records, "different answers at identical local key")
        substitute = np.empty((2, 64), np.uint8)
        for r in range(2):
            present = np.unique(p[:, r]).tolist()
            for candidate in range(64):
                substitute[r, candidate] = min(
                    present, key=lambda j: ((j ^ candidate).bit_count(), j)
                )
        return cls(data, substitute)

    def answers(self, bits, t):
        p = patterns(bits)
        _first(bits, t)
        use = self.substitute[np.arange(2)[None, :, None, None], p]
        answer = self.data[_address(use, t)]
        require(answer.max() <= 16, "unobserved registration or depth")
        return answer.reshape(len(p), 8, 112, 112, 4), use != p
