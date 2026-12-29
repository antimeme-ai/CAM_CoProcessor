"""Small matched probe scorers. Only the four student layers survive training."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from math import sqrt
from typing import NamedTuple

import numpy as np


class Arm(IntEnum):
    DIRECT = 1
    DIRECT_REG = 2
    RAW = 3
    RAW_REG = 4
    JOINT = 5
    BLIND_DIRECT = 6
    BLIND_JOINT = 7
    SHUFFLED = 8


_BATCH = 64
_RAW = (Arm.RAW, Arm.RAW_REG)
_JOINT = (Arm.JOINT, Arm.BLIND_JOINT, Arm.SHUFFLED)
_BLIND = (Arm.BLIND_DIRECT, Arm.BLIND_JOINT)


class Layer(NamedTuple):
    weight: np.ndarray
    bias: np.ndarray

    def __call__(self, x):
        return x @ self.weight + self.bias


def _initialize(arm: Arm, seed: int, width: int) -> tuple[Layer, ...]:
    def layer(rng, inputs, outputs):
        radius = sqrt(6 / (inputs + outputs))
        return Layer(rng.uniform(-radius, radius, (inputs, outputs)), np.zeros(outputs))

    student = np.random.default_rng([seed, 1])
    layers = (layer(student, 8, 16), layer(student, 16 + width, 24),
              layer(student, 24, 4), layer(student, 4, 1))
    head = np.random.default_rng([seed, 2])
    if arm in _RAW:
        return layers + (layer(head, 4, 4),)
    if arm in _JOINT:
        return layers + (layer(head, 4, 12), layer(head, 12, 4))
    return layers


def _inputs(context, x, blind):
    context = np.asarray(context, dtype=np.float64)
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] not in (3, 8) or context.shape != (len(x), 8):
        raise ValueError("expected an 8-column context and matching 3- or 8-column queries")
    if blind:
        context = context.copy()
        context[:, 2:7] = 0.0  # Keep presence, count and nearest purchased distance.
    if not np.isfinite(context).all() or not np.isfinite(x).all():
        raise ValueError("nonfinite context or query")
    return context, x


def _forward(layers, context, x):
    encoder, combine, project, readout = layers[:4]
    encoded = np.tanh(encoder(context))
    features = np.concatenate((encoded, x), axis=1)
    hidden = np.tanh(combine(features))
    p = project(hidden)
    # A matrix-vector BLAS kernel can reduce the last few rows in a different
    # order. Sum the four products per row to preserve exact ties.
    scores = (p * readout.weight[:, 0]).sum(axis=1) + readout.bias[0]
    return scores, p, hidden, features


@dataclass(frozen=True, slots=True)
class Student:
    layers: tuple[Layer, ...]
    blind: bool

    def predict(self, context, x) -> tuple[np.ndarray, np.ndarray]:
        """Return linear scores and the corresponding four-channel vectors."""
        context, x = _inputs(context, x, self.blind)
        if x.shape[1] + 16 != self.layers[1].weight.shape[0]:
            raise ValueError("query width differs from training")
        scores, p, _, _ = _forward(self.layers, context, x)
        if not np.isfinite(scores).all() or not np.isfinite(p).all():
            raise ValueError("nonfinite student output")
        return scores, p


def _regularizer(z: np.ndarray) -> tuple[float, np.ndarray]:
    """One branch of the variance and covariance objective in design §3."""
    n, d = z.shape
    centered = z - z.mean(axis=0)
    covariance = centered.T @ centered / (n - 1)
    sigma = np.sqrt(covariance.diagonal() + 1e-4)
    np.fill_diagonal(covariance, 0)
    floor = np.maximum(1 - sigma, 0).mean()
    loss = .1 * floor + .02 * (covariance ** 2).sum() / d
    # Study 08, VICReg. Both ordered entries of each off-diagonal pair count.
    # d||offdiag(C)||²/dZ = 4 Z_centered offdiag(C) / (n - 1).
    grad = .08 * (centered @ covariance) - .1 * centered * (sigma < 1) / sigma
    return float(loss), grad / (d * (n - 1))


def _gradient(inputs, delta):
    return Layer(inputs.T @ delta, delta.sum(axis=0))


def _loss_and_gradient(arm, layers, context, x, patch, order=None):
    """Use exactly one batch. The scalar target always follows the query order."""
    scores, p, hidden, features = _forward(layers, context, x)
    residual = scores - np.abs(patch[:, 0])
    loss = (residual ** 2).mean()
    ds = (2 / len(scores)) * residual[:, None]
    dp = ds @ layers[3].weight.T

    if arm in (Arm.DIRECT_REG, Arm.RAW_REG) or arm in _JOINT:
        penalty, gradient = _regularizer(p)
        loss += penalty
        dp += gradient

    extra = ()
    if arm in _RAW:
        difference = layers[4](p) - patch
        loss += .25 * (difference ** 2).mean()
        delta = (.5 / difference.size) * difference
        dp += delta @ layers[4].weight.T
        extra = (_gradient(p, delta),)
    elif arm in _JOINT:
        # The target uses the signed hidden patch. Both branches receive
        # gradients here, unlike the momentum targets studied in paper 6002.
        target = patch[order] if arm == Arm.SHUFFLED else patch
        encoded = np.tanh(layers[4](target))
        v = layers[5](encoded)
        difference = p - v
        loss += .25 * (difference ** 2).mean()
        alignment = (.5 / difference.size) * difference
        dp += alignment
        penalty, gradient = _regularizer(v)
        loss += penalty
        dv = gradient - alignment
        de = (dv @ layers[5].weight.T) * (1 - encoded ** 2)
        extra = (_gradient(target, de), _gradient(encoded, dv))

    dh = (dp @ layers[2].weight.T) * (1 - hidden ** 2)
    dc = (dh @ layers[1].weight[:16].T) * (1 - features[:, :16] ** 2)
    gradients = (_gradient(context, dc), _gradient(features, dh),
                 _gradient(hidden, dp), _gradient(p, ds))
    return float(loss), gradients + extra


def _adam(params, gradients, first, second, t):
    for w, g, m, v in zip(params, gradients, first, second, strict=True):
        m *= .9
        m += .1 * g
        v *= .999
        v += .001 * g**2
        w -= .003 * (m / (1 - .9**t)) / (np.sqrt(v / (1 - .999**t)) + 1e-8)


def fit(arm: Arm, seed: int, context, x, patch) -> Student:
    """One update per consecutive batch of 64. Use the final student weights."""
    arm = Arm(arm)
    blind = arm in _BLIND
    context, x = _inputs(context, x, blind)
    patch = np.asarray(patch, dtype=np.float64)
    if not len(x) or len(x) % _BATCH:
        raise ValueError("expected complete training batches of 64")
    if patch.shape != (len(x), 4) or not np.isfinite(patch).all():
        raise ValueError("expected a signed, finite four-value patch per query")

    layers = _initialize(arm, seed, x.shape[1])
    params = tuple(a for layer in layers for a in layer)
    first = [np.zeros_like(w) for w in params]
    second = [np.zeros_like(w) for w in params]
    shuffle = np.random.default_rng([seed, 3])
    with np.errstate(over="raise", divide="raise", invalid="raise"):
        for t, start in enumerate(range(0, len(x), _BATCH), 1):
            sl = slice(start, start + _BATCH)
            order = shuffle.permutation(_BATCH) if arm == Arm.SHUFFLED else None
            loss, gradients = _loss_and_gradient(
                arm, layers, context[sl], x[sl], patch[sl], order)
            if not np.isfinite(loss):
                raise ValueError(f"nonfinite loss on batch {t}")
            _adam(params, (a for layer in gradients for a in layer), first, second, t)
    for w in params:
        if not np.isfinite(w).all():
            raise ValueError("nonfinite learned parameter")
        w.flags.writeable = False
    return Student(layers[:4], blind)
