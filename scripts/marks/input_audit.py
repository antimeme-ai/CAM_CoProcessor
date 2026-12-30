"""Numerical checks of contact geometry and input reuse. No response tables."""

from collections import Counter
from itertools import combinations, combinations_with_replacement, product

import numpy as np

from scripts.advance.shape import _FOOT, END, HIT, islands

from .geometry import canonical, close, menu, orientations, relations


def _check(ok, what):
    if not ok:
        raise ValueError(what)


def _codes(rows):
    """Integer class per equal row. Only used for equality and counting."""
    a = np.ascontiguousarray(rows).reshape(len(rows), -1)
    return np.unique(a.view(np.dtype((np.void, a.strides[0]))), return_inverse=True)[
        1
    ].ravel()


def _panels(b, c):
    tightened = (b.grid[:, :, 1] != c.reduced[:, :, 1]).sum(axis=1)
    impossible = (b.grid[:, :, 0] > c.effective).any(axis=1)
    reachable = (c.bits[:, :, :, :2] > 0) & (
        c.caps[:, :, :, None] >= c.needs[:, None, None, :]
    )
    limited = ~reachable.any(axis=(1, 2)).all(axis=1) & ~impossible
    index = np.column_stack(
        (
            b.ids,
            b.panel,
            b.fold,
            b.group,
            b.parent,
            b.matrix,
            c.sites,
            c.needs,
            tightened,
            impossible,
            limited,
            c.wide_only,
        )
    )
    key = _codes(np.column_stack((b.matrix, c.caps.reshape(len(index), 14), c.needs)))
    old = _codes(c.features)
    extra = _codes(np.column_stack((c.features, c.wide_only)))
    actual, view = _codes(b.grid), _codes(c.reduced)
    _check(len(set(actual)) == len(actual), "duplicate drawings")
    _check(len(set(view)) == len(actual) - 4320, "unexpected effective drawings")
    eq = b.panel == 4
    _check(
        np.array_equal(view[eq], view[np.searchsorted(b.ids, b.parent[eq])]),
        "equivalent controls",
    )
    detached = key[b.panel == 3]
    _check(np.array_equal(detached[::2], detached[1::2]), "detached menu moved")
    _check(
        (
            len(set(key[b.fold == 1])),
            len(set(old[b.fold == 1])),
            len(set(extra[b.fold == 1])),
        )
        == (1430, 324, 412),
        "fitting dictionaries",
    )
    panels = []
    for panel, fold in sorted(set(zip(b.panel, b.fold))):
        sel = (b.panel == panel) & (b.fold == fold)

        def n(a, selected=sel):
            return len(set(a[selected]))

        shared = [np.isin(a[sel], a[b.fold == 1]).sum() for a in (key, old, extra)]
        panels.append(
            (
                panel,
                fold,
                sel.sum(),
                n(b.group),
                n(b.parent),
                n(b.matrix),
                n(view),
                (tightened[sel] > 0).sum(),
                tightened[sel].sum(),
                impossible[sel].sum(),
                limited[sel].sum(),
                n(key),
                n(old),
                n(extra),
                *shared,
            )
        )
    return index, panels, key


