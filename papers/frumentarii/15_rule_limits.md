# 15 · Which fact should the tool carry to another piece?

**Radius alone recovered 7,036 of the 8,360 missing declarations** between [the original result](../../docs/results/interventions.md) and its [known-body ceiling](../../docs/reviews/06_held_search.md). Knowing both depth-response parameters recovered 380. This answers a question about this particular distribution of shapes. On a partly worked surface below, either response parameter fixes a decision that radius alone cannot fix.

These are new calculations after the original comparison, all within the [finite law](../../docs/DESIGN_SPEC.md#domain-and-forward-law). No original result changes. Full optimizes two remaining interventions over every admissible opening. Progress and information (P&I) [chooses two openings](../../docs/INTERVENTIONS.md#comparisons), then uses the same exact last decision per observed branch. A declaration requires every surviving explanation to conform. The independent survey may find a conforming piece even when the tool cannot declare it.

## What ideal retention can buy

Assume a stationary body, an initially uniform prior and exact readings. Retain the specified true facts about radius r, gain numerator g and lost depth ℓ. For now give them to the observer for free. Reset all surfaces, counters and tickets for each piece. Replay the paid current history from a fresh blank. Count each true body once per goal and history, including impossible cases.

| Retained | Blank | Paid dwell 5 | Paid dwell 7 | Total / 17,280 | Added |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nothing | 766 | 1,344 | 1,302 | 3,412 | 0 |
| ℓ | 860 | 1,344 | 1,344 | 3,548 | 136 |
| g | 984 | 1,344 | 1,302 | 3,630 | 218 |
| g and ℓ | 1,104 | 1,344 | 1,344 | 3,792 | 380 |
| r | 2,708 | 3,924 | 3,816 | 10,448 | 7,036 |
| r and ℓ | 3,046 | 3,924 | 3,924 | 10,894 | 7,482 |
| r and g | 3,492 | 3,924 | 3,816 | 11,232 | 7,820 |
| All three | 3,924 | 3,924 | 3,924 | 11,772 | 8,360 |

Full and P&I matched on declaration count in every group in this table. The 720 held goals contribute 5,760 pieces per column. The paid dwell at 5 already identifies g and ℓ. The dwell at 7 identifies g, leaving the two weak losses together on reading 4. In both cases the cut also leaves a witness whose ring can reveal radius if a decision remains. Carrying the response to a blank omits that physical record. Hence 1,104 with both response parameters on a blank versus 1,344 with the same response knowledge and the paid witness.

### Counting check from the geometry

Use [the original family argument](../../docs/reviews/04_search.md). For one fixed radius, sum successes over four responses and the 36 settings of target T, allowance e and span s. X counts cases needing T on the first fresh stroke, Y allows two visits to T and Z requires one fresh T and one unit on separate patches.

| Response information on a blank | X | Y | Z |
| --- | ---: | ---: | ---: |
| None | 54 | 130 | 118 |
| ℓ | 72 | 130 | 120 |
| g | 96 | 132 | 120 |
| g and ℓ | 120 | 132 | 120 |

- Without knowing gain the strongest surviving response limits the first stroke. Only strong responses can reach T. With both losses live, 18 settings allow one strong success and 18 allow two. Knowing loss gives both across their separate groups. With gain known, weak responses add 48 one-visit opportunities through T = 10. Unknown loss costs six of them at odd T and e = 0.
- Two visits allow both weak responses through T = 12. Only the zero-loss weak body can also reach 14. With gain unknown it needs e = 1 to permit the necessary first advance. The unit patch can diagnose the response. At T = 3 and e = 0 a shared reading of 2 costs one success per span when both parameters are unknown.
- For a blank with radius unknown, families 6, 8 and 9 each contribute X via the wide body and a confirming probe. Family 7 adds 2Y + 2X + 2Z. A witness already present adds two more X by enabling a probe **before** work on families 6 and 8. With radius known, each of families 6, 7 and 8 contributes 2Y + 5X + 2Z. Family 9 contributes Y + 3X + Z because a narrow body needs two strokes on A and a wide body cannot work tight B. This gives **5X + 2Y + 2Z** on the unknown-radius blank and **18X + 7Y + 7Z** with radius known. After a paid dwell use Y = 132, Z = 120 and X = 120, reducing X to 114 if weak losses remain together.

## A single retained bit

Body number i + 1 has mask 2ⁱ. The three binary digits of i are r−1, 3−g and ℓ. A bit partitions the eight bodies into a set and its complement. Use masks 1 through 127 for the side excluding the eighth body. This tests each nonconstant partition once, including unequal splits. Keep one map fixed across goals, histories and pieces. Score the actual eight bodies equally. A singleton side has weight 1/8.

For each goal generate the [actual prefix groups](../../src/fixtures.rs) of histories 0–2. Intersect each mask with both sides of the bit, discard empty intersections and replay calibration for each surviving set. This works because calibration is prescribed and admissible for the full prior. Compute [Full](../../src/search/mod.rs) once per distinct nonempty set and sum declarations from the two sides. There are 255 such sets on the blank, 12 after dwell 5 and 21 after dwell 7, including the unsplit controls. I checked the complete set of 466,560 groups on 1,620 goals. Recomputing the property table by intersecting those same groups with each retained property class gave identical results.

The fitting objective was the sum of Full declarations for goals 1–900. Mask 15, the radius split, won uniquely with 13,392 / 21,600. Mask 30 followed with 13,102. The best uneven split, mask 7, reached 12,036. Eight maps tied after the depth-5 calibration. Once the response is observed, a bit may encode radius oppositely for different responses and still recover it. The blank breaks that tie.

The fitting choice earned **10,448 / 17,280** on goals 901–1620. Searching all 127 maps again in hindsight on those goals gave the same unique optimum. Mask 30 earned 10,158. Mask 7 again won among unequal splits with 9,218. This is a retrospective comparison on familiar shapes. All 127 maps improved total declarations over forgetting everything in each fold. P&I matched Full on the winning map but lost declarations on 71 fitting maps and 69 held maps. The largest held shortfall was 50 for mask 123.

### Acquisition and expiry

On an earlier blank, a witness dwell at 3 gives endpoints 3, 2, 2 and 1 in response order. A ring probe at (4,2) then distinguishes the two radii perfectly. Three is the smallest request that leaves a positive mark for every response. One interaction from blank cannot reveal radius. A dwell at 5 instead gives four distinct endpoints and the same ring probe yields the entire body. It therefore supplies any of the binary codes. Both acquisitions cost two interventions, but they remove 144 and 252 optional units respectively across eight earlier blanks. Charge that cost once per actual acquisition. Keeping a bit across N subsequent pieces amortizes its interaction cost to 2/N only if it stays valid that long.

I tested the radius bit on **goal 1130**, history 1. Body 3 on the old piece gives (2,0) at depth 3 and the ring. Store narrow. The new witness dwell at 5 reads 3 for both the unchanged body and an unannounced replacement with body 7. Both have g = 2 and ℓ = 0. Full requests depth 9 at (11,4), then (20,4). P&I reverses them. All four executions read (3,6,6) and declare. Both unchanged pieces pass. The wide replacement removes six units at five protected sites near A and eight near B. The excess V reaches **78**, with the first damage already 30 for Full or 48 for P&I. Expire the bit before work and both policies preserve the limits but declare neither piece. A reliable recheck needs evidence from the current body available before commitment, as in [study 13](13_memory.md).

## A bit can expose a mistake in the original rule

Retain whether r−1 equals ℓ. This is the split 90 versus 165. Use the original **goal 1130**, history 2. On reading 4 and equality, the weak bodies 3 and 8 remain, mask 132. They have (r,ℓ) equal to (1,0) and (2,1). Patch A needs 6 at its center and 1 at its left neighbor. Tight B needs 6 on all five sites of a radius-one cross. The wide body can never finish. A separate probe leaves time to work only one patch.

- P&I examines a dwell and a short sweep at 10 on A, codes 6798 and 6799. Both actions read 6 and finish A for both bodies. In order of total progress, least progress, separated pairs and bodies with at most one patch left, their fields are (14,7,0,2). With radius unresolved, a cut at B must leave the wide footprint unchanged. The last dwell at 2 gets only one unit of depth when narrow. Zero declarations, zero passes, 55 required units left over the two pieces.
- Full picks 6113, a dwell at 9 on A. Its fields (13,6,1,1) lose both ranking comparisons. Reading 6 identifies the narrow body in time to request 9 on B and finish. Reading 5 identifies the wide body, which can still finish A at 8. This attains the upper bound of one declaration with 30 units left. Both selected trees spend four interactions and remove 166 optional units including the witness.

The [experiment evaluator](../../scripts/interventions/metrics.py) gives the ordered prefix 6798, 6799, 6800, 6113. At width four P&I recovers the finish. At width two the expanded groups contain 2,014 admitted second requests. Full examines all 96 openings with 238,362 admitted second requests. The loss is in selecting the openings to expand.

**Expiry test.** On an earlier piece, body 3 reads 3 after a witness dwell at 5 and 0 at the ring. Save equality, then silently substitute body 7, wide with the same gain and loss as body 3. I replayed separate actual and estimated surfaces through the [ticket protocol](../../src/tool.rs). Full sees exactly (4,6,6), declares and fails the survey. B removed depth 6 on eight protected sites, so V = 48. P&I sees (4,6,1), declines to declare and still incurs V = 8. If the bit expires before the new job, the same first two Full readings leave mask 68 and commitment rejects the depth-9 request at B. This is a fixed-action check of admission. It makes no claim that the reset policy would choose that opening.

## Small counterexamples independent of lifetime

Here coordinates start at zero. Set all unlisted bounds and starting depths to zero. I checked the following compact cases with the native catalogue and a separate recursion enumerating every probe, segment and depth at both decisions without merging requests. The [group recursion](12_contingent.md) selects one continuation per reading. Counts use the eight bodies unless stated otherwise.

### One changed site on the smallest grid

On **5 × 5** there is one center. Give the radius-two disc upper bound 12 and require 12 only at the center. Start from a known surface at depth 8 there and zero elsewhere. The endpoint reports the greater of 8 and the new footprint floor. These three openings each distinguish 20 of the 28 body pairs.

| Opening | Total useful progress | Two weak footprint minima | Weak readings | Best weak follow-up | Declarations |
| --- | ---: | --- | --- | ---: | ---: |
| 10 | 6 | 6, 6 | 8, 8 | 16 | 8 |
| 11 | 10 | 7, 6 | 8, 8 | 15 | 6 |
| 12 | 14 | 8, 7 | 8, 8 | 14 | 6 |

P&I examines 12 and 11. After either one, request 16 gives 13 or 12, hence violates one ceiling. The smaller follow-up gives 12 or 11. Opening at 10 makes both minima 6, so request 16 gives 6 + ⌊20/3⌋ or 6 + ⌊18/3⌋, both 12. The two strong responses read 10 and 9 and finish at requests 12 and 13. Only the opening at 10 finishes all eight. Giving P&I gain alone or loss alone recovers eight. Radius alone still gives six on this grid.

I enumerated 816 triples with initial center depth below target, target at most the uniform disc ceiling and ceiling through 16. Only (8,12,12) lost declarations. This isolated starting cell is supplied stock. A reachable version keeps the bands of **goal 1201**. On a previous setup make one legal narrow full-response dwell at (13,4), survey the stock, then start with all eight current bodies possible. Across predecessor depths 7, 8, 9, 10, 11, 12, Full attains **8, 8, 6, 6, 4, 8**. P&I attains **8, 6, 6, 6, 4, 8**. At 8 it proposes the depth-12 dwell on A and a depth-5 diagnostic on the witness. The latter resolves all four responses but leaves only one visit to reach 12. At predecessor depth 12 the center is already complete and only its unit neighbor needs work.

### Blank stock with two possible centers

A blank **5 × 5** cannot fail this way with all eight bodies live. Both radii of a given response agree at the sole endpoint through repeated dwells. With a required outer site, declaring a wide success needs a productive opening then a probe. Maximum progress already maximizes such completions. With only inner requirements, the largest required depth and smallest ceiling over the wide footprint govern the shared strokes. A higher target than this ceiling gives zero declarations. Otherwise progress strictly increases with request until all responses meet the largest target, since at least one unfinished weak response advances. Thus the ordering through the first optimum is the same as for a single target. All 136 target and ceiling pairs agreed with Full on blank stock.

On **6 × 5** let A and B be dwells at (2,2) and (3,2), and S the connecting sweep. Permit depth 3 on B's wide disc and 2 on the remainder of A's wide disc. Require 3 only at (1,2). A2, S2 and B3 tie on all rank fields (8,0,20,8). Canonical order excludes B3. Only B3 can put 3 at the target in one interaction, and only when wide and fully responsive. Its reading of 3 enables a ring probe at (3,0) to declare that one piece. Two cuts cannot distinguish radius here. Both centers lie inside every footprint, and the second minimum after one cut is the old floor for a nested stroke or zero otherwise, identically for both radii. Full and P&I both pass four surveys. They declare one and zero. This uses the smallest possible blank grid area and one required site.

A **strict** version lowers A's exclusive ceiling to 1 and requires 1 at both (0,2) and (1,2). The five representatives are A1, S1, B1, B2 and B3. P&I chooses B3 for gain 4 and B2 for 20 separated pairs and gain 3. A1 and S1 gain 3 but separate just 12 pairs. Only these latter openings touch (0,2) and leave a decision to confirm radius. Full chooses A1 and declares one with three passes. P&I declares zero with four passes.

Five representatives are minimal **on this blank grid with all eight bodies**. Let a and b be the two wide dwell ceilings. There are a + b + min(a,b) distinct openings because the strongest wide body distinguishes every positive stroke by its changed surface. If a ceiling is zero, the remaining useful strokes reduce to one center. An excluded footprint still has minimum zero at either radius after working the other center and can only be admitted with zero effect. Otherwise fewer than five openings allow just the three depth-one strokes and possibly one depth-two dwell. P&I includes that dwell whenever present and a maximum-progress depth-one stroke. The sweep maximizes depth-one progress. A tied dwell works exactly the same required sites for each body. Only the strongest response moves stock at 1, its next positive cut is independent of that earlier floor, and either footprint allows a final radius probe. The tie cannot change the declaration count.

### Even a known body can need the less productive stroke

Keep the same centers and use only body 3. Permit 11 on A's narrow cross and 1 on the remainder of B's narrow cross. Require 11 at (1,2) and 1 at (4,2). The two best progress openings dwell on A at 15 and 14, reaching 10 and 9. A final stroke covering (4,2) cannot raise the left target to 11. Full first sweeps at 2, reaching 1 everywhere on the union. A dwell at 16 on A now reaches 1 + ⌊30/3⌋ = 11. Even perfect identification leaves the problem of recognizing useful preparation.

## What to separate in the next experiment

Cross the retained code with the search budget. Compare reset, a paid witness with no carryover, one retained bit, a complete previous identification and a privileged current body. Keep cost-free side information as a ceiling. Match total paid acquisitions and remaining actions in a separate comparison. Include newly prepared and interrupted stock, unchanged bodies, changes in forgotten properties only, and changes crossing the stored partition before or after revalidation. A change in omitted parameters need not invalidate a still-correct bit. A change after the last informative reading can invalidate a perfect record. Report the first excess, failed declarations, missed feasible finishes and early deferrals separately. Preserve the explicit body–surface alternatives for admission while testing any learned choice of observation or opening.
