# Restore research material

The [source ledgers](papers/manifests/) are the acquisition manifest. Each numeric ID identifies an original. A row gives the source, edition or commit, observed terms, acquisition date in UTC, download URL, local path, size in bytes and SHA-256. Names, titles and external IDs are properties. Review each artifact's upstream terms, including restrictions on code, data, models and redistribution. An unknown license gives no affirmative grant.

Third-party material stays out of Git. The [evidence index](papers/README.md) explains what each study used. PDF originals live in `papers/pdfs/`. Other originals go in `quarantine/`. The restorer makes reading copies of source snapshots under `quarantine/src/<id>/`. Do not execute acquired scripts, load untrusted serialized objects, enable macros or send sample machine programs to equipment.

## Choose a subset

Use Python 3.11+ and curl on a POSIX host. From the project root, inspect the records and fetch the 278 kB inspection data, the direct CNC paper and a small source snapshot. The ledger contains each exact URL, size and digest.

```sh
python3 -m scripts.corpus list 2302 5001 10101
python3 -m scripts.corpus fetch 2302 5001 10101
python3 -m scripts.corpus verify 2302 5001 10101
python3 -m scripts.corpus extract 10101
```

`list` with no selector shows the whole collection. Use `--lane 6` for one study or `--all` for every study. For example, `python3 -m scripts.corpus fetch --lane 6` retrieves just the foundation study. Pass `--root DIR` to any transfer, verification or extraction command for a separate mirror. The experiments themselves check originals at the project-relative paths in the manifest.

## Entire acquisition

Allow around 52 GB of downloads plus 11 GB of extracted source and additional working space. The large machining datasets stay archived. Check the [acquisition gaps](SHOPPING_LIST.md) and select only sources whose terms you accept.

```sh
python3 -m scripts.corpus fetch --all
python3 -m scripts.corpus verify --all
python3 -m scripts.corpus extract --all
```

The [utility](scripts/corpus.py) verifies local hits without network access, fetches only missing originals and checks the byte count and hash before installing. Extraction reads only verified repository archives. It copies regular files without executable permissions, omits links, nested Git metadata and filesystem detritus, and leaves each original unchanged. Existing extraction directories are left alone and reported as failures. Submodules and external model weights are separate acquisitions.

On any failure the command identifies the affected IDs and returns a nonzero status. A different digest is a different artifact. A service can repackage a release, change metadata, restrict access or remove files. Preserve the mismatch separately while investigating. If a valid original is available locally, place it at the exact manifest path and use `verify`. A successful digest check authenticates agreement with the retained bytes. It cannot resolve the sign of a label, the meaning of a sensor channel or a missing association.
