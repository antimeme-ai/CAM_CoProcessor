"""Training masks, paid evidence and signed targets for the probe scorer."""

from typing import NamedTuple

import numpy as np

from .data import Key, Public, Scale

BUDGET = 16
BATCH = 64


class Draws(NamedTuple):
    keys: tuple[Key, ...]
    specimen: np.ndarray
    count: np.ndarray
    query: np.ndarray
    paid: np.ndarray         # Padded on the right with n, outside the pool.


class Inputs(NamedTuple):
    context: np.ndarray
    x: np.ndarray
    patch: np.ndarray


def _keys(train):
    keys = tuple(s.key for s in train)
    if not train or len(set(keys)) != len(keys) or any(
        len(s.y) < BUDGET + 3 or s.key.family != 1 or s.key.systematic for s in train
    ):
        raise ValueError("Need random A specimens and four unmeasured target sites")
    return keys


def draw(train, seed: int, batches: int = 600) -> Draws:
    """Draw once per seed. The same indices serve every feature exposure and arm."""
    keys = _keys(train)
    if batches < 1:
        raise ValueError("Expected at least one batch")
    rng = np.random.default_rng([seed, 0])
    size = batches * BATCH
    selected = rng.integers(len(train), size=size)
    count = rng.integers(BUDGET, size=size)
    query = np.empty(size, dtype=np.intp)
    paid = np.empty((size, BUDGET - 1), dtype=np.intp)
    for i, s in enumerate(train):
        rows = np.flatnonzero(selected == i)
        n = len(s.y)
        order = rng.permuted(np.broadcast_to(np.arange(n), (len(rows), n)), axis=1)
        query[rows] = order[np.arange(len(rows)), count[rows]]
        active = np.arange(BUDGET - 1) < count[rows, None]
        paid[rows] = np.sort(np.where(active, order[:, :BUDGET-1], n), axis=1)
    return Draws(keys, selected, count, query, paid)


def _summaries(tab, query, paid, observed, length):
    """The columns of paid are in ascending site order. Last slots can be empty."""
    active = paid < len(tab.x)
    count = active.sum(axis=1)
    empty = count == 0
    # Positions used for padding have zero contribution and infinite distance.
    values = np.where(active, observed, 0.)
    distance = tab.squared[query[:, None], np.where(active, paid, 0)]
    distance[~active] = np.inf
    index = np.arange(len(query)), distance.argmin(axis=1)
    nearest = values[index]
    divisor = np.maximum(1, count)
    absolute = np.abs(values)
    return np.column_stack((
        ~empty, count / BUDGET, values.sum(axis=1) / divisor,
        absolute.sum(axis=1) / divisor, absolute.max(axis=1), nearest, np.abs(nearest),
        np.where(empty, 0., np.sqrt(distance[index]) / length),
    ))


def context(tab: Public, paid, values, scale: Scale) -> np.ndarray:
    """Predictor input for every offered site. Only paid signed values enter."""
    ids = np.asarray(paid)
    y = np.asarray(values, dtype=float)
    n = len(tab.x)
    if (ids.ndim != 1 or y.shape != ids.shape or (ids.size and ids.dtype.kind not in "iu")
            or ids.size >= BUDGET or np.any(ids < 0) or np.any(ids >= n)
            or len(np.unique(ids)) != ids.size or not np.isfinite(y).all()):
        raise ValueError("Invalid paid prefix")
    if not len(ids):
        return np.zeros((n, 8))
    # Fix the reduction order and nearest-site ties, independently of purchase order.
    order = np.argsort(ids)
    pad = BUDGET - 1 - len(ids)
    selected = np.pad(ids[order].astype(np.intp), (0, pad), constant_values=n)
    observed = np.pad(y[order] / scale.rms, (0, pad))
    shape = n, BUDGET - 1
    return _summaries(tab, np.arange(n), np.broadcast_to(selected, shape),
                      np.broadcast_to(observed, shape), scale.length)


def patch_indices(tab, query, paid):
    """Take the first three eligible neighbors in (squared distance, site) order."""
    n = len(tab.x)
    squared = tab.squared.copy()
    np.fill_diagonal(squared, np.inf)
    # At most len(prefix) neighbors are paid. Search just that many plus three.
    width = min(n - 1, paid.shape[1] + 3)
    order = np.argsort(squared, axis=1, kind="stable")[query, :width]
    hidden = np.ones((len(query), n + 1), dtype=bool)
    hidden[np.arange(len(query))[:, None], paid] = False
    eligible = np.take_along_axis(hidden, order, axis=1)
    first = eligible & (np.cumsum(eligible, axis=1) <= 3)
    if np.any(first.sum(axis=1) != 3):
        raise ValueError("Insufficient unobserved neighbors")
    return np.column_stack((query, order[first].reshape(-1, 3)))


def _validate(train, draws):
    keys, selected, count, query, paid = draws
    m = query.size
    if (keys != _keys(train) or m == 0 or m % BATCH or paid.shape != (m, BUDGET - 1)
            or any(a.shape != (m,) for a in (selected, count, query))
            or any(a.dtype.kind not in "iu" for a in (selected, count, query, paid))
            or np.any(selected < 0) or np.any(selected >= len(train))):
        raise ValueError("Invalid training specimen assignment")
    n = np.array([len(s.y) for s in train])[selected]
    active = np.arange(BUDGET - 1) < count[:, None]
    if (np.any(query < 0) or np.any(query >= n)
            or np.any(count < 0) or np.any(count >= BUDGET)
            or np.any(paid < 0) or np.any(paid > n[:, None])
            or not np.array_equal(active, paid < n[:, None])
            or np.any(active[:, 1:] & (paid[:, 1:] <= paid[:, :-1]))
            or np.any(paid == query[:, None])):
        raise ValueError("Expected distinct sorted paid sites, padding and a hidden query")


def batch(train, scale: Scale, draws: Draws) -> Inputs:
    """Produce all batches in original draw order. Only A owns patch labels."""
    _validate(train, draws)
    m = len(draws.query)
    inputs = Inputs(np.empty((m, 8)), np.empty((m, len(scale.center))), np.empty((m, 4)))
    for i, s in enumerate(train):
        rows = np.flatnonzero(draws.specimen == i)
        if not len(rows):
            continue
        tab = scale.public(s)
        q, paid = draws.query[rows], draws.paid[rows]
        values = np.append(s.y / scale.rms, 0.)
        inputs.context[rows] = _summaries(tab, q, paid, values[paid], scale.length)
        inputs.x[rows] = tab.x[q]
        inputs.patch[rows] = values[patch_indices(tab, q, paid)]
    return inputs
