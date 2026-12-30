"""Replay a proposed small tree under calibrated replies, after forecasting."""

from dataclasses import dataclass

import numpy as np

from scripts.advance.data import MEMBER, SIZE, require

from .search import Plans


@dataclass(frozen=True)
class Replay:
    """Signed integer totals per drawing and prior.

    The opening refusal is a 0/1 event. Branch totals count distinct readings
    of admitted openings. All other totals count individual prior members.
    """

    count: np.ndarray
    passes: np.ndarray
    false_positive: np.ndarray
    false_negative: np.ndarray
    pass_changed: np.ndarray
    illegal_first: np.ndarray
    branches: np.ndarray
    completed: np.ndarray
    missing: np.ndarray
    stopped: np.ndarray
    illegal_next: np.ndarray
    continued: np.ndarray
    fabricated: np.ndarray
    first_paid: np.ndarray
    first_changed: np.ndarray
    support_changed: np.ndarray
    rerouted: np.ndarray
    second_paid: np.ndarray
    last_checked: np.ndarray
    last_changed: np.ndarray


# Expand just the 49 present (prior, member) pairs. For group comparisons,
# repeat the last member up to width eight. Reductions over this axis use
# only equality, minimum and unanimous tests. Count on the 49 rows instead.
_PRIOR, _H = np.nonzero(MEMBER)
_START = np.cumsum(SIZE) - SIZE
_PEERS = _START[_PRIOR, None] + np.minimum(np.arange(8), SIZE[_PRIOR, None] - 1)
_BEFORE = _PEERS < np.arange(len(_H))[:, None]


def _sum(field):
    return np.add.reduceat(field, _START, axis=1, dtype=np.int32)


def _match(y, other):
    return y[..., None] == other[:, _PEERS]


def _all(group, condition):
    return (~group | condition[:, _PEERS]).all(axis=-1)


def _leader(group):
    return ~(group & _BEFORE).any(axis=-1)


def _fit(markers, needs):
    return (markers[..., :2] >= needs[:, None]).all(axis=-1)


