# 0019 · 2026-12-29 · What another first choice could achieve

The [study](../papers/frumentarii/12_contingent.md) and [ledger](../papers/manifests/12_contingent.tsv) add 19 primary papers and eight pinned reference repositories, 44,161,576 bytes. I checked for duplicate objects across the ledgers, verified the originals and extracted all eight source trees for reading only. No acquired code ran. The source notices, particularly DESPOT's mixed terms and SS-Replan's missing root license, need separate review for reuse.

The question is how much a better decision could achieve while sharing the same information. I enumerated all legal depth requests and probe sites on a 5 × 5 task under the eight bodies. The immediate work maximizer completed six cases by the second decision. Two alternatives completed all eight. A clairvoyant continuation after the first cut would miss the difference.

I swept the target depth from 1 through 16. For each target I tested relaxed one-, two- and three-body problems as upper bounds. At depth 1 all pairs could succeed, yet no policy could finish all eight. A separate calculation reproduced the counts using only the common inner depth and the observation partition. For each first request, group the bodies by that depth, try every jointly legal second depth within each group and sum each group's largest success count. A probe cannot improve physical depth in this family. The endpoint reveals whether the cross is complete. These simplifications do not hold for arbitrary goals.

The candidate experiment gives each action-ordering rule the same transition budget. Measure the gap between the number of finishes under a checked policy and a proven upper bound at interruption. Preserve hard material limits, the paid interaction cap and the distinction between physical success and justified finish. Use the small examples as test oracles. No result here uses the held-out inspection measurements.

```sh
python3 -m scripts.corpus verify --lane 12
```

On a fresh restoration, `python3 -m scripts.corpus extract --lane 12` creates the source trees. Existing trees are left in place.
