# Retention plan review · Three ways a score can hide the wrong question

[Plan §3](../EXPERIENCE_PLAN.md#3--value-a-record-of-the-preceding-piece) is feasible. [Design §2](../EXPERIENCE.md#2--what-is-worth-remembering) gives a separate tie rule for asking a question. I checked the following numbers against the previous [subset study](../../papers/frumentarii/15_rule_limits.md#a-single-retained-bit). Use them as independent predictions.

## Unequal groups and ties

On **1442** after the current depth-7 dwell reads 4, the original support is 204. The highest declaration count is one. Each table entry gives declarations and conforming surveys under Full.

| Question | Yes mask | Yes (D, P) | No mask | No (D, P) |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 4 | 0, 0 | 200 | 1, 1 |
| 64 | 64 | 1, 1 | 140 | 0, 0 |
| 76 | 76 | 0, 1 | 128 | 1, 1 |

**Choose 4.** Questions 1–3 are constant on this support and earn zero. Averaging the two success fractions would favor 64 over 4. Reusing the ordinary outcome key would favor 76 over 4. Both mistakes preserve the headline declaration count. All four possible old records must elicit the same question.

## When the question is chosen

For **1130**, choosing once given the goal yields mask 15 and declarations (1, 4, 4) across the three protocols. The sole blank question earning two is 12. It earns only two in each other protocol. Waiting for the current readings yields (2, 4, 4). Verify the smallest maximizing question for each original group.

| Protocol | Original masks in reading order | Questions in that order |
| --- | --- | --- |
| Blank | 255 | 12 |
| Dwell 5 | 136, 68, 34, 17 | 8, 4, 2, 1 |
| Dwell 7 | 204, 34, 17 | 12, 2, 1 |

Optimizing once per protocol can attain the same count as optimizing per reading, since the reading groups are disjoint. Check the actual IDs. On **911**, dwell 7, mask 204, question 1 wins on a tie with four declarations. Skip its empty side. Reject any use of an old answer to select a question. A selector with that access could isolate each actual body by choosing its singleton or the complement, reaching the full-knowledge bound.

## Check all fixed questions without enumerating questions

The 127 complementary pairs collectively visit masks 1 through 254 once. For an original support S with n members, each nonempty subset T occurs as an intersection exactly **2^(8−n) − [T = S]** times. Outside bits are free except that mask 255 is omitted. Multiply each subset's declaration sum by this coefficient. Compare with the sum of all fixed-question totals.

| Protocol | Nonempty intersections per goal | Fit Full | Fit rule | Comparison Full | Comparison rule |
| --- | ---: | ---: | ---: | ---: | ---: |
| Blank | 254 | 305,331 | 305,154 | 214,601 | 214,410 |
| Dwell 5 | 764 | 453,336 | 453,336 | 335,808 | 335,808 |
| Dwell 7 | 621 | 433,198 | 432,494 | 318,442 | 317,738 |

Each question still represents exactly 24 current trials per goal. Across those trials add 16 current calibration interactions when reporting cost. The 630 optional calibration units are already in the material scores. The earlier depth-5 diagnosis costs separately 48 interactions including 24 probes and 756 optional units. Preserve the history in the key. Original mask 17 has 90 paid units after dwell 5 and 126 after dwell 7.
