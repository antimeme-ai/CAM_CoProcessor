# Training rounds · synthetic checks

I reviewed [the fitting loop](../../scripts/advance/fit.py) and [round driver](../../scripts/advance/experiment.py) against [phase 5](../ADVANCE_PLAN.md#5--train-and-choose-using-only-fit-and-tune). All checks used invented inputs. No physical records or study outcomes entered this review.

## Findings closed

- Three identical rows of (0.1, −0.2, 0.3, 0.99) with equal weights produced effective rank one from a variance of 1.23 × 10⁻³². Subtracting a reference row before centering now gives zero variance, rank and conditional variation. I checked unequal weights against independent population covariance and the weighted sum of squared pairwise differences within each draw.
- Two different paths on blank stock produced a positive value in the reading-variation column, even on the blinded control. There is no reading at that stage. The column now gives −1 outside mixed questions. The toy blinded predictor had exactly zero conditional variation and its target retained variation.
- A nonfinite value in a branch of zero mass spoiled the raw scale while the run still reported success. The revised loop flags the failure and uses its allowed fallback. I also reproduced and rechecked rejection of an overflowing projection count and a nonfinite optimizer time.

## Selection and export

I ran all 170 settings on three synthetic goals with three updates per trajectory and four for extended Direct. I checked tuning totals from the selected messages, recombined loss terms with their stated weights and selected each setting independently by summed outcomes over five seeds. Reversed record order gave the same choices. Missing or duplicate records failed.

For a separate driver check I substituted the toy preparation and shortened update and prefix lengths. I kept worker startup, selection, student export and tuning replay in the driver. One and two workers produced identical curves for all 170 runs, identical selection tables and identical arrays for the 75 selected students. All 11 supplied [fitting](../../tests/test_advance_fit.py) and [driver](../../tests/test_advance_experiment.py) tests passed. These checks cover bookkeeping and numerical behavior. The full training cost and decision quality remain experimental results.
