# Experience design review · What can survive a remount?

[Experience §4](../EXPERIENCE.md#4--when-evidence-expires) is testable with the existing catalogue. These checks use the displayed body numbers, [goal numbering](../../src/fixtures.rs) and [response law](../DESIGN_SPEC.md#domain-and-forward-law). Apply the stationary contract in the counterexamples.

## Execute the exact command on the changed body

**Highest priority.** Equivalent actions under an observer's surviving bodies can diverge on the actual body after a replacement. Compute the winner and canonical command under the observer. Execute that command on the true surface even when the predicted branch for its reading is absent. Charge the action and survey the result after a fault.

For goal **1121**, blank, old body 3, the winning dwell at (11,4) can request 9 or 10 for the same predicted depth 6. The representative requests 9. On actual body 4 this gives 5, a contradiction and one unit unfinished. Substituting 10 would give 6 and a clean declaration. Reusing an old transition or choosing any convenient representative changes the verdict. The counts under a false contract depend on the tie rule.

## Count silent damage and silent shortfall separately

- Goal **1081**, old body 1, blank. Old readings are (5,0). One dwell at depth 3 centered on either (11,4) or (12,4) completes the predicted goal with equal optional removal. The earlier center wins. Bodies 1 and 5 both answer 3 and the tool declares. Body 5 removes 3 at each of (9,4), (10,3), (10,5), (11,2) and (11,6) outside the patch. The survey finds W = 0, V = 15.
- Goal **1441**, old body 5, blank. The witness reads (5,5). A dwell at (12,4) requesting 3 gets 3 on both 5 and 1. On actual 1 the survey finds W = 6 at the two tips combined, V = 0. Both examples give false declarations after a change.
- Goal **1081**, old 4, new 3, current depth-7 prefix. Both weak responses read 4. The predicted dwell at (11,4) requests 6 for depth 3, but realizes 4. Its contradicting reply comes after V = 5. Count this as a work-action conflict, even though no earlier work action occurred. Separate the first conflicting reply from the first excess, allowing the same action to cause both.

## Verify the cost and multiplicity

The stationary and response-preserving contracts each reject exactly **34,560** depth-5 prefixes and **28,800** depth-7 prefixes. At 5 the four groups have size 2. At 7 the sizes are 2, 2, 4. Subtract the sum of squares from 64 and multiply by 720. The other contracts reject no prefix. Retain all these trials. Across eight bodies, the already spent current material is 252 or 378 units respectively. The old diagnostic costs another 252 across eight, plus two interactions and one survey per old piece. Forgetting the paid answer isolates information value. Skipping the diagnostic entirely has identical current outcomes in the reset comparison and avoids those old costs.

On valid transitions each current body occurs once per compatible old body. [Study 15](../../papers/frumentarii/15_rule_limits.md) predicts the following totals by multiplying the matching unrestricted property count by that multiplicity.

| Contract | Multiplicity | Valid trials | Accepted current pieces |
| --- | ---: | ---: | ---: |
| Stationary | 1 | 17,280 | 11,772 |
| Radius preserved | 4 | 69,120 | 41,792 |
| Response preserved | 2 | 34,560 | 7,584 |
| Unrestricted replacement | 8 | 138,240 | 27,296 |

The [contact study](../../papers/frumentarii/17_contact.md) shows that removing a tool for measurement can itself change the mounting. The assumed transition must cover the interval from the informative action through reuse, including any such disturbance. An old blank's ring still describes its original cut. Reading it after replacement supplies no evidence about the new radius without that contract. Keep these discrete checks separate from claims about dimensional accuracy or measured rates of change.
