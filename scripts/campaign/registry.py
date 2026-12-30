"""Fixed settings, numerical identities and prespecified comparisons."""

from dataclasses import dataclass
from enum import IntEnum
from functools import lru_cache

from .issue import View
from .logs import Rule
from .nets import Arch

FEES = (13, 14)
BUDGETS = (64, 512, 4096)
CROSSED = 6
STRENGTH = 128
SELECTED = (1, 3, 1, 2, 1, 1, 0, 1)


class Arm(IntEnum):
    DIRECT = 0
    PRODUCTIVE = 1
    ALWAYS = 2
    PRIOR = 3
    OPTIMAL = 4
    INFORMED_GREEDY = 5
    INFORMED_ONE = 6
    INFORMED_MERGED = 7
    REDRAW = 8

    UPDATE = 10
    ONE = 11
    GREEDY = 12
    BACKOFF_ONE = 13
    BACKOFF_PAIR = 14
    PAIR = 15
    INTERCEPT = 16
    SVD2 = 17
    SVD7 = 18
    SVD9 = 19
    MIX1 = 20
    MIX2 = 21
    MIX8 = 22
    BINARY = 23
    GRID = 24
    SIGNED = 25
    HIGH = 26

    JEPA7 = 30
    JEPA2 = 31
    JEPA9 = 32
    FIXED = 33
    FIXED_SVD = 34
    CATEGORICAL = 35
    RETURNS = 36
    SINGLE = 37
    FIXED_MATCH = 38
    SVD_MATCH = 39
    CAT_MATCH = 40


@dataclass(frozen=True, order=True)
class Model:
    arm: Arm
    source: int | None = None

    def __post_init__(self):
        a = Arm(self.arm)
        object.__setattr__(self, "arm", a)
        if self.source is None:
            object.__setattr__(self, "source", int(a >= 10))
        if self.source not in range(7) or (self.source == 0) != (a < 10):
            raise ValueError("invalid input for this model")

    @property
    def key(self):
        return 10 * int(self.arm) + self.source

    @property
    def base(self):
        """Another view or matched setting may share the exact same fit."""
        a = self.arm
        if a in (Arm.GREEDY, Arm.ONE):
            return Model(Arm.UPDATE, self.source)
        if a >= Arm.FIXED_MATCH and SELECTED[self.arch] == self.setting:
            return Model(Arm(30 + self.arch), self.source)
        return self

    @property
    def starts(self):
        return 3 if self.arm >= 30 else 1

    @property
    def arch(self):
        if self.arm < 30:
            raise ValueError("not a neural estimator")
        if self.arm <= 37:
            return Arch(self.arm - 30)
        return Arch(self.arm - 35)

    @property
    def setting(self):
        return SELECTED[0 if self.arm >= 38 else self.arch]

    @property
    def opt(self):
        steps, rate = divmod(self.setting, 3)
        return (96, 384)[steps], (0.003, 0.01, 0.03)[rate]

    def method(self, view=View.COMPLETE):
        return Method(self, View(view))


@dataclass(frozen=True, order=True)
class Method:
    model: Model
    view: View

    @property
    def key(self):
        return 10 * self.model.key + int(self.view)


def _shared(arm):
    return Model(arm).method(View.SHARED)


PRIMARY = _shared(Arm.JEPA7)
RIVALS = tuple(
    Model(a).method()
    for a in (
        Arm.UPDATE,
        Arm.ONE,
        Arm.SINGLE,
        Arm.MIX8,
        Arm.GRID,
        Arm.SIGNED,
        Arm.PRODUCTIVE,
    )
) + tuple(
    _shared(a)
    for a in (
        Arm.SVD7,
        Arm.FIXED_SVD,
        Arm.SVD_MATCH,
        Arm.FIXED,
        Arm.FIXED_MATCH,
        Arm.CATEGORICAL,
        Arm.CAT_MATCH,
        Arm.RETURNS,
        Arm.PAIR,
        Arm.SINGLE,
        Arm.MIX8,
        Arm.GRID,
    )
)


def _models(n):
    for a in Arm:
        yield Model(a)
        if Arm.MIX1 <= a <= Arm.GRID or a == Arm.HIGH:
            for rule in (Rule.PRODUCTIVE, Rule.HIGHS, Rule.SPARSE, Rule.INTERMEDIATE):
                if a != Arm.HIGH or rule != Rule.PRODUCTIVE:
                    yield Model(a, int(rule))
        if n == 512 and a in (Arm.UPDATE, Arm.MIX8, Arm.JEPA7, Arm.CATEGORICAL):
            yield Model(a, CROSSED)


def views(m, n):
    a = m.arm
    if a == Arm.RETURNS:
        return (View.SHARED,)
    if (
        a < 10
        or a in (Arm.GREEDY, Arm.ONE, Arm.HIGH, Arm.SIGNED)
        or m.source in (2, 3, 4, 5)
    ):
        return (View.COMPLETE,)
    choices = [View.COMPLETE]
    if a != Arm.UPDATE:
        choices.append(View.SHARED)
    elif m.source == Rule.FULL:
        choices.append(View.SIMULTANEOUS)
    if n == 512 and m.source == Rule.FULL:
        if a in (Arm.CATEGORICAL, Arm.JEPA7, Arm.UPDATE, Arm.MIX8):
            choices.append(View.ERASE)
        if Arm.BACKOFF_PAIR <= a <= Arm.SVD9 or (a >= 30 and a != Arm.SINGLE):
            choices.append(View.LOCAL)
    return tuple(sorted(choices))


@lru_cache(maxsize=3)
def methods(n):
    if n not in BUDGETS:
        raise ValueError("unregistered acquisition budget")
    return tuple(m.method(v) for m in _models(n) for v in views(m, n))


@lru_cache(maxsize=3)
def fits(n):
    return tuple(sorted({r.model.base for r in methods(n) if r.model.arm >= 10}))


@lru_cache(maxsize=160)
def versions(m, n):
    """The policy rows to issue from a particular retained fit."""
    return tuple(row for row in methods(n) if row.model.base == m)


def report(out):
    """Emit the fixed public key for the comparison tables."""
    print(
        "method",
        "model",
        "fit",
        "arm",
        "source",
        "view",
        "setting",
        "starts",
        "all_budgets",
        "primary",
        "rival",
        sep="\t",
        file=out,
    )
    for x in methods(512):
        m = x.model
        print(
            x.key,
            m.key,
            m.base.key,
            m.arm.name,
            m.source,
            x.view.name,
            m.setting if m.arm >= 30 else -1,
            m.starts,
            int(x in methods(64)),
            int(x == PRIMARY),
            int(x in RIVALS),
            sep="\t",
            file=out,
        )


if __name__ == "__main__":
    import sys

    report(sys.stdout)
