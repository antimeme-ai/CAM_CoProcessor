"""Instrument-local distances. Registration checks a plate, never corrects it."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import IntEnum

import numpy as np

from .clock import ordered

NOMINAL = 0.520
RMS_LIMIT = 0.02


class Status(IntEnum):
    VALUE = 1
    WITHHELD = 2
    TIME = 3
    LAYOUT = 4
    COORDINATE = 5
    REGISTRATION = 6


@dataclass(frozen=True, slots=True)
class Track:
    stamps: tuple[int | None, ...]
    nominal: np.ndarray
    xyz: np.ndarray
    cov: np.ndarray | None = None


@dataclass(frozen=True, slots=True)
class Reading:
    code: Status
    ppm: float | None = None
    length: float | None = None
    variance: float | None = None
    rms: float | None = None
    rank: int | None = None
    margin: float | None = None
    stable: bool | None = None

    @property
    def valid(self) -> bool:
        return self.code == Status.VALUE


WITHHELD = Reading(Status.WITHHELD)


def finite(value: float) -> float:
    if not math.isfinite(value):
        raise ValueError("nonfinite metrology calculation")
    return value


def ppm(length: float, reference: float) -> float:
    if (
        min(length, reference) <= 0
        or not math.isfinite(length)
        or not math.isfinite(reference)
    ):
        raise ValueError("invalid chord")
    return finite(1e6 * (float(length) / float(reference) - 1.0))


def projection(cov: np.ndarray, direction: np.ndarray) -> float | None:
    if not np.isfinite(cov).all():
        return None
    size = float(np.abs(cov).max())
    if not size:
        return 0.0
    scaled = cov / size
    if np.max(np.abs(scaled - scaled.T)) > 1.0e-10:
        return None
    sym = (scaled + scaled.T) * 0.5
    if np.linalg.eigvalsh(sym)[0] < -1.0e-10:
        return None
    return max(0.0, finite(size * float(direction @ sym @ direction)))


def variance(h: Track, u: np.ndarray) -> float | None:
    n = len(h.stamps)
    if h.cov is None or h.cov.shape != (n, 3, 3):
        return None
    a, b = (projection(c, u) for c in (h.cov[-6], h.cov[-1]))
    return None if a is None or b is None else finite(a + b)


def scale(a: Reading, b: Reading) -> float | None:
    """Illustrative ppm only, assuming independent Cartesian errors."""
    if a.variance is None or b.variance is None:
        return None
    return 1.0e6 * math.sqrt(finite(a.variance + b.variance)) / NOMINAL


def nominal_ok(xyz: np.ndarray) -> bool:
    return (
        xyz.shape in ((11, 3), (36, 3))
        and np.isfinite(xyz).all()
        and abs(finite(float(np.linalg.norm(xyz[-1] - xyz[-6]))) - NOMINAL) <= 1.0e-10
    )


def tracker(h: Track, template: np.ndarray) -> Reading:
    n = template.shape[0]
    if (
        n not in (11, 36)
        or template.shape != (n, 3)
        or h.nominal.shape != (n, 3)
        or h.xyz.shape != (n, 3)
    ):
        return Reading(Status.LAYOUT)
    if not ordered(h.stamps, n):
        return Reading(Status.TIME)
    if (
        not nominal_ok(h.nominal)
        or not nominal_ok(template)
        or not np.allclose(template, h.nominal, rtol=0.0, atol=1.0e-10)
    ):
        return Reading(Status.LAYOUT)
    if not np.isfinite(h.xyz).all():
        return Reading(Status.COORDINATE)
    delta = h.xyz[-1] - h.xyz[-6]
    length = finite(float(np.linalg.norm(delta)))
    if length == 0.0:
        return Reading(Status.COORDINATE)
    return Reading(
        Status.VALUE, ppm(length, NOMINAL), length, variance(h, delta / length)
    )


def _permutations():
    grid = np.arange(25).reshape(5, 5)
    return np.stack(
        [
            np.rot90(a, turn).ravel()
            for a in (grid, grid[:, ::-1])
            for turn in (1, 2, 3, 0)
        ]
    )


ORDER = _permutations()


def alignment(points: np.ndarray, refs: np.ndarray) -> np.ndarray:
    """Eight 3D rigid fits to centered points, preserving handedness."""
    from_center = points - points.mean(axis=0)
    to_center = refs - refs.mean(axis=1, keepdims=True)
    u, _, vt = np.linalg.svd(from_center.T @ to_center)
    u[:, :, -1] *= np.where(np.linalg.det(u @ vt) < 0.0, -1.0, 1.0)[:, None]
    error = from_center @ (u @ vt) - to_center
    rms = np.sqrt(np.sum(error**2, axis=(1, 2)) / 25)
    if not np.isfinite(rms).all():
        raise ValueError("nonfinite fit")
    return rms


def plate(xyz: np.ndarray, reference: np.ndarray) -> Reading:
    if reference.shape != (25, 3) or not np.isfinite(reference).all():
        raise ValueError("bad reference")
    refs = reference[ORDER]
    base = finite(float(np.linalg.norm(refs[0, 20] - refs[0, 0])))
    if base <= 0:
        raise ValueError("zero reference length")
    if xyz.shape != (25, 3):
        return Reading(Status.LAYOUT)
    if not np.isfinite(xyz).all():
        return Reading(Status.COORDINATE)
    length = finite(float(np.linalg.norm(xyz[20] - xyz[0])))
    if length <= 0.0:
        return Reading(Status.COORDINATE)
    errors = alignment(xyz, refs)
    rms = float(errors[0])
    rank = 1 + int(np.sum(errors[1:] < rms))
    margin = float(errors[1:].min()) - rms
    if margin <= 0.0 or rms > RMS_LIMIT:
        return Reading(Status.REGISTRATION, rms=rms, rank=rank, margin=margin)
    bound = base * 1.0e-6 * math.sqrt(2 / 25)
    stable = rms + bound <= RMS_LIMIT and margin > 2 * bound
    return Reading(
        Status.VALUE,
        ppm(length, base),
        length,
        rms=rms,
        rank=rank,
        margin=margin,
        stable=stable,
    )