def _fresh(t, index, caps, needs, code):
    """Read T for a cut on a blank. A probe reads zero and leaves it blank."""
    cut = (code > 0) & (code <= 112)
    action = np.where(cut, code - 1, 0)
    slot = action // 16
    where = (index[:, None], _H, action)
    points = t[(*where, slice(3))]
    points[~cut] = 0
    cap = caps[np.arange(len(index))[:, None], _H // 4, slot]
    allowed = ~cut | (t[(*where, 10 + slot)] <= cap)
    y = np.where(cut, t[(*where, 3 + slot)], 0)
    return allowed, _fit(points, needs), y, points


def _next(t, u, index, caps, needs, first, points, code):
    """The second contact uses U, except probes or a cut after a blank probe."""
    probe = code > 112
    cut = (code > 0) & ~probe
    g = np.where(cut, code - 1, 0)
    f = np.where((first > 0) & (first <= 112), first - 1, 0)
    last = u[index[:, None], _H, f, g]
    cap = caps[np.arange(len(index))[:, None], _H // 4, g // 16]
    allowed = ~cut | (last[..., 2] <= cap)
    passed = _fit(np.where(cut[..., None], last[..., :2], points[..., :2]), needs)
    read = np.take_along_axis(points, np.where(probe, code - 113, 0)[..., None], 2)[
        ..., 0
    ]
    y = np.where(cut, last[..., 3], np.where(probe, read, 0))
    blank = cut & (first > 112)
    if blank.any():
        fresh = _fresh(t, index, caps, needs, code)
        for field, instead in zip((allowed, passed, y), fresh[:3], strict=True):
            field[blank] = instead[blank]
    return allowed, passed, y


def _validate(plans, pt, pu, at, au, caps, needs, index, missing):
    n, m = len(caps), len(pt)
    require(
        type(plans) is Plans
        and plans.rows.shape == (n, 21, 10)
        and plans.rows.dtype == np.uint8
        and plans.rows.max(initial=0) <= 115
        and not plans.next[:, MEMBER == 0].any(),
        "small-menu plan or padding",
    )
    require(
        n > 0
        and m > 0
        and index.shape == (n,)
        and index.dtype.kind in "iu"
        and index.min() >= 0
        and index.max() < m,
        "matrix index",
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
    require(
        pt.shape == at.shape == (m, 8, 112, 17)
        and pu.shape == au.shape == (m, 8, 112, 112, 4)
        and pt.dtype == at.dtype == pu.dtype == au.dtype == np.uint8
        and pt.max() <= 16
        and at.max() <= 16
        and au.max() <= 16,
        "contact records",
    )
    if pu.max() > 16:
        require(
            missing and np.all((pu <= 16).all(-1) | (pu == 255).all(-1)),
            "unavailable or invalid terminal mark",
        )


def replay(
    plans,
    predicted_t,
    predicted_u,
    actual_t,
    actual_u,
    caps,
    needs,
    index,
    *,
    missing=False,
):
    """Apply one fixed strategy to each calibrated support.

    Require a feasible, internally consistent predicted tree, including
    its declaration count. Trust the caller for optimality, matrix alignment
    and calibration. Set missing only for off-table predicted continuations.
    """
    index = np.asarray(index)
    _validate(
        plans, predicted_t, predicted_u, actual_t, actual_u, caps, needs, index, missing
    )
    index = index.astype(np.intp, copy=False)
    first = plans.first[:, _PRIOR]
    proposed = plans.next[:, _PRIOR, _H]

    # Verify a single proposed choice per predicted observation. Recompute
    # the predicted membership of each declaration before comparing bodies.
    allowed, done, y, points = _fresh(predicted_t, index, caps, needs, first)
    predicted = _match(y, y)
    require(
        allowed.all()
        and ((~predicted) | (proposed[..., None] == proposed[:, _PEERS])).all(),
        "illegal opening or choice depends on hidden member",
    )
    require(
        not proposed[(first == 0) | _all(predicted, done)].any(),
        "action after stop or completion",
    )
    allowed, finish, z = _next(
        predicted_t, predicted_u, index, caps, needs, first, points, proposed
    )
    claim = _all(predicted & _match(z, z), finish)
    require(
        allowed.all() and np.array_equal(_sum(claim), plans.count),
        "illegal predicted continuation or inconsistent count",
    )

    # Match the actual first reading to a proposed branch, even if its
    # members have changed. 255 denotes no such branch. Zero is a real stop.
    ok, early, observed, points = _fresh(actual_t, index, caps, needs, first)
    illegal = _sum(~ok) > 0
    opened = (first != 0) & ~illegal[:, _PRIOR]
    actual = _match(observed, observed)
    completed = _all(actual, early)
    live = opened & ~completed
    route = np.where(_match(observed, y), proposed[:, _PEERS], 255).min(axis=-1)
    found = route != 255
    action = np.where(live & found, route, 0)
    fits, after, reply = _next(
        actual_t, actual_u, index, caps, needs, first, points, action
    )
    admitted = _all(actual, fits)
    paid = (action != 0) & admitted
    passes = opened & np.where(paid, after, early)
    last = np.where(paid, reply, 0)
    earned = _all(actual & _match(last, last), passes)

    branch = opened & _leader(actual)
    check = paid & (action == proposed)
    return Replay(
        count=_sum(earned),
        passes=_sum(passes),
        false_positive=_sum(claim & ~earned),
        false_negative=_sum(earned & ~claim),
        pass_changed=_sum(passes != finish),
        illegal_first=illegal.astype(np.int32),
        branches=_sum(branch),
        completed=_sum(branch & completed),
        missing=_sum(branch & live & ~found),
        stopped=_sum(branch & live & (route == 0)),
        illegal_next=_sum(branch & ~admitted),
        continued=_sum(branch & paid),
        fabricated=_sum(opened & _leader(predicted) & ~_match(y, observed).any(-1)),
        first_paid=_sum(opened),
        first_changed=_sum(opened & (observed != y)),
        support_changed=_sum(opened & (actual != predicted).any(-1)),
        rerouted=_sum(live & found & (action != proposed)),
        second_paid=_sum(paid),
        last_checked=_sum(check),
        last_changed=_sum(check & (last != z)),
    )
