"""Run the fixed A development check or the complete A-to-B experiment."""

import argparse
import sys
from pathlib import Path
from zipfile import BadZipFile

from .data import Exposure, load
from .experiment import evaluate
from .report import render, write


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--dev", action="store_true", help="use only A, hold out block 7–9")
    cli.add_argument("--tables", type=Path, help="directory for four result tables")
    args = cli.parse_args(argv)
    try:
        train, test = load(args.dev)
        print(
            "A development" if args.dev else "A → B",
            f"  {len(train)} training and {len(test)} held-out catalogues",
            flush=True,
        )
        studies = []
        for exposure in Exposure:
            study = evaluate(train, test, exposure)
            print(render(study), flush=True)
            for issue in study.errors:
                print(issue, file=sys.stderr)
            studies.append(study)
        if args.tables is not None:
            write(studies, args.tables)
    except (OSError, ValueError, BadZipFile, ArithmeticError) as exc:
        cli.error(str(exc))
    failed = any(s.errors or s.failures() for s in studies)
    if not args.dev:
        if not failed and studies[0].passed():
            print("The full-exposure screening rule supports a follow-up trial.")
        else:
            print("The screening rule does not support promoting the joint objective.")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
