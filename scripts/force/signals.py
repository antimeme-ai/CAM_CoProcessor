"""Whole-pass labels and independent hammer-response estimates."""

from typing import NamedTuple

import numpy as np

FRACTIONS = (0.50, 0.35, 0.65)


class Reading(NamedTuple):
    load: float
    start: int     # Retained bins [start, stop), after edge trimming.
    stop: int
    censored: bool


def bins(force: np.ndarray, idle_samples: int = 25_000,
         width: int = 6_000) -> tuple[np.ndarray, np.ndarray]:
    """Per-bin AC variation for gating, and full resultant RMS for the label."""
    if (force.ndim != 2 or force.shape[1] != 3 or width <= 0 or len(force) % width
            or not 0 < idle_samples <= len(force) or not np.isfinite(force).all()):
        raise ValueError("Invalid three-channel force record or bin size")
    centered = force - force[:idle_samples].mean(axis=0)
    blocks = centered.reshape(-1, width, 3)
    activity = np.sqrt(blocks.var(axis=1).sum(axis=1))
    rms = np.sqrt(np.square(blocks).mean(axis=1).sum(axis=1))
    return activity, rms


def label(activity: np.ndarray, rms: np.ndarray, fraction: float) -> Reading:
    if (activity.ndim != 1 or len(activity) < 3 or activity.shape != rms.shape
            or not np.isfinite((activity, rms)).all() or not 0 < fraction < 1):
        raise ValueError("Invalid bin statistics or threshold fraction")
    threshold = fraction * np.percentile(activity, 99, method="linear")
    active = activity > threshold
    edges = np.flatnonzero(np.diff(np.r_[False, active, False])).reshape(-1, 2)
    if not len(edges):
        raise ValueError("No activity above threshold")
    lengths = edges[:, 1] - edges[:, 0]
    start, stop = edges[lengths.argmax()]
    if stop - start < 3:
        raise ValueError("No sustained activity after trimming")
    load = float(np.median(rms[start + 1:stop - 1]))
    return Reading(load, int(start + 1), int(stop - 1), bool(stop == len(activity)))


class Peak(NamedTuple):
    hz: int
    response: complex
    coherence: float
    displacement: float   # µm/N at the selected acceleration peak


def h1(force: np.ndarray, accel: np.ndarray):
    """Trials are the first axis. Zero-input bins have no identified response."""
    if force.shape != accel.shape or not len(force) or not np.isfinite((force, accel)).all():
        raise ValueError("Invalid hammer and acceleration spectra")
    ff = np.sum(np.abs(force) ** 2, axis=0)
    aa = np.sum(np.abs(accel) ** 2, axis=0)
    fa = np.sum(np.conj(force) * accel, axis=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        return fa / ff, np.abs(fa) ** 2 / (ff * aa)


def peak(spectra: np.ndarray, first_hz: int) -> Peak:
    """One-second transforms, trials × consecutive frequencies × (force, acceleration)."""
    response, coherence = h1(spectra[:, :, 0], spectra[:, :, 1])
    if not np.isfinite(response).any():
        raise ValueError("No measured excitation in the requested band")
    i = int(np.nanargmax(np.abs(response)))
    if not np.isfinite(coherence[i]):
        raise ValueError("No acceleration at the selected frequency")
    hz = i + first_hz
    displacement = abs(response[i]) * 1e6 / (2 * np.pi * hz) ** 2
    return Peak(hz, complex(response[i]), float(coherence[i]), float(displacement))
