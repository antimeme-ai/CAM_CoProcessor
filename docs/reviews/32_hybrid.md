# Workbench review · changing the reach of a stroke

**Keep the hybrid. Expose which calculation ran.** Recompute four-neighbor components of positive U after each edit, retaining only groups containing positive L. A detached witness or an opened corner adds no work component. Count the edited bands directly. The original job label and a count of attempted strokes can both misclassify the result. The [Python reference](../../scripts/advance/footprints.py) rejects more than two work components, so the structural branch must precede that restriction.

## A switch with no physical effect

On B4517 raise U(16,4) from 0 to 1. This joins the two patches. I enumerated all 685 [segments](../../src/geometry.rs) at both radii using squared distance. Every one of the 242 footprints touching the new bridge includes another site with U = 0. No legal action can mark the bridge. All pinned trials remain identical, including subsequent decisions on partly marked surfaces.

The hybrid still changes from exact **110** to nearest **010**. The minimum descriptor distance is 4, with nine fitting examples and all twelve summed costs zero. I checked the [A choices](../../scripts/advance/data.py) and summed B4517's original declarations on their terminal supports.

| A | 110 | 010 |
| --- | --- | --- |
| 3921 | 3317 then 55, 0 + 8 | 1860 then 38, 1 + 6 |
| 4329 | 3317 then 55, 0 + 8 | 1998 then 62, 62 or 1855, 2 + 4 |

The loss follows from switching forecast methods. It is consistent with monotonicity at fixed message. Pair this with [the student's corner control](../../papers/frumentarii/25_counterfactual.md). Both original corner ceilings are zero. Compare explicit edits (1,4) and (4,1).

## Exact checks after edits

- On B4517 U(20,2) = 2 equals its lower limit and must be accepted. Reject 1 there, a ceiling above 16 or a third changed site. Resetting one corner to its original zero frees an edit.
- Set U(12,5) and U(13,5) to zero. On B4113 this leaves three work components, including a diagonally adjacent sliver. Each positive legal stroke lies in one component, so two requests cannot finish. On B3921 the same edits leave two components. One contains just (12,6) and (13,6), too small for a positive footprint. Both tests give 21 zeros, through different branches. Project zero costs normally. Codes 010 and 100 tie at 1,498, so choose **010**.
- On B4517 open U(20,7) to 2. Mask 17 goes from zero declarations to two. Stroke (11,4) to (13,4) at 3 and (20,3) to (20,5) at 2 finish both widths. Previously the latter wide footprint was forbidden. The hybrid changes to **100**. On B4518 under mask 6 the two orders give one and two. Preserve both orders and [failed first members](21_signatures.md).
- After fixing all A plans, compare **all 21 raw declaration totals** with Full, including structural zeros. Equal costs or codes can hide unequal singleton baselines. Stop on any exact disagreement. Use Full for execution and secondary choices throughout.

## Connected predictions can miss

Use integer Manhattan distance on all 98 features, including the zero second block and both required sums. [Project](../../scripts/advance/prices.py) all tied fitting rows together.

- B4049, U(11,5) = 0. Distance 156, 27 ties, **010**. First alone gives 111.
- B4457, U(11,4) = 8. Distance 114, fitting IDs 2150, 2542, 2918, 3302. Total costs are (0,0,4,4,7,11,7,0,7,14,18,26). Code **111** wins 3,752 to 3,728 over 010. Deduplicating descriptors gives 010. Every footprint reaching (10,4) has cap at most 8 against demand 12. Full must find zero declarations. This legitimate prediction error should remain visible.
