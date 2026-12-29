"""Rank offered interventions and evaluate the selected exact continuations."""

from dataclasses import dataclass
from functools import lru_cache
from math import comb

import numpy as np


WIDTHS = (1, 2, 4)
_PROBES = 225
_LAST_CODE = _PROBES + 685 * 16


@dataclass(frozen=True)
class Assessment:
    """Codes and outcomes for a single observer state.

    Proposal rows are Constant, Progress, Separation, Connected, Cut and probe,
    Progress and information, Dual, Certificate, then the supplied learned rows.
    Winners and values have width as their leading axis and append Full and
    Uniform to the method axis. Uniform has no single winner and uses code zero.

    Values are declarations, physical passes, W, interactions, optional removal,
    probes, examined branches, legal seconds examined, coverage, openings.
    The first six entries already sum over the live bodies.
    """

    proposals: np.ndarray
    winners: np.ndarray
    values: np.ndarray


def _counts(a, width):
    a = np.asarray(a)
    if a.ndim != 2 or a.shape[1] != width:
        raise ValueError(f"Expected a table with {width} columns")
    if a.size and (a.dtype.kind not in "iu" or a.min() < 0 or a.max() > 0xffffffff):
        raise ValueError("Expected unsigned 32-bit counts")
    return a.astype(np.int64, copy=False)


def _codes(codes):
    codes = np.asarray(codes)
    if codes.ndim != 1 or (codes.size and
            (codes.dtype.kind not in "iu" or codes.min() < 1 or codes.max() > _LAST_CODE
             or len(np.unique(codes)) != len(codes))):
        raise ValueError("Expected distinct representative codes in the request catalogue")
    return codes


def shortlist(codes, scores) -> np.ndarray:
    """Return up to four learned choices by rounded score, padded with zero."""
    codes = _codes(codes)
    scores = np.asarray(scores, dtype=np.float64)
    if scores.shape != codes.shape:
        raise ValueError("Expected one score per code")
    with np.errstate(over="ignore", invalid="ignore"):
        rounded = np.rint(scores * 100000000.0)
    if not (np.abs(rounded) < 2**53).all():
        raise ValueError("Scaled score exceeds the exact binary64 integer range")
    selected = np.zeros(4, dtype=np.uint32)
    selected[:len(codes)] = codes[np.lexsort((codes, -rounded))[:4]]
    return selected


def _proposals(components, info, dual, cert, learned):
    """Use only the public opening statistics and precomputed choices."""
    codes, gain, least, split, connected = info.T
    result = np.zeros((8 + len(learned), 4), dtype=np.int64)
    count = min(len(codes), 4)
    if count:
        progress = codes[np.lexsort((codes, -least, -gain))[:4]].tolist()
        separation = codes[np.lexsort((codes, -gain, -split))[:4]]
        result[0, :count] = np.sort(codes)[:4]
        result[1, :count] = progress
        result[2, :count] = separation
        result[3, :count] = codes[np.lexsort((codes, -least, -gain, -connected))[:4]]

        def promote(code, position):
            row = progress.copy()
            if code and code not in row[:position]:
                if code in row:
                    row.remove(code)
                row.insert(position, code)
            return row[:count]

        probes = np.flatnonzero((codes <= _PROBES) & (split > 0))
        probe = 0
        if probes.size:
            best = np.lexsort((codes[probes], -split[probes]))[0]
            probe = codes[probes[best]]
        result[4, :count] = promote(probe, 1)
        if components == 1 and probe:
            second = probe
        else:
            order = (codes[np.lexsort((codes, -gain, -split, -connected))[:2]]
                     if components == 2 else separation)
            second = order[int(count > 1 and order[0] == progress[0])]
        result[5, :count] = promote(second, 1)
        result[6, :count] = promote(dual, 0)
        result[7, :count] = promote(cert, 0)

    result[8:] = np.where((learned == 0).all(axis=1, keepdims=True), result[1], learned)
    prefix = np.sort(result[8:, :count], axis=1)
    if ((prefix == 0).any() or (prefix[:, 1:] == prefix[:, :-1]).any()
            or result[8:, count:].any()):
        raise ValueError("Expected distinct learned choices with trailing zero padding")
    return result


