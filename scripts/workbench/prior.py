"""Export the A-only command vectors for checking the displayed price labels."""

from argparse import ArgumentParser
from pathlib import Path

import numpy as np

from scripts.advance.data import Menu, require, same, table
from scripts.marks.value import ACTIVE, fit_rows

from .protocol import BASE, FIRST


def compute(root):
    a = Menu(
        np.vstack([table(root / fold / "a.tsv", 14) for fold in ("compare", "lowered")])
    )
    same(a.ids, FIRST, "missing or different A IDs")
    chosen = a.select(fit_rows())[:, ACTIVE]
    index = a.entry[np.arange(len(FIRST))[:, None], chosen]
    require(np.all(index >= 0), "unavailable action")
    commands = a.a[index, 3:8]
    require(np.all(commands <= 11185), "command range")
    return commands.astype("<u2").tobytes()


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("bank", type=Path)
    parser.add_argument(
        "destination", type=Path, default=BASE / "commands.bin", nargs="?"
    )
    args = parser.parse_args()
    args.destination.write_bytes(compute(args.bank))
