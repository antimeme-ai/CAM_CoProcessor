"""The observation side. No profiles, survey, law or population IDs."""

from enum import IntEnum

import numpy as np


class Rule(IntEnum):
    DIRECT = 0
    FULL = 1
    PRODUCTIVE = 2
    HIGHS = 3
    SPARSE = 4
    INTERMEDIATE = 5


def price(value):
    if value not in (13, 14):
        raise ValueError("use a half-unit fee of 13 or 14")
    return int(value)


def validate(data, rule, fee=13):
    """Check that the proposed log could have been bought. Return packed order.

    Input shape ends with (campaign, piece, axis). The west record defines
    eligibility. A missing north is never used as a low reply.
    """
    data = np.asarray(data)
    if (
        data.dtype != np.uint8
        or not data.size
        or data.ndim < 3
        or data.shape[-2:] != (4, 2)
    ):
        raise ValueError("expected groups of four byte pairs")
    rule = Rule(rule)
    fee = price(fee)
    w, n = data[..., 0], data[..., 1]
    if np.any((w < 1) | (w > 3) | (n > 3)):
        raise ValueError("invalid level-two response")
    a, b = (w == 2).sum(-1), (w == 3).sum(-1)
    bigger = np.where(a >= b, 2, 3)[..., None]
    priority = np.where(w == 1, 2, np.where(w == bigger, 0, 1))
    ids = np.argsort(priority, axis=-1, kind="stable")
    types = np.take_along_axis(w, ids, axis=-1)
    replies = np.take_along_axis(n, ids, axis=-1)
    hi = np.maximum(a, b)
    lo = np.minimum(a, b)
    triple = (hi == 3) & (lo == 1)
    codes = replies[..., :3].astype(np.int16) @ np.array([100, 10, 1], np.int16)
    if rule == Rule.HIGHS:
        triple &= np.all(replies[..., :3] >= 2, axis=-1)
    elif rule == Rule.SPARSE:
        triple &= np.isin(codes, [221, 231, 331, 223])
    elif rule == Rule.INTERMEDIATE:
        triple &= np.isin(codes, [221, 331, 223, 233])
    else:
        triple &= False
    count = np.zeros(w.shape[:-1], dtype=np.uint8)
    order = np.zeros_like(count)
    for j in range(4):
        t = types[..., j]
        if rule == Rule.DIRECT:
            need = np.zeros_like(hi, dtype=bool)
        elif rule == Rule.FULL:
            need = t > 1
        else:
            group = np.where(t == 2, a, b)
            same = types[..., :j] == t[..., None]
            prefix = np.all(~same | (replies[..., :j] >= 2), axis=-1)
            need = (t > 1) & (group > 1) & prefix
            # With four of a type, HH pays for both later questions.
            # At 6.5 the third follows HL too, the last follows HLH.
            if j == 2 and fee == 13:
                need |= (hi == 4) & (replies[..., 0] >= 2)
            if j == 3:
                keep = (replies[..., 1] >= 2) | ((fee == 13) & (replies[..., 2] >= 2))
                need |= ((hi == 4) & (replies[..., 0] >= 2) & keep) | triple
        if not np.array_equal(replies[..., j] != 0, need):
            raise ValueError(f"unpaid or missing north at grouped position {j}")
        order |= (ids[..., j] * need).astype(np.uint8) << (2 * count)
        count += need
    return order


def read(folder, rule, *, split=None, example=False):
    """Read an immutable training bank regardless of access to the evaluator."""
    bank = np.load(folder / f"{int(Rule(rule))}.npy", allow_pickle=False, mmap_mode="r")
    if bank.ndim != 6 or bank.shape[:4] not in (
        (2, 1, 1, 512),
        (2, 12, 3, 4096),
        (2, 96, 3, 4096),
    ):
        raise ValueError("unexpected task, repeat or campaign count")
    if example and bank.shape != (2, 1, 1, 512, 4, 2):
        raise ValueError("use a small development example")
    if split is not None and (split not in (0, 1) or bank.shape[1] != (12, 96)[split]):
        raise ValueError("unexpected task split")
    for family in bank:
        # Keep the peak memory independent of campaign corpus size.
        for start in range(0, len(family), 8):
            validate(family[start : start + 8], rule)
    return bank
