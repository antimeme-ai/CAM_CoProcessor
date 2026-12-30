# 67 · Can the selector earn a positive verdict?

**Accepted after clarification.** I checked [the plan](../DRIFT_PLAN.md) against [the design](../DRIFT.md) and [review 57](57_drift_learning.md). The revised rules address the following tests. All numbers below are synthetic.

## What survives deletion?

**Issue the rotations of method 20 for each deletion before revealing targets.** Consider two purchases in separate runs of one month. F verifies at x = 4 and carries at x = 0. The respective absolute changes are 7 and 0. Delete the second run. Keeping the original rotation gives method 14 a four-unit advantage on the remaining row, entirely from the deleted donor. Rotating within the retained month leaves the single value alone and gives a tie. Use the latter for a self-contained longest-run check. Keep donors with valid purchases even if their tracker targets later fail. Ordinary actions stay fixed.

I compared the revised backup donor rule with literal rotation after deletion. Every contiguous run partition and valid purchase subset on up to eight pairs gave 563,124 surviving receiver checks. All agreed, including wraparound.

**Compare costs on common rows.** Suppose two upper targets are valid. Both methods carry on a defined change of 10. Only 14 verifies on the second, where the upper anchor is missing. With two purchases its individual mean is 6.75 against 10 for 8. On comparable work 14 loses, 10.25 against 10. Preserve individual coverage but recompute weights, margins, hindsight and fee limits on shared rows.

## Fitting tests

With constant P, train F on (x, d) = (1, 2.5), (2, 4.5). Both new standardized columns are ±1 and both slopes are 0.1. M predicts 3.5. Substituting **raw zeros** before scaling gives 2.9. Zeroing the centered features instead gives 3.5 and reverses the action.

- In another run, x = 0 and d = 1 should earn g = +2 at c = 3. Change a sibling's values arbitrarily. Neither held prediction may move. Other folds and the final selector can change.
- A failed purchase gives g = 0, retains the charge and falls back to M. Free controls 15–17 still act on the flag. Excluding the only fitting run must give identical fallback actions and no purchase evidence. At fixed c, raising p may only remove purchases from the fitted rule.

## Guard the margins

- Two runs of six and three pairs have carry losses (5.25, 3, 3, 1.25, 3, 3) and (3, 3, 3). Buy and verify only the first and fourth at 3.25 each. Exact savings cancel. Separate binary64 weighted means gave a false advantage of 4.44 × 10⁻¹⁶. Compare exact sums of the represented losses and rational weights for strict gates and fee ties. Keep the forecast thresholds unchanged.
- On a purchase shared by 12 and 14, both may flip within the input interval but their paired margin stays zero. Independent action masks cannot establish sharp paired bounds. Use the shared decision as specified. Include equality at every breakpoint. A risk of 3 + |x| on an interval straddling zero carries only at zero.
- At the primary prices I count 90 strict comparisons at setting 0 and 468 more across settings 1–6. Require every cell, with ties and missing evidence falling short. Passing supports the selector against the stated controls on these recorded schedules. It cannot establish that the indication was unpredictable from timing or that skipping a physical scan would help.
