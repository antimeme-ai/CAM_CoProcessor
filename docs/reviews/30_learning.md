# Advance selectors · independent audit of the first comparison

**Joint fails the [promotion criteria](../ADVANCE.md#checks-before-interpreting-a-gain).** I found no arithmetic or alignment discrepancy. I reconstructed the 43 partitions from their packed labels and summed actual B declarations over their leaves. For each [active price row](../results/advance/training/rows.tsv) I chose the highest integer value on A, breaking ties by survey, remaining work, interactions, optional removal and command order. I used the [saved messages](../results/advance/ordinary/normal.tsv) and [hybrid](../results/advance/hybrid/hybrid.tsv) without rerunning a predictor.

Across the five populations I checked all A choices, codes and declaration totals for 75 students and methods 8, 11, 12, 13 and 14. That covers 898,560 ordered goal pairs per method. I independently checked every strict deficit against the full opening records, novelty against the earlier, fitting and tuning profiles, and all 36 ordinary gate decisions.

## What the message costs

The best blind policy earned 5,664,396 declarations. The best **single code per B across all 576 As** earned 5,720,188. Unrestricted planning earned 5,720,260. Seven of the eight rows were active. The 55,792 available declarations give a half-recovery threshold of 27,896.

| Ordinary selector | Declarations | Gap to best code | Recovery |
| --- | ---: | ---: | ---: |
| Direct | 5,670,205.2 | 49,982.8 | 10.41% |
| Joint | 5,669,927.4 | 50,260.6 | 9.91% |
| Raw | 5,669,704.6 | 50,483.4 | 9.51% |
| Shuffled | 5,670,315 | 49,873 | 10.61% |
| Longer Direct | 5,671,202.4 | 48,985.6 | 12.20% |
| Footprint neighbor | 5,692,164 | 28,024 | 49.77% |
| Explicit two-patch solver with connected fallback | 5,719,492 | 696 | 98.75% |

For each B I took the best evaluation score, the best evaluation score among fitting maximizers given the true B prices, the score of the first fitting maximizer and the emitted score. Consecutive differences measure distribution shift, tie retention and signed prediction cost. The first two costs were zero on the ordinary comparison, including **358 fitting ties**. Joint lost 48,904.6 declarations on disconnected Bs and 1,356 on connected Bs. All 696 hybrid losses were on connected Bs.

Only the lowered-witness population incurred shift, 198 declarations on 36 Bs. Tie retention cost zero throughout. On B4509 the fitting projection selects 0. Joint seed 11 sends 1. Across 96 lowered As that earns 779 instead of 751, a signed prediction cost of **−28**. Prediction can compensate for an A-distribution change.

## Matched outcomes

Joint minus Direct by seed was −150, −350, +280, +100 and −1,269. The mean was −277.8 and remained negative after omitting any one seed. Against Raw the differences were −318, −104, +180, +1,305 and +51. The mean of +222.8 fell to −47.75 without seed 53. Joint beat both on two seeds and one B family. The 29 new A jobs and 12 new B profiles yielded 348 jointly new pairs across nine B parents. All 15 Direct, Joint and Raw fits sent identical messages on those 12 Bs. Their declaration arrays agree cell by cell. Each new B profile shared an optimum at every A with some older profile.

The strict tree and opening deficits agreed cell by cell on the ordinary comparison. There were 2,468 strict cases on 42 parents. Direct and Raw recovered none. Joint recovered **both exact optima only on two edges of parent 4517**, at seeds 11 and 71, 41 A contexts per edge and seed. The equal-parent rate averaged 0.6401%. Assignment advantage was positive at 0.000176 declarations per endpoint. Across 5,760 single-cap edge comparisons over five seeds, Joint changed its code 20 times, Direct twice and Raw 12 times.

## A genuine switch with a limited interpretation

On B4517 → B4518 the upper limits 2 and 3 swap at (20, 4) and (23, 4). For A3921 the optimal openings are {3317, 4002} before the edit and {1860, 2003, 2004} after it. The two sets are disjoint.

- Opening 3317 then probe 55 identifies every body. It earns zero on A and eight on either B.
- Opening 1860 then probe 38 earns one on A, on body 5. It leaves unresolved groups 6 and 96. On B4517 the first depth-three hit returns 2 in both members of each group. Bodies 3 and 7 ultimately fail. On B4518 a depth-four hit separates readings 3 and 2, and all eight finish. This tree earns seven before the edit and nine after.

Joint seed 11 sends 0 then 1, obtaining eight and nine. Direct and Raw at that seed send 0 twice and earn eight twice. Shuffled seed 23 also recovers this move. The hybrid sends 6 then 1 and makes the same local choices as Joint. Across all As on B4517, code 6 earns 5,072 against 4,988 for code 0. A successful local switch can coexist with substantial global regret.

## Retrospective diagnosis

As an additional upper bound I maximized each parent's sum across its four siblings and all As under **one common code**. That gives 5,715,876. Allowing a different code per sibling buys 4,312 declarations on 42 parents. Only 36 of those parents also have a strict one-cap edge. The two tests impose different constraints.

On the other 246 parents one code suffices for all four siblings. They account for **45,369.2 of Joint's 50,260.6 missed declarations**. Joint exceeded the common-code bound for an individual parent only on 4517 at seeds 11 and 71, by 123 each time. The hybrid exceeded it on all 42 eligible parents.

Direct, Joint and Raw never sent codes 6 or 7 on the ordinary comparison. Even with both rows removed, the best selector would lose just 3,078 declarations relative to the full dictionary. A follow-up should measure selection of useful codes across parents separately from sensitivity to edits within a parent. The comparison gives little evidence that the auxiliary loss solved either problem reliably.
