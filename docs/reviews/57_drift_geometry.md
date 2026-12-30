# 57 · Is this the same distance?

**Keep the recorded chord as the target.** The [design](../DRIFT.md) can price access to an indication on a fixed schedule. Even perfect forecasting of this target would leave open how much came from the machine, artifact, compensation or instruments. I checked the reference and the 64 joins in the 23–30 November and 5–6 June windows of [Study 37](../../papers/frumentarii/37_witness_age.md), using [2307 and 2312](../../papers/manifests/02_geometry.tsv) only.

## Preserve identity without giving away the reading

Fit translation and proper 3D rotation without scale over all 25 sites for each of the eight grid symmetries. All 64 scans favor the frozen reference quarter-turn. Point RMS ranges from 0.00343 to 0.00963 in file units, with the next fit at least 0.02597 worse. Varying just the fixed reference chord among these permutations changes pilot x by less than 0.000294 ppm.

Now duplicate a scan and turn **only its row index grid** counterclockwise once. The second chord takes original rows 4 and 0. At zero physical change the direct rule would verify on **39 of 64** such duplicates at c = 3. A ratio to the preceding scan also fails this identity test. Freeze the mapping. Audit its rank, margin and residual separately. An audit using the new coordinates may invalidate a physical interpretation, but cannot alter the purchase flag. If used to refuse a purchased reading, retain the fee and use the declared fallback. Test by shuffling positions alone with times and service status held fixed.

## The two samples have different ages

- Plate filenames give a minute. First samples occur 0–58 seconds after that boundary. Tracker starts differ from their stems by −29.98 to +29.03 seconds. Parse both formats numerically. Apply a relative offset consistently to plate stamps and their index before checking eligibility. Preserve tracker pairs. See the [clock tests](57_drift_time.md).
- At the trigger the last plate sample is 736–738 seconds old to nearest second. The actual row 0 endpoint is about 2,018–2,020 seconds old in November and 1,362–1,364 in June. Rows 0 and 20 span 1,070–1,072 versus 523–525 seconds. Report both endpoint ages alongside time since completion. Give a rival the scan duration when that timing is available before purchase. A 90-minute cutoff on completion does not bound the age of both endpoints.
- The lower laser endpoints are also about 37 seconds apart. A single rigid transform of a visit preserves length. A translation of only its last endpoint by three millionths of nominal along the chord fakes a 3 ppm change. The recorded lower chord direction differs by about 59° across the pilot windows, by at most 0.00217° within a pair. This supports using distances in each instrument's own coordinates. It cannot certify simultaneous geometry.

## Two different sensitivity checks

**Target with fixed actions.** As an illustration only, read covariance columns 0–8 as a symmetric 3 × 3 block C in actual Cartesian coordinates squared. For each endpoint use its own visit's actual unit chord u. Under independent endpoint errors the first-order scale of y is `10⁶ √(Σ uᵀ C u) / 0.520` over four endpoints. Applying a proper rotation per visit to the points and blocks together preserved the lower scale within 2 × 10⁻¹⁴ ppm. The minimum eigendirection of each lower block aligns with the endpoint vector to absolute cosine above 0.9979. Projecting on nominal +Y instead inflates the scale by factors of about 3.19 to 11.92.

The illustrative scale spans 0.554–1.784 ppm on lower Y and 1.154–4.342 on upper Y. A band of one scale around lower y crosses the |y| = 3 threshold in 3/22 November and 3/9 June pairs. Varying each June target inside that band moves the mean clock loss minus direct loss from −0.14223 into [−0.43146, +0.14700] before fees. Only disagreements contribute. Charging the direct rule 0.25 throughout shifts both limits down by 0.25. Neither archive README establishes the covariance convention, correlations or systematic errors. These bands have no asserted coverage.

**Input with fixed targets.** Allow each fresh plate endpoint a displacement of at most one millionth of the reference length, independently. Triangle inequality gives a sharp ±2 ppm on x, attainable along the chord. With anchors and purchases fixed this can switch 2/9 direct June decisions, giving paid mean loss from 2.62493 to 2.94842. Test both signed change and magnitude together. This is a chosen perturbation budget. Preserve the unperturbed recorded loss as primary.
