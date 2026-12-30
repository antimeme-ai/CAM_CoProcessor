# 57 · Did the fresh indication earn its fee?

**Add a free rival that uses the purchase decision itself.** The [draft](../DRIFT.md) already distinguishes access to a recorded indication from changing the physical schedule. A second distinction matters. Learning when to switch between two verification rules can help even if the new reading adds too little to pay for itself. This review uses the [published pilot](../../papers/frumentarii/37_witness_age.md), its schedule counts and invented examples only.

## A paid rule that looks better than it is

Take four equally weighted eligible cases with absolute changes 7, 2.75, 0 and 0 ppm. The baseline carries. A rule using only the clock and anchor flags the first two for purchase. The informed rule verifies only the first. With the new change set to zero it would verify both flagged cases. Use c = 3 and p = 0.25.

| Policy | Mean loss |
| --- | ---: |
| Always carry | 2.4375 |
| Always verify | 3.0000 |
| Buy all four, verify only the first | 1.6875 |
| Buy the two flagged readings, substitute zero, verify both | 1.6250 |
| Buy the two flagged readings, use the actual values | 1.5625 |
| Verify the flagged cases without buying anything | **1.5000** |

The fresh value helped at matched fees. Its gross saving of 0.25 over the two flagged cases failed to cover 0.50 in fees. Keep the matched-fee test for dependence on the value. Also require an advantage over **fee-free** policies that use the same flags and otherwise follow the baseline. On flagged rows try verify, carry and the informed rule with both x and |x| set to zero. Every flag must be fixed from pre-purchase information. When charging for the first plate include a tracker-anchor plus clock rival that sees neither plate value.

## Fit the value of a decision

Write d = |y| and let v₀ and v₁ be the two actions, with 1 for verify. The gross training response is g = (v₁ − v₀)(d − c). If the two rules agree, g is exactly zero regardless of forecast error. Use each eligible fitting pair once. For both rules exclude its entire run from feature scaling, transforms, fallback estimation and fitting. Fix the estimator, training weights, extrapolation rule and thresholds before testing. Report the runs and pairs with positive, negative and zero g. An empty fit or no disagreements gives no evidence for a selective purchase.

Fit the purchase rule on these out-of-run responses, then refit both action predictors on all eligible fitting rows. Use the same fits for both test months. An honest *training-period* backtest of the complete policy needs another outer exclusion. Otherwise another run's training response can contain information from a run being evaluated. The fixed forward test avoids this extra fitting. Never update from an earlier test pair. Perturbing fresh values with metadata and anchor inputs fixed must leave **all** purchase flags unchanged. Keep forecast inputs separate from missing-target flags, final run length and refused readings. See [the clock review](57_drift_time.md).

## Distinguish an expensive reading from a poor selector

Let E indicate eligibility, B indicate purchase and w denote the common evaluation weights. With identical fallback actions outside E, the paid advantage over the matched baseline is Σw B(g − p). The advantage over buying whenever possible is Σw(E − B)(p − g). Require both to be strictly positive. A rule buying none or all cannot establish both. At fixed c, raising p can only remove purchases from the fixed rule.

The two free rivals also give a direct test. Across purchases ending in verification the weighted sum of d − c must exceed the **whole** lookup bill to beat always carrying on the flags. Across purchases ending in carry the weighted sum of c − d must independently exceed that bill to beat always verifying on the flags. A paid policy taking only one action after purchase cannot pass.

Two retrospective ceilings help interpret failure.

- Σw E max(0, g − p) is the most any selector could save using these two action rules.
- Replace g by the baseline loss minus min(d,c) to bound savings even if the purchased result revealed the exact target.

Subtract each ceiling from total baseline loss and compare with the strongest free rival. A favorable ceiling alone does not establish that the selector could have recognized those opportunities. For fixed purchases the **additional** fee sustainable over the current p equals the paid advantage over that rival divided by Σw B. Leave it undefined for zero purchases. Preserve negative margins.

## Limits of the evidence

November's run pair counts were 1, 1, 0 and 20. The pooled effective run count (ΣW)²/ΣW² with run masses W is only 484/402 ≈ 1.20. June's nine pairs occupy one run. The longest test run contributes 38 scheduled pairs. Even if every other pair in its month occupied a separate run, the effective count before exclusions could be at most 67²/(38² + 29) ≈ 3.05. This measures concentration only. Report run contributions from purchases and changed verification decisions separately. Delete each run without refitting, recompute both weightings and reselect the strongest free comparator. Keep unavailable opportunities in the common denominator.

For fixed actions only disagreements in verification expose a paired loss difference to uncertainty in d. A perturbation bounded by ε changes that difference by at most ε times the weighted count of disagreements. Report that margin separately from sensitivity of the decisions to noisy inputs. A ratio of successive plate lengths equals x divided by (1 + plate₁/10⁶) when expressed as a ppm change. Substituting it tests scale. A fully reference-free method must also remove the first reference residual and refit.
