# 39 · Two forecast views, one paid experiment

**No material defect found.** I checked the native [operation 4](../WORKBENCH_WIRE.md) against operations 2 and 3 on 20 pairs. The grids, original ceilings, eight A trees and 21 B trees including every paid trial matched operation 2 byte for byte. Both forecasts and edited E matched operation 3. I independently reconstructed both E arrays and the displayed bands from the archived drawings and edits.

The [solver](../../src/bin/cam-advance/lab/trials.rs) checks every available exact forecast against the physical count on each support. I summed the declarations from the trials and verified all 27 exact rows, including these controls.

- Set B4113 sites 137 and 145 to zero. Raw has two work regions and reduced has four. Both exact rows correctly give 21 zeros.
- Set B3921 sites 36 and 87 to zero. Raw has one region and gives 21 unavailable markers. Reduced has two regions and gives 21 exact zeros.
- Exchange the limits at B4517 sites 120 and 123 to reproduce B4518. Predictions, current bands and paid trials agree with B4518, while the original E and original upper limits differ. Exchanging 5 and 6 at sites 88 and 95 instead changes the raw drawing and learned message while retaining the reduced forecast and every fixed-policy trial.
- B3921 and B3929 yield equal E and different requirements. Retain the lower limits in comparisons between jobs.
