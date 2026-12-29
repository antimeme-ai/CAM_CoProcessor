# Code review 03 · Conventional probe policies

I inspected the [ridge, coverage, GP and uniform comparator](../../scripts/pockets/baselines.py) and the [analytical tests](../../tests/test_pocket_baselines.py) against [plan §4](../IMPLEMENTATION.md#4-train-and-compare-attention-rules). All checks here use synthetic inputs.

## Equal candidates must keep their spatial tie order

The [learner review](03_code_learner.md) found an ordering artifact. The conventional ridge score used the same type of matrix–vector kernel. Draw eight standard normals with NumPy `default_rng(3)` and repeat the row five times. Draw eight more for the slopes. At intercept zero the largest absolute prediction occurred at row 4 despite all descriptors being identical. I asked the author to test the ridge path, training residuals and the GP correction separately. The [four counterexamples](../../journal/0013_baselines.md) now pass. Feature widths are still checked. The corrected code sums along the contiguous feature axis.

## Numerical cross-checks

For pool sizes one through seven I enumerated all vectors over {0,−1,3} µm. For each k I averaged the realized miss over every subset of size k. I repeated the calculation with a mandatory first or last site, enumerating the remaining k−1. All 63,972 results agreed with the order-statistic formula to within 4.45 × 10⁻¹⁶ µm. This covers tied maxima, both signs and exhaustion of the pool.

I also used 100 trials with NumPy seed 815. Each had 35 training rows, eight predictors, positive unequal weights, 20 candidates and 1–15 observations. I fitted an augmented least-squares system with a slope penalty of 0.001 and unpenalized intercept. I formed the complete joint covariance at length 1.3 and conditioned it by explicit submatrix inversion. The greatest difference from the production signed posterior mean or latent standard deviation was below 1.59 × 10⁻¹³ µm. The full posterior kernel excludes observation noise at query time. The expected-improvement test independently integrates both positive tails.

All 21 tests passed. No remaining material discrepancy identified. These checks cover arithmetic and ordering. The replay still needs to enforce observation access, site exclusions, forced openings and budgets.
