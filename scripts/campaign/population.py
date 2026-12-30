"""Environment only. One fresh latent population per four-piece campaign."""

from itertools import product

import numpy as np

from .streams import Purpose, stream

# Index 0 is any west failure. Restore material separately in evaluation.
CASES = np.array(list(product(range(7), repeat=4)), dtype=np.int16)
REPRESENTATIVES = np.array([0, 10, 12, 14, 20, 22, 24], np.uint8)[CASES]
FAILURE = np.array([34, 33, 33], np.uint8)


def _make(family, draw):
    if family not in (0, 1):
        raise ValueError("unknown task family")
    rows = np.empty((8, 2, 3), np.uint8)
    for i in range(2):
        if family:
            bits = [draw(2) for _ in range(8)]
        else:
            bits = [0] * 4 + [1] * 4
            for j in range(7, 0, -1):
                k = draw(j + 1)
                bits[j], bits[k] = bits[k], bits[j]
        for j, bit in enumerate(bits):
            x = 2 + draw(11)
            if bit:
                x = 98 - x
            y = 2 + draw(97 - x)
            rows[j, i] = x, y, 100 - x - y
    return rows


def study(family, count=2048):
    """Stream used only in the earlier search of Study 51."""
    s = 6257

    def draw(m):
        nonlocal s
        while True:
            s = s * 16807 % 2147483647
            if s - 1 < m * (2147483646 // m):
                return (s - 1) % m

    return np.stack([_make(family, draw) for _ in range(count)])


def task(split, family, index):
    rng = stream(Purpose.LAW, split, family, index)
    return _make(family, lambda m: int(rng.integers(m)))


def _check(law):
    law = np.asarray(law)
    if (
        law.shape != (8, 2, 3)
        or law.dtype != np.uint8
        or np.any(law == 0)
        or not np.all(law.sum(-1) == 100)
    ):
        raise ValueError("expected eight positive tables in hundredths")
    return law


def distinct(*blocks):
    """Treat a permutation of the eight unlabelled slots as the same law."""
    seen = set()
    for block in blocks:
        for law in block:
            key = tuple(sorted(map(tuple, _check(law).reshape(8, 6))))
            if key in seen:
                raise ValueError("repeated task")
            seen.add(key)


def sample(law, count, rng):
    """Return private profile numbers, never class or slot labels to a fit."""
    rows = _check(law)
    if count < 1:
        raise ValueError("empty campaign batch")
    z = rng.integers(8, size=(count, 1))
    w = (rng.integers(5, size=(count, 4)) + 1) // 2
    all_rows = np.empty((8, 3, 3), np.uint8)
    all_rows[:, 0] = FAILURE
    all_rows[:, 1:] = rows
    cuts = all_rows[z, w, :2].cumsum(axis=-1)
    n = (rng.integers(100, size=(count, 4, 1)) >= cuts).sum(-1)

    def flank(grade):
        # Depths 1 and 2 have two classes each, depth 3 has only one.
        return np.minimum(4, 2 * grade + rng.integers(2, size=grade.shape))

    return (5 * flank(w) + flank(n)).astype(np.uint8)


def weights(law, redraw=False):
    """Integer masses in the native executable's audit order."""
    rows = _check(law)
    numer = np.full((8, 7), 100, np.int64)
    numer[:, 1:] = 2 * rows.reshape(8, 6).astype(np.int64)
    if redraw:
        prob = numer.sum(0)[CASES].prod(-1)
        denominator = 4000**4
    else:
        prob = numer[:, CASES].prod(-1).sum(0)
        denominator = 8 * 500**4
    if int(prob.sum()) != denominator or np.any(prob <= 0):
        raise ArithmeticError("incorrect population mass")
    return prob
