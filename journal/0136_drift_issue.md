# 0136 · Issue the decisions for the metrology replay

## Subplan

Combine the [schedule, release, fits and policies](../docs/DRIFT_PLAN.md) into one chronological calculation. Use the same entry point when regenerating decisions for evaluation. This step has no permission to open a second tracker result in May through August.

1. For each timing setting use the earlier archive to learn from the four fitting months, then issue choices for both development months. Retain the acquisition status of each fitting pair outside the fitting example. Exercise a synthetic schedule with two purchases in separate runs, an unpaired visit, a late anchor and a paid failure. Deny any read of a later tracker result, even in development. Check the charged and verified masks including both rotation choices, the exact identities and the counts in the exposure and fitting reports. Include empty histories and partial months.
2. Use a separate archive with test access only to issue choices for July and August from each original fit. At a trigger finish the ordinary actions before requesting the next trigger. Perform the retrospective rotation within that setting only. Check that the entire set of public decisions can be regenerated exactly. Failing that, evaluation must stop before any opening of tracker targets.
3. Save a table of integer decisions plus calendar, geometry and fit summaries. Keep numerical forecasts and individual diagnostics in separate local arrays. Confirm the full early calculation and independent review before test issuance. Release the implementation before the decisions and the decisions before evaluating the outcomes.

## Results before opening the test inputs

The initial tests had no issuance module. A generated source object initially carried a timing assertion from one timing replay into another. Check the latest trigger in the current replay instead. [Review 74](../docs/reviews/74_drift_issue.md) also supplied a real defect at the training interface. Replacing a visit's declared month allowed the wrong request. Reproduce the failure, require the canonical second visit, limit development access to the first timestamp at the adapter and label slope availability and coverage explicitly.

The [early run](../docs/DRIFT_RUN.md) gave 972 decision rows. In setting 0 there were 198 usable fitting pairs on 17 runs with 188 eligible, all 188 valid. At c = 3 the two out-of-run choices differed on 48 pairs. The new choice helped on 36 and hurt on 12, before charging. At 900 seconds there were **zero** eligible fitting pairs. The selector must use its zero fallback there. This already rules out a strict benefit across every timing check. Keep the original question and prices. The other comparisons remain informative.

The original early driver and the corrected driver produced identical choices, timing, quality, diagnostic arrays and forecasts. Only the fit summary gained a column and clearer labels. All 63 synthetic tests passed. No test-month numerical data have been read. The separate [review](../docs/reviews/74_drift_issue.md) reproduced timing, access, decisions and deletion alternatives on an invented calendar.

## Issuance

Ran [567a229](https://github.com/antimeme-ai/CAM_CoProcessor/commit/567a229) with the second-visit adapter restricted to the first timestamp. Published [11,340 rows](../docs/results/drift/README.md), covering every expected setting, pair and price once, with 21 methods and all alternate actions. Development choices and fitting summaries match the earlier-only run byte for byte. Of 120 eligible test purchases, one failed after the charge. The primary selector bought 66 and changed nine actions against its matched no-purchase rival. The next step is a separate scoring operation that regenerates and checks the published choices before acquiring the later tracker values.
