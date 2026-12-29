"""Pack the complete stationary study into a network-free paired replay."""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import struct
import subprocess
import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np

# The full arrays are deliberately outside Git. Only accept the original
# measurements. All three are reproduced by the study and its public rerun.
_SOURCES = (
    ("pairs", "7aa94e76f8b2a21ca931b9a8a5a9970521c29239f7a1d6ae7bd71e2cfc731aad"),
    ("trees", "e34774fc85958ac89d7358242715e329ce0aee2d7564f5ad91de608c4c542ee4"),
    ("runs", "aa007f6ffba4c09675827510a56cbe3621ef7addada79871c4aa65b50af665d0"),
)
_LAYOUT = "4ad4df444090db8a074af691b019ce6f7de9ecafcd4f41577393c569ff5168d6"
MASKS = (
    1,
    2,
    4,
    6,
    8,
    12,
    15,
    16,
    17,
    32,
    34,
    64,
    68,
    96,
    102,
    128,
    136,
    192,
    204,
    240,
    255,
)
_N = 720
_K = 10
_EIGHT = 1 << np.arange(8, dtype=np.int32)
_BASE = 901
_COLD = (0, 3, 4, 5, 8)


def require(value, message):
    if not np.all(value):
        raise ValueError(message)


def source(directory: Path, name: str) -> np.ndarray:
    signature = next(s for n, s in _SOURCES if n == name)
    raw = (directory / f"{name}.tsv").read_bytes()
    require(
        hashlib.sha256(raw).hexdigest() == signature, f"Expected original {name} table"
    )
    return np.loadtxt(io.BytesIO(raw), dtype=np.int32, skiprows=1, delimiter="\t")


def layout(raw: bytes) -> tuple[np.ndarray, np.ndarray]:
    require(
        raw[:8] == b"CAMGRID1" and hashlib.sha256(raw).hexdigest() == _LAYOUT,
        "Expected the verified cam-life layout",
    )
    ends = np.frombuffer(raw, offset=8, dtype="<u2", count=1370).reshape(685, 2)
    bands = np.frombuffer(raw, offset=8 + 1370 * 2, dtype=np.uint8).reshape(_N, 2, 225)
    return ends, bands


@dataclass
class Study:
    ends: np.ndarray
    bands: np.ndarray
    # (A,B,policy) -> tree, accepted A, accepted B, both.
    pairs: np.ndarray
    # (goal, local tree or support index, body) -> 20 trial fields.
    first: np.ndarray
    second: np.ndarray


def read(directory: Path, executable: Path) -> Study:
    ends, bands = layout(subprocess.check_output([str(executable.resolve()), "layout"]))
    matrix = source(directory, "pairs")
    require(matrix.shape == (_N**2, 38), "Expected ordered pairs")
    numbers = np.arange(_BASE, _BASE + _N)
    require(matrix[:, 0] == np.repeat(numbers, _N), "Unordered first goals")
    require(matrix[:, 1] == np.tile(numbers, _N), "Unordered second goals")
    pairs = matrix[:, 2:].reshape(_N, _N, 9, 4)

    trees = source(directory, "trees")
    first = np.zeros((_N, _K, 8, 20), dtype=np.int32)
    first[trees[:, 0] - _BASE, trees[:, 1], trees[:, 2] - 1] = trees[:, 3:]
    require(
        np.count_nonzero(first[..., 11]) == len(trees) == 34680,
        "Missing first-piece trial",
    )

    traces = source(directory, "runs")
    rows = traces[
        (traces[:, 0] >= _BASE)
        & (traces[:, 1] == 0)
        & (traces[:, 3] == 1)
        & np.isin(traces[:, 2], MASKS)
    ]
    second = np.zeros((_N, len(MASKS), 8, 20), dtype=np.int32)
    second[rows[:, 0] - _BASE, np.searchsorted(MASKS, rows[:, 2]), rows[:, 4] - 1] = (
        rows[:, 5:]
    )
    require(
        np.count_nonzero(second[..., 11]) == len(rows) == 34560,
        "Missing second-piece trial",
    )
    return Study(ends, bands, pairs, first, second)


