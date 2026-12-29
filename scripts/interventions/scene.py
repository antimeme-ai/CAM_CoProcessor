"""Read native CAMVIEW1 replays. The simulator alone computes cutting responses."""

from dataclasses import dataclass
from functools import lru_cache
from struct import Struct

import numpy as np

from .streams import _PREFIXES

_HEADER = Struct("<8s4I")
_X = np.arange(225) % 25
_Y = np.arange(225) // 25


def _segments():
    # One dwell, then increasing horizontal and vertical endpoints.
    for y in range(2, 7):
        for x in range(2, 23):
            center = 25 * y + x
            for u in range(x, min(23, x + 5)):
                yield center, 25 * y + u
            for v in range(y + 1, 7):
                yield center, 25 * v + x


_SEGMENTS = tuple(_segments())
_LAST = 225 + 16 * len(_SEGMENTS)


@dataclass(frozen=True, slots=True)
class Scene:
    """Stop occupies row zero. Body columns follow ascending live bits."""

    lower: np.ndarray
    upper: np.ndarray
    initial: np.ndarray
    codes: np.ndarray
    outcomes: np.ndarray
    surfaces: np.ndarray
    masks: np.ndarray


def command(code) -> tuple[int, int, int, int]:
    """Return kind, first site, observed site and nominal depth."""
    if (isinstance(code, bool) or not isinstance(code, (int, np.integer))
            or not 0 <= code <= _LAST):
        raise ValueError("invalid intervention code")
    code = int(code)
    if code == 0:
        return 0, 0, 0, 0
    if code <= 225:
        return 1, code - 1, code - 1, 0
    depth, segment = divmod(code - 226, len(_SEGMENTS))
    return 2, *_SEGMENTS[segment], depth + 1


