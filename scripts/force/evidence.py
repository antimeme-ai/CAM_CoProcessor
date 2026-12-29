"""Strict readers for the verified NIST releases, without extraction to disk."""

import hashlib
import io
import re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np

from .model import SETUPS, Condition, condition
from .signals import FRACTIONS, Reading, bins, label, peak

CONFIG_CUT = {1: (3036, 3037), 2: (3031, 3032)}
IMPACTS = {1: 3040, 2: 3042}
END_MILL = {(1, 1): 13, (1, 2): 12, (2, 1): 18}
MATCHED = {(e, s, p) for e, s in SETUPS for p in range(1, 11)}
DUPLICATE = ((2, 1, 11), (2, 1, 12))
DIRECTION = {(1, 1): "negative X", (1, 2): "positive Y", (2, 1): "positive X"}
TITLES = {
    (1, 1): "Setup 1: 3 flute short collet holder in X direction",
    (1, 2): "Setup 2: 3 flute short collet holder in Y direction",
    (2, 1): "Setup 1: 3 flute heat shrink holder with cutting in X direction",
}
FIELDS = ("Tool diameter (in):", "Flutes:", "Stick out length (in):",
          "Cutting direction:", "Milling type:")
COLUMNS = ("Pass", "Spindle speed (RPM)", "Axial depth (in)", "Radial immersion (in)",
           "Feed per tooth (IPT)", "Feedrate (IPM)", "Cut condition")


def load_sheet(book: ZipFile, strings: list[str], key: tuple[int, int]) -> dict[int, Condition]:
    """Resolve sparse XLSX cells by their address, then records by their pass number."""
    experiment, setup = key
    sheet = ET.fromstring(book.read(f"xl/worksheets/sheet{setup}.xml"))
    rows = {}
    for cell in sheet.iterfind(".//{*}c"):
        match = re.fullmatch(r"([A-G])([1-9][0-9]*)", cell.get("r", ""))
        raw = cell.findtext("{*}v")
        if not match or raw is None:
            continue
        col = ord(match[1]) - ord("A")
        row = rows.setdefault(int(match[2]), {})
        if col in row:
            raise ValueError(f"Duplicate worksheet cell in setup {key}")
        if cell.get("t") == "s":
            index = int(raw)
            if not 0 <= index < len(strings):
                raise ValueError("Invalid shared string index")
            row[col] = strings[index]
        else:
            row[col] = float(raw)

    header = tuple(rows.get(9, {}).get(i) for i in range(7))
    names = tuple(rows.get(i, {}).get(1) for i in range(3, 8))
    props = tuple(rows.get(i, {}).get(2) for i in range(3, 8))
    stickout = 1.4455 if experiment == 1 else 2.951
    if (rows.get(1, {}).get(0) != TITLES[key] or header != COLUMNS or names != FIELDS
            or props != (0.5, 3, stickout, DIRECTION[key], "down")):
        raise ValueError(f"Unexpected setup or worksheet units in {key}")

    result = {}
    expected = range(1, END_MILL[key] + 1)
    for row_id, row in rows.items():
        if row_id <= 9:
            continue
        if set(row) != set(range(7)):
            raise ValueError(f"Incomplete pass in setup {key}")
        p, rpm, axial, radial, feed, ipm, status = (row[i] for i in range(7))
        if p not in expected or p in result:
            raise ValueError(f"Invalid or duplicate pass in setup {key}")
        p = int(p)
        # Later unmatched conditions remain accounted for but never enter fitting.
        if p <= 12:
            c = condition(p)
        else:
            c = Condition(5000, 1) if experiment == 1 else condition(p - 12)
        wanted = (c.rpm, 0.5 if p > 12 and experiment == 1 else 0.25,
                  0.25 if p > 12 else 0.125, c.feed / 1000, 3 * c.rpm * c.feed / 1000, "Stable cut")
        if (rpm, axial, radial, feed, ipm, status) != wanted:
            raise ValueError(f"Inconsistent descriptors in {key}, pass {p}")
        result[p] = c
    if set(result) != set(expected):
        raise ValueError(f"Missing pass in setup {key}")
    return result


def workbook(path: Path, experiment: int):
    with ZipFile(path) as config:
        data = config.read("Cutting parameters.xlsx")
    with ZipFile(io.BytesIO(data)) as book:
        table = ET.fromstring(book.read("xl/sharedStrings.xml"))
        strings = ["".join(el.itertext()) for el in table]
        return {(e, s, p): c for e, s in SETUPS if e == experiment
                for p, c in load_sheet(book, strings, (e, s)).items()}


def force_key(experiment: int, name: str) -> tuple[int, int, int]:
    match = re.fullmatch(r"Spindle Velocity = ([+-]\d+) rpm/Cutting, Setup (\d{2}), "
                         r"Pass (\d{2})/Pass (\d{2})\.txt", name)
    if not match:
        raise ValueError("Unexpected NIST force member name")
    signed, setup, p, leaf = map(int, match.groups())
    high = 7 <= p <= 12 or (experiment == 1 and p == 13)
    expected = (5000 if high else 2500) * (-1 if experiment == 1 else 1)
    if p != leaf or signed != expected:
        raise ValueError(f"Conflicting pass identity or spindle direction in {(experiment, setup, p)}")
    return experiment, setup, p


