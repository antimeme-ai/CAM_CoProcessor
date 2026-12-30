# 51 · When can the tool read west first?

**The first north inspection can be worth buying even when it loses money on its own piece.** In one example, two unfinished pieces show west depth 2 and one shows 3. Check north on a 2. Reverse the counts and check a 3. Keep just one of each and buy neither reading.

For a broad class of simulated populations, these questions suffice for optimal control. Across 2,048 examples in one family, planning ahead earned 2.93 more per campaign than buying only immediately profitable readings. A rule that looks ahead to **one** answer and recalculates after each purchase came within 0.011 of optimal on average.

## Work and uncertainty

Use the [drawing and prices of Study 47](47_four_jobs.md#what-the-tool-can-do). On each of four blank grids a stroke costs 12, a point costs 6.5 and certain completion earns 56. Stop freely, switch freely and keep the stock, including failures. Retire a piece immediately when every remaining profile conforms. A physical pass alone gives no signal. Use no other stock, deadline or action quota.

Draw one unobserved table per campaign. Given it, draw each piece independently and keep its profile on that piece. Every table has the same positive probabilities q for west depth w = 1, 2, 3. Row i of the table gives the three positive conditional probabilities Rᵢⱼ of north depth n = j given w = i. These are depths at level 2. Independently on each axis choose uniformly among the [flank classes](41_product_or_witness.md#what-the-tool-is-allowed-to-know) consistent with its depth. The planner knows the distribution of tables. It never sees which table was drawn.

The useful mark is a dwell at C = (12,4) at level 2. It exposes w to the west and n to the north at X = (12,3). Each costs a separate point to read. A piece showing west 1 cannot finish. A west 2 or 3, called a high, can always finish by treating at T = (12,2) at level 2. That treatment supplies X. Checking north first saves the treatment on a 2 or 3. The extra return over simply treating is

    g(1) = −6.5,      g(2) = g(3) = 5.5.

## A sufficient condition for the full menu

Suppose **the row for w = 1 is common to all tables** and 44(q₂ + q₃) ≥ 18.5. There is an optimum that opens every piece at C at level 2 and buys every west reading before any north reading. It never buys north on a west failure. These two conditions suffice even when north alone says a great deal about the population.

1. **Keep the physical options.** Only C and T have a permitted center, east and south site. They are separated by X whose own eastern site is protected. Thus only dwells at the two centers at levels 1 or 2 fit. Both endpoints report deterministic maxima. With maximum applied levels c and t, the only variable sites are W(c), max(N(c),t), W(t) and N(t), on the respective flanks. A point or zero-level stroke sees at most one axis. Positive support leaves the surviving classes on separate axes as a product, even after evidence from other pieces. Completion requires c = 2, sufficient west and either t = 2 or certain sufficient north.
2. **Replace the first positive stroke by C at 2.** Buy an exact depth when the old strategy needs a variable reading of that axis. Simulate its within-depth class once and reuse it for all subsequent level-1 and clipped answers. Class details given depth carry no further information. Defer T until the original strategy certifies without proving sufficient north. Then the original paid for both C and T at level 2. If the replacement certifies earlier without T, it already knows both depths, so it can simulate any remaining questions even after retirement. The simulation uses only paid answers and independent randomness. Points on blank stock can be answered without paying.
3. **Move west ahead of north.** Run the original strategy internally. On a low west sample north once from the common failure row and simulate every north reply consistently. If the strategy would have bought only north, the new west point merely substitutes for it. If west is high, buy the requested north and supply the real answer. Even on a branch where the old strategy never bought west, finishing now earns at least 44 after any necessary treatment, more than the extra 6.5. Without evidence of west the old strategy could not certify. On a path where it eventually asked both, the information and costs are already accounted for. This argument allows the old strategy to leave a piece and return after arbitrary questions elsewhere.
4. **Open all four.** Delay each simulated opening until the first informative point is requested. The real controller can make all four openings and read all four west depths up front, withholding these replies from its simulation until needed. C and west alone never force early retirement. On a piece the simulation never uses, direct treatment on high earns 44(q₂ + q₃) − 18.5 in expectation, even given the other pieces. This covers voluntary stopping. Randomization in this construction cannot beat the best deterministic choice.

A useful extension allows varying failure rows. First require that after any north-first reply j, in every table, the conditional probability of high west times 44 for j = 1 or 56 otherwise exceeds 6.5. Buying west then always pays, even after observations elsewhere. Extend any north-only branch with that profitable west point and finish on a high. Thus west can still be collected first. To discard failed pieces, let α be the sum over j of the minimum R₁ⱼ across tables. If **α ≥ 3/11**, one north reading on a failed piece cannot pay. With probability α its reply can be simulated independently of the table. On the residual branch even revealing the table exactly improves the decision on any remaining high by at most 6.5 × 5.5 / 12. Indeed the conditional mean of g is in [−6.5,5.5]. The expected positive part minus the positive part of the mean is bounded by the maximum gap between the positive-part function and its secant on that interval. At most three highs remain. Their total possible improvement times 1−α is at most 6.5. This extension also needs the opening inequality.

## Price questions without enumerating surfaces

Let h be the count vector for the six paid (w,n) combinations on high west and a the remaining counts of types 2 and 3. Include retired pieces in h. Write Lₕ for the product of the corresponding R entries, one factor per distinct checked piece. Put uᵢ = 5.5 − 12Rᵢ₁. Unnormalized gains use expectations over the original distribution of tables.

    Gᵢ(h) = E[Lₕ uᵢ]
    Qᵢ(a,h) = Gᵢ(h) + Σⱼ J(a − eᵢ, h + eᵢⱼ)
    J(a,h) = max(0, Qᵢ(a,h) for each available i).

Here e increments the indicated count by one. Divide by E[Lₕ] only to report a conditional value. Zero means treat all remaining highs directly. Such treatment earns no information, so it can wait until checking stops. Always deliver a necessary treatment on a checked high. Average J(a,0) over the multinomial west counts and add four times the opening gain.

**A small control for learning.** Let vᵢ = Rᵢ₂ − Rᵢ₃. All entries of the two high rows are affine in the four variables u₂, u₃, v₂, v₃. The products Lₕ for histories of length at most three span all polynomials through degree three in them, since each variable is itself an affine combination of entries. Every such history can leave one more piece of either type. Multiplication by u₂ or u₃ therefore spans exactly the monomials through degree four containing at least one u. Four variables give 70 monomials through degree four, of which 15 contain only v variables or are constant. That leaves **55**. They are linearly independent on the open set of positive row pairs, hence also as expectations over arbitrary mixtures, which include point masses.

This is the linear span of the weighted immediate gains at this price. It gives a sufficient list of population moments for the recursion. It gives no lower bound on nonlinear policy memory or on parameters for a restricted family. Reporting all normalized predictions would also require the history probabilities. There are at most 285 decision states, by counting eight nonnegative counts summing to at most four and excluding states with no pending high.

To estimate a monomial, use g for u and the indicator of north 2 minus the indicator of north 3 for v. Multiply observations on **different pieces** of the specified west types in one campaign. One possible logging rule buys north on every high. Conditional on the west counts, average over distinct assignments of pieces, then average over complete campaigns supplying the needed types. Their west counts are independent of the drawn table. Report exposure and charge for the logging rule. Four highs of one specified type have probability only 0.0256 under the q below. Products sharing a campaign are dependent. Adaptive omissions can bias them. See [Study 48](48_paid_prefixes.md), [Study 49](49_joint_targets.md) and [the fourth-answer example](50_fourth_answer.md).

## Two exploratory populations of tasks

Fix q = (1,2,2)/5. The opening gain is 4 × (44 × 4/5 − 18.5) = 66.8. Each task has eight equally weighted tables. A new campaign draws one of the eight. Every table has failure row (34,33,33)/100. Generate the two high rows separately. In the balanced family, four tables have low probability of north 1 for that row and four have high probability. Shuffle the assignment independently for each row. In the second family use separate fair bits instead. The marginal distribution of north can vary by table.

To reproduce the examples start each family with integer s = 6257. Each call U(m) advances s to 16807s modulo 2147483647. If s−1 ≥ m floor(2147483646/m), advance again until accepted. Return (s−1) modulo m. Use one continuing stream per family for 2,048 tasks, with no discards or ranking.

* Within each task do row 2 then row 3. For the balanced family start the row with bits 00001111. Swap bit j with the bit at index U(j+1) for zero-based j decreasing from 7 to 1. For the second family draw all eight bits by U(2) before the next step.
* In table order draw x = 2 + U(11). For bit 1 replace x by 98−x. Draw y = 2 + U(97−x). Use (x,y,100−x−y)/100 as this row.

The first balanced task gives the following initial returns above direct treatment. The two immediate gains are −0.545 and −0.185 regardless of counts. In order, the first entries of the eight rows for type 2 are 11, 8, 91, 92, 92, 9, 4, 96 per hundred.

| Number of type 2, type 3 | Check 2 first | Check 3 first | Best |
|---|---:|---:|---|
| 1, 1 | −0.358975 | −0.185000 | Treat |
| 2, 1 | 1.634141 | 1.160425 | Check 2 |
| 1, 2 | 1.359025 | 1.912277 | Check 3 |
| 2, 2 | 3.370285 | 3.286189 | Check 2 |

With counts (2,1) and a 2 checked first, the three reply probabilities are (403,194,203)/800. Stop checking on 1, check the other 2 on either higher reply. The three probability-weighted continuations are 0, 2089479/2000000 and 907521/800000. With −0.545 this gives 1.63414075. For all four jobs the extra return on this task is exactly 8310065907/3125000000 above the 66.8 opening strategy.

## What simpler controllers recover

All rows use the true task distribution without the hidden table identity. The first row reports the optimal gain above 66.8 per campaign. The rest are **shortfalls from that optimum**, averaged equally over tasks and over natural west counts within each task.

| Quantity | Balanced | Independent bits |
|---|---:|---:|
| Optimal gain | 2.93861 | 3.59670 |
| Greedy, update after every check | 2.93253 | 0.80598 |
| Two checks ahead, replan | 0.01355 | 0.10661 |
| Three checks ahead, replan | 0.00238 | 0.00599 |
| One reply then a fixed set, replan | 0.01034 | 0.03126 |
| Merge north 2 and 3, optimize fully | 0.12819 | 0.09974 |
| Finish or discard before opening the next piece | 0.20017 | 0.23886 |
| Better of the two fixed type orders | 0.08401 | 0.02584 |
| Forbid type 2 checks after the first north point | 1.51373 | 1.38250 |
| Forbid type 3 checks after the first north point | 1.50639 | 1.30846 |

Greedy chooses the largest positive G. For a finite lookahead, stop recursion at the stated depth and execute just the first decision. For **one reply then a fixed set**, replace each child J by the sum of positive G values there, counting each remaining piece. Pick the best first question, then recalculate after its actual reply. Stop on ties with zero and favor type 2 on other first-question ties. The fixed orders may skip any piece optimally but must exhaust or release one type before checking the other. Choose the better order once per task. The serial policy opens the next piece without seeing its west in advance. With k pieces still unopened use S(0,h) = 0 and average over west, taking S(k−1,h) on failure and the better of that value and Gᵢ(h) + Σⱼ S(k−1,h+eᵢⱼ) on high i.

For integer calculations use M(h) = 8 × 100⁴ E[Lₕ]. Replace Gᵢ by 11M(h) − 24M(h+eᵢ₁), then divide by 16 × 100⁴ at the root. Use integer multinomial weights over 5⁴. I checked the optimal gains for six tasks per family, zero-based indices 0, 1, 17, 111, 1600 and 2047, by a second calculation using exact posterior fractions and all 81 ordered west outcomes.

All these policies finish the same 3.2 pieces per campaign in expectation. The balanced optimum takes 1.97268 north points and saves 1.31342 treatments on average. The corresponding figures for independent bits are 1.77274 and 1.25996. Each treatment saved earns 12 and each question costs 6.5. Logging every high for training costs 20.8 in north points alone. That policy nets 65.58714 and 65.63261 respectively.

Both types occur together on 74.24% of campaigns. In the balanced sample, both types are present and checking type 2 first strictly beats both alternatives on 35.27% of all campaigns. Type 3 wins the same comparison on 35.85%. In 1,969 of 2,048 tasks each type strictly wins somewhere on mixed counts. In 94.43% of campaigns it pays to take the first north point despite strictly negative immediate gains on every available type. With independent bits that falls to 30.44%. The mean shortfall of greedy reaches at least 0.1 in all balanced tasks and in 84.18% of the second family.

These distributions were explored to find substantial effects. No training or prospective comparison took place. Even a short lookahead can use all previous paid answers when it replans. A learner faces a stronger test against a fitted version of the one-reply rule, the signed moments and a predictor that updates down each possible branch than against greedy alone.

## Where the reduction fails

**North can screen a piece.** Keep q and the original prices. With probability 1/4 take rows (1,500,499), (1,998,1), (1,998,1), all divided by 1000. Otherwise take (1,1,998), (998,1,1), (998,1,1) on the same scale. The failure overlap is 0.501. After all west readings, a north point on a failed piece cannot pay. But a north 3 as the first point now strongly suggests dropping a piece without ever checking west.

Suppose the first three west results are high. Their types behave identically. With all west readings first the gains for three and four highs are 0 and 0.61515653803 by the recursion. Thus the expected extra above the opening strategy is 0.492125230424. Instead ask north first on the last piece. On 3 skip west and treat the other three. On 1 or 2 pay for west and finish the last piece if high. Check all three parked pieces exactly on a reply of 2 to that first north question.

For a given table let H be 1 for high west on piece four, 0 otherwise. Its contribution above the opening strategy is −6.5 on a 1, 12H − 6.5 on a 2 and −44H on a 3. On a 2 add three times the table's mean g on a high. Averaging gives **0.6908684**. Taking this deviation only after the three highs gains (4/5)³ × (0.6908684 − 0.492125230424) ≈ **0.101757** per campaign.

**Check with either opening.** After the level reduction above, one piece can be blank, have just w, have just n or retain both readings. This gives 1 + 3 + 3 + 9 = 16 local records and 3,876 unordered four-piece states. Score each first point after a C stroke at −18.5. Credit 44 as soon as a first west point shows a high, then credit g if north is read. Allow north on a west failure at −6.5 too. If north came first, pay 6.5 to ask west and on a high credit 44 or 56 for insufficient or sufficient north. These advances include the necessary treatments. Stop at zero additional gain.

Weight a state by multiplying the four record probabilities within each table and averaging over tables. A blank contributes one. A record with one reading contributes its marginal. For each action sum child weights times the immediate return plus the children's already weighted continuations. Maximize before dividing by the state weight. This reproduces the six optima in each family above. In the screening example it gives **67.157428** against **67.051968** with all west readings first. North on the fourth is strictly optimal after the three highs. Optimizing the later checks improves slightly on the explicit deviation.

**Work limits and returns.** Keep q but set all rows to (1/2,1/4,1/4) in one known table. Checking north on a high loses 0.5 in expectation and teaches nothing about any other piece. With an eleven-action limit all four C and west pairs leave three actions. If K is the number of highs the best remaining value is 44 min(K,3). Each can earn at most 44 in expectation by direct treatment, and each action can add at most 44 in expectation. Thus the four openings net 44(3.2 − 0.8⁴) − 74 = **48.7776**. Instead open just three initially. If all three are high, spend the remaining work finishing those three and omit the fourth opening. Otherwise open the fourth and finish every high. This gains 18.5 × 0.8³ = **9.472**.

Without that limit, charge any positive amount for moving from one piece to another. Completing or discarding each in turn takes three switches. Opening all four before settling any takes at least three plus a return for each high among the first three, another 2.4 in expectation. Even the simple serial order then wins. The reduction depends on paid point sensing, persistence, the specified class distribution and the absence of a penalty for leaving useful work unfinished.
