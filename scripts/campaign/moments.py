"""Price the four-piece work without identifying latent components.

The two bases use either exact high indicators or (gain/12, contrast)
on each west type. All products use distinct pieces in a single campaign.
"""

from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations_with_replacement, permutations, product
from math import comb

import numpy as np

from . import banks, logs, plans
from .layout import INDEX, NEXT, H

TERMS = tuple(t for d in range(5) for t in combinations_with_replacement(range(4), d))
_NUMBER = {t: i for i, t in enumerate(TERMS)}
_P = 6.5 / 12


def _expand(variables, linear):
    """Polynomial coefficients of products of affine terms, through degree 4."""
    out = np.zeros((len(variables), 70))
    for j, key in enumerate(variables):
        poly = {(): 1.0}
        for v in key:
            after = {}
            for pos, factor in enumerate(linear[v]):
                if factor == 0:
                    continue
                for t, value in poly.items():
                    term = tuple(sorted((*t, pos - 1))) if pos else t
                    after[term] = after.get(term, 0.0) + value * factor
            poly = after
        for t, value in poly.items():
            out[j, _NUMBER[t]] = value
    return out


# Rows map the constant and four free coordinates to six conditional
# probabilities. For example, north 1 is 1 − p/12 − gain/12.
_HIGH = [
    [1, -1, -1, 0, 0],
    [0, 1, 0, 0, 0],
    [0, 0, 1, 0, 0],
    [1, 0, 0, -1, -1],
    [0, 0, 0, 1, 0],
    [0, 0, 0, 0, 1],
]
_SIGNED = [
    [1 - _P, -1, 0, 0, 0],
    [_P / 2, 0.5, 0.5, 0, 0],
    [_P / 2, 0.5, -0.5, 0, 0],
    [1 - _P, 0, 0, -1, 0],
    [_P / 2, 0, 0, 0.5, 0.5],
    [_P / 2, 0, 0, 0.5, -0.5],
]
_LIKELIHOOD = (_expand(H, _HIGH), _expand(H, _SIGNED))
# Multiply L_h by each possible next gain. No pure fourth powers of
# contrast are needed, even for the alternate point price.
_GAIN = np.zeros((84, 2, 70))
for _i, _coeff in enumerate(_LIKELIHOOD[1][:84]):
    for _j in np.flatnonzero(_coeff):
        for _w in range(2):
            _at = tuple(sorted((*TERMS[_j], 2 * _w)))
            _GAIN[_i, _w, _NUMBER[_at]] = 12 * _coeff[_j]


def _prior_values(signed):
    lookup = [1, 2, 4, 5]
    high = np.array([banks.PRIOR[INDEX[tuple(lookup[j] for j in t)]] for t in TERMS])
    if not signed:
        return high
    change = [[-_P, 1, 1, 0, 0], [0, 1, -1, 0, 0], [-_P, 0, 0, 1, 1], [0, 0, 0, 1, -1]]
    return _expand(TERMS, change) @ high


def _values(q):
    x = np.asarray(q, np.float64)
    if x.shape[1:] != (70,) or not x.size or not np.isfinite(x).all():
        raise ValueError("expected finite product estimates")
    return x


def likelihoods(q, signed):
    """Diagnostic masses. A linear estimate can be negative."""
    return _values(q) @ _LIKELIHOOD[int(signed)].T


def gains(q, fee, signed):
    p = logs.price(fee) / 2
    if signed:
        y = (_values(q) @ _GAIN.reshape(168, 70).T).reshape(len(q), 84, 2)
        if p != 6.5:
            y += (6.5 - p) * (_values(q) @ _LIKELIHOOD[1][:84].T)[:, :, None]
        return y
    m = likelihoods(q, False)
    return (12 - p) * m[:, :84, None] - 12 * m[:, NEXT[:, [0, 3]]]


def decide(q, fee, signed):
    return plans.weighted(gains(q, fee, signed), banks.PRIOR[:84] * 1.0e-11)


@dataclass(frozen=True)
class Exposure:
    numerator: np.ndarray
    count: np.ndarray
    chance: np.ndarray
    prior: np.ndarray
    inverse: np.ndarray

    def transform(self, rates):
        return rates @ self.inverse.T

    def recover(self, strength):
        if (
            not np.isfinite(strength)
            or strength < 0
            or (strength == 0 and np.any(self.count == 0))
        ):
            raise ValueError("missing exposure or invalid prior")
        weight = strength * self.chance
        rates = (self.numerator + self.prior * weight) / (self.count + weight)
        return self.transform(rates)


def _degrees(t):
    return sum(i < 2 for i in t), sum(i >= 2 for i in t)


def _eligible(a, b, x, y, full):
    # Choose the stratum before observing any north replies.
    if not a + b:
        return np.ones_like(x, dtype=bool)
    if full:
        return (x >= a) & (y >= b)
    if a == 0:
        return y >= max(2, b)
    if b == 0:
        return x >= max(2, a)
    if max(a, b) == 3:
        return (x == a) & (y == b)
    return (x == 2) & (y == 2)


def _eligibility(full):
    x, y = np.array([(i, j) for i in range(5) for j in range(5 - i)]).T
    pr = np.array(
        [
            comb(4, i) * comb(4 - i, j) * 0.4 ** (i + j) * 0.2 ** (4 - i - j)
            for i, j in zip(x, y, strict=True)
        ]
    )
    return np.array([pr @ _eligible(*_degrees(t), x, y, full) for t in TERMS])


