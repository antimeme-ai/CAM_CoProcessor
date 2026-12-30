"""Compile both local searches and embed the published numerical experiment."""

import base64
import subprocess
import zlib
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from scripts.workbench import build

from . import commands, payload

HERE = Path(__file__).resolve().parent
OUT = commands.OUT.with_name("lab.html")


def package(data):
    if sha256(data).hexdigest() != payload.IDENTITY:
        raise ValueError("different numerical release")
    programs = [build.physical_source()]
    for name in ("commands", "archive", "menu", "branch", "drawing", "display", "app"):
        programs.append((HERE / f"{name}.js").read_text())
    page = (HERE / "template.html").read_text()

    def b64(data):
        return base64.b64encode(data).decode("ascii")

    for name, content in [
        ("STYLE", (HERE / "lab.css").read_text()),
        ("WORKER", (build.HERE / "worker.js").read_text()),
        ("PHYSICAL", b64(build.compile_wasm("cam-advance"))),
        ("MENU", b64(build.compile_wasm("cam-marks"))),
        ("DATA_ID", payload.IDENTITY),
        ("DATA", b64(zlib.compress(data, 9))),
        ("CHECK_ID", commands.IDENTITY),
        ("CHECK", b64(zlib.compress(commands.read(), 9))),
        ("PROGRAM", "\n".join(programs)),
    ]:
        key = f"@{name}@"
        if (
            page.count(key) != 1
            or "</script" in content.lower()
            or "</style" in content.lower()
        ):
            raise ValueError(f"invalid inline {name}")
        page = page.replace(key, content)
    return page.encode()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, nargs="?", default=OUT)
    parser.add_argument("--threads", type=int, default=6)
    parser.add_argument(
        "--prepared",
        type=Path,
        help="reuse independently checked CAMONE01 bytes for local page work",
    )
    options = parser.parse_args()
    if options.prepared:
        raw = options.prepared.read_bytes()
    else:
        subprocess.run(
            ["cargo", "build", "--locked", "--release", "--bin", "cam-marks"],
            cwd=build.ROOT,
            check=True,
        )
        raw = payload.prepare(threads=options.threads)
    page = package(raw)
    options.destination.write_bytes(page)
    print(f"{len(page):,} bytes including the forecasts and both WebAssembly programs")


if __name__ == "__main__":
    main()
