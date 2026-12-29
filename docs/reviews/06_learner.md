# Code review · Intervention scorer

I checked [the learner](../../scripts/interventions/learner.py) against [the seven comparisons](../INTERVENTIONS.md#comparisons) and [training plan](../INTERVENTION_PLAN.md#4--fit-scores-on-the-training-families). I used synthetic arrays and the [test fixture](../../tests/test_intervention_learner.py) only.

## Resolved · A shared score offset changed a tie

Ranking compares two scores through their difference. Any constant added by either final linear bias cancels exactly. In the first mixed batch of 128 fixture draws at seed 11, summing the projection derivatives over all low examples followed by all high examples left a bias derivative of magnitude 1.13624 × 10⁻¹⁶. Adam turned this into a common score shift of −1.20152 × 10⁻¹¹ after one step. The losses remain effectively identical, but rounding scores before ranking can change a decision.

I constructed a numerical stress case near a rounding boundary. With NumPy's default generator at seed 413 draw uniform arrays of shapes (1536,9) then (1536,12). Repeat their first rows twice for u and x respectively. Set column zero of the two u rows to 0.046220301483714143 and 0.04622030088327904. These deliberately continuous test vectors exercise numerical ordering outside the physical catalogue. Give them codes 226 and 227. After the first update the original keys were 3416966 and 3416967, selecting 227. Holding the two biases fixed gave 3416967 twice, selecting 226.

The revised gradient sets both derivatives to zero for Ranking only. I repeated the stress case and obtained the tied keys and code 226. The new mixed-batch test checks the derivatives and updated offsets while requiring a nonzero projection weight gradient. All 14 learner tests passed.

## Independent checks

- I enumerated all nonconstant label lists of lengths 2–6 over {0,2,3,7}. Across 5,436 lists the sampler's rank mapping produced the 55,068 strict pairs exactly once each. Tied states retain their draw with zero contribution.
- I differentiated an independent complex-valued objective one coefficient at a time, holding branch targets fixed. With seed 53, draws 49 through 65 and nonzero biases, all 7,023 coefficients across seven arms agreed within 2 × 10⁻¹⁶. Recomputing Adam moments from the full history of 37 synthetic gradients agreed on parameters within 1.2 × 10⁻¹⁶ and the post-update teacher within 6 × 10⁻¹⁷.
- A 16,385-row offer with an empty state and identical first and last candidates gave bit-identical scores after permutation, direct row expansion and crossing the block boundary. The learner and shortlist agreed on 128 orders of 64 scores near rounding thresholds. The exported scorer consumes x and u alone. These checks cover Python. The independent Rust comparison still matters.
- Label the two shuffle frequencies as fractions of all **representatives**. The probability of encountering an unchanged bundle during fitting weights each representative by state mass divided by its catalogue size. The two quantities can differ substantially.
