# 83 · Can we reproduce the four pieces?

[Plan §§2 and 7](../CAMPAIGN_PLAN.md) · [Study 51](../../papers/frumentarii/51_west_first.md) · [Acquisition](../../scripts/campaign/acquire.py) · [Law](../../scripts/campaign/population.py)

No discrepancy on development. I used split 0 only. All six draw and acquisition tests passed.

- I reproduced both Study 51 streams and sorted each law as eight **paired** rows of six numbers. All 4,096 historical and 24 development keys were distinct. Sorting the two west types separately would erase their coupling.
- Starting from the specified seed addresses, I split each raw PCG64 word low half first, made bounded draws by multiplication with rejection and reconstructed every development law and all 1,179,648 profile bytes. The SHA-256 prefixes of the contiguous byte arrays were `169a428bec98be6d` for laws and `fa35264740dfdeaa` for profiles. Preserve the 4,096 draw size before slicing. A shorter call changes where the west draws start.
- I verified all six logs against the same profiles, including paid replies, stroke counts, point counts and material. Across 294,912 starts, sparse bought 3,626 more points and saved 1,958 strokes over productive, a total difference of **−73** at 6.5. Intermediate bought 5,326 more and saved 2,886, giving **+13**. These are checks on paired training bills.
- For each task I expanded the base-seven case index with piece 3 fastest. Summing products for a shared slot and multiplying sums for independent slots matched all 115,248 integer weights and every one-piece marginal. The largest common denominator is 4000⁴. Even 8,800 hundredths of removal times that denominator fits signed 64 bits for one policy. Widen or divide before pooling.
- Enumerating ordered histories then sorting and deduplicating gave 210 count vectors. I checked every byte at every policy position against the available types and the two-piece commitment rule. Of 72,960 combinations, 1,399 passed. The 119 active rows include the two initial singleton states. Later singleton actions are already committed.
