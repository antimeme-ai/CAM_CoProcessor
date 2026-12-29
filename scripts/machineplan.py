"""Audit signed changes of successive oriented MachinePlan-10K meshes (1201)."""

from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
from enum import IntEnum
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import median
import struct
from typing import BinaryIO, NamedTuple
from zipfile import BadZipFile, ZipFile

import numpy as np


class Split(IntEnum):
    TRAIN = 0
    VALIDATION = 1
    TEST = 2


@dataclass(frozen=True, slots=True)
class Input:
    """The entire visible state for one supplied action, in mm³."""

    kind: int
    subtype: int
    tool: int
    blank: float
    prior: float

    def __post_init__(self):
        if not (0 < self.blank < math.inf and 0 < self.prior < math.inf):
            raise ValueError("expected finite positive blank and prior volumes")


@dataclass(frozen=True, slots=True)
class Step:
    given: Input
    after: float
    reported: float
    excess: float  # Largest coordinate excursion beyond blank bounds in mm.

    def __post_init__(self):
        if not 0 < self.after < math.inf:
            raise ValueError("expected positive oriented successor volume")

    @property
    def change(self) -> float:
        return self.given.prior - self.after

    @property
    def inverted(self) -> bool:
        return self.change < -0.00001

    @property
    def outside(self) -> bool:
        return self.excess > 0.01


@dataclass(frozen=True, slots=True)
class Part:
    number: int
    steps: tuple[Step, ...]

    @property
    def group(self) -> tuple[int, ...]:
        counts = [0] * 7
        for step in self.steps:
            counts[step.given.subtype - 1] += 1
        return tuple(counts)

    @property
    def split(self) -> Split:
        # Study 01 specifies this exact serialization for the offline split.
        counts = ",".join(map(str, self.group)).encode("ascii")
        bucket = int.from_bytes(hashlib.sha256(counts).digest()[:8], "big") % 10
        return Split.TRAIN if bucket < 8 else Split(bucket - 7)


class Mesh(NamedTuple):
    volume: float
    lo: np.ndarray
    hi: np.ndarray


def read_mesh(data: bytes) -> Mesh:
    """Integrate oriented tetrahedra. Closure and consistent winding are assumed."""
    if len(data) < 84:
        raise ValueError("truncated binary STL header")
    count, = struct.unpack_from("<I", data, 80)
    if count == 0 or len(data) != 84 + 50 * count:
        raise ValueError("invalid binary STL length or facet count")
    # Skip each facet's normal and attribute. Widen before any multiplication.
    vertices = np.ndarray((count, 3, 3), "<f4", buffer=data, offset=84 + 12,
                          strides=(50, 12, 4)).astype(np.float64)
    if not np.isfinite(vertices).all():
        raise ValueError("nonfinite STL vertex")
    a, b, c = vertices.transpose(1, 0, 2)
    volume = float((a * np.cross(b, c)).sum(axis=1).sum() / 6)
    return Mesh(volume, vertices.min(axis=(0, 1)), vertices.max(axis=(0, 1)))


# Numeric category codes are one-based. The subtype order defines the split.
KINDS = ("SurfaceContour", "VolumeBased25DMillingOperation", "HoleDrilling", "CylinderMilling")
SUBTYPES = ("AREA_MILL", "FLOOR_WALL", "SPOT_DRILLING", "DRILLING",
            "DEEP_HOLE_DRILLING", "HOLE_MILLING", "BORING_REAMING")


def _member(z: ZipFile, name: str) -> bytes:
    try:
        info = z.getinfo(name)
    except KeyError as exc:
        raise ValueError(f"missing member {name}") from exc
    # All selected members in 1201 are smaller than 1 MiB.
    if info.file_size > 2 * 1024**2:
        raise ValueError(f"oversized member {name}")
    data = z.read(info)  # Reads through the CRC check.
    if len(data) != info.file_size:
        raise ValueError(f"truncated member {name}")
    return data


def _subtype(report: bytes) -> int:
    # Stop at the first template. A later one describes the tool.
    fields = re.findall(r"^Template (Type|Subtype):([^\r\n]*)",
                        report.decode("utf-8-sig"), re.MULTILINE)
    if (len(fields) < 2 or fields[0][0] != "Type" or not fields[0][1].strip()
            or fields[1][0] != "Subtype"):
        raise ValueError("missing operation template")
    return SUBTYPES.index(fields[1][1].strip()) + 1


