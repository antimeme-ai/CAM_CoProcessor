# 67 · When can the distance or the decision change?

**The revised [plan](../DRIFT_PLAN.md) resolves the geometry and sensitivity concerns.** I used the 25-site reference, the 64 static tracker prefixes from 23–30 November 2023 and 5–6 June 2024 in [Study 37](../../papers/frumentarii/37_witness_age.md), and invented boundary cases. No policies were fitted or evaluated.

## The right reading

- The nominal prefixes coincide across these visits. Both nominal chords are 0.520. The upper endpoints arrive 186.017–186.084 seconds after their lower counterparts. Replaying a lower decision on the upper target changes both time and elevation. Keep the 36-row read behind issuance. An invalid upper-only row must leave the 11-row anchor and all actions untouched.
- Suppose both methods carry on a defined upper change of 9. On a second pair only the upper anchor fails. One method verifies at 3 and the other carries. Separate scored means would show 6 versus 9 even though the methods tie on the only comparable pair. Retain the verification cost in the audit. Use the common defined changes for every upper margin and reweight the surviving runs.
- Compute each residual as `1e6 * (ratio - 1)`. For the binary64 ratios 0.9999998 and 1.0000028 the difference is 3.000000000086267. Multiplying each ratio first and subtracting one million instead gives 3 and reverses the strict decision at that price.

## Can the same plate still pass registration?

Start with the quarter-turned reference. Move scan rows 0 and 20 (original reference rows 4 and 0) apart along their chord by 0.0706 each. Proper-fit point RMS is 0.01996870. A further outward millionth of the reference length per endpoint increases the indication by 2 ppm and RMS to 0.02006260. The fixed permutation still wins by 0.01984881 but now fails acceptance.

For a fixed transform the RMS change is bounded by the norm of the two displacements divided by five. Taking the minimum over rigid transforms preserves this bound in both directions. Each fit can change by at most 0.000093906 here, the winning gap by twice that. The [pilot margins](57_drift_geometry.md) clear both tests. Freeze numerical validity and flag any unproven case.

## Sensitivity checks

- Across 256 endpoint blocks the eigenvalues span approximately 7.66 × 10⁻¹⁵ to 4.99 × 10⁻¹⁰. Reject a diagonal block with entries (1, 1, −1) × 10⁻¹² even if its projection looks positive. For scale s, absolute drift spans max(0, |y| − s) to |y| + s. The lower bound can occur inside the signed interval.
- Let C clip to ±4. At x = 4 and c = 3, the example response `3 − C(t) + 0.9 C((|t| − 0.8)/0.6)` gives carry at 2, 4 and 6 but verify at 3.2. Include interior clipping points. When methods 12 and 14 both buy the same result, their verification actions remain identical across that interval.
