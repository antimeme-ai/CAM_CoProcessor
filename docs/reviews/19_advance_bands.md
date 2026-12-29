# Advance geometry export · code review

**No outstanding geometry or split defect.** I checked the [generator](../../src/bin/cam-advance/goals.rs) and [command](../../src/bin/cam-advance/main.rs) against [phase 1](../ADVANCE_PLAN.md#1--make-the-tasks-without-their-answers). No search or prediction entered the review.

I enumerated the descriptors independently and constructed each permitted region by squared distance to its seeds. All 4,815 index rows and 2,166,750 interleaved band bytes matched the original export. A fresh export matched byte for byte. The reserved quartet is outside fitting. The 96 reduced witnesses map to ordinary ID runs starting at 3921, 4305 and 4689. The 15/16 controls share a parent and both have variant zero. Use the goal ID to identify a row, or parent and demand within that challenge.

With the witness included, all 4,815 grids remain distinct under translation and the eight square symmetries. I separated work patches by flood fill. Independent component normalization and exchange gave the [expected partial matches](17_advance_geometry.md#which-placements-repeat), 84 pairs before reservation and 83 after. The distinct work classes for A and B were 744 and 1,485 in fit, 192 and 378 in tune, 564 and 1,122 in comparison.

The original challenge tests could overlook missing work sites. The [revised tests](../../tests/test_advance_bands.py) compare whole grids and metadata. All four passed. I independently checked that they reject each of five changes in isolation.

- Remove (12,2) from 7001.
- Lower the requirement at (13,5) on 8001 to 1.
- Remove optional center (12,4) from 8003.
- Exchange the fold labels of 6001 and 7001, preserving counts.
- Make 6002 its own parent.

The command rejected writing into an existing directory and preserved both files. Under a forced file-size limit it exited with failure and left a partial directory. Consumers should check command success, expected IDs and exact byte length before reading any bands.
