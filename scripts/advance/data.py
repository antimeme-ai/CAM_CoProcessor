"""Join simulated trials by their numeric identities. Keep band inputs separate."""

from enum import IntEnum
from hashlib import sha256
from pathlib import Path

import numpy as np


class Fold(IntEnum):
    EARLIER = 0
    FIT = 1
    TUNE = 2
    COMPARE = 3
    LOWERED = 4
    UNIFORM = 5
    DEVELOPMENT = 6


def require(ok, message):
    if not ok:
        raise ValueError(message)


def same(a, b, message):
    require(np.array_equal(a, b), message)


def locate(keys, values):
    ix = np.searchsorted(keys, values)
    require(np.all(ix < len(keys)), "unknown id")
    same(keys[ix], values, "unknown id")
    return ix


def table(path, width):
    with path.open() as f:
        header = f.readline()
        require(len(header.split()) == width, "table header")
        if not f.readline():
            return np.empty((0, width), np.int64)
    t = np.loadtxt(
        path, skiprows=1, delimiter="\t", comments=None, dtype=np.int64, ndmin=2
    )
    require(t.shape[1] == width and np.all(t >= 0), "table values")
    return t


class Goals:
    def __init__(self, root):
        base = Path(root) / "grids"
        path = base / "goals.tsv"
        require(
            sha256(path.read_bytes()).hexdigest()
            == "94bd0d4b05dfdfb9eda140e7974b469ba240ba4703d61cc5c862e641d56d4d95",
            "goals digest",
        )
        self.info = table(path, 10)
        data = (base / "bands.bin").read_bytes()
        require(
            sha256(data).hexdigest()
            == "762aa8170896605958bdfd79c1801e31f36710bf7a8ea91783ddae7f510f4002",
            "bands digest",
        )
        self.grid = np.frombuffer(data, np.uint8).reshape(len(self.info), 225, 2)
        require(np.all(np.diff(self.info[:, 0]) > 0), "goal order")

    def meta(self, numbers):
        return self.info[locate(self.info[:, 0], numbers)]

    def bands(self, numbers):
        return self.grid[locate(self.info[:, 0], numbers)]

    def jobs(self, fold):
        if fold == Fold.DEVELOPMENT:
            return np.array([901, 970, 1081, 1221, 8001, 8002]), np.array(
                [901, 902, 912, 1102, 2193, 2194, 2195, 2196, 8003]
            )
        rows = self.info[self.info[:, 1] == fold]
        a = rows[:, 0] if fold == Fold.EARLIER else rows[rows[:, 3] == 1, 0]
        b = rows[:0, 0] if fold == Fold.LOWERED else rows[:, 0]
        return a, b


MASKS = np.array(
    [
        1,
        2,
        4,
        6,
        8,
        12,
        16,
        17,
        32,
        34,
        64,
        68,
        96,
        102,
        128,
        136,
        192,
        196,
        204,
        238,
        255,
    ]
)
SIZE = np.array([int(m).bit_count() for m in MASKS])
MEMBER = (MASKS[:, None] >> np.arange(8)) & 1
COLUMNS = np.array([6, 12, 17, 34, 68, 102, 136, 192, 196, 204, 238, 255])
MAX_COST = SIZE[locate(MASKS, COLUMNS)]
MAX_COST[0] += 2


def partitions(todo=255, leaves=()):
    if (
        not todo
        and (6 in leaves) == (96 in leaves)
        and (12 not in leaves or 192 in leaves)
    ):
        code = sum(
            ((m & -m).bit_length() - 1) << (3 * i)
            for m in leaves
            for i in range(8)
            if m >> i & 1
        )
        yield code, leaves
    for m in MASKS.tolist():
        if m & (todo & -todo) and m & todo == m:
            yield from partitions(todo ^ m, (*leaves, m))


_OPTIONS = sorted(partitions())
PARTS = np.array([p for p, _ in _OPTIONS])
CHARGE = np.array([[int(m in s) for m in COLUMNS] for _, s in _OPTIONS], dtype=np.int64)
LEAVES = np.array(
    [[next(m for m in s if m >> i & 1) for i in range(8)] for _, s in _OPTIONS]
)


