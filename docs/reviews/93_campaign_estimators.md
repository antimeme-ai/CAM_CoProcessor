# 93a · Which estimator issued the decision?

I reviewed the [registry](../../scripts/campaign/registry.py), [fits](../../scripts/campaign/fitting.py), [planner routing](../../scripts/campaign/issue.py) and [release](../../scripts/campaign/release.py) against [§§3–7](../CAMPAIGN_PLAN.md). All 21 tests in those four suites passed, including the new regressions.

## What changed

- **A likelihood tie hid a different association.** Repeat each profile 10, 12, 20 and 22 in all four positions for 128 campaigns apiece. Reverse the eight type-3 rows across components, keeping type 2 fixed. Recompute the forecast. Every original start score remains compatible with these observations. At 6.5 the replacement changed 45 active shared decisions, 49 complete and 33 with dependence erased. Repeating the registered fit now rejects that pairing and detects spurious start scores.
- **Device diagnostics could contradict their own forecasts.** A reported loss of a billion, negative code errors, a negative categorical cell offset by increasing another, and a damaged CPU forecast concealed by a failed device flag all passed separate checks before correction. I repeated each mutation. Validity is now checked separately for each side, including loss reconstruction.
- **Numerical closeness allowed different actions.** With every west low, move 9 × 10⁻¹³ of the empty-history type-2 single forecast from north 1 to 2. At price 7 row 4 changed from settling to byte 26. A similarly small negative product in a zeroed direct return model changed that row to 6 at price 6.5. Recompilation now rejects these and three more switches in the two moment methods and intercept.

## Independent checks

My scalar recursion from the retained forecasts matched all 196,080 decision bytes across the two small jobs. Changing 677 full-only north grades in the first job moved a smoothed single probability by .907. All 23 selective fits and their 46 policies stayed identical.

The 19 named promotion rivals represent 17 separate contrasts. Fixed SVD and categorical each reuse their selected setting for the matched comparison. Random fixed code has two distinct settings. All 6,264 neural fits in the initial development panel reloaded exactly on CPU. An independent integer recursion at 512 campaigns and price 6.5 matched the [published development net](../results/campaign/development.tsv) for all 1,944 selected or matched addresses to the printed 10⁻¹² unit.

These checks cover synthetic and development data only. Cross-host reproduction of mixture selection near a numerical tie remains a separate check.
