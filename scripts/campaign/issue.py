"""Compile the same paid forecasts into the registered policy variants."""

from dataclasses import dataclass
from enum import IntEnum

import numpy as np

from . import decoder, nets, plans


class View(IntEnum):
    SHARED = 0
    COMPLETE = 1
    ERASE = 2
    LOCAL = 3
    SIMULTANEOUS = 4


def primary(arch):
    return View.COMPLETE if nets.Arch(arch) == nets.Arch.SINGLE else View.SHARED


@dataclass(frozen=True)
class Estimate:
    valid: np.ndarray
    own: np.ndarray | None = None
    joint: np.ndarray | None = None
    decoded: decoder.Decoded | None = None
    signed: np.ndarray | None = None

    def pairs(self, view):
        view = View(view)
        if self.joint is None:
            raise ValueError("the signed fit supplies no joint probabilities")
        if view == View.LOCAL:
            if self.decoded is None:
                raise ValueError("only a decoded table has a local variant")
            return self.decoded.local
        if view == View.ERASE:
            return plans.erase(self.joint)
        if view == View.SIMULTANEOUS:
            return plans.simultaneous(self.own)
        return self.joint

    def terms(self, common, fee, view):
        view = View(view)
        if self.signed is not None:
            if view != View.SHARED:
                raise ValueError("only the shared signed planner is defined")
            return decoder.reprice(self.signed, common, fee).terms
        return plans.quote(self.pairs(view), fee)

    def code(self, common, fee, view):
        view = View(view)
        terms = self.terms(common, fee, view)
        one = self.own if view == View.COMPLETE else common
        actions = plans.solve(one, fee, terms).code
        actions[~self.valid] = 0
        return actions


def single(one):
    return Estimate(np.ones(len(one), bool), one, plans.updates(one))


def table(cells, common):
    d = decoder.reconcile(cells, common)
    return Estimate(np.ones(len(cells), bool), d.one, d.joint, d)


def network(arch, out, common, valid):
    """Substitute finite placeholders only for rows issued direct treatment."""
    arch = nets.Arch(arch)
    valid = np.asarray(valid)
    out = np.asarray(out, float)
    if (
        valid.dtype != np.bool_
        or valid.shape != (len(common),)
        or len(out) != len(common)
    ):
        raise ValueError("one validity bit and one forecast per fit required")
    if not np.isfinite(out[valid]).all():
        raise ValueError("nonfinite model on an active fit")
    if arch == nets.Arch.SINGLE:
        if out.shape != common.shape:
            raise ValueError("missing single-answer probabilities")
        own = np.where(valid[:, None, None, None], out, 1.0 / 3)
        return Estimate(valid, own, plans.updates(own))
    if arch == nets.Arch.DIRECT:
        if out.shape[1:] != (28, 9):
            raise ValueError("missing signed outputs")
        return Estimate(valid, signed=np.where(valid[:, None, None], out, 0.0))
    if out.shape[1:] != (28, 21):
        raise ValueError("missing pair probabilities")
    d = decoder.reconcile(np.where(valid[:, None, None], out, 1.0 / 21), common)
    return Estimate(valid, d.one, d.joint, d)
