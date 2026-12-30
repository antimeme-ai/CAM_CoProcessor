"""Recalculate the comparisons from the public task table alone.

This reader deliberately imports no fitting, simulation or reporting code.
"""

import argparse
import csv
import gzip
from dataclasses import dataclass
from math import isclose
from pathlib import Path
from typing import NamedTuple

import numpy as np

_RIVALS = (
    101,
    1011,
    1111,
    1510,
    1810,
    2210,
    2211,
    2410,
    2411,
    2511,
    3310,
    3410,
    3510,
    3610,
    3710,
    3711,
    3810,
    3910,
    4010,
)


class Totals(NamedTuple):
    cash: int
    den: int
    points_num: int
    points_den: int
    initial: int
    initial_den: int


class Contrast(NamedTuple):
    advantage: float
    low: float
    high: float
    wins: int
    ties: int
    losses: int
    now: float
    payback: int


def delta(left, right, ids):
    """Integer sums over explicit lists of resampled tasks."""
    n = len(left)
    if n == 0 or len(right) != n or ids.shape != (10000, n):
        raise ValueError("use complete paired task sets")
    _, den, _, pd, _, di = left[0]
    if (
        den <= 0
        or 2 * pd != den
        or di <= 0
        or den % di
        or any(
            (x.den, x.points_den, x.initial_den) != (den, pd, di)
            for group in (left, right)
            for x in group
        )
    ):
        raise ValueError("different numerical units")
    after = [int(a.cash) - int(b.cash) for a, b in zip(left, right, strict=True)]
    before = sum(
        int(a.initial) - int(b.initial) for a, b in zip(left, right, strict=True)
    )
    draws = np.array(after, object)[ids].sum(1).tolist()
    draws.sort()
    amount = sum(after)
    total = n * den
    lo = (draws[249] + 39 * draws[250]) / (40 * total)
    hi = (39 * draws[9749] + draws[9750]) / (40 * total)
    horizon = 0
    if before < 0:
        horizon = (-before * (den // di) + amount - 1) // amount if amount > 0 else -1
    return Contrast(
        amount / total,
        lo,
        hi,
        sum(x > 0 for x in after),
        after.count(0),
        sum(x < 0 for x in after),
        before / (n * di),
        horizon,
    )


class Check(NamedTuple):
    family: int
    rival: int
    original: Contrast
    transfer: float
    passes: bool


def _lines(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="ascii", newline="") as src:
        yield from csv.DictReader(src, delimiter="\t")


@dataclass(frozen=True)
class Reader:
    panel: int
    failures: int
    promotion: bool
    base: Path
    tasks: dict
    samples: tuple

    @classmethod
    def open(cls, root):
        (meta,) = _lines(root / "identity.tsv")
        panel = int(meta["panel"])
        if panel not in (0, 1, 2):
            raise ValueError("unknown panel")
        size = (12, 96, 1)[panel]
        logs = (3, 3, 1)[panel]
        by_key = {}
        for item in _lines(root / "tasks.tsv.gz"):
            f, n, p, d, m, t = (
                int(item[k])
                for k in ("family", "budget", "fee", "redraw", "method", "task")
            )
            if (
                f not in (0, 1)
                or p not in (13, 14)
                or d not in (0, 1)
                or n not in (64, 512, 4096)
                or (panel == 2 and n != 512)
                or t not in range(size)
            ):
                raise ValueError("invalid task address")
            row = Totals(*(int(item[k]) for k in Totals._fields))
            if (
                row.initial_den != 2 * logs
                or row.den != 6 * logs * (8 * 500**4, 4000**4)[d]
                or 2 * row.points_den != row.den
                or not 4 * row.points_den <= row.points_num <= 8 * row.points_den
            ):
                raise ValueError("unexpected task amounts")
            key = f, n, p, d, m
            group = by_key.setdefault(key, [])
            if t != len(group):
                raise ValueError("missing, duplicate or reordered task")
            group.append(row)
        if not by_key or any(len(group) != size for group in by_key.values()):
            raise ValueError("incomplete task table")

        def draw(family):
            entropy = [5417, 5, int(panel == 1), family, 0, 0, 0]
            generator = np.random.Generator(
                np.random.PCG64(np.random.SeedSequence(entropy))
            )
            return generator.integers(0, size, (10000, size))

        return cls(
            panel,
            int(meta["failures"]),
            bool(int(meta["promotion"])),
            root,
            by_key,
            (draw(0), draw(1)),
        )

    def pair(self, f, n, p, d, left, right):
        try:
            a = self.tasks[f, n, p, d, left]
            b = self.tasks[f, n, p, d, right]
        except KeyError as exc:
            raise ValueError(f"unavailable comparison {exc}") from exc
        return delta(a, b, self.samples[f])

    def check(self):
        required = {(f, r) for f in (0, 1) for r in _RIVALS}
        out = []
        for row in _lines(self.base / "challenge.tsv"):
            f, r = int(row["family"]), int(row["rival"])
            if (
                (f, r) not in required
                or int(row["primary"]) != 3010
                or int(row["panel"]) != self.panel
                or int(row["failures"]) != self.failures
                or int(row["promotion"]) != self.promotion
            ):
                raise ValueError("incorrect challenge address")
            required.remove((f, r))
            x = self.pair(f, 512, 13, 0, 3010, r)
            y = self.pair(f, 512, 14, 0, 3010, r)
            for k, v in zip(
                ("mean", "low", "high", "transfer"),
                (x.advantage, x.low, x.high, y.advantage),
                strict=True,
            ):
                if not isclose(float(row[k]), v, rel_tol=1.0e-12):
                    raise ValueError("published contrast disagrees with task table")
            passes = x.low > 0 and y.advantage > 0
            if int(row["passes"]) != passes:
                raise ValueError("incorrect comparison outcome")
            out.append(Check(f, r, x, y.advantage, passes))
        expected = self.panel == 1 and self.failures == 0 and all(r.passes for r in out)
        if required or expected != self.promotion:
            raise ValueError("incorrect aggregate comparison")
        return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("method", type=int, nargs="?", default=2211)
    parser.add_argument("reference", type=int, nargs="?", default=2221)
    parser.add_argument("--budget", type=int, default=512)
    parser.add_argument("--fee", type=int, choices=(13, 14), default=13)
    parser.add_argument("--redraw", action="store_true")
    args = parser.parse_args()
    published = Reader.open(args.root)
    challenge = published.check()
    print(
        "verified",
        len(challenge),
        "primary comparisons, passed",
        sum(x.passes for x in challenge),
    )
    print("panel", published.panel, "promotion", published.promotion)
    print(
        "method",
        args.method,
        "minus",
        args.reference,
        "budget",
        args.budget,
        "price",
        args.fee / 2,
        "redraw",
        args.redraw,
    )
    for f in (0, 1):
        m = published.pair(
            f, args.budget, args.fee, int(args.redraw), args.method, args.reference
        )
        print(
            f"family {f}  mean {m.advantage:+.7f}  interval [{m.low:+.7f}, {m.high:+.7f}]",
            f" tasks {m.wins} / {m.ties} / {m.losses}  initial {m.now:+.4f}  payback {m.payback}",
        )


if __name__ == "__main__":
    main()
