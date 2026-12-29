# Review of the signed removal and attention plan

Reviewed [implementation §§2, 4](../IMPLEMENTATION.md) at SHA-256 prefix `69d41474c0fa` against [design §§3, 5](../DESIGN_SPEC.md) at `c2ea2de797cd`. The revised design separates discovery, feedback and auxiliary supervision. Resolve the following choices before evaluating B. Examples are constructed unless attributed.

## 1. The endpoint can reverse the winner

**§4, line 49.** Replace “worst error remaining undetected” with the exact difference in design §3. Take two catalogues of absolute errors in µm, (100, 99, 1) and (10, 1, 0). At one probe P finds 100 and 1, while Q finds 1 and 10. Mean miss favors P, 4.5 against 49.5. Mean maximum among unpurchased sites favors Q, 50.5 against 54.5. Test both outcomes and require zero miss forever after finding any tied maximum. Rank raw scalar outputs without taking their absolute value or clipping negatives for learned magnitude models. Reserve the reporting tolerance for paired differences.

## 2. Condition every shared-opening control on the purchase

**§4, lines 45–49.** Save the empty-context score ordering before revealing anything. Force the nearest-centroid site, debit it, skip it in the frozen ordering and count its reading toward the best at every budget. Freezing after that reading lets the static control adapt once. Uniform continuation draws k−1 sites from the remaining pool. In (10, 9, 1) at k = 2, forcing 1 gives expected miss 0.5, forcing 10 gives zero and unconstrained uniform gives 1/3. Enumerate these as separate tests.

List the competitors that gate promotion before running. Include both raw arms, both direct arms, uniform, coverage, ridge and all three GP rules for discovery. Compare joint with its own frozen ranking and blind joint for feedback. Identify shuffle runs and reduced exposures as diagnostics. A test of the screening code should fail a candidate that beats every method except one GP rule in one stratum, even with a positive pooled mean.

## 3. Pin the GP prediction target

**§4, line 47.** A constant mean can still have spatially varying posterior uncertainty. Specify whether the spread used in both acquisitions predicts a recorded reading or a latent residual. For unit signal variance, diagonal noise 0.01 and one paid point coincident with an unpaid rounded point, latent variance is 1/101. Observation variance adds 0.01. This can change exploration. Use incumbent zero on opening. For signed normal mean zero and incumbent zero, expected improvement is σ√(2/π). Check sign symmetry and the deterministic limit max(|μ|−b, 0). The two-outcome example alone cannot validate normal tails.

## 4. Test information boundaries at the right instant

**§4, lines 37–45.** A read-only NumPy slice can retain the complete labeled matrix through its base. Give policies separately owned public arrays and paid values. At a fixed prefix, change every unpaid deviation and compare the entire next score vector. After a changed reading is purchased, later choices may diverge. For coarsening, resolve “original site order” as the canonical numeric XYZ key before rounding. Keep it external to features. Test a shuffled source and rounded collisions, including equidistant paid sites with opposite signs. Fix the rounding convention and a positive fallback distance on A.

**§2, line 19.** In a held-out chain 100 → 80 → 50, replacing 80 with 70 changes labels (20, 30) to (30, 20). Training statistics and the first prediction must stay fixed. A current-stock model using fitted fraction 0.2 must change its second prediction from 16 to 14. Keep the whole-part grouping key confined to splitting.

## 5. Exercise the scaled fallback independently

**§2, line 19.** For one subtype, take training changes (1, 2, 30) with prior volumes (100, 4, 50). An unseen tool at prior 20 should predict 10 from the median of row fractions. Dividing medians gives 0.8. Repeat for blank scaling and check the [audit](../../papers/frumentarii/01_learned_cam.md) fallback counts of one validation and five test rows. Widen vertices before cross products. Keep signed differences intact and apply the −0.00001 mm³ inversion threshold only to the flag. Six reported zeros have changed mesh bytes with tiny differences.
