"""Generate and index drawings for Marks. This module has no physical response law."""

import argparse
from dataclasses import dataclass
from functools import cache
from itertools import combinations, product
from pathlib import Path

import numpy as np

from .geometry import (
    Rows,
    canonical,
    close,
    compile_grid,
    menu,
    orientations,
    outward,
    relations,
)

# Study 35 order, followed by Study 33 order.
_REL_TUNE = (4, 8, 13, 19, 23, 28)
_REL_HELD = (3, 6, 14, 18, 25, 26)
_SHAPE_TUNE = (1313, 1400, 1412, 1432, 2303, 2332, 2411, 2412, 2431)
_SHAPE_HELD = (1312, 1333, 1410, 1430, 2311, 2312, 2330, 2403, 2430, 2433)
_DETACHED = (
    (3, (), (-2,)),
    (3, (-2,), (-2, 1)),
    (3, (-2, 1), (-2, 2)),
    (4, (), (-2, -1, 1)),
    (4, (-2,), (-2, -1, 2)),
    (4, (-2, 1), (-2, -1, 1, 2)),
)
_DEMANDS = tuple(product((5, 8, 11), (1, 2)))
_SITES = np.arange(225)
_DISC = (_SITES[:, None] % 25 - _SITES % 25) ** 2 + (
    _SITES[:, None] // 25 - _SITES // 25
) ** 2 <= 4


@dataclass
class Drawings(Rows):
    ids: np.ndarray
    panel: np.ndarray
    fold: np.ndarray
    group: np.ndarray
    parent: np.ndarray
    matrix: np.ndarray
    grid: np.ndarray


def _draw(discs, hi, lo, p, q, tip=None):
    g = np.zeros((225, 2), np.uint8)
    g[_DISC[104], 1] = 7
    for center, limit in discs:
        hit = _DISC[center]
        g[hit, 1] = np.maximum(g[hit, 1], limit)
    if tip is not None:
        g[tip, 1] = q
    g[hi, 0], g[lo, 0] = p, q
    return g


def _groups(labels):
    """Join all rows sharing any label, including transitive links."""
    parent = {i: i for i in labels}

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i

    seen = {}
    for i, row in labels.items():
        for label in row:
            a, b = root(i), root(seen.setdefault(label, i))
            parent[max(a, b)] = min(a, b)
    return {i: root(i) for i in labels}


def _tips(low):
    axis = outward(low)
    center = low - 2 * axis
    offset = np.where(abs(axis) == 1, 50, 2)
    return center - offset, center + offset


def _relation(sites, p, q, a, b):
    high, low = sites
    n = int(outward(high))
    c = high - 2 * n
    discs = [
        (c, p),
        (c + (1 if a else -1) * n, p),
        (low - 2 * int(outward(low)), q + 1),
    ]
    return _draw(discs, high, low, p, q, int(_tips(low)[b]))


def _work(grid):
    return np.flatnonzero((grid[:, 1] > 0) & ~_DISC[104])


