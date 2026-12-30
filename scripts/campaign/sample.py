"""Export first balanced, 512 starts, first log and first training start."""

import argparse
from hashlib import sha256
from pathlib import Path

from . import portable, records, sealed
from .registry import FEES


def _index(file):
    digest = records.stamp(*file.fields()).tobytes().hex()
    paid = records.stamp(file.log).tobytes().hex()
    root = file.root.tobytes().hex()
    rows = []
    for i, method in enumerate(file.methods):
        for j, fee in enumerate(FEES):
            action = sha256(file.code[j, i].tobytes()).hexdigest()
            rows.append((*file.header[1:], method, fee, root, paid, digest, action))
    return rows


def _text(rows):
    columns = (
        "split family task repeat start budget fit strength setting valid method fee "
        "release log package action_sha256"
    )
    return (
        "\t".join(columns.split())
        + "\n"
        + "".join("\t".join(str(v) for v in x) + "\n" for x in rows)
    )


def export(inputs, issued, root, panel, expected):
    if not expected:
        raise ValueError("published release checksum required")
    ledger = sealed.Ledger.open(issued, panel, expected)
    job = records.Job(panel, 512, 0)
    saved = sealed.Saved.open(inputs, issued, job, ledger)
    root.mkdir(exist_ok=False, parents=True)
    records_out = []
    for k in portable.KEYS:
        file = portable.File.select(saved, ledger, k)
        path = root / f"{k}.npz"
        tag = file.save(path)
        written = portable.File.open(path, tag)
        records_out.extend(_index(written))
    with (root / "index.tsv").open("x", encoding="ascii") as f:
        f.write(_text(records_out))
    print("packages", len(portable.KEYS), "priced policies", len(records_out))


def open_all(root, expected, *, index_sha256=None):
    """Check all independent examples against the same published index."""
    index = (root / "index.tsv").read_bytes()
    if index_sha256 is not None and sha256(index).hexdigest() != index_sha256:
        raise ValueError("unrecognized sample index")
    actions = {}
    paid = {}
    rows = []
    labels = None
    for k in portable.KEYS:
        file = portable.File.open(root / f"{k}.npz")
        model = file.controller()
        if file.header[7] != k or file.root.tobytes().hex() != expected:
            raise ValueError("unexpected controller or release")
        address = file.header[1:7]
        if labels is None:
            labels = address
        records.same(labels, address)
        # Repeated sources must agree even if the fits use only grouped counts.
        records.same(paid.setdefault(model.model.source, file.log), file.log)
        rows.extend(_index(file))
        for x in model.methods:
            actions[x.key] = tuple(model.get(x.key, f) for f in FEES)
    full = paid[1]
    for log in paid.values():
        records.same(full[..., 0], log[..., 0])
        observed = log[..., 1] > 0
        records.same(full[observed], log[observed])
    if index != _text(rows).encode("ascii"):
        raise ValueError("sample index disagrees with packages")
    return actions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("issued", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("--panel", type=int, choices=(0, 1, 2), required=True)
    parser.add_argument("--expected", required=True)
    args = parser.parse_args()
    export(**vars(args))
    open_all(args.root, args.expected)
    print("index sha256", sha256((args.root / "index.tsv").read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
