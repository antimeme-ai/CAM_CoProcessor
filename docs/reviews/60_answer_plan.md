# 60 · Can one edited answer survive the physical checks?

The [plan](../ANSWER_PLAN.md) is feasible. **Strengthen the shared physical decoder before trusting its figures.** I exercised the current native solvers, both workbench readers and the [released answers](../results/marks/README.md). These checks supplement [Review 58](58_answer.md).

## One plausible but impossible surface

I sent operation 4 with A 3929, B 4517 and no edits. In the 56,145-byte response price 0, member 1 starts with request 2004, sweeping 112 to 113 at depth 3. Both [Python](../../scripts/workbench/protocol.py) and [JavaScript](../../scripts/workbench/data.js) accepted each of these independent corruptions. Offsets start at zero.

- Change byte 1728 from 87 to 0. The footprint now includes an unreachable corner.
- From the clean response set byte 1736 + 87 to 0 and byte 1736 + 104 to 3. This moves a change to the untouched witness without altering the endpoint reading, optional total, admission, declaration or support.

For every physical step derive the path and depth independently from its command. Recompute the footprint for that member, old minimum, floor and entire next surface including untouched cells. For a probe require the named site, empty footprint and unchanged surface. Verify every prefix group from common requests and observed replies, exact branches in reading order, mandatory stopping, terminal surveys and unanimity. Keep these checks in the evaluator. Neither the decoded footprint nor the actual stock belongs in a paid transcript.

## Admissibility is a sequence

The following use one-based local cuts and members, calibrated 11 unless stated otherwise. Apply the [menu kernel](../../src/bin/cam-marks/menu.rs) to each model separately, even when its own fields conflict.

| B and support | Boundary case | Required behavior |
| --- | --- | --- |
| 12052, 6 | Opening 9 with hypothesis 3 | Member 3 gives 6 against cap 7. Member 2 gives 8. Refuse before filtering by the imagined reply. Opening 8 is legal with replies 5 and 7 despite the request exceeding 7. |
| 10064, 16 then 17 | Opening 35 with hypothesis 5 | Member 5 attains both demands. Alone it must stop. In 17 member 1 also reads 3 and misses both. A second contact remains possible. |
| 12052, 17 | 35 then 82 | Member 5 has old minimum 0 and old endpoint 3. The second floor 2 fits cap 2 even though the reply 3 exceeds it. |
| 12052, 17 | 35 then 83 | Member 1 fits alone. Member 5 blocks the group with 3 against cap 2. Edit only its minimum to 2. The predictor now permits the cut but its low marker 3 contradicts a rise from 0 to floor 2. Preserve the refusal in calibrated replay. |

On 12052, JEPA 111, member 5, cuts 35 then 33, the tuple (3,0,1,3) agrees with both marker updates and the endpoint maximum. Its minimum 1 is below the old minimum 3. Check that constraint separately. There are also 35 first records across the 17 JEPA matrices whose self-minimum and center reply disagree. Member 7 on this drawing, cut 14, has minimum 6 and reply 5. Show the inconsistency. Only the calibrated reconstruction can supply a uniform first surface here.

## Numerical boundaries

- Operation 5 takes 463 bytes. Test B labels 0, 65,536, 249795 and 4,294,967,295. Reject zero and A 7001 even though operation 4 accepts that A. Compare common payloads after stripping distinct echoes and operation 4's forecasts and limit fields. With an edited 4, its original ceiling block also differs from 5's supplied ceilings. Empty demand should stop immediately and declare, unlike a positive requirement on an unreachable corner.
- [Two menu rows](../../scripts/marks/search.py) use operation 1, two matrices, two jobs, 833,332 input bytes and 420 output bytes. Order T₀, T₁, U₀, U₁, indices 0 and 1, caps, demands. Use a short ticket identity. Avoid building a giant integer key from the tensor. [The current collector](../../src/bin/cam-marks/main.rs) still spawns for one worker. Run its WASI loop inline.
- Bind **all** tensor bytes to the issued records. A corrupt terminal answer for 12052, Wide 411, member 1, cuts 16 then 1 evades optimal-count checks. The first minimum is 16 against a witness cap of 7. That member's continuation cannot be used. Check the original inventory digests and the packed page payload independently of solver comparisons.
- For the opening example, editing the reply to either 0 or 3 gave the same ten-byte winning rows on supports 17 and 255, `1 35 82 0 0 0 82 0 0 0`. Under 17 the zeros after the first cut are absent members. Under 255 they are real branch stops. An absent hypothesis cannot license a named continuation.
