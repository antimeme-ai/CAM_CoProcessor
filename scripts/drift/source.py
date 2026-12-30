"""Read the released columns of individual Parquet members from the source ZIPs."""

from __future__ import annotations

from calendar import timegm
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from enum import IntEnum
from zipfile import ZipFile

import numpy as np

from scripts import corpus

from . import chord, clock

NOV_START, NOV_END, JUNE_START, JUNE_END = (
    timegm((y, m, d, 0, 0, 0)) * clock.SEC
    for y, m, d in ((2023, 11, 23), (2023, 12, 1), (2024, 6, 5), (2024, 6, 7))
)


def pilot(label: clock.Label) -> bool:
    return NOV_START <= label.stamp < NOV_END or JUNE_START <= label.stamp < JUNE_END


TRACK = (
    "time",
    "nominal_x",
    "nominal_y",
    "nominal_z",
    "actual_x",
    "actual_y",
    "actual_z",
    *(f"covariance_{i}" for i in range(9)),
)
SCAN = ("time", "Touch_Point_6", "Touch_Point_7", "Touch_Point_8")
REF = ("X", "Y", "Z")


class Scope(IntEnum):
    PILOT = 1
    EARLIER = 2
    ISSUE = 3
    SCORE = 4


class Layout(ValueError):
    """The selected channels are not present in the required order."""


def select(raw: bytes, names: tuple[str, ...], start: int, limit: int):
    # Arrow may decompress larger blocks internally. Limit the columns passed
    # to the decoder and the prefix returned to the numerical experiment.
    import pyarrow as pa
    import pyarrow.parquet as pq

    f = pq.ParquetFile(pa.BufferReader(raw))
    s = f.schema_arrow
    if tuple(s.names[start : start + len(names)]) != names:
        raise Layout("column order")
    for j, name in enumerate(names):
        dtype = pa.timestamp("ns") if name == "time" else pa.float64()
        if s.field(start + j).type != dtype or s.get_all_field_indices(name) != [
            start + j
        ]:
            raise Layout("column identity")
    batches = []
    remaining = limit
    for b in f.iter_batches(batch_size=limit, columns=list(names), use_threads=False):
        if tuple(b.schema.names) != names:
            raise Layout("unexpected selection")
        n = min(remaining, b.num_rows)
        batches.append(b.slice(0, n))
        remaining -= n
        if not remaining:
            break
    if not batches:
        raise Layout("empty measurement")
    return pa.Table.from_batches(batches)


def times(batch) -> tuple[int | None, ...]:
    return tuple(
        None if t == -(2**63) else t for t in batch.column(0).cast("int64").to_pylist()
    )


def array(batch, first: int = 0) -> np.ndarray:
    return np.column_stack(
        [batch.column(j).to_numpy() for j in range(first, batch.num_columns)]
    )


class Archive:
    """An acquisition scope is fixed for the life of this source.

    A source handles numerical selection and the calendar boundary. The
    release service controls delivery. The choice of whether to buy a
    particular scan belongs to the calling experiment.
    """

    def __init__(
        self, scope: Scope, book: clock.Inventory, read: Callable[[bool, str], bytes]
    ):
        self._scope = Scope(scope)
        self.book = book
        self._read = read
        self._nominal = {}
        self._ref = None

    @property
    def scope(self) -> Scope:
        return self._scope

    @property
    def months(self) -> tuple[int, ...]:
        if self.scope == Scope.PILOT:
            return clock.PILOT
        if self.scope == Scope.EARLIER:
            return clock.FIT + clock.DEVELOP
        if self.scope == Scope.ISSUE:
            return clock.TEST
        return clock.FIT + clock.DEVELOP + clock.TEST

    def _track(self, index: int, n: int) -> bytes:
        if index < 1 or index > len(self.book.visits) or n not in (1, 11, 36):
            raise PermissionError("tracker index or prefix")
        v = self.book.visits[index - 1]
        if (
            v.month not in self.months
            or (n > 1 and not v.pair)
            or (self.scope == Scope.PILOT and not pilot(self.book.tracks[index - 1]))
        ):
            raise PermissionError("tracker visit outside this stage")
        if (
            (
                self.scope == Scope.ISSUE
                or (self.scope == Scope.EARLIER and v.month in clock.DEVELOP)
            )
            and v.order % 2
            and n != 1
        ):
            raise PermissionError("only the trigger is available")
        if n > 11 and self.scope not in (Scope.PILOT, Scope.SCORE):
            raise PermissionError("upper samples are evaluator only")
        return self._read(False, self.book.tracks[index - 1].name)

    def _plate(self, index: int) -> bytes:
        if not 1 <= index <= len(self.book.plates):
            raise PermissionError("plate index")
        label = self.book.plates[index - 1]
        if label.month not in self.months or (
            self.scope == Scope.PILOT and not pilot(label)
        ):
            raise PermissionError("plate outside this stage")
        return self._read(True, label.name)

    def tracker_time(self, index: int, length: int) -> tuple[int | None, ...]:
        try:
            return times(select(self._track(index, length), TRACK[:1], 0, length))
        except Layout:
            return ()

    def scan_time(self, index: int) -> tuple[int | None, ...]:
        try:
            # A 26th timestamp distinguishes a long scan from a complete one.
            return times(select(self._plate(index), SCAN[:1], 0, 26))
        except Layout:
            return ()

    def _template(self, n: int) -> np.ndarray:
        if n not in self._nominal:
            first = self.book.tracks[0]
            if not pilot(first) or first.month != 202311:
                raise PermissionError("missing November reference")
            data = self._read(False, first.name)
            ref = array(select(data, TRACK[1:4], 1, n))
            if ref.shape != (n, 3) or not chord.nominal_ok(ref):
                raise ValueError("invalid pilot trajectory")
            self._nominal[n] = ref
        return self._nominal[n]

    def tracker(self, index: int, upper: bool = False) -> chord.Reading:
        n = 36 if upper else 11
        raw = self._track(index, n)
        try:
            samples = select(raw, TRACK[:7], 0, n)
        except Layout:
            return chord.Reading(chord.Status.LAYOUT)
        positions = array(samples, 1)
        cov = None
        if self.scope in (Scope.PILOT, Scope.SCORE):
            try:
                cov = array(select(raw, TRACK[7:], 7, n)).reshape(-1, 3, 3)
            except Layout:
                pass
        h = chord.Track(times(samples), positions[:, :3], positions[:, 3:], cov)
        return chord.tracker(h, self._template(n))

    def scan(self, index: int) -> chord.Reading:
        raw = self._plate(index)
        try:
            xyz = array(select(raw, SCAN[1:], 1, 26))
        except Layout:
            return chord.Reading(chord.Status.LAYOUT)
        if self._ref is None:
            data = self._read(True, clock.REFERENCE)
            self._ref = array(select(data, REF, 0, 26))
        return chord.plate(xyz, self._ref)


@contextmanager
def opened(scope: Scope) -> Iterator[Archive]:
    with (
        ZipFile(corpus.verified_path(2312)) as laser,
        ZipFile(corpus.verified_path(2307)) as probe,
    ):
        book = clock.inventory(laser.namelist(), probe.namelist())

        def read(is_plate: bool, name: str) -> bytes:
            return (probe if is_plate else laser).read(name)

        yield Archive(scope, book, read)
