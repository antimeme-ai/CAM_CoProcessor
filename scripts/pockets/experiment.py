"""Matched training, closed-loop inspection and two predeclared contrasts."""

from dataclasses import dataclass, field

import numpy as np

from . import baselines, learner
from .context import BUDGET, batch, draw
from .data import Exposure, Key, fit_scale, random_catalogues, training_rows
from .metrics import Diagnostics, Representation, contrast, spread
from .replay import (
    Method,
    Survey,
    Trajectory,
    conventional,
    learned,
    predict,
    replay,
    start,
)

SEEDS = (11, 23, 37, 53, 71)
PRIMARY = 8
DISCOVERY = (
    Method.DIRECT,
    Method.DIRECT_REG,
    Method.RAW,
    Method.RAW_REG,
    Method.UNIFORM,
    Method.COVERAGE,
    Method.RIDGE,
    Method.GP_MEAN,
    Method.GP_BONUS,
    Method.GP_EI,
)
FEEDBACK = (Method.STATIC, Method.BLIND_JOINT)
FAILURES = (ArithmeticError, ValueError, np.linalg.LinAlgError)


@dataclass
class Study:
    exposure: Exposure
    keys: tuple[Key, ...]
    seeds: tuple[int, ...]
    batches: int
    training: tuple[tuple[Key, int], ...]
    sizes: tuple[int, ...]
    outcomes: dict[tuple[Method, int, bool, int], Trajectory | None] = field(default_factory=dict)
    diagnostics: dict[tuple[Method, int], Diagnostics | None] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def failures(self):
        return sum(row is None for row in self.outcomes.values())

    def runs(self, method):
        if method.conventional() or method == Method.UNIFORM:
            return (0,)
        return self.seeds

    def cube(self, method, common):
        """One seed × specimen × interaction array. No omission of failed trials."""
        cube = np.full((len(self.runs(method)), len(self.keys), BUDGET), np.nan)
        for i, seed in enumerate(self.runs(method)):
            for j in range(len(self.keys)):
                row = self.outcomes[method, seed, common, j]
                if row is not None:
                    cube[i, j] = row.misses
        return cube

    def comparisons(self):
        groups = [k.compensated for k in self.keys]
        pairs = {}
        for common, methods in ((False, DISCOVERY), (True, FEEDBACK)):
            joint = self.cube(Method.JOINT, common)[:, :, PRIMARY - 1]
            for method in methods:
                baseline = self.cube(method, common)[:, :, PRIMARY - 1]
                pairs[method, common] = contrast(joint, baseline, groups)
        return pairs

    def passed(self):
        if (
            self.exposure != Exposure.FULL
            or self.errors
            or self.failures()
            or self.seeds != SEEDS
            or self.batches != 600
            or self.training != random_catalogues(1)
            or tuple(zip(self.keys, self.sizes, strict=True)) != random_catalogues(2)
        ):
            return False
        expected = {
            (m, seed, common, j)
            for m in Method
            for seed in self.runs(m)
            for common in (False, True)
            for j in range(len(self.keys))
        }
        learned_runs = {(Method(a), seed) for a in learner.Arm for seed in self.seeds}
        return (
            self.outcomes.keys() == expected
            and self.diagnostics.keys() == learned_runs
            and all(d is not None for d in self.diagnostics.values())
            and all(c is not None and c.passed for c in self.comparisons().values())
        )


def _fixed_probe(student, scale, tab, labels):
    """Measure sensitivity at the same four coverage sites for every student."""
    survey = Survey(labels, 4)
    for _ in range(4):
        ids, _ = survey.prefix()
        coverage = baselines.coverage(tab.xyz, tab.distances, ids)
        free = np.ones(len(tab.x), bool)
        free[ids] = False
        survey.purchase(int(np.argmax(np.where(free, coverage, -np.inf))))
    ids, values = survey.prefix()
    scores, p = predict(student, scale, tab, ids, values)
    changed = values.copy()
    changed[-1] += 10.0  # µm
    shifted, _ = predict(student, scale, tab, ids, changed)
    free = np.ones(len(tab.x), bool)
    free[ids] = False
    # Preserve exact score order for the decision. Converting to physical
    # units can merge distinct binary64 values and change apparent ties.
    return Representation(p[free], scores[free], shifted[free], scale.rms)


def evaluate(train, test, exposure, seeds=SEEDS, batches=600) -> Study:
    keys = tuple(s.key for s in test)
    if (
        len(test) < 2
        or len(set(keys)) != len(keys)
        or any(k.systematic for k in keys)
        or set(keys).intersection(s.key for s in train)
        or not seeds
        or len(set(seeds)) != len(seeds)
        or not all(seed > 0 for seed in seeds)
    ):
        raise ValueError("Expected distinct held-out specimens and positive training seeds")

    scale = fit_scale(train, exposure)
    tabs = tuple(scale.public(s) for s in test)
    study = Study(
        exposure,
        keys,
        tuple(seeds),
        batches,
        tuple((s.key, len(s.y)) for s in train),
        tuple(len(s.y) for s in test),
    )

    def record(method, seed, policy):
        for j, (s, tab) in enumerate(zip(test, tabs, strict=True)):
            for common in (False, True):
                result = None
                try:
                    if method == Method.UNIFORM:
                        forced = start(tab) if common else None
                        expected = baselines.uniform_miss(s.y, BUDGET, forced)
                        result = Trajectory(np.array([], dtype=np.intp), expected)
                    elif policy is not None:
                        shuffle = [seed, 4, j, int(common)] if method == Method.PERMUTED else None
                        result = replay(
                            policy,
                            tab,
                            s.y,
                            common=common,
                            frozen=method == Method.STATIC,
                            shuffle=shuffle,
                        )
                except FAILURES as exc:
                    study.errors.append(f"{method.name} {seed} {s.key} {common} {exc}")
                study.outcomes[method, seed, common, j] = result

    record(Method.UNIFORM, 0, None)
    model = None
    try:
        model = baselines.fit(*training_rows(train, scale), scale.length)
    except FAILURES as exc:
        study.errors.append(f"Ridge fit failed. {exc}")
    for method in Method:
        if method.conventional():
            available = method == Method.COVERAGE or model is not None
            record(method, 0, conventional(method, model) if available else None)

    for seed in seeds:
        examples = batch(train, scale, draw(train, seed, batches))
        for arm in learner.Arm:
            method = Method(arm)
            policy = diagnostic = None
            try:
                student = learner.fit(arm, seed, *examples)
                policy = learned(student, scale)
                diagnostic = spread(
                    [
                        _fixed_probe(student, scale, tab, s.y)
                        for tab, s in zip(tabs, test, strict=True)
                    ]
                )
            except FAILURES as exc:
                study.errors.append(f"{method.name} {seed} fit or diagnostic failed. {exc}")
            study.diagnostics[method, seed] = diagnostic
            record(method, seed, policy)
            if method == Method.JOINT:
                record(Method.STATIC, seed, policy)
                record(Method.PERMUTED, seed, policy)
    return study
