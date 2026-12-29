# Experience plan review · Which two pairs?

The [plan](../EXPERIENCE_PLAN.md#1--optimize-a-future-with-a-price-on-each-interaction) permits the exact last-action reduction. The original body bits in each leaf matter. Here is a regression case where sorting group **sizes** silently loses a declaration. Counts below use (D, P, W, I, O) with costs shown positive. I checked the B terms against the [one-piece subset calculations](../../papers/frumentarii/15_rule_limits.md#a-single-retained-bit). These are predictions for the new solver.

## Same information quantity, opposite decisions

On 901, start cold, dwell at (12,4) at 3 and observe 2. Four bodies remain, mask 102. One slot remains. Every row below includes the material from the opening and excludes its already paid interactions.

| Last choice on A | Resulting masks | A | With 912 | With 1102 |
| --- | --- | --- | --- | --- |
| Repeat at 4 | 102 | (0, 2, 12, 4, 92) | (0, 4, 24, 12, 298) | (2, 4, 14, 12, 392) |
| Probe (12,2) | 6, 96 | (0, 0, 16, 4, 60) | **(4, 4, 16, 12, 290)** | (2, 2, 18, 12, 376) |
| Dwell at (4,4) at 4 | 34, 68 | (0, 0, 16, 4, 150) | (0, 2, 28, 12, 338) | **(4, 4, 16, 12, 466)** |

The probe resolves radius, which lets both bodies reach the tips on 912. The witness reads 3 or 2 and resolves response. Both patches on 1102 need a fresh depth of 5 with no allowance. Known response gives requests 6 or 8. Either radius can do the work at the common centers. With response unresolved the first request can reach only 5 and 4. A witness request of 5 separates the same responses as 4 but costs another 36 optional units. Preserve the cheaper action and its own readings.

**Whole-tree check.** For 901 → 1102, open on the work patch at 3. On 1 repeat at 5, on 2 cut the witness at 4, on 3 probe the ring. Expect A (1, 2, 28, 16, 242), B (8, 8, 0, 16, 632) and combined **(9, 10, 28, 32, 874)** with two probes. This reaches the cold plus known ceiling. Carry earns seven and Witness eight. This pair lies outside the [earlier 80 comparisons](09_cross_search.md#a-strict-aggregate-bound).

**Physical versus declared.** On 901 → 912 after opening at 3, readings 2 and 1 still allow a repeat cut that finishes every wide member physically. The narrow partners report the same final depth of 3 while missing both tips. Zero declarations are available in these branches. Check A alone gives one declaration and four passing surveys. Distinguish those quantities in the prediction.

## Catch an unscaled opening

Use the [13 × 5 reversal](../../papers/frumentarii/18_two_pieces.md#change-only-the-next-tolerance) with one slot per piece. Supply sums of actual B values for a multiset of future goals.

| Future and scale | Part 1 total | Witness 5 total |
| --- | --- | --- |
| Tight and loose, 2 | (16, 16, 18, 32, 404) | **(16, 16, 16, 32, 888)** |
| Tight once, loose twice, 3 | **(26, 26, 24, 48, 520)** | (24, 24, 24, 48, 1204) |

Part 1 alone has key counts (2, 2, 6, 8, 16). Witness 5 alone gives (0, 0, 8, 8, 252). Return these unscaled in the plan. Scale two tests remaining work before optional removal. At scale three, omitting the multiplier on A reverses the winner. Omitting it only on effort reports 32 interactions instead of 48.

## Integer and tie checks

[Problem](../../src/geometry.rs) limits each dimension to 255 and depths to 16. The absolute local key components are bounded by 8 × 255² × 16 = 8,323,200. There are at most eight nonempty leaves, even after two interactions. Every **positive u32** scale is safe if all future components are widened individually before addition. The worst bound is (8,323,200 + 8) × (2³² − 1) = 35,747,906,149,482,360. Reject scale zero. Poison future entry zero in a test. Keep free stop's own future at the incoming mask.

The segment iterator visits up to nine segments per eligible center. Raw second requests across all reading groups are bounded by 8 × (255² + 16 × 9 × 251²) = 73,097,352. Retain the winning opening's raw count even if several last requests induced the same partition. When two different partitions achieve the same total key, choose the lower request code, independent of collection iteration order.
