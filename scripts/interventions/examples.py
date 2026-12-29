"""Read and check one retained intervention run before selecting viewer examples."""

import csv
from dataclasses import dataclass, fields
from pathlib import Path

import numpy as np

from .driver import LIVE, MODELS, SEEDS, check_pass, compare_public, mse
from .learner import Arm, Diagnostics, load, quantize
from .metrics import Assessment, assess, shortlist
from .report import _gate, _uniform_total
from .streams import read


@dataclass(frozen=True, slots=True)
class Case:
    key: tuple[int, int, int]
    reasons: int
    info: np.ndarray
    outcomes: np.ndarray
    stop: tuple[int, int]
    assessment: Assessment
    scores: np.ndarray  # Direct, Raw, Joint at seed 11, in representative order


@dataclass(frozen=True, slots=True)
class Collection:
    cases: tuple[Case, ...]
    counts: tuple[int, int, int]
    promote: bool


_FIXED = ((1146, 0, 255), (1164, 0, 255), (941, 1, 17), (942, 1, 17), (1461, 3, 1))
_DISPLAY = tuple(MODELS.index((arm, 11)) for arm in (Arm.DIRECT, Arm.RAW, Arm.JOINT))
_DIAGNOSTICS = ("method", "name", "seed", "failed", *(f.name for f in fields(Diagnostics)),
                "primary_mse", "extra_mse")
_GATE = ("complete", "primary_trials", "strict_against_all", "common_seeds", "common_families",
         "failed_models", "replay_errors", "promote")


def _table(path, header):
    try:
        with path.open(newline="", encoding="utf-8") as source:
            rows = csv.reader(source, delimiter="\t", strict=True)
            if tuple(next(rows, ())) != header:
                raise ValueError(f"Unexpected columns in {path.name}")
            data = list(rows)
    except csv.Error as exc:
        raise ValueError(f"Invalid rows in {path.name}") from exc
    if any(len(row) != len(header) for row in data):
        raise ValueError(f"Incomplete row in {path.name}")
    return data


def _diagnostics(path):
    errors = {}
    for method, name, seed, failed, steps, *values in _table(path, _DIAGNOSTICS):
        arm = Arm(int(method))
        key = (arm, int(seed))
        if key not in MODELS or key in errors or name != arm.name:
            raise ValueError("Unknown or duplicate diagnostic identity")
        if failed != "0" or steps != "2400":
            raise ValueError(f"Incomplete fit for {key}")
        # Bottleneck, target and auxiliary error, shuffle rates, held errors.
        required = ([True] * 2 + [arm not in (Arm.DIRECT, Arm.RANKING)] * 3
                    + [arm == Arm.SHUFFLED] * 2 + [arm != Arm.RANKING] * 2)
        for text, present in zip(values, required, strict=True):
            if bool(text) != present or (present and not 0 <= float(text) < np.inf):
                raise ValueError(f"Invalid diagnostic for {key}")
        errors[key] = tuple(values[-2:])
    if len(errors) != len(MODELS):
        raise ValueError("Missing model diagnostics")
    return errors


def _array(path, shape, dtype):
    try:
        a = np.load(path, allow_pickle=False, mmap_mode="r")
    except EOFError as exc:
        raise ValueError(f"Truncated {path.name}") from exc
    if isinstance(a, np.lib.npyio.NpzFile):
        a.close()
        raise TypeError(f"Expected a single array in {path.name}")
    if a.shape != shape or a.dtype != dtype or a.offset + a.nbytes != path.stat().st_size:
        raise ValueError(f"Unexpected layout in {path.name}")
    return a


def _scores(directory, public, labels, proposals, errors):
    primary = public.keys[:, 1] < 3
    result = []
    for model in _DISPLAY:
        arm, seed = MODELS[model]
        number = 100 * int(arm) + seed
        saved = _array(directory / "arrays" / f"{number}.npy", (len(public.u),), np.float64)
        try:
            student = load(directory / "models" / f"{number}.bin")
            scores = student.score_catalogue(public.x, public.u, public.offsets)
            # Even adjacent binary64 scores can straddle a half-key boundary.
            if not np.array_equal(quantize(saved), quantize(scores)):
                raise ValueError(f"Comparison keys changed for student {number}")
        except FloatingPointError as exc:
            raise ValueError(f"Invalid scores for student {number}") from exc
        if not np.array_equal(saved, scores):
            raise ValueError(f"Raw scores changed for student {number}")
        for i, (a, b) in enumerate(zip(public.offsets, public.offsets[1:])):
            expected = shortlist(public.info[a:b, 0], saved[a:b])
            if not np.array_equal(expected, proposals[model, i]):
                raise ValueError(f"Changed proposal for student {number} at {public.keys[i]}")
        # The driver records these two trial-weighted errors at ten significant digits.
        measured = mse(public, labels, saved, (primary, ~primary))
        if tuple(f"{value:.10g}" for value in measured) != errors[arm, seed]:
            raise ValueError(f"Held MSE disagrees with diagnostics for student {number}")
        result.append(saved)
    return result


