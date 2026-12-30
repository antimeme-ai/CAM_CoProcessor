"""Commit an answer from a plain drawing. No trials are available to this program."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np

from scripts.advance.data import locate, require, same, table

from . import calibration, contact, search, train, value
from .geometry import compile_grid
from .material import arrays, matrices, tsv
from .value import ACTIVE, BASE


class Questions:
    """The geometry is shared. Each drawing retains its own limits."""

    def __init__(self, bands):
        self.c = compile_grid(bands)
        self.bits, self.index = matrices(self.c.bits)
        self.x = value.inputs(self.c)
        self.caps = self.c.caps
        self.needs = self.c.needs

    def menu(self, t, u, workers, **options):
        return search.menu(
            t, u, self.caps, self.needs, self.index, threads=workers, **options
        )


@dataclass
class Work:
    load: float = 0.0
    predict: float = 0.0
    search: float = 0.0
    select: float = 0.0
    effort: tuple = (0, 0, 0, 0)


def _cost(work, part, since):
    now = perf_counter()
    if work is not None:
        setattr(work, part, getattr(work, part) + (now - since))
    return now


@dataclass(frozen=True)
class Answer:
    scores: np.ndarray
    counts: np.ndarray | None = None
    scale: int = 0
    t: np.ndarray | None = None
    u: np.ndarray | None = None
    near: value.Neighbors | None = None
    missing: np.ndarray | None = None

    @property
    def codes(self):
        return value.codes(self.scores)

    def save(self, path):
        """Version, scale, raw prices or count numerators, issued codes, optional marks.

        Put the depth axes adjacent for compression. Store each matrix once in
        the lexicographic order of Questions.bits. No object deserialization.
        """
        raw = self.scores
        if self.scale:
            raw = self.counts.astype(np.uint8 if self.scale == 1 else "<u2")
            same(self.counts, raw, "loss of precision")
            same(
                value.matrix_scores(raw, self.scale),
                self.scores,
                "different projection",
            )
        require((self.t is None) == (self.u is None), "partial dynamics")
        records = []
        if self.t is not None:
            m = len(self.t)
            first = self.t.reshape(m, 8, 7, 16, 17).transpose(2, 1, 4, 0, 3)
            last = self.u.reshape(m, 8, 7, 16, 7, 16, 4).transpose(2, 4, 1, 6, 0, 3, 5)
            records = [first.copy(), last.copy()]
        with Path(path).open("xb") as f:
            np.savez_compressed(
                f,
                np.array([1, self.scale], "<u2"),
                raw,
                self.codes.astype(np.uint8),
                *records,
            )

    @classmethod
    def read(cls, path):
        data = arrays(path)
        require(len(data) in (3, 5), "incomplete answer")
        header, raw, issued = data[:3]
        require(
            header.shape == (2,) and header.dtype == "<u2" and header[0] == 1,
            "forecast version",
        )
        scale = int(header[1])
        require(
            issued.ndim == 1 and issued.dtype == np.uint8 and issued.size > 0,
            "decision type",
        )
        require(raw.ndim == 2 and len(raw) == len(issued), "unpaired forecasts")
        if scale:
            require(raw.dtype == ("u1" if scale == 1 else "<u2"), "forecast precision")
            result = cls(value.matrix_scores(raw, scale), raw, scale)
        else:
            require(raw.dtype in (np.int64, np.float32), "decision scores")
            result = cls(raw)
        same(result.codes, issued, "recorded decisions differ")
        if len(data) == 5:
            first, last = data[3:]
            require(
                first.ndim == 5
                and first.shape[:3] == (7, 8, 17)
                and first.shape[4] == 16,
                "first marks",
            )
            m = first.shape[3]
            require(
                scale == 1
                and 0 < m <= len(raw)
                and last.shape == (7, 7, 8, 4, m, 16, 16),
                "terminal marks",
            )
            require(
                first.dtype == last.dtype == np.uint8
                and first.max() <= 16
                and last.max() <= 16,
                "non-depth",
            )
            t = first.transpose(3, 1, 0, 4, 2).reshape(m, 8, 112, 17).copy()
            u = last.transpose(4, 2, 0, 5, 1, 6, 3).reshape(m, 8, 112, 112, 4).copy()
            result = cls(result.scores, raw, scale, t, u)
        return result


def _chosen(code, n):
    require(code in ACTIVE, "no such fallback price")
    return Answer(np.broadcast_to((ACTIVE == code).astype(np.int64), (n, 7)))


def _pay(raw, work, scale=1, **records):
    start = perf_counter()
    result = Answer(value.matrix_scores(raw, scale), raw, scale, **records)
    _ = result.codes
    _cost(work, "select", start)
    return result


def learned(model, q, workers, device="cpu", *, work=None):
    """The frozen model and numerical inputs suffice. No calibration or labels."""
    from . import neural as net

    start = perf_counter()
    if isinstance(model, net.Direct):
        guess = net.predict_direct(model, q.x, device)
        start = _cost(work, "predict", start)
        if model.head == net.Head.FRACTIONS:
            raw = value.rounded(guess)
            _cost(work, "select", start)
            return _pay(raw, work, 1024)
        result = Answer(guess)
        _ = result.codes
        _cost(work, "select", start)
        return result
    t, u = net.predict(model, q.bits, device)
    start = _cost(work, "predict", start)
    plans = q.menu(t, u, workers)
    _cost(work, "search", start)
    return _pay(plans.count, work, t=t, u=u)


def from_weights(entry, q, workers, device="cpu", *, work=None):
    from . import neural as net

    if entry.failed:
        return _chosen(entry.fallback, len(q.x))
    start = perf_counter()
    model = net.load(entry.path)
    if entry.source in range(1, 5):
        require(
            isinstance(model, net.Dynamics) and model.arm == entry.source,
            "different dynamics",
        )
    else:
        require(
            entry.source in range(5, 11)
            and isinstance(model, net.Direct)
            and model.head == (entry.source - 5) % 3 + 1,
            "different decision head",
        )
    _cost(work, "load", start)
    return learned(model, q, workers, device, work=work)


@dataclass(frozen=True)
class References:
    fixed: np.ndarray | None
    inputs: tuple
    values: np.ndarray | None
    weights: np.ndarray | None
    local: value.Local | None
    direct: np.ndarray | None
    short: np.ndarray | None


def references(
    fit=None, marks=None, *, methods=range(1, 15), folder=BASE / "marks/calibration"
):
    picks, w, fixed, targets = (), None, None, None
    lookup = direct = short = None
    if any(1 <= i <= 6 for i in methods):
        w = fit.weights
        targets = value.matrix_scores(fit.full)
        fixed = w @ targets
        picks = ((fit.x * 16).astype(np.int16), fit.geometry[:, :98], fit.geometry)
    if 7 in methods:
        lookup = value.Local.fit(marks.bits, marks.t, marks.u)
    if any(i in (7, 8, 9, 10, 11, 13) for i in methods):
        direct = calibration.load(folder)
    if any(i in (12, 14) for i in methods):
        short = calibration.load(folder, short=True)
    return References(fixed, picks, targets, w, lookup, direct, short)


def reference(i, q, ref, workers, *, work=None):
    require(i in range(1, 15), "unknown reference")
    start = perf_counter()
    if i <= 6:
        near = None
        if i == 1:
            raw = np.broadcast_to(ref.fixed, (len(q.x), 7))
        else:
            kind = (0, 1, 0, 1, 2)[i - 2]
            near = value.nearest(
                ref.inputs[kind], ref.values, ref.weights, value.key(q.c, kind)
            )
            raw = near.total
            if i <= 3:
                raw = np.where((near.distance > 0)[:, None], ref.fixed, raw)
        start = _cost(work, "predict", start)
        result = Answer(raw, near=near)
        _ = result.codes
        _cost(work, "select", start)
        return result
    table = ref.short if i in (12, 14) else ref.direct
    if i >= 13:
        plans = search.full(q.c.reduced, table, threads=workers)
        require(np.all(plans.count <= 8), "invalid full count")
        _cost(work, "search", start)
        if work is not None:
            work.effort = tuple(plans.effort.sum(axis=0))
        return _pay(plans.count, work)
    missing = None
    if i == 7:
        t = contact.fresh(q.bits, table)
        u, missing = ref.local.answers(q.bits, t)
    else:
        t, u = contact.calibrated(
            q.bits, table, forget_endpoint=i == 9, forget_minimum=i == 10
        )
    start = _cost(work, "predict", start)
    plans = q.menu(t, u, workers, central=i == 8)
    _cost(work, "search", start)
    return _pay(plans.count, work, t=t, u=u, missing=missing)


def issued(path, ids):
    with Path(path).open(encoding="ascii") as f:
        header = f.readline().rstrip("\n").split("\t")
    require(len(header) > 1 and header[0] == "id", "missing methods")
    labels = np.array([int(x) for x in header[1:]], np.int64)
    require(
        labels.min() > 0 and len(labels) == len(np.unique(labels)),
        "duplicate or invalid method",
    )
    raw = table(path, len(header))
    same(raw[:, 0], ids, "different drawings")
    require(np.isin(raw[:, 1:], ACTIVE).all(), "inactive price")
    return labels, raw[:, 1:].T.copy()


def _read_material(root, index):
    name, kind, expected = train.SOURCES[index]
    data = arrays(root / name)
    digest = sha256()
    for a in data:
        digest.update(a.tobytes())
    require(digest.hexdigest() == expected, "different fitting material")
    return kind(*data)


def _ref(root, i):
    # The translated controls never load a directly measured record.
    fit = _read_material(root, 0) if i <= 6 else None
    marks = _read_material(root, 2) if i == 7 else None
    return references(fit, marks, methods=[i])


def _consistency(batch, a, label):
    edits = np.flatnonzero(batch.panel == 4)
    bases = locate(batch.ids, batch.parent[edits])
    detached = np.flatnonzero(batch.panel == 3).reshape(-1, 2)
    same(a.codes[edits], a.codes[bases], "price changed after inert edit")
    if a.counts is not None:
        same(a.counts[edits], a.counts[bases], "counts changed after inert edit")
    if label not in (3, 5, 6, 13, 14):
        left, right = detached.T
        same(a.codes[left], a.codes[right], "price changed on equal menu inputs")
        if a.counts is not None:
            same(a.counts[left], a.counts[right], "count changed on equal menu inputs")


def _differences(a, b):
    require(a.scale == b.scale, "different device answers")
    t = u = rows = counts = scores = 0
    if a.t is not None:
        t = np.any(a.t != b.t, axis=-1).sum()
        u = np.any(a.u != b.u, axis=-1).sum()
    if a.counts is not None:
        totals = a.counts != b.counts
        counts = totals.sum()
        rows = totals.any(axis=1).sum()
    else:
        scores = (a.scores != b.scores).sum()
    return t, u, scores, counts, rows, (a.codes != b.codes).sum()


def _record(out, label, answer):
    path = out / "answers" / f"{label}.npz"
    answer.save(path)
    copy = Answer.read(path)
    same(answer.scores, copy.scores, "different saved scores")
    same(answer.counts, copy.counts, "different saved counts")
    same(answer.t, copy.t, "different saved T")
    same(answer.u, copy.u, "different saved U")
    return path.stat().st_size, sha256(path.read_bytes()).hexdigest()


def _binding(folder, entries):
    """Bind the schedule, paths and archive bytes. The parent commit pins this manifest."""
    paths = [(0, folder / "models.tsv")]
    paths.extend((100 * e.arm + e.seed, e.path) for e in entries if not e.failed)
    return [
        (label, path.stat().st_size, sha256(path.read_bytes()).hexdigest())
        for label, path in paths
    ]


def frozen(folder, *, seeds=train.SEEDS):
    entries = train.deployments(folder, seeds)
    expected = ["method\tbytes\tsha256"] + [
        "\t".join(map(str, row)) for row in _binding(folder, entries)
    ]
    require(
        (folder / "weights.tsv").read_text(encoding="ascii").splitlines() == expected,
        "deployment digest",
    )
    return entries


def freeze(folder, out, *, seeds=train.SEEDS):
    entries = train.deployments(folder, seeds)
    binding = _binding(folder, entries)
    out.mkdir(exist_ok=False, parents=True)
    for name in ["models.tsv", *(e.path.name for e in entries if not e.failed)]:
        (out / name).write_bytes((folder / name).read_bytes())
    tsv(out / "weights.tsv", "method bytes sha256", binding)
    frozen(out, seeds=seeds)


def _neural_pair(entry, first, q, workers, device, work, batchwork):
    # A numerical failure selects the fixed price on every row of this start.
    # A wrong archive or header is a protocol error and must abort publication.
    failed = accelerator = False
    comparison = None
    try:
        cold = from_weights(entry, first, workers, work=work)
        answer = from_weights(entry, q, workers, work=batchwork)
    except FloatingPointError:
        failed = True
        cold = _chosen(entry.fallback, 1)
        answer = _chosen(entry.fallback, len(q.x))
    if device is not None and not (failed or entry.failed):
        extra = Work()
        try:
            alt = from_weights(entry, q, workers, device, work=extra)
            comparison = (
                extra.load,
                extra.predict,
                extra.search,
                extra.select,
                *_differences(answer, alt),
            )
        except FloatingPointError:
            accelerator = True
    return cold, answer, (entry.failed, failed, accelerator), comparison


def model_digest(entries):
    """Same bytes, numeric roles and fallbacks, independent of site or row order."""
    digest = sha256()
    for e in sorted(entries, key=lambda r: (r.arm, r.seed)):
        digest.update(
            np.array(
                [e.arm, e.source, e.seed, e.rate, e.steps, e.failed, e.fallback], "<i8"
            ).tobytes()
        )
        if not e.failed:
            digest.update(sha256(e.path.read_bytes()).digest())
    return digest.hexdigest()


def drawing_digest(batch):
    digest = sha256(np.asarray(batch.ids, dtype="<u4").tobytes())
    digest.update(np.asarray(batch.grid, dtype=np.uint8).tobytes())
    return f"{len(batch.ids)} {digest.hexdigest()}"


def publish(batch, out, workers, *, entries=None, device=None, ref=None, root=None):
    """Run one cohort of forecasters and release predictions before solving the jobs.

    The CLI supplies the comparison drawings. This function can also run on the
    five published hand examples with rehearsal models and local fitting data.
    """
    require(
        sum(x is not None for x in (entries, ref, root)) == 1, "one source of answers"
    )
    require(entries is not None or device is None, "numerical device only for learners")
    if entries is not None:
        from . import neural

        neural.torch.set_num_threads(1)
        sources = sorted((100 * e.arm + e.seed, e) for e in entries)
    else:
        sources = [(i, None) for i in range(1, 15)]
    out = Path(out)
    out.mkdir(exist_ok=False, parents=True)
    (out / "answers").mkdir()
    (out / "drawings.sha256").write_text(drawing_digest(batch) + "\n", encoding="ascii")
    if entries is not None:
        source = model_digest(entries)
        (out / "deployment.sha256").write_text(source + "\n", encoding="ascii")
    start = perf_counter()
    first = Questions(batch.grid[:1])
    once = perf_counter() - start
    start = perf_counter()
    q = Questions(batch.grid)
    elapsed = perf_counter() - start
    tsv(out / "matrices.tsv", "id matrix", zip(batch.ids, q.index, strict=True))
    tsv(
        out / "geometry.tsv",
        "drawings matrices seconds",
        [(1, 1, once), (len(batch.ids), len(q.bits), elapsed)],
    )
    answers = []
    times = []
    inventory = []
    differences = []
    failures = []
    neighbors = []
    coverage = []
    for label, entry in sources:
        work = Work()
        if entry is None:
            before = perf_counter()
            cfg = ref if ref is not None else _ref(root, label)
            _cost(work, "load", before)
            cold = reference(label, first, cfg, workers, work=work)
            batchwork = Work()
            answer = reference(label, q, cfg, workers, work=batchwork)
            if answer.near is not None:
                near = answer.near
                neighbors.extend(
                    (label, *row)
                    for row in zip(
                        batch.ids,
                        near.distance,
                        near.keys,
                        near.drawings,
                        near.mass,
                        strict=True,
                    )
                )
            if answer.missing is not None:
                for m, mask in enumerate(answer.missing):
                    for radius, f, g in zip(*np.where(mask), strict=True):
                        pattern = contact.patterns(q.bits[m : m + 1])[0, radius, f, g]
                        coverage.append(
                            (
                                batch.matrix[np.flatnonzero(q.index == m)[0]],
                                radius + 1,
                                f,
                                g,
                                pattern,
                                cfg.local.substitute[radius, pattern],
                            )
                        )
        else:
            batchwork = Work()
            cold, answer, flags, delta = _neural_pair(
                entry, first, q, workers, device, work, batchwork
            )
            failures.append((label, *flags))
            if delta is not None:
                differences.append((label, *delta))
        same(cold.codes, answer.codes[:1], "cold price")
        if cold.counts is not None:
            same(cold.counts, answer.counts[:1], "cold counts")
        if cold.t is not None:
            same(cold.t, answer.t[q.index[:1]], "cold first")
            same(cold.u, answer.u[q.index[:1]], "cold terminal")
        for size, current in ((1, work), (len(q.x), batchwork)):
            times.append(
                (
                    label,
                    size,
                    workers,
                    current.load,
                    current.predict,
                    current.search,
                    current.select,
                    *current.effort,
                )
            )
        _consistency(batch, answer, label)
        size, digest = _record(out, label, answer)
        inventory.append((label, answer.scale, int(answer.t is not None), size, digest))
        answers.append(answer.codes)
        print("saved", label, len(q.x), size, flush=True)
    labels = np.array([i for i, _ in sources])
    tsv(
        out / "codes.tsv",
        "id " + " ".join(map(str, labels)),
        np.column_stack([batch.ids, *answers]),
    )
    found, choices = issued(out / "codes.tsv", batch.ids)
    same(found, labels, "different saved methods")
    same(choices, np.stack(answers), "different saved prices")
    tsv(out / "inventory.tsv", "method scale marks bytes sha256", inventory)
    tsv(
        out / "timing.tsv",
        "method drawings workers load predict search select paths classes tails pairs",
        times,
    )
    if entries is not None:
        require(source == model_digest(entries), "model changed during inference")
    if failures:
        tsv(out / "failures.tsv", "method training cpu device", failures)
    if differences:
        tsv(
            out / "devices.tsv",
            "method load predict search select first terminal scores counts rows codes",
            differences,
        )
    if entries is None:
        tsv(out / "neighbors.tsv", "method id distance keys drawings weight", neighbors)
        tsv(
            out / "missing.tsv",
            "matrix radius first second pattern substitute",
            coverage,
        )
        for i, j in [(11, 12), (13, 14)]:
            x, y = [Answer.read(out / "answers" / f"{k}.npz") for k in (i, j)]
            same(x.t, y.t, "first marks from short schedule")
            same(x.u, y.u, "terminal marks from short schedule")
            same(x.counts, y.counts, "maxima from short schedule")


def comparison():
    from .grids import make

    bank = make()
    result = bank.take(bank.fold == 3)
    same(np.bincount(result.panel), [0, 448, 1080, 432, 4320], "wrong comparison split")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("method", choices=("freeze", "learned", "references"))
    cli.add_argument(
        "source", type=Path, help="deployment directory or fitting material"
    )
    cli.add_argument("output", type=Path)
    cli.add_argument("--threads", type=int, default=1)
    cli.add_argument("--device", help="also measure disagreement with this device")
    args = cli.parse_args()
    if args.method == "freeze":
        freeze(args.source, args.output)
    elif args.method == "learned":
        publish(
            comparison(),
            args.output,
            args.threads,
            entries=frozen(args.source),
            device=args.device,
        )
    else:
        publish(
            comparison(),
            args.output,
            args.threads,
            root=args.source,
            device=args.device,
        )


if __name__ == "__main__":
    main()
