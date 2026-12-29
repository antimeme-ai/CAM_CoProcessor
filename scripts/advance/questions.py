"""Opportunity changes on blank stock and after a hypothetical paid mark.

Only bands and the finite transition law are inputs. Exhaustive proposals for
a single path never perform action selection or update the next proposal.
"""

from dataclasses import dataclass
from itertools import combinations

import numpy as np

from .data import MASKS, SIZE, require, same
from .footprints import END, FRESH, HIT, components

_NONTRIVIAL = MASKS[SIZE > 1]
_DEPTHS = np.arange(1, 17)


def members(mask):
    return np.flatnonzero(mask >> np.arange(8) & 1)


@dataclass
class Draws:
    pair: np.ndarray
    settings: np.ndarray
    geometry: np.ndarray


def schedule(grids):
    """Expand each fitting parent in variant order, before evaluating any edits."""
    require(len(grids) > 0 and len(grids) % 4 == 0, "incomplete parent")
    rng = np.random.Generator(np.random.PCG64(23019))
    pair = []
    settings = []
    geometry = []
    for base in range(0, len(grids), 4):
        siblings = grids[base : base + 4]
        g = siblings[0]
        require(
            np.all(siblings[:, :, 0] == g[:, 0])
            and np.all((siblings[:, :, 1] > 0) == (g[:, 1] > 0)),
            "different requirements or regions",
        )
        # A sorted list of pair values includes caps on all optional cells.
        hist = np.sort(siblings[:, :, 0].astype(int) * 17 + siblings[:, :, 1], axis=1)
        require(np.all(hist == hist[0]), "different band histograms")
        sites = np.concatenate(components(g))
        inside = np.zeros(225, bool)
        inside[sites] = True
        minimum = g[sites, 1].min()
        require(
            np.all(siblings[:, sites, 1].min(axis=1) == minimum),
            "different depth choices",
        )
        legal = ~HIT[:, :, ~inside].any(axis=2)
        geometry.append([len(sites), minimum, len(END) * 2, *legal.sum(axis=0)])
        for a, b in combinations(range(base, base + 4), 2):
            for draw in range(2):
                mask = rng.choice(_NONTRIVIAL)
                body = members(mask)
                widths = np.unique(body // 4)
                paths = np.flatnonzero(legal[:, widths].all(axis=1))
                require(len(paths) >= 2, "no distinct legal paths")
                i = rng.integers(len(paths))
                j = rng.integers(len(paths) - 1)
                u, w = paths[i], paths[j + int(j >= i)]
                maximum = (
                    np.flatnonzero((FRESH[:, body] <= minimum).all(axis=1))[-1] + 1
                )
                depth = maximum if draw == 0 else rng.integers(1, maximum + 1)
                v = u if draw == 0 else rng.choice(paths)
                pair.append((a, b))
                settings.append((mask, u, w, depth, v))
    return Draws(np.array(pair), np.array(settings), np.array(geometry))


@dataclass
class Trials:
    y: np.ndarray
    done: bool


def trials(pair, bodies, z, path, order=_DEPTHS):
    """Two sibling responses. Keep the gain as a signed work numerator."""
    lo = pair[:, :, 0].astype(int)
    same(lo[0], lo[1], "required work must be identical")
    z = z.astype(int, copy=False)
    if np.all(z >= lo[0]):
        return Trials(np.zeros((2, 32), int), True)
    hit = HIT[path, bodies // 4]
    # The least existing mark controls the attained level even on overlaps.
    level = z.min(axis=1, where=hit, initial=17)
    depth = order[:, None]
    gain = 3 - bodies // 2 % 2
    floor = level + gain * np.maximum(depth - level - bodies % 2, 0) // 3
    cap = np.where(hit[None, :, :], pair[:, None, :, 1], 17).min(axis=2)
    legal = (floor[None, :, :] <= cap[:, None, :]).all(axis=2)
    need = np.flatnonzero(lo[0])
    new = np.minimum(floor[:, :, None], lo[0, need])
    useful = (np.maximum(new - z[:, need], 0) * hit[:, need]).sum(axis=(1, 2))
    ans = np.empty((2, 32), int)
    ans[:, order - 1] = legal
    ans[:, order + 15] = legal * useful
    return Trials(ans, False)


def _ends(seg):
    a, b = END[seg]
    return a % 25 / 24, a // 25 / 8, b % 25 / 24, b // 25 / 8


@dataclass
class Case:
    q0: np.ndarray
    q1: np.ndarray
    cold: np.ndarray
    mixed: np.ndarray
    mass: np.ndarray
    counts: np.ndarray


def ask(pair, setting, order=_DEPTHS):
    """Cross two cap placements with two first paths, fixing the last path."""
    mask, u, w, d, v = map(int, setting)
    require(
        mask in _NONTRIVIAL
        and u != w
        and min(u, w, v) >= 0
        and max(u, w, v) < len(END)
        and 1 <= d <= 16,
        "question",
    )
    same(np.sort(order), _DEPTHS, "prospective depths")
    body = members(mask)
    work = int(pair[0, :, 0].sum())
    require(work > 0, "empty piece")
    z = np.zeros((len(body), 225), int)
    q0 = np.zeros((2, 18))
    q1 = np.zeros((4, 2, 18))
    cold = np.zeros((2, 32), int)
    mixed = np.zeros((4, 32), int)
    mass = np.zeros(4, int)
    y1 = FRESH[d - 1, body]
    readings = np.unique(y1)
    # Member-depth evaluations (including unavailable), then admission,
    # rejection and completion counts on blank and marked stock.
    counts = np.zeros(7, int)
    counts[0] = 128 * len(body)

    def account(result, at):
        count = int(result.y[:, :16].sum())
        counts[at] += count
        counts[at + 1 + int(result.done)] += 32 - count
        return result.y[0] - result.y[1]

    for j, path in enumerate((u, w)):
        q0[j, :8] = (mask >> np.arange(8)) & 1
        q0[j, 8:12] = _ends(path)
        first = trials(pair, body, z, path, order)
        require(first.y[:, d - 1].all(), "shared first depth is unavailable")
        cold[j] = account(first, 1)
        after = HIT[path, body // 4] * y1[:, None]
        for k, r in enumerate(readings):
            branch = y1 == r
            mass[k] = int(branch.sum())
            q1[k, j, :12] = q0[j, :12]
            q1[k, j, 12:] = (*_ends(v), d / 16, r / 16)
            second = trials(pair, body[branch], after[branch], v, order)
            mixed[k] += (1 - 2 * j) * account(second, 4)
    require(
        mass.sum() == len(body)
        and counts[1:4].sum() == 64
        and counts[4:].sum() == 64 * len(readings),
        "lost branch",
    )
    # All numerators are differenced exactly, before a single division.
    a = cold.astype(float)
    a[:, 16:] /= len(body) * work
    b = mixed.astype(float)
    b[: len(readings), 16:] /= mass[: len(readings), None] * work
    return Case(q0, q1, a, b, mass / len(body), counts)


@dataclass
class Questions(Draws, Case):
    """A leading base-question dimension in each field except geometry."""


def generate(grids):
    draws = schedule(grids)
    cases = [
        ask(grids[ij], s) for ij, s in zip(draws.pair, draws.settings, strict=True)
    ]
    return Questions(
        **vars(draws),
        **{
            field: np.stack([getattr(c, field) for c in cases])
            for field in Case.__annotations__
        },
    )
