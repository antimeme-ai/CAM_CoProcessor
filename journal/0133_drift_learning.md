# 0133 · Predict how much a measurement might buy

## Subplan

Implement the [fixed numerical procedure](../docs/DRIFT_PLAN.md#3--pre-purchase-variables-and-predictors) on fitting examples. A measured change has two targets. One is signed. The other is what carrying actually costs. Fit the purchase selector to the decision effect of seeing a fresh value, excluding each complete run from both action models. No sample from any later month participates.

1. Fit multivariate ridge with the prescribed population standardization and second centering after clipping. Exclude constant columns. Test the intercept and predictions with a separate augmented least squares calculation and with two rows that give exact slopes 0.1. Check what happens at raw zero and the clipping points. A signed estimate near zero can correspond to a certain drift of four. Give priority to the estimated absolute drift.
2. Fit clock, service, laser and both-anchor estimates, plus matched and informed estimates trained on the same usable measurements. Preserve explicit fallback to the less informed estimate on no samples, failed access and zero slope denominator. Check several empty and degenerate cases. Exercises include a run whose exclusion leaves no candidate values.
3. Before fitting on all earlier examples, leave each run out in turn. Predict each eligible decision with and without the prospective purchase. Produce gross benefits at all three verification fees. Test the effects of altering a sibling, a declined reading, a failed reading and a row without a target. Using a late-month example for any of the fits must fail. Keep the final selector's design entirely pre-purchase. Report fit sizes, eligible runs, effects and their signs. Review synthetic cases before using numerical data from the earlier archives.

## Results

The first test lacked a fit module. One synthetic schedule also used run zero, which is not an acquisition run. Begin at one. With two observations (1, 2.5) and (2, 4.5), an informed prediction at raw x = 0 estimates risk 2.9. The matched predictor estimates 3.5. The held observation with d = 1 therefore earns two at price three. Changing its sibling leaves the two excluded-run forecasts fixed.

The [independent fit review](../docs/reviews/72_drift_learning.md) turned an exact quarter-unit tie into a spurious purchase. It also kept an input that should have dropped under the scale cutoff. Reproduce both defects. Use accurate column sums for every intercept and retain the small mean correction when estimating and applying the standardizer, including its clipping thresholds. All ten [numerical tests](../tests/test_drift_learning.py) passed. An independent calculation in observation space agreed on 1,260 decision benefits in generated examples. No comparison observation entered the fits.
