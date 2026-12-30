# 0123 · Send a drawing to the forecast and keep the evaluator separate

## Subplan

Package just the three issued CPU forecast tables and the 1,960 second jobs of the [planned display](../docs/ANSWER_PLAN.md). Keep the original contact records including never selectable actions. Use the existing release reader to bind geometry, permissions, model identities, price choices and every byte of the numerical input. During a public build verify the calibrated answers by independent physical contact and the support maxima against the payment source. All operations here are on reported data.

1. Test from the published release with an independent binary reader, including named records, one row from each panel, every ID and the 21 support counts. Show how a preserved optimal count can hide an unpriced corrupted depth. Reproduce the mismatch separately from a bent payment table or a forecast assigned to a different drawing. Verify the limits of signed and unsigned conversions.
2. Write a deterministic, compressed, little-endian resource with a fixed identity and exact size. Calculate a digest of its plain bytes. The browser will check that before decoding the input. Preserve the price columns and their scale, including charge 96 in the column for 6. Keep the 17 shared matrices once per model. Never edit the original after unpacking.
3. Distinguish the seven projection **scores** from the seven actual paid outcomes on each drawing. The latter require four values each, for A and B declarations and survey passes. Look up by identity, not incidental row correlation. Reproduce the choices at the projection, confirm the totals, stratum counts, and that all issued questions in both the hypothetical and the true domains are present. Reject out-of-range values before narrowing.
4. Check the packed tensors against their complete original arrays, report cost and sizes and have the builder reviewed. Keep raw resources in ignored staging. The released instrument will carry the numerical resource with its local programs and human-facing text.

## Ordered byte representation

All multi-byte fields are little-endian. Header `CAMONE01` then four u16 counts (576, 1,960, 17, 3), three u16 method numbers (411, 111, 11), 21 support masks, 7 active prices, 12 charge masks, 7 × 13 u16 projection coefficients and 576 u16 ordinary A job numbers. Then the following sections.

1. For each B a u32 label, one byte each for panel, stratum and local matrix, two required sites, seven pairs of centers, 14 caps, two demands, and 225 bands of two bytes. Exactly 489 bytes.
2. In method order then ascending local matrix number, T and U in numerical order, [8,112,17] and [8,112,112,4] respectively. All depth fields are bytes.
3. For each B and then each method, 21 predicted counts, one price byte and 7 signed i16 scores. End each B with 21 actual full maxima followed by seven sets of four u16 payment totals (A declared, A passes, B declared, B passes). Exactly 185 bytes per B for all three checks and all outcomes.

Only a B's caps and demands, private copies of that model and matrix, and two local indices go to Rust for the small forecast. Only A and the second label and original B bands go to the physical program. Neither program sees the last section.

## Red run and survey source

The first run failed to import `scripts.answer`. Also test a plausible one-unit change to an individual pass count which leaves the declaration total intact. Bind the four payment fields to their actual independent recomputation. For each offered A match the command file to a unique partition row of kind zero in the full A bank. Gather those eight member records, count A successes and passes and count the times each pair (terminal support, member) occurs at each price. Multiply those multiplicities by declarations and passes in the 49 B trial rows of each second drawing. These counts reproduce every offered payment row. Their digests, including the B IDs, let a checkout build without the original trials. Store no trial data in the payload.

## Keep the comparison fixed

All four initial tests passed, including a one-unit change to a survey count at fixed payment and a change to an unused terminal depth. The review found that rewriting the answer *and its corresponding inventory row* discarded the latter protection. The menu search never needs that depth. Reproduce the replacement on the earlier builder, then fix the digest of the plain numerical resource to the one independently generated for these three releases. Use this same identity in the browser rather than computing a new expected value during export. This checks data consistency against the published code, with no claim that untrusted software can authenticate itself.

## Resolution

[Review 62](../docs/reviews/62_answer_payload.md) checked all the mark bytes, all 41,160 scores and the individual paid rows. The coherent replacement passed in the red run. It now fails at the release check, with no change to the original output. All four tests in `tests.test_answer_payload` passed with that new case enabled.

The plain resource occupies 22,571,076 bytes. In a separate six-worker run the checks and extraction took 35.6 seconds. It compressed to 1,760,733 bytes with zlib level 9 in another 1.5 seconds and decompressed exactly. The plain SHA-256 digest in [the exporter](../scripts/answer/payload.py) agrees with the independent reconstruction. The numerical worker and the page reader come next.
