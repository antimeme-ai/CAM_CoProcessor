"""Read the same pair predictor for every offered order and both prices."""

from dataclasses import dataclass

import numpy as np

from .layout import PAIRS
from .logs import price
from .plans import Quote, gains

# Upper-triangular categories are unordered, including on repeated types.
_CATEGORY = np.empty((6, 6), int)
_CATEGORY[tuple(PAIRS.T)] = _CATEGORY[tuple(PAIRS[:, ::-1].T)] = np.arange(21)


def _expand(p):
    p = np.asarray(p, np.float64)
    if p.shape[1:] != (28, 21) or not p.size or not np.isfinite(p).all():
        raise ValueError("expected finite predicted cells")
    if np.max(np.abs(p.sum(-1) - 1)) > 1.0e-10:
        raise ValueError("invalid joint mass")
    ordered = p[..., _CATEGORY] * (1 + np.eye(6)) * 0.5
    return ordered.reshape(len(p), 28, 2, 3, 2, 3).swapaxes(3, 4)


def _base(one, batch):
    one = np.asarray(one, np.float64)
    if one.shape != (batch, 84, 2, 3) or not np.isfinite(one).all() or np.any(one < 0):
        raise ValueError("invalid common single forecast")
    if np.max(np.abs(one.sum(-1) - 1)) > 1.0e-10:
        raise ValueError("single-answer masses do not sum to one")
    return one / one.sum(-1, keepdims=True)


def transport(source, target):
    """Row-stochastic map. Keep common mass in place, spread only the excess."""
    gain = np.maximum(target - source, 0)
    excess = np.maximum(source - target, 0)
    total = gain.sum(-1, keepdims=True)
    shares = np.divide(gain, total, out=np.zeros_like(gain), where=total > 0)
    # A row with no mass can stay put. Division occurs before the outer
    # product so arbitrarily small transported mass cannot overflow it.
    send = np.divide(excess, source, out=np.zeros_like(excess), where=source > 0)
    send = np.where(total > 0, send, 0)
    return (1 - send[..., None]) * np.eye(3) + send[..., None] * shares[..., None, :]


@dataclass(frozen=True)
class Decoded:
    joint: np.ndarray
    one: np.ndarray
    local: np.ndarray
    negative: np.ndarray
    missing: np.ndarray
    block_error: np.ndarray
    drift: np.ndarray


def reconcile(cells, common):
    """Condition on queried types after prediction, never before training."""
    raw = _expand(cells)
    common = _base(common, len(raw))
    q = common[:, :28]
    block_error = np.abs(raw.sum((-1, -2)) - 0.25)
    positive = np.maximum(raw, 0)
    total = positive.sum((-1, -2), keepdims=True)
    missing = total == 0
    fallback = q[:, :, :, None, :, None] * q[:, :, None, :, None, :]
    local = np.divide(positive, total, out=fallback, where=~missing)
    first = local.sum(-1)
    drift = np.abs(first[:, :, :, 0] - first[:, :, :, 1])
    marginal = first.mean(3)
    move = transport(first, marginal[:, :, :, None, :])
    joint = move.swapaxes(-1, -2) @ local @ move.swapaxes(2, 3)
    if (
        not np.isfinite(joint).all()
        or np.any(joint < 0)
        or np.max(np.abs(joint - joint.transpose(0, 1, 3, 2, 5, 4))) > 1.0e-10
        or np.max(np.abs(joint.sum(-1) - marginal[:, :, :, None, :])) > 1.0e-10
        or np.max(np.abs(joint.sum((-1, -2)) - 1)) > 1.0e-10
    ):
        raise ArithmeticError("failed to restore a common marginal")
    one = common.copy()
    one[:, :28] = marginal
    return Decoded(
        joint, one, local, np.asarray(cells) < 0, missing[..., 0, 0], block_error, drift
    )


def signed(cells):
    """Nine physical targets at price 6.5, scaled by the treatment cost.

    These are *linear* expectations. Use inverse type assignment masses
    instead of random denominators, including for the contrast terms.
    """
    raw = 4 * _expand(cells)
    u = gains(13) / 12
    contrast = np.array([0.0, 1.0, -1.0])
    first = (raw.sum(-1) @ u).mean(3)
    second = raw @ u
    product = (second @ u)[:, :, [0, 0, 1], [0, 1, 1]]
    cross = second @ contrast
    return np.concatenate([first, product, cross.reshape(len(raw), 28, 4)], axis=-1)


@dataclass(frozen=True)
class Transfer:
    terms: Quote
    receipt: np.ndarray
    repaired: np.ndarray


def reprice(values, common, fee):
    """Price a nine-output signed prediction plus two stored contrast means."""
    v = np.asarray(values, np.float64)
    if v.shape[1:] != (28, 9) or not v.size or not np.isfinite(v).all():
        raise ValueError("expected nine finite signed targets per history")
    fee = price(fee)
    q = _base(common, len(v))[:, :28]
    first = 12 * v[..., :2]
    product = 144 * v[..., [2, 3, 3, 4]].reshape(len(v), 28, 2, 2)
    cross = 12 * v[..., 5:].reshape(len(v), 28, 2, 2)
    other = first[:, :, None, :]
    low = (5.5 * other - product) / 12
    high = (product + 6.5 * other) / 24
    branch = np.stack((low, high + cross / 2, high - cross / 2), axis=-1)
    # At the original price the continuation terms need no individual
    # receipt probabilities. A second price adds that requirement.
    success = (first + 6.5) / 12
    diff = q[..., 1] - q[..., 2]
    receipt = np.stack(
        (1 - success, (success + diff) / 2, (success - diff) / 2), axis=-1
    )
    repaired = np.any(receipt < 0, axis=-1)
    receipt = np.maximum(receipt, 0)
    receipt /= receipt.sum(-1, keepdims=True)
    delta = (fee - 13) / 2
    branch -= delta * receipt[:, :, :, None, :]
    first_pair = np.repeat((first - delta)[:, :, :, None], 2, axis=-1)
    return Transfer(Quote(first_pair, branch, fee), receipt, repaired)


def variance_gap(joint):
    """Necessary condition for a common latent mixture on the repaired pair.

    Given its slot, an ordered pair is independent with identical law u over
    the six (type, response) outcomes. E[uu'] − E[u]E[u]' must be PSD.
    """
    r = joint.swapaxes(3, 4).reshape(len(joint), 28, 6, 6) / 4
    if np.max(np.abs(r - r.swapaxes(-1, -2))) > 1.0e-10:
        raise ValueError("use an exchangeable pair law")
    marginal = r.sum(-1)
    covariance = r - marginal[..., None] * marginal[..., None, :]
    return np.maximum(0, -np.linalg.eigvalsh(covariance)[..., 0])
