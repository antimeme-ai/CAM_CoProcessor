# 84 · Prices, continuations and issued choices

I reviewed [the planner](../../scripts/campaign/plans.py), [integer oracle](../../scripts/campaign/exact.py) and [tests](../../tests/test_campaign_plans.py) against the [plan](../CAMPAIGN_PLAN.md). Three reproduced failures now pass.

- **Tie with two pending types.** With gains 6 × 10⁻¹² and 1.5 × 10⁻¹¹ and zero continuation, stop lies outside the tolerance from the maximum. Type 2 lies inside. Both conditional and weighted planners previously chose 3. Both now choose 2 and propagate its gain.
- **Changing the fee.** Use probabilities (.44,.28,.28) everywhere. A stale quote from price 6.5 used to issue byte 30 at price 7 on the initial mixed pair. That would buy both points and lose .56. The revised call rejects the mismatch. Repricing settles.
- **Mass on composition.** Scaling (.4,.3,.3) by 1 + 7 × 10⁻¹¹ passed the input check but broke the next probability check after multiplication. Accepted inputs are now normalized before forming or erasing a joint law.

I recomputed posterior weights directly from the eight tables and priced each action by rational recursion on the remaining pieces. I used the 24 development tasks, draws 0, 1 and 17 in each [Study 51](../../papers/frumentarii/51_west_first.md) family and two hand laws. Across both prices, three lookaheads and 285 states, all **54,720** issued bytes including continuation masks agreed. The maximum absolute discrepancy in floating offers or selected values was below 4 × 10⁻¹⁵.

A separate scalar check covered 29,640 decisions on synthetic updating, order-specific product, simultaneous product and arbitrary ordered pair forecasts. Erasing dependence preserved both marginal distributions of each order. All eleven unit tests passed, including Rust execution. For shorter lookaheads the stored value prices the decision under that approximation. Use physical execution for realized net. No comparison laws or outcomes entered this review.
