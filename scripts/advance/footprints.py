"""Explicit descriptors and an independent two-component declaration solver."""

from dataclasses import dataclass

import numpy as np

from .data import MASKS, require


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

_BIT = 1 << np.arange(8)
_WIDTH = np.arange(8) // 4
_GAIN = 3 - np.arange(8) // 2 % 2
_LOSS = np.arange(8) % 2
FRESH = _GAIN * (np.arange(1, 17)[:, None] - _LOSS) // 3
_COUNT = np.array([i.bit_count() for i in range(256)])
_GROUPS = np.zeros((16, 4), int)
for j, row in enumerate(FRESH):
    for i, y in enumerate(np.unique(row)):
        _GROUPS[j, i] = _BIT[row == y].sum()


def components(g):
    """Connected positive-upper regions containing required sites, left first."""
    require(
        g.shape == (225, 2)
        and g.dtype.kind in "iu"
        and np.all(g[:, 0] <= g[:, 1])
        and g.max() <= 16
        and g.min() >= 0,
        "bands",
    )
    free = set(np.flatnonzero(g[:, 1]).tolist())
    groups = []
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
        if g[stack, 0].any():
            groups.append(np.array(stack))
    require(1 <= len(groups) <= 2, "requires one or two work components")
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


def _rule(g):
    p, *rest = patches(g)
    fit = p.fits
    common = fit.all(axis=1).any()
    separate = fit.any(axis=0).all() and not common
    if not (common or separate):
        return 2
    t = int(p.needs.max())
    # Some sites can have a high cap without belonging to a legal stroke.
    e = g[components(g)[0], 1].max() > t
    b = 0
    if rest:
        other = rest[0]
        fit = other.fits
        if fit[:, 0].any() and not fit[:, 1].any():
            b = 4
        elif other.needs.max() == 1:
            b = 3
        else:
            b = 1 if fit.all(axis=1).any() else 2
    if common and b == 1:
        return 5
    if b in (1, 2):
        if t >= 12:
            return 6
        if t == 3 and e:
            return 1
        return 4 if t % 2 and not e else 0
    if separate and b == 3:
        return 1 if t < 12 else 6
    if separate and b == 0 and t in (12, 14):
        return 3 if t == 12 else 6
    return 2


def rule(grids):
    return np.array([_rule(g) for g in grids], dtype=np.int64)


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


def _actions(p):
    # Remove a signature if another covers at least those widths and never
    # tightens a cap. Dominance is valid only for the declaration count.
    sig = np.unique(np.column_stack((p.cap, p.cover)), axis=0)
    sig = sig[sig[:, :2].any(axis=1)]
    dominate = (sig[:, None] >= sig[None, :]).all(axis=2)
    sig = sig[dominate.sum(axis=0) == 1]
    y = FRESH[None, :, :]
    allowed = (y <= sig[:, None, _WIDTH]) @ _BIT
    passed = ((y >= p.needs.max()) & (sig[:, None, 2 + _WIDTH] != 0)) @ _BIT
    return allowed.ravel(), passed.ravel(), np.tile(_GROUPS, (len(sig), 1))


def _order(first, last):
    ok, hit, groups = first
    ok2, hit2, groups2 = last
    best = np.zeros(len(MASKS), np.int64)
    work = np.array([len(MASKS) * len(ok), 0, 0, 0, 0, 0], np.int64)
    if not len(ok) or not len(ok2):
        return best, work
    i, j = np.nonzero((MASKS[:, None] & ~ok) == 0)
    m = MASKS[i, None] & groups[j]
    passed = m & hit[j, None]
    work[1] = len(i)
    # A branch with no possible success cannot declare. All its members
    # remain present in any other branch that does have a possible success.
    live = passed != 0
    work[2] = live.sum() * len(ok2)
    states, back = np.unique((m * 256 + passed)[live], return_inverse=True)
    mask = (states // 256)[:, None]
    success = (states % 256)[:, None]
    legal = (mask & ~ok2) == 0
    both = success & hit2
    final = mask[:, :, None] & groups2
    qualifies = (final & ~both[:, :, None]) == 0
    second = (_COUNT[final] * qualifies).sum(axis=2)
    value = np.where(legal, second, 0).max(axis=1)
    earned = np.zeros_like(m)
    earned[live] = value[back]
    np.maximum.at(best, i, earned.sum(axis=1))
    work[3] = len(states) * len(ok2)
    work[4] = legal.sum()
    work[5] = np.count_nonzero((m != passed) & live)
    return best, work


def disconnected(grid):
    """21 exact primary outcomes plus effort. No candidate can carry stock across patches."""
    p = patches(grid)
    require(len(p) == 2, "fresh-contact solver requires two disconnected jobs")
    a, b = map(_actions, p)
    x, left = _order(a, b)
    y, right = _order(b, a)
    return np.maximum(x, y), left + right
