"""Independent post-release inspection of every two-action small-menu history.

Only the prior order is shared with the solver. Derive contacts from raw
drawings and use literal stocks, including for hypothetical rejected actions.
"""

from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from scripts.advance.data import MASKS

_PRIOR, _BODY = np.nonzero((MASKS[:, None] >> np.arange(8)) & 1)
_SIZE = np.bincount(_PRIOR)
_START = np.cumsum(_SIZE) - _SIZE
_SLOT = np.repeat(np.arange(7), 16)
_REQUEST = np.r_[np.tile(np.arange(1, 17), 7), 0, 0, 0]


@dataclass(frozen=True)
class Counts:
    """Signed [drawing,prior] totals, giving one unit to each eligible member."""

    proposals: np.ndarray
    first: np.ndarray
    completed: np.ndarray
    admitted: np.ndarray
    reachable: np.ndarray

    @property
    def stopped(self):
        return self.admitted - self.reachable

    @property
    def individual(self):
        return self.admitted[:, _SIZE == 1].sum(axis=1)

    @property
    def individual_reachable(self):
        return self.reachable[:, _SIZE == 1].sum(axis=1)


@dataclass(frozen=True)
class Report(Counts):
    """All 115 actions. The nested counts use only the 112 cuts at both steps."""

    cuts: Counts


