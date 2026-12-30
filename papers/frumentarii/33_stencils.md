# 33 · Drawings that test where the next sample lands

**Proposed trial.** Give the same 576 first jobs A a new population of future drawings B. Keep the [seven active prices, paid handoff and two-action limit](../../docs/ADVANCE.md). Ask whether training on offset contacts helps a forecast choose a better first tree. I generated bands, enumerated footprints and compared input descriptions only. I made no forecasts, simulated no replies and solved no new jobs.

A useful complication surfaced before training. On 72 proposed held pairs, moving a high disc preserves the central questions and every entry of the existing 98-feature input. On 54 pairs it changes whether a second sample can land exclusively inside the wide first mark. On the other 18, a different low contact preserves that opportunity. Test both.

## Make the connected population

Use zero-based coordinates and the [25 × 9 law](../../src/geometry.rs). A disc contains the sites at squared distance at most four. Initialize all lower and upper limits to zero. Combine upper discs by taking the maximum. Keep the usual optional disc at (4,4) of height 7.

A stencil number is `1000u + 100v + 10i + j`. Choose u in {1,2}, v in {3,4} and i,j in {0,1,2,3,4}. Put the high center H at (14,4). The two candidate low centers are J at (14−v,4) and R at (14+u,4). Put a low disc at each. For J use i, for R use j. Zero means no extension. Indices 1,2,3,4 add one more low disc displaced vertically by −1,+1,−2,+2 respectively.

Cross p in {5,8,11} with q in {1,2}. For each demand pair make 18 siblings from three independent choices.

- **High permission.** Put a disc of height p at H. For o = 0 add nothing. For o = 1 add another height-p disc at (14,3). For o = 2 put the extra disc at (13,2) instead.
- **Required site.** Require p two rows above H and q two rows below J or R for t = 0 or 1 respectively.
- **Low permission.** For c = 0 or 1 set all low discs to q+1. After composing the upper map, lower one site to q, the leftmost equatorial tip of J or the rightmost of R respectively. The two assignments share the band histogram. For c = 2 give all low discs height q and skip the tip change.

For a reproducible local index use `108 × stencil + 18d + 6o + 3t + c` with d the zero-based lexicographic demand-pair index. Keep indices and sibling order outside both models and question heads.

## Separate shapes before assigning folds

I removed the common witness disc from the grouping calculation. For each of the three high permissions, take the binary support U > 0, ignoring heights and required sites. Compare shapes under all eight square-lattice rotations and reflections and arbitrary integer translations. One exact key is the smallest sorted coordinate list after subtracting both coordinate minima in each orientation. Join stencils sharing **any** key, taking transitive closure. The symmetry test is conservative. Reversing an increasing path can change which endpoint gets sampled.

The 100 nominal stencils yield 51 groups. Keep 1300 and 2300 entirely in development with [Study 29](29_which_questions.md) and [Study 27](27_capabilities.md). Each occupies its own group. Of the rest, two groups have one stencil, 46 have two and one has four. Take the smallest number in each. I checked the [4,815 archived grids](../../src/bin/cam-advance/goals.rs) and both worked shapes. Every retained work shape differs by at least three occupied sites from every such earlier work component, even after alignment.

For additional separation group retained stencils whose best aligned supports differ by at most two sites, over all high permissions. Minimize the size of the symmetric difference by maximizing intersection over translations. Only four pairs link, (1301,1310), (1303,1330), (1314,1332) and (1433,2333). Keep them in fitting. I chose the following allocation to cover both gaps, matched low shapes and a south extension in each fold.

| Fold | Stencils | Clusters | B drawings |
| --- | --- | ---: | ---: |
| Tune | 1313, 1400, 1412, 1432, 2303, 2332, 2411, 2412, 2431 | 9 | 972 |
| Held | 1312, 1333, 1410, 1430, 2311, 2312, 2330, 2403, 2430, 2433 | 10 | 1,080 |
| Fit | Other 30 retained stencils | 26 | 3,240 |

Keep all demand pairs, siblings and subsequent controls with their stencil. All 5,292 maps are distinct and already equal their [least valid map C](26_effective_limits.md). No single footprint can meet both requirements at the needed heights. Both required sites individually lie in a wide dwell with sufficient cap. These geometric checks leave feasibility for a particular body open.

## Recover the questions from the drawing

Sort the two positive lower limits by descending depth. For the larger site's coordinates a, take H = a + (0,2), N = a + (0,1) and S = a + (−1,0). For the smaller site b take K = b + (0,−2). I recovered these anchors from every map. Reject a missing or tied demand, illegal center or inconsistent cap on H or K. The unmarked low center plays no role in this extraction.