@cache
def _representatives():
    high = [i for i in range(225) if 2 <= i // 25 <= 6 and 12 <= i % 25 <= 15]
    low = [i for i in range(225) if 2 <= i // 25 <= 6 and 11 <= i % 25 <= 20]
    sites = np.array(list(product(high, low)))
    h, l = sites.T
    t, u = _tips(l)
    paths = menu(sites)
    unique = (np.diff(np.sort(paths), axis=1) > 0).all(axis=1)
    keep = unique & (h != l) & (h != t) & (h != u)
    sites = sites[keep]
    bits = relations(sites, paths[keep])
    _, first, which, count = np.unique(
        bits.reshape(len(bits), -1),
        axis=0,
        return_index=True,
        return_inverse=True,
        return_counts=True,
    )
    by_pair = dict(zip(map(tuple, sites), which.ravel(), strict=True))
    reserved = [by_pair[64, i] for i in (165, 166, 161)]
    if (len(sites), len(first), count[reserved].tolist()) != (811, 79, [16, 15, 438]):
        raise ValueError("unexpected marker screen")
    pairs = [
        tuple(map(int, sites[i])) for j, i in enumerate(first) if j not in reserved
    ]
    labels = {
        s: [canonical(_work(_relation(s, 3, 1, a, 0)), s) for a in (0, 1)]
        for s in pairs
    }
    linked = _groups(labels)
    groups = sorted(
        set(linked.values()), key=lambda t: (-list(linked.values()).count(t), t)
    )
    return tuple((s, groups.index(linked[s])) for s in sorted(pairs))


def _ordinary(stencil):
    u, v = stencil // 1000, stencil // 100 % 10
    ext = ((), (-1,), (1,), (-2,), (2,))
    return u, v, ext[stencil // 10 % 10], ext[stencil % 10]


def _shape(spec, o, t, c, p, q):
    u, v, i, j = spec
    left, right = 114 - v, 114 + u
    low = q if c == 2 else q + 1
    discs = [
        (base + 25 * r, low)
        for base, rows in ((left, i), (right, j))
        for r in (0, *rows)
    ]
    discs.append((114, p))
    if o:
        discs.append(((89, 63)[o - 1], p))
    tip = (left - 2, right + 2, None)[c]
    return _draw(discs, 64, (left, right)[t] + 50, p, q, tip)


@cache
def _stencils():
    candidates = {}
    for u, v, i, j in product((1, 2), (3, 4), range(5), range(5)):
        s = u * 1000 + v * 100 + i * 10 + j
        candidates[s] = [_work(_shape(_ordinary(s), o, 0, 0, 5, 2)) for o in range(3)]
    classes = _groups({s: list(map(canonical, work)) for s, work in candidates.items()})
    exclude = {classes[1300], classes[2300]}
    reps = sorted(set(classes.values()) - exclude)
    shapes = {s: list(map(orientations, candidates[s])) for s in reps}
    # A shared neighbor label joins the whole family across all extensions.
    neighbors = {s: [s] for s in reps}
    for a, b in combinations(reps, 2):
        if any(close(x, y) for x, y in product(shapes[a], shapes[b])):
            neighbors[b].append(a)
    links = _groups(neighbors)
    if (len(set(classes.values())), len(reps), len(set(links.values()))) != (
        51,
        49,
        45,
    ):
        raise ValueError("unexpected shape screen")
    return tuple(links.items())


def _fold(i, tune, held):
    return 2 if i in tune else 3 if i in held else 1


def _drawings():
    for j in range(5):
        if j < 2:
            g = _shape(_ordinary(2300), 0, 1 - j, 2, 5, 2)
            yield (9001 + j, 0, 0, 9001, 9001, 77 + j), g
        else:
            g = _shape(_ordinary(1300), j - 2, 1, 1, 5, 2)
            yield (9001 + j, 0, 0, 9003, 9003, 76), g

    for i, (sites, group) in enumerate(_representatives()):
        fold = _fold(group, _REL_TUNE, _REL_HELD)
        for d, (p, q) in enumerate(product((3, 5, 8, 12), (1, 2))):
            start = 10000 + 32 * i + 4 * d
            for a, b in product(range(2), repeat=2):
                k = start + 2 * a + b
                yield (k, 1, fold, group, start, i), _relation(sites, p, q, a, b)

    for i, detached in enumerate(_DETACHED):
        for d, (p, q) in enumerate(_DEMANDS):
            for o, c in product(range(3), range(2)):
                start = 20000 + 72 * i + 12 * d + 4 * o + 2 * c
                g = _shape((6, *detached), o, 1, c, p, q)
                moved = np.zeros_like(g)
                sites = np.flatnonzero(g[:, 1])
                shift = np.where(
                    _DISC[104, sites], 0, np.where(sites % 25 >= 18, -10, 6)
                )
                moved[sites + shift] = g[sites]
                yield (start, 3, 3, i, start, 78), g
                yield (start + 1, 3, 3, i, start, 78), moved

    base = 30000
    for s, group in _stencils():
        spec = _ordinary(s)
        fold = _fold(s, _SHAPE_TUNE, _SHAPE_HELD)
        for d, (p, q) in enumerate(_DEMANDS):
            parent = 108 * s + 18 * d
            for o, t, c in product(range(3), range(2), range(3)):
                k = parent + 6 * o + 3 * t + c
                g = _shape(spec, o, t, c, p, q)
                matrix = 75 + spec[0] if t else 78
                yield (k, 2, fold, group, parent, matrix), g
                if fold == 3:
                    for j, values in enumerate(
                        ((p + 1, p + 2), (p + 2, p + 1), (1, 4), (4, 1))
                    ):
                        edited = g.copy()
                        edited[[114, 89] if j < 2 else [0, 200], 1] = values
                        yield (base + j, 4, 3, group, k, matrix), edited
                    base += 4


def make():
    """Return all drawings in numeric order. Call compile_grid on bands alone."""
    ids, grids = zip(*_drawings(), strict=True)
    meta = np.array(ids, dtype=np.int32)
    order = np.argsort(meta[:, 0])
    if len(meta) != 12481 or (np.diff(meta[order, 0]) <= 0).any():
        raise ValueError("incomplete or duplicate population")
    return Drawings(*meta[order].T, np.stack(grids)[order])


def main():
    from .input_audit import publish

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--advance", type=Path, help="Optional prior Advance root containing grids/"
    )
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output directory already exists")
    b = make()
    publish(args.output, b, compile_grid(b.grid), args.advance)


if __name__ == "__main__":
    main()
