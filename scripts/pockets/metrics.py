"""Fixed decision criterion and diagnostics for the auxiliary objective."""

from typing import NamedTuple

import numpy as np

EPS = 1.0e-6  # µm for paired reporting only. Score ties are exact.


class Contrast(NamedTuple):
    mean: float
    strata: np.ndarray
    specimens: np.ndarray
    seeds: np.ndarray
    leave_one_out: np.ndarray
    wins: int
    ties: int
    losses: int
    passed: bool


def contrast(joint, reference, strata):
    """Compare seed × specimen misses at the prespecified budget.

    An independent-of-seed comparator has one row. Missing trials have NaN
    miss and block the whole contrast. A single-stratum development run also
    cannot pass the two-stratum criterion.
    """
    joint, reference = np.asarray(joint), np.asarray(reference)
    strata = np.asarray(strata)
    if (
        joint.ndim != 2
        or joint.shape[1] < 2
        or not joint.shape[0]
        or reference.shape not in (joint.shape, (1, joint.shape[1]))
        or strata.shape != (joint.shape[1],)
        or not np.isin(strata, (0, 1)).all()
    ):
        raise ValueError("Incompatible paired measurements")
    effect = reference - joint
    if not np.isfinite(effect).all():
        return None
    specimens = effect.mean(axis=0)
    seeds = effect.mean(axis=1)
    groups = np.array(
        [specimens[strata == i].mean() if np.any(strata == i) else np.nan for i in (0, 1)]
    )
    leave = (specimens.sum() - specimens) / (len(specimens) - 1)
    wins = int(np.count_nonzero(specimens > EPS))
    losses = int(np.count_nonzero(specimens < -EPS))
    consistent = wins * 2 > len(specimens) and all(
        np.all(values > EPS) for values in (seeds, groups, leave)
    )
    return Contrast(
        float(specimens.mean()),
        groups,
        specimens,
        seeds,
        leave,
        wins,
        len(specimens) - wins - losses,
        losses,
        consistent,
    )


class Representation(NamedTuple):
    vectors: np.ndarray
    scores: np.ndarray
    shifted: np.ndarray
    unit: float = 1.0


class Diagnostics(NamedTuple):
    pooled_trace: float
    within_trace: float
    fraction: float
    pooled_rank: float
    within_rank: float
    score_rms: float
    largest_change: float
    score_changes: int
    rank_changes: int
    choice_changes: int


def _center(z):
    anchored = z - z[0]
    return anchored - anchored.mean(axis=0)


def spectrum(groups):
    """Center each catalogue separately, then combine the centered rows.

    The eigenvalues of the population covariance are squared singular values
    divided by the row count. Rank zero records exactly constant features.
    """
    z = np.vstack([_center(a) for a in groups])
    eigen = np.linalg.svd(z, compute_uv=False) ** 2 / len(z)
    total = eigen.sum()
    if not total:
        return 0.0, 0.0
    weights = eigen[eigen > 0] / total
    return float(total), float(np.exp(-np.dot(weights, np.log(weights))))


def spread(records: list[Representation]) -> Diagnostics:
    vectors = [r.vectors for r in records]
    pooled, all_rank = spectrum([np.vstack(vectors)])
    within, local_rank = spectrum(vectors)
    score_rms = np.sqrt(
        np.mean([np.mean((_center(np.asarray(r.scores)) * r.unit) ** 2) for r in records])
    )
    changed = ranks = choices = 0
    biggest = 0.0
    for r in records:
        delta = np.max(np.abs(np.subtract(r.scores, r.shifted)))
        biggest = max(biggest, delta * r.unit)
        changed += int(delta > 0.0)
        before, after = (np.argsort(-np.asarray(v), kind="stable") for v in (r.scores, r.shifted))
        ranks += int(not np.array_equal(before, after))
        choices += int(before[0] != after[0])
    return Diagnostics(
        pooled,
        within,
        within / pooled if pooled else np.nan,
        all_rank,
        local_rank,
        float(score_rms),
        float(biggest),
        changed,
        ranks,
        choices,
    )