def _coverage(b, c):
    """Study 35 keys 1=row, 2=ordered pair, 3=indexed six bits, 4=six bits."""
    matrices, at = np.unique(b.matrix, return_index=True)
    ref = c.bits[at]
    _check(
        np.array_equal(matrices, np.arange(79))
        and np.array_equal(ref[b.matrix], c.bits)
        and len(set(_codes(ref))) == 79,
        "matrix membership",
    )
    fold = {
        int(m): int(f)
        for m, f in zip(b.matrix[b.panel == 1], b.fold[b.panel == 1], strict=True)
    }
    for m in (76, 77, 78):
        _check(np.any((b.matrix == m) & (b.fold == 1)), "missing familiar signature")
        fold[m] = 1
    keys = {f: [Counter() for _ in range(4)] for f in (1, 2, 3)}
    queries = []
    for m, r in product(range(79), range(2)):
        rows = ref[m, r]
        single, ordered, indexed, local = keys[fold[m]]
        labels = [(r, i, tuple(row)) for i, row in enumerate(rows)]
        single.update(labels)
        for i, j in product(range(7), repeat=2):
            x, y = rows[i], rows[j]
            bits = [x[0], x[1], y[0], y[1], x[3 + j], x[10 + j]]
            pattern = sum(int(value) << (5 - pos) for pos, value in enumerate(bits))
            ordered[labels[i], labels[j]] += 1
            indexed[r, i, j, pattern] += 1
            local[pattern] += 1
            if m < 76:
                queries.append((m, r, i, j, pattern))
    coverage = []
    for f in (2, 3):
        for kind, (fit, test) in enumerate(zip(keys[1], keys[f], strict=True), 1):
            missing = set(test) - set(fit)
            composed = 0
            if kind == 2:
                composed = sum(
                    test[p] for p in missing if all(t in keys[1][0] for t in p)
                )
            coverage.append(
                (
                    kind,
                    f,
                    len(fit),
                    len(test),
                    len(missing),
                    test.total(),
                    sum(test[k] for k in missing),
                    composed,
                )
            )
    _check(
        Counter(k & 3 for *_, k in queries) == {0: 3471, 2: 2305, 3: 1672},
        "endpoint and containment counts",
    )
    unseen = []
    for m, r, i, j, k in queries:
        if k in keys[1][3]:
            continue
        _check(fold[m] == 3 and r == 0, "unseen pattern on wrong fold or radius")
        sel = (b.matrix == m) & (b.panel == 1)
        caps = c.caps[sel, r][:, [i, j]]
        possible = (caps[:, :, None] * ref[m, r, [i, j], :2]).max(axis=1)
        unseen.append(
            (
                m,
                r + 1,
                i,
                j,
                k,
                (caps > 0).all(axis=1).sum(),
                (possible >= c.needs[sel]).all(axis=1).sum(),
            )
        )
    _check(Counter(t[4] for t in unseen) == {14: 24, 50: 12, 51: 12}, "local holdout")
    return coverage, unseen


def _fresh(ceiling, sites, needs):
    """Sets and multisets of the fresh and augmented path records in Study 33."""
    active = np.flatnonzero(ceiling[:, 0])
    cap = ceiling[active].astype(int)
    hit = HIT[active][:, :, sites]
    markers = (hit @ np.array([1, 2])) * (cap > 0)
    # A numerical tuple code preserves both depths and both sets of hits.
    code = ((cap[:, 0] * 17 + cap[:, 1]) * 4 + markers[:, 0]) * 4 + markers[:, 1]
    result = [tuple(np.unique(code)), tuple(np.sort(code))]
    for j, demand in enumerate(needs):
        wide = (cap[:, 1] >= demand) & hit[:, 1, j]
        endpoints = np.unique(END[active[wide], 1])
        membership = HIT[active][:, :, endpoints].sum(axis=1)
        code = code * 8 + np.bitwise_or.reduce(1 << membership, axis=1)
    return [*result, tuple(np.unique(code)), tuple(np.sort(code))]


def _stencils(b, c):
    # Compare every original segment minimum directly against C. Bounds memory
    # independently of the size of the two populations.
    records = {}
    for start in range(0, len(b.ids), 128):
        sl = slice(start, start + 128)
        cap = b.grid[sl, :, 1][:, _FOOT].min(axis=-1)
        _check(
            np.array_equal(cap, c.reduced[sl, :, 1][:, _FOOT].min(axis=-1)),
            "a segment minimum changed",
        )
        for k in np.flatnonzero(b.panel[sl] == 2):
            i = start + k
            p, q = c.needs[i]
            rows = _fresh(cap[k], c.sites[i], c.needs[i])
            records[i] = [tuple(c.features[i]), *((p, q, x) for x in rows)]
    table = []
    for j in range(5):
        sets = [
            Counter(row[j] for i, row in records.items() if b.fold[i] == f)
            for f in (1, 2, 3)
        ]
        known = sum(n for x, n in sets[2].items() if x in sets[0])
        table.append((j + 1, *map(len, sets), known))
        if j in (2, 4):
            _check(
                sum(map(len, sets)) == len(set().union(*sets)), "cross-fold multiset"
            )
    _check(table[0][1:] == (138, 108, 108, 1080), "attained depth overlap")
    return table, records


