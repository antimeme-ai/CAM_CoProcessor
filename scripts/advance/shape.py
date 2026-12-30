"""Finite segment footprints and band descriptors, independent of responses."""

from dataclasses import dataclass

import numpy as np


def _paths():
    sites = np.arange(225)
    x, y = sites % 25, sites // 25
    inside = sites[(x >= 2) & (x <= 22) & (y >= 2) & (y <= 6)]
    paths = []
    dist = []
    for a in inside:
        for b in inside[inside >= a]:
            if x[a] != x[b] and y[a] != y[b]:
                continue
            if (x[b] - x[a]) + (y[b] - y[a]) > 4:
                continue
            paths.append((a, b))
            d = np.abs(x - np.clip(x, x[a], x[b])) + np.abs(y - np.clip(y, y[a], y[b]))
            dist.append(d)
    return np.array(paths), np.array(dist)[:, None, :] <= np.array([1, 2])[:, None]


END, HIT = _paths()
# Use a list padded by repeating each start, for minima only.
_FOOT = np.broadcast_to(
    END[:, 0, None, None], (len(END), 2, int(HIT.sum(axis=2).max()))
).copy()
for i, r in np.ndindex(HIT.shape[:2]):
    at = np.flatnonzero(HIT[i, r])
    _FOOT[i, r, : len(at)] = at


def islands(occupied):
    """Four-connected components, without wrapping at the ends of rows."""
    free = set(np.flatnonzero(occupied).tolist())
    while free:
        stack = [free.pop()]
        for i in stack:
            for n in (
                i - 25,
                i + 25,
                i - 1 if i % 25 else -1,
                i + 1 if i % 25 != 24 else -1,
            ):
                if n in free:
                    stack.append(n)
                    free.remove(n)
        yield np.array(stack)


def components(g):
    """Connected positive-upper regions containing required sites, left first."""
    if not (
        g.shape == (225, 2)
        and g.dtype.kind in "iu"
        and np.all(g[:, 0] <= g[:, 1])
        and g.max() <= 16
        and g.min() >= 0
    ):
        raise ValueError("bands")
    groups = [part for part in islands(g[:, 1]) if g[part, 0].any()]
    if not 1 <= len(groups) <= 2:
        raise ValueError("requires one or two work components")
    return sorted(groups, key=lambda a: ((a % 25).min(), a.min()))


@dataclass
class Patch:
    paths: np.ndarray
    cap: np.ndarray
    hits: np.ndarray
    needs: np.ndarray

    @property
    def cover(self):
        return self.hits.all(axis=2)

    @property
    def fits(self):
        return self.cover & (self.cap > 0)


def patches(g):
    out = []
    for sites in components(g):
        mark = sites[g[sites, 0] > 0]
        member = np.zeros(225, bool)
        member[sites] = True
        paths = np.flatnonzero(member[END[:, 0]])
        hi = np.where(member, g[:, 1], 0)
        cap = hi[_FOOT[paths]].min(axis=2)
        out.append(Patch(paths, cap, HIT[paths][:, :, mark], g[mark, 0]))
    return out


def features(grids):
    out = np.zeros((len(grids), 98), np.int32)
    depths = np.arange(1, 17)
    for i, g in enumerate(grids):
        for j, p in enumerate(patches(g)):
            out[i, 96 + j] = p.needs.sum()
            gain = p.hits @ np.minimum(p.needs[:, None], depths)
            gain[p.cap[:, :, None] < depths] = 0
            f = out[i, 48 * j : 48 * (j + 1)].reshape(16, 3)
            f[:, :2] = gain.max(axis=0, initial=0).T
            f[:, 2] = gain.min(axis=1).max(axis=0, initial=0)
    return out
