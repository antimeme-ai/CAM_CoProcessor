# 0134 · Choose an action without the later laser result

## Subplan

Implement [all 21 policies](../docs/DRIFT_PLAN.md#4--issue-decisions) for a single visit pair and a separate, retrospective mismatch calculation across pairs. Require the no-purchase choices to be final before any access to a new result. Method 20 alone may refer to another pair after the real choices have been issued.

1. For each of nine verification and probe prices, keep a separate buy mask, fallback decisions, signed and magnitude estimates where defined. Test zero and equality at every price, missing fields, denied charges, compulsory verification, total silence, receipt reuse across buyers, failure after acquisition and optional decline. Prove that the three free rivals never receive the paid answer by changing it to success, failure and an opposite sign. An attempted read always incurs its fee.
2. On purchase, use the direct indication, two signed slopes or the informed forecast according to the policy. Evaluate the ratio and two raw-zero controls without leaking the new value to the free control. For methods 9–14 evaluate which actions the stated perturbation budget can produce. Include both clipped features, zero, and every interior knot. Only fees and policies actually buying a valid reading can change in this diagnostic.
3. Issue the retrospective mismatch using only valid purchases for each setting, month and price. Compute the alternate donor action for any single run deletion before reading a target. Compare with direct re-rotation on the remaining population. Exercise missing purchases, singletons, multiple buyers per run, changing the order of the input rows and multiple months. Review the decision layer before historical use.

## Results

The first test lacked the decision layer. A singleton mismatch shares a nominal action and forecast with the selector, but has no reason to share its perturbation bounds. Adjust the test to check the two shared properties and explicitly limit the perturbation to methods 9–14.

[Review 73](../docs/reviews/73_drift_policy.md) found a mistaken constant choice after rounding the mean and a false claim of stable action on a flat portion of the fitted function. Reproduce both. Compare the represented cost sum exactly for method 2. Add a conservative bound on cancelling contributions to the diagnostic, preserving strict nominal action thresholds. The [plan](../docs/DRIFT_PLAN.md) records the numerical convention. All 22 fit and policy tests pass, with 103,680 independent nominal comparisons and 62,208 rotations. Only generated examples were used. A conservative interval can include a second action that is never taken. Keep a separate count of unresolved cases.
