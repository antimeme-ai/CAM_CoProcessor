"""Little-endian CAMRANK1 records. See docs/INTERVENTION_PLAN.md §7."""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from struct import Struct

import numpy as np

from .learner import Training


@dataclass(frozen=True, slots=True)
class Public:
    """State keys are goal, history and live mask. Offsets index info and u."""

    keys: np.ndarray
    x: np.ndarray
    offsets: np.ndarray
    info: np.ndarray
    u: np.ndarray

    @property
    def sizes(self):
        return _POPCOUNT[self.keys[:, 2]]


@dataclass(frozen=True, slots=True)
class Audit:
    """One metadata row per state and one complete outcome per representative."""

    meta: np.ndarray
    outcomes: np.ndarray


_HEADER = Struct("<8sIII")
_STATE = Struct("<4I")
_OPENING = np.dtype([("info", "<u4", 5), ("u", "<f8", 9)])
_BRANCH = np.dtype([("reading", "<u4"), ("mass", "<u4"), ("x", "<f8", 12)])
_FOLDS = (range(1, 13), range(1, 901), range(901, 1621))
_POPCOUNT = np.array([i.bit_count() for i in range(256)], dtype=np.intp)
_SITES = 225
# Segment enumeration in src/geometry.rs, then 16 depths in increasing order.
_LENGTHS = np.array([length for y in range(2, 7) for x in range(2, 23)
                     for length in (*range(min(5, 23 - x)), *range(1, 7 - y))])
_LAST = _SITES + len(_LENGTHS) * 16


def _prefixes():
    """Order by observed dwell and ring readings. Each dwell pays for 5 or 13 sites."""
    yield 0, 255, 0
    for history in range(1, 5):
        groups = ((2, 136), (3, 68), (4, 34), (5, 17)) if history % 2 else (
            (4, 204), (6, 34), (7, 17))
        for y, mask in groups:
            for live in ((mask,) if history < 3 else (mask & 15, mask & 240)):
                yield history, live, y * (live.bit_count() * 5 + (live & 240).bit_count() * 8)


_PREFIXES = tuple(_prefixes())


