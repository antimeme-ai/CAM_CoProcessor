# 76 · Which losses belong in the mean?

**One comparison population corrected.** I checked the [ledger](../../scripts/drift/ledger.py) against the [plan](../DRIFT_PLAN.md#5--score-after-issuance) using synthetic observations. All 23 ledger, policy and outcome tests passed after the repair.

## An absent slope looked like a measurement

Fit one December example with x = 1 and y = 4. The through-origin slope is 4. The November fit is absent. On the [synthetic issuance sequence](../../tests/test_drift_issue.py) and [outcomes](../../tests/test_drift_outcomes.py) at the primary prices, the November policy correctly fell back to the matched forecast. The old ledger counted that forecast in the separate three-way slope comparison, reporting one observation with signed error 8 and magnitude error 0.

The [policy](../../scripts/drift/policy.py) now records whether both slopes were defined. The matched count is zero for this example, for an empty fit and for a zero denominator. Ordinary forecast errors and fees remain. A November example with x = 1 and y = 0 estimates two genuine zero slopes and retains the matched observation.

## Rebuild each denominator

At c = 3, put a compulsory verification with missing anchor and valid target in run one, followed by a carry costing 6. Run two carries at 1. Weight the two runs equally. The scored mean is 11/4. The oracle mean over defined changes is 2. Regret is **3/2** on those two changes. Subtracting the differently weighted means would give 3/4. The ledger returned 3/2.

I computed each cost as an exact fraction and averaged within surviving runs directly. Across 35 pairs in six uneven runs I varied price, elevation, weighting and run deletion. All 54,432 cost and count checks on 2,268 method summaries agreed. The comparisons included late anchors, paid failures, missing targets, adjacent binary64 values around 3, and 180 exact ties for best alternatives. I also checked forecast errors on their own populations and purchase concentration using each run's contribution to the scored purchase mass.
