# 0089 · Can an invisible edit change the tool?

An independent checkout of [7a89e76](https://github.com/antimeme-ai/CAM_CoProcessor/commit/7a89e76aa9bb0d4e7c2b4387da3677a55ffeb73a) rebuilt the 722,648-byte workbench from source. The public file and rebuild both had digest `8aae7fe571e171700e90eb20df8b7f7aff6a4f78b2bf51b840ef492e867bba87`. The geometry resource rebuilt identically from the independently reproduced fit. The 13 native checks, including original table comparisons, and the standalone browser checks passed on that copy.

## What the two failures have in common

In the [workbench](../docs/WORKBENCH_RUN.md), the Joint model reacts to two unreachable corners. Geometry reacts to a bridge that no allowable cut can mark. Their errors share a cause. Each sees a difference in limits that can never matter to the modeled body and stock.

For each of 105 legal dwell centers at each of two radii, take the minimum ceiling over the footprint. At each site, take the largest of these minima among covering footprints, with zero for empty coverage. Call it E. Raise E to at least the required depth L to make a valid band pair. Preserve the actual bounds, including any disallowed stock for later measurement. Try this as an input to the forecast only.

On all 1,152 original comparison goals the reduction tightens 1,920 ceilings in 816 maps. Running the released scalar student on those reduced bands gives the original code every time. The 24 uniform goals are already reduced. The raw grids and existing predictions suffice for this check. There are also 48 fitting maps where at least one lower limit exceeds what any footprint can supply under the ceilings. A well-formed band pair can still be impossible.

## Size the challenge before running the predictors

A single new limit v at i can range from Lᵢ to 16. It preserves all dwell minima if it is at least Eᵢ and, whenever i is a unique minimum of any disc, at most Uᵢ. For a swap Uᵢ < Uⱼ at two sites of equal lower bound, require Eⱼ ≤ Uᵢ and require every disc with unique minimum i to contain j. If a necessary minimum goes up at one site, it can be restored by moving to another site of the same disc. Check simultaneous changes together.

Across the original comparison Bs I count 4,119,480 possible changes to a single ceiling. The criterion admits **3,611,424** of them. Of these, 2,112 lower a limit and the rest raise one. I count 5,800 nontrivial exchanges satisfying the criterion on 449 goals. These are counts of the editable domain. They say nothing yet about the decisions or the frequency of such edits in practice. Asked for separate investigations of geometry, physical limits and prospective learning.

The single-site census includes 221,184 edits outside every footprint, 2,976,768 at protected sites covered by at least one footprint, 391,152 at positive optional sites and 22,320 at required sites. The active-region rule in the proposed design adds 1,114,056 pairs of orientations. Of these, 2,184 use required sites. The corner rule adds 138,240 pairs. Including both orientations gives **6,121,816** edited grids to evaluate with the original predictors. These arithmetic checks used the actual unedited bands, before a production generator or scorer. [Study 26](../papers/frumentarii/26_effective_limits.md) already examines the message-switch counts for invisible singles. Keep those as prior results. The corresponding change in accepted pieces is still an open measurement.
## Design review

The [geometry review](../docs/reviews/37_geometry.md) confirmed the counts and identified the fixed physical request in the admission argument. The [model review](../docs/reviews/37_model.md) predicts exactly which bridge edits can change geometry. The [piece review](../docs/reviews/37_observer.md) specifies how comparing only totals per body can hide a gain on one piece and a loss on the other. The [design](../docs/EFFECTIVE.md) incorporates all three. No incremental updates to floating-point student activations. These tests are retrospective.

[Study 27](../papers/frumentarii/27_capabilities.md) proposes a different test of useful physical distinctions. Two fresh stroke inventories can be indistinguishable and yet sell the tool different information. Follow up separately after checking the new guarantee.
