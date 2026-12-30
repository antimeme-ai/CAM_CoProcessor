# 100 · What can the reader learn by paying for a point?

[Design](../CAMPAIGN_LAB.md) · [Grouped replies](../../papers/frumentarii/49_joint_targets.md) · [Physical observer](../../src/campaign/observer.rs)

## A controlled example

Construct eight equiprobable tables in the balanced family of [Study 51](../../papers/frumentarii/51_west_first.md). Keep its west and failure laws. Form all four combinations within each line, in hundredths and in north order 1, 2, 3.

| Type 2 row | Type 3 row |
| --- | --- |
| (8,90,2) or (92,6,2) | (8,45,47) or (8,47,45) |
| (8,2,90) or (92,2,6) | (92,3,5) or (92,5,3) |

Suppose four paid west readings give 1,1,2,3. Each remaining job has a half chance of avoiding T. Inspecting type 2 yields grades with probabilities .5, .25, .25. After grade 2, the first line has posterior weight 96/100, so the companion can skip T with probability .96 × .92 + .04 × .08 = .8864. Across all grades the three probabilities are .5, .8864, .1136. Reversing the order leaves .5 on every branch.

At price 6.5 the immediate gain is −.5. Only grade 2 justifies checking the companion. Its conditional gain 4.1368 contributes .25 × 4.1368 = 1.0342 before the first receipt. **The plan gains .5342** against treating both. Every fixed decision to buy one or both loses. At price 7 the same plan gives −1 + .25 × 3.6368 = −.0908 and settling wins. These are known-law calculations on a constructed example. Keep them separate from a fitted forecast.

| Hidden norths of last two pieces | Action on last piece | Campaign net at 6.5 |
| --- | --- | ---: |
| 2, 2 | Inspect | 25 |
| 3, 2 | Treat | 19.5 |
| 2, 1 | Inspect then treat | 13 |
| 3, 1 | Treat | 19.5 |

Settling both nets 14. In the first two runs the first inspection saves precisely the same stroke. The difference of 5.5 arises entirely on the companion. The third run loses one against settling despite a good prospective decision. Do not call a realized loss a forecast error.

## Acceptance checks

- **Stock.** The two runs with first grade 3 and different companion norths must produce identical paid histories through certification. On the companion after C and west 3, five profiles give three surfaces. A reading on the other piece changes odds only. Direct T returns 2, leaves five profiles, certifies and supplies no north label. X becomes max(2,n), T's north is n and T's west is 3. Summing the two crosses gives 9+n before T and 16+n+max(2,n) after. Only totals 19, 20 and 22 are possible. Check every site outside those crosses remains zero. Distinguish the required band, the surviving depths and the purchased depths. Zero in an unpaid log cell means missing.
- **Interventions.** A winning action byte omits the losing order's continuation. Retain the three signed branch contributions for each available first type, even after a stop. A manually selected set of branches contributes their signed sum. Display the additional value of conditioning on the reply separately from work one would always buy. For a probability model the former is the sum of positive branch contributions less the positive part of their sum. Signed prices alone need not define probabilities.
- **Commitment.** Freeze all bits before the first answer, recording the intervention alongside the paid prefix. Select an otherwise losing continuation on grade 1. Require T on that piece, then honor the saved bit. Reject edits on either side of T and halfway through settling. Replaying receipts alone can silently replace a human's unobserved bit with the model's original one.
- **Disclosure.** Test the first and third runs for identical displays through the companion request. Include keyboard labels, navigation, progress and accessible text. Keep example names neutral. Reveal physical passes, exact unmeasured stock and alternate paths only at survey. Label repeated or manually specified assignments as informed replays. A reader remembers what a reset hides.