def prices(d):
    """Absolute reference and exact uncertainty costs from the 21 support totals."""
    d = np.asarray(d)
    require(
        d.ndim == 2
        and d.shape[1] == 21
        and d.dtype.kind in "iu"
        and np.all((0 <= d) & (d <= SIZE)),
        "invalid support result",
    )
    single = d[:, SIZE == 1].astype(np.int64)
    costs = single @ MEMBER.T - d.astype(np.int64)
    require(np.all(costs >= 0), "impossible uncertainty gain")
    h = costs[:, locate(MASKS, COLUMNS)]
    h[:, 0] += costs[:, locate(MASKS, 96)]
    return single.sum(axis=1), h


class Menu:
    """One row per physical alternative, one observation partition per column."""

    def __init__(self, a):
        self.a = a = np.asarray(a, dtype=np.int64)
        require(
            a.ndim == 2 and a.shape[1] == 14 and len(a) > 0 and np.all(a >= 0), "A rows"
        )
        self.ids, ii = np.unique(a[:, 0], return_inverse=True)
        j = locate(PARTS, a[:, 2])
        require(
            np.all((a[:, 1] <= 3) & (a[:, 8] <= a[:, 9]) & (a[:, 9] <= 8)), "A outcome"
        )
        self.entry = np.full((len(self.ids), len(PARTS)), -1, np.int32)
        rows = np.flatnonzero(a[:, 1] == 0)
        self.entry[ii[rows], j[rows]] = rows
        require(
            np.all(self.entry[:, 0] >= 0)
            and np.count_nonzero(self.entry >= 0) == len(rows),
            "missing stop or duplicate A plan",
        )
        self.r = np.where(self.entry < 0, -1, a[self.entry, 8])
        # Only P, -W, -I, -O and the five action codes break a tie in total D.
        # Neither current declarations nor the goal number participates.
        r = a[self.entry]
        order = np.lexsort(
            tuple(r[:, :, j] for j in (7, 6, 5, 4, 3, 12, 11, 10)) + (-r[:, :, 9],)
        )
        self.priority = np.argsort(order)

    def subset(self, ids):
        m = Menu(self.a[np.isin(self.a[:, 0], ids)])
        same(m.ids, ids, "missing A")
        return m

    def select(self, rows):
        """Return partition indices [A,price row]. Inactive slots carry -1."""
        out = np.full((len(self.ids), len(rows.n)), -1, np.int32)
        active = np.flatnonzero(rows.active)
        for start in range(0, len(active), 64):
            j = active[start : start + 64]
            score = self.r[:, :, None] * rows.n[j] - (CHARGE @ rows.h[j].T)
            score[self.r < 0] = -10 * rows.n[j]
            out[:, j] = (score * len(PARTS) - self.priority[:, :, None]).argmax(axis=1)
        return out

    def values(self, loss):
        """Privileged optimum by pair, excluding the singleton baseline."""
        out = np.empty((len(self.ids), len(loss)), np.int64)
        for start in range(0, len(loss), 64):
            j = slice(start, start + 64)
            score = self.r[:, :, None] - (CHARGE @ loss[j].T)
            score[self.r < 0] = -10
            out[:, j] = score.max(axis=1)
        return out


def check_effort(a, b):
    # At most 225 probes and 685 segments at each of 16 depths. The first
    # observation has at most four distinct readings. A also expands one
    # representative blank probe. Check bounds before any large sums.
    for work, probe in ((a, 1), (b, 0)):
        admitted, reps, seconds = work[:, 3:6].T
        require(
            np.all((admitted >= 225) & (admitted <= 11185) & (reps <= admitted - 225)),
            "opening counts",
        )
        require(np.all(seconds <= 4 * 11185 * (reps + probe)), "continuation count")
    require(np.all(a[:, 6] == a[:, 4] + 2) and not b[:, 6:].any(), "effort classes")
    shared, ai, bi = np.intersect1d(a[:, 0], b[b[:, 2] == 255, 0], return_indices=True)
    if len(shared):
        first = a[ai]
        last = b[b[:, 2] == 255][bi]
        same(first[:, 3:5], last[:, 3:5], "different opening counts on identical blank")
        same(first[:, 5], last[:, 5] + last[:, 3], "blank probe cost")


