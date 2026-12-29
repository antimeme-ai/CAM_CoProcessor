# 0013 · 2026-12-29 · Conventional inspection baselines

[Design §3](../docs/DESIGN_SPEC.md#3-jepa-as-a-candidate-for-directing-attention) asks which paid measurement most improves discovery. The [comparators](../scripts/pockets/baselines.py) implement [plan §4](../docs/IMPLEMENTATION.md#4-train-and-compare-attention-rules). I used synthetic cases only. These checks do not evaluate either pocket family.

- The evaluator uses [study 10’s order statistic](../papers/frumentarii/10_sensing.md) to average the undiscovered gap over subsets. A forced first site consumes one purchase and provides the initial best value. Coverage starts at the site nearest the centroid, then scores distance to the nearest paid site.
- Signed ridge uses an unpenalized intercept, training weights summing to one and slope penalty 0.001. The GP divides its squared-exponential covariance and noise by signal variance before the Cholesky solve. The resulting diagonal noise is 0.01. Queries use latent variance. Each call conditions on the supplied prefix alone.
- Improvement integrates both tails of the signed normal outside the current best absolute reading. The deterministic limit uses the positive part of the excess magnitude. The score is a one-step expectation under the model. There is no empirical calibration claim.

## Checks

I ran `OPENBLAS_NUM_THREADS=1 python3 -m unittest -v tests.test_pocket_baselines` before implementation. It failed with missing module `scripts.pockets.baselines`. After implementation all 17 [tests](../tests/test_pocket_baselines.py) passed. A subsequent invalid-budget case failed because Python accepts a Boolean as an integer. Requiring numeric integer indices and budgets while excluding Booleans restored all 17 passes.

The [review cases](../docs/reviews/02_plan_learning.md) include expected two-purchase miss of 1/3 without a forced opening and 1/2 after purchasing the smallest magnitude. A co-located second observation has posterior latent variance 1/101 at unit signal variance. The tests also enumerate tied pools, check informative zero readings and repeated coordinates, reject invalid covariance and compare both normal tails to numerical quadrature through an eight-standard-deviation threshold.

A separate synthetic check used NumPy PCG64 seed 413. For eight weighted fits with constant or collinear features, I compared the centered equations to augmented least squares with an explicit intercept. For 32 prefixes including rounded collisions, I compared the Cholesky calculation to direct conditioning of the full joint covariance. Maximum differences in mean and standard deviation were below 10⁻⁹ µm.

## Review · Equivalent candidates must tie

The reviewer supplied a synthetic ridge example with seed 3, five identical feature rows and eight coefficients. The batched product gave row 4 a larger absolute score than row 0. I reproduced this and three related failures on the old implementation with `OPENBLAS_NUM_THREADS=1 python3 -m unittest -v tests.test_pocket_baselines.ExactScoreTieTests`. The same prior discrepancy persisted after a purchase. The variance from a training batch differed from scoring the same rows one at a time. Even with a zero prior, returning the identical GP solution in column-major memory order split five tied candidates by roughly 2.8 × 10⁻¹⁷ µm.

Ridge prediction, training residuals, the posterior correction and squared norms now reduce along each candidate's contiguous feature axis. Incompatible coefficient widths still raise. The evaluator can apply its numeric tie rule without a score tolerance. All 21 tests pass. On 4,608 synthetic cases with one to sixteen paid sites and duplicate candidates at the first and last positions, the posterior means, latent standard deviations and improvement scores tied exactly. The direct conditioning checks remained within 10⁻⁹ µm.

## Review · Charged centroid opening

While [reviewing the replay](../docs/reviews/03_code_attention.md), I found that the centroid of two sites at 0.1 and 0.2 mm, calculated in their original coordinates, selected the second despite equal distance. `OPENBLAS_NUM_THREADS=1 python3 -m unittest -v tests.test_pocket_baselines.CoverageTests` reproduced failures on symmetric 2-, 18- and 202-site catalogues. Simple subtraction of the first location still split scores on the larger examples. Coverage now shifts the origin to the midpoint of each coordinate range before computing the catalogue mean with `math.fsum`. The selection still uses squared distance to the centroid. All 22 baseline and 10 replay tests passed.
