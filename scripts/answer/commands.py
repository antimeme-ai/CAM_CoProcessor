"""Tie resolution in the paid evaluation, entirely separate from both solvers."""

import struct
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

import numpy as np

from scripts.advance.data import Bank, Fold, Goals, prices, require, same, table
from scripts.advance.prices import Rows
from scripts.marks import evaluate, forecast
from scripts.workbench.protocol import FIRST, SUPPORTS, standard

from .payload import SOURCE, narrow

OUT = SOURCE.parent / "answer/commands.bin"
IDENTITY = "a97952acd52c4edb2b8c072484c591893395e605d31713b2ad38c7700e857b9d"


def read(path=OUT):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == IDENTITY, "different comparison commands")
    return raw


def compute(advance, physical):
    """Select the privileged comparator for each of the 38 full-count profiles."""
    batch = forecast.comparison()
    b = evaluate.check_bank(batch, physical)
    same(
        table(SOURCE / "assessment/support.tsv", 22),
        np.column_stack((batch.ids, b.d)),
        "different maxima",
    )
    a = Bank(advance, Goals(advance), Fold.COMPARE).menu
    same(a.ids, FIRST[:576], "ordinary jobs")
    sel = batch.panel != 4
    profiles, index = np.unique(b.d[sel], axis=0, return_inverse=True)
    require(len(profiles) == 38, "different full-count profiles")
    _, loss = prices(profiles)
    part = a.select(Rows.single(loss))
    plan = a.entry[np.arange(576)[:, None], part]
    require(np.all(plan >= 0), "invalid comparator")
    commands = a.a[plan.T, 3:8]
    ids = narrow(batch.ids[sel], "<u4").view("u1").reshape(-1, 4)
    other = narrow(b.b[sel, :, 2:7], "<u2").view("u1").reshape(-1, 210)
    header = struct.pack("<8s4H", b"CAMCMD01", 576, len(ids), len(profiles), 21)
    records = np.column_stack((ids, narrow(index.reshape(-1), "u1"), other))
    return header + records.tobytes() + narrow(commands, "<u2").tobytes()


def check(request, trial, raw):
    """Compare the returned paid commands after reading the physical reply."""
    require(
        len(raw) == 16 + 1960 * 215 + 38 * 576 * 10
        and bytes(raw[:16]) == struct.pack("<8s4H", b"CAMCMD01", 576, 1960, 38, 21),
        "incomplete commands",
    )
    require(
        request[:7] == b"CW01\x05\x01\x00" and trial.b == request[13:],
        "different request",
    )
    a, b = struct.unpack_from("<HI", request, 7)
    first = FIRST[:576].index(a)
    require(trial.a == standard(a), "different first drawing")
    for i in range(1960):
        pos = 16 + 215 * i
        number, profile = struct.unpack_from("<IB", raw, pos)
        if b == number:
            require(profile < 38, "profile out of range")
            for j, m in enumerate(SUPPORTS):
                require(
                    trial.after[m].commands()
                    == struct.unpack_from("<5H", raw, pos + 5 + j * 10),
                    "different B commands",
                )
            pos = 16 + 1960 * 215 + (profile * 576 + first) * 10
            require(
                trial.before[8].commands() == struct.unpack_from("<5H", raw, pos),
                "different comparator",
            )
            return
    raise ValueError("unregistered second drawing")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("advance", type=Path)
    parser.add_argument("physical", type=Path)
    parser.add_argument("destination", type=Path, nargs="?", default=OUT)
    options = parser.parse_args()
    data = compute(options.advance, options.physical)
    options.destination.parent.mkdir(parents=True, exist_ok=True)
    options.destination.write_bytes(data)
