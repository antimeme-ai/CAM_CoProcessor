# 0128 · Does a stored measurement still deserve trust?

## What we can learn

The tool can retain information across physical actions. [Study 13](../papers/frumentarii/13_memory.md) and [the paired simulation](../docs/results/experience.md) give the cost of silently carrying the wrong body. A recorded pair of metrology visits offers both sides of a different decision. We can assign a price to revealing an already recorded new value and compare that with relying on the earlier evidence. Like [Study 21](../papers/frumentarii/21_measured_value.md), this preserves what was actually measured and distinguishes an information decision from a claim about intervening on the process.

The [plan](../docs/DRIFT_PLAN.md) specifies how to test the [revised design](../docs/DRIFT.md). Keep July and August sample values out of the design, model selection, tests and plan review. Start with the used pilot and synthetic clocks, inspect earlier fitting and development data only after planning, issue **all** test decisions, publish them, then use a separate program to score them against the withheld tracker coordinates. Numeric inputs to a decision must have been on offer under the stated schedule, even when the real archive makes more available.

## Problems worth a specific test

- A processing delay can make a scan whose filename precedes the trigger unusable. The 736-second boundary in June and counters restarting on either visit test that precisely. Bad joins can leak an answer, and choosing a different pair after a failed observation changes what each policy is attempting.
- An apparent fall in risk at the moment of reading can come from the clock, the first signed measurement or just knowing the decision to buy. The [learning review](../docs/reviews/57_drift_learning.md) gives a four-row trap where the free gate beats the measurements. Value the reduction in actual decision cost using whole runs excluded from both forecasts.
- The [geometry review](../docs/reviews/57_drift_geometry.md) distinguishes a changed target, a changed reading and a changed assignment of sites. The policy cannot check second-plate identity until it pays. Altering the fresh coordinates or hiding the subsequent tracker endpoint cannot change any purchase decision. Stress the effect of assignment, then the effect of a reading error with assignment fixed, separately.
- Equality under one calendar weighting can disappear on removing one heavily repeated run. Report effective run counts as a concentration measure only. A second instrument can have common errors with the first. Even a strong result is evidence about the decision on this recorded schedule alone.

## Resolution of the second review

The [timing challenge](../docs/reviews/67_drift_time.md) supplies a scan with a current minute label and a future first sample. Assume announcement at the stem in the primary replay and add setting 8 using the first sample. In both, the actual first sample must be strictly later than delivery of the preceding laser result for a purchase. Read only the timing prefix to decide on delivery. A late value remains withheld until scoring.

The [geometry challenge](../docs/reviews/67_drift_geometry.md) gives an input perturbation small enough to fit the assigned error budget but sufficient to invalidate the plate registration check. Fix validity for the numerical test and report where the perturbation could change it. Include interior clipping breakpoints and use one common input for an informed action shared across two methods. Require relative covariance tolerances, fixed arithmetic for the residual, and common defined upper changes when comparing policies.

The [learning challenge](../docs/reviews/67_drift_learning.md) supplies a two-run example where a deleted measurement can still influence a comparison. Issue a spare action for the mismatch control when the donor's run disappears. Use raw zeros before standardization. Compare paired weighted loss differences exactly when judging fee ties or strict improvements. The 90 primary and 468 additional strict comparisons are deliberately demanding. Failing them need not mean that no new reading ever helps.
