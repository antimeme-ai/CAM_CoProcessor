# 69 · Can a different plate pose earn the same mark?

**The revised [chord calculation](../../scripts/drift/chord.py) passes review.** I used generated arrays and only the 25-site plate reference in [2307](../../papers/manifests/02_geometry.tsv). I opened no tracker records or dated scans.

## Handedness and assignment

I constructed the eight permutations by integer row and column transformations and solved the rigid fits by maximizing the rotation objective over unit quaternions. Across 256 translated, rotated, perturbed or reflected cases, all 2,048 point RMS values agreed with the implementation within 8.2 × 10⁻¹⁴ in coordinate units. Acceptance and rank agreed. Moving the two endpoints oppositely by a millionth of the reference length changed the indication by ±2 ppm on the passing examples.

For the actual reference, the fixed correspondence takes scan rows 0 and 20 to reference rows 4 and 0. Reflect a correctly ordered copy. The best proper rotation leaves RMS **0.05145716**, twice the smallest singular value of the centered reference divided by five. By the triangle inequality, a scan within 0.02 of the reference has its exact mirror at least 0.03145716 away under that assignment. The two cannot both pass. This relies on the reference geometry. Scaling the synthetic test plate's vertical coordinates by 0.01 lets its mirror pass at 0.001991 RMS. A proper rotation alone cannot establish physical handedness.

I also reproduced the [registration boundary](67_drift_geometry.md). Moving the two reference endpoints out by 0.0706 each passes at 0.01996870 with the stability warning. Another millionth per endpoint fails at 0.02006260.

## Projection and corrected cases

* On 1,024 generated pairs over both elevations, I formed covariance blocks as F Fᵀ and compared the projected endpoint variance to the squared norm of Fᵀu for each actual chord direction u. Maximum scale discrepancy was below 1.8 × 10⁻¹⁵ ppm. This checks the arithmetic under the assumed frame and independence.
* Changing the template's nominal endpoints oppositely by 9 × 10⁻¹¹ each formerly passed pointwise tolerance while missing the chord tolerance. The revised code rejects this change in either the template or the visit at either elevation.
* Finite diagonal variances of 10³⁰⁸ or 5 × 10³⁰⁷ formerly overflowed when adding endpoints or visits. A length of 10³⁰⁷ against unit reference also produced an infinite residual. These deliberately extreme cases now raise errors. Missing covariance still leaves a valid length intact.

All nine [tests](../../tests/test_drift_chord.py) passed. Keep the 11-row anchor and 36-row alternate extraction separate as required by the [plan](../DRIFT_PLAN.md).
