# 68 · Can filtering measurements change the clock?

**The revised [clock](../../scripts/drift/clock.py) passes this review.** I exercised synthetic times and ZIP member names only. I found one way to change the cadence decision by dropping a pair and confirmed its repair.

## The missing pair

Take eight canonical visits in one run with actual triggers at seconds 0 through 7. The counters at the four second visits are 0, 1, 2 and 3. Pair 4 carries. Drop visits 3 and 4 before calling `events`. The unguarded clock sees gaps 1, 3, 1, 1, 1 and resets twice. Pair 4 now verifies on counter 1. Filtering a bad measurement could thereby improve a supposedly clock-only policy.

The revised iterator rejects that gap in the scheduled indices before using the next time. I repeated the case and checked that a missing timestamp represented by the minimum signed 64-bit integer and both out-of-range integers are rejected as triggers. Run the clock on complete scheduled runs before filtering any numerical observations.

## Independent checks

* I reconstructed the integer calendar by elapsed days and seconds and assigned pairs by checking the next stem within each month. All 727 tracker labels, 2,875 plate labels, 75 runs, 338 pairs and 51 unpaired tails agreed. The optional archive unit test stayed off. I ran the other nine [unit tests](../../tests/test_drift_clock.py) successfully.
* I generated 2,048 synthetic pair fixtures including malformed and future scans, moved every stamp explicitly and selected the maximum announced stem by scanning all candidates. For all nine settings the resulting 18,432 comparisons agreed on scan identity, hidden future status, ages, offers, anchor delivery, distinctness, sequencing and potential access. There were 116 positive access cases. Delivery and expiry allow equality. Sequencing uses strict separation from the shifted first sample as required by the [plan](../DRIFT_PLAN.md).

## Boundaries for integration

The inventory counts are a schedule check. Moving one tracker stem a second or the first plate stem a minute in memory can preserve them. Require the verified archive identities upstream. Decode missing timestamps as absent before checking first-sample announcement. Keep scan IDs and the future bit service-private. In the primary setting a pending scan starting just before the trigger and one starting just after it can have different audit fields while offering exactly the same information to the policy. Check this on the actual predictor inputs when that adapter exists.
