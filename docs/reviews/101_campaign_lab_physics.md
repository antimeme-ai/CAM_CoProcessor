# 101 · A stateless request can check only the supplied path

[Plan](../CAMPAIGN_LAB_PLAN.md) · [Earlier witness](100_campaign_lab_physics.md) · [Controller](../../src/campaign/execution.rs)

**Bind the exact proposal.** Include a separate override flag for every historical or proposed decision. Require the issued byte on unedited choices. Permit edits only at the current fresh row, including an explicit selection of the same byte. Reconstruct the changed policy using those flagged rows, replay through the original controller and require the complete intent at every serial. Check the pending intent on the physical call even when the ticket matches. On the earlier row 3 witness, changing 2 to 6 leaves the ticket unchanged and reverses the commitment after a low.

**Zero is a decision.** With profiles (22,0,0,0) at fee 13, the original trace reaches row 0 at serial 8. Byte 3 asks on piece 0 and earns −24.5. An override to byte 0 treats it and earns −30. Neither zero row nor zero byte can stand for an absent choice. Reject an edit during a compulsory T, on a committed companion or after settlement starts.

**Scope the stale-input test.** Neither a ticket nor a learned rule contains its fee. An all-zero policy and identical receipts work at either fee. Compare an immutable path header against the requested model, policy version and price, or bind them in the host and restart explicitly on change. A coherent replacement of the whole path cannot be detected by stateless replay. The same holds for two indistinguishable hidden profiles.

**Wire and replay tests.** Use explicit operation tags, exact lengths for zero through sixteen receipts, fixed byte order and signed money in at least 16 bits. Full inspection of four copies of profile 22 earns 248 half units at fee 13. With four copies of profile 10 the first north returns a low and leaves −161 before compulsory treatment. Reject invalid tags, truncated fields, appended records and unused overrides. Validate the entire input before producing a response. Suspend only on verified prefix exhaustion.

Interleave two sessions in one module. Follow a successful terminal survey with an empty preview, a malformed purchase and a valid retry on the other session. Compare returned bytes with fresh native calls. No stale survey bytes, partial receipt, persistent policy edits or extra debit may survive the sequence.
