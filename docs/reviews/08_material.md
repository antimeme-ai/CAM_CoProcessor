# Decision view plan review · Can the grid tell the wrong story?

I checked the [scene and reader plan](../DECISION_VIEW_PLAN.md) against the [held trees](06_held_search.md). The added segment catalogue resolves the coordinate ambiguity. Two checks deserve explicit failure cases before accepting a scene.

## A wrong surface can preserve every reported score

In 1461, history 3, mask 1, Full opens with 3225 and finishes with the dwell at (13,4). Change the terminal depth at (13,5) from 5 to 0 and at (12,5) from 0 to 5. Both sites began the last action at zero. This preserves monotonicity, all bounds, readings, work, optional removal, declarations and survey result. The newly deepened site lies outside the last footprint.

Reject that mutation. Compare native scene grids cell by cell with independently checked small fixtures. At read time check that changes stay in the stated body's support, probes and stops change nothing, and all changed cells of one cut reach the same new floor. Untouched cells inside the support must already be at least that deep. These are consistency checks on saved grids and require no second forward model. Require 0 ≤ depth ≤ U throughout. The shortfall below L defines unfinished work. W and optional removal must be computed on each complete candidate surface before grouping. Per-cell extrema can combine incompatible bodies.

## A depth-3 sweep can report 4

In 916, history 0, mask 255, choose body 5 (mask value 16). Opening 2695 dwells at (13,4) at depth 4. The next sweep from x = 12 through 14 on row 4 requests 3. Both tips at 10 and 16 reach 3 while the endpoint stays at 4. The pair (4,4) leaves mask 17. The wide piece passes without a declaration. Full opens with 2690 instead, then probes (12,2). The same body gives the same readings (4,4), now with final mask 16 and a declaration. Switching openings must replace the evidence and survey even when the displayed readings coincide.

## Record and cost checks

- **941.** With nine representatives and two bodies the scene occupies 16,084 bytes, including 685 pairs of segment endpoints. Free stop has W = 26, optional removal 90, unchanged grids and mask 17. All eight body words, branch and legal request counts are zero. A real ring reading of zero has encoded reading field one.
- **1146.** Dwell 4743 and sweep 4744 give the same reading groups and six declarations but remove 424 and 592 optional units respectively. Preserve both representatives. Joint seed 11 at width four counts 13 reading groups and 9,657 admitted second requests across all four candidates. Its winning 4060 accounts for only four groups and 3,860 requests. Inspecting the early stop after 4743 reads 7 must leave those search totals unchanged.
