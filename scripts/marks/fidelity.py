"""Audit decoded contact records independently of the most attractive plan."""

from dataclasses import dataclass

import numpy as np

from scripts.advance.data import require, same

from .contact import RADIUS_INDEX, _bits, _first, patterns

FIRST = "access n error high low witness endpoint minimum reply own_floor above_request inconsistent"
LAST = "access slice n absent error high low floor reply receding shallow excessive below inconsistent_marker inconsistent_reply"
SWAP = "class eligible changed_first_rows changed_terminal free_errors swap_errors reachable changed_live free_live swap_live"

_SLOT = np.arange(112) // 16
_DEPTH = np.arange(112) % 16 + 1


@dataclass(frozen=True)
class Novelty:
    pair: np.ndarray
    combo: np.ndarray
    indexed: np.ndarray
    rare: np.ndarray
    pattern: np.ndarray


def _keys(bits):
    _bits(bits)
    row = bits.astype(np.int64) @ (1 << np.arange(17))
    row += np.arange(14).reshape(2, 7) * (1 << 17)
    pair = (row[:, :, :, None] << 21) + row[:, :, None, :]
    local = patterns(bits)
    address = local.astype(np.int64) + 64 * np.arange(98).reshape(2, 7, 7)
    return row, pair, address, local


def contrasts(fit, bits):
    """The radius and slot number belong to the row and ordered pair keys."""
    a, b, c, d = _keys(fit)
    x, y, z, p = _keys(bits)
    old = np.isin(x, a)
    pair = ~np.isin(y, b)
    return Novelty(
        pair,
        pair & old[:, :, :, None] & old[:, :, None, :],
        ~np.isin(z, c),
        ~np.isin(p, d),
        p,
    )


def slices(v):
    shape = (len(v.pattern), 2, 7, 7)
    require(
        shape[0] > 0
        and v.pattern.shape == shape
        and v.pattern.dtype.kind in "iu"
        and np.all((0 <= v.pattern) & (v.pattern <= 63)),
        "local pattern range",
    )
    require(
        all(
            x.shape == shape and x.dtype == bool
            for x in (v.rare, v.indexed, v.pair, v.combo)
        ),
        "novelty masks",
    )
    mask = [
        np.ones_like(v.rare),
        v.pair,
        v.combo,
        v.rare,
        ~v.pair,
        ~v.combo,
        ~v.rare,
        v.indexed,
    ]
    mask.extend(v.rare & (v.pattern == p) for p in (14, 50, 51))
    return np.array([0, 1, 2, 3, 4, 5, 6, 7, 14, 50, 51]), np.stack(mask).reshape(
        len(mask), -1
    ).astype(np.int64)


def _depths(u, n, allow_missing=False):
    require(
        u.shape == (n, 8, 112, 112, 4) and u.dtype == np.uint8, "terminal dimensions"
    )
    if u.max() > 16:
        require(
            allow_missing and np.all((u <= 16).all(axis=-1) | (u == 255).all(axis=-1)),
            "incomplete terminal record",
        )


def substitute(original, new, mask):
    """Replace exactly the selected slot pairs, keeping all other depths."""
    m = len(original)
    _depths(original, m)
    _depths(new, m)
    require(mask.shape == (m, 2, 7, 7) and mask.dtype == bool, "local occurrences")
    result = original.copy()
    dst = result.reshape(m, 2, 4, 7, 16, 7, 16, 4)
    src = new.reshape(dst.shape)
    i, r, f, g = np.where(mask)
    dst[i, r, :, f, :, g] = src[i, r, :, f, :, g]
    return result


def _aligned(arrays, shape):
    require(
        all(
            a.shape == shape
            and a.dtype.kind == "i"
            and 0 <= a.min() <= a.max() <= np.iinfo(np.int32).max
            for a in arrays
        ),
        "invalid exposure counts",
    )


