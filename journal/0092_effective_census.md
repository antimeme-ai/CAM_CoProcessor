# 0092 · Count the effect of every edit in the design

## Purpose

[Step 2](../docs/EFFECTIVE_PLAN.md) concerns forecast decisions only. Run the existing native release on every edited drawing. Make these measurements independently of choosing which A plans give particularly interesting results.

## Subplan

Use integer lattice distances in Python to build a dense index of 210 discs and a separate sweep list for checking the archived jobs. Each candidate is either one drawing or a pair with two opposite orientations. Produce numerically ordered groups of site and value slots. Keep vacant slots as 255,0. Compare with direct mutation and complete recalculation on representative cases. Verify places where the unique-minimum and two-minimum tests interact. Check the original bands against both forecasts in the published comparison. Include a maximal mixed batch and reject a malformed echo, missing or surplus bytes, changed E and changed reduced forecast even if the codes agree.

Use one native stream per batch. Only B and the two optional site edits enter the request. Store the original forecasts once, then the joint distribution of each predictor's original, first and second code for each B and stratum. Keep the first edit for each tuple and the number of occurrences, including unchanged codes. Preserve enough information to generate or replay any row. Aggregate exact totals over public bands with fixed group order. Do not copy model outputs into the generator. Workers can finish out of order. Require the same rows on a separate build with a different worker count.

Single strata distinguish increases and decreases, no coverage, covered protected stock, optional witness stock, other optional stock and required work. Active separates both sites in witness, one in witness, neither, and required work. Exclude uniform controls from all edit populations. Use [the review](../docs/reviews/38_geometry.md) for the numerical test of completeness.
## First execution

The test module initially failed to import `scripts.effective`. The first six tests then passed, including explicit mutation and rechecking the minimum of every dwell on all candidate variants of B3922, B4517 and B4881. Started the full original experiment with 20 workers against [07018bd](https://github.com/antimeme-ai/CAM_CoProcessor/commit/07018bd4f44158750d7ccfc12fe5a48bf3a735a2).

## Review and response

The [geometry review](../docs/reviews/40_geometry.md) found an ambiguous category on an input outside this population. If an uncovered site already had a positive limit, lowering that limit would increment the uncovered stratum number into protected. Every original comparison B has all 12 such upper limits at zero. A test moving site 1 to 2 on B3922 failed because the generator accepted the resulting drawing. Restrict generation to the domain where all uncovered sites are protected. Keep E and the simulator general. In the fold summary `uncovered` counts positive ceilings with E zero, including any sites blocked on every footprint. It is different from the first intervention stratum.

The [forecast review](../docs/reviews/40_model.md) suggested a permanent check of orientation pairs split across a batch boundary. Added the B3922 pair at one-based requests 3,528 and 3,529. Both assignments survived in order. The [outcomes review](../docs/reviews/40_observer.md) confirmed that ordered codes and first witnesses suffice for per-predictor comparisons. Avoid claims about the overlap between the predictors on individual edited cases without evaluating the aligned edits.
## Count

The 20-worker run took 319 seconds, with 25,723 transition rows representing 6,121,816 edited grids. Raw Joint changed code 16,243 times across 76 Bs. Geometry changed 4,224 times across 264 Bs. Neither predictor switched on the 5,800 exact exchanges. The two orientations of the active-region experiment changed Joint's message on 1,267 pairs spanning 30 Bs. Every effective map and every byte of both reduced forecast records agreed with the original on every variant. All eight phase tests passed including the new guard. Repeat on the public code including that guard.
