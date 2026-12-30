"""Check the west-first reduction with an independent, larger action set.

A local record 4*w+n uses 0 on each unknown axis. Treatment cost is
advanced against the first proof of high west and refunded only if
checking north proves sufficient. Free switches and unlimited work only.
"""

from functools import lru_cache
from itertools import combinations_with_replacement

import numpy as np

from .logs import price


@lru_cache(maxsize=8)
def _menus(n, west_first):
    states = tuple(combinations_with_replacement(range(16), n))
    index = {s: i for i, s in enumerate(states)}
    levels = [[] for _ in range(2 * n)]
    for i, state in enumerate(states):
        known = sum(int(x // 4 > 0) + int(x % 4 > 0) for x in state)
        for previous in set(state):
            w, r = divmod(previous, 4)
            for west in [False, True]:
                if (w if west else r) or (west_first and not west and 0 in state):
                    continue
                outcome = []
                for response in range(1, 4):
                    nxt = previous + (4 if west else 1) * response
                    new = list(state)
                    new.remove(previous)
                    new.append(nxt)
                    # Always one paid point. A first point also requires C.
                    amount = -12 if previous == 0 else 0
                    if west and response > 1:
                        amount += 56 if r >= 2 else 44
                    if not west and w >= 2 and response >= 2:
                        amount += 12
                    outcome.append((index[tuple(sorted(new))], amount))
                levels[known].append(
                    (i, int(not west) if previous == 0 else -1, *sum(outcome, ()))
                )
    layers = []
    for level in reversed(levels):
        moves = np.array(level, dtype=np.int32)
        layers.append((moves[:, 0], moves[:, 1], moves[:, 2::2], moves[:, 3::2]))
    return np.array(states, dtype=np.int16), layers


def _solve(law, weights, fee, n, west_first):
    """Choose either point on every unfinished record, or stop.

    Each component supplies its own full (west, north) probabilities.
    A record on a west failure can still inform work on other pieces.
    """
    t = np.asarray(law, dtype=float)
    w = np.asarray(weights, dtype=float)
    if (
        n not in (1, 2, 3, 4)
        or t.ndim != 3
        or t.shape[1:] != (3, 3)
        or not t.size
        or w.shape != (len(t),)
    ):
        raise ValueError("invalid population or work size")
    if (
        not np.isfinite(t).all()
        or np.any(t <= 0)
        or np.max(np.abs(t.sum((1, 2)) - 1)) > 1.0e-12
    ):
        raise ValueError("invalid table probabilities")
    if not np.isfinite(w).all() or np.any(w < 0) or abs(w.sum() - 1) > 1.0e-12:
        raise ValueError("invalid mixture")
    p = price(fee) / 2
    local = np.ones((len(t), 4, 4))
    local[:, 1:, 1:] = t
    local[:, 0, 1:] = t.sum(1)
    local[:, 1:, 0] = t.sum(2)
    records, layers = _menus(n, west_first)
    mass = w @ local.reshape(len(w), 16)[:, records].prod(-1)
    best = np.zeros(len(records))
    opening = np.full((len(records), 2), np.nan)
    for source, axis, child, net in layers:
        offers = (best[child] + (net - p) * mass[child]).sum(1)
        np.maximum.at(best, source, offers)
        use = axis >= 0
        opening[source[use], axis[use]] = offers[use] / mass[source[use]]
    return float(best[0]), records, opening


def optimum(law, weights, fee, n=4, west_first=False):
    return _solve(law, weights, fee, n, west_first)[0]


def opening(law, weights, fee, seen, n=4):
    """Price west or north on a blank after only the listed west readings.

    Include the earnings still due on previously opened high pieces.
    """
    if len(seen) >= n or any(w not in (1, 2, 3) for w in seen):
        raise ValueError("need a blank and valid west readings")
    _, records, choices = _solve(law, weights, fee, n, False)
    state = sorted([0] * (n - len(seen)) + [4 * w for w in seen])
    (i,) = np.flatnonzero(np.all(records == state, axis=1))
    return choices[i] + 44 * sum(w > 1 for w in seen)
