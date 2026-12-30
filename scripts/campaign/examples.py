"""Calculated witnesses used for the four-piece experiment, without training."""

from itertools import product

import numpy as np

from . import exact, general, plans, probability
from .layout import INDEX, NEXT, ROW


def _screen_law():
    """Study 51. A north reading can save the price of even looking west."""
    table = (
        np.array(
            [
                [[1, 500, 499], [1, 998, 1], [1, 998, 1]],
                [[1, 1, 998], [998, 1, 1], [998, 1, 1]],
            ]
        )
        / 1000
    )
    return table * np.array([0.2, 0.4, 0.4])[None, :, None]


def screen_timing():
    return [
        general.opening(_screen_law(), [0.25, 0.75], 13, seen)
        for seen in [[], [2, 2, 2]]
    ]


def screen():
    return [
        general.optimum(_screen_law(), [0.25, 0.75], 13, west_first=x)
        for x in (False, True)
    ]


def constrained():
    """Two schedules at a work cap and two under a switching fee."""
    open_all = adaptive = moves = 0.0
    for high in product((False, True), repeat=4):
        k = sum(high)
        p = 0.8**k * 0.2 ** (4 - k)
        # Three remaining interactions after four openings.
        value = 44 * min(3, k) - 4 * 18.5
        open_all += p * value
        adaptive += p * (3 * (44 - 18.5) if all(high[:3]) else value)
        moves += p * (3 + sum(high[:3]))
    return open_all, adaptive, 3, moves


def earned():
    """Study 47. Identical single-piece distributions, different opportunities."""
    table = np.array(
        [
            [
                [0.25, 0.25 + 3 * t / 16, 0.5 - 3 * t / 16],
                [0.5 - 3 * t / 8, 0.1, 0.4 + 3 * t / 8],
            ]
            for t in [-1, 0, 1]
        ]
    )
    return probability.masses(table[None], [[0.25, 0.5, 0.25]])


def _plan(m, fee):
    return plans.solve(probability.one(m), fee, plans.quote(probability.pair(m), fee))


def _fixed_price():
    """Both local first gains agree at 6.5, yet a continuation flips at 7."""
    first = [11] * 4 + [87] * 4
    other = [39, 40, 44, 45, 5, 6, 6, 7]
    result = []
    for second in ([10, 11, 12, 14, 7, 8, 9, 10], [3, 5, 6, 7, 2, 2, 3, 5]):
        table = (
            np.array(
                [
                    [[x, y, 100 - x - y], [x, z, 100 - x - z]]
                    for x, y, z in zip(first, second, other, strict=True)
                ]
            )
            / 100
        )
        m = probability.masses(table[None], np.full((1, 8), 1.0 / 8))
        answer = probability.pair(m)
        bits = [plans.quote(answer, p).branch[0, 0, 0, 0, 1] for p in (13, 14)]
        result.append([*bits, _plan(m, 14).value[0, ROW[0, 2, 0]]])
    return result


def _global_price():
    """All signed gains at 6.5 agree, the reply masses differ."""
    a = np.array([[[8, 4, 12]] * 2, [[11, 1, 12]] * 2])
    b = a.copy()
    b[1, 0] = [11, 12, 1]
    m = probability.masses(np.stack([a, b]) / 24, np.full((2, 2), 0.5))
    gain = (12 - 6.5) * m[:, :84, None] - 12 * m[:, NEXT[:, [0, 3]]]
    later = _plan(m, 14)
    last = later.offers[:, ROW[INDEX[(1,)], 0, 1], 1]
    return [*last, np.max(np.abs(gain[0] - gain[1]))]


def diagnostics():
    # Study 47
    first = _plan(earned(), 13)
    same = [
        exact.net(first.value[0], 13, (0.5, 0.25, 0.25)),
        *[first.offers[0, ROW[INDEX[h], 0, 2], 1] for h in [(1, 3), (0, 4)]],
    ]
    # Study 48
    law = np.array([[[100, 99, 1], [2, 99, 99]], [[100, 1, 99], [198, 1, 1]]]) / 200
    second = _plan(probability.masses(law[None], [[0.5, 0.5]]), 14)
    change = [
        exact.net(second.value[0], 14, (0.5, 0.25, 0.25), n=2),
        *second.offers[0, ROW[0, 1, 1]],
    ]
    # Study 50
    fourth = []
    for rates, w in [
        ([13 / 80, 67 / 80], [0.5, 0.5]),
        ([0.05, 0.5, 0.95], [9 / 32, 14 / 32, 9 / 32]),
    ]:
        table = np.array([[[1 - r, r / 2, r / 2]] * 2 for r in rates])
        p = _plan(probability.masses(table[None], [w]), 13)
        fourth.append(
            [
                exact.net(p.value[0], 13, (0.25, 0.375, 0.375)),
                p.offers[0, ROW[INDEX[(0, 1)], 1, 1], 0],
                p.offers[0, ROW[INDEX[(0, 1, 1)], 1, 0], 0],
            ]
        )
    return np.array([same, change, *fourth, *_fixed_price(), _global_price()])


def main():
    names = [
        "47 net, two earned offers",
        "48 net, both first offers",
        "50 J net, HL, HHL",
        "50 K net, HL, HHL",
        "79 A two branch prices and gain at 7",
        "79 B two branch prices and gain at 7",
        "79 changed offers and old maximum gap",
    ]
    for name, row in zip(names, diagnostics(), strict=True):
        print(name, *[f"{v:.9f}" for v in row])
    for stage, values in zip(
        ("first blank", "fourth after three highs"), screen_timing(), strict=True
    ):
        print("51", stage, "west, north", *[f"{v:.9f}" for v in values])
    print("51 either opening and west first", *[f"{v:.9f}" for v in screen()])
    print("51 work-limited net and switch counts", *[f"{v:.6f}" for v in constrained()])


if __name__ == "__main__":
    main()
