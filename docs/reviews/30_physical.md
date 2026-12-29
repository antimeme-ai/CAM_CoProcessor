# Physical audit of the first advance comparison

**No scoring discrepancy found.** I checked the first [advance comparison](../ADVANCE.md) at `0606878` against the three held banks. These are counts of accepted simulated pieces, summed over eight possible bodies per ordered job pair. Each pair permits 16 declarations.

| Population | Pairs | Best blind | Best dictionary code per B | Exact | Exact minus dictionary |
|---|---:|---:|---:|---:|---:|
| Main | 663,552 | 5,664,396 | 5,720,188 | 5,720,260 | 72 |
| Matched target 3 | 110,592 | 933,876 | 954,202 | 954,274 | 72 |
| Lower witness ceiling | 110,592 | 918,756 | 939,232 | 939,274 | 42 |
| Uniform 15 | 6,912 | 42,720 | 43,236 | 43,236 | 0 |
| Uniform 16 | 6,912 | 30,912 | 31,296 | 31,362 | 66 |

## Which choice was missing?

All 72 main losses occur on **A 4331**. On B 3957 the best common message is 2. Its A opening 1998 earns two declarations on A and two on B. Messages 0 and 6 open with 2681. They give up one A declaration and separate the narrow bodies before B, gaining B declarations on bodies 1 and 3. That makes five accepted pieces. But over all 576 first jobs, messages 0 and 6 earn 3,218 and 3,228 versus 3,291 for message 2.

As a diagnostic I recovered the A plans of all seven active rows from the saved choices and replayed each row against every B. The per-pair maximum attained the exact declaration count on every pair in all five populations. Choosing that way would expose A to the encoder. The observed gaps arise when **one message must serve all first jobs** with this fixed dictionary. This check gives no impossibility result for a different three-bit table.

## When information arrives too late

Lowering the witness ceiling from seven to four costs 15,000 exact declarations. All 10,104 affected pairs originally opened with witness demand five. The best blind policy loses 15,120, so the value of advance information actually rises by 120.

For A 3925 and B 4113, a demand-five mark and probe 55 distinguish all eight bodies. The exact plan accepts zero A and eight B pieces. On the matched A 7005 the chosen demand-three mark and probe leave bodies 2 and 3 together, likewise 6 and 7. Body 3 reveals itself on B by reaching two instead of three on the first patch. One request remains for the second patch. Bodies 3 and 7 both miss, leaving six accepts.

For A 4699, B 6001 at target 15 rewards opening 2815 with five A and four B declarations. At 16 on B 6002 only bodies 1 and 5 can finish B. The same opening earns five plus two. Exact planning switches to 2004 for eight plus zero. Across the six affected B geometries, the uncertainty costs on masks 17 and 34 change from (2, 2) to (2, 0). The 66 dictionary losses cover eleven first jobs crossed with those six geometries.

## Independent checks

- I reconstructed each recorded surface and observation group across 289,176 bank trials and 546,895 paid actions. There were 24,476 passing surveys without declarations, zero false declarations and zero protected losses.
- I counted 29,964,688 admitted openings, 7,275,432 representatives and 16,408,061,421 legal second requests over 25,368 solver starts. The search counts legal continuations on each reading branch, including the blank-probe class on A.
- I compared every retained A partition using B declarations on its actual leaves. I checked Carry, best blind and exact choices with the physical tie order. Joining A and B records by body and earned mask reproduced the physical totals and B work of all 484 method and population combinations and 6,966 family and topology rows. On the lowered jobs the signed prediction term for the best dictionary assignment is −198. It cancels the 198 lost by projecting through the fitting distribution.