class Bank:
    def __init__(self, root, goals, fold):
        self.path = Path(root) / fold.name.lower()
        a_ids, self.b_ids = goals.jobs(fold)
        a = table(self.path / "a.tsv", 14)
        b = table(self.path / "b.tsv", 13)
        self.effort = e = table(self.path / "effort.tsv", 9)
        ea, eb = e[e[:, 1] == 1], e[e[:, 1] == 2]
        same(ea[:, 0], a_ids, "A work")
        require(len(e) == len(ea) + len(eb) and np.all(ea[:, 2] == 255), "effort")
        same(eb[:, 0], np.repeat(self.b_ids, 21), "B work")
        same(eb[:, 2], np.tile(MASKS, len(self.b_ids)), "B mask")
        check_effort(ea, eb)
        same(b[:, :2], eb[:, ::2][:, :2], "B coverage")
        self.b = b.reshape(len(self.b_ids), 21, 13)
        self.d = self.b[:, :, 7]
        require(
            np.all((self.d <= self.b[:, :, 8]) & (self.b[:, :, 8] <= SIZE)), "B survey"
        )
        self.k, self.loss = prices(self.d)
        self.menu = None
        same(np.unique(a[:, 0]), a_ids, "A coverage")
        if len(a):
            self.menu = m = Menu(a)
            same(np.sum(m.r >= 0, axis=1), ea[:, 7], "missing A partition")
            for kind in (1, 2, 3):
                expected = a_ids if kind != 3 or fold != Fold.LOWERED else a_ids[:0]
                same(a[a[:, 1] == kind, 0], expected, "missing A control")
            # Dwell at the witness with request four or five, then the
            # same ring probe in each possible first-reading group.
            for kind, commands in (
                (2, [14337160, 2632, 55, 55, 55, 0]),
                (3, [16434824, 3317, 55, 55, 55, 55]),
            ):
                require(
                    np.all(a[a[:, 1] == kind, 2:8] == commands), "changed diagnostic"
                )
            same(
                a[a[:, 1] == 1, 2:],
                a[
                    m.entry[
                        np.arange(len(a_ids)),
                        np.argmin(
                            np.where(m.r >= 0, m.priority - len(PARTS) * m.r, 1000),
                            axis=1,
                        ),
                    ],
                    2:,
                ],
                "Carry mismatch",
            )
        tracks = table(self.path / "tracks.tsv", 18)
        at = tracks[tracks[:, 1] != 4]
        bt = tracks[tracks[:, 1] == 4]
        check_trials(a, at, True)
        check_trials(b, bt, False)
        self.at = at.reshape(len(a), 8, 18)
        self.bt = bt.reshape(len(self.b_ids), 49, 18)
        self.openings = table(self.path / "open.tsv", 5)
        check_openings(self.menu, self.openings, ea)


