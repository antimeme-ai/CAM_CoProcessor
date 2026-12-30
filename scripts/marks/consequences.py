"""Errors in imagined cuts before selecting a first action or a continuation.

An observation belongs to a prior, one of its members, and one cut or an
ordered pair of cuts. Compare both prefixes around the same member. The
winning-tree replay separately asks which command a real reading would get.
"""

from dataclasses import dataclass, fields

import numpy as np

from scripts.advance.data import MASKS, MEMBER, SIZE, require

ALL, INDIVIDUAL, ADMITTED, REACHABLE, LIVE = range(5)


@dataclass(frozen=True)
class Counts:
    """Integer totals [first cut or ordered pair, reference population].

    ALL includes every proposal. INDIVIDUAL uses admitted singleton priors.
    ADMITTED requires permission for the entire history. REACHABLE also
    removes continuations after unanimous completion. LIVE imposes only the
    requirements *before* the current cut, so a false admission still counts.

    Subtract missing from n for member permissions, finishes and readings
    (including prefix). Subtract group_missing for whole-history permissions,
    group completion and survivor membership.
    """

    n: np.ndarray
    missing: np.ndarray
    group_missing: np.ndarray
    member_false_admit: np.ndarray
    member_false_refuse: np.ndarray
    false_admit: np.ndarray
    false_refuse: np.ndarray
    false_finish: np.ndarray
    missed_finish: np.ndarray
    false_complete: np.ndarray
    missed_complete: np.ndarray
    reading: np.ndarray
    prefix: np.ndarray
    survivor: np.ndarray


FIELDS = tuple(f.name for f in fields(Counts))
_PRIOR, _H = np.nonzero(MEMBER)
_SINGLE = np.flatnonzero(SIZE[_PRIOR] == 1)
_INITIAL = MASKS[_PRIOR, None, None].astype(np.uint8)
_SLOT = np.repeat(np.arange(7), 16)
_COMMAND = np.arange(112)


def _bits(condition):
    """Eight body indicators at each action address fit in a byte."""
    masks = condition[0].astype(np.uint8)
    for i in range(1, 8):
        masks |= condition[i] << np.uint8(i)
    return masks


@dataclass(frozen=True)
class _Step:
    # Depths [8,112,1 or 112]. Incoming groups have one fewer action axis.
    high: np.ndarray
    low: np.ndarray
    floor: np.ndarray
    reply: np.ndarray
    before: np.ndarray
    after: np.ndarray


def _step(high, low, floor, reply, before):
    # Intersect with the previous group so equal final readings cannot
    # merge bodies whose first readings already differed.
    same_reply = _bits(reply[:, None] == reply[None])
    return _Step(high, low, floor, reply, before, before & same_reply[_H])


def _histories(t, u):
    first = _step(
        t[:, :, None, 0],
        t[:, :, None, 1],
        t[:, _COMMAND, 10 + _SLOT, None],
        t[:, _COMMAND, 3 + _SLOT, None],
        _INITIAL,
    )
    second = _step(*(u[..., i] for i in range(4)), first.after)
    return first, second


@dataclass(frozen=True)
class _Comparison:
    predicted: _Step
    actual: _Step
    missing: np.ndarray
    group_missing: np.ndarray
    reading: np.ndarray
    prefix: np.ndarray
    survivor: np.ndarray


def _questions(t, u, truth_t, truth_u):
    prefix = False
    result = []
    for p, a in zip(_histories(t, u), _histories(truth_t, truth_u), strict=True):
        absent = p.floor == 255
        missing = absent[_H]
        # An absent predicted peer could change admission, the final group
        # and its declaration. Its own branch is the one affected.
        unavailable = (p.before & _bits(absent)) != 0
        reading = (p.reply != a.reply)[_H] & ~missing
        prefix = (prefix | reading) & ~missing
        survivor = (p.after != a.after) & ~unavailable
        result.append(
            _Comparison(p, a, missing, unavailable, reading, prefix, survivor)
        )
    return result


