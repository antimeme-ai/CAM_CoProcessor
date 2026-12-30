# 46 · Prices and fitting material

**Accept the corrected [values](../../scripts/marks/value.py) and [material builder](../../scripts/marks/material.py).** I used the earlier fitting A bank, published hand examples, synthetic scores and the new fitting and tuning folds. Comparison work was restricted to the input-only geometry checks in the [current tests](../../tests/test_marks_values.py). I computed no comparison transitions or outcomes.

## Findings and rechecks

- On the first two hand drawings, `Local.answers(bits,t[:1])` broadcast the missing second record. A signed −1 at `t[0,0,0,3]` silently selected depth 16, changing 30 fields. The first terminal tuple went from (0,0,1,1) to (0,0,16,16). Both inputs now fail the mark check.
- An unsigned 64-bit scale of 1,024 promoted projected values to floats. Signed accumulation now holds. Seven identical float32 scores of 0.1 formerly normalized to seven −1s. Centering in float64 relative to the first score now rejects the zero spread.
- The sample reader accepted vanished demands, negative features and an unused duplicate matrix. It now rejects each. A full count of 257 now fails before conversion to a byte. A clean material import also leaves the earlier aggregate price table unloaded. All 12 [value](../../tests/test_marks_values.py) and [material](../../tests/test_marks_material.py) tests passed with the earlier projection check enabled.

## Independent checks

- I decoded partitions directly from each earlier A row and broke ties by the physical order. The 5,376 selected trees earned current totals of 1,214, 1,196, 1,498, 1,498, 1,451, 1,198 and 1,450 in active code order. Leaf visits for 6 and 96 both equal (0,90,47,0,76,0,77). Zero and each single-support basis vector agreed with direct leaf sums at both scales.
- All three distances agreed with uncompressed weighted sums on 21 tuning inputs with synthetic scores. The all-tied stress case totals 2,208,301,056 per column. The 254 Direct inputs contain the ordered bits, caps and demands. Only the alternate geometry lookup adds the wide-dwell bit.
- Fitting the local table on each of Near, Far and Base separately and querying all three gave 903,168 terminal tuples. A literal six-bit comparison, then the hand depth law, reproduced every answer including 27 substitutions with six distance ties.
- I guarded each call to the builder against the corresponding fold's exact IDs. The two archives preserved all caps, demands, indexed bits, geometric features and weights. Fitting used 4,744 drawings, 50 matrices and mass 179,712. Tuning used 1,452, 18 and 124,416. Only matrices 76–78 overlap. Only fitting marks were saved. Removing reuse on 53 fitting and 17 tuning drawings in reversed order preserved every restricted count.

## Integration checks

At the training entry, bind the three cached files to their intended folds and require the fitting and mark matrices to match in order. A valid sample file alone does not identify a split. Use the fixed weighted code on exact-lookup misses. The shared nearest function also returns a candidate for nonzero distance. Charge calibration reading once when combining both rows of the preparation timing table.
