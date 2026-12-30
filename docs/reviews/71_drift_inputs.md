# 71 · Can a future result reach the predictor?

**The revised [input boundary](../../scripts/drift/inputs.py) passes the synthetic checks.** I found one missing timing audit and verified its correction. No archive or recorded measurement was used.

## Missing announcement at the odd visit

Append a third plate stamped +3,180 s and sampled from +3,205 to +3,900 to the [test stream](../../tests/test_drift_inputs.py). The unpaired tracker visit at +3,200 s should record a future first sample under setting 0. Originally the iterator logged the trigger and skipped the plate entirely. That would undercount the [announcement audit](../DRIFT_PLAN.md#1--schedule).

The revised iterator binds the offer immediately at each trigger. I observed three plate timing requests and the third offer marked future. Only the two first-visit numerical anchors were read. Requesting the first pair left the third visit unread.

## Independent challenges

* I generated 51,030 combinations across the nine settings. I varied anchor delivery, malformed time prefixes, staleness and release boundaries, missing numerical values, signed indications and valid zeros. I reconstructed the notices from explicitly shifted timestamps, assembled the expected feature prefixes and recorded each numerical read. All agreed. There were 14,580 offered first plates and 41,958 compulsory verifications. Of 264 eligible purchases, 88 had invalid second values. Every attempt retained its charge. A subsequent decline returned neither a charge nor a value.
* I checked the eight clock features on another 400 paired decisions with within-run gap changes, including one nanosecond across the quarter-gap boundary. Shifting every trigger by 10¹⁸ ns left their histories unchanged.
* The eight input and nine synthetic clock tests passed. The optional archive test stayed off.

## What the caller must preserve

A session carries audit data outside the predictor. Supply only the designated numerical prefix to each estimator. Determine all purchase flags before sharing one read among purchasers. The extra first-plate fee uses the offer bit even if registration failed or the tracker forced verification. The fresh fee uses the attempted purchase bit even when the indication is absent. A zero indication is a measured value. The later decision driver must enforce these distinctions across methods.