def _state(public, audit, proposals, i):
    a, b = public.offsets[i:i + 2]
    info, rows = public.info[a:b], audit.outcomes[a:b]
    work, optional, _, dual, cert, _, _ = map(int, audit.meta[i])
    stop = work, optional
    result = assess(int(public.keys[i, 2]).bit_count(), int(public.x[i, 4] * 2),
                    info, dual, cert, stop, rows[:, :8], proposals[:, i])
    return info, rows, stop, result


def _check_gate(path, public, declarations):
    # The stream reader checks the complete test catalogue. Diagnostics and the
    # native comparisons must already have ruled out failures and replay errors.
    primary = public.keys[:, 1] < 3
    family = (public.keys[:, 0] - 1) // 180 + 1
    totals = np.array([declarations[primary & (family == f)].sum(axis=0) for f in range(6, 10)])
    uniform = _uniform_total(declarations[primary, -1], np.diff(public.offsets)[primary])
    decision = _gate(True, totals, np.zeros((len(Arm), len(SEEDS)), bool), 0, uniform)
    expected = (1, public.sizes[primary].sum(), decision.strict_against_all, decision.common_seeds,
                decision.common_families, 0, 0, decision.promote)
    if _table(path, _GATE) != [[str(int(v)) for v in expected]]:
        raise ValueError("Recorded decision gate disagrees with this run")
    return decision.promote


def _pick(keys, declarations):
    # Preserve the fixed list order, then add first matches in predicate order.
    lookup = {tuple(key): i for i, key in enumerate(keys.tolist())}
    try:
        selected = {lookup[key]: 1 for key in _FIXED}
    except KeyError as exc:
        raise ValueError(f"Missing fixed state {exc}") from exc
    primary = keys[:, 1] < 3
    joint, explicit, direct = declarations[:, [8 + LIVE, 5, 8 + _DISPLAY[0]]].T
    counts = []
    for bit, condition in ((2, joint < explicit), (4, joint > direct), (8, joint < direct)):
        matches = np.flatnonzero(primary & condition)
        counts.append(len(matches))
        if len(matches):
            i = int(matches[0])
            selected[i] = selected.get(i, 0) | bit
    return selected, tuple(counts)


def select(directory: Path) -> Collection:
    """Validate a retained test run and return only the selected states."""
    arrays, tables = directory / "arrays", directory / "tables"
    errors = _diagnostics(tables / "diagnostics.tsv")
    public = read(arrays / "offer.bin", 2, 3)
    again, audit = read(arrays / "audit.bin", 3, 3)
    compare_public(public, again)
    del again
    play = read(arrays / "play.bin", 4, 3)
    full = read(arrays / "full.bin", 5, 3)
    shape = (len(MODELS), len(public.keys), 4)
    proposals = _array(arrays / "proposals.npy", shape, np.uint32)
    if (proposals[:, :, 0] == 0).any():
        raise ValueError("Missing proposal or Progress fallback in retained run")
    scores = _scores(directory, public, audit.outcomes[:, 0], proposals, errors)
    declarations = np.empty((len(public.keys), 8 + len(MODELS) + 2))
    for i, key in enumerate(public.keys):
        info, rows, stop, result = _state(public, audit, proposals, i)
        check_pass(play[i], key, info, rows, stop, result, 8 + LIVE)
        check_pass(full[i], key, info, rows, stop, result, None)
        declarations[i] = result.values[1, :, 0]
    promote = _check_gate(tables / "gate.tsv", public, declarations)
    selected, counts = _pick(public.keys, declarations)

    # Revisit a handful of assessments instead of retaining all 15,840.
    cases = []
    for i, reasons in selected.items():
        key = tuple(map(int, public.keys[i]))
        info, rows, stop, result = _state(public, audit, proposals, i)
        a, b = public.offsets[i:i + 2]
        shown = np.stack([vector[a:b] for vector in scores])
        cases.append(Case(key, reasons, info.copy(), rows.copy(), stop, result, shown))
    return Collection(tuple(cases), counts, promote)
