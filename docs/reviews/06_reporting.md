# Code review · Does the reported comparison preserve the trials?

I found two orchestration defects. Both were corrected and the regression tests passed. I used synthetic scores and outcomes only. I did not run a held-out evaluation.

## Corrections

1. **Empty groups could inherit a declaration.** For offsets (0,1,1,2), live counts (8,2,2) and labels (0,2), the original maximum reduction credited the empty middle group with the final group's two declarations. Its squared-error calculation divided by zero. Every generated fixture has a productive opening. The [driver](../../scripts/interventions/driver.py) now rejects a missing fixture group before reduction. The general [assessment](../../scripts/interventions/metrics.py) still handles an empty catalogue with free stop.
2. **Old weights could survive a failed fit.** Reusing an output directory left the previous model beside a new run reporting failure whenever that run emitted no weights. The [entry point](../../scripts/interventions/__main__.py) now stages each run separately and publishes to an unused directory. The old model stays with its own results.

## Independent checks

- The scorer receives x, u and the candidate offsets. The driver fixes the ordered proposals before invoking play, full or audit. It checks public rows against the audit, compares complete winner records including packed body words and charges both shortlisted openings. A numerical failure selects Progress and blocks promotion.
- I checked 110 invented states with one to ten candidates. Explicit subset enumeration agreed with Uniform at widths 1, 2 and 4. Across these states the exact width-two declaration sum was 803/7. Independent totals for the [reports](../../scripts/interventions/report.py) agreed after permuting state order. Physical counts contribute once per state. Coverage and experienced effort weight the state by its number of bodies.
- I checked 2,500 synthetic promotion decisions against direct comparisons with rational Uniform totals, including exact ties and margins of 10⁻¹⁸. The same seeds and families had to beat both Direct and Raw. No discrepancy appeared.
- On 1,200 invented states and 6,697 candidates I checked exact feature collisions, unavoidable tie positions, exposure-weighted prediction errors and all 240 paired ordering rows. A four-body state where Joint gains one declaration contributes four to improved trial mass and one to net declarations. The revised ordering table also captures changed choices on tied outcomes.

All 31 driver, metric and report tests passed with `python3 -m unittest tests.test_intervention_driver tests.test_intervention_metrics tests.test_intervention_report`. This review covers the reporting arithmetic and call order. Binary input validation is a separate check.
