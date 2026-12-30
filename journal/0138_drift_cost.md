# 0138 · The cost of a decision

## Subplan

Implement the [loss, coverage and weighting rules](../docs/DRIFT_PLAN.md#5--score-after-issuance) on arbitrary groups of issued records. Separate an attempted action, an individually scored action, a common comparison and a defined loss from carrying.

1. For one group use a common power of two as the unit so every represented d and scale and the quarter fees are exact integers. For equal-run comparisons use the least common multiple of the surviving run sizes divided by the size of each run as the weight of an observation. Recompute weights in every metric population. Use exact quotients for reporting and comparison. Forecast errors alone can use floating arithmetic.
2. Test the four-case free rival of [review 57](../docs/reviews/57_drift_learning.md) and the equal-run near-tie of [review 67](../docs/reviews/67_drift_learning.md). Cover empty populations, missing readings, compulsory verification, a paid failure, an invalid first result, one survey available on only a subset and the first charge on a decline. Upper comparisons require a common defined change. An individual action can have a cost where it has no regret.
3. Compute the best free control, hindsight constant and best rival using neither plate measurement, keeping every exact tie. For each policy quantify exposure including unscored costs, the loss from the common scored actions, both fees, regret and the signed and risk error on their applicable samples. Give a separate matched calculation for the raw and fitted slopes. Charge the individual extremes under the permitted action changes. Review against an independent rational calculation.

## Results

The first cases lacked the accounting module. Five synthetic tests passed initially. [Review 76](../docs/reviews/76_drift_cost.md) found an invalid inclusion in the separate matched slope error calculation. A missing November slope kept a valid fallback estimate. Its error counted toward the common slope comparison. The new synthetic test reproduced this false inclusion. Require an available estimate for each slope, adding a flag to the local result for the evaluator. Actual zero slopes still qualify. No purchase condition, action, public bit or forecast changed. The six tests now pass. The independent calculations agreed on 54,432 cost and count fields. No historical outcomes entered this step.
