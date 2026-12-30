# 85 · Common marginals and the second price

I checked [the decoder](../../scripts/campaign/decoder.py) and [tests](../../tests/test_campaign_decoder.py) against [§3](../CAMPAIGN_PLAN.md#3--predict-one-receipt-a-pair-or-a-return). No material implementation fault found.

- **Transport.** I expanded each unordered cell into its two orders, then computed the redistribution of excess to deficits and the double sum over both moves with rational arithmetic. The 456 hand cases included empty rows, whole missing blocks, negatives and unequal marginals. Local tables, repaired tables and agreed marginals matched within 1.7 × 10⁻¹⁶. Exchange symmetry holds to roundoff.
- **Units.** All 21 single-cell inputs reproduced the nine signed targets within 2.3 × 10⁻¹⁶. A repeated identical receipt keeps its full mass. The type sampling correction and the factors 12, 144 and 12 restore the correct first, gain-product and contrast-product units.
- **Price.** On [the two balanced witnesses](79_campaign_models.md) I independently summed both orders and every continuation mask. Both give .035625 on the north-2 branch at price 6.5. At 7, that contribution becomes −.015 or +.015. With two type-2 pieces the respective optimal gains are .419 and .404, issuing bytes 18 and 26. The four named tests using fixed examples passed.

**Limit of the repair.** Use marginal (.5,.25,.25) everywhere. Give the repeated type-2 block these probabilities and all other blocks the product of those marginals.

    .050   .225   .225
    .225   .0125  .0125
    .225   .0125  .0125

The decoder preserves this positive symmetric law. At 6.5 it prices checking at +1.65 by buying the last point only after a low. Yet the probability of two highs is .05. Under independent pieces conditional on a shared table it must be at least .5², by nonnegative variance. Common marginals ensure consistent first prices. They do not establish that a fitted pair distribution comes from the simulated population model.
