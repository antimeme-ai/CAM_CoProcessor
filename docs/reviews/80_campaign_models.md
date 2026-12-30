# 80 · Campaign learning and comparisons

The [implementation plan](../CAMPAIGN_PLAN.md) now distinguishes the observation law, the fitted law and a priced choice. I found no obstruction to the last-two comparison. Several tests matter for what a positive result would mean.

## What the objective fits

For the smoothed bank P write r,c for its marginals and M for the centered, standardized matrix in [Study 49](../../papers/frumentarii/49_joint_targets.md#an-exact-control-for-joint-embedding-prediction). Let q be the raw decoder before clipping. If the target codes have weighted mean zero and covariance I, then

    Σₕⱼ Pₕⱼ ‖Fₕ−Zⱼ‖²
      = d − ‖M‖² + Σₕ rₕ Σⱼ (Pₕⱼ/rₕ − qₕⱼ)² / cⱼ.

The squared matrix norm sums all squared entries. Expand the right side using qₕⱼ = cⱼ(1 + Fₕ·Zⱼ). Test the identity and derivatives through both F and the whitening transform at arbitrary parameters. A win over categorical cross entropy could come from this weighting, the decoder, or how often reconciliation repairs it.

**Separate learning the target from choosing a good basis.** In addition to random fixed codes and free per-history SVD predictions, hold the purchased bank's width-seven SVD target fixed and train the same context network. Keep the same decoding, prices, starts and update budget. This isolates adapting the target jointly with a restricted predictor. A free table changes the predictor too. Raw trainable counts and effective independent directions differ under whitening.

**Remove the constant before decomposing.** Work in the explicit orthogonal complement of √c. When singular values vanish, selecting twenty right vectors of the unconstrained matrix can include a component along √c. Use an independent bank P = rcᵀ and the prior alone as tests. Require centering, whitening and full-width recovery even with repeated zero values. Compare reconstructed laws and choices across equivalent bases. Use a deterministic convention at a tied cutoff.

## What the evidence contributes

For a population let v be the 21 probabilities of an unordered pair. In the expected raw bank the length-two part of P−rcᵀ is proportional to Cov(v), since history and target use four distinct jobs. Eight possible populations give centered rank at most seven. The coordinates of v span the fifteen polynomials through degree two in the four free row probabilities. A positive share of the full-support Dirichlet prior therefore makes this block rank fourteen. The empirical bank can have twenty directions. The revised plan correctly separates the spectra. Use normalized expected counts for the population calculation and label the prior contribution.

The prior itself makes a purchase. At empty history it gives probability .5 of a high, rising to .75 after one same-type high. The same-type pair earns −.5 + .5 × 2.5 = **.75** over treatment. The mixed pair's first question loses .5. Integrate the prior once across all history and target positions. Drawing a fresh row for each would erase the distinction.

For the [selective log](../../papers/frumentarii/53_one_extra_point.md#four-particular-triggers-suffice) shrink primitive event rates using their own opening counts before subtraction. Zero observed 231 events with eligible openings is evidence. Missing two-of-each openings leave the lower mixed term prior-only even with 223 observations. Test all three conditions and the 231 versus 321 distinction. The [four-trigger result](../../papers/frumentarii/54_four_triggers.md) guarantees identification in the limit, not a useful finite fit.

## What changed the decision

- **Erasing dependence.** Suppose each current gain is −.1 and the second estimate after every first reply is +.5. Checking now prices at +.4 although no reply changes the second decision. Multiplying the two original marginals would erase the gain. The revised order-specific product in §6 correctly preserves +.4. Keep this case as a regression test for the updating method and unreconciled local tables.
- **Matching planners.** Compare shared JEPA against the same earlier predictor with each competing last-two method, including neural singles and mixtures. Name the shared and complete variants explicitly in the promotion comparisons. A win only against a complete rival can come from the earlier predictor. With binary replies under a coherent pair law, equal immediate gains tie on first order. The graded example in [Study 52](../../papers/frumentarii/52_piston_rods.md#when-does-the-joint-prediction-matter) tests that distinction without using rod observations.
- **Units and isolation.** Restore the factors 12, 144 and 12 on the signed means, gain products and contrast–gain products. Check both prices against [review 79](79_campaign_models.md). Initialize each network matrix with its own fan sizes, excluding the batch axis. Repeat an isolated fit in a reordered batch with a defective neighbor. A failed factorization in one fit must not contaminate the others or change the denominator.

The revised plan includes the fixed SVD neural control, null-space handling, order-specific marginal test, prior spectrum and shared planner contrasts. I see no remaining design blocker. The comparison concerns this finite predictive model. Claims about other latent objectives and physical inspection costs remain open.
