# 0140 · The full comparison

## Subplan

Produce [the planned decisions and tests](../docs/DRIFT_PLAN.md#5--score-after-issuance) from an exact replay of the public choices. The scoring program must not accept private forecasts from a previous run.

1. Enumerate both outcomes, all nine timing settings and nine fee pairs. Score each month separately, development and test periods separately and the latter after dropping the longest run. Use both weightings throughout. At the primary price and timing, report each test run's contribution and the combined result without that run. Preserve the difference between contribution to a full result and deletion.
2. Require every one of the 90 primary comparisons and 468 timing checks for a favorable conclusion. Test strict ties, missing data, a failed timing cell, the identities and counts, duplicate and absent comparisons, the two non-gating timing settings and a single favorable price. Determine the verdict on exact means before displaying any rounded result.
3. Produce tables of method costs, paid differences, uncertainty bounds, denominators, run contributions, eligibility, ceiling values, tracker acceptance, endpoint lags and projected scales. Exercise the reports on a generated calendar. Obtain independent review, then publish the scoring program before using the later coordinates. Regenerate the decisions before opening any such coordinate. Report the exact scope of any exclusions and repeat from a separate checkout.

## Results before evaluation

The initial tests had no score module. The first hand counts for endpoint delay pooled the two visits. Correct the test to require four first visits and three complete second visits on that schedule. All 87 tests with PyArrow, calendar and pilot access passed. An independent public checkout repeated all 11,340 decisions after the change to slope coverage. Its five published tables and three local numerical arrays matched byte for byte.

[Review 78](../docs/reviews/78_drift_score.md) exercised both verdicts. A tie in one timing setting for one month removed two strict advantages and prevented a positive verdict. The [run guide](../docs/DRIFT_RUN.md) specifies all eight tables. This completes the calculation to be used on the later observations. None of those target samples beyond the initial triggers have been used.
