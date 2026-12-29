"""Enumerate the complete edit sets defined in docs/EFFECTIVE.md."""

from dataclasses import dataclass
from enum import IntEnum

import numpy as np

from scripts.advance.data import Fold, require, same
from scripts.advance.footprints import HIT

_sites = np.arange(225)
_x, _y = _sites % 25, _sites // 25
_DWELL = np.array(
    [
        (_x - x) ** 2 + (_y - y) ** 2 <= r * r
        for y in range(2, 7)
        for x in range(2, 23)
        for r in (1, 2)
    ]
)
_COVERED = _DWELL.any(axis=0)
_WITNESS = (_x - 4) ** 2 + (_y - 4) ** 2 <= 4
_I, _J = np.triu_indices(225, k=1)
_CORNERS = np.array(
    [(0, v, 200, w) for v in range(1, 17) for w in range(v + 1, 17)], np.uint8
)


def _pads(mask):
    """Repeat one index so that all row minima can be taken together."""
    width = mask.sum(axis=1).max()
    return np.array(
        [np.pad(d, (0, width - len(d)), mode="edge") for d in map(np.flatnonzero, mask)]
    )


_SWEEPS = _pads(HIT.reshape(-1, 225))


def _limits(grid):
    require(grid.shape == (225, 2) and grid.dtype.kind in "iu", "band shape")
    lo, u = grid.T
    require(np.all((lo >= 0) & (lo <= u) & (u <= 16)), "band values")
    m = np.where(_DWELL, u, 17)
    caps = m.min(axis=1, keepdims=True)
    return np.where(_DWELL, caps, 0).max(axis=0), m == caps


def effective(grid):
    """Largest covering dwell minimum E, which may fall below demand."""
    return _limits(grid)[0]


def audit(goals):
    g = goals.grid
    e = np.stack(list(map(effective, g)))
    lo, u = g.transpose(2, 0, 1)
    view = g.copy()
    reduced = view[:, :, 1] = np.maximum(e, lo)
    require(np.all(reduced <= u), "ceiling relaxed")
    for start in range(0, len(g), 64):
        sl = slice(start, start + 64)
        same(
            u[sl][:, _SWEEPS].min(axis=2),
            reduced[sl][:, _SWEEPS].min(axis=2),
            "swept cap changed",
        )

    def distinct(v):
        return len(np.unique(v.reshape(len(v), -1), axis=0))

    require(distinct(view) == len(g), "original goals merged")
    rows = []
    for fold in Fold:
        take = goals.info[:, 1] == fold
        changed = (reduced != u)[take]
        impossible = (lo > e)[take]
        positive = u[take] > 0
        rows.append(
            (
                fold,
                take.sum(),
                changed.any(axis=1).sum(),
                changed.sum(),
                impossible.any(axis=1).sum(),
                distinct(view[take]),
                impossible.sum(),
                positive.sum(),
                (positive & (e[take] == 0)).sum(),
                (16 - lo[take]).sum(),
            )
        )
    return np.array(rows, dtype=np.int64)


class Kind(IntEnum):
    UNCOVERED = 1
    PROTECTED = 2
    WITNESS_UP = 3
    WITNESS_DOWN = 4
    OPTIONAL_UP = 5
    OPTIONAL_DOWN = 6
    REQUIRED_UP = 7
    REQUIRED_DOWN = 8
    EXCHANGE = 9
    CORNERS = 10
    WITNESSES = 11
    MIXED = 12
    WORK = 13
    REQUIRED = 14

    @property
    def rule(self):
        if self < Kind.EXCHANGE:
            return 1
        if self == Kind.EXCHANGE:
            return 2
        if self == Kind.CORNERS:
            return 3
        return 4

    @property
    def orientations(self):
        return 1 if self < Kind.CORNERS else 2


@dataclass
class Edits:
    kind: Kind
    slots: np.ndarray  # [cases, orientations, 4], bytes (i,v,j,w)


def groups(grid):
    """Generate edits of originals with all uncovered sites protected."""
    e, minimizers = _limits(grid)
    lo, u = grid.T
    require(not u[~_COVERED].any(), "original uncovered sites must be protected")
    count = minimizers.sum(axis=1)
    unique = minimizers[count == 1]
    fixed = unique.any(axis=0)
    out = []

    def add(kind, rows):
        if not len(rows):
            return
        if kind.orientations == 1:
            block = rows[:, None, :]
        else:
            block = np.stack([rows, rows[:, [0, 3, 2, 1]]], axis=1)
        out.append(Edits(kind, block.astype(np.uint8)))

    # Sites which alone limit a dwell cannot be raised. C is the lower
    # endpoint of the remaining interval of acceptable replacement values.
    v = np.arange(17)
    low = np.maximum(lo, e)[:, None]
    high = np.where(fixed, u, 16)[:, None]
    i, v = np.nonzero((v >= low) & (v <= high) & (v != u[:, None]))
    single = np.column_stack((i, v, np.full_like(i, 255), np.zeros_like(i)))
    category = np.select(
        [~_COVERED[i], u[i] == 0, lo[i] > 0, _WITNESS[i]], [1, 2, 7, 3], default=5
    ) + (v < u[i])
    for k in range(1, 9):
        add(Kind(k), single[category == k])

    # In a swap a site unique at the lower ceiling may release a minimum.
    # This is harmless exactly when the other site restores that minimum.
    # For each raised site store the intersection of its affected discs.
    permits = np.ones((225, 225), bool)
    np.logical_and.at(permits, unique.argmax(axis=1), _DWELL[count == 1])
    unequal = (lo[_I] == lo[_J]) & (u[_I] != u[_J])
    i, j = _I[unequal], _J[unequal]
    reverse = u[i] > u[j]
    a, b = np.where(reverse, j, i), np.where(reverse, i, j)
    ok = (e[b] <= u[a]) & permits[a, b]
    add(Kind.EXCHANGE, np.column_stack((i, u[j], j, u[i]))[ok])
    add(Kind.CORNERS, _CORNERS)

    # Raising both releases a minimum if they are its only two minimizers.
    free = np.flatnonzero((~fixed) & (u > 0) & (u <= 14))
    left, right = np.triu_indices(len(free), k=1)
    i, j = free[left], free[right]
    tied = minimizers[count == 2]
    ok = (lo[i] == lo[j]) & ~(tied[:, i] & tied[:, j]).any(axis=0)
    i, j = i[ok], j[ok]
    h = np.maximum(u[i], u[j])
    active = np.column_stack((i, h + 1, j, h + 2))
    nw = _WITNESS[i].astype(int) + _WITNESS[j]
    for k in range(3):
        add(Kind(11 + k), active[(lo[i] == 0) & (nw == 2 - k)])
    add(Kind.REQUIRED, active[lo[i] > 0])
    return out
