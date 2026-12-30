"""Fit one physical predictor or ask a saved model about a drawing."""

import argparse
from hashlib import sha256
from pathlib import Path

import numpy as np

from scripts.advance.data import MASKS, locate, require

from . import calibration, contact, forecast, grids, train
from .geometry import compile_grid
from .material import Marks, matrices
from .value import ACTIVE, BASE

ROOT = BASE / "marks"


def read(path):
    """One integer lower and upper limit per site, row major. Never narrow on read."""
    rows = Path(path).read_text(encoding="ascii").splitlines()
    require(len(rows) == 225, "expected 225 pairs of limits")
    bands = []
    for line in rows:
        parts = line.split()
        require(
            len(parts) == 2 and all(x.isdigit() and int(x) <= 16 for x in parts),
            "expected integer limits between 0 and 16",
        )
        bands.append([int(x) for x in parts])
    return forecast.Questions(np.array([bands], np.uint8))


def drawing(number):
    data = grids.make()
    return forecast.Questions(data.grid[locate(data.ids, [number])])


def measured(q):
    return forecast.reference(11, q, forecast.references(methods=[11]), 1)


def proposed(t, u, first, last):
    """One row per registration. F and G are 1-based small-menu cut numbers."""
    require(1 <= first <= 112 and 1 <= last <= 112, "choose two cuts in 1..112")
    require(len(t) == len(u) == 1, "one drawing")
    f, g = first - 1, last - 1
    earlier = t[0, :, f]
    return np.column_stack(
        (
            np.arange(1, 9),
            earlier[:, [0, 1, 3 + f // 16, 10 + g // 16, 3 + g // 16]],
            u[0, :, f, g],
        )
    )


def targets():
    """Only the fitting drawings and the public direct transcript. No executable."""
    catalogue = grids.make()
    grids_fit = catalogue.grid[catalogue.fold == 1]
    bits, _ = matrices(compile_grid(grids_fit).bits)
    t, u = contact.calibrated(bits, calibration.load(ROOT / "calibration"))
    digest = sha256()
    for a in (bits, t, u):
        digest.update(a.tobytes())
    require(digest.hexdigest() == train.SOURCES[2][2], "different fitting material")
    return Marks(bits, t, u)


def refit(m, dep, folder, device, graph, *, encoder_steps=train.SEQUENCE[0]):
    """Rebuild one physical deployment with its already selected schedule."""
    from . import neural as net

    require(
        not dep.failed and 1 <= dep.source <= 4, "choose an available physical model"
    )
    folder.mkdir(exist_ok=False, parents=True)
    stats = []
    encoder = None
    if dep.source <= 3:
        encoder, stat = net.fit_encoder(
            m.bits, m.t, m.u, dep.seed, device, encoder_steps, graph=graph
        )
        stats.append(stat)
        net.save(folder / "encoder.npz", encoder)
        encoder = net.load(folder / "encoder.npz")
    model, stat = net.fit_dynamics(
        dep.source,
        m.bits,
        m.t,
        m.u,
        dep.seed,
        train.ETA[dep.rate],
        encoder,
        device,
        dep.steps,
        graph=graph,
    )
    path = folder / f"{100 * dep.arm + dep.seed}.npz"
    net.save(path, model)
    return path, [*stats, stat]


def _pick(method):
    for dep in forecast.frozen(ROOT / "deploy"):
        if 100 * dep.arm + dep.seed == method:
            return dep
    raise ValueError("unknown deployment number")


def _table(t, u, pair, *, learned=True):
    print("Illustrative cuts before admission", *pair)
    if learned:
        print(
            "The continuation uses internal memory. First depths are decoded separately."
        )
    print("member  H1 L1 read1  old_min old_end  H2 L2 min2 read2")
    for row in proposed(t, u, *pair):
        print("  ".join(f"{i:4d}" for i in row))


def _fit(args, q):
    from . import neural as net

    dep = _pick(args.method)
    print(
        "torch",
        net.torch.__version__,
        "device",
        args.device,
        "graph",
        args.graph,
        flush=True,
    )
    if args.device.startswith("cuda"):
        print(net.torch.cuda.get_device_name(args.device), flush=True)
    path, stats = refit(targets(), dep, args.folder, args.device, args.graph)
    for s in stats:
        print("steps", s.steps, "seconds", round(s.seconds, 3), "mean losses", *s.mean)
    print("saved", path, "archive matches", path.read_bytes() == dep.path.read_bytes())
    # Compare predictions on one example only. Neither predictor can correct the other.
    t, u = net.predict(net.load(path), q.bits)
    a, b = net.predict(net.load(dep.path), q.bits)
    print("different first records", np.any(t != a, axis=-1).sum(), "of", t.size // 17)
    print("different final records", np.any(u != b, axis=-1).sum(), "of", u.size // 4)
    _table(t, u, args.cuts)


def _show(args, q):
    if args.calibrated:
        a = measured(q)
    elif args.weights:
        from . import neural

        a = forecast.learned(neural.load(args.weights), q, 1)
    else:
        dep = _pick(args.method)
        if dep.failed:
            print("training failure, using fixed fallback")
        try:
            a = forecast.from_weights(dep, q, 1)
        except FloatingPointError:
            print("numerical failure on this drawing, using fixed fallback")
            a = forecast._chosen(dep.fallback, 1)
    if a.t is not None:
        _table(a.t, a.u, args.cuts, learned=not args.calibrated)
        print(
            "The message considers the whole small menu. The displayed cuts do not restrict it."
        )
    if a.counts is not None:
        print("support mask    ", *MASKS)
        print("count numerators", *a.counts[0], "divisor", a.scale)
    print("active codes    ", *(f"{i:03b}" for i in ACTIVE))
    if a.scale:
        print("fitting score numerators", *a.scores[0], "divisor", a.scale)
    else:
        print("decision scores (arbitrary units)", *a.scores[0])
    print("message to planner", f"{a.codes[0]:03b}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fit = commands.add_parser("fit", help="refit one deployed dynamics network")
    fit.add_argument("folder", type=Path)
    fit.add_argument("--device", default="cpu")
    fit.add_argument("--graph", action="store_true")
    fit.add_argument("--method", type=int, default=111)
    show = commands.add_parser("show", help="price a drawing in simulation")
    source = show.add_mutually_exclusive_group()
    source.add_argument("--calibrated", action="store_true")
    source.add_argument("--weights", type=Path)
    source.add_argument("--method", type=int, default=111)
    for command in (fit, show):
        data = command.add_mutually_exclusive_group()
        data.add_argument("--drawing", type=int, default=9003)
        data.add_argument("--bands", type=Path)
        command.add_argument(
            "--cuts", type=int, nargs=2, default=(37, 82), metavar=("F", "G")
        )
    args = parser.parse_args()
    require(all(1 <= k <= 112 for k in args.cuts), "cut numbers must be in 1..112")
    if not getattr(args, "calibrated", False):
        import torch

        torch.set_num_threads(1)
    q = read(args.bands) if args.bands else drawing(args.drawing)
    print("required sites", *q.c.sites[0], "demands", *q.needs[0])
    if args.command == "fit":
        _fit(args, q)
    else:
        _show(args, q)


if __name__ == "__main__":
    main()
