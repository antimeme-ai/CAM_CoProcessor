"""Run the released predictors directly on every generated drawing."""

import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from scripts.advance.data import Fold, Goals, require, same

from .drawings import Kind, audit, effective, groups

BASE = Path("docs/results/advance")
MAX_BATCH = 1176
EMPTY = (255, 0, 255, 0)
CODES = (0, 1, 2, 4, 5, 6, 7)
TRANSITIONS = "b kind predictor original first second n i v j w i2 v2 j2 w2"


def write(path, header, rows):
    require(
        rows.ndim == 2
        and rows.shape[1] == len(header.split())
        and rows.dtype.kind in "iu",
        "output columns",
    )
    np.savetxt(
        path,
        rows,
        fmt="%d",
        delimiter="\t",
        header="\t".join(header.split()),
        comments="",
    )


def decode(request, response):
    n = int.from_bytes(request[5:7], "little")
    require(
        request[:5] == b"CW01\x03"
        and 1 <= n <= MAX_BATCH
        and len(request) == 7 + 6 * n,
        "forecast request",
    )
    require(
        len(response) == len(request) + n * 329
        and response.startswith(b"CR01" + request[4:]),
        "forecast batch",
    )
    block = np.frombuffer(response, dtype=np.uint8, offset=len(request)).reshape(n, 329)
    require(np.isin(block[:, [0, 1, 52, 53]], CODES).all(), "forecast code")
    return block


def checked(block, base):
    require(np.isin(block[:, :2], CODES).all(), "invalid predictor")
    require((block[:, 104:] == base[104:]).all(), "inert edit changed E")
    require((block[:, 52:104] == base[52:104]).all(), "reduced forecast changed")
    return block[:, :2]


def _predict(exe, ids, edits):
    rows = np.empty((len(ids), 6), np.uint8)
    rows[:, 0] = np.asarray(ids) & 255
    rows[:, 1] = np.asarray(ids) >> 8
    rows[:, 2:] = edits
    request = struct.pack("<4sBH", b"CW01", 3, len(ids)) + rows.tobytes()
    response = subprocess.check_output([exe, "lab"], input=request)
    return decode(request, response)


def jobs(g):
    return np.concatenate([g.jobs(fold)[1] for fold in (Fold.COMPARE, Fold.UNIFORM)])


def baseline(g, exe, base=BASE):
    ids = jobs(g)
    block = _predict(exe, ids, EMPTY)
    same(block[:, :52], block[:, 52:104], "original forecast changed on reduction")
    same(block[:, 104:], np.stack(list(map(effective, g.bands(ids)))), "archived E")

    def read(path):
        values = np.loadtxt(path, skiprows=1, dtype=np.int64, delimiter="\t")
        same(ids, values[:, 0], "original B order")
        return values

    normal = base / "ordinary/normal.tsv"
    with normal.open() as stream:
        index = stream.readline().split().index("311")
    same(block[:, 0], read(normal)[:, index], "released student")
    geometry = read(base / "hybrid/hybrid.tsv")
    same(block[:, 1], geometry[:, 1], "released geometry")
    same(block[:, 5:31].copy().view("<u2"), geometry[:, 2:], "geometry weights")
    totals = read(base / "hybrid/support.tsv")[:, 1:22]
    parts = g.meta(ids)[:, 3]
    same(block[:, 2], parts, "original components")
    same(
        block[:, 31:52],
        np.where(parts[:, None] == 2, totals, 255),
        "geometry declarations",
    )
    return block


def summarize(b, sets, codes, start):
    """Retain paired code counts, including the first witness of each tuple."""
    rows = []
    offset = 0
    for group in sets:
        n, orient, _ = group.slots.shape
        idx = offset + n * orient
        batch = codes[offset:idx].reshape(n, orient, 2)
        for predictor in range(2):
            # Two three-bit fields, forward in the high bits. A single
            # assignment uses a zero low field which is omitted on output.
            key = batch[:, 0, predictor] << 3
            if orient == 2:
                key = key + batch[:, 1, predictor]
            for packed, first, count in zip(
                *np.unique(key, return_index=True, return_counts=True), strict=True
            ):
                x = int(packed) >> 3
                y = int(packed) & 7 if orient == 2 else 255
                slot = group.slots[first]
                rows.append(
                    [
                        b,
                        group.kind,
                        predictor + 1,
                        start[predictor],
                        x,
                        y,
                        count,
                        *slot[0],
                        *(slot[1] if orient == 2 else EMPTY),
                    ]
                )
        offset = idx
    require(offset == len(codes), "unmatched forecast")
    return np.asarray(rows, np.int64)


def evaluate(b, grid, base, exe):
    sets = groups(grid)
    inputs = np.vstack([q.slots.reshape(-1, 4) for q in sets])
    require(len(np.unique(inputs.copy().view("<u4"))) == len(inputs), "duplicate edit")
    parts = []
    for i in range(0, len(inputs), MAX_BATCH):
        changes = inputs[i : i + MAX_BATCH]
        block = _predict(exe, np.full(len(changes), b), changes)
        parts.append(checked(block, base))
    return summarize(b, sets, np.vstack(parts), base)


def run(root, output, exe, workers):
    require(workers > 0, "positive worker count")
    g = Goals(root)
    report = audit(g)
    inputs = jobs(g)
    baseline_rows = baseline(g, exe)
    b = g.jobs(Fold.COMPARE)[1]
    same(b, inputs[: len(b)], "ordinary cohort")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)

    def one(j):
        return evaluate(b[j], g.bands([b[j]])[0], baseline_rows[j], exe)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        records = []
        for i, row in enumerate(pool.map(one, range(len(b)))):
            records.append(row)
            if (i + 1) % 96 == 0:
                print(f"{i + 1} of {len(b)} drawings", flush=True)
    t = np.vstack(records)
    require(len(np.unique(t[:, :6], axis=0)) == len(t), "transition identity")
    count = []
    for kind in Kind:
        here = t[t[:, 1] == kind]
        a = here[here[:, 2] == 1]
        z = here[here[:, 2] == 2]
        same(
            np.bincount(a[:, 0], weights=a[:, 6]),
            np.bincount(z[:, 0], weights=z[:, 6]),
            "different populations",
        )
        count.append(
            (
                kind,
                kind.rule,
                kind.orientations,
                len(np.unique(a[:, 0])),
                a[:, 6].sum(),
                a[:, 6].sum() * kind.orientations,
            )
        )
    write(
        output / "drawings.tsv",
        "fold n tightened cells impossible distinct shortfalls positive uncovered choices",
        report,
    )
    write(
        output / "population.tsv",
        "kind rule orientations jobs cases variants",
        np.array(count),
    )
    u = g.bands(inputs)[:, :, 1]
    e = baseline_rows[:, 104:]
    original = np.column_stack(
        [inputs, (u != e).sum(axis=1), baseline_rows[:, [0, 1, 52, 53]]]
    )
    write(
        output / "original.tsv",
        "b cells joint geometry reduced_joint reduced_geometry",
        original,
    )
    write(output / "transitions.tsv", TRANSITIONS, t)
    print(f"{len(t)} transitions covering {sum(r[-1] for r in count):,} edited jobs")
