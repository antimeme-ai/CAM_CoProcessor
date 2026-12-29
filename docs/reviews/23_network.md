# Forecast network · Does the gradient follow the experiment?

**One corrected sign error.** In [the batch constructor](../../scripts/advance/network.py), unsigned orientation bits made one flipped sibling multiply its target by 255. Using the [synthetic fixture](../../tests/test_advance_net.py), draw 0, flips (1, 0), shuffle 0 and Joint, the first mixed coordinate became +13.1751800049 instead of −0.0516673726. The ordinary sampler already supplied signed integers. After conversion to signed bits, I compared every sibling, action and shuffle combination across six arms with unsigned 8-, 32- and 64-bit inputs. All 144 comparisons agreed with their signed counterparts on paths, targets and weights. All ten network tests passed.

## Independent calculation

I used invented inputs only. I rebuilt the [objective](../ADVANCE_PLAN.md#5--train-and-choose-using-only-fit-and-tune) directly from the original question pairs. I evaluated the two paths before subtracting siblings, applied orientation signs algebraically and computed covariance from pairwise differences. For normalized row masses w the covariance is

    Σ over i < j of wᵢ wⱼ (xᵢ − xⱼ)(xᵢ − xⱼ)ᵀ.

Each draw contributes two supervised sibling occurrences regardless of its reading count. Within the blank term each path gets half a draw. Within the mixed term the readings share a draw in proportion to their probabilities. The full loss combines those terms equally. The single-type controls get the whole auxiliary weight. I included duplicate draws, opposite orientations, unequal masses, large dummy values on padded rows, inactive codes, ties, zero labels, nonzero biases and two output scales.

Across all 15 arms, I compared 58 objective values and 1,224 complex-step directional derivatives against the explicit gradients. The largest absolute discrepancies were 1.78 × 10⁻¹⁵ and 2.67 × 10⁻¹⁵ respectively. I excluded the fixed target parameters from differentiation and checked their gradients stayed zero.

## Constants and inference

For identical sibling features, all-zero targets and a tied ranking loss, the predicted differences vanished exactly on 70 arm and batch-size combinations. Before multiplying by λ the loss was 0 on Full raw, 0.99 on Raw, Fixed and Spread only, and 1.98 on arms regularizing both sides. A collapsed representation can have a positive penalty and zero gradient. Keep the dispersion diagnostics.

For each arm I independently encoded invented band arrays, evaluated the scalar dot products and tanh, and checked reordered and repeated batches. The predictions agreed exactly. Signed score limits and half-grid ties chose the expected active code. These checks cover arithmetic and control construction. No fitting or evaluation outcomes were used.
