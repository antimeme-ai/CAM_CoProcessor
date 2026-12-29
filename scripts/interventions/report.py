"""Aggregate completed replay audits. No ranking or fitting happens here."""

import csv
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple

import numpy as np

from .metrics import WIDTHS


_SEEDS = (11, 23, 37, 53, 71)
_NAMES = ("Constant", "Progress", "Separation", "Connected", "Cut and probe",
          "Progress and information", "Dual", "Certificate", "Full", "Uniform",
          "Direct", "Ranking", "Joint", "Raw", "Frozen", "Blind", "Shuffled")
_SUBSETS = ("Varying labels", "Any declaration", "No declaration", "Singleton",
            "Multiple bodies", "Possible split")
# Ordered masks for the complete test. Within a response the radii occupy
# bits four positions apart until a ring reading separates them.
_MASKS = ((255,), (17, 34, 68, 136), (17, 34, 204), (1, 2, 4, 8, 16, 32, 64, 128),
          (1, 2, 12, 16, 32, 192))


def _means(a):
    """Collapse each learned arm's five seeds, preserving the method IDs."""
    learned = a[8:43].reshape(7, 5, *a.shape[1:]).mean(axis=1)
    return np.concatenate((a[:8], a[43:], learned))


class _Decision(NamedTuple):
    strict_against_all: bool
    common_seeds: int
    common_families: int
    promote: bool


def _gate(complete, by_family, failed, replay_errors, uniform_total=None):
    """All comparisons use width-two primary declarations with common denominators."""
    totals = by_family.sum(axis=0)
    # Multiply every comparator by five rather than round seed averages.
    learned = totals[8:43].reshape(7, 5)
    joint = learned[2].sum()
    uniform = totals[44] if uniform_total is None else uniform_total
    strict = (np.all(joint > 5 * totals[:8])
              and np.all(joint > np.delete(learned.sum(axis=1), 2))
              and Fraction(float(joint)) > 5 * uniform)
    seeds = np.count_nonzero((learned[2] > learned[0]) & (learned[2] > learned[3]))
    arms = by_family[:, 8:43].reshape(-1, 7, 5).sum(axis=2)
    families = np.count_nonzero((arms[:, 2] > arms[:, 0]) & (arms[:, 2] > arms[:, 3]))
    promote = (complete and strict and seeds >= 4 and families >= 3
               and not failed.any() and replay_errors == 0)
    return _Decision(bool(strict), int(seeds), int(families), bool(promote))