def _evaluate(step, bound, needs, entered):
    fits = step.floor <= bound
    finished = (step.high >= needs[0]) & (step.low >= needs[1])
    permitted = entered & ((step.before & _bits(~fits)) == 0)
    complete = (step.after & _bits(~finished)) == 0
    return fits, finished, permitted, complete


def _pack(mask):
    """Keep 49 rows. Each has 112 bits or 112² bits, both whole words."""
    word = np.uint16 if mask.shape[-1] == 1 else np.uint64
    return np.packbits(mask).view(word).reshape(len(_H), -1)


def _count(mask):
    # One proposal table at a time, at most 49 * 112² entries.
    return np.bitwise_count(mask).sum(dtype=np.uint32)


def _exposure(event, admitted, live):
    """Reference populations overlap. Retain their separate denominators."""
    mask = _pack(event)
    whole = _count(mask)
    if not whole:
        return (0, 0, 0, 0, 0)
    keep = mask & admitted
    return (
        whole,
        _count(keep[_SINGLE]),
        _count(keep),
        _count(keep & live),
        _count(mask & live),
    )


def _errors(q, prediction, actual, live):
    fits, done, permitted, complete = prediction
    ok, finish, admitted, certain = actual
    known = ~q.missing
    available = ~q.group_missing
    # Member permission tests the current cut's floor only. Group permission
    # includes every earlier cut but leaves mandatory stops to the live mask.
    events = (
        np.ones_like(admitted),
        q.missing,
        q.group_missing,
        (fits & ~ok)[_H] & known,
        (ok & ~fits)[_H] & known,
        permitted & ~admitted & available,
        admitted & ~permitted & available,
        (done & ~finish)[_H] & known,
        (finish & ~done)[_H] & known,
        complete & ~certain & available,
        certain & ~complete & available,
        q.reading,
        q.prefix,
        q.survivor,
    )
    live = _pack(np.broadcast_to(live, admitted.shape).copy())
    allowed = _pack(admitted)
    return np.array([_exposure(mask, allowed, live) for mask in events], np.int64)


def _validate(t, u, truth_t, truth_u, caps, needs, index):
    m, n = len(t), len(caps)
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
        t.shape == truth_t.shape == (m, 8, 112, 17)
        and u.shape == truth_u.shape == (m, 8, 112, 112, 4)
        and t.dtype == u.dtype == truth_t.dtype == truth_u.dtype == np.uint8
        and t.max() <= 16
        and truth_t.max() <= 16
        and truth_u.max() <= 16,
        "first or reference marks",
    )
    if u.max() > 16:
        require(
            np.all((u <= 16).all(-1) | (u == 255).all(-1)),
            "invalid or partial terminal mark",
        )


def counts(t, u, truth_t, truth_u, caps, needs, index):
    """Compare two aligned sets of mark matrices on an entire panel.

    index maps each drawing to its common matrix number. Inputs use uint8
    depths. Only predicted U may contain whole unmeasured records (four
    255s). The caller establishes the reference and the drawing order.
    """
    index = np.asarray(index)
    _validate(t, u, truth_t, truth_u, caps, needs, index)
    keys = np.column_stack((index.astype(np.intp), caps.reshape(-1, 14), needs))
    unique, weights = np.unique(keys, axis=0, return_counts=True)
    total = np.zeros((len(FIELDS), 2, 5), np.int64)
    previous = -1
    for row, weight in zip(unique, weights, strict=True):
        j = row[0]
        if j != previous:
            questions = _questions(t[j], u[j], truth_t[j], truth_u[j])
            previous = j
        cap = row[1:15].astype(np.uint8).reshape(2, 7)
        limits = cap[(np.arange(8) // 4)[:, None], _SLOT]
        entered = predicted = live = True
        for step, q in enumerate(questions):
            bound = limits[:, :, None] if step == 0 else limits[:, None, :]
            guess = _evaluate(q.predicted, bound, row[-2:], predicted)
            actual = _evaluate(q.actual, bound, row[-2:], entered)
            total[:, step] += weight * _errors(q, guess, actual, live)
            predicted, entered = guess[2], actual[2]
            live = entered & ~actual[3]
    return Counts(*total)