def validate_samples(rows: np.ndarray, count: int) -> np.ndarray:
    if rows.shape != (count, 5) or not np.isfinite(rows).all():
        raise ValueError("Expected five finite fields per force sample")
    index = np.arange(count)
    if (not np.array_equal(rows[:, 0], index + 1)
            or not np.allclose(rows[:, 1], index / 50_000, atol=5e-7, rtol=0)):
        raise ValueError("Irregular force sequence or relative clock")
    return rows[:, 2:]


def numeric_digest(force: np.ndarray) -> bytes:
    # Normalize signed zero, whitespace, byte order and textual formatting.
    data = np.array(force, dtype="<f8", order="C", copy=True)
    data[data == 0] = 0.
    return hashlib.sha256(data).digest()


def check_payloads(records):
    counts = Counter(k for k, _ in records)
    if set(counts) != MATCHED.union(DUPLICATE) or any(v != 1 for v in counts.values()):
        raise ValueError("Expected 30 eligible and two excluded distinct pass keys")
    hashes = dict(records)
    if hashes[DUPLICATE[0]] != hashes[DUPLICATE[1]]:
        raise ValueError("Known 02 pass 11/12 duplicate was not reproduced")
    if len(set(hashes.values())) != len(MATCHED) + 1:
        raise ValueError("Unexpected duplicated numerical force payload")


def pass_statistics(stream, eligible: bool):
    header = [stream.readline().strip() for _ in range(18)]
    columns = [b"Point", b"Time (s)"] + [f"1-{i}: Channel {i} (N)".encode() for i in range(1, 4)]
    if (header[8:10] != [b"Sampling Rate: 50000", b"Sampling Time: 45"]
            or [item.strip() for item in header[17].split(b",")] != columns):
        raise ValueError("Unexpected NIST force rate, duration or channel declarations")
    numeric = np.loadtxt(stream, delimiter=",", comments=None)
    force = validate_samples(numeric, 2_250_000)
    digest = numeric_digest(force)
    return digest, bins(force) if eligible else None


def read_forces(paths: dict[int, Path]) -> dict[float, dict[tuple[int, int, int], Reading]]:
    """Parse each required pass once and share its bin statistics across thresholds."""
    readings = {f: {} for f in FRACTIONS}
    payloads = []
    for experiment, (config, cuts) in CONFIG_CUT.items():
        expected = set(workbook(paths[config], experiment))
        if experiment == 1:
            expected.update((1, 3, p) for p in range(1, 13))  # Unmatched shell mill.
        with ZipFile(paths[cuts]) as archive:
            members = {}
            for entry in archive.infolist():
                if entry.filename.endswith(".txt"):
                    key = force_key(experiment, entry.filename)
                    if key in members:
                        raise ValueError(f"Duplicate force member for {key}")
                    members[key] = entry
            if set(members) != expected:
                raise ValueError(f"Force records conflict with experiment {experiment} inventory")
            for key, entry in sorted(members.items()):
                if key not in MATCHED and key not in DUPLICATE:
                    continue
                with archive.open(entry) as raw:
                    digest, stats = pass_statistics(io.BufferedReader(raw), key in MATCHED)
                payloads.append((key, digest))
                if stats is not None:
                    for fraction in FRACTIONS:
                        readings[fraction][key] = label(*stats, fraction)
    check_payloads(payloads)
    return readings


def impact_spectrum(stream):
    header = [stream.readline().strip().split(b"\t") for _ in range(23)]
    if (header[22][25:27] != [b"IHF", b"AIH"]
            or header[17][25:27] != [b"N", b"m/s^2"]
            or header[14][25:27] != [b"51200"] * 2
            or header[19][0] != b"X0" or tuple(map(float, header[19][25:27])) != (0., 0.)
            or header[20][25:27] != [b"1.953125E-5"] * 2):
        raise ValueError("Unexpected impact columns, units, sample count, origin or rate")
    data = np.loadtxt(stream, delimiter="\t", usecols=(0, 25, 26), comments=None)
    if (data.shape != (51_200, 3) or not np.isfinite(data).all()
            or not np.allclose(data[:, 0], np.arange(51_200) / 51_200, atol=5.01e-7, rtol=0)):
        raise ValueError("Invalid hammer or acceleration trace")
    return np.fft.rfft(data[:, 1:], axis=0)[100:2001].copy()


def read_impacts(paths: dict[int, Path]):
    """Signed axes ±1, ±2 stand for ±X, ±Y. Keep the two assemblies separate."""
    results = {}
    for experiment, identifier in IMPACTS.items():
        directions = (-1, 2) if experiment == 1 else (1, -2)
        with ZipFile(paths[identifier]) as archive:
            runs = {}
            for member in archive.infolist():
                if "end mill" not in member.filename:
                    continue
                match = re.search(r"([+-])([XY]) direction/Run (\d{3})\.lvm$", member.filename)
                if not match:
                    raise ValueError("Unknown end-mill impact identity")
                direction = (1 if match[2] == "X" else 2) * (1 if match[1] == "+" else -1)
                key = (direction, int(match[3]))
                if key in runs:
                    raise ValueError("Duplicate impact run")
                runs[key] = member
            if set(runs) != {(d, r) for d in directions for r in range(1, 51)}:
                raise ValueError(f"Expected 50 end-mill impacts per axis for experiment {experiment}")
            for d in directions:
                spectra = []
                for r in range(1, 51):
                    with archive.open(runs[d, r]) as raw:
                        spectra.append(impact_spectrum(io.BufferedReader(raw)))
                for lo, hi in ((1, 50), (1, 25), (26, 50)):
                    results[experiment, d, lo, hi] = peak(np.array(spectra[lo - 1:hi]), 100)
    return results