def _uniform_total(expected, sizes):
    # At width two the exact denominator is bounded by C(11185,2). Recover
    # the integer subset sums before comparing a strict margin with Joint.
    sums = {}
    for value, size in zip(expected, sizes):
        m = int(size)
        denominator = max(1, m * (m - 1) // 2)
        numerator = round(float(value) * denominator)
        if numerator / denominator != value:
            raise ValueError("Uniform declaration count disagrees with catalogue size")
        sums[denominator] = sums.get(denominator, 0) + numerator
    return sum(Fraction(total, d) for d, total in sums.items())


def _check(keys, values, facts, failed, replay_errors):
    s = len(keys)
    if not s or keys.shape != (s, 3) or keys.dtype.kind not in "iu":
        raise ValueError("Expected integer observer keys")
    if (values.shape != (s, 3, 45, 10) or not np.isfinite(values).all()
            or np.any(values < 0)):
        raise ValueError("Expected finite nonnegative assessment fields")
    if facts.shape != (s, 7) or facts.dtype.kind not in "iu" or np.any(facts < 0):
        raise ValueError("Expected seven nonnegative counts per observer")
    if failed.shape != (7, 5) or failed.dtype.kind != "b" or replay_errors < 0:
        raise ValueError("Invalid failure flags or replay error count")
    g, h, mask = keys.T
    if (np.any((g < 1) | (g > 1620)) or np.any(h > 4) or np.any(h < 0)
            or np.any((mask < 1) | (mask > 255))):
        raise ValueError("Invalid goal, history or mask")
    if len(np.unique(keys, axis=0)) != s:
        raise ValueError("Repeated observer")
    expected = [(i, m) for i, group in enumerate(_MASKS) for m in group]
    # Within this domain, uniqueness and the exact population imply complete coverage.
    return (s == 720 * len(expected) and g.min() == 901
            and np.isin(256 * h.astype(np.int64) + mask,
                        [256 * i + m for i, m in expected]).all())


def _rates(count, *totals):
    return [v / count if count else None for v in totals]


def _totals(values, n, rows, width):
    """Physical fields already count each body. Coverage is per observer."""
    draws = values[rows, width]
    return np.column_stack((draws[:, :, :6].sum(axis=0),
                            (draws[:, :, 8] * n[rows, None]).sum(axis=0)))


def _effort(values, n, facts, rows, width):
    # Raw admissible openings, representatives and branch forecasts are shared.
    # Expanded openings, their branches and legal second requests depend on rank.
    work = np.zeros((len(rows), 45, 7))
    work[:, :, :3] = facts[rows][:, None, [1, 0, 6]]
    work[:, :, 3:6] = values[rows, width][:, :, [9, 6, 7]]
    work[:, 6:8, 6] = facts[rows, 2:4]
    return _means(work.sum(axis=0)), _means((work * n[rows, None, None]).sum(axis=0))


def _details(rows, totals, trials, failed):
    """Seed zero denotes a mean or an explicit rule."""
    best = totals[43, 0]
    for i, mean in enumerate(_means(totals)):
        group = [(0, mean, 0)]
        if i >= 10:
            arm = i - 10
            group = [(0, mean, failed[arm].sum())]
            group.extend(zip(_SEEDS, totals[8 + 5 * arm:13 + 5 * arm], failed[arm]))
        for seed, (d, p, w, steps, optional, probes, hit), failures in group:
            yield (seed, i + 1, _NAMES[i], len(rows), trials, best, d,
                   *_rates(trials, best - d, hit), p, w, steps, probes, optional, int(failures))


def _save(directory, filename, header, rows):
    with (directory / filename).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(header.split())
        for row in rows:
            writer.writerow(format(v, ".12g") if isinstance(v, (float, np.floating)) else v
                            for v in row)


def write(directory: Path, keys: np.ndarray, values: np.ndarray, facts: np.ndarray,
          failed: np.ndarray, replay_errors: int) -> bool:
    """Write six TSVs for strata 0 (histories 0–2) and 1 (3–4). Return promotion.

    In the breakdown, family 0 and history −1 select the entire stratum along
    that axis. Totals for learned methods are means over seeds unless specified.
    An empty conditional group has zero counts and blank rates.
    """
    complete = _check(keys, values, facts, failed, replay_errors)
    goal, history, mask = keys.astype(np.int64, copy=False).T
    family = (goal - 1) // 180 + 1
    live = (mask[:, None] >> np.arange(8)) & 1
    n = live.sum(axis=1)
    # Dwell depths on the witness for each response, repeated for the wide radius.
    depths = np.array([[0] * 4, [5, 4, 3, 2], [7, 6, 4, 4]])[[0, 1, 2, 1, 2]]
    area = 5 * live[:, :4] + 13 * live[:, 4:]
    calibration = (area * depths[history]).sum(axis=1)
    if (np.any(values[:, :, 43, 0] > n[:, None])
            or np.any(values[..., 0] > values[:, :, 43, 0, None])):
        raise ValueError("Declarations exceed the trial or exhaustive limit")
    possible = values[:, 1, 43, 0] > 0
    selections = (facts[:, 5] > 1, possible, ~possible, n == 1, n > 1, facts[:, 4] > 0)
    order = np.lexsort((mask, history, goal))
    primary = order[history[order] < 3]
    control = order[history[order] >= 3]
    summary, effort, subsets, breakdown, room = [], [], [], [], []
    primary_families = []
    for stratum, rows in enumerate((primary, control)):
        trials = n[rows].sum()
        paid = n[rows][history[rows] > 0].sum()
        rings = n[rows][history[rows] >= 3].sum()
        prior = calibration[rows].sum()
        for j, width in enumerate(WIDTHS):
            totals = _means(_totals(values, n, rows, j))
            best = totals[8, 0]
            spent, weighted = _effort(values, n, facts, rows, j)
            for i, (d, p, w, steps, optional, probes, hit) in enumerate(totals):
                key = (stratum, width, i + 1, _NAMES[i], len(rows), trials)
                summary.append((*key, best, d, *_rates(trials, d, best - d, hit, p, w, 0,
                                                       steps, steps - probes, probes, optional),
                                paid, rings, prior, *_rates(trials, optional - prior), trials))
                effort.append((*key, *spent[i], *_rates(trials, *weighted[i])))
            for index, condition in enumerate(selections):
                group = rows[condition[rows]]
                size = n[group].sum()
                summed = _means(_totals(values, n, group, j))
                optimum = summed[8, 0]
                for i, (d, p, w, steps, optional, probes, hit) in enumerate(summed):
                    subsets.append((stratum, width, index + 1, _SUBSETS[index], i + 1, _NAMES[i],
                                    len(group), size, optimum, d,
                                    *_rates(size, d, optimum - d, hit, p, w, steps, probes, optional)))

        for f in (0, *np.unique(family[rows])):
            members = rows[family[rows] == f] if f else rows
            for h in (-1, *np.unique(history[members])):
                group = members[history[members] == h] if h >= 0 else members
                totals = _totals(values, n, group, 1)
                breakdown.extend((stratum, f, h, *detail)
                                 for detail in _details(group, totals, n[group].sum(), failed))
                if h == -1 and f and stratum == 0:
                    primary_families.append(totals[:, 0])
            for i in (4, 5):
                best = values[members, 1, 43, 0]
                reached = values[members, 1, i, 0]
                misses = members[best > reached]
                example = (None,) * 5
                if len(misses):
                    a = misses[0]
                    example = (*keys[a], values[a, 1, 43, 0], values[a, 1, i, 0])
                room.append((stratum, f, i + 1, _NAMES[i], len(members), n[members].sum(),
                             best.sum(), reached.sum(), (best - reached).sum(), len(misses), *example))

    decision = _gate(complete, np.array(primary_families).reshape(-1, 45), failed, replay_errors,
                     _uniform_total(values[primary, 1, 44, 0], facts[primary, 0]))
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    common = "stratum width method name states trials "
    _save(directory, "summary.tsv", common +
          "best_total declared_total accepted loss coverage physical W_mean V_mean steps_mean "
          "cuts_mean probes_mean optional_mean cal_cuts_total cal_probes_total "
          "cal_optional_total later_optional_mean surveys_total", summary)
    fields = ("raw_admitted", "representatives", "opening_branches", "expanded", "branches",
              "second_requests", "extra_scans")
    _save(directory, "effort.tsv", common + " ".join(
          field + suffix for suffix in ("_total", "_mean") for field in fields), effort)
    _save(directory, "subsets.tsv",
          "stratum width subset selection method name states trials best_total declared_total "
          "accepted loss coverage physical W_mean steps_mean probes_mean optional_mean", subsets)
    _save(directory, "breakdown.tsv",
          "stratum family history seed method name states trials best_total declared_total "
          "loss coverage physical_total W_total steps_total probes_total optional_total failed_models",
          breakdown)
    _save(directory, "headroom.tsv",
          "stratum family method name states trials best_total declared_total gap_total miss_states "
          "first_goal first_history first_mask first_best first_declared", room)
    _save(directory, "gate.tsv",
          "complete primary_trials strict_against_all common_seeds common_families "
          "failed_models replay_errors promote",
          [(int(complete), n[primary].sum(), int(decision.strict_against_all),
            decision.common_seeds, decision.common_families, failed.sum(), replay_errors,
            int(decision.promote))])
    return decision.promote
