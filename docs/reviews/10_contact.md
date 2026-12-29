# Experience plan review · Execution and expiry

The [plan §§2–4](../EXPERIENCE_PLAN.md) can use exact checks beyond the [single-action boundary cases](09_cross_contact.md). Body numbers below start at one.

## Keep the first excess private

Goal **1082**, blank, stationary contract, old body 1 and actual 5. The old witness gave (5,0). The observer predicts two narrow dwells at depth 3. The first is (20,3), the earliest legal center covering the right target. The second is (11,4), the earliest center covering both left targets. Each actually covers eight permitted sites and five protected ones. Both endpoints still read 3, both masks remain 1, and the second action must run despite damage on the first. An evaluator that halts on true excess leaks the survey into control.

Expect first excess 1, first conflict 0, I = 2, no probes, D = 1, P = C = 0, W = 0, V = 30 and O = 41. The two patches require seven units combined. The realized accounting is 78 removed = 7 required + 41 optional + 30 lost. The observer predicts O = 23. Compare to actual body 1 with the same public history and no loss.

## Bind the tree to the paid history

Goal **901**, mask **17**. With either current dwell the winning plan first probes (4,2), code 55. After zero it sweeps (11,4) to (13,4) at 3. After a positive answer it dwells at (12,4) at 3. Both members finish. A narrow sweep covers 11 sites, a wide dwell 13. Together these remove 58 optional units on the work patches.

| History | First reading and resulting mask | Starting optional units | Plan O | Plan I | Charged current I |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | (0,1), (5,16) | 90 | 148 | 4 | 6 |
| 2 | (0,1), (7,16) | 126 | 184 | 4 | 6 |

Substituting the history-1 tree on history 2 passes a visited-branch check on body 1. Bind cached plans to goal, history and starting support. Validate the entire first partition when materializing a plan, including duplicate or missing branches. On body 5 a reply of 7 is compatible with history 2. A missing tree entry for that reply is a replay error. Only a genuine observer contradiction ends a trial as a conflict.

Conversely, on goal 901, history 1, stationary old 4 and actual 1, the observer predicts 2 and receives 5 at calibration. Expect a single charged cut, final mask zero, first conflict 1, no declaration, W = 7, V = 0, O = 25. Never dispatch a tree from the empty support.

## Check the support before and after the answer

An old depth-3 reading of 2 followed by ring 0 gives mask 6. Stationary, radius-preserving, response-preserving and unrestricted expansion give **6, 15, 102, 255**. Recombining gain and loss independently would invent responses. The ring-sign comparison transfers only 15 here.

For a late question, depth 7 reading 4 gives mask 204 *before* consulting memory. A radius question then narrows this to 12 or 192. Keep both masks in the reconstructed chronology. A row computed by replaying the final subset to itself is a valid continuation lookup. It cannot describe what was known when choosing the question.

## Count the logical replays

Across all 288 starts of one goal, sum subset sizes for each unconditioned group of size n as n × 2^(n−1). Expect **1,024 + 16 + 40 = 1,080** member outcomes per policy, including 56 prefix interactions with no probes. Prefix optional units sum to 252 × 2 = 504 for dwell 5 and 18 × (2 × 7 + 2 × 6 + 16 × 4) = 1,620 for dwell 7. These counts verify table coverage only. Reuse identical executions while keeping every member available for actual trial weighting.
