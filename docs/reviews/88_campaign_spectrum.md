# 88 · Attainable alignment and tied decisions

I checked [the finite fit](../../scripts/campaign/spectrum.py) and [tests](../../tests/test_campaign_spectrum.py) against [§5](../CAMPAIGN_PLAN.md#5--learn-a-pair-representation) on synthetic inputs. Both reported numerical issues are closed. All six tests passed.

## Two decisions changed by roundoff

For each listed (west, north) receipt, repeat it on all four pieces in 128 full campaigns. Smooth the combined 512-campaign log with strength 2. Use shared earlier predictions.

- Use (2,2), (2,3), (3,2), (3,3). At price 7 the previous width-20 reconstruction raised a zero offer on row 100 to 1.216 × 10⁻¹¹ after conditioning on a rare type block. It issued 27 instead of settling.
- Use (2,1), (3,1), (2,2), (3,2). At 6.5 the width-7 first choice on two of each type changed from 3 to 2 with array storage order. The bank is exchangeable across types and the cutoff gap is .000796.

The revised fit fixes reduction order and subtracts omitted directions from the empirical conditional. This is the same projection in a full nonconstant basis. Both layouts now issue 0 and 2 respectively.

## An actual tie can still matter

On the first log, singular values 7 and 8 coincide at .125200693. Exchange the type names on both axes of the chosen width-7 forecast. The bank is unchanged. Both projections attain loss 4.265651605. Their raw cells differ by up to .061519. At 6.5 the two first offers on two of each type swap between 11.714414 and 11.727729. A deterministic axis choice resolves reproducibility. The optimum loss alone cannot choose the first question. Sixteen rotations of the supplied singular bases preserved the canonical choice.

## Independent checks

I restricted the uncentered normalized table to occupied rows and columns, removed one unit singular value and padded the remainder. Across 86 cases spectra agreed within 5.6 × 10⁻¹⁶, with empty evidence distinguished from independence. On 57 positive-support banks, including rank zero, isolated and batched codes agreed exactly. Across widths 0–20 direct squared loss matched the independent optimum within 1.5 × 10⁻¹⁴. All full-width policies matched direct conditioning at both prices.
