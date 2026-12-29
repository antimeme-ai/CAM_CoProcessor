# 26 · Which ceilings can a cut detect?

On B4517, change only U(0,0) from 0 to 1. The released Joint student switches 000 → 001. With A3921 that costs one declaration, **8 → 7**. The cut geometry cannot reach the corner. On B4120 increase U(13,3) from 4 to 16. The same switch now **gains** one declaration, 8 → 9. This second site can be cut. Other sites on every footprint covering it already prevent cutting deeper. Both edits leave every admissible physical experiment unchanged.

## An exact test

Fix the lower requirements L, a fresh blank with unfinished work, and the [finite law](../../src/geometry.rs). Let D run over the 210 dwell footprints, one per radius at each of the 105 legal centers. Compute

    c(D) = min U(y) over y in D
    E(x) = max c(D) over D containing x, or 0 if none.

**Claim.** Two upper maps give the same E exactly when they admit the same cuts on blank stock for singleton masks 1 and 16. That is also equivalent to identical admitted interactions, observations and scores for every allowed prior and legal history, with the same requests. Include the two singleton priors and at least one paid action in this claim.

Every [segment](../../src/geometry.rs) covers the union of the dwells along its centerline. Its cap is the minimum of their caps. For each x in D, c(D) ≤ E(x) ≤ U(x), so taking minima over D preserves c(D). Conversely any map preserving the caps has to dominate E. Thus E is the unique least representative and applying the operation twice changes nothing. Bodies 1 and 5 attain any requested integer depth on blank stock. If a dwell cap differs, requesting one above the smaller cap on the corresponding body distinguishes the maps immediately.

On a partly marked legal surface, [admission](../../src/tool.rs) compares the computed cutting depth to the footprint cap in every surviving world. The depth, surface update and endpoint reading depend on the old surface, action and body. Induction therefore gives the same surfaces and observations, including probes, and the same compatible bodies. All legal surveys have zero protected loss. Remaining and optional work depend only on L and the realized surface. This preserves even secondary objectives and the set of attainable trees. A predictor reading raw U can still select a different tree.

- If L(x) > E(x), no legal history from blank can finish. Retain the unmet requirement. For a valid band pair use max(L,E), which lies between E and U and preserves every cap. Include the initial surface in that maximum for an arbitrary legal starting sketch. Keep raw U for editing and for scoring violations outside admitted behavior.
- Equality of the initial full-prior action set alone is weaker. Compare permission for one narrow disc at depth one with permission for just its required center at depth one. In either case the strongest wide member bars every positive request. Body 1 alone can distinguish the goals.
- E bounds sitewise achievement. Different sites may need different bodies or more strokes than the budget allows. Preserve diagnostic stock even when its lower requirement is zero.

## Which minima must survive?

On this lattice a radius-two disc at an interior center is the union of five radius-one discs centered there and at its four neighbors. Hence **105 narrow and 48 boundary wide** dwell minima determine all 1,370 footprint caps on arbitrary 25 × 9 bands. The center rectangle is x = 2…22, y = 2…6. Clipping a translated disc or allowing centers outside that rectangle gives a different law.

Each of these 153 queries is indispensable even given every other path cap. Put U = 1 on just the queried disc and L = 1 at its center, with all other entries zero. For a narrow disc remove permission at one tip. For a boundary wide disc remove the outer tip, for example (0,4) for center (2,4). No legal narrow disc reaches that tip. Every other same-radius dwell already includes a zero, as does each longer stroke of that radius. I checked the 153 witnesses against the full footprint list.

The [workbench](../../docs/WORKBENCH.md) has a smaller domain. On each base B a boundary wide dwell lacks at least three positive sites. Two upper edits cannot open it. Only **57 narrow centers** ever have at most two missing sites. The remaining caps follow or are zero. This uses all 1,176 Bs, including both uniform depths.

I checked necessity among dwell coordinates as follows. On each of 3921, 4113, 4305 and 4497 generate the base, all one- and two-site changes down to L, and, for each narrow disc missing one or two positive sites, raise those holes to 1 together. Within a base, group by all 210 dwell caps except the tested one. Each of the 57 coordinates varied inside some such group. This is a result about subsets of dwell measurements, with no claim of minimum storage in bits.

## Count the invisible changes

For each disc containing i take the minimum U among its other sites. Let t(i) be the largest of these minima, defaulting to zero. A change u → v there is invisible exactly when min(u,t) = min(v,t). The disc attaining t witnesses any difference. Count 16 − L(i) legal alternatives, of which 16 − max(L(i),t(i)) are invisible when u ≥ t(i), otherwise none. Recompute jointly for multiple edits. On B4517 raising either (19,1) or (18,2) alone to 2 changes no cap. Together they admit a narrow dwell at (19,2) at depth 2.

I counted each base, site and different legal integer ceiling once using the [released goals](../../src/bin/cam-advance/goals.rs). The last two columns count changes from each base message **only among invisible edits**.

| Base Bs | Legal edits | Invisible | Joint switches | Geometry switches |
| --- | ---: | ---: | ---: | ---: |
| 1,152 ordinary | 4,119,480 | 3,611,424 | 7,462 | 4,224 |
| 24 uniform | 85,098 | 65,112 | 0 | 96 |

I evaluated the [frozen 311 student](../../docs/results/advance/311.bin) with native inference on every invisible edit. The switches span 76 base goals. For [Geometry](../../scripts/advance/footprints.py), all positive sites in the base maps belong to some positive-cap disc. An invisible edit cannot remove one. Its only route to a different prediction is joining work components. The sole joining site was (16,4) on 400 goals. All 16 positive replacements give the same descriptor on each goal. Projecting it changed 264 ordinary and six uniform messages. These are counts of changed codes. They say nothing by themselves about the direction of regret.

**Proposed control.** Compute E before grouping work patches or encoding B. Flag impossible required sites explicitly. All 1,176 originals have L ≤ E. Replacing U by E tightens 1,920 entries across 816 goals while preserving all distinct base grids, all 98 descriptors and all messages of student 311. It removes the [false bridge](../../docs/reviews/32_hybrid.md) and both corner edits. Demand identical predictions for equal (L,E), then test sensitivity separately on edits with a distinguishing legal request.

The closest [verified sources](../manifests/02_geometry.tsv) are [Mirzendehdel et al., §2.1.1, equations 3–5](https://arxiv.org/pdf/2002.07627v1), who sweep the cutter over free poses, and [D’Souza, Algorithm 1 and equation 7](https://doi.org/10.1007/s10845-005-0009-6), who uses nested accessible areas under specific assumptions and discusses holder exceptions. At each integer depth our construction takes the union of fully permitted discs over allowed centers. The finite equivalence and counts here are independent deductions. No holder, approach motion or continuous collision law is represented.