def _edges(b, c, key, records):
    """Role, permission and extension moves at a fixed pair of demands."""
    rows = []
    for panel, sizes in [(1, (2, 2)), (2, (3, 2, 3))]:
        for fold in (1, 2, 3):
            block = np.flatnonzero((b.panel == panel) & (b.fold == fold)).reshape(
                (-1, *sizes)
            )
            for axis, level in enumerate(sizes, 1):
                for i, j in combinations(range(level), 2):
                    a, z = (
                        np.take(block, [i, j], axis=axis)
                        .swapaxes(0, axis)
                        .reshape(2, -1)
                    )
                    same98 = (c.features[a] == c.features[z]).all(axis=1)
                    bit = c.wide_only[a] != c.wide_only[z]
                    rows.append(
                        (
                            panel,
                            fold,
                            axis,
                            i,
                            j,
                            len(a),
                            (key[a] == key[z]).sum(),
                            same98.sum(),
                            bit.sum(),
                            (bit & same98).sum(),
                        )
                    )
    # 72 high-disc moves at the nearby required low tip preserve the 98-vector.
    held = np.flatnonzero((b.panel == 2) & (b.fold == 3)).reshape(-1, 3, 2, 3)
    near = held[c.sites[held[:, 0, 1, 0], 1] == 165]
    a, z = near[:, 1, 1, :], near[:, 2, 1, :]
    diff = c.wide_only[a] != c.wide_only[z]
    _check(
        diff.size == 72
        and diff.sum() == 54
        and np.array_equal(c.features[a], c.features[z])
        and np.array_equal(~diff, b.group[a] == 1312),
        "wrong alternate dwell",
    )
    # Two families isolate a change of endpoint membership at equal fresh multiplicity.
    subset = held[np.isin(b.group[held[:, 0, 0, 0]], [2311, 2433])]
    a, z = subset[:, :, 0, 2].ravel(), subset[:, :, 1, 2].ravel()
    _check(
        len(a) == 36
        and (c.wide_only[a] != c.wide_only[z]).all()
        and all(records[x][2] == records[y][2] for x, y in zip(a, z, strict=True)),
        "wrong equal-multiset controls",
    )
    return rows


def _silhouettes(grid):
    """Align the whole work region, then each component in isolation."""
    occupied = grid[:, :, 1] > 0
    occupied[:, HIT[(END == 104).all(axis=1), 1][0]] = False
    lo = grid[:, :, 0]
    tagged = ((lo > 0).sum(axis=1) == 2) & (
        (lo == lo.max(axis=1, keepdims=True)).sum(axis=1) == 1
    )
    sites = np.full((len(grid), 2), -1)
    sites[tagged] = np.argsort(lo[tagged], axis=1)[:, -1:-3:-1]
    shapes, marked, parts, unlabeled = set(), set(), {}, set()
    # Ignore heights and repeated siblings before comparing under D4.
    distinct = _codes(np.column_stack((occupied, sites)))
    for i in np.unique(distinct, return_index=True)[1]:
        work = np.flatnonzero(occupied[i])
        shapes.add(canonical(work))
        if tagged[i]:
            mark = canonical(work, sites[i])
            marked.add(mark)
            unlabeled.add(min(mark, canonical(work, sites[i, ::-1])))
        for component in islands(occupied[i]):
            parts[canonical(component)] = orientations(component)
    return shapes, marked, parts, unlabeled


