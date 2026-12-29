"""Run offline on verified NIST deposit files, with optional stationary impacts."""

import argparse
import sys
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from .evidence import CONFIG_CUT, IMPACTS, read_forces, read_impacts
from .report import report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--impacts", action="store_true", help="Include the stationary H1 comparison.")
    parser.add_argument("--tables", type=Path, metavar="DIR", help="Write derived TSV tables.")
    args = parser.parse_args(argv)
    from scripts.corpus import verified_path

    ids = [i for pair in CONFIG_CUT.values() for i in pair]
    if args.impacts:
        ids.extend(IMPACTS.values())
    try:
        paths = {i: verified_path(i) for i in ids}
        readings = read_forces(paths)
        impacts = read_impacts(paths) if args.impacts else {}
        report(readings, impacts, args.tables)
    except (ValueError, OSError, BadZipFile, ParseError, KeyError) as error:
        print(f"Force replay failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
