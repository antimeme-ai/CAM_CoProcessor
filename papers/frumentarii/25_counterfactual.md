# 25 · Which change made the tool choose differently?

**Run the same two blanks twice, with a choice of what to hold fixed.** Use the [frozen Joint student, seed 11](../../docs/results/advance/311.bin). Move a limit on B, pin the old three-bit message, then release it. Recompute the plan and physical execution on fresh stock in every run.

## Start with one change that matters

Fix A3921. On B4517 exchange the upper limits 2 and 3 at (20, 4) and (23, 4) to get B4518. Keep both lower limits zero. The [saved messages](../../docs/results/advance/ordinary/normal.tsv) and [native trials](../../docs/results/advance/replay/trials.tsv) give the diagonal. I checked the other cells against the A plans and B support records. Coordinates start at zero. Entries count accepted pieces across eight bodies.

| Message delivered to A | A requests | B4517 | B4518 |
| --- | --- | ---: | ---: |
| 000 | 3317 then 55 | **0 + 8** | 0 + 8 |
| 001 | 1860 then 38 | 1 + 6 | **1 + 8** |

The edit alone earns nothing with 000 fixed. With 001 fixed it earns two. Releasing the forecast gains one over keeping 000 on the edited job. Exchanging the messages gives 7 and 8.

Pause on body 3 with 001. Request 1860 returns 2, leaving mask 102. Probe 38 returns zero, leaving mask 6, bodies 2 and 3. B starts blank with that uncertainty. On B4517 request 1922 returns 2 for both bodies. The next request 2689 leaves body 3 two units short. On B4518 request 2607 separates the two bodies by reading 3 or 2. Reading 2 selects 3374 and body 3 finishes. The [strict decision audit](../../docs/reviews/30_learning.md) checks every attainable opening, including alternatives hidden by canonical ties.

## Four controls that can break the explanation

- **Miss the same decision.** On A3921 use B4113 → B4114, moving limits 3 and 4 at the same sites. Across all 43 terminal partitions, the B declaration vectors match B4517 and B4518 respectively. The table still holds. Joint sends 000 twice and earns 8 twice. The [explicit hybrid](../../docs/results/advance/hybrid/hybrid.tsv) sends 110 then 001, earning 8 and 9. On this A, 110 and 000 select the same tree. This tests the [decision equivalence](20_future_control.md) that matters here.
- **Change the message without changing the plan.** Use A4753 with B4517 → B4518. Joint still sends 000 then 001. Both rows select opening 4600 with continuations 38, 5286, 38 by increasing reading. The pair totals rise from 7 to 9 anyway. Now compare bodies 2 and 6 on B4517. Both give A readings 6 and 7, leaving mask 34, then B readings 2 and 3 under requests 1921 and 2689. On B, body 2 has two units left and body 6 passes inspection. Neither earns a B declaration. Using the passing survey to narrow the observer would leak the hidden body.
- **Change A alone.** Keep B4517. Lower only the 13 witness ceilings of A3921 from 7 to 4, producing A7001. The message stays 000. Opening 3317 becomes illegal. The planner uses 2632 then 55, earning 6 against the attainable 7. Prescribing that depth-four diagnostic on both As earns 6 on each. This isolates what losing a legal experiment costs.
- **Distinguish local and global value.** A4699 with B6001 → B6002 changes uniform depth 15 to 16. Both the forecast and the best code across all ordinary As remain 101. Opening 2815 earns 5 + 4 then 5 + 2. The exact optima are 9 and 8. At 16 the wider hybrid takes 2004 and earns 8 + 0. Forcing 010 also earns eight locally. One can miss the particular pair while choosing the globally best message. This edit changes required work and ceilings together.

## A physically irrelevant change that fools the student

I swept the four corner ceilings with the existing [native encoder](../../src/bin/cam-advance/student.rs) and checked the following scores independently. On B4517 set the upper limits of the left corners (0, 0) and (0, 8) to **1 and 4**, then exchange them. Keep both lower limits zero. The required work, positive sites and histogram of limit pairs are identical. Every [stroke center](../../src/geometry.rs) stays at least two cells inside each boundary and the largest radius is two. A corner is at least √8 away. No stroke can touch either corner and a probe there always returns zero. Every physical continuation and score at a fixed message is unchanged.

The student sends **000 then 001**, with winning margins of 2,036,351 and 114,982,562 integer score units on the 2⁻³² grid. On A3921 that costs one accepted piece, 8 → 7. This deliberately selected off-distribution case falsifies physical invariance for this student. User-selected edits cannot establish the prevalence of that failure.

## Keep the experiment interpretable

Follow the [live sequence](../../src/bin/cam-advance/live.rs). The encoder gets B's 225 bands alone. Only one active code reaches the A planner, which selects one contingent plan for all bodies. Exclude inactive 011. Show the observer's possible stocks separately from the simulator's true stock. Release each observation after its paid request. Give B only A's earned mask, fresh stock and its own two decisions. Record declaration before inspection. Keep current-body results out of two separate from totals out of sixteen. Evaluate alternative codes and privileged future prices separately after committing the policy.

An edit invalidates every dependent result, including late replies from a previous run. Recompute from bands even if a preset name survives. Mark pinned messages and privileged lookahead explicitly. For arbitrary edits use complete B search and label unavailable controls outside their [assumptions](22_unseen.md). A useful check is to increase only one B upper limit with the message pinned. Every old plan remains feasible, so exact aggregate declarations cannot decrease. A cap exchange, changed message or single body carries no such guarantee. Keep exploratory edits separate from the [first comparison](../../docs/results/advance/README.md).
