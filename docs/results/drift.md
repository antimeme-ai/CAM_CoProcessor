# What was a fresh measurement worth?

[Physical question](../DRIFT.md) · [Study 37 and pilots](../../papers/frumentarii/37_witness_age.md) · [Plan](../DRIFT_PLAN.md) · [All tables](drift/README.md) · [Replay](../DRIFT_RUN.md)

**The touch probe gave useful information on some visits. The fitted rule for when to buy it failed.** Over 128 later pairs of laser measurements, the rule bought 66 new probe results and changed nine decisions. Seven changes helped. Two hurt. After charging for every attempt the tool spent **3.063** per pair. Always requesting a new laser measurement cost **3.000**. Even carrying every old value forward cost slightly less, **3.062**.

There is a sharper limit in August. Give the selector advance knowledge of every outcome. Even then, choosing between its two available predictions on each visit **loses 0.408 per pair** to always checking. A better purchase rule alone cannot fix those two predictions on this month.

## What the tool could see

These are measurements from [Sanders, Bodenbenner, Wolfschläger and Schmitt, v1, 2025](https://zenodo.org/records/15045981). A laser tracker observes a distance. An on-machine probe measures a different distance on an artifact. Take the change between visits in each instrument's reading relative to its own reference, in parts per million (ppm). The tracker change y settles the decision. A fresh plate change x is a possible clue.

At the first sample of the second tracker visit, the tool has the old tracker reading, the earlier plate result if available and timestamps. It knows whether a new plate scan is available. It can buy its numerical result for **0.25**. It then either carries the old tracker value at loss |y| or pays **3** to verify. Both fees are illustrative, expressed in the same units as the loss. All the scans happened. This replay prices access to their answers. Skipping physical motions could change the machine and subsequent observations. These records cannot tell us how. There is no independent workpiece finish or thermal cause implied by the loss.

“Fresh” means a distinct scan acquired after delivery of the old tracker prefix. It can already be quite old at the decision. Among released scans at all triggers, the median [age of the final sample](drift/ages.tsv) was 736.0 seconds in June and 2,977.8 and 2,977.2 seconds in July and August. The schedule changed along with the performance of the rules.

We [issued the choices](https://github.com/antimeme-ai/CAM_CoProcessor/commit/62cdc5e) and [released the scoring code](https://github.com/antimeme-ai/CAM_CoProcessor/commit/c13921a) before opening the second tracker outcomes in July and August. Each replay has to reproduce the complete table of choices first. The fee grid, timing changes, two elevations, rivals and strict comparisons are in the [plan](../DRIFT_PLAN.md). All 128 pairs had valid tracker outcomes at both heights. No work was dropped from the scores.

## From 198 examples to nine changes

Fit on November 2023 through February 2024. The tool had 198 pairs on 17 runs with 188 pairs supplying a usable new indication. Method **8** predicts the cost of carrying from timing and old readings. Method **12** always buys an eligible indication and adds x and |x| to the prediction. Both regressions use the same fitting pairs. They fall back to a common rule on ineligible visits. A failed purchase leaves 12 with the choice of 8 and the bill.

Method **14** first predicts the gross benefit of using 12 instead of 8. Buy if that benefit exceeds the fee. Its training targets are savings measured by holding out one fitting run at a time. At a verification cost of 3 the two actions differed on 48 training pairs in 15 runs, helping 36 times and hurting 12. The selector never sees the new indication or whether it will be valid when choosing.

The earlier [pilot](../../papers/frumentarii/37_witness_age.md) used 22 November pairs to estimate a slope. On nine June pairs that slope gave 2.691 before fees and 2.941 after them. Using the plate change directly gave 2.375 and 2.625. Checking by cadence alone gave **2.233**. That clock rule was devised with the pilot visible. The additional three May pairs cost 2.541 for carrying and 2.791 under 14. These two development months are separate from the comparison.

| Held month | Pairs | Runs with pairs | Eligible | Bought by 14 | Decisions changed from 8 | Helped | Hurt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| July | 67 | 20 | 65 | 53 | 8 | 6 | 2 |
| August | 61 | 5 | 55 | 13 | 1 | 1 | 0 |

An additional twelve runs had just one visit. One August anchor scan failed the registration check. A new measurement on pair 296, run 73, was eligible but failed after purchase. Method 12 paid, 14 declined it before seeing the outcome. [Calendar](drift/calendar.tsv) and [quality](drift/quality.tsv) distinguish unavailable, late, repeated and invalid results.

## The bill

All rows here have the same 128 pairs. A miss means carrying a change greater than 3. An avoidable check means paying 3 for a change at most 3. No new plate charge applies to the first five rows. Smaller mean cost is better.

| Method | New scans | Checks | Misses | Avoidable | Mean cost |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 · Carry | 0 | 0 | 37 | 0 | 3.061521 |
| 1 · Verify | 0 | 128 | 0 | 91 | **3.000000** |
| 3 · Cadence | 0 | 81 | 9 | 53 | 3.242888 |
| 7 · Old readings on all fits | 0 | 33 | 27 | 23 | 3.107840 |
| 8 · Matched old readings | 0 | 6 | 37 | 6 | 3.118022 |
| 9 · Direct plate change | 120 | 82 | 6 | 51 | 3.261605 |
| 10 · Fitted slope | 120 | 64 | 9 | 36 | 3.099155 |
| 11 · November slope | 120 | 35 | 20 | 18 | 3.076852 |
| 12 · Always buy when eligible | 120 | 22 | 27 | 12 | 3.076963 |
| 14 · Select before buying | 66 | 15 | 30 | 8 | 3.062979 |
| Hindsight min(3, &#124;y&#124;) | 0 | 37 | 0 | 0 | 1.844164 |

All nine switches from 8 were toward verification. Spending 16.50 saved 23.5454 in gross losses. On **57 purchases** the action stayed the same. Relative to 12 the tool skipped 54 purchases, saving 13.50 and giving up 11.7101 in gross benefit. Seven actions differed from 12, four better and three worse. All seven were in runs 73 and 74.

```text
8 without new purchases                        399.106768
14 after nine changes             399.106768 − 23.545436 = 375.561332
14 including purchases            375.561332 + 66 × 0.25 = 392.061332
14 per pair                       392.061332 / 128       =   3.062979
12 including purchases            363.851216 + 120 × 0.25 = 393.851216
1 always verify                   128 × 3                 = 384.000000
```

At fixed decisions the 66 purchases can bear about **0.128 each** against always verifying. Charging another 0.25 for each of the 124 offered first plates adds 31 to 14's total. The loss against the best method using neither plate reading rises to 0.305 per pair.

## Which comparisons survive?

Positive margins below favor 14. For each population, choose the cheapest of twelve methods using no new result in hindsight. These include clock, numerical anchor and selector controls. The equal-run view gives each nonempty run the same weight after averaging its pairs. The longest scheduled run, 73, contributed 38 August pairs.

| Population | Weight by | Cost of 14 | Best free ID | Over best free | Over 8 | Over 12 |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| July | Pair | 2.4542 | 0, 2 | +0.0176 | +0.0365 | +0.0448 |
| July | Run | 2.4044 | 0, 2 | −0.0831 | −0.0514 | +0.0090 |
| August | Pair | 3.7316 | 1 | −0.7316 | +0.0754 | −0.0198 |
| August | Run | 4.7647 | 1 | −1.7647 | +0.2047 | −0.0202 |
| Together | Pair | 3.0630 | 1 | −0.0630 | +0.0550 | +0.0140 |
| Together | Run | 2.8764 | 0, 2 | −0.0333 | −0.0002 | +0.0031 |
| Without 73 | Pair | 2.6331 | 7 | +0.0662 | +0.0977 | −0.0086 |
| Without 73 | Run | 2.8262 | 0, 2 | −0.0269 | +0.0018 | +0.0005 |

Pair weighting gives a concentration equivalent to 7.44 equally sized runs for the work, 14.72 for purchases and nine for changed actions. August alone has 2.27 effective runs of work. These are concentration descriptions. The records come from one measurement campaign, with adjacent observations in time.

Only two of the 25 possible run deletions leave a positive margin over the reselected best free rival by pair. Only two do by run, a different two. The advantage over 8 by pair survives 24 deletions. Omitting July run 47 changes it to −0.0285. That run had four purchases and one changed action. Together with the one switch in August run 70 it provided 71.1% of all gross gains on helpful switches. Removing either **single changed pair** erases the pooled advantage over 8. These deletions leave ordinary policies on retained pairs unchanged. For the deliberate mismatch below, removing a run also removes its readings from the rotation.

## Information or schedule?

Keep every purchase flag but charge nothing and act on the flag alone. Method 15 verifies on every flag. It loses to 14 by 0.2043 per pair. Method 16 carries on every flag. Method 17 uses the fitted response to zero plate change. Both produce the same verification decisions as 8 here. If we keep the bills and substitute zero (18), 14 wins by 0.1839. Substituting a ratio of successive lengths (19) leaves every action unchanged. Rotating valid indications among the purchases within each month (20) changes sixteen actions. The correct association helps thirteen times and hurts three. The net benefit over this deliberate mismatch is 0.1839. The rotation is a diagnostic with future information. **The real reading beat both zero and rotation at the same fees in all six required primary populations.** This is evidence that the measured value mattered even though the policy failed its overall test.

In a retrospective calculation, pay for 12 only where its action saves more than the fee over 8. This upper limit on the selector's advantage over the best free method is **+0.2117** pooled by pair. In August it falls to **−0.4085** by pair and **−1.4811** by run. Even refunding all fresh fees for those fixed responses gives −0.3921 and −1.4614. But a hypothetical perfect indication on eligible visits, selected with hindsight and charged at the original rate, could reach **+1.0633** and **+0.7724** over the best free method in August. Distinguish the opportunity in the measurement schedule from what the specific predictors can use.

Prediction quality also depends on the target. For 14, mean absolute error on the signed change was 3.546 against 3.426 for 8. On the magnitude the figures were 2.975 and 3.078. On all 119 common valid slope observations, the signed and magnitude errors were 7.025 and 6.063 for direct use of −x, 4.923 and 4.082 for the fitted slope and 3.688 and 3.007 for the November slope. All three paid rules lost to always verifying under pair weights. With equal run weights the fitted slope reached 2.521, outperforming 14 at 2.876. No slope was selected using these comparisons.

## Price and time

The entries below are mean margins of 14 over the **best free method**, pooled by pair. Each fee has its own decisions. Only one of these nine means favors the selector, at a zero fee. Even there the selector loses 0.0915 against taking every available reading at the same price, and 0.6783 against the best free method in August.

| Verification | Free reading | Fee 0.25 | Fee 0.50 |
| ---: | ---: | ---: | ---: |
| 1 | −1.9539 | −1.8979 | −1.8979 |
| 3 | +0.0659 | −0.0630 | −0.1411 |
| 5 | −0.0860 | −0.1779 | −0.1822 |

For each timing assumption refit all models. The primary assumption allows 120 seconds of processing per instrument. Shifting the plate times by −60, +60 or +300 seconds preserves the primary pooled costs for 14, 8 and 12. So does allowing 600 seconds of processing instead of 120. Subtracting five minutes from the plate times reduces purchases to 60 and mean cost to 3.0513. At 900 seconds there were **zero eligible fitting pairs** even though 119 later pairs were eligible. The fallback predicts zero gain, buys nothing and ties 8 at 3.0747. This obstacle was visible [before opening the outcomes](../../journal/0136_drift_issue.md).

In the two additional diagnostics, requiring the first plate sample before announcement leaves pooled cost unchanged. A 736-second plate latency near the pilot boundary, retaining 120 seconds for the tracker, yields 59 purchases and cost 3.2585. This loses by 0.1118 to 8 and 0.1853 to 12. The calendar calculations assume the clocks and service behavior in the plan. There is no independent record establishing those conditions at run time.

## Sensitivity

All 128 signed tracker changes have illustrative scales, ranging from 0.540 to 3.478 ppm on the lower chord. Projecting the supplied covariance blocks along each chord assumes squared coordinate units in the same Cartesian frame and independent endpoints. Let the hidden change move by at most one such scale per pair. Separately, change the input plate indication by up to 2 ppm (one millionth of the reference length per endpoint), including all intervening choices, with common flags, quality and targets. Where methods 12 and 14 use the same result it must move for both together. Six actions of 14 could change. There were no unresolved numerical cases and all accepted registrations cleared the perturbation bound.

| Rival | Nominal margin | Moving the hidden target | Moving the paid input |
| --- | ---: | ---: | ---: |
| 1 · Always verify | −0.0630 | −1.1488 to +0.7821 | −0.1262 to −0.0395 |
| 8 · Matched old readings | +0.0550 | −0.0201 to +0.1437 | −0.0081 to +0.0786 |
| 12 · Always buy | +0.0140 | −0.0566 to +0.0766 | −0.0028 to +0.0254 |
| 18 · Zero the indication | +0.1839 | +0.1088 to +0.2726 | — |
| 20 · Rotate it | +0.1839 | +0.0354 to +0.3137 | — |

These ranges use different adversarial changes for different rows. They have no coverage probability. Other errors may be shared or systematic. The two small favorable margins can reverse under either calculation. In August even the best plate perturbation for 14 loses to always verifying by at least 0.7316 per pair.

Keep all lower decisions and score the upper tracker distance. The upper endpoints arrive 185.975–186.152 seconds later. Both time and location have changed. Three switches reverse their gross effect. The nine changes against 8 now save 12.376 before the same 16.50 charge. Method 14 costs 3.231 per pair, losing 0.032 to 8. This limits transfer even within the archive.

## Decision

The [558 required comparisons](drift/checks.tsv) use the rule announced before evaluation. All must favor 14. Of 90 primary comparisons, 66 favor it and 24 oppose it. Only July under pair weights clears all fifteen rivals. Of 468 additional timing comparisons, 294 favor it, 130 oppose it and 44 tie. These comparisons overlap. Their counts are neither votes nor independent replicates.

**Keep the timing and anchor controls. Reject the proposed rule for buying a result.** For the next experiment separate the value of a better action after a reading from the value of knowing which reading to buy. The August limit concerns two particular actions. A rule with other responses could still benefit. Treat any further use of these two months as development work.

[Reproduce the scores](../DRIFT_RUN.md) or inspect [panel 123 and companions](drift/README.md). The numerical tables here and in the linked directory adapt the cited [Sanders et al. dataset](https://zenodo.org/records/15045981) by pairing, registration, assumed availability, prediction, simulated charges, perturbation and aggregation. Those data tables are shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
