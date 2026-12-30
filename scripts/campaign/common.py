"""Evaluate final-pair choices under a common distribution of paid histories."""

from dataclasses import dataclass
from math import comb
from typing import NamedTuple

import numpy as np

from . import account, banks, logs, moments, plans, probability
from .layout import ACTIVE, LEFT, NEXT, ROW, H, validate_policy

_TYPE = np.arange(2)[:, None]
_MIXED = _TYPE + _TYPE.T
_ROWS = ROW[np.arange(28)[:, None, None], 2 - _MIXED, _MIXED]
_BITS = np.array([4, 8, 16], np.uint8)
_POP = np.array([i.bit_count() for i in range(8)])
_EXPOSURE = np.array(
    [
        comb(4, len(h) + 2)
        * 0.8 ** (len(h) + 2)
        * 0.2 ** (2 - len(h))
        * banks.history_weight(i)
        / 4
        for i, h in enumerate(H[:28])
    ]
)


class Loss(NamedTuple):
    first: np.ndarray
    branch: np.ndarray
    bad_first: np.ndarray
    bad_reply: np.ndarray
    stopped: np.ndarray
    investment: np.ndarray
    savings: np.ndarray


class Changes(NamedTuple):
    active: np.ndarray
    earlier: np.ndarray
    first: np.ndarray
    bits: np.ndarray
    first_mass: np.ndarray
    reply_mass: np.ndarray


class Error(NamedTuple):
    immediate: np.ndarray
    branch: np.ndarray
    offer: np.ndarray
    receipt: np.ndarray
    joint: np.ndarray
    drift: np.ndarray


class Products(NamedTuple):
    immediate: np.ndarray
    branch: np.ndarray
    offer: np.ndarray


def _possibilities(first, branch):
    return first + np.maximum(0, branch).sum(-1)


def _oriented(act, t):
    # t has axes history, hypothetical first type, other type, replies.
    use = act == 2 + _TYPE
    if t.ndim == 4:
        use = use[..., None]
    return np.where(use, t, t.swapaxes(1, 2))


def _codes(code):
    validate_policy(code)
    if code.ndim != 2:
        raise ValueError("use a flat batch of policies")
    return code[:, _ROWS]


