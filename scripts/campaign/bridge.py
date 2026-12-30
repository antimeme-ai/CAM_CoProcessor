"""Run physical batches. Keep accounts and collapsed-class corrections private."""

import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from . import logs
from .layout import INDEX, ROW, validate_policy
from .population import CASES, REPRESENTATIVES


def executable():
    return Path(__file__).resolve().parents[2] / "target" / "release" / "cam-campaign"


def _read(blob, shape):
    if len(blob) != int(np.prod(shape)):
        raise ValueError("wrong number of native output bytes")
    return np.frombuffer(blob, np.uint8).reshape(shape)


def _records(profiles, bought):
    # Independent survey for any purchased subset, on true supplied profiles.
    w = profiles // 10 + 1
    n = (profiles % 5) // 2 + 1
    high = w > 1
    treated = high & ~(bought & (n >= 2))
    removed = 6 + w + n + treated * (4 + w + np.maximum(2, n))
    passed = high.sum(-1)
    return np.stack(
        (4 + treated.sum(-1), 4 + bought.sum(-1), passed, passed, removed.sum(-1)),
        axis=-1,
    ).astype(np.uint8)


def collect(profiles, rule, fee=13):
    """Acquire one flat stream of real profiles. Only log is a fitting input."""
    rule = logs.Rule(rule)
    fee = logs.price(fee)
    profiles = np.asarray(profiles)
    if (
        profiles.dtype != np.uint8
        or not profiles.size
        or profiles.ndim != 2
        or profiles.shape[1] != 4
        or np.any(profiles >= 25)
    ):
        raise ValueError("expected four valid profile bytes per row")
    count = len(profiles)
    with TemporaryDirectory() as root:
        path = Path(root) / "private"
        out = subprocess.run(
            [executable(), "log", str(fee), str(int(rule)), path],
            input=profiles.tobytes(),
            stdout=subprocess.PIPE,
            check=False,
        )
        out.check_returncode()
        data = _read(out.stdout, (count, 4, 2))
        audit = _read(path.read_bytes(), (count, 6))
    order = logs.validate(data, rule, fee)
    bought = data[:, :, 1] != 0
    if not (
        np.array_equal(data[:, :, 0], profiles // 10 + 1)
        and np.array_equal(data[:, :, 1], bought * ((profiles % 5) // 2 + 1))
        and np.array_equal(audit[:, 5], order)
        and np.array_equal(audit[:, :5], _records(profiles, bought))
    ):
        raise ValueError("inconsistent receipt or survey")
    return data, audit


def bills(rows, fee):
    """Signed net, in half units, using the delivered actions."""
    rows = np.asarray(rows)
    if rows.dtype != np.uint8 or rows.shape[-1:] != (6,):
        raise ValueError("expected six audit bytes")
    strokes, points, declared = np.moveaxis(rows[..., :3].astype(np.int64), -1, 0)
    return 112 * declared - 24 * strokes - logs.price(fee) * points


def audit(policies, fee):
    policies = np.asarray(policies)
    validate_policy(policies)
    if policies.ndim != 2:
        raise ValueError("use a two-dimensional policy batch")
    out = subprocess.run(
        [executable(), "audit", str(logs.price(fee))],
        input=policies.tobytes(),
        stdout=subprocess.PIPE,
        check=True,
    )
    return _read(out.stdout, (len(policies), 2401, 6))


def _purchase_masks():
    # Order byte and count determine the inspected set. 16 is invalid.
    masks = np.full((5, 256), 16, np.uint8)
    for count in range(5):
        for code in range(4**count):
            mask = 0
            for j in range(count):
                mask |= 1 << ((code >> (2 * j)) & 3)
            if mask.bit_count() == count:
                masks[count, code] = mask
    return masks


def _bills_by_subset():
    records = np.zeros((17, 2401, 5), np.uint8)
    for mask in range(16):
        bought = np.broadcast_to(
            (mask & (1 << np.arange(4))) > 0, REPRESENTATIVES.shape
        )
        records[mask] = _records(REPRESENTATIVES, bought)
        invalid = np.any(bought & (REPRESENTATIVES < 10), axis=1)
        records[mask, invalid] = 0
    return records


_MASKS = _purchase_masks()
_EXPECTED = _bills_by_subset()
# All representatives of west 1 are profile 0 with north 1. Its integrated
# actual value is 1.99. Only population audits require the correction.
_CORRECTION = (REPRESENTATIVES < 10).sum(-1) * 99


@dataclass(frozen=True)
class Scores:
    net: np.ndarray
    strokes: np.ndarray
    points: np.ndarray
    declarations: np.ndarray
    passes: np.ndarray
    removed: np.ndarray


@lru_cache(maxsize=1)
def _replay_tables():
    """Private replay from an inspected subset and the issued action.

    Low byte adds piece numbers already shifted into their order slots.
    The next byte adds the purchase count. The top field is the next
    inspected subset, with 16 marking a terminal path. Zero action ends
    the route. One last-two action includes its promised final purchase.
    """
    address = np.zeros((17, 2401), np.int16)
    moves = np.full((17, 2401, 32), 16 << 16, dtype=np.int32)
    for c, values in enumerate(CASES.tolist()):
        for mask in range(16):
            selected = [i for i in range(4) if (mask >> i) & 1]
            if any(not values[i] for i in selected):
                continue
            pending = [i for i in range(4) if values[i] and i not in selected]
            if not pending or (len(pending) == 1 and selected):
                continue
            h = INDEX[tuple(sorted(values[i] - 1 for i in selected))]
            twos = [i for i in pending if values[i] <= 3]
            threes = [i for i in pending if values[i] > 3]
            address[mask, c] = ROW[h, len(twos), len(threes)]
            shift = 2 * len(selected)
            for w, g in enumerate((twos, threes), 2):
                if not g:
                    continue
                first = g[0]
                one = (first << shift) + (1 << 8)
                if len(pending) != 2:
                    after = mask | (1 << first) if len(pending) > 2 else 16
                    moves[mask, c, w] = (after << 16) + one
                    continue
                other = sum(pending) - first
                bit = (values[first] - 1) % 3
                for plan in range(8):
                    last = (
                        ((other << (shift + 2)) + (1 << 8)) if plan & (1 << bit) else 0
                    )
                    moves[mask, c, w + 4 * plan] = (16 << 16) + one + last
    return address, moves


def _verify_orders(rows, policies):
    validate_policy(policies)
    if policies.shape != (len(rows), 285):
        raise ValueError("one issued policy required per deployment")
    address, moves = _replay_tables()
    idx = np.arange(len(rows))[:, None]
    case = np.arange(2401)
    purchases = np.zeros(rows.shape[:2], np.int32)
    mask = 0
    for _ in range(3):  # up to two ordinary purchases, then the joint plan
        code = policies[idx, address[mask, case]]
        step = moves[mask, case, code]
        purchases += step & 65535
        mask = step >> 16
    if not (
        np.array_equal(4 + (purchases >> 8), rows[:, :, 1])
        and np.array_equal(purchases & 255, rows[:, :, 5])
    ):
        raise ValueError("purchases disagree with the issued policy")


def score(rows, weights, fee, policies):
    """Material average in hundredths and net in halves until final division."""
    rows = np.asarray(rows)
    weights = np.asarray(weights)
    if (
        rows.dtype != np.uint8
        or rows.ndim != 3
        or not rows.size
        or rows.shape[1:] != (2401, 6)
    ):
        raise ValueError("expected ordered cases with six audit bytes")
    if weights.dtype != np.int64 or weights.shape != (2401,) or np.any(weights <= 0):
        raise ValueError("invalid case weights")
    denominator = int(weights.sum())
    if denominator not in (8 * 500**4, 4000**4) or np.any(weights > denominator):
        raise ValueError("invalid total")
    points = rows[:, :, 1]
    if np.any((points < 4) | (points > 8)):
        raise ValueError("invalid purchase count")
    mask = _MASKS[points - 4, rows[:, :, 5]]
    if not np.array_equal(_EXPECTED[mask, np.arange(2401)], rows[:, :, :5]):
        raise ValueError("incorrect material, purchases or completion")
    _verify_orders(rows, np.asarray(policies))
    total = weights @ rows[:, :, :5].astype(np.int64)
    removal = (100 * total[:, 4] + weights @ _CORRECTION) / denominator / 100
    net = bills(rows, fee) @ weights / denominator / 2
    return Scores(net, *(total[:, :4] / denominator).T, removal)
