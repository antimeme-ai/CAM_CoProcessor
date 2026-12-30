"""Occurrence weights for true cut histories after forecast release."""

from dataclasses import dataclass

import numpy as np

from scripts.advance.data import MEMBER, require

_JOINT = tuple(np.flatnonzero(row) for row in MEMBER if row.sum() > 1)
_PROPOSED = int(MEMBER.sum()) * 112**2
_MAX_ROWS = np.iinfo(np.int32).max // int(MEMBER.sum(axis=0).max())
_ACTION = np.arange(112)


@dataclass(frozen=True)
class Weights:
    """Matrix, body, first cut and (for the first four fields) second cut.

    Individual and live count singleton occurrences before and after the
    compulsory finish. Admitted and reachable give the corresponding counts
    across all 21 priors, including the singletons. Totals retain drawing
    order and the seven cut columns of admissions.tsv.
    """

    individual: np.ndarray
    live: np.ndarray
    admitted: np.ndarray
    reachable: np.ndarray
    first: np.ndarray
    completed: np.ndarray
    single_first: np.ndarray
    single_completed: np.ndarray
    totals: np.ndarray

    @property
    def before(self):
        """Group occurrences still live before testing the second limit."""
        return self.first - self.completed


def _drawing(t, u, caps, needs, out, j, copies):
    """Accumulate one combination of matrix and bands, keeping multiplicity."""
    limit = np.repeat(caps[np.arange(8) // 4], 16, axis=1)
    opening = t[:, _ACTION, 10 + _ACTION // 16] <= limit
    reply = t[:, _ACTION, 3 + _ACTION // 16]
    finish = (t[..., :2] >= needs).all(axis=2)
    follow = u[..., 2] <= limit[:, None]

    # Each member contributes one occurrence in its own singleton support.
    completed = opening & finish
    individual = opening[..., None] & follow
    live = individual & ~completed[..., None]
    first = opening.astype(np.int32)
    stops = completed.astype(np.int32)
    admitted = individual.astype(np.int32)
    reachable = live.astype(np.int32)

    for members in _JOINT:
        # Refuse the opening before conditioning on anything it would report.
        common = opening[members].all(axis=0)
        if not common.any():
            continue
        answers = reply[members]
        done = finish[members]
        allowed = follow[members]
        for h in members:
            # Only peers with the same first reading can still block h.
            other = answers != reply[h]
            stop = common & (other | done).all(axis=0)
            both = common[:, None] & (other[..., None] | allowed).all(axis=0)
            first[h] += common
            stops[h] += stop
            admitted[h] += both
            reachable[h] += both & ~stop[:, None]

    out.single_first[j] += opening * copies
    out.single_completed[j] += completed * copies
    out.first[j] += first * copies
    out.completed[j] += stops * copies
    out.individual[j] += individual * copies
    out.live[j] += live * copies
    out.admitted[j] += admitted * copies
    out.reachable[j] += reachable * copies
    return (
        first.sum(),
        stops.sum(),
        _PROPOSED,
        admitted.sum(),
        reachable.sum(),
        individual.sum(),
        live.sum(),
    )


def weights(t, u, caps, needs, index):
    """Count hypothetical cut pairs, independent of the chosen trees.

    Supply the physically checked T and U matrices and each drawing's two
    sets of caps, two demands and matrix index. No probes or free stops.
    Unused matrix rows have zero weight. The caller binds the drawing order.
    """
    index = np.asarray(index)
    n, m = len(caps), len(t)
    require(
        0 < n <= _MAX_ROWS
        and m > 0
        and index.shape == (n,)
        and index.dtype.kind in "iu"
        and index.min() >= 0
        and index.max() < m,
        "drawing count or matrix index",
    )
    require(
        t.shape == (m, 8, 112, 17)
        and u.shape == (m, 8, 112, 112, 4)
        and t.dtype == u.dtype == np.uint8
        and t.max() <= 16
        and u.max() <= 16,
        "incomplete contact records",
    )
    require(
        caps.shape == (n, 2, 7)
        and needs.shape == (n, 2)
        and caps.dtype == needs.dtype == np.uint8
        and caps.max() <= 16
        and needs.max() <= 16
        and (needs[:, 0] > needs[:, 1]).all()
        and (needs[:, 1] > 0).all(),
        "caps or requirements",
    )

    shape = (m, 8, 112)
    out = Weights(
        *np.zeros((4, *shape, 112), np.int32),
        *np.zeros((4, *shape), np.int32),
        np.empty((n, 7), np.int64),
    )
    index = index.astype(np.intp, copy=False)
    keys = np.column_stack((index, caps.reshape(n, -1), needs))
    _, rows, inverse, counts = np.unique(
        keys, axis=0, return_index=True, return_inverse=True, return_counts=True
    )
    totals = np.empty((len(rows), 7), np.int64)
    for k, i in enumerate(rows):
        j = index[i]
        totals[k] = _drawing(t[j], u[j], caps[i], needs[i], out, j, int(counts[k]))
    out.totals[:] = totals[inverse.ravel()]
    return out
