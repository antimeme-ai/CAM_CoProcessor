# Plan review · Which decisions, pieces and searches count?

The revised [plan §7](../INTERVENTION_PLAN.md#7--exact-file-and-replay-contracts-after-review) resolves the missing branch identity and exact rank fields. I found no remaining blocker to measuring the prespecified primary statistic. These checks are independent arithmetic and proposed test cases. I inspected no held outcomes.

## 1 · Keep the manual prediction falsifiable

I independently recover the [search review](04_search.md) prediction of **3,412 declarations** for exhaustive search and expect [Progress and information](04_experiment.md) to tie it at width two. I predict **3,270** for Cut and probe. Check the following only after scoring all offers.

| Primary history | Exhaustive | Cut and probe | Gap |
| --- | ---: | ---: | ---: |
| 0 | 766 | 636 | 130 |
| 1 | 1,344 | 1,344 | 0 |
| 2 | 1,302 | 1,290 | 12 |

All 142 missed pieces should be in family 7. On a blank with A alone, T = 7 and e = 0, the second slot matters. At s = 0 the only productive segment is the center dwell, so depth 6 follows depth 7 and recovers every declaration. At s = 2 different sweeps at depth 7 fill both slots and miss two weak bodies. With B center at 1 on a blank, both progress slots go to A. Even a depth-two dwell at C removes 14 summed useful units against B's maximum of eight. Thus only the 108 responses that can reach T under a common first request finish, against 236 when B can go first. In history 2 the unresolved weak pair at each radius costs two bodies for each s at T = 3, 5, 7 and e = 0 with B center at 1. A probe cannot finish both patches. Preserve the first counterexample if any count differs.

## 2 · Two states expose four different denominators

Use a synthetic accounting table with four live bodies, k = 2 and four representatives in descending outcome order. Give them declaration counts (4,4,2,0), breaking the first tie by fewer interventions. Assign legal second-request counts (230,460,690,920). Add a second state with two bodies, no candidates and no declarations. Enumerate all six subsets in the first state.

- The winner multiplicities are (3,2,1,0). Expect 11/3 declarations there, **11/18** accepted across both states and **1/18** loss against exhaustive.
- Tied-optimum coverage is 5/6 in the first state, one via stop in the second and **8/9** overall. Coverage on states admitting success is 5/6. A subset with zero trials has no rate.
- Each candidate occurs in three subsets. Expected legal second requests total **1,150** across the two observed states, or **2,300/3** per random physical trial. Charge expansions even when stop wins. Use integer combinations and wide totals. Check C(1000,4) = 41,417,124,750.
- On fitting family 2 at T = 3, s = e = 0, B center at T and history 1 reading 5, eight separating witness sites give only two distinct subgroups. The certificate fails because both patches remain. A full-group scan and two subgroup scans cost three calls to the progress maximum. Repeating them through Dual costs six in total. Record actual reuse explicitly.

## 3 · Check identity and strict gates

In fitting family 2 at T = 3, s = e = 0, no B and history 1 reading 5, force depth 3 at C. The canonical second probe (4,2) has code 55. The active body words for bodies 1 and 5 are **526052** and **19924708**. Substituting (12,2), code 63, preserves the Bellman tuple and probe counts. Reject that substitution when checking the canonical winner. Compare play with its own audited shortlist and full with its own unrestricted tree. They may legitimately differ.

Test strict promotion with otherwise passing margins. Give Joint wins over Direct on the first four seeds and over Raw on the last four seeds. Reject because only three wins coincide. Repeat with family wins 6–8 and 7–9. Reject a primary tie with any required reference, any nonfinite fallback, or one replay discrepancy. Use unrounded paired totals. If the explicit rule reaches all 3,412 achievable declarations, the strict gate must fail even when Joint also reaches them. The rule was designed after inspecting held geometry.
