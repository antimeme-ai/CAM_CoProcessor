# Workbench plan review · packing the geometry forecast

**Accept [the plan](../WORKBENCH_PLAN.md) with wide arithmetic.** I checked the fitting archive named in the [deployment record](../results/advance/ordinary/deployment.txt) and the [released forecasts](../results/advance/hybrid/hybrid.tsv). The 1,532 examples compress to 576 distinct descriptors. Maximum field values are 42 for features, 17 for multiplicity, 119 for summed costs, 1,498 for c and 768 for u. Check the packed projection against the active dictionary in 311. Three equal-descriptor groups include different costs.

Use these unedited cases as tests before trying [the edits](32_hybrid.md).

- **B3945.** At attained depth 3 the [useful removal](../../scripts/advance/footprints.py) triple is (6,9,3). Sum each covered demand capped at 3. Maximize the joint minimum on one path. Taking the smaller independent maximum gives 6. The ten distance-zero examples sum to (1,1,10,10,10,30,10,0,10,30,50,70). Multiplying a representative by ten corrupts this row.
- **B4457.** Two examples match at distance zero, yielding 010. Accumulating absolute differences in a byte admits two more at distance 512 and changes the answer to 110. Widen before summing.
- **B4049.** Compute signed products and differences in i64. Code 111 wins at 15,198. Code 100 scores −41,939, which wraps to 23,597 in signed 16-bit arithmetic. I reproduced 11 wrong messages on the 1,176 released Bs by narrowing final scores alone.

Keep unavailable exact results explicit. The [support table](../results/advance/hybrid/support.tsv) pads connected B3921 with zeros. After setting U(12,5) and U(13,5) to zero those same 21 zeros are an exact prediction. Require denominator one for exact prices, including structural zeros. Test both unused (255,0) slots on the original and a single real zero followed by padding on the way to the edited case.
