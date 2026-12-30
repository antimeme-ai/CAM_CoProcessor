# 97 · Forecast errors on the right task

I checked [diagnostics](../../scripts/campaign/diagnostics.py) against [the evaluation plan](../../journal/0160_campaign_evaluation.md) and [§§5–7](../CAMPAIGN_PLAN.md). All eight [tests](../../tests/test_campaign_diagnostics.py) passed. The independent check used the balanced development block at 512, with 12 tasks, three logs apiece and 181 method and start combinations.

**Corrected task mismatch.** Reversing the laws or shifting them by one log used to pass. Scoring all 36 logs on task zero alone changed mean shared JEPA7 pair error at price 6.5 from .011701 to .050696. The revised checks reject both permutations, that pooled call and a wrong task on a single three-log slice.

**Spectrum and fit.** I enumerated target positions and eligible history subsets from each paid log, integrated the population and prior separately, then divided each table by the square root of its row and column mass product and dropped one unit singular value. All 288 spectra agreed within 1.2 × 10⁻¹⁵. At 10⁻¹⁰ the population, expected smoothed, empirical and fitted ranks were 7, 14, 20, 20 intact and 0, 14, 20, 20 crossed. Independent redraw describes the crossed population expectation. Donors can recur across recipients.

Across 3,132 applicable entries including aliases, the raw conditional residual, omitted spectral energy and gap agreed within 1.3 × 10⁻¹⁵. The intact JEPA7 mean error .08709044 splits into .02995866 tail and .05713178 gap. Its crossed counterpart .04166780 measures fit to a different training bank.

**Prices and interpretation.** I checked 5,940 ordered pair placements against retained fits and rebuilt exposure weights for both prices with and without redraw. The ten error fields agreed within 6.3 × 10⁻¹⁵ across 26,064 positions, including exact agreement on undefined entries. Two distinctions matter for reporting.

- On the first log, term (0,0,0,2) under source 4 had zero successes in 56 opportunities. The observed primitive has expectation .00279907. The recovered product has expectation .01413917. All five recovery maps returned their population targets within 2.8 × 10⁻¹⁷.
- The variance deficit describes the fit after common marginal repair, before planner changes. At start zero, methods 3010 and 3012 share 719 such flags. Recomputing on the erased pairs themselves gives zero.
