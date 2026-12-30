"""Change an imagined history while keeping the paid outcomes fixed."""

from dataclasses import dataclass, fields
from enum import IntEnum

import numpy as np

from scripts.advance.data import MASKS, MEMBER, locate, require, same

from . import contact, fidelity, search, virtual
from .value import ACTIVE, codes, matrix_scores


class Mode(IntEnum):
    ORIGINAL = 0
    RECONSTRUCTION = 1
    TEACHER = 2
    UNAVAILABLE = 3
    TRANSLATE = 4
    REENCODE = 5
    ROTATE = 6
    EQUAL = 7
    REPAIR = 8
    ENDPOINT = 9
    MINIMUM = 10


@dataclass(frozen=True)
class Variant:
    mode: Mode
    t: np.ndarray
    u: np.ndarray
    donor: np.ndarray | None = None


@dataclass(frozen=True)
class Decision:
    t: np.ndarray
    u: np.ndarray
    plans: search.Plans
    codes: np.ndarray
    result: virtual.Replay
    index: np.ndarray


def decide(q, t, u, oracle=None, *, central=False, missing=False, workers=1):
    """Assess one proposal. Only the calibrated oracle may come first."""
    p = q.menu(t, u, workers, central=central, missing=missing)
    if oracle is None:
        actual_t, actual_u = t, u
    else:
        actual_t, actual_u = oracle.t, oracle.u
    r = virtual.replay(
        p, t, u, actual_t, actual_u, q.caps, q.needs, q.index, missing=missing
    )
    if oracle is None:
        same(p.count, r.count, "self replay")
    else:
        require(
            (r.count <= oracle.plans.count).all(),
            "replayed tree exceeds small-menu maximum",
        )
    return Decision(t, u, p, codes(matrix_scores(p.count)), r, q.index)


def local(q, t, table, short):
    missing, holes = contact.after(q.bits, t, table)
    result, mask = contact.after(q.bits, t, table, short)
    same(holes, mask, "different missing references")
    return (Variant(Mode.UNAVAILABLE, t, missing), Variant(Mode.TRANSLATE, t, result))


def alternatives(model, q, truth, free, rare, table, short):
    """Run on one CPU thread in the same fixed shapes as the original release."""
    from . import neural

    def predict(mode, **kwargs):
        return neural.predict(model, q.bits, mode=mode, **kwargs)

    if model.encoder is not None:
        yield Variant(
            Mode.RECONSTRUCTION,
            *predict(neural.Mode.RECONSTRUCT, measured_t=truth.t, measured_u=truth.u),
        )
    yield Variant(Mode.TEACHER, *predict(neural.Mode.TEACHER, measured_t=truth.t))
    yield from local(q, free.t, table, short)
    t, u = predict(neural.Mode.REENCODE)
    same(t, free.t, "changed first after decoding")
    yield Variant(Mode.REENCODE, t, u)
    for k, target in [
        (neural.Mode.ROTATE, Mode.ROTATE),
        (neural.Mode.EQUAL, Mode.EQUAL),
    ]:
        donor = neural.sources(k, truth.t)
        t, u = predict(k, **({"measured_t": truth.t} if k == neural.Mode.EQUAL else {}))
        same(t, free.t, "changed first in memory exchange")
        # No first-slot identity enters the second network outside its memory.
        # This equality is a separate check on all the recomputed logits' argmaxes.
        moved = free.u[
            np.arange(len(t))[:, None, None], np.arange(8)[None, :, None], donor
        ]
        same(u, moved, "different continuation at identical memory and command")
        yield Variant(target, t, u, donor)
    yield Variant(Mode.REPAIR, free.t, fidelity.substitute(free.u, truth.u, rare))


def erasures(truth, no_endpoint, no_minimum, novel):
    """Ablate each quantity at missing patterns only. Verify both structural nulls."""
    for control, k, ending in [
        (no_endpoint, Mode.ENDPOINT, 3),
        (no_minimum, Mode.MINIMUM, 2),
    ]:
        same(control.t, truth.t, "altered first history")
        null = novel.pattern % 4 == ending
        same(
            fidelity.substitute(truth.u, control.u, null),
            truth.u,
            "violated measured null",
        )
        yield Variant(k, truth.t, fidelity.substitute(truth.u, control.u, novel.rare))


@dataclass(frozen=True)
class Delta:
    counts: np.ndarray
    vectors: np.ndarray
    openings: np.ndarray
    later: np.ndarray
    wrong: np.ndarray
    incorrect_vectors: np.ndarray
    over: np.ndarray
    under: np.ndarray
    switched: np.ndarray
    off_price: np.ndarray
    before: np.ndarray
    earned: np.ndarray
    calibrated: np.ndarray
    gain: np.ndarray
    loss: np.ndarray
    wins: np.ndarray
    losses: np.ndarray
    over_calibrated: np.ndarray
    below_calibrated: np.ndarray
    fit_loss: np.ndarray
    reply_plans: np.ndarray
    removed: np.ndarray
    added: np.ndarray
    new_actions: np.ndarray

    def rows(self):
        return np.column_stack([getattr(self, f.name) for f in fields(self)]).astype(
            np.int64
        )


