# Code review 03 · Joint-embedding learner

I checked [the learner](../../scripts/pockets/learner.py) and [its tests](../../tests/test_pocket_learner.py) against [design §3](../DESIGN_SPEC.md) and [plan §4](../IMPLEMENTATION.md). I used synthetic arrays exclusively, NumPy 2.5.5 and a single BLAS thread. I found one decision error. The correction passed the original reproducer and the expanded tests. I found no remaining discrepancy in the learned objectives, gradients or blind control. Prefix construction, target membership and specimen isolation occur outside this module.

## Corrected decision error

An exactly repeated query under the same context produced identical projected vectors but unequal scalar scores. Matrix-vector multiplication reduced its final few rows in a different order. A difference of two floating-point steps was sufficient to win the next probe. Identical exposed rows are possible after rounding coordinates. A policy must still use the prescribed numeric order.

To reproduce, use NumPy's default generator with seed 1. Draw standard normal arrays in order for 64 three-column queries, 64 eight-column contexts and 64 four-column signed patches. Train joint for one batch at seed 11. Score query rows 0, 18, 10, 11 and 0 in that order with zero context. The old winner was index 4. In a separate pool of 199 copies the winner was 196. Both winners should be zero. The test suite also retains a full-width example.

The shared forward pass now sums each row's four products in the same order. No tolerance changed. I repeated the check over 5,100 constant-row arrays, 50 draws per length from 2–33 and 182–200 for each width. For each width I started at seed 42, drew training context, query and patch arrays for one 64-row joint update at seed 11, then drew each repeated context and query. The original implementation produced unequal scores in 1,575 arrays. The fixed implementation produced zero. All ten learner tests passed.

## Independent numerical checks

- I recomputed the objective using the sum of outer products of pairwise differences over unordered pairs divided by B(B−1) for sample covariance. Counting each off-diagonal pair once requires doubling its coefficient. The joint target branch receives gradients from its own regularizer and the alignment residual. The shuffled control keeps the scalar label aligned to its original query.
- With seed 20261229 I checked all eight arms, both input widths, 64 examples per batch and normal input scales 0.01, 1 and 4. I used five random parameter directions per setting. The directional derivative came from the imaginary part of the independent objective under a complex perturbation of size 10⁻²⁴, keeping each variance hinge on its real branch. Across 240 directions the largest error divided by max(1, absolute reference derivative) was below 5 × 10⁻¹⁵. The largest absolute loss discrepancy was below 4 × 10⁻¹⁵.
- Blind training and replay remove the five reading-dependent context columns. Presence, count and distance remain. Only the four student layers survive fitting, with 849 parameters for eight descriptors or 729 for XYZ. Raw adds 20 training parameters and joint adds 112. The linear score can be negative.

## Diagnostic limit

I trained joint at seed 11 for 600 batches with zero queries and contexts and repeated signed patches (1, −2, 3, −4). The score approached 1 and all projected rows were identical. The student regularizer still cost 0.099. The variance term has zero mathematical gradient at this collapse. Even numerically identical rows can yield tiny apparent variance after subtraction of a rounded mean. Check for zero range before interpreting effective rank. Neither low scalar error nor a variance penalty demonstrates useful discrimination between sites.