def first(bits, t, truth, w):
    """Compare every first tuple and compatibility with the claimed cut."""
    _bits(bits)
    _first(bits, t)
    _first(bits, truth)
    _aligned(
        (w.single_first, w.single_completed, w.first, w.completed, w.before),
        t.shape[:-1],
    )
    require(
        np.all(w.single_completed <= w.single_first)
        and np.all(w.first >= w.single_first),
        "invalid completed population",
    )
    same(w.first - w.completed, w.before, "invalid first population")
    diff = t != truth
    read = t[:, :, np.arange(112), 3 + _SLOT]
    claimed = bits[:, RADIUS_INDEX].repeat(16, axis=2) * read[..., None]
    fields = np.stack(
        [
            np.ones_like(read, bool),
            diff.any(axis=-1),
            *np.moveaxis(diff[..., :3], -1, 0),
            diff[..., 3:10].any(axis=-1),
            diff[..., 10:].any(axis=-1),
            diff[:, :, np.arange(112), 3 + _SLOT],
            diff[:, :, np.arange(112), 10 + _SLOT],
            (t > _DEPTH[None, None, :, None]).any(axis=-1),
            (t != claimed).any(axis=-1),
        ],
        axis=-1,
    ).reshape(-1, 11)
    wt = np.stack(
        [
            np.ones_like(read),
            w.single_first,
            w.single_first - w.single_completed,
            w.first,
            w.before,
        ]
    )
    return np.column_stack((np.arange(5), wt.reshape(5, -1).astype(np.int64) @ fields))


def _by_slot(x):
    return (
        x.reshape(-1, 2, 4, 7, 16, 7, 16)
        .transpose(0, 1, 3, 5, 2, 4, 6)
        .reshape(-1, 1024)
    )


def last(bits, t, u, truth, w, novel):
    """All four errors, then internal physical contradictions under predicted T."""
    _bits(bits)
    m = len(bits)
    _first(bits, t)
    _depths(u, m, True)
    _depths(truth, m)
    _aligned((w.individual, w.live, w.admitted, w.reachable), u.shape[:-1])
    require(
        np.all(w.live <= w.individual)
        and np.all(w.individual <= w.admitted)
        and np.all(w.reachable <= w.admitted)
        and np.all(w.live <= w.reachable),
        "invalid eligible populations",
    )
    same(novel.pattern, patterns(bits), "other slot patterns")
    present = u[..., 2] != 255
    z = u[..., 2]
    endpoint = t[..., 3:10].repeat(16, axis=-1)
    old = t[..., 10:17].repeat(16, axis=-1)
    new = np.maximum(
        t[..., None, :2],
        bits[:, RADIUS_INDEX, :, :2].repeat(16, axis=2)[:, :, None] * z[..., None],
    )
    diff = u != truth
    fields = (
        ~present,
        diff.any(axis=-1),
        *np.moveaxis(diff, -1, 0),
        ((u[..., :2] < t[..., None, :2]).any(axis=-1)),
        z < old,
        z > np.maximum(old, _DEPTH),
        u[..., 3] < z,
        (u[..., :2] != new).any(axis=-1),
        u[..., 3] != np.maximum(z, endpoint),
    )
    codes, select = slices(novel)
    measures = (None, *map(_by_slot, (w.individual, w.live, w.admitted, w.reachable)))
    totals = np.empty((len(measures), len(codes), 3 + len(fields)), np.int64)
    totals[:, :, 0] = np.arange(len(measures))[:, None]
    totals[:, :, 1] = codes
    for i, weight in enumerate(measures):
        totals[i, :, 2] = select @ (
            np.full(len(select.T), 1024) if weight is None else weight.sum(axis=1)
        )
    for j, flag in enumerate(fields):
        if j:
            flag = flag & present
        x = _by_slot(flag)
        if not x.any():
            totals[:, :, j + 3] = 0
            continue
        for i, weight in enumerate(measures):
            by_slot = (
                x.sum(axis=1)
                if weight is None
                else np.einsum("ij,ij->i", x, weight, dtype=np.int64)
            )
            totals[i, :, j + 3] = select @ by_slot
    return totals


