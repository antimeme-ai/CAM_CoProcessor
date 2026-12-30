"""Grouped latent population fits. Only paid receipts contribute likelihood."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from . import probability
from .layout import COUNTS
from .streams import Purpose, stream


@dataclass(frozen=True)
class Fit:
    rows: np.ndarray
    weights: np.ndarray
    mass: np.ndarray
    initial: np.ndarray
    final: np.ndarray


def _groups(hist):
    x = np.asarray(hist)
    if x.dtype.kind not in "iu" or not x.size or x.shape[1:] != (210,) or np.any(x < 0):
        raise ValueError("expected grouped integer multiplicities")
    if np.max(x) > np.iinfo(np.int32).max:
        raise ValueError("group count exceeds the supported range")
    return x.astype(np.int64)


def likelihood(rows):
    """For each group and component give the conditional probability of
    its particular *sequence* of paid north replies given the west types.
    """
    return probability.features(rows).swapaxes(1, 2)


def starts(ids, components):
    """Use paired initialization addresses across budgets and collection rules."""
    keys = np.asarray(ids)
    if (
        keys.dtype.kind not in "iu"
        or keys.shape[1:] != (4,)
        or not len(keys)
        or components not in (1, 2, 8)
    ):
        raise ValueError("invalid fit addresses or mixture size")
    matrix = np.empty((len(keys), 4, components, 2, 3))
    for k, index in enumerate(keys):
        for j in range(4):
            rng = stream(Purpose.MIXTURE, *index.tolist(), j)
            matrix[k, j] = rng.dirichlet([0.5, 0.25, 0.25], size=(components, 2))
    return matrix


def _binary(q):
    return np.stack((q[..., 0], q[..., 1] + q[..., 2]), axis=-1)


def fit(hist, init, binary=False, steps=128):
    """MAP-EM on equal-weight components with .1 pseudo-count per cell.

    Vectorize over task and start. All reductions in the E and M steps
    are within one start. Campaigns with no north have log probability
    zero and no sufficient statistics for either conditional distribution.
    """
    groups = _groups(hist)
    init = np.asarray(init, np.float64)
    if (
        init.ndim != 5
        or init.shape[0] != len(groups)
        or not init.size
        or init.shape[-2:] != (2, 3)
        or not np.isfinite(init).all()
        or np.any(init <= 0)
        or np.max(np.abs(init.sum(-1) - 1)) > 1.0e-10
        or steps < 1
    ):
        raise ValueError("invalid initial conditional probabilities or steps")
    b, s, k = init.shape[:3]
    counts = COUNTS.reshape(210, 2, 3).astype(float)
    alpha = np.full((2, 3), 0.1)
    if binary:
        init, counts, alpha = map(_binary, (init, counts, alpha))
        # Merge identical binary groups before any floating point work.
        counts, kind = np.unique(counts, axis=0, return_inverse=True)
        groups = groups @ np.eye(len(counts), dtype=np.int64)[kind.reshape(-1)]
    # Keep every informative column, including zeros, in fixed order.
    # Dropping columns absent from the batch let neighboring tasks change
    # reduction order and even which component assignment won a near tie.
    copies = groups[:, None, 1:].astype(np.float64)
    categories = counts[1:].reshape(-1, alpha.size)
    params = init.reshape(b, s, k, alpha.size)
    prior = alpha.reshape(-1)

    def e_step(values):
        log = np.log(values)
        target = np.exp(log @ categories.T)
        normalizer = target.sum(-2)
        if not np.all(normalizer > 0):
            raise ArithmeticError("zero probability for an observed group")
        score = (log @ prior).sum(-1) + (copies * np.log(normalizer / k)).sum(-1)
        return target, normalizer, score

    l, total, initial = e_step(params)
    for _ in range(steps):
        latent = l * (copies / total)[:, :, None, :]
        posterior = (latent @ categories + prior).reshape(b, s, k, 2, -1)
        posterior /= posterior.sum(axis=-1, keepdims=True)
        params = posterior.reshape(b, s, k, alpha.size)
        l, total, final = e_step(params)
    if not np.isfinite(final).all() or np.any(final < initial - 1.0e-8):
        raise ArithmeticError("invalid mixture objective")
    # Final scores on thousands of campaigns can differ by less than
    # the rounding error of two separately accumulated f64 objectives.
    # Preserve the update arithmetic. Compare normalized final rows
    # using the host's extended accumulator, then report in double.
    normalized = posterior.astype(np.longdouble)
    normalized /= normalized.sum(-1, keepdims=True)
    _, _, comparison = e_step(normalized.reshape(params.shape))
    tied = (comparison.max(axis=1, keepdims=True) - comparison) <= np.longdouble(
        "1e-11"
    )
    winner = tied.argmax(axis=1)
    final = comparison.astype(np.float64)
    rows = posterior[np.arange(b), winner]
    if binary:
        # Fixed split on output. The discarded symbol's probability
        # contributes only a parameter-independent constant to the score.
        rows = rows[..., [0, 1, 1]]
        rows[..., 1:] *= 0.5
    weights = np.full((b, k), 1 / k)
    return Fit(rows, weights, probability.masses(rows, weights), initial, final)


@lru_cache(maxsize=1)
def grid():
    """Generator-aware quantile support, retaining repeated points."""
    percent = []
    for base in (2, 86):
        for i in [1, 3, 5, 7]:
            x = base + 11 * i // 8
            for j in [1, 3, 5, 7]:
                y = 2 + (97 - x) * j // 8
                percent.append((x, y, 100 - x - y))
    rows = np.array([(u, v) for u in percent for v in percent], np.float64) / 100
    rows.flags.writeable = False
    return rows


@lru_cache(maxsize=1)
def _features():
    return probability.features(grid()[None])[0]


def fit_grid(hist, steps=64):
    """Fit weights on possible tables using an additional 16 uniform groups."""
    groups = _groups(hist)
    if steps < 1:
        raise ValueError("invalid number of grid updates")
    all_terms = _features()
    copies = groups[:, 1:].astype(np.float64)
    terms = all_terms[:, 1:]

    def apply(x, matrix):
        # Perform one vector product per task, even in a batch.
        return (x[:, None, :] @ matrix)[:, 0, :]

    support = len(grid())
    weights = np.full((len(hist), support), 1 / support)
    scale = copies.sum(-1, keepdims=True) + 16

    def objective():
        return (copies * np.log(apply(weights, terms))).sum(-1) + (
            16 / support
        ) * np.log(weights).sum(-1)

    initial = objective()
    for _ in range(steps):
        responsibility = apply(copies / apply(weights, terms), terms.T)
        weights = (weights * responsibility + 16 / support) / scale
    final = objective()
    if (
        not np.isfinite(final).all()
        or np.any(final < initial - 1.0e-8)
        or np.any(abs(weights.sum(-1) - 1) > 1.0e-10)
    ):
        raise ArithmeticError("invalid grid objective or weights")
    rows = np.broadcast_to(grid(), (len(groups), *grid().shape))
    return Fit(
        rows, weights, apply(weights, all_terms), initial[:, None], final[:, None]
    )
