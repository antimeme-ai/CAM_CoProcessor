# Code review · Reading the intervention records

I checked [the reader](../../scripts/interventions/streams.py) against [the binary contract](../INTERVENTION_PLAN.md#7--exact-file-and-replay-contracts-after-review) using synthetic records and the twelve fitting goals in `small`. The original checks accepted five inconsistent records. The revised reader rejected all five and accepted the unmodified streams. All 16 [stream tests](../../tests/test_intervention_streams.py) passed.

## Corrected contradictions

The offsets below are zero-based in the respective `small` streams. I applied each change separately.

| Mode | Byte | Alteration | Violated condition |
| --- | ---: | --- | --- |
| Teach | 5,232 | Change declarations from two to zero for goal 1, history 1, mask 136, request 4058 | Every member of a reading group with zero work declares immediately. |
| Teach | 167,304 | Change declarations from zero to one for goal 2, history 0, mask 255, request 577 | Every body still needs two disjoint patches. The remaining cut can touch only one. |
| Audit | 3,008 | Insert a second probe on both already complete bodies for request 4058. Increase interactions to four, probes to two and legal second requests to 225. | Each searched group must contain at least one unfinished member. |
| Offer | 208 | Change remaining extent from zero to 0.5 | A single unfinished site cannot grow in span. Zero useful gain must preserve both spans. |
| Teach | 1,180 | Change the first successor's normalized unfinished-site count from 1/32 to zero | Each unfinished site contributes one through sixteen work units. |

The revised label checks use the sum of already complete group sizes as a lower bound. The count of bodies with at most one remaining component bounds declarations and physical passes above. These checks use existing first effects and require no additional search.

## Independent cross-checks

- All 15,283 teaching labels matched the audit. I decoded the first reading from each active body's word and reconstructed all 17,552 groups. Reading order, masses and the wide, weak and loss fractions matched the teaching records.
- With a synthetic Direct scorer at initialization seed 11, I recomputed shortlist order and independently compared the Bellman tuple and numeric codes, including free stop. All 264 restricted selections and 264 full selections matched their audited outcomes, branch counts and legal second-request counts.
- Reversing the four bytes at offsets 8, 16, 20, 28 or 32 individually in Teach, Offer, Audit and Full produced 20 rejections. The per-state representative cap of 11,185 and the maximum of eight branches per representative bound the variable reads. The largest fitting fold has 19,800 observer states, so even the loose branch bound of 1,771,704,000 fits a signed 32-bit index. Use 64-bit totals across states for search costs.
- The small teaching stream occupied 3,383,296 bytes. Reading it from memory took about 0.21 seconds on this host. The reader retains record blocks during concatenation. This timing and size do not bound peak memory for full fitting.

The checks establish consistency of the transferred fields. Independent simulator replay and the separate search oracles still carry the claims about action legality and optimality.
