# Design review 01 · Can an observation earn its place?

Reviewed the [design, §4](../DESIGN_SPEC.md#4-can-one-observation-calibrate-a-new-body) and [synthesis, experiment 3](../../papers/00_frumentarii_synthesis.md#three-experiments-and-the-limits-of-each) on 2026-12-29. **Keep the descriptive replay. Resolve two ambiguities before interpreting calibration as useful.** A reasonable choice of how far to carry the measured residual reverses the result. Even perfect decisions on the proposed targets can be achieved while ignoring the reading.

The calculations below use the original [NIST Experiment 01](https://doi.org/10.18434/mds2-3023) and [Experiment 02](https://doi.org/10.18434/mds2-3121) cutting records. The [study 03 diagnostic](../../papers/frumentarii/03_physics.md#clocks-signs-and-consequences-of-a-mistaken-join) gives one retrospective load label per pass. For review arithmetic I rounded each to 0.01 N **before** fitting. Preserve full precision in the actual comparison. These cases have been inspected. They can challenge an inference and check arithmetic, never serve as blind validation.

## 1 · High priority. Does a residual transfer across speed?

In the principal holdout I fit each 01 direction separately by ordinary least squares with an intercept and slope for each speed, using only passes 1, 3, 5, 6, 7 and 9. Take the equal mean of the two predicted responses as the frozen estimate μ. It coincides with pooled least squares here because both designs are complete and identical. For a calibration condition c let d = y(c) − μ(c).

| Query pass | Frozen μ, N | Measured 02, N | Measured minus frozen, N |
| --- | ---: | ---: | ---: |
| 2 | 171.81 | 173.18 | +1.37 |
| 4 | 269.31 | 266.45 | −2.86 |
| 8 | 163.45 | 190.93 | +27.48 |
| 10 | 264.83 | 273.37 | +8.54 |

The absolute difference of the two fitted sources is largest at pass 7, where they predict 102.17 and 123.36 N. The observed 146.08 N gives d = 33.315 N. Here is what two interpretations of “additive residual” do. MAE averages four queries. Choices and mean regret use the three targets in increasing order.

| Rule | MAE, N | Chosen passes | Mean regret, N |
| --- | ---: | --- | ---: |
| Frozen | 10.06 | 8, 2, 10 | 14.14 |
| Add d everywhere after pass 7 | 24.68 | 8, 8, 2 | 26.04 |
| Add d only at the observed speed after pass 7 | 8.71 | 2, 8, 4 | 0 |
| Add d only at the observed speed after pass 6 | 14.32 | 2, 8, 4 | 0 |

Repeating the entire fit at segmentation fractions 0.35 and 0.65 preserves the reversal. Averaged over the six possible calibrations, global and speed-specific additive updates respectively give MAE 14.94 and 10.19 N, mean regret 16.12 and 7.07 N. A single purchased observation supplies no evidence for a cross-speed law.

**Correction.** Declare both scopes separately for residual and gain. Specify how to handle a nonpositive denominator. Compute agreement and disagreement from the two source fits before seeing any target reading. Report the six choices and equal-weight average on each fold, including failures. Reset between choices. Do not select update scope or calibration after seeing the queries.

## 2 · High priority. Zero regret can ignore the reading

In the principal fold, add any constant from 9 to 64 N to just the higher-speed predictions, independent of the observation. This always selects 2, 8, 4. At 9 N the MAE is 5.79 N. At 64 N it is 24.05 N. Both get zero regret. The lower end reverses the order of predictions 2 and 8. At the upper end pass 8 is still closer to 200 N than pass 2 and farther from 250 N than pass 4. This range was constructed after seeing the labels. It illustrates why regret cannot establish calibration. Exclude this constructed offset from the competing estimators.

Persistence has the opposite problem. Every candidate ties for every goal. Always choosing pass 2 gives mean regret 26.04 N. Always choosing pass 10 gives 57.14 N. Uniform tie resolution has exact expected regret 38.38 N. The reading has no influence on any of these choices.

**Correction.** Record the ordered predictions and gaps to the next best option, tie counts, choices before and after the reading, and both errors. Use a fixed numeric option order with a declared precision rule. Include the exact random-choice expectation. Check that withholding the reading recovers the stated prior, and whether a change of the reading at fixed descriptor can change a decision. A change that helps one target can hurt another. Score the same decisions on all rotations. With setup 1 of 01 held out, the frozen model already attains zero regret and the measured gap between passes 2 and 8 is just 0.06 N.

## 3 · Medium priority. Distinguish model error from setup change

- The higher-speed line uses two distinct feeds, passes 7 and 9. It has no residual degrees of freedom within a source. Query 8 interpolates, while 10 extrapolates. The two lower-speed queries both interpolate. In 01 setup 1, fitting its **own** higher-speed responses gives 159.89 and 275.33 N at 8 and 10. The corresponding observations are 175.61 and 255.29 N. Large errors with opposite signs arise without any setup transfer. Report signed errors by pass and mark extrapolation. A separately labeled evaluator-only fit using all six calibration responses on the held-out setup can show the size of this effect. Keep it outside the one-observation comparison.
- “Closest source response” has two meanings. At pass 3, 02 measures 226.14 N. The two **observed** source loads are 228.81 and 237.44 N, so setup 1 is closer. Their **fitted** values are 215.93 and 225.19 N, so setup 2 is closer. Declare which is compared and which curve supplies subsequent predictions. A model-selection comparison naturally uses fitted values for both.
- An unseen direction on 01 shares its machine with a source in either reverse rotation. Only the principal 01 → 02 comparison withholds a complete machine. Its holder, projection, direction, time history and measurement setup change together. Keep the two reverse rotations as separate challenges. Neither the folds, the six possible calibrations nor the windows within a pass are independent replications.

## 4 · Evidence boundaries to preserve

The experiment asks how much an archived observation would help predict another **recorded condition**. Some calibrations have later pass numbers than the queries. No replay here establishes that a different first cut leaves the next response unchanged. Keep only the nominal shared descriptors and one released scalar in the observer. Exclude timestamps, capture lengths, path strings, direction labels, calibration file identities, acquisition order and censoring flags. Retain the flags for evaluation. Pass 1 of 02 reaches the end of capture before trimming. Report its influence separately.

Require exactly 30 matched force records after the known exclusions. Check uniqueness of both pass keys and numerical payloads, with an explicit quarantine for the 02 pass 11/12 duplicate. Specify percentile interpolation, earliest longest run on ties, strict threshold, and rejection of a run with fewer than three bins before trimming. A norm survives a mistaken axis swap or sign change. It cannot certify a directional measurement. The initial half-second mean is an offset assumption. Varying the activity threshold alone cannot quantify uncertainty in that assumption.

The [stationary impact comparison](../../papers/frumentarii/03_physics.md#a-second-observation-that-actually-distinguishes-the-bodies) supports the synthesis’s narrower point. Pass 3 differs by 2.67 N between 01 setup 1 and 02, while stationary X response peaks differ sharply. Those peaks occur at **different frequencies** chosen by acceleration per force. The derived 0.213 and 7.619 µm/N are dynamic displacement magnitudes at those frequencies. They supply neither a static compliance ratio nor a causal explanation of the load residuals. The impacts are a separate measurement on the experimental assembly. None measures stock left by the query pass. I found no conflict with the synthesis’s separation of load, dynamics and final geometry.
