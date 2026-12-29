# Research material

The [tab-separated source ledgers](papers/manifests/) are the acquisition manifest. Each numeric ID identifies one retained original. Each row gives source, edition or commit, observed terms, acquisition date in UTC, download URL, local path, size in bytes and SHA-256. Names, titles and external IDs are properties. Read the upstream terms for the actual artifact, including restrictions on code, data, models and redistribution. An unknown license gives no affirmative grant.

Third-party material stays out of Git. PDF originals live in `papers/pdfs/`. Other originals go in `quarantine/`. Extracted source trees belong under `quarantine/src/<id>/`. Preserve integrity of the original archives. Download only sources whose terms you accept. Do not execute acquired scripts, load untrusted serialized objects, enable macros or send sample machine programs to equipment.

For one artifact, read the URL and expected size and digest from its row. For example, from the project root on a POSIX host with curl and sha256sum, download paper 5001 into a fresh temporary directory for inspection.

```sh
set -eu
d=$(mktemp -d)
record=$(awk -F '\t' '$1 == 5001' papers/manifests/05_jepa_control.tsv)
url=$(printf '%s\n' "$record" | cut -f8)
digest=$(printf '%s\n' "$record" | cut -f11)
curl --proto '=https' -fLsS "$url" -o "$d/5001.pdf"
printf '%s  %s\n' "$digest" "$d/5001.pdf" | sha256sum -c -
```

A different digest is a different artifact. Keep it separate while investigating. Some archives can be repackaged upstream even when a commit or DOI stays the same.