@lru_cache(maxsize=2)
def _full(signed):
    # Uniformly average over every assignment of the required positions
    # within each type before combining campaigns.
    enough = np.zeros((210, 70), bool)
    numerator = np.zeros((210, 70))
    values = (
        np.array([[-_P, 1 - _P, 1 - _P], [0.0, 1.0, -1.0]]) if signed else np.eye(3)[1:]
    )
    for r, h in enumerate(H):
        groups = tuple(tuple(i % 3 for i in h if i // 3 == w) for w in [0, 1])
        for j, t in enumerate(TERMS):
            a, b = _degrees(t)
            if a > len(groups[0]) or b > len(groups[1]):
                continue
            enough[r, j] = True
            coef = 1.0
            for digits, grades in zip([t[:a], t[a:]], groups, strict=True):
                if digits:
                    pairs = [
                        np.prod(
                            [values[d % 2, g] for d, g in zip(digits, p, strict=True)]
                        )
                        for p in permutations(grades, len(digits))
                    ]
                    coef *= sum(pairs) / len(pairs)
            numerator[r, j] = coef
    return enough, numerator


def _prefix(ordered, d, threes):
    # Exactly one unordered pattern, divided by its number of possible
    # ordered assignments. A low invalidates every all-high event.
    h = ordered[:, :d]
    match = np.all(h >= 2, axis=1) & ((h == 3).sum(1) == threes)
    return match / comb(d, threes)


def _mixed(major, k, power, grade):
    variables = (
        [2 * major] * (power - k) + [2 * major + 1] * k + [2 * (1 - major) + grade]
    )
    return _NUMBER[tuple(sorted(variables))]


def _gate(rule, major, letters, measure, j, t):
    """Return one observed event and its expansion in target moments.

    k counts majority threes. C_k is a degree-(3,1) moment. A gate
    ending in a low observes L_k − C_k − C_{k+1} instead.
    """
    many, few = letters[major], letters[1 - major]
    k = t.count(2 * major + 1)
    grade = t.count(2 * (1 - major) + 1)
    if rule == logs.Rule.HIGHS:
        return _prefix(many, 3, k) * (few[:, 0] == 2 + grade)
    if k == 1:
        triple = (2, 2, 3)
    elif k == 2 and rule == logs.Rule.INTERMEDIATE:
        triple = (2, 3, 3)
    else:
        edge = {0: 0, 2: 1, 3: 2}[k]
        triple = [(2, 2, 1), (2, 3, 1), (3, 3, 1)][edge]
        measure[j] = 0
        measure[j, _mixed(major, edge, 2, grade)] = 1
        measure[j, _mixed(major, edge, 3, grade)] = -1
        measure[j, _mixed(major, edge + 1, 3, grade)] = -1
    return np.all(many[:, :3] == triple, axis=1) & (few[:, 0] == 2 + grade)


@lru_cache(maxsize=3)
def _selective(rule):
    # The nine observable symbols include (2, missing) and (3, missing).
    # Decode only purchased replies. The input validator ensures that when
    # a required suffix is missing, a prefix has settled that event already.
    word = np.array(list(product(range(9), repeat=4)), dtype=np.int16)
    w = np.where(word == 0, 1, 2 + (word - 1) // 4)
    n = np.where(word == 0, 0, (word - 1) % 4)
    size = [(w == v).sum(1) for v in (2, 3)]

    def ordered(v):
        return np.take_along_axis(
            np.where(w == v, n, 0), np.argsort(w != v, axis=1, kind="stable"), axis=1
        )

    letters = [ordered(2), ordered(3)]
    enough = np.zeros((len(word), 70), bool)
    numerator = np.zeros((len(word), 70))
    measure = np.eye(70)
    for j, t in enumerate(TERMS):
        a, b = _degrees(t)
        enough[:, j] = _eligible(a, b, *size, False)
        if a + b == 4 and max(a, b) == 3:
            event = _gate(rule, int(b == 3), letters, measure, j, t)
        else:
            event = _prefix(letters[0], a, t.count(1)) * _prefix(
                letters[1], b, t.count(3)
            )
        numerator[:, j] = enough[:, j] * event
    return enough, numerator, measure, np.linalg.inv(measure)


def measure(data, rule, signed=False):
    """Raw event totals, stratum counts and priors for the declared logger."""
    rule = logs.Rule(rule)
    data = np.asarray(data)
    if rule == logs.Rule.FULL:
        groups = banks.grouped(data, rule)
        enough, values = _full(signed)
        return Exposure(
            groups @ values,
            groups @ enough,
            _eligibility(True),
            _prior_values(signed),
            np.eye(70),
        )
    if signed or rule not in (
        logs.Rule.HIGHS,
        logs.Rule.SPARSE,
        logs.Rule.INTERMEDIATE,
    ):
        raise ValueError("no complete set of observed moments under this rule")
    if data.ndim != 4:
        raise ValueError("expected a batch of logs")
    logs.validate(data, rule)
    w, n = data[..., 0].astype(np.int16), data[..., 1]
    digits = np.where(w == 1, 0, 1 + 4 * (w - 2) + n)
    category = digits @ np.array([729, 81, 9, 1], np.int16)
    enough, values, forward, inverse = _selective(rule)
    # Gather only observed words. Treat a whole campaign as one sample.
    num = np.zeros((len(data), 70))
    count = np.zeros_like(num, dtype=np.int64)
    for i, words in enumerate(category):
        ids, times = np.unique(words, return_counts=True)
        num[i] = times @ values[ids]
        count[i] = times @ enough[ids]
    return Exposure(
        num, count, _eligibility(False), forward @ _prior_values(False), inverse
    )