def _paths(high, low):
    # Endpoints are consecutive centers for a sweep. Sort on the drawing,
    # since reversing one would also change the sample site.
    paths = [(104, 104)]
    for s in (high, low):
        y, x = divmod(s, 25)
        if y != 4:
            dx, dy = 0, 1 if y < 4 else -1
        else:
            dx, dy = (1 if x < 14 else -1), 0
        centers = []
        for i in (1, 2):
            u, v = x + i * dx, y + i * dy
            if not (2 <= u <= 22 and 2 <= v <= 6):
                raise ValueError("contact center off lattice")
            pos = v * 25 + u
            centers.append(pos)
            paths.append((pos, pos))
        paths.append(tuple(sorted(centers)))
    if len(set(paths)) != 7:
        raise ValueError("duplicate contact")
    positions = np.arange(225)

    def distance(s):
        return (positions % 25 - s % 25) ** 2 + (positions // 25 - s // 25) ** 2

    distances = np.stack([np.minimum(distance(a), distance(b)) for a, b in paths])
    discs = distances[None] <= np.array([1, 4])[:, None, None]
    points = np.array([high, low, 106] + [b for _, b in paths])
    return discs, points


def _apply(z, areas, h):
    """Each input stock receives every command on a separate copy."""
    touched = np.zeros((115, 225), bool)
    touched[:112] = areas[_SLOT]
    old = np.where(touched, z[:, None, :], 255).min(axis=2).astype(np.int16)
    old[:, 112:] = 0
    gain = (3, 3, 2, 2)[h % 4]
    floor = old + gain * np.maximum(0, _REQUEST - old - h % 2) // 3
    return np.maximum(z[:, None, :], floor.astype(np.uint8)[..., None] * touched)


def _stocks(discs, points):
    """Keep the original site order for the full band inspection."""
    first = np.empty((8, 115, 225), np.uint8)
    final = np.empty((8, 115, 115, 225), np.uint8)
    mark = np.empty((8, 115, 17), np.uint8)
    terminal = np.zeros((8, 115, 115, 4), np.uint8)
    for h in range(8):
        areas = discs[h // 4]
        first[h] = _apply(np.zeros((1, 225), np.uint8), areas, h)[0]
        final[h] = _apply(first[h], areas, h)
        for j, region in enumerate(areas):
            cut = slice(16 * j, 16 * j + 16)
            mark[h, :, 10 + j] = first[h][:, region].min(-1)
            terminal[h, :, cut, 2] = final[h][:, cut, region].min(-1)
    mark[..., :10] = first[..., points]
    terminal[..., :2] = final[..., points[:2]]
    sample = np.r_[points[3:][_SLOT], points[:3]]
    terminal[..., 3] = np.take_along_axis(final, sample[None, None, :, None], 3)[..., 0]
    return first, final, mark, terminal


def _expanded(t, u):
    """Translate the supplied mark format to include the literal probes."""
    one = np.zeros((8, 115, 4), np.uint8)
    one[:, :112, :2] = t[..., :2]
    one[:, :112, 2] = t[:, np.arange(112), 10 + _SLOT]
    one[:, :112, 3] = t[:, np.arange(112), 3 + _SLOT]
    two = np.zeros((8, 115, 115, 4), np.uint8)
    two[:, :112, :112] = u
    two[:, 112:] = one[:, None]
    two[:, :112, 112:, :2] = t[:, :, None, :2]
    two[:, :112, 112:, 3] = t[:, :, :3]
    return one, two


def _bits(by_body):
    return np.packbits(by_body, axis=0, bitorder="little")[0]


def _counts(n, k):
    proposals = np.tile(k * k * _SIZE, (n, 1))
    return Counts(proposals, *(np.zeros_like(proposals) for _ in range(4)))


def _inspect(indices, grid, t, u, caps, needs, index, pair, totals):
    discs, points = _paths(*pair)
    first, final, mark, terminal = _stocks(discs, points)
    samples = np.r_[points[3:][_SLOT], points[:3]]
    y = first[:, np.arange(115), samples]
    groups = _bits(y[:, None] == y[None])[_BODY] & MASKS[_PRIOR, None].astype(np.uint8)
    for j in np.unique(index[indices]):
        if not np.array_equal(mark[:, :112], t[j]):
            raise ValueError(f"first mark disagrees at matrix {j}")
        if not np.array_equal(terminal[:, :112, :112], u[j]):
            raise ValueError(f"reply or terminal mark disagrees at matrix {j}")
    j = index[indices[0]]
    one, two = _expanded(t[j], u[j])
    if not np.array_equal(y, one[..., 3]) or not np.array_equal(terminal, two):
        raise ValueError(f"probe or endpoint disagrees at matrix {j}")

    for i in indices:
        # Contiguous limits are broadcast over 105,800 terminal stocks.
        lo, hi = grid[i].T.copy()
        if not np.array_equal(lo[points[:2]], needs[i]):
            raise ValueError(f"demands disagree at drawing {i}")
        if not np.array_equal(np.where(discs, hi, 255).min(-1), caps[i]):
            raise ValueError(f"caps disagree at drawing {i}")
        # A terminal stock fits exactly when both contacts fit, because depth
        # never decreases. Inspect even pairs a policy would never propose.
        allowed = (first <= hi).all(-1)
        feasible = (final <= hi).all(-1)
        done = (first >= lo).all(-1)
        cap = np.full((8, 115), 16, np.uint8)
        cap[:, :112] = caps[i, (np.arange(8) // 4)[:, None], _SLOT]
        if not (
            np.array_equal(allowed, one[..., 2] <= cap)
            and np.array_equal(
                feasible, allowed[:, :, None] & (two[..., 2] <= cap[:, None])
            )
            and np.array_equal(done, (one[..., :2] >= needs[i]).all(-1))
            and np.array_equal(
                (final >= lo).all(-1), (two[..., :2] >= needs[i]).all(-1)
            )
        ):
            raise ValueError(f"permission or finish disagrees at drawing {i}")
        # Each member gets its own observed group inside the original prior.
        # Keep a finished member live until *its whole group* is complete.
        opened = (MASKS[:, None] & ~_bits(allowed)) == 0
        stopped = opened[_PRIOR] & ((groups & ~_bits(done)) == 0)
        admit = opened[_PRIOR, :, None] & ((groups[:, :, None] & ~_bits(feasible)) == 0)
        for k, r in totals:
            r.first[i] = opened[:, :k].sum(1) * _SIZE
            r.completed[i] = np.add.reduceat(stopped[:, :k].sum(1), _START)
            actions = admit[:, :k, :k].sum(2)
            r.admitted[i] = np.add.reduceat(actions.sum(1), _START)
            r.reachable[i] = np.add.reduceat((actions * ~stopped[:, :k]).sum(1), _START)


def check(grid, t, u, caps, needs, index):
    """Compare supplied T and U to literal contact on each original drawing.

    Each grid row holds 225 lower and upper pairs, with two distinct positive
    lower demands. index maps each row to a T,U matrix. Only referenced
    matrices are inspected. Counts have one column per entry of MASKS.

    first and completed count members per opening. proposals, admitted and
    reachable count members per ordered pair, before and after forced stops.
    No free stop is a proposal. Probes cost one action even on untouched stock.
    """
    index = np.asarray(index)
    n, m = len(grid), len(t)
    if not (
        n > 0
        and m > 0
        and grid.shape == (n, 225, 2)
        and t.shape == (m, 8, 112, 17)
        and u.shape == (m, 8, 112, 112, 4)
        and caps.shape == (n, 2, 7)
        and needs.shape == (n, 2)
        and grid.dtype == t.dtype == u.dtype == caps.dtype == needs.dtype == np.uint8
        and grid.max() <= 16
        and (grid[..., 0] <= grid[..., 1]).all()
        and index.shape == (n,)
        and index.dtype.kind in "iu"
        and index.min() >= 0
        and index.max() < m
    ):
        raise ValueError("invalid physical check inputs")
    placements = defaultdict(list)
    for i, lo in enumerate(grid[..., 0]):
        sites = np.flatnonzero(lo)
        if len(sites) != 2 or lo[sites[0]] == lo[sites[1]]:
            raise ValueError("expected two distinct demands")
        pair = tuple(map(int, sites[np.argsort(lo[sites])[::-1]]))
        placements[pair].append(i)
    all_pairs = _counts(n, 115)
    cuts = _counts(n, 112)
    for pair, indices in placements.items():
        _inspect(
            indices,
            grid,
            t,
            u,
            caps,
            needs,
            index,
            pair,
            [(115, all_pairs), (112, cuts)],
        )
    return Report(
        all_pairs.proposals,
        all_pairs.first,
        all_pairs.completed,
        all_pairs.admitted,
        all_pairs.reachable,
        cuts,
    )