@dataclass(frozen=True)
class Forced:
    fee: int
    mass: np.ndarray
    joint: np.ndarray
    scaled_first: np.ndarray
    scaled_branch: np.ndarray
    denominator: np.ndarray
    m: np.ndarray
    cells: np.ndarray

    @property
    def first(self):
        return self.scaled_first / self.denominator

    @property
    def branch(self):
        return self.scaled_branch / self.denominator[..., None]

    def _mean(self, values):
        return (values * self.mass).sum((1, 2, 3))

    def loss(self, code):
        entries = _codes(code)
        acts = entries & 3
        stop = acts == 0
        # Compare integers until aggregating. A break-even branch has no
        # regret even when the policy paid on it.
        q = _possibilities(self.scaled_first, self.scaled_branch)
        best = np.maximum(0, np.maximum(q, q.swapaxes(1, 2)))
        picked = np.where(stop, 0, _oriented(acts, q))
        first = best - picked
        branch = _oriented(acts, self.scaled_branch)
        paid = (entries[..., None] & _BITS) != 0
        wrong = (~stop[..., None]) & np.where(paid, branch < 0, branch > 0)
        extra = (wrong * np.abs(branch)).sum(-1)
        prob = _oriented(acts, self.joint.sum(-1))
        second = _oriented(acts, self.scaled_first.swapaxes(1, 2))
        incurred = _oriented(acts, self.scaled_first)
        gain = picked - extra - np.maximum(0, second)
        invest = (~stop) & (incurred < 0) & (gain > 0)
        return Loss(
            self._mean(first / self.denominator),
            self._mean(extra / self.denominator),
            self._mean(first > 0),
            self._mean((wrong * prob).sum(-1)),
            self._mean(stop),
            self._mean(invest),
            self._mean(invest * gain / self.denominator),
        )

    def changed(self, a, b):
        if a.shape != b.shape:
            raise ValueError("match every fit in a comparison")
        s, t = _codes(a), _codes(b)
        changed = (s & 3) != (t & 3)
        same_order = (~changed) & ((s & 3) > 0)
        prob = _oriented(s & 3, self.joint.sum(-1))
        bits = (((s ^ t)[..., None] & _BITS) != 0) & same_order[..., None]
        # Count each actual state once. The mixture of orders in mass
        # accounts for the two permutations of a mixed type pair.
        a2, b2 = a[:, LEFT == 2], b[:, LEFT == 2]
        order = (a2 & 3) != (b2 & 3)
        same = (~order) & ((a2 & 3) > 0)
        return Changes(
            (a[:, ACTIVE] != b[:, ACTIVE]).sum(-1),
            (a[:, LEFT > 2] != b[:, LEFT > 2]).sum(-1),
            order.sum(-1),
            (_POP[(a2 ^ b2) >> 2] * same).sum(-1),
            self._mean(changed),
            self._mean((bits * prob).sum(-1)),
        )

    def error(self, terms, *, pair=None, one=None, receipt=None):
        """Conditional forecast error, averaged over both offered orders."""
        if terms.fee != self.fee:
            raise ValueError("compare at the same price")
        n = len(terms.first)
        if (
            not n
            or terms.first.shape != (n, 28, 2, 2)
            or terms.branch.shape != (n, 28, 2, 2, 3)
            or not np.isfinite(terms.first).all()
            or not np.isfinite(terms.branch).all()
        ):
            raise ValueError("one finite quote per forecast required")
        if pair is not None and one is not None and receipt is None:
            checked = plans.quote(pair, self.fee)
            if (
                one.shape != (n, 84, 2, 3)
                or len(pair) != n
                or not np.allclose(checked.first, terms.first, atol=1.0e-12, rtol=0.0)
                or not np.allclose(checked.branch, terms.branch, atol=1.0e-12, rtol=0.0)
            ):
                raise ValueError("quotes disagree with delivered ordered forecasts")
            one = plans._probabilities(one, (84, 2, 3))
            law = pair.sum(-1)
            joint = self._mean(((pair - self.joint) ** 2).sum((-1, -2)))
            other = one[:, :28, None]
            drift = self._mean(0.5 * np.abs(pair.sum(-2) - other).sum(-1))
        elif receipt is not None and pair is None and one is None:
            if receipt.shape != (n, 28, 2, 3):
                raise ValueError("one signed receipt prediction per quote")
            law = plans._probabilities(receipt, (28, 2, 3))[:, :, :, None]
            joint = drift = np.full(len(law), np.nan)
        else:
            raise ValueError(
                "use the ordered pair plus first forecast or a signed receipt"
            )
        offer = _possibilities(terms.first, terms.branch)
        true = _possibilities(self.first, self.branch)
        return Error(
            self._mean(abs(terms.first - self.first)),
            self._mean(abs(terms.branch - self.branch).sum(-1)),
            self._mean(abs(offer - true)),
            self._mean(((law - self.joint.sum(-1)) ** 2).sum(-1)),
            joint,
            drift,
        )

    def products(self, q, signed):
        """Use issued likelihood-weighted estimates without dividing by them."""
        g = moments.gains(q, self.fee, signed)
        first = g[:, :28, :, None]
        branch = g[:, NEXT[:28].reshape(28, 2, 3)].swapaxes(3, 4)
        scale = self.m[:28, None, None]
        a = self.first * scale
        b = self.branch * scale[..., None]

        def amount(t):
            return (t * _EXPOSURE[:, None, None]).sum((1, 2, 3))

        return Products(
            amount(abs(first - a)),
            amount(abs(branch - b).sum(-1)),
            amount(abs(_possibilities(first, branch) - _possibilities(a, b))),
        )

    def cell_error(self, raw):
        """Squared raw error on the expected assignment bank of this task."""
        if (
            raw.shape[1:] != (28, 21)
            or not raw.size
            or not np.isfinite(raw).all()
            or np.any(np.abs(raw.sum(-1) - 1) > 1.0e-10)
        ):
            raise ValueError("invalid raw cells")
        r = self.cells.sum(-1, keepdims=True)
        c = self.cells.sum(0)
        return (r * (raw - self.cells / r) ** 2 / c).sum((1, 2))


def forced(law, fee, redraw=False):
    """Fixed earlier pieces, both types of the pending pair still available."""
    fee = logs.price(fee)
    mass = account.scale(law, redraw)
    m = mass / mass[0]
    g = (24 - fee) * mass[:84, None] - 24 * mass[NEXT[:, [0, 3]]]
    branch = g[NEXT[:28].reshape(28, 2, 3)].swapaxes(2, 3)
    first = np.broadcast_to(g[:28, :, None], (28, 2, 2))
    joint = probability.pair(m[None])[0]
    weights = np.broadcast_to((m[:28] * _EXPOSURE)[:, None, None], first.shape)
    cells = banks.expected(m[None]).pair[0]
    return Forced(
        fee,
        weights,
        joint,
        first,
        branch,
        2 * mass[:28, None, None],
        m,
        cells / cells.sum(),
    )
