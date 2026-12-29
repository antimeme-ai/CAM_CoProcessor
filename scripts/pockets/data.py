"""Read the Uhlich et al. release (2302) and expose a post-cut catalogue.

XYZ and the five descriptors are assumed available after machining. The CSV's
signed deviation is the one purchased observation, converted from mm to µm.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import IntEnum
from typing import NamedTuple
from zipfile import ZipFile

import numpy as np

from scripts.corpus import verified_path


class Key(NamedTuple):
    family: int          # A = 1, B = 2
    compensated: int
    sample: int
    systematic: int


class Specimen(NamedTuple):
    key: Key
    xyz: np.ndarray
    process: np.ndarray
    y: np.ndarray


_MEMBER = re.compile(
    r"Pocket ([AB]) - (no|with) compensation/Sample ([1-9]) (Random|Systematic) Selection\.csv"
)
_HEADER = (b"MeasuredDeviation;WidthOfCut;DepthOfCut;HeightAtTool;"
           b"MaterialRemovalRate;Feedrate;X;Y;Z")
_STRAY = (b"MeasuredDeviation;WidthOfCut;DepthOfCut;MaterialRemovalRate;"
          b"NormalFeedDistance;Centroid_D1;Y;Z")
_NUMBER = re.compile(rb"-?[0-9]+(?:,[0-9]+)?(?:E[+-]?[0-9]+)?")
_SIZE = {
    Key(f, c, i, s): ((188 if (c, i) in ((0, 6), (1, 2)) else 189) if s
                      else (100 if (f, c) == (1, 0) else 200))
    for f in (1, 2) for c in (0, 1)
    for i in range(1, 10 if (f, c) == (1, 0) else 4)
    for s in ((0, 1) if f == 1 else (0,))
}


def random_catalogues(family):
    """Expected numeric identity and site count for each primary file."""
    return tuple((key, _SIZE[key]) for key in sorted(_SIZE)
                 if key.family == family and not key.systematic)


def read_file(key: Key, payload: bytes) -> Specimen:
    rows = payload.splitlines()
    if not rows or rows.pop(0) != _HEADER:
        raise ValueError(f"{key} column names or order differ")
    if key == Key(1, 0, 1, 1) and (not rows or rows.pop(0) != _STRAY):
        raise ValueError(f"{key} expected extra header in row 2")
    if len(rows) != _SIZE.get(key):
        raise ValueError(f"{key} unexpected row count {len(rows)}")
    x = np.empty((len(rows), 9))
    for i, row in enumerate(rows):
        fields = row.split(b";")
        if len(fields) != 9 or not all(_NUMBER.fullmatch(s) for s in fields):
            raise ValueError(f"{key} malformed numeric record {i+1}")
        x[i] = [float(s.replace(b",", b".")) for s in fields]
    if not np.isfinite(x).all():
        raise ValueError(f"{key} nonfinite value")
    # Canonical site number precedes all descriptor transformations.
    x = x[np.lexsort((x[:, 8], x[:, 7], x[:, 6]))]
    xyz = x[:, 6:].copy()
    if np.any(np.all(xyz[1:] == xyz[:-1], axis=1)):
        raise ValueError(f"{key} repeated position within a file")
    with np.errstate(over="raise"):
        y = 1000 * x[:, 0]
    return Specimen(key, xyz, x[:, 1:6].copy(), y)


def from_archive(path, dev=False) -> tuple[list[Specimen], list[Specimen]]:
    """Check all files in a full run. During development leave B unopened."""
    random = []
    with ZipFile(path) as archive:
        members = {}
        for file in archive.infolist():
            if file.is_dir():
                continue
            match = _MEMBER.fullmatch(file.filename)
            if not match:
                raise ValueError("Unexpected member of source 2302")
            f, c, i, s = match.groups()
            key = Key(1 if f == "A" else 2, int(c == "with"), int(i), int(s == "Systematic"))
            if key in members:
                raise ValueError(f"Duplicate catalogue {key}")
            members[key] = file
        if members.keys() != _SIZE.keys():
            raise ValueError("Source 2302 specimen identities differ")
        for key in sorted(members):
            if dev and key.family == 2:
                continue
            record = read_file(key, archive.read(members[key]))
            if not key.systematic:
                random.append(record)
    train, test = [], []
    for s in random:
        held = (s.key.compensated == 0 and s.key.sample >= 7) if dev else s.key.family == 2
        (test if held else train).append(s)
    return train, test


def load(dev: bool):
    return from_archive(verified_path(2302), dev=dev)


class Exposure(IntEnum):
    FULL = 1
    XYZ = 2
    COARSE = 3  # Nearest millimetre plus all five process descriptors.


class Public(NamedTuple):
    """The only catalogue fields available to a policy, all separately owned."""
    xyz: np.ndarray
    x: np.ndarray
    squared: np.ndarray
    distances: np.ndarray


def _features(specimen, exposure):
    xyz = np.rint(specimen.xyz) if exposure == Exposure.COARSE else specimen.xyz.copy()
    # A constant coordinate such as 0.1 must stay constant even if the
    # specimens have different row counts and different summation error.
    relative = xyz - xyz[0]
    x = relative - relative.mean(axis=0)
    if exposure != Exposure.XYZ:
        x = np.column_stack((x, specimen.process))
    squared = np.square(xyz[:, None, :] - xyz[None, :, :]).sum(axis=2)
    return xyz, x, squared


@dataclass(frozen=True)
class Scale:
    exposure: Exposure
    center: np.ndarray
    width: np.ndarray
    length: float
    rms: float

    def public(self, specimen: Specimen) -> Public:
        xyz, raw, squared = _features(specimen, self.exposure)
        table = Public(xyz, (raw - self.center) / self.width, squared, np.sqrt(squared))
        for a in table:
            a.flags.writeable = False
        return table


def _weights(train):
    if (not train or len({s.key for s in train}) != len(train) or
            any(s.key.family != 1 or s.key.systematic or len(s.y) < 2 for s in train)):
        raise ValueError("Fit on distinct random A specimens only")
    return np.concatenate([np.full(len(s.y), 1. / (len(train) * len(s.y))) for s in train])


def fit_scale(train, exposure: Exposure) -> Scale:
    weights = _weights(train)
    rows, spacing = [], []
    for s in train:
        _, raw, d2 = _features(s, exposure)
        rows.append(raw)
        np.fill_diagonal(d2, np.inf)
        spacing.append(np.median(np.sqrt(d2.min(axis=1))))
    x = np.vstack(rows)
    # Subtract an anchor before averaging so constant features scale exactly.
    center = x[0] + np.average(x - x[0], axis=0, weights=weights)
    width = np.sqrt(np.average(np.square(x - center), axis=0, weights=weights))
    width[width == 0] = 1.
    length = 3 * float(np.median(spacing))
    y = np.concatenate([s.y for s in train])
    rms = float(np.sqrt(np.average(np.square(y), weights=weights)))
    return Scale(exposure, center, width, length or 1., rms or 1.)


def training_rows(train, scale):
    weights = _weights(train)
    x = np.vstack([scale.public(s).x for s in train])
    y = np.concatenate([s.y for s in train])
    return x, y, weights
