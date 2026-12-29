"""Purchase measurements from one specimen. The evaluator owns its labels."""

from enum import IntEnum
from typing import NamedTuple

import numpy as np

from . import baselines
from .context import BUDGET, context
from .data import Public, Scale
from .learner import Arm, Student


class Method(IntEnum):
    DIRECT = Arm.DIRECT
    DIRECT_REG = Arm.DIRECT_REG
    RAW = Arm.RAW
    RAW_REG = Arm.RAW_REG
    JOINT = Arm.JOINT
    BLIND_DIRECT = Arm.BLIND_DIRECT
    BLIND_JOINT = Arm.BLIND_JOINT
    SHUFFLED = Arm.SHUFFLED  # Permuted training patch.
    UNIFORM = 9  # Exact evaluator expectation.
    COVERAGE = 10
    RIDGE = 11
    GP_MEAN = 12
    GP_BONUS = 13
    GP_EI = 14
    STATIC = 15  # Joint's empty-context ordering.
    PERMUTED = 16  # Joint's scores randomly reassigned at each step.

    def conventional(self) -> bool:
        return self in (self.COVERAGE, self.RIDGE, self.GP_MEAN, self.GP_BONUS, self.GP_EI)


class Trajectory(NamedTuple):
    ids: np.ndarray
    misses: np.ndarray


def _integer(k):
    return isinstance(k, (int, np.integer)) and not isinstance(k, bool)


class Survey:
    def __init__(self, y, budget: int):
        measurements = np.array(y, dtype=float, copy=True)
        if (
            measurements.ndim != 1
            or not np.isfinite(measurements).all()
            or not _integer(budget)
            or not 1 <= budget <= min(BUDGET, len(measurements))
        ):
            raise ValueError("Invalid catalogue or budget")
        self._y = measurements
        self._budget = budget
        self._ids = []
        self._values = []

    def purchase(self, site: int) -> float:
        if (
            not _integer(site)
            or not 0 <= site < len(self._y)
            or len(self._ids) >= self._budget
            or site in self._ids
        ):
            raise ValueError("Invalid, duplicate or unbudgeted site")
        self._ids.append(int(site))
        self._values.append(float(self._y[site]))
        return self._values[-1]

    def result(self):
        if len(self._ids) != self._budget:
            raise ValueError("Incomplete trajectory")
        ids, _ = self.prefix()
        return Trajectory(ids, miss(self._y, ids))

    def prefix(self):
        # Never pass a slice over the other locations' readings to a policy.
        ids = np.array(self._ids, dtype=np.intp)
        values = np.array(self._values, dtype=float)
        ids.flags.writeable = values.flags.writeable = False
        return ids, values


def miss(y, ids):
    magnitudes = np.abs(np.asarray(y, dtype=float))
    return magnitudes.max() - np.maximum.accumulate(magnitudes[ids])


def start(tab: Public):
    return int(np.argmax(baselines.coverage(tab.xyz, tab.distances, [])))


def select(scores, paid, shuffle=None):
    """Rank raw scores. Any exact tie goes to the first eligible numeric site."""
    scores = np.asarray(scores, dtype=float)
    if scores.ndim != 1 or not np.isfinite(scores).all():
        raise ValueError("Expected finite scores")
    free = np.ones(len(scores), dtype=bool)
    free[paid] = False
    ids = np.flatnonzero(free)
    offered = scores[ids]
    if shuffle is not None:
        offered = shuffle.permutation(offered)
    return int(ids[offered.argmax()])


def replay(policy, tab, y, budget=BUDGET, *, common=False, frozen=False, shuffle=None):
    """Execute one trial, including a forced, charged opening if requested."""
    survey = Survey(y, budget)
    if len(y) != len(tab.x):
        raise ValueError("Expected one label for each position")
    rng = None if shuffle is None else np.random.default_rng(shuffle)
    opening = None
    for i in range(budget):
        ids, values = survey.prefix()
        if opening is None:
            scores = np.asarray(policy(tab, ids, values), dtype=float)
            if scores.shape != (len(y),) or not np.isfinite(scores).all():
                raise ValueError("Expected one finite score per offered position")
            if frozen:
                opening = scores.copy()
        else:
            scores = opening
        site = start(tab) if common and i == 0 else select(scores, ids, rng)
        survey.purchase(site)
    return survey.result()


def conventional(rule: Method, model: baselines.ResidualModel):
    if not rule.conventional():
        raise ValueError("Expected a conventional scoring rule")

    def rank(tab, ids, values):
        if rule == Method.COVERAGE:
            return baselines.coverage(tab.xyz, tab.distances, ids)
        if rule == Method.RIDGE:
            return np.abs(model.mean(tab.x))
        # Fix the order of the linear system independently of the order
        # of purchases. A symmetric tie can otherwise flip from roundoff.
        order = np.argsort(ids)
        signed, spread = model.posterior(
            tab.x, tab.distances, np.asarray(ids)[order], np.asarray(values)[order]
        )
        if rule == Method.GP_MEAN:
            return np.abs(signed)
        if rule == Method.GP_BONUS:
            return np.abs(signed) + spread
        return baselines.improvement(signed, spread, np.abs(values).max(initial=0.0))

    return rank


def predict(student: Student, scale: Scale, tab, ids, values):
    # Blind students receive the geometry of the paid locations only.
    inputs = context(tab, ids, np.zeros(len(ids)) if student.blind else values, scale)
    return student.predict(inputs, tab.x)


def learned(student: Student, scale: Scale):
    def rank(tab, ids, values):
        scores, _ = predict(student, scale, tab, ids, values)
        return scores

    return rank
