# 35 · What makes a contact unfamiliar?

A whole new drawing can present an entirely familiar set of local prediction problems. **Reserve three local contact patterns**, along with every drawing on which any of them occurs. Include a separate test where the placements of the markers stay familiar but the work shape changes. These test different claims about transfer.

This is an input study. I enumerated paths, permissions and relative positions. I did not generate the physical outcomes, train a model or select a layout by its effect on declarations.

## What must be new?

Use the [seven paths of Study 34](34_forecasting_marks.md#a-small-menu-with-an-exact-answer). From the high and low required sites alone, obtain the witness, two sets of dwells and two sweeps. For each radius form a matrix with seven rows, one per possible first cut. Each row says which of the three probe sites the cut covers, which of seven future endpoints it covers, and which of seven future footprints fit inside its mark. Use first the high marker, then the low marker, then the witness probe. All path indices below start at zero.

For a first cut F, second cut G and fixed radius, six bits give the complete *local* geometry for transferring the two required depths, computing the minimum before G and recovering the endpoint sample. In order they are

1. F covers the high marker, F covers the low marker.
2. G covers the high marker, G covers the low marker.
3. The last center of G lies in F, all of G lies in F.

The depths require a contact response too. For a first floor y and second floor q, the last two bits respectively preserve y at the sample and supply y to the second floor calculation. The required depths are maxima over the marks covering each site. This description concerns one two-cut query. Computing the physical permissions still needs the two caps, and other continuations and probes enter the decision.

Out of 7,448 such queries before depth choices, **2,305 cover the endpoint without covering the entire next footprint**. There are also 1,672 full containments and 3,471 with the endpoint outside. Only 41 distinct six-bit patterns occur. The last seven entries of a single row also encode the first path slot completely. Removing an explicit slot index cannot establish that the model forgot which stroke it used.

### One degree of freedom in the previous surface

On [Plus](29_which_questions.md#three-drawings) start with body 7 known. Ask for the central dwell H at 3 or the sweep N → H at 3. Either reads 2. Compare the 17 actual mark depths in the order above. **Two entries differ together.** The minima for the next dwell N and for the sweep itself (zero-based entries 11 and 13) are both 0 after H and both 2 after the sweep. For the dwell query just the first of those two entries matters. The endpoint at N is already at 2 in both cases. Calling for N at 8 gives floors 5 and 6 against ceiling 5. The first is legal. The second must be refused.

Conversely, try the offset N or the sweep N → H at 5 on support 17. Follow with the low center at 2. The second minimum is zero in both cases. The new floor is 2. The replies on narrow and wide members are (2,5) after N and (5,5) after the sweep. Only the wide member meets the requirements, so only the first history permits that member to declare. An exact endpoint test cannot replace the minimum test, or vice versa.

## What can be held out?

I repeated the [placement screen](34_forecasting_marks.md#generate-unseen-contact-relations) by indexing the [actual segment footprints](../../scripts/advance/footprints.py). Of 1,000 placements, 811 give distinct marker locations, seven different paths and tip changes clear of both markers. Group by the entire ordered pair of 7 × 17 binary matrices. Keep the two widths together. Set aside the three signatures of Near, Far and Base/Plus/Shifted, which account for 469 of these placements.

For each remaining signature keep its lexicographically first pair of row-major marker numbers. Use all 32 siblings from Study 34. This gives **76 signatures, 2,432 drawings and 2,432 distinct reduced drawings**. The high extensions occupy either of two locations and each low-side limit is applied after drawing all discs. When the tip lies in the high region, its lowered ceiling can defeat a demand. Keep those cases. The transformation tightens 2,171 ceilings on 788 drawings. 279 have a demand above the contact bound. They are useful checks against false confidence.

Ignoring heights and removing the witness leaves only 14 distinct work shapes up to arbitrary translation, reversal of axes and exchange of axes. Grouping by sharing a shape under either extension links the 76 signatures into just four groups of 32, 21, 15 and 8. This would give very few comparison units. The purpose of this panel is to **change the relation of the marks to the intended work**. Distinguish the two required locations on the binary work shape, still ignoring numerical heights. This gives 60 marked shapes. Keep fresh shapes as a separate question in [Study 33](33_stencils.md).

Join signatures sharing any marked shape across their siblings and take the transitive closure. Sort groups by decreasing number of signatures and then by the smallest pair of marker numbers, using zero-based group numbers. Of 30 groups, ten have four members, two have three, twelve have two and six have one. Only groups 4 and 8 would join if the two marker roles became interchangeable.

### Why change a simple split?

Taking group numbers modulo five in {0,1,2} for fitting, 3 for tuning and 4 for comparison exposes every one of the held local patterns during fitting. It also separates groups 4 and 8. Instead, find every group on which the first contact can cover both markers while the second covers neither but samples inside the earlier mark, or the reverse coverage with a retained sample. This links four groups, 3, 6, 14 and 18. Put them all in comparison. Add two singletons, 25 and 26. I considered 24 and 25 as a pair of controls without a path covering both requirements. Replacing 24 by 26 leaves more of the outer shapes unfamiliar and increases the count of novel combinations of familiar rows from 248 to 250. Keep group 29 in fitting. Its entire signature also occurs on 18 old drawings even though the drawings differ.

| Panel | Groups | Signatures | Drawings | Tightened | Demand above E |
| --- | --- | ---: | ---: | ---: | ---: |
| Fit | Other 18 | 47 | 1,504 | 432 | 141 |
| Tune | 4, 8, 13, 19, 23, 28 | 15 | 480 | 220 | 96 |
| Compare | 3, 6, 14, 18, 25, 26 | 14 | 448 | 136 | 42 |

Comparison placements, in group order, give the following checks on exact ordering.

| Group | (high site, low site) |
| ---: | --- |
| 3 | (87,113), (90,114), (137,113), (140,114) |
| 6 | (112,86), (112,136), (114,90), (114,140) |
| 14 | (62,86), (162,136) |
| 18 | (87,61), (137,161) |
| 25 | (65,111) |
| 26 | (113,86) |

## What survives comparison with fitting inputs?

Allow the fit population to include [Study 33](33_stencils.md). It adds exactly the three earlier matrices, bringing the number used for training transitions to 50. It does not add either of the five named development drawings. Five of eight unmarked comparison shapes in the new panel are already present in its own fitting shapes. All comparison *marked* shapes are new. No comparison matrix occurs in fit or tune.

| Query key | Fit keys | Held keys | New keys | New occurrences |
| --- | ---: | ---: | ---: | ---: |
| Radius, path slot and its 17 bits | 106 | 67 | 5 | 12 of 196 |
| Radius and ordered pair of indexed 17-bit rows | 1,552 | 679 | 239 | 398 of 1,372 |
| Radius, both path slots and the six local bits | 390 | 264 | 11 | 60 of 1,372 |
| Six bits alone | 38 | 36 | 3 | 48 of 1,372 |

Of the 398 new ordered pairs, 250 combine two individually familiar rows. The genuinely new local patterns are 001110 on 24 pairs, 110010 on 12 and 110011 on 12. All 48 use the narrow footprint and individually familiar indexed rows. Both caps are positive on all 32 siblings of each, giving 1,536 combinations. In 864 the maximum permitted coverage depths could meet both requirements. This is a geometric bound. It says nothing about whether the body can attain those depths or whether the sensor can establish completion.

There is an important limitation on using these cases to evaluate decisions. In the 24 queries beginning 1100, F covers both requirements even when narrow. At a first reading at or above the high requirement all members already meet the goal and stop. Below that reading G cannot help the narrow member finish, since it hits neither marker. These queries still test the transferred surface, permission and sample.

Report all cases, with separate diagnostics on the 48, on novel combinations of familiar rows, and on drawings with impossible demands. A learned model can fail on the 48 while scoring well on all drawings. A table indexed by the six bits, the first observed depth, the second request and the body response is a useful control. Keep the lookup's missing entries visible. A [calibration table](36_calibration.md) with the geometric update rule asks a different question about what must actually be learned.

Only six groups under the stated geometric convention supply the 448 jobs. A held key can appear at many depths and in many siblings. Give the group signs and denominators before making a claim about unseen geometry. The separate comparison on the 10 [shape clusters](33_stencils.md#separate-shapes-before-assigning-folds) has familiar contact matrices, so any improvement there needs its own interpretation.
