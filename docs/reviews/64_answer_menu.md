# 64 · Can a stale stop hide the effect of one answer?

**Accepted after correction.** I checked the [numerical reader](../../scripts/answer/archive.js), [menu](../../scripts/answer/menu.js) and [branch calculations](../../scripts/answer/branch.js) against the original records and native solver. The revised [Node and WebAssembly test](../../tests/test_answer_core.py) passed, including [25 paired submissions](../../tests/answer_core.js).

## Two failures reproduced and closed

- On 12052 Wide, member 5, cuts 35 and 82, change the reply to 3. Zeroing bytes 280–289 in the reply replaced the edited winner on support 17 with a permissible stop. The original reader accepted it and returned price 1 instead of 2. The revised optimum check rejects that row, a copy of the original over the entire edited result and a tied later opening on 10064 support 16.
- On 10095 JEPA, member 1, cuts 24 and 33, T is exact. U is (8,8,8,8). Both markers and the endpoint can stay at 8. The minimum cannot rise from 0 to 8 at request 1. Changing only the calibrated floor from 1 to 8 reproduced the missing warning. The reader now flags both this case and member 2 predicting a uniform first mark of 16 at request 13.

## Cases to preserve in the display

On 10064 JEPA, support 68, the winner opens with 14. Members 3 and 7 predict floor 6 and replies 6 and 5 respectively. Member 7's reply contradicts its own minimum. The planner uses that split and selects cut 37 for member 7. Its U matches calibration exactly. **Neither member could take the opening.** Both calibrated floors are 9 against cap 7.

On 10480 Wide, support 17, opening 35, probe 113 yields 0 and 3. Only member 5 earns a declaration. Probe floor and cap are now absent. Zero remains a reading.

## Independent checks

- Enumerating all openings and possible continuations by reply group reproduced every byte of 123,480 winning trees. The revised verifier accepted them all. I separately checked 470,400 named paths including both probe orders, blocked proposals and compulsory finishes.
- I reconstructed 45,696 surface histories, one continuation per method, matrix, member and first cut. JEPA had 328 first marks incompatible with a uniform cut, including 35 where the minimum and center reply differed.
- Summing final leaves over the 768 fitting jobs as in [review 62](62_answer_payload.md) reproduced every score and selected price on 5,880 original vectors and 288,120 single-count substitutions. The substitutions test arithmetic alone.
