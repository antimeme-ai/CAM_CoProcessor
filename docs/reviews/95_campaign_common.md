# 95 · Prices on common histories

I reviewed the [forced comparison](../../scripts/campaign/common.py) and [tests](../../tests/test_campaign_common.py) against [§6](../CAMPAIGN_PLAN.md#6--issue-decisions-without-the-evaluation-laws) and [the work plan](../../journal/0159_campaign_common.md). All seven tests passed.

**Corrected input mismatch.** Two quotes accompanied by just one ordered forecast produced six diagnostics of lengths 2, 2, 2, 1, 1, 2. A quote from a different forecast could show a large gain error with zero joint error. The revised checks rejected both cases and negative probabilities in either the pair or clipped receipt inputs.

**Independent accounting.** I enumerated all 2,401 ordered outcomes under seven synthetic laws, at both prices and with and without redraw. The test policies covered every admissible byte at each decision. Across 672 combinations the loss, changed decisions, investment and savings agreed within 3.2 × 10⁻¹⁵. Both orderings contribute to the weight of a mixed pair. Its state counts once. A changed continuation bit has a comparable reply only after the same first action. All common-history masses are per campaign started, totaling .9728.

**An extra purchase can break even.** At price 7 take four slots with percentage rows (2,8,90) and (2,49,49), and four with (90,7,3) and (87,6,7). Settle everywhere except an empty history with one high of each type. Asking type 2 earns −.52 immediately. Its three continuation contributions are −2.4004, 0 and 2.0604. Byte 26 buys an extra point over byte 18 on reply mass .00576. The expected treatment saving covers that point exactly. Both save .11830272 per start over the best fixed set on that state.

Replace one (87,6,7) row by (2,49,49). The companion alone now earns .935. Byte 26 earns 1.6679 above treating, so only .7329 conditional or .05628672 per start qualifies as additional savings. Neither example earns information savings after independent redraw.

**Error units.** Separate calculations of conditional prices, second-marginal total variation, clipped receipts, likelihood-weighted signed and indicator products and raw assignment error agreed within 3 × 10⁻¹⁴. I included asymmetric predictions, absent forecast replies and negative product estimates. The signed products retain west and permutation weights. Applying the true history likelihood again would double-count it.
