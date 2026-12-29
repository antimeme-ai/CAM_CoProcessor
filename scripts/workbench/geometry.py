"""Make an integer geometry reference with the multiplicity of each tie."""

import struct
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

import numpy as np

from scripts.advance.data import require, same
from scripts.advance.fit import Bundle

BASE = Path(__file__).resolve().parents[2] / "docs/results/advance"


def pack(path):
    digest = next(
        row.split()[0]
        for row in (BASE / "ordinary/deployment.txt").read_text().splitlines()
        if row.split()[1] == "prices.npz"
    )
    require(
        sha256(path.read_bytes()).hexdigest() == digest,
        "expected original fitting deployment",
    )
    fit = Bundle.load(path)
    prices = np.frombuffer(
        (BASE / "311.bin").read_bytes(), dtype="<u4", offset=44, count=8 * 13
    ).reshape(8, 13)
    same(
        prices,
        np.column_stack((fit.rows.n, fit.rows.h)),
        "price dictionary disagreement",
    )
    features, idx, count = np.unique(
        fit.features, axis=0, return_inverse=True, return_counts=True
    )
    total = np.zeros((len(features), 12), dtype=np.int64)
    np.add.at(total, idx.ravel(), fit.loss)
    packed = np.column_stack((count, total))
    coefficients = np.column_stack((fit.c, fit.u))
    require(
        features.shape == (576, 98) and len(idx) == 1532 and features.max() <= 255,
        "unexpected descriptor size",
    )
    require(packed.max() <= 65535 and coefficients.max() <= 65535, "overflow")
    # Row counts and reductions are packed alongside the corresponding descriptor.
    data = bytearray(struct.pack("<8sHH", b"CAMGEO01", len(features), len(idx)))
    data.extend(coefficients.astype("<u2").tobytes())
    for x, r in zip(features.astype("u1"), packed.astype("<u2"), strict=True):
        data.extend(x.tobytes())
        data.extend(r.tobytes())
    return bytes(data)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("prices", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    resource = pack(args.prices)
    with args.output.open("xb") as f:
        f.write(resource)