def branches(decision):
    """Price a later action by the reply that selects it, including an explicit stop."""
    p = decision.plans
    k, h = np.nonzero(MEMBER)
    first = p.first[:, k]
    action = np.where((first > 0) & (first <= 112), first - 1, 0)
    y = decision.t[decision.index[:, None], h, action, 3 + action // 16]
    y = np.where(first <= 112, y, 0)
    rows = np.arange(len(first))[:, None]
    mapping = np.full((*p.first.shape, 17), 255, np.uint8)
    mapping[rows, k, y] = np.where(first > 0, p.next[:, k, h], 255)
    return mapping


def _reply_changes(before, after):
    same(before.index, after.index, "different matrix assignments")
    a, b = branches(before), branches(after)
    moved = (a != b) & (before.plans.first == after.plans.first)[..., None]
    return (
        moved.any(axis=2),
        (moved & (b == 255)).sum(axis=2),
        (moved & (a == 255)).sum(axis=2),
        (moved & (a != 255) & (b != 255)).sum(axis=2),
    )


def changes(before, after, oracle, j):
    """Report one row per drawing. The issued price is the only path into J."""
    n = len(oracle.codes)
    require(
        j.shape == (n, 7) and j.dtype.kind in "iu" and np.all((0 <= j) & (j <= 9216)),
        "J table",
    )

    def pay(offer):
        require(
            offer.codes.shape == (n,) and offer.codes.dtype.kind in "iu", "price column"
        )
        return j[np.arange(n), locate(ACTIVE, offer.codes)].astype(np.int64)

    old = pay(before)
    new = pay(after)
    reference = pay(oracle)
    delta = new - old
    a, b = before.plans, after.plans
    changed = a.count != b.count
    wrong = b.count.astype(int) - oracle.plans.count.astype(int)
    opening = a.first != b.first
    later = (a.next != b.next).any(axis=2) & ~opening
    switched = before.codes != after.codes
    require(not delta[~switched].any(), "earned work changed without a price change")
    score = matrix_scores(oracle.plans.count)
    return Delta(
        changed.sum(axis=1),
        changed.any(axis=1),
        opening.sum(axis=1),
        later.sum(axis=1),
        (wrong != 0).sum(axis=1),
        (wrong != 0).any(axis=1),
        np.maximum(0, wrong).sum(axis=1),
        np.maximum(0, -wrong).sum(axis=1),
        switched,
        after.codes != oracle.codes,
        old,
        new,
        reference,
        np.maximum(0, delta),
        np.maximum(0, -delta),
        delta > 0,
        delta < 0,
        np.maximum(new - reference, 0),
        np.maximum(reference - new, 0),
        score.max(axis=1) - score[np.arange(n), locate(ACTIVE, after.codes)],
        *(x.sum(axis=1) for x in _reply_changes(before, after)),
    )


def compare(values, w):
    require(
        values.ndim == 2
        and values.dtype.kind in "iu"
        and w.shape == (len(values),)
        and w.dtype.kind in "iu"
        and (w > 0).all(),
        "weighted rows",
    )
    return values.astype(np.int64) * w.astype(np.int64)[:, None]


CHANGE = " ".join(f.name for f in fields(Delta))
REPLAY = " ".join(f.name for f in fields(virtual.Replay) if f.name != "count")
SUPPORT = f"mask drawings predicted optimal replayed over under errors openings later reply_plans removed added new_actions {REPLAY}"


def support(a, truth):
    result = a.result
    n = len(a.codes)
    actual = truth.plans
    v = a.plans.count.astype(np.int64)
    diff = v - actual.count
    opening = a.plans.first != actual.first
    onward = (a.plans.next != actual.next).any(axis=2) & ~opening
    same(
        v - result.count, result.false_positive - result.false_negative, "replay losses"
    )
    require((result.count <= actual.count).all(), "inadmissible tree score")
    rows = [
        v,
        actual.count,
        result.count,
        np.maximum(diff, 0),
        np.maximum(-diff, 0),
        diff != 0,
        opening,
        onward,
        *_reply_changes(truth, a),
    ]
    rows.extend(getattr(result, f.name) for f in fields(result) if f.name != "count")
    return np.column_stack(
        (MASKS, np.full(21, n), *(x.sum(axis=0, dtype=np.int64) for x in rows))
    )
