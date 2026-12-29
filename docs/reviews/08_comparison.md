# Viewer plan review · Mixing two seeds can leave the headline unchanged

[Plan §2](../DECISION_VIEW_PLAN.md) verifies scores after selecting examples. Verify the inputs to the scan first.

**A counterexample from the retained run.** Consider replacing just two Direct 11 proposal rows with the corresponding Direct 37 rows. Both states are in family 6, history 0, mask 255. I checked the substitution in memory.

| Goal | Direct 11 first two | Direct 37 first two | Declarations before → after | Joint 11 |
| --- | --- | --- | ---: | ---: |
| 951 | 3317, 4002 | 4058, 4743 | 0 → 2 | 0 |
| 956 | 4745, 3380 | 4065, 3380 | 2 → 0 | 0 |

Direct 11 still totals 3,325 primary declarations. The family and history declaration totals, first matches and counts of 63, 3 and 8 all survive. The identity of a state where Joint loses to Direct changes. Neither altered state is displayed.

**Acceptance test.** Reject this mixed scan. Resolve the three students by numeric arm and seed using [the driver order](../../scripts/interventions/driver.py). Compare every candidate's saved and regenerated comparison keys over the scanned states and displayed controls. Check the four ordered codes against the saved proposals before using them in `assess`. Scoring the whole offer with `score_catalogue` preserves the original batches. Distinguish an all-zero fallback from valid trailing padding. Eight controls have only three representatives, including (901,4,16).

**Numerical boundary.** Use raw binary64 scores for display and the original nearest-even integer keys for selection. A changed displayed score can preserve its key. Check both the raw student output and the keys, and reject any key change even for a tiny raw difference. Moving 1/512 one binary64 step upward crosses a half-key boundary. Include the [tie example](07_view_comparison.md) and its neighbor.

**Overall decision.** Read all files relative to one retained run. Require exactly one diagnostic per arm and seed, the matching failure count and a single complete gate row for 17,280 trials. Reject a flipped promotion flag inconsistent with its recorded strict comparison, seed and family counts or failures. Keep generation separate from the trial writer.