def _read_part(z: ZipFile, number: int, tools: list[str]) -> Part:
    name = f"featured_part_{number:05}"
    root = name + "/"
    payload = json.loads(_member(z, root + name + "_operations.json"))
    operations = payload["operations"]
    count = payload["machining_summary"]["num_operations"]
    if not isinstance(operations, list) or not operations or count != len(operations):
        raise ValueError("inconsistent operation count")
    blank = read_mesh(_member(z, root + "000_BLANK.stl"))
    prior = blank.volume
    steps = []
    for i, op in enumerate(operations):
        seq = op["sequence_number"]
        if type(seq) is not int or seq != i:
            raise ValueError(f"expected sequence number {i}")
        tool = op["tool_name"]
        if not isinstance(tool, str) or not re.fullmatch(r"[a-zA-Z0-9_]+", tool):
            raise ValueError(f"invalid tool at sequence {i}")
        if tool not in tools:
            tools.append(tool)
        stem = root + f"{i + 1:03}_{tool}"
        subtype = _subtype(_member(z, stem + "_details.txt"))
        given = Input(KINDS.index(op["type"]) + 1, subtype, tools.index(tool) + 1,
                      blank.volume, prior)
        mesh = read_mesh(_member(z, stem + ".stl"))
        reported = op["volume_removed_mm3"]
        if type(reported) not in (int, float) or not 0 <= reported < math.inf:
            raise ValueError(f"invalid reported removal at sequence {i}")
        excess = max(0.0, float((mesh.hi - blank.hi).max()), float((blank.lo - mesh.lo).max()))
        steps.append(Step(given, mesh.volume, reported, excess))
        prior = mesh.volume
    return Part(number, tuple(steps))


def read_parts(source: Path | BinaryIO) -> list[Part]:
    """Read selected members without extracting the archive or retaining vertices."""
    with ZipFile(source) as z:
        if len(set(z.namelist())) != len(z.infolist()):
            raise ValueError("duplicate ZIP member")
        numbers = []
        for info in z.infolist():
            if info.filename.endswith("_operations.json"):
                match = re.fullmatch(r"featured_part_([0-9]{5})/featured_part_\1_operations\.json",
                                     info.filename)
                if not match:
                    raise ValueError("mismatched operation directory and part")
                numbers.append(int(match[1]))
        if not numbers:
            raise ValueError("no part records")
        # Assign tool codes by first appearance in numeric part and operation order.
        tools: list[str] = []
        parts = []
        for number in sorted(numbers):
            try:
                parts.append(_read_part(z, number, tools))
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"part {number} — {exc}") from exc
    return parts


class Medians(NamedTuple):
    raw: float
    blank: float
    prior: float


class Prediction(NamedTuple):
    zero: float
    overall: float
    kind: float
    subtype: float
    tool: float
    blank: float
    prior: float


@dataclass
class Model:
    overall: float
    kinds: dict[int, float]
    subtypes: dict[int, Medians]
    tools: dict[tuple[int, int], Medians]

    def predict(self, x: Input) -> Prediction:
        if x.kind not in self.kinds or x.subtype not in self.subtypes:
            raise ValueError("unseen operation type or subtype")
        sub = self.subtypes[x.subtype]
        chosen = self.tools.get((x.subtype, x.tool), sub)
        return Prediction(0.0, self.overall, self.kinds[x.kind], sub.raw, chosen.raw,
                          chosen.blank * x.blank, chosen.prior * x.prior)


def _medians(rows: list[Step]) -> Medians:
    return Medians(median(s.change for s in rows),
                   median(s.change / s.given.blank for s in rows),
                   median(s.change / s.given.prior for s in rows))


def fit(parts: list[Part]) -> Model:
    kinds = defaultdict(list)
    subtypes = defaultdict(list)
    tools = defaultdict(list)
    changes = []
    for part in parts:
        if part.split != Split.TRAIN:
            continue
        for step in part.steps:
            x = step.given
            changes.append(step.change)
            kinds[x.kind].append(step.change)
            subtypes[x.subtype].append(step)
            tools[x.subtype, x.tool].append(step)
    if not changes:
        raise ValueError("no training steps")
    return Model(median(changes), {k: median(v) for k, v in kinds.items()},
                 {k: _medians(v) for k, v in subtypes.items()},
                 {k: _medians(v) for k, v in tools.items()})


@dataclass
class Scores:
    """Columns follow Prediction. Relative errors are fractions of blank volume."""

    mae: np.ndarray
    median: np.ndarray
    relative: np.ndarray
    part_mae: np.ndarray
    fallbacks: int
    group_sums: np.ndarray
    group_counts: np.ndarray
    subtype_errors: dict[int, list[np.ndarray]]


