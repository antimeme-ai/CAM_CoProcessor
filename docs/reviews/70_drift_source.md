# 70 · What can the measurement reader expose?

**The revised [adapter](../../scripts/drift/source.py) passes this review.** I used generated Parquet members and calendar labels only. The seven synthetic [tests](../../tests/test_drift_source.py) passed. The archive test stayed off.

## A pilot window was too wide

With canonical names and valid synthetic records the pilot originally returned upper tracker readings for 22 November 2023 and 4 and 7 June 2024. The plate reader accepted 22 November too. Checking only the month depended on which archives happened to be present.

Both instruments now use the same two windows, from 23 November up to 1 December and from 5 June up to 7 June, excluding the end dates. All three outside dates now fail before requesting member bytes. I also displaced the first November label and verified that the issuance reader refused to read it as the nominal template.

## Prefix and channel checks

I constructed 12 dated runs with a pair and an unpaired tail in each. Across all four scopes, tracker time requests of lengths −1 through 38, both tracker chords and both plate operations, 6,144 calls agreed with an independent permission table. Denied requests made no member reads. One-nanosecond spacing near 1.78 × 10¹⁸ ns survived exactly.

During issuance I recorded a single time column and one row at a second trigger. The anchor requested time and six position columns through row 10. Only the three nominal columns of the template were needed. Separate plate reads selected time, channels 6–8 and reference XYZ, each capped at 26 rows to detect overlength scans. Records ending at 10, 11, 35 and 36 samples admitted neither chord, the lower only, the lower only and both respectively.

Duplicate selected columns, timezone-bearing timestamps, microsecond timestamps and single-precision coordinates failed their respective selections. A malformed plate timestamp can still accompany a numerically valid spatial chord. The [clock](68_drift_clock.md) must withhold that scan. The next integration check should confirm that no numerical reader is called for such an offer or for an unpaid second scan.
