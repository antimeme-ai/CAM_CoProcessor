"""Join issued prices and actual trials. No parameter fitting or inference."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np

from scripts.advance.data import (
    MASKS,
    MEMBER,
    Bank,
    Fold,
    check_trials,
    locate,
    require,
    same,
    table,
)

from .forecast import (
    Answer,
    Questions,
    _consistency,
    drawing_digest,
    frozen,
    issued,
    model_digest,
)


def work_digest(ids, j):
    require(
        j.shape == (len(ids), 7)
        and j.dtype.kind in "iu"
        and np.all((0 <= j) & (j <= 9216)),
        "J table",
    )
    return sha256(np.column_stack((ids, j)).astype("<u4").tobytes()).hexdigest()


@dataclass(frozen=True)
class Group:
    labels: np.ndarray
    codes: np.ndarray
    answers: tuple

    def answer(self, label):
        return self.answers[locate(self.labels, label)]


def check_answers(label, a, q, threads):
    """The saved depths must actually earn the published forecast."""
    if a.t is not None:
        require(len(a.t) == len(q.bits), "missing matrices")
        predicted = q.menu(a.t, a.u, threads, central=label == 8)
        same(predicted.count, a.counts, "unsupported count forecast")
    require(len(a.codes) == len(q.index), "missing drawing")


def archive_group(folder, batch, q, expected, *, threads):
    signature = (folder / "drawings.sha256").read_text(encoding="ascii").strip()
    require(signature == drawing_digest(batch), "drawing digest")
    same(
        table(folder / "matrices.tsv", 2),
        np.column_stack((batch.ids, q.index)),
        "matrix index",
    )
    labels, codes = issued(folder / "codes.tsv", batch.ids)
    same(labels, expected, "wrong method order")
    require(np.all(np.diff(labels) > 0), "unsorted methods")
    header, *rows = (folder / "inventory.tsv").read_text(encoding="ascii").splitlines()
    require(
        len(rows) == len(labels)
        and header.split() == ["method", "scale", "marks", "bytes", "sha256"],
        "incomplete inventory",
    )
    records = []
    for label, choice, row in zip(labels, codes, rows, strict=True):
        path = folder / "answers" / f"{label}.npz"
        cols = row.split()
        require(len(cols) == 5 and int(cols[0]) == label, "forecast identity")
        require(
            path.stat().st_size == int(cols[3])
            and sha256(path.read_bytes()).hexdigest() == cols[4],
            "forecast digest",
        )
        a = Answer.read(path)
        same(
            [a.scale, int(a.t is not None)],
            list(map(int, cols[1:3])),
            "wrong answer form",
        )
        same(choice, a.codes, "answer and public message disagree")
        check_answers(label, a, q, threads)
        _consistency(batch, a, label)
        records.append(a)
    return Group(labels, codes, tuple(records))


def check_binding(folder, entries):
    expected = (folder / "deployment.sha256").read_text(encoding="ascii").strip()
    require(expected == model_digest(entries), "prices came from another deployment")


def released(batch, base, threads):
    """Validate both public releases using only the drawings and small search."""
    q = Questions(batch.grid)
    entries = sorted(frozen(base / "deploy"), key=lambda e: (e.arm, e.seed))
    check_binding(base / "learned", entries)
    identities = np.array([100 * e.arm + e.seed for e in entries])
    learned = archive_group(base / "learned", batch, q, identities, threads=threads)
    failures = table(base / "learned/failures.tsv", 4)
    same(failures[:, 0], identities, "failed methods")
    require(np.all(failures[:, 1:] <= 1), "invalid failure record")
    for e, flags, a in zip(entries, failures[:, 1:], learned.answers, strict=True):
        require(e.failed == flags[0], "missing training failure")
        if flags[0] or flags[1]:
            require(
                a.scale == 0 and np.all(a.codes == e.fallback), "different fallback"
            )
        elif e.source <= 4:
            require(a.t is not None, "missing transition predictions")
        elif (e.source - 5) % 3 == 0:
            require(a.scale == 1024, "missing fractions")
        else:
            require(a.scale == 0 and a.scores.dtype == np.float32, "missing scores")
    refs = archive_group(
        base / "references", batch, q, np.arange(1, 15), threads=threads
    )
    for i, a in enumerate(refs.answers, 1):
        require(
            (a.scale == int(i >= 7)) and ((a.t is not None) == (7 <= i <= 12)),
            "wrong reference",
        )
    for i in [11, 13]:
        a, b = refs.answer(i), refs.answer(i + 1)
        for x, y in [(a.t, b.t), (a.u, b.u), (a.counts, b.counts)]:
            same(x, y, "translation did not reproduce measurement")
    return q, Group(
        np.r_[refs.labels, learned.labels],
        np.vstack((refs.codes, learned.codes)),
        refs.answers + learned.answers,
    )


@dataclass(frozen=True)
class SecondOnly:
    ids: np.ndarray

    def jobs(self, fold):
        require(fold == Fold.COMPARE, "wrong physical bank")
        return np.empty(0, np.int64), self.ids


def measured(root, ids):
    """Use exactly the same group membership and survey checks as the first bank."""
    bank = Bank(Path(root), SecondOnly(ids), Fold.COMPARE)
    require(bank.menu is None, "expected only second drawings")
    return bank


_FIELDS = np.array([12, 13, 14, 4, 16, 17])


class HandOff:
    """Rejoin each first trial on (final support, body), without reading partitions.

    A and B totals use declarations, individual pass, shortfall, paid actions,
    optional removal and probes, followed by joint declarations and known bodies.
    Counts of identical B requests are exact multiplicities of actual A leaves.
    """

    def __init__(self, a, b):
        self.a = a
        self.b = b
        # These checks extend beyond agreement of aggregate declarations.
        check_trials(a.menu.a, a.at.reshape(-1, 18), True)
        check_trials(b.b.reshape(-1, 13), b.bt.reshape(-1, 18), False)
        support, member = np.nonzero(MEMBER)
        keys = np.column_stack((MASKS[support], member + 1))
        same(
            b.bt[:, :, 2:4],
            np.broadcast_to(keys, (*b.bt.shape[:2], 2)),
            "different B members",
        )
        same(
            b.bt[:, :, 0],
            np.repeat(b.b_ids[:, None], 49, axis=1),
            "different B identity",
        )
        self.address = np.full((256, 9), -1, np.int32)
        self.address[tuple(keys.T)] = np.arange(49)
        self.b_values = b.bt[:, :, _FIELDS].transpose(0, 2, 1).copy()

    def count(self, choices):
        """One fixed A tree for each A. Return one vector of totals per B."""
        a = self.a
        require(
            choices.dtype.kind in "iu"
            and choices.shape == (len(a.menu.ids),)
            and np.all((0 <= choices) & (choices < len(a.menu.a))),
            "missing choices",
        )
        t = a.at[choices].reshape(-1, 18)
        same(t[:, 0], np.repeat(a.menu.ids, 8), "wrong first identity")
        use = self.address[t[:, 11], t[:, 3]]
        require(np.all(use >= 0), "missing earned handoff")
        count = np.bincount(use, minlength=49)
        passed = np.bincount(use[t[:, 12] == 1], minlength=49)
        current = t[:, _FIELDS].sum(axis=0)
        later = self.b_values @ count
        both = self.b_values[:, 0] @ passed
        known = ((t[:, 11] & (t[:, 11] - 1)) == 0).sum()
        return np.column_stack(
            (
                np.broadcast_to(current, later.shape),
                later,
                both,
                np.full(len(later), known),
            )
        )


def inspect(bank, ids, grid, *, first=False):
    """Replay the issued physical trials on all sites, including probe endpoints.

    In addition to checking group accounting, reconstruct each trajectory
    from the actual body and the recorded tickets. No learned marks enter.
    """
    from scripts.advance.shape import END, HIT

    if first:
        plans = bank.menu.a
        tracks = bank.at.reshape(-1, 18)
        same(ids, bank.menu.ids, "wrong first drawings")
        plan = np.repeat(np.arange(len(plans)), 8)
    else:
        plans = bank.b.reshape(-1, 13)
        tracks = bank.bt.reshape(-1, 18)
        same(ids, bank.b_ids, "wrong second drawings")
        plan = np.repeat(
            np.arange(len(plans)), MEMBER[locate(MASKS, plans[:, 1])].sum(axis=1)
        )
    require(
        grid.shape == (len(ids), 225, 2)
        and grid.dtype == np.uint8
        and np.all(grid[:, :, 0] <= grid[:, :, 1])
        and grid.max() <= 16
        and grid[:, :, 0].any(axis=1).all(),
        "original bands",
    )
    check_trials(plans, tracks, first)
    early = np.empty(len(tracks), bool)
    # Work in short blocks to keep each of the 225-site ledgers cacheable.
    for start in range(0, len(tracks), 4096):
        sl = slice(start, start + 4096)
        t = tracks[sl]
        bands = grid[locate(ids, t[:, 0])].astype(np.int16)
        lo, hi = bands[:, :, 0], bands[:, :, 1]
        z = np.zeros_like(lo)
        h = t[:, 3] - 1
        for field in [5, 8]:
            action = t[:, field]
            cutting = action > 225
            d, path = np.divmod(np.maximum(action - 226, 0), 685)
            footprint = HIT[path, h // 4] & cutting[:, None]
            m = np.where(footprint, z, 17).min(axis=1)
            q = m + (3 - h // 2 % 2) * np.maximum(0, d + 1 - m - h % 2) // 3
            np.maximum(z, footprint * q[:, None], out=z)
            require((z <= hi).all(), "crossed protected material")
            sample = np.where(cutting, END[path, 1], np.maximum(0, action - 1))
            same(
                np.where(action, z[np.arange(len(t)), sample], 0),
                t[:, field + 1],
                "wrong sensor reading",
            )
            if field == 5:
                early[sl] = (z >= lo).all(axis=1)
        same(np.maximum(0, lo - z).sum(axis=1), t[:, 14], "wrong remaining work")
        same(np.maximum(0, z - lo).sum(axis=1), t[:, 16], "wrong optional removal")
    group = plan * 17 + tracks[:, 6]
    certain = np.bincount(group[~early], minlength=17 * len(plans))[group] == 0
    require(not tracks[certain, 8].any(), "action after mandatory finish")
