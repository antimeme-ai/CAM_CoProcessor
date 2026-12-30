# 66 · Can an earlier calculation take over the display?

**Accepted after correction.** I exercised the [saved instrument](../results/answer/lab.html) offline in Chromium with the real local workers. I intercepted their replies to test [control transitions](../../scripts/answer/app.js).

## Reproduced and closed

- Switch from example 01 to 02 and drop the physical reply without sending an error. Reset formerly left the same calculation pending indefinitely. **Restart calculation** now launches fresh workers and recovers A 3932 with two declarations becoming one. Restarting during a held forecast retained my edited reply of zero. Late success and failure callbacks from the replaced worker had no effect.
- Clear the B selector programmatically and dispatch a change. The earlier label still claimed B 12052 and an active edit. Invalidating A, body or prior also left retry stuck on an inaccessible control. The revised page clears both labels, hides results and restores the last valid selection on retry. I checked six empty selectors.
- The guide now correctly counts 1,080 drawings from ten unfamiliar shape groups, as in the [Marks report](../results/marks.md).

## Further checks

- I held both searches across a round trip between examples, delivered obsolete results and errors out of order, then issued 32 rapid depth changes interleaved with A and body changes. The final state matched A 3933, body 4, depth 2 and price 001 on both sides. Malformed messages, damaged resources and truncated replies failed visibly. Retry recovered after restoring valid data.
- In example 05, JEPA's winning branch declares for member 7 despite a self-contradictory opening. The calibrated refusal is visible alongside the proposed contact. In 04 both contacts are individually permitted but B cannot finish. All 333 extra declarations come from A.
- In 03, changing body 7 to 3 preserved the issued paid transcript byte for byte while B's surveyed deficit changed from 0 to 13. In 01, editing the reply to zero retained the same paid histories as 3 and triggered the inconsistency warning.