Compare H alone with the set H, N and sweep N → H. Pair each with dwell K, in both temporal orders. Request the first marker's demand, then ask about every second depth 1–16. Ask on every drawing, including refusals. Use the [admission and conditional targets](29_which_questions.md#a-discriminating-next-experiment), keeping the same hypothetical body on both contacts. Specify the requested path by role. Do not select only the offered extra disc. Its location would reveal the sibling. Reserve S and the low sweep K → K+(0,1) for testing transfer after training.

I obtained the following counts on the proposed held fold by point-to-segment distance on all 685 paths.

- On the 360 drawings with o = 1, N and N → H have caps (p,p) and cover only the high marker at either radius. For 72 drawings with K one step right of H, K lies inside only the wide mark from N and both marks from the sweep. For the 108 with K two steps right, K lies outside both from N and only in the wide mark from the sweep. On the remaining 180 it lies outside both either way.
- Compare o = 1 and 2 at fixed stencil, demands, t and c. Both central paths retain their caps and marker hits. For u = 1 and t = 1 the 72 pairs also retain the 98 features. Test the [one-bit question](29_which_questions.md) by finding any two wide dwells covering high and low at sufficient caps whose centers have squared separation 2 or 4. The answer changes on 54 pairs. On the 18 from 1312 the south extension offers (14,4) followed by (15,5) even with the shifted high disc.
- On 2311 and 2433 with c = 2, exchange t. The 36 pairs retain the entire multiset of fresh path tuples and change the same geometric bit. No consequence in declarations follows from this test alone.

## What can still be memorized?

I sorted the [fresh records](27_capabilities.md) of all positive-narrow-cap paths by both caps and both sets of hit markers. Clear hits where the corresponding cap is zero. Include demands. To augment each record, take each required site in turn. Keep every possible second path whose wide footprint covers that site and whose wide cap meets its demand. Record three existence flags for those paths’ endpoints lying in neither, only the wide, or both first marks. This gives six flags per first path.

| Input key | Fit keys | Tune keys | Held keys | Held drawings with key seen in fit |
| --- | ---: | ---: | ---: | ---: |
| [Attained depths](../../scripts/advance/footprints.py), 98 entries | 138 | 108 | 108 | 1,080 |
| Fresh set | 1,068 | 618 | 546 | 966 |
| Fresh multiset | 3,168 | 954 | 1,008 | 0 |
| Augmented set | 2,970 | 936 | 1,050 | 168 |
| Augmented multiset | 3,240 | 972 | 1,080 | 0 |

Neither multiset crossed any folds. Linking stencils on the 98-entry key would collapse all 49 into one group. Include a fitting-only lookup that chooses the best mean price code per 98-entry key, nearest fresh and augmented histograms, and the geometric bit alongside the matched training arms. Report unseen and repeated set keys separately. Exact input uniqueness gives no guarantee of unseen decisions.

## Two controls

**Identical physical permissions.** On each held original set U at H and N to p+1 and p+2, then exchange the assignments. Both sites originally have height p. Any covering dwell still has other sites bounded by p. Also exchange 1 and 4 at the two left corners. I verified all 4,320 variants reduce to their own original. Keep these out of the primary denominator.

**Disconnected order.** A full cross of detached shapes shares components across many nominal families. Use six separate stress families. Set u = 6 and use the following lists of extra vertical displacements for low discs. Keep both central low discs. Require the right low tip, cross all demands and high permissions, and use only c = 0 and 1.

| v | J extensions | R extensions |
| ---: | --- | --- |
| 3 | none | −2 |
| 3 | −2 | −2, +1 |
| 3 | −2, +1 | −2, +2 |
| 4 | none | −2, −1, +1 |
| 4 | −2 | −2, −1, +2 |
| 4 | −2, +1 | −2, −1, +1, +2 |

Move the entire J and H component six columns right and R ten left, preserving all bands. Keep the witness fixed. Sort the individually aligned four-connected component shapes to check permutation and match each component separately against other families. No work component repeats across these six families or matches the connected or archived work shapes. Within each of the 216 pairs both path multisets agree. The two 48-entry feature blocks and demand totals exchange places every time. Check primary values by exact simulation and measure forecast sensitivity to the exchange. Coordinate tie order may affect the chosen commands.

## Budget and interpretation

Use earlier fitting As for supervision and the fixed ordinary 576 for final scoring. Generate B truth once per handoff, 111,132 searches across the connected bank. Cache hypothetical transitions by drawing, ordered contact pair, body and second depth, at most 5,292 × 6 × 8 × 16 = 4,064,256 entries before applying support-specific admission and stopping. Hold back the comparison solves until forecasts are recorded.

The main held comparison has 622,080 A–B contexts but only ten geometry clusters. Report signed declarations by cluster, strict common-tree and opening deficits, and the best attainable single code per B. Compare expanded questions against extra central samples at equal cost. If the proposed geometric distinctions rarely demand a different choice, the trial has little power to distinguish training methods. Report that limitation without selecting a new split from outcomes.
