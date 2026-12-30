# 78 · Can a single timing tie stop a favorable verdict?

**The [scoring program](../../scripts/drift/score.py) passed this review.** I exercised the reporting entry point with a generated evaluation in place of the archive replay and collected the tables in memory. I used no measurement files or saved results.

Give each comparison month one run of three eligible pairs. Use lower absolute changes 9, 0, 9. At the primary prices have method 14 buy on the first two, verify on the first, carry on the second and verify without purchase on the third. Method 12 takes the same actions after buying all three. The run totals are 6.50 and 6.75. The per-pair margin is 1/12. Both runs tie in scheduled size, so the longest-run exclusion removes July.

I made the upper outcomes favor always verifying and gave 14 all purchases in diagnostic settings 7 and 8. The lower verdict still passed. I independently enumerated the 90 primary comparisons and 468 timing checks in the [plan](../DRIFT_PLAN.md#5--score-after-issuance). All identities matched. Extending the all-purchase choice to **July in setting 6** produced exactly two failed checks, both ties with 12, one per weighting. The verdict became negative. August and the combined result without July still passed.

Including two small development runs, the generated tables held 2,272 panels, 47,712 method rows, 45,440 paired margins, 558 checks and 84 run contributions. The tracker status, lag and scale summaries had 16, 16 and eight rows. Verdict comparisons use the exact margins before formatting. [Review 75](75_drift_outcomes.md) covers the separate requirement to reproduce the issued decisions before reading either tracker target.
