# 0150 · A population model without component labels

## Plan

Build the likelihood comparators of [§4](../docs/CAMPAIGN_PLAN.md#4--strong-alternatives-that-work-with-missing-replies). A group observation consists of the purchased high-west receipts. Under each candidate table multiply their conditional probabilities and only then average over the mixture. A deterministic logging decision contributes no factor depending on the table. Published west probabilities cancel. Never marginalize a purchased low as if the point were censored. Do not assign a grade where there was no purchase.

Fit one, two or eight equal components by penalized likelihood with four seeded starts and 128 EM updates, keeping the best penalized likelihood irrespective of post-fit decisions. Include the two-grade version with eight components. Compare a model knowing more about the generator, a fixed array of 1,024 possible tables with learned weights. Keep duplicates and the stated weight prior. Ignore completely uninformative groups in the weight update. A one-component model and the fixed grid supply two cold-start checks. Predict by averaging products over the fitted components. Every choice in a campaign updates those weights on all of its paid replies.

Test the likelihood by explicitly summing over hidden completions of selective transcripts. Compare one update with an elementary posterior on each campaign. Check regularization, missing types, multiplicities and independent fits, monotone penalized objectives, numerical stability, component exchange and the effect of merging two grades. Time fitting work separately from the population and price calculations. No acquisition policy gets access to the slot that generated its training campaign.

## Results

The grouped-likelihood tests first failed on the missing module. Six tests then passed, including comparing each possible selective transcript with an explicit sum over unobserved completions. A near-tied fit exposed a problem. To save arithmetic I removed unused histogram columns across the batch. Another task could change the resulting order of floating point operations. In a constructed case the winning start changed and 99 choices changed with it. The fixed grid also showed small numerical dependence on batch size. The binary fit could depend on how equivalent high grades were distributed across histograms.

Each new test failed on the earlier implementation. Fit the full set of 209 nonempty histogram columns in fixed order, with the binary variant combining counts as integers first to give 69. Perform a separate matrix-vector product per grid fit. Resolve numerical likelihood ties within 10⁻¹¹ of the maximum by start order, as recorded in [the plan](../docs/CAMPAIGN_PLAN.md#4--strong-alternatives-that-work-with-missing-replies). All nine checks passed. The pre- and post-correction runs gave the same development mean to eight places for all 25 model and acquisition combinations in each family. No comparison laws were used.

An early check at 512 examples under the primary price gave subsequent eight-component mixture net 69.693146 on productive records and 69.766393 on complete records in balanced development. In the independent family they gave 69.845648 and 69.898211. Do not equate this prospective advantage with repayment of collection fees.

[Review 86](../docs/reviews/86_campaign_mixtures.md) independently reproduced the fits and checked 64 variants of the neighboring data. The tie case contains no joint evidence about the two west grades. Reproducibility alone cannot settle their association. The merged model pools paid observations and assumes an even split on output. An ordered acquisition policy can still choose whether to seek a later answer based on the exact grade.
