"""Package the local solver and the experiment in a single document."""

import base64
import os
import subprocess
from argparse import ArgumentParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "docs/results/advance/lab.html"
PLATFORM = "wasm32-wasip1"


def physical_source():
    commands = (OUT.parent / "commands.bin").read_bytes()
    if len(commands) != 672 * 70:
        raise ValueError("first command table")
    return (
        (HERE / "physical.js")
        .read_text()
        .replace("@FIRST@", base64.b64encode(commands).decode("ascii"))
    )


def compile_wasm(binary="cam-advance"):
    if binary not in ("cam-advance", "cam-marks"):
        raise ValueError("unknown WASI binary")
    target = ROOT / "target/web"
    sysroot = subprocess.check_output(
        ["rustc", "--print", "sysroot"], text=True, cwd=ROOT
    ).strip()
    options = [
        f"--remap-path-prefix={ROOT}=.",
        f"--remap-path-prefix={sysroot}=rust",
        "-Cstrip=symbols",
        "-Copt-level=3",
        "-Ccodegen-units=1",
    ]
    env = dict(os.environ)
    env["CARGO_ENCODED_RUSTFLAGS"] = "\x1f".join(options)
    env["CARGO_TARGET_DIR"] = str(target)
    subprocess.run(
        [
            "cargo",
            "build",
            "--locked",
            "--release",
            "--target",
            PLATFORM,
            "--bin",
            binary,
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )
    data = (target / PLATFORM / f"release/{binary}.wasm").read_bytes()
    if any(os.fsencode(s) in data for s in (ROOT, sysroot, Path.home())):
        raise ValueError("remap local paths before packaging")
    for name in ("311.bin", "geometry.bin"):
        if data.count((OUT.parent / name).read_bytes()) != int(binary == "cam-advance"):
            raise ValueError("embedded forecast resource mismatch")
    return data


def package(wasm):
    page = (HERE / "template.html").read_text()
    for token, value in [
        ("STYLE", (HERE / "lab.css").read_text()),
        ("WORKER", (HERE / "worker.js").read_text()),
        ("BINARY", base64.b64encode(wasm).decode("ascii")),
        (
            "PROGRAM",
            physical_source()
            + "\n".join(
                (HERE / f"{s}.js").read_text() for s in ("data", "grid", "app")
            ),
        ),
    ]:
        key = f"@{token}@"
        if page.count(key) != 1 or "</script" in value or "</style" in value:
            raise ValueError(f"invalid inline {token}")
        page = page.replace(key, value)
    return page.encode()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, nargs="?", default=OUT)
    options = parser.parse_args()
    wasm = compile_wasm()
    page = package(wasm)
    options.destination.write_bytes(page)
    print(f"{len(wasm):,} bytes WebAssembly, {len(page):,} bytes total")


if __name__ == "__main__":
    main()