def swap(donor, truth_t, truth_u, t, u, changed_u, w):
    """Measure only rows actually reassigned, including unchanged decoded marks."""
    n = len(truth_t)
    require(n > 0, "empty exchanges")
    for x in (t, truth_t):
        require(
            x.shape == (n, 8, 112, 17) and x.dtype == np.uint8 and x.max() <= 16,
            "swapped first mark",
        )
    for x in (u, truth_u, changed_u):
        _depths(x, n)
    _aligned((w.reachable,), truth_u.shape[:-1])
    require(donor.shape == t.shape[:-1] and donor.dtype.kind in "iu", "donor indices")
    same(
        np.sort(donor, axis=-1),
        np.broadcast_to(np.arange(112), donor.shape),
        "not a permutation",
    )
    eligible = donor != np.arange(112)
    index = (np.arange(len(t))[:, None, None], np.arange(8)[:, None], donor)
    same(
        (truth_t[index] != truth_t).any(axis=-1) & ~truth_t.any(axis=-1),
        np.zeros_like(eligible),
        "not a same-response exchange",
    )
    old_read = truth_t[:, :, np.arange(112), 3 + _SLOT]
    new_read = truth_t[(*index, 3 + donor // 16)]
    same(old_read, new_read, "different first reading")
    equal = (truth_t[index] == truth_t).all(axis=-1)
    decoded = (t[index] == t).all(axis=-1)
    changed = (u != changed_u).any(axis=-1)
    require(not changed[~eligible].any(), "unassigned memory changed")
    a = (u != truth_u).any(axis=-1)
    b = (changed_u != truth_u).any(axis=-1)
    masks = [
        eligible,
        eligible & ~equal,
        eligible & (old_read == 0),
        eligible & equal & (old_read > 0),
        eligible & decoded,
        eligible & ~decoded,
    ]
    fields = np.stack(
        (
            np.ones_like(eligible),
            changed.any(axis=-1),
            changed.sum(axis=-1),
            a.sum(axis=-1),
            b.sum(axis=-1),
            w.reachable.sum(axis=-1),
            (changed * w.reachable).sum(axis=-1),
            (a * w.reachable).sum(axis=-1),
            (b * w.reachable).sum(axis=-1),
        ),
        axis=-1,
    )
    return np.column_stack(
        (
            np.arange(6),
            np.stack(masks).reshape(6, -1).astype(np.int64) @ fields.reshape(-1, 9),
        )
    )


DONORS = "live kind different original exchanged n changed"


def donors(donor, t, u, proposal, w, audit):
    """Match both forecasts to both targets for the same final command.

    The first axis distinguishes the full virtual grid and histories live for
    the recipient. The second partitions distinct, equal zero and equal positive
    first marks. The final two assign each prediction to the recipient (0),
    only the donor (1) or neither (2), even when both targets are the same.
    """
    n = len(t)
    require(
        n > 0 and donor.shape == (n, 8, 112) and donor.dtype.kind in "iu", "donor shape"
    )
    same(
        np.sort(donor, axis=-1),
        np.broadcast_to(np.arange(112), donor.shape),
        "donor permutation",
    )
    require(
        t.shape == (*donor.shape, 17) and t.dtype == np.uint8 and t.max() <= 16,
        "first marks",
    )
    _depths(u, n)
    _depths(proposal, n)
    _aligned((w.reachable,), u.shape[:-1])
    require(audit.shape == (6, 10), "exchange totals")
    h, k, f = np.where(donor != np.arange(112))
    g = donor[h, k, f]
    recipient = h, k, f
    other = h, k, g
    old = t[h, k, f, 3 + f // 16]
    same(old, t[h, k, g, 3 + g // 16], "changed reading")
    equal = (t[recipient] == t[other]).all(axis=-1)
    require((equal | (old > 0)).all(), "different zero mark")
    kind = equal.astype(np.int8) * (1 + (old > 0))
    left, right = u[recipient], u[other]
    different = (left != right).any(axis=-1)
    require(not different[equal].any(), "different targets at identical marks")

    def assign(y):
        return np.where(
            (y == left).all(axis=-1), 0, np.where((y == right).all(axis=-1), 1, 2)
        )

    p, q = proposal[recipient], proposal[other]
    changed = (p != q).any(axis=-1)
    bins = ((kind[:, None] * 2 + different) * 3 + assign(p)) * 3 + assign(q)
    results = np.empty((2, 3, 2, 3, 3, 2), np.int64)
    for live, weight in enumerate(
        [np.ones_like(changed, dtype=np.int64), w.reachable[recipient]]
    ):
        for j, cost in enumerate((weight, weight * changed)):
            # An integer accumulator for every contribution.
            value = np.zeros(54, np.int64)
            np.add.at(value, bins.ravel(), cost.ravel())
            results[live, :, :, :, :, j] = value.reshape(3, 2, 3, 3)
        counts = results[live, :, :, :, :, 0]
        errors = counts[:, :, :, 1:].sum(axis=(1, 2, 3))
        original = counts[:, :, 1:, :].sum(axis=(1, 2, 3))
        moves = results[live, :, :, :, :, 1].sum(axis=(1, 2, 3))
        cases = counts.sum(axis=(1, 2, 3))
        expect = audit[1:4, 6 if live else 1] * (1 if live else 112)
        same(cases, expect, "different eligible histories")
        same(
            np.column_stack([moves, original, errors]),
            audit[1:4, 7:10] if live else audit[1:4, 3:6],
            "different exchange counts",
        )
    labels = np.indices(results.shape[:-1]).reshape(5, -1).T
    return np.column_stack([labels, results.reshape(-1, 2)])
