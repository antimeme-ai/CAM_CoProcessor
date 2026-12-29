"""Human-readable results. Keep failures in the original comparison grids."""

from pathlib import Path

import numpy as np

from .context import BUDGET
from .experiment import PRIMARY, Study
from .metrics import Diagnostics
from .replay import Method

_BUDGETS = [f"k{k:02d}" for k in range(1, BUDGET + 1)]


def _fmt(value):
    if isinstance(value, (float, np.floating)):
        return f"{value:.8f}" if np.isfinite(value) else "NA"
    return str(value)


def _values(xs):
    return " ".join(_fmt(x) for x in xs)


def render(study: Study) -> str:
    lines = [
        f"{study.exposure.name}   {len(study.outcomes)} trials   {study.failures()} failed",
        "Mean miss (µm)               1         4         8        16  shared 8",
    ]
    for m in Method:
        free = study.cube(m, False).mean(axis=0).mean(axis=0)
        shared = study.cube(m, True).mean(axis=0).mean(axis=0)
        selected = (*free[[0, 3, 7, 15]], shared[7])
        line = "".join(f"{n:10.4f}" if np.isfinite(n) else f"{'NA':>10}" for n in selected)
        lines.append(f"{m.name:<20}{line}")
    return "\n".join(lines)


def _summary(study):
    for method in Method:
        for common in (False, True):
            cube = study.cube(method, common)
            parts = cube.mean(axis=0)
            strata = [np.array([k.compensated == c for k in study.keys]) for c in (0, 1)]
            groups = [parts[mask, PRIMARY - 1].mean() if mask.any() else np.nan for mask in strata]
            yield (
                study.exposure.name,
                method.name,
                int(common),
                cube.shape[0] * cube.shape[1],
                int(np.isnan(cube).any(axis=2).sum()),
                *groups,
                *parts.mean(axis=0),
            )


def _trials(study):
    for (m, seed, common, j), row in sorted(study.outcomes.items()):
        key = study.keys[j]
        prefix = (
            study.exposure.name,
            m.name,
            seed,
            int(common),
            key.family,
            key.compensated,
            key.sample,
        )
        if row is None:
            yield (*prefix, "FAILED", "-", *(["NA"] * BUDGET))
        else:
            ids = _values(row.ids) if len(row.ids) else "-"
            yield (*prefix, "OK", ids, *row.misses)


def _diagnostics(study):
    for (m, seed), record in sorted(study.diagnostics.items()):
        yield (
            study.exposure.name,
            m.name,
            seed,
            len(study.keys),
            *(record if record is not None else ["NA"] * len(Diagnostics._fields)),
        )


def _contrasts(study):
    for (method, common), c in study.comparisons().items():
        prefix = study.exposure.name, method.name, int(common)
        if c is None:
            yield (*prefix, "FAILED", *(["NA"] * 9))
        else:
            yield (
                *prefix,
                "PASS" if c.passed else "NO",
                c.mean,
                *c.strata,
                c.wins,
                c.ties,
                c.losses,
                _values(c.specimens),
                _values(c.seeds),
                _values(c.leave_one_out),
            )


def write(studies, directory: Path):
    tables = [
        (
            "summary",
            ("exposure", "rule", "common", "trials", "failed", "without08", "with08", *_BUDGETS),
            _summary,
        ),
        (
            "trials",
            (
                "exposure",
                "rule",
                "seed",
                "common",
                "family",
                "compensated",
                "sample",
                "status",
                "sites",
                *_BUDGETS,
            ),
            _trials,
        ),
        (
            "diagnostics",
            ("exposure", "rule", "seed", "catalogues", *Diagnostics._fields),
            _diagnostics,
        ),
        (
            "contrasts",
            (
                "exposure",
                "reference",
                "common",
                "consistent",
                "mean",
                "without",
                "with",
                "wins",
                "ties",
                "losses",
                "by_specimen",
                "by_seed",
                "delete_one",
            ),
            _contrasts,
        ),
    ]
    directory.mkdir(exist_ok=True, parents=True)
    for name, header, rows in tables:
        with (directory / (name + ".tsv")).open("w", encoding="utf-8", newline="\n") as out:
            print(*header, sep="\t", file=out)
            for study in studies:
                for row in rows(study):
                    print(*map(_fmt, row), sep="\t", file=out)
