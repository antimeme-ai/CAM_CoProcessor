"""Run the offline three-bit study in independent processes."""

import argparse
import os
from pathlib import Path


def main():
    # Set before the first NumPy import or worker startup.
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OMP_NUM_THREADS"] = "1"
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fit = commands.add_parser(
        "fit", help="fit and tune from completed fitting and tuning banks"
    )
    fit.add_argument("base", type=Path)
    fit.add_argument("output", type=Path)
    fit.add_argument("--workers", type=int, default=1)
    fit.add_argument(
        "--steps",
        type=int,
        help="reuse a measured length for the extended Direct control",
    )
    for label in ("forecast", "hybrid"):
        prediction = commands.add_parser(
            label,
            help="frozen three-bit messages"
            if label == "forecast"
            else "two-patch calculation after ordinary messages",
        )
        prediction.add_argument("base", type=Path, help="directory containing grids/")
        prediction.add_argument(
            "deploy", type=Path, help="selected deployment directory"
        )
        if label == "hybrid":
            prediction.add_argument(
                "ordinary", type=Path, help="saved ordinary forecast directory"
            )
        prediction.add_argument("output", type=Path)
        prediction.add_argument(
            "--development", action="store_true", help="worked examples only"
        )
    model = commands.add_parser(
        "export", help="write the native Joint seed 11 student and price table"
    )
    model.add_argument("deploy", type=Path)
    model.add_argument("output", type=Path)
    scoring = commands.add_parser(
        "score", help="evaluate both frozen forecasts against the held trials"
    )
    scoring.add_argument("base", type=Path, help="grids and all six outcome banks")
    scoring.add_argument("deploy", type=Path)
    scoring.add_argument("published", type=Path, help="contains ordinary/ and hybrid/")
    scoring.add_argument("output", type=Path)
    audit = commands.add_parser(
        "verify", help="compare native decisions to the first score run"
    )
    for item in ("base", "deploy", "published", "results", "output"):
        audit.add_argument(item, type=Path)
    audit.add_argument(
        "--binary", type=Path, default=Path("target/release/cam-advance")
    )
    bound = commands.add_parser(
        "bandwidth", help="retrospective common decisions and bandwidth bounds"
    )
    bound.add_argument("base", type=Path)
    bound.add_argument("output", type=Path)
    limits = commands.add_parser(
        "limits", help="verify the price symmetry and one-fewer-message costs"
    )
    limits.add_argument("base", type=Path)
    limits.add_argument("output", type=Path)
    diagnostics = commands.add_parser(
        "diagnose", help="interpret saved fitting and comparison results"
    )
    for item in ("base", "training", "published", "results", "output"):
        diagnostics.add_argument(item, type=Path)
    args = parser.parse_args()
    if args.command == "fit":
        from .experiment import learn

        learn(args.base, args.output, args.workers, args.steps)
    elif args.command == "forecast":
        from .forecast import ordinary

        ordinary(args.base, args.deploy, args.output, args.development)
    elif args.command == "hybrid":
        from .forecast import hybrid

        hybrid(args.base, args.deploy, args.ordinary, args.output, args.development)
    elif args.command == "score":
        from .evaluation import scoring

        scoring(args.base, args.deploy, args.published, args.output)
    elif args.command == "verify":
        from .replay import verify

        verify(
            args.base,
            args.deploy,
            args.published,
            args.results,
            args.output,
            args.binary,
        )
    elif args.command == "bandwidth":
        from .bandwidth import analyze

        analyze(args.base, args.output)
    elif args.command == "limits":
        from .limits import certify

        certify(args.base, args.output)
    elif args.command == "diagnose":
        from .diagnostics import diagnose

        diagnose(args.base, args.training, args.published, args.results, args.output)
    elif args.command == "export":
        from .forecast import export

        export(args.deploy, args.output)


if __name__ == "__main__":
    main()
