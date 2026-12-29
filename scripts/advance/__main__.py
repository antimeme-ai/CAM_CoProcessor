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
    args = parser.parse_args()
    if args.command == "fit":
        from .experiment import learn

        learn(args.base, args.output, args.workers, args.steps)


if __name__ == "__main__":
    main()
