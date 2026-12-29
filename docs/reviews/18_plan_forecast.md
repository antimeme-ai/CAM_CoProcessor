# Forecast plan review · Which rows carry weight?

[Phases 4 and 5](../ADVANCE_PLAN.md#4--ask-counterfactual-questions-without-optimal-actions) can implement the [revised comparison](../ADVANCE.md#what-would-prediction-add). The main risks are accidentally dropping a possible reading, counting it twice, or changing the control when changing an objective. These checks use existing development cases and invented vectors only.

## Preserve the question

- Fix parent order, the six lexicographic sibling pairs, draw number, ascending supports and canonical path order. Choose two distinct **ordered** paths. A uniform first index followed by a uniform index among the remaining paths suffices. Include optional footprints entirely within a work component. Exclude the witness. Select the common first depth against the minimum positive work cap across the whole job. A footprint-local cap changes the distribution. Save the sampled prospective path before changing either axis.
- In the [reserved quartet](17_advance_learning.md#a-direct-test-of-the-reading), use mask 6 and request 1. Both members read zero, preserve the blank and consume one ticket. Every mixed difference must vanish, even though the blank question at 5 distinguishes the siblings. Retain the zero reading with full mass. Permute the sixteen prospective depths and require identical results. A successful hypothetical stroke must leave every subsequent hypothetical test untouched too.
- On [original 901](../../src/fixtures.rs), mask 17, a center dwell at 3 reads 3 for both bodies. Wide conforms, narrow misses the two tips. Repeating at 3 is available with zero useful gain. On original 1081 the same first action completes both members, so all sixteen repeats are unavailable. Completion belongs to the whole reading group. [Tool::admitted](../../src/tool.rs#L161-L201) checks the footprint alone. The extra completion check lives in `propose`.
- Subtract signed sums of useful reduction before dividing by the shared product of group size and initial work. A rejected proposal gives zero for the entire group. This avoids artificial tiny nonzero labels. Exchange the openings while holding the prospective path fixed. This negates the mixed contrast and **permutes** the two blank contrasts. Exchanging siblings negates all three.

## A gradient with a numerical answer

Use two base draws. Mask 196 at request 3 has readings 1 and 2 with masses 1/3 and 2/3. Mask 17 at 3 has one branch. Assign synthetic leading coordinates (0,2), (3,0) and (1,1) to these mixed rows. All other coordinates are zero. Within this type, use weights (1/6, 1/3, 1/2).

    mean = (3/2, 5/6)
    Cxx = 5/4       Cyy = 17/36        Cxy = −3/4

The [spread penalty](../../papers/frumentarii/23_representation.md#make-the-latent-claim-falsifiable) has ordered off-diagonal term 9/800. Its gradient on the first row's x is **−7/1200** before the type weight and λ. The x variance already clears one. Flipping the first base draw, including both its branches, gives Cxx = 13/4, Cyy = 41/36 and Cxy = 7/12. Orient signs before centering. With 32 raw coordinates the original mean square is 7/48. Take type-specific fitting scales over this same probability measure. Apply the half weight after computing each complete type loss.

Repeat a question twice with opposite orientations and include another pair sharing a sibling. Check derivatives through the **shared** encoder against expanded physical rows. NumPy indexed `+=` can discard repeated indices. Sum all path and branch contributions, with supervision once per sibling occurrence. Compute the teacher and student gradients from the same parameter snapshot. Check a frozen target stays unchanged. Draw a shuffle bit for every base draw in every arm, or use a separate stream. Consuming it only in Shuffled displaces later axis signs.

## Comparisons that could reverse a result

- Mask inactive rows before computing score means, RMS, pair counts and winners. Include tied active pairs in the denominator with zero loss. Use unrestricted linear predictions during cost regression. Clipping a negative prediction before training can erase the gradient toward a positive target. Clip and round only when projecting.
- State the effective λ for the single-type repeats. Giving the surviving type the full weight compares equally weighted objectives. Leaving half its weight measures deletion. Use the same rule for both. In the reading-blind control, check identical predictions across readings of one question even though their targets differ. Measure variation within questions.
- Choose one setting by summed tuning declarations over all five seeds. The extended Direct run must match the ordinary trajectory through update 2,400, including the optimizer state. Report the chosen continuation length. A failed required rival leaves the stronger comparison unresolved. Its fallback measures operational behavior.
- Pin the arithmetic for final message selection. With score keys in units 2⁻³², let code 0 score zero and code 1 sum (2²¹, 2⁻³², −2²¹). Left-to-right binary64 gives code 1 a tied zero and code 0 wins. Cancelling the large terms first gives code 1 a winning key of one. Test canonical evaluation in Python and Rust, permutations, repeated rows, an inactive maximum and exact ties to the smallest active index. The evaluator must use the same winner as the exported student.
