"""Build the numerical inputs of the single-answer experiment from public data."""

import struct
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

import numpy as np

from scripts.advance.data import COLUMNS, MASKS, require, same, table
from scripts.advance.shape import END
from scripts.marks import evaluate, forecast, physical_check, records, score, value
from scripts.workbench.protocol import FIRST

METHODS = (411, 111, 11)
# Plain numerical bytes of this particular release, independent of compression.
IDENTITY = "d917653c201f00fa715385a693fb566c2dad2f76d480f93b1cc0ec38ce79c635"
SOURCE = value.BASE / "marks"

# Each row contains an ID then four counts for each of the seven prices.
# Independent tally of individual trial rows, as described in journal 0123.
_PAYMENTS = (
    "aea43e9345514c857af30f90cbdecfcfdc7a66163fb18766ee22eeac0e16b63b",
    "8fd5edd3933aecee27eae9775bebcdcf1cb7cd5660e1c6ee27a3fb1a1ccb013f",
    "33d547c445b1aa519376202749152453073cd57bb2b4f4bf04e5cdbf2f3d7d00",
)


def narrow(x, dtype):
    a = np.asarray(x)
    limits = np.iinfo(dtype)
    require(
        a.dtype.kind in "iu" and np.all((limits.min <= a) & (a <= limits.max)),
        "integer range",
    )
    return a.astype(dtype, copy=False)


def payments(ids, rows):
    require(
        len(ids) > 0 and rows.shape == (len(ids), 7, 19) and rows.dtype.kind in "iu",
        "payment dimensions",
    )
    same(
        rows[:, :, 0],
        np.broadcast_to(ids[:, None], rows.shape[:2]),
        "wrong second drawing",
    )
    same(
        rows[:, :, 1],
        np.broadcast_to(value.ACTIVE, rows.shape[:2]),
        "wrong active codes",
    )
    paid = rows[:, :, [5, 6, 11, 12]]
    require(
        np.all((0 <= paid) & (paid <= 576 * 8))
        and np.all(paid[:, :, ::2] <= paid[:, :, 1::2]),
        "payment bounds",
    )
    same(paid[:, :, ::2].sum(axis=2), rows[:, :, 2], "earned total")
    same(
        paid[:, :, :2],
        np.broadcast_to(paid[0, :, :2], paid[:, :, :2].shape),
        "A depends on B",
    )
    packed = narrow(np.column_stack((ids, paid.reshape(len(ids), 28))), "<u4")
    require(
        sha256(packed.tobytes()).hexdigest() in _PAYMENTS,
        "survey or declaration mismatch",
    )
    return paid


def _physical(base, batch, sel, q, ref, threads):
    def check(i):
        result = physical_check.check(
            batch.grid[i], ref.t, ref.u, q.caps[i], q.needs[i], q.index[i]
        )
        return np.column_stack(
            (evaluate._counts(result), evaluate._counts(result.cuts))
        )

    admissions = table(base / "assessment/admissions.tsv", 16)
    same(
        admissions[:, :2], np.column_stack((batch.ids, batch.panel)), "admission order"
    )
    with ThreadPoolExecutor(max_workers=threads) as pool:
        verified = np.vstack(list(pool.map(check, np.array_split(sel, threads))))
    same(verified, admissions[sel, 2:], "physical permissions")


def _outcomes(base, batch, full, small):
    out = np.zeros((len(batch.ids), 7, 4), np.uint16)
    for k in (1, 2, 3):
        at = batch.panel == k
        folder = base / "assessment" / str(k)
        rows = table(folder / "values.tsv", 19).reshape(-1, 7, 19)
        ids = batch.ids[at]
        same(rows[:, :, 3], full.scores[at], "full projection mismatch")
        same(rows[:, :, 4], small.scores[at], "menu projection mismatch")
        require(
            records.work_digest(ids, rows[:, :, 2])
            == (folder / "work.sha256").read_text().strip(),
            "changed work",
        )
        out[at] = narrow(payments(ids, rows), "<u2")
    return out


def prepare(base: Path = SOURCE, *, threads=4):
    """The small search and physical contact check require NumPy and cam-marks."""
    require(isinstance(threads, int) and 1 <= threads <= 64, "worker count")
    batch = forecast.comparison()
    require(
        forecast.drawing_digest(batch)
        == (base / "physical/drawings.sha256").read_text().strip(),
        "different observed drawings",
    )
    q, group = records.released(batch, base, threads)
    full = group.answer(13)
    answers = [group.answer(k) for k in METHODS]
    actual = table(base / "assessment/support.tsv", 22)
    same(
        actual, np.column_stack((batch.ids, full.counts)), "different reference maxima"
    )
    small = answers[-1]
    require(np.all(small.counts <= full.counts), "menu exceeds full library")
    paid = _outcomes(base, batch, full, small)
    sel = np.flatnonzero(batch.panel != 4)
    n = len(sel)
    same(np.unique(q.index[sel]), np.arange(17), "different forecast matrices")
    strata = score._strata(q.c, batch)
    same(np.bincount(strata[sel]), [1876, 42, 42], "different work strata")
    _physical(base, batch, sel, q, small, threads)

    first = [a for a in FIRST if a < 7001]
    raw = bytearray(
        struct.pack(
            "<8s7H", b"CAMONE01", len(first), n, len(q.bits), len(answers), *METHODS
        )
    )
    for arr, dtype in [
        (MASKS, "u1"),
        (value.ACTIVE, "u1"),
        (COLUMNS, "u1"),
        (value.columns(), "<u2"),
        (first, "<u2"),
    ]:
        raw.extend(narrow(arr, dtype).tobytes())

    fields = np.column_stack(
        (
            batch.panel,
            strata,
            q.index,
            q.c.sites,
            END[q.c.paths].reshape(-1, 14),
            q.caps.reshape(-1, 14),
            q.needs,
        )
    )
    drawings = narrow(fields[sel], "u1")
    ids = narrow(batch.ids[sel], "<u4").view("u1").reshape(n, 4)
    raw.extend(
        np.column_stack((ids, drawings, batch.grid[sel].reshape(n, 450))).tobytes()
    )
    require(len(raw) == 1396 + n * 489, "drawing section length")
    for a in answers:
        require(a.scale == 1 and a.t is not None, "missing depth forecast")
        for t, u in zip(a.t, a.u, strict=True):
            raw.extend(t.tobytes())
            raw.extend(u.tobytes())

    # Everything after this point belongs only to the evaluator.
    pieces = []
    for a in answers:
        pieces.extend(
            [
                narrow(a.counts[sel], "u1"),
                narrow(a.codes[sel], "u1"),
                narrow(a.scores[sel], "<i2").copy(order="C").view("u1").reshape(n, 14),
            ]
        )
    pieces.extend(
        [
            narrow(full.counts[sel], "u1"),
            narrow(paid[sel], "<u2").view("u1").reshape(n, 56),
        ]
    )
    raw.extend(np.column_stack(pieces).tobytes())
    require(
        len(raw) == 1396 + 1960 * (489 + 185) + 3 * 17 * 8 * 112 * (17 + 112 * 4),
        "resource length",
    )
    require(sha256(raw).hexdigest() == IDENTITY, "different numerical release")
    return bytes(raw)
