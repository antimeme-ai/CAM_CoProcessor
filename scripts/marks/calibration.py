"""Learn a contact response from anonymous, paid endpoint readings.

Build cam-calibrate in release mode, then run
`python3 -m scripts.marks.calibration NEW_DIRECTORY`. Loading one of the
resulting transcripts requires neither the executable nor the other transcript.
"""

import argparse
import os
import subprocess
from pathlib import Path
from struct import Struct

import numpy as np

_FILES = ("direct.tsv", "short.tsv")
_HEADER = "session\tblank\tslot\tkind\tsite\trequest\treply"
_SUMMARY = "short\tregistration\tcenter\tring\tblanks\tpaid\toptional\tmeasured"
_MISSING = 255
_HANDLES = Struct("<8I")
_REQUEST = Struct("<6I")
_REPLY = Struct("<7I")
_CHECK = Struct("<8I")
_COST = Struct("<4I")


def _session(short, ask):
    """Run one schedule. The same requests drive acquisition and record parsing."""
    table = np.full((17, 16), _MISSING, np.uint8)
    blank = 0

    def dwell(m, d, slot=1):
        nonlocal blank
        if slot == 1:
            blank += 1
        site = 112 if short and slot == 2 else 104
        y = ask(blank, slot, 1, site, d)
        if not m <= y <= 16 or table[m, d - 1] not in (_MISSING, y):
            raise ValueError("invalid or conflicting dwell response")
        table[m, d - 1] = y
        return y

    center = dwell(0, 5)
    ring = ask(1, 2, 2, 106, 0)
    if center == 0 or ring not in (0, center):
        raise ValueError("ambiguous registration")

    pending = list(range(1, 17))
    if short:
        # A disjoint second disc also starts at zero.
        pending.remove(5)
        while pending:
            dwell(0, pending.pop())
            if pending:
                dwell(0, pending.pop(), 2)
    else:
        first = {}
        while pending:
            d = pending.pop()
            y = dwell(0, d)
            if y:
                first.setdefault(y, d)
                holes = np.flatnonzero(table[y] == _MISSING)
                dwell(y, int(holes[0]) + 1, 2)
            elif pending:
                # The first contact left the whole disc at zero.
                d = pending.pop()
                y = dwell(0, d, 2)
                if y:
                    first.setdefault(y, d)
        for y, start in sorted(first.items()):
            for col in np.flatnonzero(table[y] == _MISSING):
                dwell(0, start)
                dwell(y, int(col) + 1, 2)
    return center, ring, table


def _matched(request, record):
    if record is None or record[:-1] != request:
        raise ValueError("missing or unmatched calibration ticket")
    return record[-1]


def _learn(rows, short):
    sessions = {}
    for row in rows:
        sessions.setdefault(row[0], []).append(row)
    if len(sessions) != 8 or 0 in sessions:
        raise ValueError("expected eight positive session handles")

    registered = []
    for handle, records in sessions.items():
        stream = iter(records)

        def replay(*fields, handle=handle, stream=stream):
            return _matched((handle, *fields), next(stream, None))

        center, ring, table = _session(short, replay)
        if next(stream, None) is not None:
            raise ValueError("extra calibration tickets")
        registered.append((handle, center, ring, table))

    keys = {(ring > 0, center) for _, center, ring, _ in registered}
    if len(keys) != 8 or sum(wide for wide, _ in keys) != 4:
        raise ValueError("incomplete or duplicated registration")
    return sorted(registered, key=lambda r: (r[2] > 0, -r[1]))


def _table(registered, short):
    cells = np.stack([r[3] for r in registered])
    if short:
        # Assume vertical translation only for this arm. The implicit request
        # of zero gives zero. Calculate in signed integers before narrowing.
        fresh = np.pad(cells[:, 0].astype(int), ((0, 0), (1, 0)))
        m = np.arange(17)[:, None]
        cells = m + fresh[:, np.maximum(0, np.arange(1, 17) - m)]
        if np.any(cells > 16):
            raise ValueError("translation leaves the depth range")
        return cells.astype(np.uint8)
    return cells


