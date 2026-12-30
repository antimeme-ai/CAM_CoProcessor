# 0129 · What can the tool tell from the clock?

## Subplan

Implement the [schedule and delivery rules](../docs/DRIFT_PLAN.md#1--schedule) independently of site measurements. A valid input table has exactly the tracker and probe members identified in [Study 37](../papers/frumentarii/37_witness_age.md). Read only their names for the calendar. No held sample times or coordinates at this stage.

1. Parse time labels as integers with a stated precision. Detect duplicate or malformed member names. Number visits, runs and pairs independently. Reconstruct the monthly counts without consulting file bodies. Compare the streaming clock to a hand calculation on paired starts, unpaired tails, one nanosecond gap and reset boundaries, and a change of month. Alter later events arbitrarily. No current decision input may change.
2. Expose one tracker trigger at a time. Use only its first time stamp until the first visit of a pair has earned an anchor prefix. Keep the release and expiry clocks separate. At each trigger select the newest announced scan before checking its completion. Apply a clock shift before selection. Hide all ages on a pending result. Compute eligibility from recorded first plate and tracker delivery, the new result's distinct identity and the time of its first sample. Verify against the [review examples](../docs/reviews/67_drift_time.md).
3. Separate what the timing service can see from what it can tell the decision maker. A counting source should fail the test on any unwanted trigger, excess prefix or forbidden value column. Confirm that clocks which differ only by a hidden future produce identical method inputs. Challenge the delivered timing on the pilot later, behind the actual Parquet adapter. Seek an independent boundary review.

## Results

The tests initially had no clock module to import. On the first real calendar run the parser also rejected the tracker directory's `.gitkeep` placeholder. Ignore that exact path. Malformed timestamps and duplicate measurement labels still fail. The two verified calendars give 727 tracker triggers, 2,875 scans, 75 runs, 338 paired decisions and 51 unpaired visits. The 77-start August run accounts for 38 pairs.

The [independent review](../docs/reviews/68_drift_clock.md) dropped one pair in an eight-start sequence. This changed the last cadence decision. A new test reproduced the missing continuity check. Require the position and tracker index to advance by one within a run. Skip no trigger after a bad measurement. All ten tests, including the original file inventories, passed after that change. The archive identity check in the reader binds exact names. Only the timing service uses an index or an early announcement flag.