@lru_cache(maxsize=128)
def _multiplicities(m):
    # In outcome order, a winning candidate with r worse candidates appears
    # in C(r,k-1) subsets as their best member. The stop option is free.
    sizes = np.minimum(WIDTHS, m)
    ways = np.array([[comb(r, int(k) - 1) for r in reversed(range(m))]
                     for k in sizes], dtype=np.int64)
    return sizes, ways, ways.sum(axis=1)


def _uniform(values, outcomes, order, stop_rank):
    """Average over subsets, counting search work even on losing proposals."""
    m = len(outcomes) - 1
    sizes, ways, totals = _multiplicities(m)
    # After including stop, every proposal worse than stop yields stop's score.
    best = outcomes[order[:m], :6]
    best[stop_rank:] = outcomes[0, :6]
    physical = np.column_stack((best, best[:, 0] == best[0, 0]))
    if int(physical.max()) * int(totals.max()) > np.iinfo(np.int64).max:
        physical = physical.astype(object)
    sums = ways @ physical
    for j, denominator in enumerate(totals):
        means = [int(x) / int(denominator) for x in sums[j]]
        values[j, :6] = means[:6]
        values[j, 8] = means[6]
    values[:, 6:8] = sizes[:, None] * outcomes[:, 6:8].sum(axis=0) / m
    values[:, 9] = sizes


def assess(n: int, components: int, info: np.ndarray, dual: int, cert: int,
           stop: tuple[int, int], outcomes: np.ndarray, learned: np.ndarray) -> Assessment:
    """Evaluate one fixture root. A zero learned row falls back to Progress.

    Calibration on the separate witness leaves the same required work on every
    body. Thus the stop totals (W, optional) suffice for these roots.
    """
    info = _counts(info, 5)
    outcomes = _counts(outcomes, 8)
    learned = _counts(learned, 4)
    m = len(info)
    if not 1 <= n <= 8 or components not in (0, 1, 2) or len(outcomes) != m:
        raise ValueError("Invalid root or number of outcomes")
    _codes(info[:, 0])
    codes = np.r_[0, info[:, 0]]
    if any(code not in codes for code in (dual, cert)):
        raise ValueError("Unknown promoted representative")
    proposals = _proposals(components, info, dual, cert, learned)
    # Index zero is both the free stop and the padding for unused slots.
    by_code = np.full(_LAST_CODE + 1, -1, dtype=np.intp)
    by_code[codes] = np.arange(m + 1)
    if proposals.max() > _LAST_CODE or (by_code[proposals] < 0).any():
        raise ValueError("Unknown proposed representative")
    slots = by_code[proposals]

    work, optional = stop
    done = n if work == 0 else 0
    rows = np.empty((m + 1, 8), dtype=np.int64)
    rows[0] = (done, done, work, 0, optional, 0, 0, 0)
    rows[1:] = outcomes
    # A single ordering implements the Bellman tuple, then canonical code.
    order = np.lexsort((codes, rows[:, 4], rows[:, 3], rows[:, 2], -rows[:, 1], -rows[:, 0]))
    rank = np.empty_like(order)
    rank[order] = np.arange(m + 1)
    prefix = np.minimum.accumulate(rank[slots], axis=1)
    prefix = np.minimum(prefix, rank[0])
    columns = np.array(WIDTHS) - 1
    chosen = order[prefix[:, columns].T]
    effort = np.cumsum(rows[slots, 6:8], axis=1)

    shape = (len(WIDTHS), len(proposals) + 2)
    winners = np.zeros(shape, dtype=np.uint32)
    values = np.empty((*shape, 10), dtype=np.float64)
    winners[:, :-2] = codes[chosen]
    values[:, :-2, :6] = rows[chosen, :6]
    values[:, :-2, 6:8] = effort[:, columns].transpose(1, 0, 2)
    values[:, :-2, 8] = rows[chosen, 0] == rows[order[0], 0]
    values[:, :-2, 9] = np.minimum(WIDTHS, m)[:, None]

    winners[:, -2] = codes[order[0]]
    values[:, -2, :6] = rows[order[0], :6]
    values[:, -2, 6:8] = rows[:, 6:8].sum(axis=0)
    values[:, -2, 8:] = (1, m)
    if m:
        _uniform(values[:, -1], rows, order, rank[0])
    else:
        values[:, -1] = values[:, -2]
    return Assessment(proposals.astype(np.uint32), winners, values)