def _record(line):
    fields = line.rstrip("\n").split("\t")
    if len(fields) != 7 or any(not f.isdigit() or len(f) > 10 for f in fields):
        raise ValueError("malformed numeric record")
    values = tuple(map(int, fields))
    if max(values) >= 1 << 32:
        raise ValueError("out-of-range field")
    return values


def _read(root, short):
    with (Path(root) / _FILES[short]).open("r", encoding="ascii") as f:
        if f.readline().rstrip("\n") != _HEADER:
            raise ValueError("expected calibration transcript")
        return [_record(line) for line in f]


def load(root, short=False):
    """Read R[registered body, old minimum, request - 1] as uint8.

    Direct leaves unmeasured entries at 255. Short extrapolates every minimum.
    No evaluator data or previous model enters either calculation.
    """
    return _table(_learn(_read(root, short), short), short)


def _service(command, short):
    exe = Path(os.environ.get("CARGO_TARGET_DIR", "target")) / "release/cam-calibrate"
    return [exe, command, str(int(short))]


def _read_frame(stream, frame):
    data = stream.read(frame.size)
    if len(data) != frame.size:
        raise ValueError("incomplete sensor reply")
    return frame.unpack(data)


def _collect(short):
    rows = []
    with subprocess.Popen(
        _service("collect", short), stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as proc:
        handles = _read_frame(proc.stdout, _HANDLES)
        if 0 in handles or len(set(handles)) != 8:
            raise ValueError("invalid session handles")
        for handle in handles:

            def measure(*fields, handle=handle):
                ticket = (handle, *fields)
                proc.stdin.write(_REQUEST.pack(*ticket))
                proc.stdin.flush()
                row = _read_frame(proc.stdout, _REPLY)
                rows.append(row)
                return _matched(ticket, row)

            _session(short, measure)
        proc.stdin.close()
        if proc.stdout.read() or proc.wait():
            raise ValueError("incomplete acquisition")
    return rows


def _verify(rows, registered, short):
    rank = {r[0]: i for i, r in enumerate(registered, 1)}
    data = b"".join(_CHECK.pack(*row, rank[row[0]]) for row in rows)
    replay = subprocess.run(
        _service("verify", short), input=data, check=False, capture_output=True
    )
    if replay.returncode or len(replay.stdout) != 8 * _COST.size:
        raise ValueError("calibration or registration disagrees with physical replay")
    summary = []
    for i, (cost, entry) in enumerate(
        zip(_COST.iter_unpack(replay.stdout), registered, strict=True), 1
    ):
        _, y, ring, cells = entry
        rank_id, blanks, paid, optional = cost
        if rank_id != i:
            raise ValueError("missing registration check")
        n = np.count_nonzero(cells != _MISSING)
        summary.append((int(short), i, y, ring, blanks, paid, optional, n))
    return summary


def verify(root, short=False):
    """Check original service handles, every matched reading and evaluator order."""
    rows = _read(root, short)
    return _verify(rows, _learn(rows, short), short)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory
    if root.exists():
        parser.error("output directory already exists")

    results = []
    for short in (True, False):
        rows = _collect(short)
        registered = _learn(rows, short)
        table = _table(registered, short)
        report = _verify(rows, registered, short)
        results.append((rows, table, report))

    translated, direct = results[0][1], results[1][1]
    measured = direct != _MISSING
    if np.any(translated[measured] != direct[measured]):
        raise ValueError("schedules disagree on measured cells")
    root.mkdir(parents=True)
    summary = []
    for name, (rows, _, report) in zip(_FILES, reversed(results)):
        np.savetxt(
            root / name, rows, fmt="%d", delimiter="\t", header=_HEADER, comments=""
        )
        summary.extend(report)
    np.savetxt(
        root / "summary.tsv",
        summary,
        fmt="%d",
        delimiter="\t",
        header=_SUMMARY,
        comments="",
    )


if __name__ == "__main__":
    main()