def check_trials(plans, t, first):
    """Both the scoring and fitting loads require intact individual observations."""
    if not len(plans):
        require(not len(t), "unexpected trials")
        return
    if first:
        m = np.full(len(plans), 255)
        same(np.repeat(plans[:, :3], 8, axis=0), t[:, :3], "A trials")
        same(LEAVES[locate(PARTS, plans[:, 2])].ravel(), t[:, 11], "A partition")
    else:
        m = plans[:, 1]
        same(
            np.repeat(plans[:, :2], SIZE[locate(MASKS, m)], axis=0),
            t[:, [0, 2]],
            "B trials",
        )
    row, body = np.nonzero((m[:, None] >> np.arange(8)) & 1)
    same(body + 1, t[:, 3], "trial members")
    commands = plans[:, 3 if first else 2 : 8 if first else 7]
    require(np.all(commands <= 11185), "command range")
    same(commands[row, 0], t[:, 5], "first contact")
    one, two = t[:, 5] > 0, t[:, 8] > 0
    require(np.all(~two | one), "second without first")
    same(t[:, 4], one.astype(int) + two, "interaction count")
    same(
        t[:, 17],
        (one & (t[:, 5] <= 225)).astype(int) + (two & (t[:, 8] <= 225)),
        "probe count",
    )
    y, z = t[:, 6], t[:, 9]
    require(
        np.all((y <= 16) & (z <= 16) & (one | (y == 0)) & (two | (z == 0))),
        "reading or padding",
    )
    depth = 1 + (t[:, 5] - 226) // 685
    expected = (3 - body // 2 % 2) * np.maximum(depth - body % 2, 0) // 3
    same(y, expected, "first reading on fresh stock")
    bits = 1 << body
    groups = np.zeros((len(plans), 17), np.int16)
    np.add.at(groups, (row, y), bits)
    same(groups[row, y] * one, t[:, 7], "first support")
    rank = (groups > 0).cumsum(axis=1)
    require(np.all(rank[:, -1] <= 4), "too many first readings")
    same(
        np.where(one, commands[row, rank[row, y]], 0),
        t[:, 8],
        "continuation by reading",
    )
    used = np.where(commands[:, 0] > 0, rank[:, -1], 0)
    require(
        np.all(commands[:, 1:][np.arange(4) >= used[:, None]] == 0),
        "continuation padding",
    )
    # Earlier readings remain in the identity of every terminal branch.
    _, group = np.unique((row * 17 + y) * 17 + z, return_inverse=True)
    mask = np.bincount(group, weights=bits).astype(np.int64)
    same(mask[group], t[:, 11], "final support")
    same(mask[group] * two, t[:, 10], "second support")
    require(not t[:, 15].any(), "protected loss")
    require(np.all(t[:, [14, 16]] <= 225 * 16), "trial material count")
    same(t[:, 13], t[:, 14] == 0, "survey")
    failures = np.bincount(group, weights=1 - t[:, 13])
    same(t[:, 12], failures[group] == 0, "group declaration")
    starts = np.flatnonzero(np.r_[True, np.diff(row) != 0])
    totals = np.add.reduceat(t[:, [12, 13, 14, 4, 16, 17]], starts, axis=0)
    same(totals, plans[:, -6:], "trial totals")


def check_openings(menu, o, work):
    if menu is None:
        require(not len(o), "unexpected openings")
        return
    i = locate(menu.ids, o[:, 0])
    same(np.bincount(i, minlength=len(menu.ids)), work[:, 8], "opening options")
    j = locate(PARTS, o[:, 3])
    require(
        np.all(
            (o[:, 1] <= 11185) & (o[:, 2] > 0) & (o[:, 2] <= 11185) & (o[:, 4] <= 8)
        ),
        "opening record",
    )
    group = i * 11186 + o[:, 1]
    require(
        np.all(np.diff(group * len(PARTS) + j) > 0), "duplicate or unordered opening"
    )
    start = np.r_[True, np.diff(group) != 0]
    require(np.all(np.diff(o[:, 2])[~start[1:]] == 0), "inconsistent class size")
    same(np.bincount(i[start]), work[:, 6], "opening classes")
    same(
        np.bincount(i[start], weights=o[start, 2]),
        work[:, 3] + 1,
        "opening multiplicities",
    )
    maximum = np.full_like(menu.r, -1)
    np.maximum.at(maximum, (i, j), o[:, 4])
    same(maximum, menu.r, "attainable declarations")
    chosen = menu.a[menu.a[:, 1] == 0]
    primary = locate(menu.ids, chosen[:, 0]) * 11186 + chosen[:, 3]
    target = primary * len(PARTS) + locate(PARTS, chosen[:, 2])
    ix = locate(group * len(PARTS) + j, target)
    same(o[ix, 4], chosen[:, 8], "chosen opening value")
