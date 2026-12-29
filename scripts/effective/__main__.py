"""Reproduce the tolerance intervention study."""

import argparse
import os
from pathlib import Path

from . import census


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = parser.add_subparsers(dest="task", required=True)
    c = tasks.add_parser("census")
    c.add_argument("root", type=Path, help="Advance directory containing grids/")
    c.add_argument("output", type=Path, help="new directory for numerical results")
    c.add_argument("--workers", type=int, default=1)
    c.add_argument(
        "--exe",
        type=Path,
        default=Path(os.environ.get("CARGO_TARGET_DIR", "target"))
        / "release/cam-advance",
    )

    s = tasks.add_parser("score")
    s.add_argument(
        "root", type=Path, help="Advance directory containing grids/ and compare/"
    )
    s.add_argument("census", type=Path, help="numerical census results")
    s.add_argument("output", type=Path, help="new directory for physical effects")
    s.add_argument(
        "--exe",
        type=Path,
        default=Path(os.environ.get("CARGO_TARGET_DIR", "target"))
        / "release/cam-advance",
    )
    args = parser.parse_args()
    if args.task == "score":
        from .outcomes import score

        return score(args.root, args.census, args.output, args.exe)

    census.run(args.root, args.output, args.exe, args.workers)


if __name__ == "__main__":
    main()