def _overlap(b, earlier):
    panels = {
        (p, f): _silhouettes(b.grid[(b.panel == p) & (b.fold == f)])
        for p, f in sorted(set(zip(b.panel, b.fold)))
        if p != 4
    }
    if earlier is not None:
        panels[5, 0] = _silhouettes(earlier)
    rows = []
    for a, z in combinations_with_replacement(panels, 2):
        x, y = panels[a], panels[z]
        counts = [len(set(u) & set(v)) for u, v in zip(x, y, strict=True)]
        near = sum(close(u, v) for u, v in product(x[2].values(), y[2].values()))
        rows.append((*a, *z, *counts, near))
        if a != z:
            _check(counts[1] == 0 and counts[3] == 0, "marked work crosses populations")
            if a[0] == z[0] == 2 or {a[0], z[0]} in ({0, 2}, {2, 5}):
                _check(near == 0, "neighbor of ordinary work")
            if 3 in (a[0], z[0]) and 1 not in (a[0], z[0]):
                _check(counts[2] == 0, "repeated detached component")
    parts = set()
    for group in np.unique(b.group[b.panel == 3]):
        work = set(_silhouettes(b.grid[(b.panel == 3) & (b.group == group)])[2])
        _check(len(work) == 4 and not work & parts, "overlapping detached families")
        parts.update(work)
    return rows


def _archive(b, c, old):
    """Find older drawings with two unequal demands and seven legal distinct paths."""
    lo = old.grid[:, :, 0]
    ix = np.flatnonzero(
        ((lo > 0).sum(axis=1) == 2)
        & ((lo == lo.max(axis=1, keepdims=True)).sum(axis=1) == 1)
    )
    markers = np.argsort(lo[ix], axis=1)[:, -1:-3:-1]
    paths = menu(markers)
    keep = (paths.min(axis=1) >= 0) & (np.diff(np.sort(paths), axis=1) > 0).all(axis=1)
    bits = relations(markers[keep], paths[keep])
    ref = np.unique(b.matrix, return_index=True)[1]
    lookup = {c.bits[i].tobytes(): b.matrix[i] for i in ref}
    codes = [lookup.get(x.tobytes()) for x in bits]
    _check(Counter(codes) == {46: 18, 78: 54}, "archived matrices")
    _check(
        np.all(b.fold[(b.panel == 1) & (b.matrix == 46)] == 1),
        "archived matrix outside fitting",
    )
    return np.column_stack((old.info[ix[keep], 0], markers[keep], codes))


def publish(out, b, c, advance=None):
    """Finish all input checks before creating any files."""
    index, panels, keys = _panels(b, c)
    coverage, unseen = _coverage(b, c)
    stencils, records = _stencils(b, c)
    edges = _edges(b, c, keys, records)
    tables = {
        "index": (
            "id panel fold group parent matrix high_site low_site high_need low_need tightened_sites impossible limited wide_only",
            index,
        ),
        "panels": (
            "panel fold drawings groups parents matrices reduced_drawings tightened_drawings tightened_sites impossible limited keys keys98 keys99 seen seen98 seen99",
            panels,
        ),
        "coverage": (
            "kind fold fitting distinct new occurrences unseen new_pair_known_rows",
            coverage,
        ),
        "unseen": ("matrix radius first second pattern positive sufficient", unseen),
        "stencils": ("kind fitting tuning held held_seen", stencils),
        "edges": (
            "panel fold axis first second edges same_key same98 bit_change bit_change_same98",
            edges,
        ),
    }
    prior = None
    if advance is not None:
        from scripts.advance.data import Goals

        old = Goals(advance)
        prior = old.grid
        tables["archive"] = ("id high_site low_site matrix", _archive(b, c, old))
    tables["overlap"] = (
        "panel fold other other_fold shapes marked components unordered near_part_pairs",
        _overlap(b, prior),
    )
    out.mkdir(parents=True, exist_ok=False)
    for name, (columns, rows) in tables.items():
        np.savetxt(
            out / f"{name}.tsv",
            rows,
            fmt="%d",
            header="\t".join(columns.split()),
            delimiter="\t",
            comments="",
        )
