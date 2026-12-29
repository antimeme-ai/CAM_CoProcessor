"""Make a portable decision viewer from one retained intervention test run."""

from __future__ import annotations

import os
import subprocess
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .driver import MODELS
from .learner import Arm
from .metrics import WIDTHS

_TEMPLATE = Path(__file__).with_suffix(".html")
_DIGITS = "0123456789abcdefg"
# The presentation order differs from both the model and assessment orders.
_COLUMNS = (
    1, 4, 5,
    *(8 + MODELS.index((arm, 11)) for arm in (Arm.DIRECT, Arm.RAW, Arm.JOINT)),
    8 + len(MODELS),
)


@dataclass(frozen=True)
class Frame:
    mask: int
    current: np.ndarray
    low: np.ndarray
    high: np.ndarray
    totals: tuple[int, ...]


def frames(lower, surfaces, bits, masks):
    """Project verified surfaces onto their observation groups.

    Sum a body's material before taking ranges. Summing a site's minimum over
    the grid would sometimes describe a surface no body can have made.
    """
    diff = surfaces.astype(np.int32) - lower.astype(np.int32)
    work = np.maximum(-diff, 0).sum(axis=1)
    optional = np.maximum(diff, 0).sum(axis=1)
    result = []
    for row, m in enumerate(masks):
        live = np.bitwise_and(bits, m) != 0
        w, o, z = work[live], optional[live], surfaces[live]
        totals = (work[row], optional[row], w.min(), w.max(), o.min(), o.max())
        result.append(Frame(int(m), surfaces[row], z.min(0), z.max(0), totals))
    return result


def _numbers(*values):
    return " ".join(str(int(v)) for v in values)


class _Grids:
    """Assign local integer indices, so a shared grid only travels once."""

    def __init__(self):
        self.items = {}

    def add(self, values):
        return self.items.setdefault(tuple(values), len(self.items))

    def fields(self, frame):
        refs = [self.add(row) for row in (frame.current, frame.low, frame.high)]
        return _numbers(frame.mask, *refs, *frame.totals)

    def digits(self):
        return "".join(_DIGITS[v] for row in self.items for v in row)


def _orders(result):
    for method, column in enumerate(_COLUMNS):
        order = result.proposals[column] if column < len(result.proposals) else ()
        yield f'<i data-order="{_numbers(*(c for c in order if c))}"></i>'
        for w in range(len(WIDTHS)):
            chosen = result.winners[w, column]
            measures = result.values[w, column]
            fields = _numbers(method, w, chosen, *measures)
            yield f'<i data-choice="{fields}"></i>'


def _state(case, s):
    from .scene import command

    key = case.key
    bodies = tuple(i for i in range(8) if key[2] & (1 << i))
    bits = [1 << i for i in bodies]
    grids = _Grids()
    bands = _numbers(grids.add(s.lower), grids.add(s.upper))
    # The paid readings are the same in all surviving explanations.
    prior = _numbers(s.initial[0, 104], s.initial[0, 54])
    yield f'<article data-key="{_numbers(*key, case.reasons)}" data-limits="{bands}" data-prior="{prior}">'
    yield from _orders(case.assessment)
    initial = frames(s.lower, s.initial, bits, [key[2]] * len(bits))
    for f in initial:
        yield f'<i data-initial="{grids.fields(f)}"></i>'
    for i, raw in enumerate(s.codes):
        code = int(raw)
        row = s.outcomes[i]
        action = _numbers(code, *command(code))
        extra = ""
        if i:
            values = case.scores[:, i - 1]
            if not np.isfinite(values).all():
                raise ValueError(f"nonfinite scores for {key} opening {code}")
            scores = " ".join(repr(float(v)) for v in values)
            stats = _numbers(*case.info[i - 1, 1:])
            extra = f' data-scores="{scores}" data-stats="{stats}"'
        yield f'<section data-move="{action}" data-sum="{_numbers(*row[:8])}"{extra}>'
        stages = [
            frames(s.lower, s.surfaces[i, :, j], bits, s.masks[i, :, j])
            for j in range(2)
        ]
        for j, b in enumerate(bodies):
            word = int(row[8 + b])
            next_code = (word >> 5) & 16383
            # Keep zero observations distinct from stop. The second reading
            # travels as 1 + depth, or zero when absent, as in CAMRANK1.
            route = _numbers(b + 1, (word & 31) - 1, next_code,
                             (word >> 19) & 31, word >> 24)
            second = _numbers(*command(next_code))
            first, final = (grids.fields(stage[j]) for stage in stages)
            yield (f'<i data-route="{route}" data-next="{second}" '
                   f'data-after="{first}" data-final="{final}"></i>')
        yield "</section>"
    yield f'<p class="grids">{grids.digits()}</p></article>'


def document(collection, scenes):
    content = [(f'<div hidden id="records" data-counts="{_numbers(*collection.counts)}" '
               f'data-promote="{int(collection.promote)}">')]
    for case, state in zip(collection.cases, scenes, strict=True):
        content.extend(_state(case, state))
    content.append("</div>")
    shell = _TEMPLATE.read_text(encoding="utf-8")
    before, after = shell.split("<!-- DECISIONS -->")
    return before + "\n".join(content) + after


def write(run: Path, out: Path, source: str):
    """Only create a new, separate presentation file after complete validation."""
    target = out.resolve()
    if (out.suffix.lower() != ".html" or out.is_symlink()
            or target.is_relative_to(run.resolve())):
        raise ValueError("use a new HTML file outside the retained run")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8", newline="\n") as dest:
        dest.write(source)


def build(run: Path, engine: Path):
    from . import examples, scene

    picked = examples.select(run)
    scenes = []
    for case in picked.cases:
        cmd = [engine.resolve(), "scene", *map(str, case.key)]
        data = subprocess.run(cmd, check=True, stdout=subprocess.PIPE).stdout
        scenes.append(scene.read(data, case.key, case.info, case.outcomes, case.stop))
    return document(picked, scenes)


def main():
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    suffix = ".exe" if os.name == "nt" else ""
    parser.add_argument("--engine", type=Path, default=Path("target/release/cam-rank" + suffix))
    parser.add_argument("--run", type=Path, default=Path("outputs/interventions/test"))
    parser.add_argument("--out", type=Path, default=Path("outputs/decisions.html"))
    args = parser.parse_args()
    write(args.run, args.out, build(args.run, args.engine))
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
