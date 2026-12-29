# Retention code review · One actual body at a time

I checked [retention](../../src/retention.rs) and [its tests](../../tests/retention.rs) against [plan §§3 and 6](../EXPERIENCE_PLAN.md) and the [weighting predictions](10_learning.md). The question timing, tie handling and physical weighting agree. One malformed input passed the initial validation.

## Missing cuts

In the test table, replace both outcomes of history 2, base and mask 204 with D = P = 0, W = 12, O = 144, four interactions and four probes. The evaluator accepted this row. It also accepted seven interactions with four probes.

These four trials have paid for the witness. The work patch is still fresh. Every winning path uses at least one cut after calibration. Either the common opening is a cut or a probe leaves each observed subgroup a legal cut with positive progress. Stopping or probing again cannot improve the current score. Require **interactions − probes ≥ member count** after checking probes ≤ interactions. This check is specific to the current single-piece objectives and fixtures. Retain the physical replay checks in the driver.

**Verified correction.** The evaluator now requires this minimum cut count. Both malformed variants failed as intended after the change. All ten release tests passed, and the independent replay below still matched.

## Independent weighting check

On 911, 1102, 1130 and 1442 I generated the 288 subset rows per goal. For each of 127 fixed questions and eight property selections, I started each physical body with its own answer class **before** the current prefix. I executed the appropriate current plan after the actual reading, through the [replay API](../../src/life.rs). This independently reconstructs the weights used by the evaluator. Both policies, three protocols and eight bodies gave 25,920 executions. All six fields matched per policy, question or property, goal and protocol. Every execution included a cut.

| Goal | Goal-only question | Per-protocol questions | Questions in reading order | Adaptive declarations by protocol |
| --- | ---: | --- | --- | --- |
| 911 | 15 | 15, 1, 1 | 15 / 1, 1, 1, 1 / 1, 1, 1 | 8, 8, 8 |
| 1102 | 68 | 17, 1, 68 | 17 / 1, 1, 1, 1 / 68, 1, 1 | 4, 8, 8 |
| 1130 | 15 | 12, 15, 15 | 12 / 8, 4, 2, 1 / 12, 2, 1 | 2, 4, 4 |
| 1442 | 15 | 1, 15, 7 | 1 / 8, 4, 2, 1 / 4, 2, 1 | 1, 4, 3 |

The IDs also agree with independent maximization from the earlier [subset study](../../papers/frumentarii/15_rule_limits.md). In particular, 1442 uses question 7 before the depth-7 reading but question 4 given mask 204. Both selection times earn three across that protocol. Requiring identical question IDs would reject the correct decisions.

On **1102**, the same distinction affects material. After a depth-7 dwell reads 7, question 68 keeps mask 17. The later selector asks 1 and separates the radii. Both timings give eight declarations and 1,010 optional units for Full across this protocol. Under Progress and information the later selector costs 1,025 instead. The narrow full-response body sweeps from (12,3) to (12,4), touching three extra cells at depth 5. Keep the two sets of executions separate even when their declaration counts agree.