def _work(goal):
    # Number of full-depth sites plus the depth-one exceptions in §3 of INTERVENTIONS.
    family, local = divmod(goal - 1, 180)
    t = (3, 5, 6, 7, 8, 10, 12, 14, 15)[local // 20]
    b = local % 5
    sites = (1, 1, 5, 2, 13, 2, 1, 2, 3)[family] + (0, 1, 1, 0, 5)[b]
    return sites * t + (family in (5, 6)) + (b == 3)


def _take(stream, size):
    block = stream.read(size)
    if len(block) != size:
        raise ValueError("truncated record")
    return block


def _rows(stream, dtype, count):
    dtype = np.dtype(dtype)
    return np.frombuffer(_take(stream, dtype.itemsize * count), dtype=dtype)


def _require(ok, reason):
    if not np.all(ok):
        raise ValueError(reason)


def _unit(a):
    _require((a >= 0) & (a <= 1), "nonfinite or unscaled features")


def _close(a, expected, reason):
    # The Rust summary averages up to eight already-normalized spans/fractions.
    _require(np.abs(a - expected) < 1e-12, reason)


def _summary(x):
    _unit(x)
    sites, work = x[..., 5] * 32, x[..., 6] * 512
    _require((sites <= work) & (work <= 16 * sites), "unfinished site count and work disagree")


def _public(x, info, u, mask, w):
    n = mask.bit_count()
    _summary(x)
    _unit(u)
    _require(x[:4] == [n / 8, *((mask & bits).bit_count() / n for bits in (240, 204, 170))],
             "state summary disagrees with live bodies")
    _require(x[6] == w / 512 and x[4] in (.5, 1.), "incorrect starting work or components")
    code, gain, least, split, connected = info.astype(np.int64).T
    _require((code >= 1) & (code <= _LAST), "invalid opening code")
    _require(code[1:] > code[:-1], "unordered or duplicate opening")
    probe = code <= _SITES
    index = code - _SITES - 1
    pairs = n * (n - 1) // 2
    _require((u[:, 0] == probe) & (u[:, 1] == np.where(probe, 0, 1 + index // len(_LENGTHS)) / 16)
             & (u[:, 2] == np.where(probe, 0, _LENGTHS[index % len(_LENGTHS)]) / 4),
             "request and action features disagree")
    span = 24 * x[8] + 8 * x[9]
    remaining = 32 * u[:, 7]
    _require(remaining <= span + 1e-12, "opening increased the unfinished span")
    _close(remaining[gain == 0], span, "unfinished span changed without progress")
    finished = u[:, 5] * n
    _require((least * n <= gain) & (gain <= least + (n - 1) * w) & (least <= w)
             & (finished == np.floor(finished)) & (finished * w <= gain)
             & (gain <= n * (w - 1) + finished) & (finished <= connected)
             & (~probe | ((gain == 0) & (split > 0))), "inconsistent immediate counts")
    _require((u[:, 3] == gain / (n * w)) & (u[:, 4] == least / w)
             & (u[:, 6] == split / max(1, pairs)) & (split <= pairs)
             & (u[:, 8] == connected / n), "opening statistics and features disagree")


@lru_cache(maxsize=256)
def _body_counts(mask):
    """All possible branch sizes and marginal counts within this live set."""
    possible = np.zeros((9, 9, 9, 9), dtype=bool)
    subset = mask
    while subset:
        possible[tuple((subset & bits).bit_count() for bits in (255, 240, 204, 170))] = True
        subset = (subset - 1) & mask
    return possible


def _teach(stream, x, info, u, mask, w):
    n = mask.bit_count()
    labels = _rows(stream, "<u4", 2 * len(info)).reshape(-1, 2)
    counts = labels[:, 1].astype(np.intp)
    _require((counts >= 1) & (counts <= n) & (labels[:, 0] <= n), "invalid teaching counts")
    starts = np.cumsum(counts) - counts
    branches = _rows(stream, _BRANCH, int(counts.sum()))
    mass, successor = branches["mass"].astype(np.int64), branches["x"]
    _require((mass > 0) & (mass <= n), "branch size outside support")
    _summary(successor)
    # A complete observation group declares immediately. A legal cut has
    # connected support, so it cannot finish two remaining disjoint patches.
    guaranteed = np.add.reduceat(mass * (successor[:, 6] == 0), starts)
    _require((guaranteed <= labels[:, 0]) & (labels[:, 0] <= info[:, 4]),
             "declaration label outside continuation bounds")
    _require(successor[:, 0] * 8 == mass, "branch size disagrees with successor")
    _close(successor[:, 11], x[11], "permitted grid changed")
    bodies = mass[:, None] * successor[:, 1:4]
    _close(bodies, np.rint(bodies), "fractional body count")
    _require(_body_counts(mask)[mass, *np.rint(bodies).astype(np.intp).T],
             "impossible posterior body counts")
    _close(np.add.reduceat(bodies, starts, axis=0), n * x[1:4], "body counts changed")
    _require(np.add.reduceat(mass, starts) == n, "branch masses do not sum to support")
    _require(n * n - np.add.reduceat(mass * mass, starts) == 2 * info[:, 3],
             "reading groups disagree with separation count")
    # Weighted successor summaries must recover the same immediate action effects.
    totals = np.add.reduceat(successor[:, [4, 6, 8, 9]] * mass[:, None], starts, axis=0)
    _close(totals[:, 0] * 2, n * (2 - u[:, 8] - u[:, 5]), "component count changed")
    _close(totals[:, 1] * 512, n * w - info[:, 1], "gain disagrees with successor work")
    _close(totals[:, 2] * 24 + totals[:, 3] * 8, n * 32 * u[:, 7], "span changed")
    return labels, branches


def _outcomes(rows, codes, mask, w, paid, info=None, u=None):
    """Check selected or forced trees together for one common set of live bodies."""
    if not len(rows):
        return
    n = mask.bit_count()
    dec, passed, left, actions, optional, probes, groups, work = rows[:, :8].astype(np.int64).T
    active = np.array([bool(mask & (1 << b)) for b in range(8)])
    words = rows[:, 8:]
    _require(words[:, ~active] == 0, "nonzero absent body")
    words = words[:, active]
    first = words & 31
    second = (words >> 5) & 16383
    last = (words >> 19) & 31
    declared = words >> 24
    _require((first >= 1) & (first <= 17) & (second <= _LAST)
             & ((second == 0) == (last == 0)) & (last <= 17) & (declared <= 1),
             "invalid reading, second request or reserved bits")
    _require((declared.sum(axis=1) == dec) & (passed >= dec) & (passed <= n)
             & (left >= n - passed) & (left <= (n - passed) * w)
             & (optional >= paid) & (optional <= n * _SITES * 16), "invalid terminal totals")
    _require((actions == n + (second > 0).sum(axis=1))
             & (probes == (codes <= _SITES) * n + ((second > 0) & (second <= _SITES)).sum(axis=1)),
             "intervention or probe count disagrees with tree")

    # Pairwise comparisons need at most 8 × 8 entries per candidate. Equal
    # observations admit one continuation, then one declaration per final group.
    same = first[:, :, None] == first[:, None, :]
    final = same & (last[:, :, None] == last[:, None, :])
    _require(~same | (second[:, :, None] == second[:, None, :]), "inconsistent second choice")
    _require(~final | (declared[:, :, None] == declared[:, None, :]), "inconsistent declaration")
    leader = same.argmax(axis=2) == np.arange(n)
    terminal = final.argmax(axis=2) == np.arange(n)
    _require(groups == leader.sum(axis=1), "incorrect branch count")
    _require((terminal & (declared == 0)).sum(axis=1) <= n - passed,
             "every undeclared group needs a nonconforming body")
    # A branch that stops complete immediately performs no terminal scan.
    searched = (leader & ((second != 0) | (declared == 0))).sum(axis=1)
    _require((work >= _SITES * searched) & (work <= _LAST * searched), "invalid search work")
    if info is not None:
        _require(n * n - same.sum(axis=(1, 2)) == 2 * info[:, 3], "wrong body partition")
        remaining = w * n - info[:, 1].astype(np.int64)
        done = u[:, 5] * n
        # Stops and probes preserve the physical result of the opening.
        second_cut = second > _SITES
        certified = ((declared == 1) & ~second_cut).sum(axis=1)
        _require((passed <= info[:, 4]) & (searched <= n - done)
                 & (left <= remaining) & (passed >= done) & (certified <= done)
                 & (second_cut.any(axis=1) | ((left == remaining) & (passed == done))),
                 "impossible continuation effect")


def _audit(stream, info, u, mask, w, paid):
    meta = _rows(stream, "<u4", 7)
    n = mask.bit_count()
    _require(meta[0] == n * w and meta[1] == paid, "incorrect stop totals")
    admitted_min = _SITES + np.count_nonzero(info[:, 0] > _SITES)
    _require(admitted_min <= meta[2] <= _LAST, "invalid admitted count")
    for promoted in meta[3:5]:
        _require(promoted == 0 or promoted in info[:, 0], "unknown promoted opening")
    _require((meta[5:] >= 1) & (meta[5:] <= [255, 510]), "invalid challenger scan count")
    rows = _rows(stream, "<u4", 16 * len(info)).reshape(-1, 16)
    _outcomes(rows, info[:, 0], mask, w, paid, info, u)
    return meta, rows


def _replay(stream, keys, mode):
    rows = _rows(stream, "<u4", len(keys) * 25).reshape(-1, 25).astype(np.uint32)
    _require(rows[:, :3] == keys, "wrong or misordered replay state")
    m, first, second, winner, groups, work = rows[:, 3:9].astype(np.int64).T
    _require((m > 0) & (m <= _LAST) & (winner <= _LAST), "invalid catalogue count or winning code")
    if mode == 4:
        k = np.minimum(m, 2)
        _require(((first > 0) == (k >= 1)) & ((second > 0) == (k >= 2))
                 & (first <= _LAST) & (second <= _LAST) & (first != second)
                 & ((winner == 0) | (winner == first) | (winner == second)),
                 "invalid ordered shortlist, padding or winner")
    else:
        _require((first == 0) & (second == 0), "full search must have zero shortlist")
        k = m
    n = _POPCOUNT[keys[:, 2]]
    extra = k - (winner != 0)
    others = groups - rows[:, 15]
    _require((extra >= 0) & (others >= extra) & (others <= n * extra)
             & (work >= rows[:, 16]) & (work - rows[:, 16] <= others * _LAST),
             "invalid total branch count or search work")
    for i, (_, mask, paid) in enumerate(_PREFIXES):
        block = rows[i::len(_PREFIXES)]
        w = np.array([_work(int(goal)) for goal in block[:, 0]])
        stop = block[:, 6] == 0
        expected = np.zeros((stop.sum(), 16), dtype=np.int64)
        expected[:, 2] = w[stop] * mask.bit_count()
        expected[:, 4] = paid
        _require(block[stop, 9:] == expected, "initial stop must preserve the calibrated surface")
        # Every body starts unfinished. A costlier action must make progress
        # on at least one of them to beat stopping under the lexicographic rule.
        _require(block[~stop, 11] < w[~stop] * mask.bit_count(), "winner cannot beat stop")
        _outcomes(block[~stop, 9:], block[~stop, 6], mask, w[~stop], paid)
    return rows


def _offsets(counts):
    return np.cumsum(np.r_[0, counts], dtype=np.intp)


def _records(stream, keys, mode):
    x = np.empty((len(keys), 12))
    openings, extra, records = [], [], []
    for i, (goal, h, mask) in enumerate(keys.tolist()):
        _, _, paid = _PREFIXES[i % len(_PREFIXES)]
        w = _work(goal)
        try:
            a, b, c, m = _STATE.unpack(_take(stream, _STATE.size))
            _require((a, b, c) == (goal, h, mask), "wrong or misordered state")
            # All fixtures admit at least the first shallow dwell on untouched A.
            _require(1 <= m <= _LAST, "invalid representative count")
            x[i] = _rows(stream, "<f8", 12)
            opening = _rows(stream, _OPENING, m)
            info, u = opening["info"], opening["u"]
            _public(x[i], info, u, mask, w)
            _close(x[i, 4:], x[i - i % len(_PREFIXES), 4:], "goal changed between histories")
            openings.append(opening)
            if mode == 1:
                labels, branches = _teach(stream, x[i], info, u, mask, w)
                extra.append(labels)
                records.append(branches)
            elif mode == 3:
                meta, outcomes = _audit(stream, info, u, mask, w, paid)
                extra.append(meta)
                records.append(outcomes)
        except ValueError as exc:
            raise ValueError(f"goal {goal}, history {h}, mask {mask} — {exc}") from exc

    offsets = _offsets([len(row) for row in openings])
    public = Public(keys, x, offsets, np.concatenate([a["info"] for a in openings]),
                    np.concatenate([a["u"] for a in openings]))
    del openings
    if mode == 2:
        return public
    if mode == 3:
        return public, Audit(np.stack(extra), np.concatenate(records))
    labels = np.concatenate(extra)
    # Training checks reading bounds and order inside each variable-length group.
    training = Training(x, public.u, public.sizes, offsets, labels[:, 0], _offsets(labels[:, 1]),
                        np.concatenate([a["reading"] for a in records]),
                        np.concatenate([a["mass"] for a in records]),
                        np.concatenate([a["x"] for a in records]))
    return public, training


def read(path: Path, mode: int, fold: int):
    """Read teach, offer, audit, play or full. Malformed files raise ValueError."""
    for value, maximum in ((mode, 5), (fold, 3)):
        if (isinstance(value, bool) or not isinstance(value, (int, np.integer))
                or not 1 <= value <= maximum):
            raise ValueError("invalid mode or fold")
    if mode == 1 and fold == 3:
        raise ValueError("teaching requires fitting goals")
    goals = _FOLDS[int(fold) - 1]
    with path.open("rb") as stream:
        header = _HEADER.unpack(_take(stream, _HEADER.size))
        if header != (b"CAMRANK1", mode, fold, len(goals) * len(_PREFIXES)):
            raise ValueError("wrong stream, mode, fold or state count")
        keys = np.array([(g, h, mask) for g in goals for h, mask, _ in _PREFIXES], dtype=np.uint32)
        result = _replay(stream, keys, mode) if mode >= 4 else _records(stream, keys, mode)
        if stream.read(1):
            raise ValueError("trailing bytes after final state")
        return result
