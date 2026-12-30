# 73 · Can a paid action change between the clipping points?

**Two numerical errors corrected.** I reviewed [the 21 choices](../../scripts/drift/policy.py) against [the plan](../DRIFT_PLAN.md#4--issue-decisions) using generated inputs only. All 12 [policy tests](../../tests/test_drift_policy.py) and ten [fit tests](../../tests/test_drift_learning.py) pass.

## A real purchase on a numerical boundary

Fit eight rows with identical histories. Repeat these four triples of run, fresh indication and tracker change twice.

| Run | x | y |
|---:|---:|---:|
| 1 | −3 | 13.5 |
| 2 | −1 | 4.5 |
| 2 | 1 | 0 |
| 1 | 3 | 0 |

At c = 3 and p = 0.25 both selectors predict 2.625 gross benefit and buy. At x = 2 the fitted risk is 3. It also equals 3 at 0 and 4. The original sensitivity check ruled out verification throughout the interval. But at **3.35** the cancelling contributions from x and its magnitude give 3.0000000000000004 in binary64. The executed rule verifies.

The revised calculation carries at 2, verifies at 3.35 and conservatively includes both actions for the perturbation around 2. Between sign changes each transformed input is monotone. Bounding the terms separately and subdividing avoids relying on exact cancellation. Report unresolved intervals separately. A conservative mask permits both actions for scoring without establishing that both occur. Preserve the shared decision for methods 12 and 14 whenever 14 buys.

## A better constant can have a tied mean

With absolute changes 3 and the next binary64 number above 3, the mean rounds to 3. Carrying twice actually costs more than verifying twice. Method 2 now compares the exact aggregate costs while retaining the rounded forecast. I checked the neighboring values on either side and equality at all three verification fees.

## Independent decision table

I generated 576 sessions with two months, shuffled pair order, null and zero slopes, unavailable anchors, declined readings, failures and clipped predictors. Across the nine price combinations all purchase masks and 103,680 choices for methods 0–19 matched a separate table. The 25,284 paid method attempts included 2,936 failed readings which retained the fee. The free verify, carry and raw-zero controls stayed independent of purchase success.

For method 20 I selected the next valid buyer by pair number from scratch within each month and price, with wraparound. Repeating after each single run deletion gave 62,208 matching actions including 18,324 valid purchases. Apply this rotation separately per timing setting, before any filtering by tracker outcomes.
