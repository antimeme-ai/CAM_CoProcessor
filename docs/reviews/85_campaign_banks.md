# 85 · Which receipts enter a prediction?

[Plan §3](../CAMPAIGN_PLAN.md) · [Banks](../../scripts/campaign/banks.py) · [Tests](../../tests/test_campaign_banks.py)

I found no discrepancy in assignments, prior, backoff or access to evidence. All five tests passed.

- I gave each of the 2,401 ordered outcomes its exact probability by drawing west, then drawing north from one urn per high type. Each urn starts at (2,1,1) and gains four of the drawn grade after every purchase. Enumerating unused, history and target roles on distinct pieces reproduced every prior cell within 2.3 × 10⁻¹⁶. For four identical (2,1) receipts the probability is 7/1000. Their six assignments supply **21/500** to the cell with two such earlier receipts and two such targets.
- I recomputed both backoffs with fractions on two 64-campaign development logs and a log of only west failures. Deleting a grade appearing twice gets twice the weight. Single denominators are specific to the target west type. The pair denominator spans all 21 cells. Both agreed within 2.3 × 10⁻¹⁶.
- For the two tables in [the draw tests](../../tests/test_campaign_draws.py), I summed the probabilities of all hidden completions for every paid log under each schedule at both fees. Every sum equalled the opening probability times the mixture average of products over **purchased** grades. A paid low contributes a factor. An unasked north contributes one. At 6.5 the productive and sparse rules yield 909 and 973 distinct ordered logs respectively. Validate the order before reducing to counts.

Keep the complete acquisition file as the source for `full`. A preselected subset of selective campaigns where every high happened to be inspected could pass receipt validation. The rows alone cannot reveal omitted campaigns.
