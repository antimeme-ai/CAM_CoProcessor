# 54 · One drawing and the evidence for choosing a rate

**Accepted after correction.** This [phase 6 and 7](../MARKS_PLAN.md#6--forecast-before-scoring) review used CPU with CUDA hidden, one thread, the five hand drawings and synthetic models and schedules. Four [predictor](../../tests/test_marks_one.py) and four [selection](../../tests/test_marks_selection.py) tests passed. I limited catalogue generation to the first five examples and skipped full material regeneration. No comparison inputs, published fits, held answers or accelerator results entered the checks.

## One drawing

A valid synthetic Direct regression archive for method 611 with all parameters set to 10³⁰ overflowed on 9003. The release procedure used its registered fallback 6. The original standalone command raised an exception. The corrected [command](../../scripts/marks/one.py) reports the failure and emits 110. Unknown external weights have no registered fallback. A broken archive still fails.

- All 501,760 displayed hypothetical member and cut-pair rows agreed with literal stocks in the calibrated examples. Changing the illustrative pair left the message untouched. The revised display separates decoded first depths from neural memory and supplies the score divisor where applicable.
- With access to the catalogue, training targets, calibration and deployment lookup disabled, a text drawing and local test weights gave the same scores, estimates where present and messages as grouped inference for all four dynamics and three Direct heads. Count projection needs the public fitting columns. Dynamics also need the Rust menu executable.
- Short CPU refits on one hand matrix matched independently constructed parameter archives byte for byte for arms 1–4, 11 and 12. Public schedule lookup checks the full deployment. The [proposed accelerator repetition](../../journal/0114_marks_one.md) remains a separate experiment.

## Rate selection

[Selection](../../scripts/marks/selection.py) originally accepted an encoder failure at seed 11 alongside successful dependent fits. It also accepted a failed selected JEPA start with unchanged multi-update timing controls. Both substitutions now fail. Propagating the encoder failure to all four dependent arms at each rate and using one update with overrun for all matched controls passed the roster check.

For 128 synthetic schedules with ties and shuffled row order, independent sums and signed seed comparisons matched all selected rates, the winning Direct source and shared-rate contrasts. The [payment check](../../journal/0115_marks_comparisons.md) reprices saved messages against full calibrated tuning counts. Device identity and elapsed times still come from the training records. Recounting payments cannot establish runtime parity.