@lru_cache(maxsize=256)
def _support(start, end, radius):
    dx = _X - np.clip(_X, start % 25, end % 25)
    dy = _Y - np.clip(_Y, start // 25, end // 25)
    return dx * dx + dy * dy <= radius * radius


def _check_goal(goal, lower, upper):
    # Independently check even the untouched sites in the displayed bands.
    index, local = divmod(goal - 1, 180)
    family = index + 1
    t = (3, 5, 6, 7, 8, 10, 12, 14, 15)[local // 20]
    e, s, b = local // 10 % 2, 2 * (local // 5 % 2), local % 5
    lo, hi = np.zeros((2, 225), dtype=np.uint8)
    hi[_support(104, 104, 2)] = 7
    hi[_support(112, 112 + s, 2)] = t + e
    right = 114 + s
    targets = ([112], [right], _support(112, 112, 1), [110, right],
               _support(112, 112, 2), [110, right], [112], [86, 138], [62, 112, right])
    lo[targets[index]] = t
    if family == 6:
        lo[112] = 1
    elif family == 7:
        lo[111] = 1
    if b:
        patch = _support(120, 120, 1 if b == 4 else 2)
        hi[patch] = t + e
        if b == 4:
            lo[patch] = t
        else:
            lo[122 if b == 2 else 120] = 1 if b == 3 else t
    if not (np.array_equal(lower, lo) and np.array_equal(upper, hi)):
        raise ValueError("goal bands disagree with the fixture")


def _calibration(history, mask, initial, bodies):
    paid = next((p for h, bits, p in _PREFIXES if (h, bits) == (history, mask)), None)
    if paid is None:
        raise ValueError("impossible calibration group")
    # Every live witness has the same center reading. The retained prefix
    # table supplies its total depth over the narrow and wide discs.
    depth = paid // sum(5 if i < 4 else 13 for i in bodies)
    for i, z in zip(bodies, initial):
        expected = depth * _support(104, 104, 1 if i < 4 else 2)
        if not np.array_equal(z, expected):
            raise ValueError("incorrect witness surface")


def _step(code, radius, before, after, encoded):
    kind, start, end, depth = command(code)
    if encoded != (int(after[end]) + 1 if kind else 0):
        raise ValueError("endpoint reading disagrees with surface")
    if kind != 2:
        if not np.array_equal(before, after):
            raise ValueError("probe or stop changed stock")
        return
    support = _support(start, end, radius)
    # A previous cut can leave the endpoint deeper than the new floor.
    # Recover the floor from the shallowest *recorded* site on the support.
    floor = after[support].min()
    if (floor > max(depth, before[support].min())
            or not np.array_equal(after, np.maximum(before, floor * support))):
        raise ValueError("cut displaced stock outside its support or left inconsistent depths")


def _verify(lower, upper, initial, bodies, codes, outcomes, surfaces, info):
    if np.any(surfaces > upper):
        raise ValueError("depth exceeds goal limit")
    absent = np.ones(8, dtype=bool)
    absent[bodies] = False
    if outcomes[:, 8:][:, absent].any():
        raise ValueError("word for absent body")
    words = outcomes[:, 8 + bodies]
    first = words & 31
    second = (words >> 5) & 16383
    last = (words >> 19) & 31
    for i, code in enumerate(codes):
        for j, body in enumerate(bodies):
            mid, end = surfaces[i, j]
            radius = 1 if body < 4 else 2
            _step(code, radius, initial[j], mid, first[i, j])
            _step(second[i, j], radius, mid, end, last[i, j])

    # The last reading only refines the group established by the first.
    same = first[:, :, None] == first[:, None, :]
    final = same & (last[:, :, None] == last[:, None, :])
    bits = 1 << bodies
    masks = np.stack((same @ bits, final @ bits), axis=-1).astype(np.uint8)
    if np.any(same & (second[:, :, None] != second[:, None, :])):
        raise ValueError("different continuations in one observation group")

    missing = lower.astype(np.int16) - surfaces
    work = np.maximum(0, missing).sum(axis=-1)
    optional = np.maximum(0, -missing[:, :, 1]).sum(axis=-1)
    complete = (~same | (work[:, None, :, 0] == 0)).all(axis=-1)
    if np.any(complete & (second != 0)):
        raise ValueError("acted after confirmed completion")
    passed = work[:, :, 1] == 0
    declared = (~final | passed[:, None, :]).all(axis=-1)
    if not np.array_equal(words >> 24, declared):
        raise ValueError("declaration disagrees with surviving surfaces")

    n = len(bodies)
    groups = (same.argmax(axis=-1) == np.arange(n)).sum(axis=1)
    totals = np.column_stack((
        declared.sum(axis=1), passed.sum(axis=1), work[:, :, 1].sum(axis=1),
        (codes != 0) * n + (second != 0).sum(axis=1), optional.sum(axis=1),
        ((codes > 0) & (codes <= 225)) * n + ((second > 0) & (second <= 225)).sum(axis=1),
        groups * (codes != 0),
    ))
    if not np.array_equal(totals, outcomes[:, :7]):
        raise ValueError("incorrect physical, branch or material totals")

    gain = work[0, :, 0] - work[1:, :, 0]
    split = (n * n - same[1:].sum(axis=(1, 2))) // 2
    # Only patches A and B have required cells, separated by column 17.
    pending = missing[1:, :, 0] > 0
    both = pending[:, :, _X < 17].any(axis=2) & pending[:, :, _X > 17].any(axis=2)
    immediate = np.column_stack((gain.sum(axis=1), gain.min(axis=1), split, (~both).sum(axis=1)))
    if not np.array_equal(immediate, info[:, 1:]):
        raise ValueError("opening effects disagree with the offer")
    masks.flags.writeable = False
    return masks


def read(data: bytes, key, info, outcomes, stop) -> Scene:
    """Check all scene records against a single audited case before display."""
    if not isinstance(data, bytes) or len(data) < _HEADER.size:
        raise ValueError("expected CAMVIEW1 bytes")
    magic, goal, history, mask, m = _HEADER.unpack_from(data)
    key = np.asarray(key)
    if (magic != b"CAMVIEW1" or key.dtype.kind not in "ui"
            or not np.array_equal(key, (goal, history, mask))
            or not 1 <= goal <= 1620 or not 1 <= mask <= 255 or not 1 <= m <= _LAST):
        raise ValueError("incorrect scene header")
    info, outcomes, stop = map(np.asarray, (info, outcomes, stop))
    if (info.shape != (m, 5) or outcomes.shape != (m, 16) or stop.shape != (2,)
            or any(a.dtype.kind not in "ui" for a in (info, outcomes, stop))):
        raise ValueError("invalid audit input")
    bodies = np.flatnonzero(mask & (1 << np.arange(8)))
    n = len(bodies)
    dtype = np.dtype([("code", "<u4"), ("outcome", "<u4", 16),
                      ("surfaces", "u1", (n, 2, 225))])
    grid_start = _HEADER.size + len(_SEGMENTS) * 8
    pos = grid_start + (n + 2) * 225
    if len(data) != pos + (m + 1) * dtype.itemsize:
        raise ValueError("incorrect scene length")
    segments = np.frombuffer(data, "<u4", 2 * len(_SEGMENTS), _HEADER.size).reshape(-1, 2)
    if not np.array_equal(segments, _SEGMENTS):
        raise ValueError("segment catalogue disagrees with command codes")
    grids = np.frombuffer(data, "u1", pos - grid_start, grid_start).reshape(-1, 225)
    lower, upper, initial = grids[0], grids[1], grids[2:]
    _check_goal(goal, lower, upper)
    _calibration(history, mask, initial, bodies)

    rows = np.frombuffer(data, dtype, m + 1, pos)
    codes, audit, surfaces = rows["code"], rows["outcome"], rows["surfaces"]
    root = [0, 0, int(stop[0]), 0, int(stop[1])] + [0] * 11
    if (codes[0] or np.any(codes[1:] <= codes[:-1]) or not np.array_equal(codes[1:], info[:, 0])
            or not np.array_equal(audit[0], root) or not np.array_equal(audit[1:], outcomes)):
        raise ValueError("scene does not match stop and ordered audit records")
    masks = _verify(lower, upper, initial, bodies, codes, audit, surfaces, info)
    return Scene(lower, upper, initial, codes, audit, surfaces, masks)
