"""Permute paid pieces within type without repeating a source campaign."""

from itertools import combinations

import numpy as np

from . import logs
from .streams import Purpose, stream


def _openings(w):
    w = np.asarray(w)
    if (
        w.dtype.kind not in "iu"
        or not w.size
        or w.shape[1:] != (4,)
        or not np.all((w >= 1) & (w <= 3))
    ):
        raise ValueError("use four west answers per campaign")
    return w


def _conflicts(w, ids):
    donor = ids // 4
    repeated = (donor[:, None, :] == donor[:, :, None]) & ~np.eye(4, dtype=bool)
    return (w > 1) & ((donor == np.arange(len(w))[:, None]) | repeated.any(2))


def check(w, ids):
    w = _openings(w)
    ids = np.asarray(ids)
    if (
        ids.shape != w.shape
        or ids.dtype.kind not in "iu"
        or not np.array_equal(np.sort(ids.ravel()), np.arange(w.size))
        or not np.array_equal(w.ravel()[ids], w)
        or not np.all((w != 1) | (ids == np.arange(w.size).reshape(w.shape)))
        or _conflicts(w, ids).any()
    ):
        raise ValueError("invalid permutation or repeated source")


def _repair(w, ids, kind, rng):
    positions = np.flatnonzero(w.ravel() == kind)
    dest = positions // 4
    while True:
        bad = np.flatnonzero(_conflicts(w, ids) & (w == kind))
        if not len(bad):
            return True
        i = bad[0]
        dest_i = i // 4
        donor = ids // 4
        old = donor.flat[i]
        replacement = donor.ravel()[positions]
        available = (dest != old) & (replacement != dest_i) & (dest != dest_i)
        available &= ~np.any(donor[dest] == old, axis=1)
        available &= ~np.any(replacement[:, None] == donor[dest_i], axis=1)
        partners = positions[available]
        if not len(partners):
            return False
        j = rng.choice(partners)
        ids.flat[i], ids.flat[j] = ids.flat[j], ids.flat[i]


def _small(w, ids, kinds, rng):
    """Exact constrained search only when a type is too rare to guarantee swaps."""
    positions = np.flatnonzero(np.isin(w.ravel(), kinds))
    donors = {}
    needs = {}
    for pos in rng.permutation(positions):
        key = (int(w.flat[pos]), pos // 4)
        donors.setdefault(key, []).append(pos)
        needs.setdefault(key, []).append(pos)
    used = {i: {i} for _, i in needs}

    def solve(left):
        if not left:
            return True
        best = None
        # The same donor cannot supply a recipient twice, even if the
        # two pieces are of different types.
        for (t, i), to in needs.items():
            if not to:
                continue
            free = [
                j
                for (k, j), src in donors.items()
                if k == t and src and j not in used[i]
            ]
            if len(free) < len(to):
                return False
            slack = len(free) - len(to)
            if best is None or slack < best[0]:
                best = (slack, t, i, free)
        _, t, i, free = best
        # Decide the unordered source set for all slots of this type at
        # once. Their order cannot affect any remaining feasibility check.
        row = needs[t, i]
        needs[t, i] = []
        free.sort(key=lambda j: -len(donors[t, j]))
        for source in combinations(free, len(row)):
            used[i].update(source)
            for pos, j in zip(row, source, strict=True):
                ids.flat[pos] = donors[t, j].pop()
            if solve(left - len(row)):
                return True
            used[i].difference_update(source)
            for pos, j in zip(row, source, strict=True):
                donors[t, j].append(ids.flat[pos])
        needs[t, i] = row
        return False

    if not solve(len(positions)):
        raise ValueError("infeasible assignment without repeated source campaigns")


def assign(w, rng):
    """One position per source piece. No north grade participates in the draw."""
    w = _openings(w)
    ids = np.arange(w.size).reshape(w.shape)
    small = []
    for kind in (2, 3):
        slots = np.flatnonzero(w.ravel() == kind)
        ids.ravel()[slots] = rng.permutation(slots)
        if len(slots) <= 40:
            small.append(kind)
    if small:
        for keep in [w == t for t in small] + [w > 1]:
            # Each source can supply the k largest recipients at most
            # min(its count, k) times. Within those k, at most k-1.
            counts = np.sort(keep.sum(1))[::-1]
            for k in range(1, min(4, len(counts)) + 1):
                supply = np.minimum(counts, k).sum() - (counts[:k] >= k).sum()
                if counts[:k].sum() > supply:
                    raise ValueError(
                        "insufficient distinct campaigns for these openings"
                    )
    if not all(_repair(w, ids, kind, rng) for kind in small):
        _small(w, ids, small, rng)
    for kind in (2, 3):
        if kind not in small and not _repair(w, ids, kind, rng):
            raise ArithmeticError("failed a guaranteed position exchange")
    check(w, ids)
    return ids


def full(data, ids):
    data = np.asarray(data)
    ids = np.asarray(ids)
    if data.ndim != 4 or ids.shape != (len(data), 4) or ids.dtype.kind not in "iu":
        raise ValueError("one address per acquisition log")
    logs.validate(data, logs.Rule.FULL)
    positions = np.stack(
        [
            assign(x[..., 0], stream(Purpose.CROSS, *key.tolist()))
            for x, key in zip(data, ids, strict=True)
        ]
    )
    changed = data.reshape(len(data), -1, 2)[
        np.arange(len(data))[:, None, None], positions
    ]
    logs.validate(changed, logs.Rule.FULL)
    return changed, positions