def score(model: Model, parts: list[Part]) -> Scores:
    if not parts:
        raise ValueError("empty evaluation split")
    errors, relative = [], []
    sums = defaultdict(lambda: np.zeros(len(Prediction._fields)))
    counts = defaultdict(int)
    by_subtype = defaultdict(list)
    fallbacks = 0
    for part in parts:
        group = part.group
        predicted = []
        for step in part.steps:
            x = step.given
            fallbacks += (x.subtype, x.tool) not in model.tools
            predicted.append(model.predict(x))
        actual = np.array([s.change for s in part.steps])
        absolute = np.abs(predicted - actual[:, None])
        errors.append(absolute)
        for step, row in zip(part.steps, absolute):
            by_subtype[step.given.subtype].append(row)
        relative.append(absolute / part.steps[0].given.blank)
        sums[group] += absolute.sum(axis=0)
        counts[group] += len(absolute)
    pooled = np.concatenate(errors)
    return Scores(pooled.mean(axis=0), np.median(pooled, axis=0),
                  np.concatenate(relative).mean(axis=0),
                  np.mean([e.mean(axis=0) for e in errors], axis=0), fallbacks,
                  np.array(list(sums.values())), np.array([counts[g] for g in sums]), by_subtype)


def comparison(scores: Scores, baseline: int, candidate: int) -> tuple[float, float, float]:
    """Paired reduction in row MAE, resampling whole groups in first-appearance order."""
    improvement = scores.group_sums[:, baseline] - scores.group_sums[:, candidate]
    n = len(improvement)
    indices = np.random.default_rng(20261229).integers(n, size=(10000, n))
    draws = improvement[indices].sum(axis=1) / scores.group_counts[indices].sum(axis=1)
    lo, hi = np.percentile(draws, (2.5, 97.5))
    return float(scores.mae[baseline] - scores.mae[candidate]), float(lo), float(hi)


def report(parts: list[Part]) -> str:
    model = fit(parts)
    partitions = {split: [p for p in parts if p.split == split] for split in Split}
    lines = ["1201   signed change = prior - successor   mm³",
             "split\tgroups\tparts\tsteps\tinverted\toutside\teither"]
    for split in (*Split, None):
        subset = parts if split is None else partitions[split]
        label = "ALL" if split is None else split.name
        groups = {p.group for p in subset}
        steps = [s for p in subset for s in p.steps]
        inverted = sum(s.inverted for s in steps)
        outside = sum(s.outside for s in steps)
        either = sum(s.inverted or s.outside for s in steps)
        lines.append(f"{label}\t{len(groups)}\t{len(subset)}\t{len(steps)}\t"
                     f"{inverted}\t{outside}\t{either}")

    steps = [s for p in parts for s in p.steps]
    disagreement = max(abs(abs(s.change) - s.reported) for s in steps)
    lines.append(f"max magnitude disagreement\t{disagreement:.10f}")
    lines.append(f"tools\t{len({s.given.tool for s in steps})}")
    growth = [(p.number, i, s) for p in parts for i, s in enumerate(p.steps) if s.inverted]
    if growth:
        number, seq, step = min(growth, key=lambda g: g[2].change)
        lines.append("case\tpart\tsequence\tchange\treported")
        lines.append(f"largest growth\t{number}\t{seq}\t{step.change:.6f}\t{step.reported:.4f}")
    lines.append(f"global training median\t{model.overall:.4f}")
    lines.append("subtype\tsteps\tinverted\ttraining median")
    for subtype, m in sorted(model.subtypes.items()):
        selected = [s for s in steps if s.given.subtype == subtype]
        lines.append(f"{subtype}\t{len(selected)}\t{sum(s.inverted for s in selected)}\t{m.raw:.4f}")

    val = score(model, partitions[Split.VALIDATION])
    test = score(model, partitions[Split.TEST])
    lines.extend([f"tool fallbacks\tvalidation {val.fallbacks}\ttest {test.fallbacks}",
                  "model\tvalidation MAE\ttest MAE\tmedian AE\tmean AE/blank\tpart MAE"])
    names = Prediction._fields
    for i, label in enumerate(names):
        lines.append(f"{label}\t{val.mae[i]:.2f}\t{test.mae[i]:.2f}\t{test.median[i]:.2f}\t"
                     f"{test.relative[i]:.5%}\t{test.part_mae[i]:.2f}")
    lines.append("test subtype\tsteps\ttool MAE\tblank MAE\tprior MAE")
    for subtype, rows in sorted(test.subtype_errors.items()):
        tool, blank, prior = np.mean(rows, axis=0)[4:]
        lines.append(f"{subtype}\t{len(rows)}\t{tool:.2f}\t{blank:.2f}\t{prior:.2f}")
    lines.append("baseline\tcandidate\ttest MAE reduction\t2.5%\t97.5%")
    for baseline, candidate in ((0, 4), (4, 5), (4, 6), (5, 6)):
        mean, lo, hi = comparison(test, baseline, candidate)
        lines.append(f"{names[baseline]}\t{names[candidate]}\t{mean:.2f}\t{lo:.2f}\t{hi:.2f}")
    return "\n".join(lines)


def main():
    from scripts.corpus import verified_path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        print(report(read_parts(verified_path(1201))))
    except (OSError, ValueError, BadZipFile) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