def advance(ends, z, body, code):
    """Integer diamonds along one full path. The observation follows the cut."""
    if not 1 <= code <= 11185 or not 0 <= body < 8:
        raise ValueError("Invalid trace command or body")
    if code <= 225:
        return z, int(z[code - 1])
    d, segment = divmod(code - 226, 685)
    start, end = map(int, ends[segment])
    radius = 1 + body // 4
    stride = 1 if start // 25 == end // 25 else 25
    cells = set()
    for c in range(start, end + 1, stride):
        for dy in range(-radius, radius + 1):
            extent = radius - abs(dy)
            cells.update(range(c + 25 * dy - extent, c + 25 * dy + extent + 1))
    indices = list(cells)
    bottom = int(z[indices].min())
    plane = bottom + (3 - body // 2 % 2) * max(0, d + 1 - bottom - body % 2) // 3
    result = z.copy()
    result[indices] = np.maximum(result[indices], plane)
    return result, int(result[end])


class Stock:
    def __init__(self, ends):
        self.ends = ends
        self.grids = [np.zeros(225, dtype=np.uint8)]
        self.cache = {}

    def step(self, states, codes):
        after = states.copy()
        observed = np.zeros_like(states)
        for group, body in zip(*np.nonzero(codes)):
            state = int(states[group, body])
            command = int(codes[group, body])
            key = state, int(body), command
            if key not in self.cache:
                z = self.grids[state]
                next_z, y = advance(self.ends, z, int(body), command)
                if next_z is z or np.array_equal(next_z, z):
                    ident = state
                else:
                    ident = len(self.grids)
                    self.grids.append(next_z)
                self.cache[key] = ident, y
            after[group, body], observed[group, body] = self.cache[key]
        return after, observed


def _partition(support, codes, values, complete):
    """Compare possible bodies within each preceding public history."""
    group = np.zeros_like(support)
    for i, bit in enumerate(_EIGHT):
        live = (support & bit) != 0
        require(
            ~live | (support == support[:, i, None]), "Inconsistent preceding beliefs"
        )
        require(
            ~live | (codes == codes[:, i, None]),
            "Future body affected a shared command",
        )
        same = live & (values == values[:, i, None])
        group += bit * same
    require(~complete | (codes == 0), "Action after certain completion")
    return group


def _verify_histories(study: Study):
    # One row per decision tree. A Known tree contains eight disjoint
    # singleton plans. Every other first tree starts with all bodies possible.
    a = study.first[..., 11] != 0
    b = study.second[..., 11] != 0
    require(a == a[:, :, :1], "Incomplete first tree")
    require(
        b == ((np.asarray(MASKS)[:, None] & _EIGHT) != 0), "Incomplete second support"
    )
    known = study.pairs[:, 0, 8, 0]
    prior = np.where(a, 255, 0)
    prior[np.arange(_N), known] = _EIGHT
    both = np.concatenate([study.first, study.second], axis=1)
    prior = np.concatenate(
        [prior, np.where(b, np.asarray(MASKS)[None, :, None], 0)], axis=1
    )
    g, k = np.nonzero(prior.any(axis=2))
    t = both[g, k]
    mask = prior[g, k].astype(np.int32)
    live = mask != 0
    require(t[~live] == 0, "Unexpected member")
    require(
        t[:, :, [1, 8, 9, 10, 15, 18, 19]] == 0,
        "Invalid calibration, third request or material loss",
    )
    require((t[:, :, 0] >= 0) & (t[:, :, 0] <= 2), "Wrong effort")
    require(
        t[:, :, 17] == ((t[:, :, [2, 5]] > 0) & (t[:, :, [2, 5]] <= 225)).sum(axis=2),
        "Probe count",
    )
    stock = Stock(study.ends)
    states = np.zeros_like(mask)
    done = np.zeros_like(live)
    lo = study.bands[g, 0].astype(np.int16)
    hi = study.bands[g, 1].astype(np.int16)
    path = []
    for s in range(2):
        codes = t[:, :, 2 + s * 3]
        require((codes != 0) == (t[:, :, 0] > s), "Non-consecutive commands")
        states, y = stock.step(states, codes)
        require(t[:, :, 3 + s * 3] == y, "Incorrect reading")
        mask = _partition(mask, codes, y, done)
        require((mask & _EIGHT != 0) == live, "Actual body eliminated")
        require(t[:, :, 4 + s * 3] == np.where(codes, mask, 0), "Wrong posterior")
        z = np.asarray(stock.grids)[states]
        require(z <= hi[:, None, :], "Protected depth exceeded")
        remaining = np.maximum(lo[:, None, :] - z, 0).sum(axis=2)
        incomplete = ((remaining > 0) * _EIGHT).sum(axis=1)
        done = live & ((mask & incomplete[:, None]) == 0)
        path.append(states)
    require(t[:, :, 11] == mask, "Wrong final mask")
    require(t[:, :, 12] == done, "Declaration disagrees with possible surfaces")
    require(t[:, :, 13] == (live & (remaining == 0)), "Survey pass")
    require(t[:, :, 14] == np.where(live, remaining, 0), "Remaining depth")
    optional = np.maximum(z - lo[:, None, :], 0).sum(axis=2)
    require(t[:, :, 16] == np.where(live, optional, 0), "Optional depth")
    grids, ix = np.unique(np.asarray(stock.grids), axis=0, return_inverse=True)
    require(len(grids) <= 65536 and not grids[0].any(), "Stock index overflow")
    material = np.zeros(both.shape[:3] + (2,), dtype=np.uint16)
    material[g, k] = np.stack([ix.ravel()[p] for p in path], axis=-1)
    return grids, material


@dataclass
class Packed:
    ends: np.ndarray
    bands: np.ndarray
    fixed: np.ndarray
    mapping: np.ndarray
    first: np.ndarray
    second: np.ndarray
    rows: np.ndarray
    grids: np.ndarray

    def bytes(self) -> bytes:
        # Keep every u16 array before the byte arrays, naturally aligned.
        head = struct.pack(
            "<8s6I",
            b"CAMPAIR1",
            _N,
            _K,
            len(MASKS),
            685,
            len(self.rows),
            len(self.grids),
        )
        words = [self.ends, MASKS, self.first, self.second, self.rows]
        digits = [self.fixed, self.mapping, self.bands, self.grids]
        return b"".join(
            [head]
            + [np.asarray(a, dtype="<u2").tobytes() for a in words]
            + [np.asarray(a, dtype=np.uint8).tobytes() for a in digits]
        )


def _trace_fields(trials):
    # For omitted step two retain the last real mask. Zero still denotes no
    # command. The first step exists on every occupied row of these goals.
    return trials[..., [2, 5, 3, 6, 4, 11, 12, 13, 14, 16]]


def verify_refs(source: Study, packed: Packed, *, replay=None):
    """Check all actual references, even members used only to estimate depth."""
    require(packed.ends == source.ends, "Wrong segments")
    require(packed.bands == source.bands, "Wrong goal bands")
    grids, surfaces = _verify_histories(source) if replay is None else replay
    require(np.array_equal(packed.grids, grids), "Changed stock table")
    require(packed.rows[:, 10:] < len(grids), "Unknown stock grid")
    for ix, src, expected in [
        (packed.first, source.first, surfaces[:, :_K]),
        (packed.second, source.second, surfaces[:, _K:]),
    ]:
        require(ix < len(packed.rows), "Unknown trajectory index")
        require((ix != 0) == (src[..., 11] != 0), "Coverage changed")
        actual = packed.rows[ix]
        require(actual[..., :10] == _trace_fields(src), "Changed trajectory")
        require(actual[..., 10:] == expected, "Wrong stock after request")
    m = packed.mapping
    chosen = np.where(m & 1, packed.fixed[:, 1, None], packed.fixed[:, 0, None])
    a, w, f, b, k = packed.fixed.T
    for j, id_ in enumerate([a, a, a, w, f, b, chosen, m >> 1, k]):
        selection = id_[:, None] if id_.ndim == 1 else id_
        require(selection == source.pairs[:, :, j, 0], "Changed strategy or first tree")
        require(selection < _K, "Invalid local tree ID")
        require(
            packed.first[np.arange(_N)[:, None], selection] != 0, "Unknown first tree"
        )


def _aggregate(rows):
    # D, P, -W, -I, -O in signed 64-bit arithmetic, summed over actual trials.
    result = rows[:, :, :, [6, 7, 8, 1, 9]].sum(axis=2, dtype=np.int64)
    result[:, :, 3] = 8 + np.count_nonzero(rows[:, :, :, 1], axis=2)
    result[:, :, 2:] *= -1
    return result


def _check_pairs(src: Study, packed: Packed):
    """Reconstruct the physical trials from their two separate records."""
    support = np.full(256, -1, dtype=int)
    support[list(MASKS)] = np.arange(len(MASKS))
    radius = np.array(
        [15 if m < 16 else 240 if m % 16 == 0 else 255 for m in range(256)]
    )
    seen = set()
    for lo in range(0, _N, 40):
        hi = lo + 40
        rows = src.pairs[lo:hi]
        keys = []
        for j in range(9):
            first = packed.rows[
                packed.first[np.arange(lo, hi)[:, None], rows[:, :, j, 0]]
            ]
            prior = first[:, :, :, 5].copy()
            if j == 0:
                prior.fill(255)
            if j == 1:
                prior = radius[prior]
            seen.update(map(int, np.unique(prior)))
            k = support[prior]
            require(k >= 0, "Missing delivered support")
            ix = packed.second[np.arange(_N)[:, None], k, np.arange(8)]
            require(ix > 0, "Body has no record on B")
            second = packed.rows[ix]
            x, y = first[:, :, :, 6], second[:, :, :, 6]
            for col, data in enumerate((x, y, x * y), 1):
                require(
                    data.sum(axis=2) == rows[:, :, j, col], "Incorrect paired score"
                )
            if j in (2, 3):
                keys.append(_aggregate(first) + _aggregate(second))
        witness = np.zeros((hi - lo, _N), bool)
        for i in reversed(range(5)):
            a, b = keys[0][:, :, i], keys[1][:, :, i]
            witness = np.where(a == b, witness, b > a)
        require(
            witness == (packed.mapping[lo:hi] & 1),
            "Incorrect choice between strategies",
        )
    require(sorted(seen) == list(MASKS), "Unexpected set of second-job priors")


def compile_study(src: Study) -> Packed:
    require((src.pairs[..., 0] >= 0) & (src.pairs[..., 0] < _K), "Invalid local tree")
    grids, surfaces = _verify_histories(src)
    traces = np.concatenate(
        [_trace_fields(src.first), _trace_fields(src.second)], axis=1
    )
    entire = np.concatenate([traces, surfaces], axis=-1)
    require((entire >= 0) & (entire <= 65535), "Row field overflow")
    rows, indices = np.unique(entire.reshape(-1, 12), axis=0, return_inverse=True)
    require(len(rows) <= 65536 and not rows[0].any(), "Trajectory index overflow")
    index = indices.reshape(entire.shape[:3]).astype("<u2")
    fixed = src.pairs[:, 0, :, 0][:, _COLD].astype(np.uint8)
    witness = src.pairs[:, :, 6, 0] == src.pairs[:, :, 3, 0]
    mapping = (src.pairs[:, :, 7, 0] * 2 + witness).astype(np.uint8)
    packed = Packed(
        src.ends,
        src.bands,
        fixed,
        mapping,
        index[:, :_K],
        index[:, _K:],
        rows.astype("<u2"),
        grids,
    )
    verify_refs(src, packed, replay=(grids, surfaces))
    _check_pairs(src, packed)
    return packed


def export(packed: Packed, output: Path):
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    require(template.count("__DATA__") == 1, "Expected one embedded data block")
    block = base64.b64encode(zlib.compress(packed.bytes(), 9)).decode("ascii")
    with output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(template.replace("__DATA__", block))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--exe", type=Path, default=Path("target/release/cam-life"))
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose an unused output path")
    data = compile_study(read(args.study, args.exe))
    export(data, args.output)
    print(
        f"{len(data.rows) - 1:,} distinct transcripts, {len(data.grids):,} stock grids, {_N**2:,} pairs"
    )


if __name__ == "__main__":
    main()
