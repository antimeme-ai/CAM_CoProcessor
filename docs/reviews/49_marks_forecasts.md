# 49 · Releasing the forecast

**Accept the corrected [release path](../../scripts/marks/forecast.py)** for [phase 6](../MARKS_PLAN.md#6--forecast-before-scoring). I used the five development drawings, synthetic variants and invented models on CPU only. All 11 [tests](../../tests/test_marks_forecast.py) passed. I made no held forecasts or comparison measurements.

## Failures found and reproduced

- Two valid Direct regression models with the same configuration gave all 0s versus all 7s on the five hands. I zeroed the parameters and set just the final bias for column 0 or 6 to one. The initial release accepted a replacement under the same method. The revised command binds schedule and model bytes in `weights.tsv`. Substitution after binding now fails. Use the checked deployment for release.
- Finite parameters of 10³⁰ caused nonfinite Direct outputs and originally aborted the cohort. I also built a model that failed only when the wide intermediate dwell had a positive cap. Near succeeded cold with code 0, then Plus caused overflow in the batch. The corrected run issued fallback 6 on every row of that method, logged (611,0,1,0) and let the next model issue 7. A training failure has a separate flag. Exclude affected comparisons from promotion.
- The missing-pattern report originally used the batch's sorted matrix offsets and zero-based radius. It now matches the input audit's global matrix numbers and radii one and two. Fitting the local lookup on Near alone and releasing the five hands gave exactly three missing occurrences by independent six-bit distance and numeric tie order. The separate `matrices.tsv` still correctly indexes the stored arrays by local offset.

## What to check when consuming a release

- A standalone `Answer.read` checks array shapes, depth ranges, count bounds and the issued-price projection. On earlier reference 11 I replaced U with zeros. Reading still returned the saved count sum 84 while replay of those marks gave zero. Removing two of three matrices also passed a standalone read. At scoring verify each file against the committed inventory, require the exact matrix count and independently reconstructed drawing-to-matrix map, and compare the issued price columns with the archive. Replay the relevant restricted search before interpreting continuations. All 14 original hand-reference digests and sizes matched.
- After deleting a synthetic source directory, the copied deployment worked with calibration and fitting-file reads trapped. Fresh parameters for all four dynamics variants and three Direct heads produced identical scores after reload on 513 reordered hand drawings with exchanged inert corners, including positions 255, 256, 511 and 512. The stored T and U arrays also agreed exactly where applicable.
- Compare load and computation separately in timing tables. The current batch call reloads learned weights and reuses an already loaded reference configuration. Charge one load on either side for a cold comparison.
