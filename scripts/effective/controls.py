"""Solve physical controls independently, including edits that admit new cuts."""

from dataclasses import dataclass

import numpy as np

from scripts.advance.data import CHARGE, prices, require, same
from scripts.advance.footprints import END, HIT
from scripts.workbench.protocol import CODES, Experiment, Forecast, pair, run

from .census import EMPTY, write
from .drawings import effective

# A3921 followed by an edited B4517. Each tuple lists changes from the raw baseline.
CASES = (
    ((170, 2),),
    (),
    ((120, 3), (170, 2)),
    ((120, 3),),
    ((123, 2),),
    ((116, 1),),
    ((140, 1),),
    ((116, 1), (140, 1)),
    ((55, 1),),
    ((81, 1),),
    ((55, 1), (81, 1)),
    ((88, 5), (95, 6)),
    ((88, 6), (95, 5)),
    ((0, 1), (200, 4)),
    ((0, 4), (200, 1)),
)


@dataclass
class Control:
    case: int
    raw: Forecast
    reduced: Forecast
    best: int
    scores: np.ndarray
    openings: tuple
    dwells: int
    paths: int
    same_trials: bool
    engaged: int
    counts: np.ndarray
    earned: tuple


def _caps(grid):
    return np.where(HIT, grid[:, 1], 17).min(axis=2)


def _experiment(changes, exe):
    request = pair(3921, 4517, *changes)
    request = request[:4] + b"\x04" + request[5:]
    return Experiment.read(request, run(request, exe))


def examine(study, exe):
    jobs = {i: _experiment(changes, exe) for i, changes in enumerate(CASES, 1)}
    base = jobs[2]
    grid = np.frombuffer(base.b, np.uint8).reshape(225, 2)
    same(grid, study.goals.bands([4517])[0], "B original")
    base_caps = _caps(grid)
    original = bytes(effective(grid))
    current = study.goals.bands([3921])[0].tobytes()
    a = study.first
    same(a.ids[0], 3921, "A control")
    r = a.openings(0)
    codes = np.unique(a.starts[a.starts[:, 0] == 3921, 1])
    require(len(codes) == len(r), "A opening classes")
    out = {}
    for i, job in jobs.items():
        edited = grid.copy()
        changes = CASES[i - 1]
        for j, v in changes:
            edited[j, 1] = v
        same(job.a, current, "physical A")
        same(job.b, edited.tobytes(), "physical drawing")
        same(job.original, bytes(grid[:, 1]), "original drawing")
        same(job.limits, bytes(effective(edited)), "edited limits")
        same(job.original_limits, original, "original limits")
        changed = _caps(edited) != base_caps
        same(not changed.any(), job.limits == job.original_limits, "cap equivalence")
        for code in CODES[:-1]:
            require(job.before[code] == base.before[code], "a pinned tree used B")
        if not changed.any():
            require(
                job.after == base.after
                and job.before == base.before
                and job.reduced == base.reduced,
                "equivalent drawings diverged",
            )
        d = np.array(
            [sum(t.declared for t in s.trials.values()) for s in job.after.values()]
        )
        k, h = prices(d[None, :])
        # Each A opening can adapt every subsequent choice to the actual B.
        scores = np.where(r >= 0, r + k[0] - CHARGE @ h[0], -1000).max(axis=1)
        best = int(scores.max())
        require(best == job.total(8), "joint optimum")
        use = 0
        if i in (12, 13):
            for code in (0, 1):
                for body in range(1, 9):
                    trial = job.joined(code, body)[1]
                    use += int(
                        bool(trial.steps)
                        and all(trial.steps[-1].surface[j] > 0 for j, _ in changes)
                    )
        out[i] = Control(
            i,
            job.forecast,
            job.reduced,
            best,
            scores,
            tuple(codes[scores == best]),
            int(changed[END[:, 0] == END[:, 1]].sum()),
            int(changed.sum()),
            job.after == base.after,
            use,
            d,
            tuple(job.total(k) for k in CODES),
        )
    return out


def save(output, rows):
    data = []
    openings = []
    for j, c in rows.items():
        slots = [y for edit in CASES[j - 1] for y in edit]
        slots.extend(EMPTY[len(slots) :])
        data.append(
            [
                j,
                *slots,
                c.dwells,
                c.paths,
                c.same_trials,
                c.engaged,
                c.raw.student,
                c.raw.hybrid,
                c.reduced.student,
                c.reduced.hybrid,
                *c.earned,
                *c.counts,
            ]
        )
        openings.extend((j, start) for start in c.openings)
    cols = "case i v j w dwells paths same_trials both_marked joint geometry reduced_joint reduced_geometry"
    write(
        output / "controls.tsv",
        cols
        + " "
        + " ".join(f"k{k}" for k in CODES)
        + " "
        + " ".join(f"d{j}" for j in range(21)),
        np.array(data, np.int64),
    )
    write(output / "openings.tsv", "case optimal_opening", np.array(openings, np.int64))
    tests = [(1, 2), (3, 4), (2, 5), (2, 8), (2, 11), (12, 13), (14, 15)]
    write(
        output / "shared.tsv",
        "left right separate shared_opening",
        np.array(
            [
                (
                    x,
                    y,
                    rows[x].best + rows[y].best,
                    (rows[x].scores + rows[y].scores).max(),
                )
                for x, y in tests
            ],
            np.int64,
        ),
    )
