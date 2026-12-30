# 0163 · Comparison acquisition and issuance

## Plan

Start from [ab3c135](https://github.com/antimeme-ai/CAM_CoProcessor/commit/ab3c135d379f578101ee44da1f2b244ba0f064df) after verifying the published head. Use the [comparison commands](../docs/CAMPAIGN_RUN.md#run-the-comparison) on 96 tasks in each family. Use the verified acquisition implementation for 2,359,296 starts per schedule, all six rules and three nested budgets. Check for duplicate tasks and disagreements with acquisition outcomes. Pass only the paid directory to fitting. Use eight CPU workers and one local accelerator. Hold settings fixed. Include failures, avoid selection by physical outcome, issue both fees and verify in a separate process.

Check total counts and addresses, record any failures and device changes, and publish the exact issued ledger with its numerical release checksum before running any population evaluation. Any bug affecting a delivered forecast or its decision requires an explicit new release before scoring. The standard deployment example remains the first balanced acquisition of 512, first start. Keep retrospective demonstrations separate.

## Issuance

There were no repeated tasks up to permutation, including against the development tasks and study examples. Six schedules completed 14,155,776 physical campaigns from 2,359,296 shared starts. The learning jobs took the paid directory as input. They used 576 logs for each of the three budgets and the specified subset of crossed controls at 512. The 48 blocks contain 66,816 classical fits and 50,112 neural fits. The [ledger](../docs/results/campaign/release.tsv) covers 465,408 price-specific policies and 132,641,280 one-byte entries. No fit failed. No entry changed when the neural models moved from the training device to the retained CPU forecasts. Unfitted evaluation controls are outside this count.

Issued numerical checksum

```
70dfb212a883cd4754019acb7e7d13859dc64a05f14721ea44abefc5ac1d1aac
```

To verify the published ledger with just Python, hash the headers, totals and ordered block checksums as three numeric arrays, including their types and dimensions. Checking the underlying forecasts and decisions requires [repeating the numerical release](../docs/CAMPAIGN_RUN.md#run-the-comparison).

```python
import csv
from hashlib import sha256
from struct import pack

with open("docs/results/campaign/release.tsv", encoding="ascii") as f:
    rows = list(csv.reader(f, delimiter="\t"))[1:]
assert [tuple(map(int, r[:3])) for r in rows] == [
    (1, n, k) for n in (64, 512, 4096) for k in range(16)
]
h = sha256()
for a, b in [(0, 3), (3, 8)]:
    h.update(b"<i8\0" + pack("<QQQ", 2, 48, b-a))
    for r in rows:
        h.update(pack("<" + "q" * (b-a), *map(int, r[a:b])))
h.update(b"|u1\0" + pack("<QQQ", 2, 48, 32))
for r in rows:
    h.update(bytes.fromhex(r[-1]))
print(h.hexdigest())
```

The separate verification repeated all releases from the fitted records. The numerical arrays, 48 block fingerprints, policy bytes, counts and final checksum agreed. I also ran the independent ledger calculation above. No comparison score has been computed at this point.
