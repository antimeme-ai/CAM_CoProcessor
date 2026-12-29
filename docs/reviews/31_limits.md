# What the message bounds certify

I checked [the grouping algorithm](../../scripts/advance/bandwidth.py) and [loss bounds](../../scripts/advance/limits.py) against [the decision contract](../ADVANCE.md), [grouping plan](../../journal/0081_advance_bandwidth.md), [loss plan](../../journal/0083_advance_limits.md) and [study 24](../../papers/frumentarii/24_bandwidth.md). The numerical certificates agree with an independent calculation. These are retrospective bounds on fixed job sets. The assignments were computed after the comparison was opened.

## Exact groups and ties

I rebuilt B declarations by surviving mask from individual trials, decoded each A partition and ranked its alternatives by the prescribed physical tie order. All 108 reported conflicts had the stated optimal sets and positive common-plan deficit. Within each proposed group, every A retained a common optimum across **all** members. The actual row of mean prices selected an optimal plan for every member.

The matching lower and upper message counts were 8 on ordinary jobs, 7 each on matched and lowered jobs, 2 at each uniform depth alone and 9 on ordinary jobs with both uniform depths added. A separate check confirmed that adding fitting price 2059 to the frozen seven active prices allows one lossless map over ordinary and lowered As together. The original rows lose 144 on that combined rectangle when the same mapping must serve both.

## One fewer message

For each profile I computed the declaration deficit of every feasible A plan from the trial totals. I weighted each profile by its number of B jobs, summed over profiles forced to share a message, minimized separately on each A, then summed across A. I checked every anchor pair, including cases exactly at the budget, and each forced group.

| Population | Messages | Least anchor collision | Forced loss | Attained loss |
|---|---|---|---|---|
| Ordinary | 7 | 42 | 18 | 18 |
| Ordinary and both uniform depths | 8 | 66 | 12 | 12 |

Both attaining tables incur their entire loss on A 4331. The seven frozen rows missed 72 declarations on ordinary jobs. Choosing seven different rows in hindsight improves the total by 54.

## Equal prices for masks 17 and 34

All 3,536 earlier, fitting and tuning goals had equal prices on these masks. For B 6002, 16 of their 50 distinct cost profiles share an optimum on each A. None selects one everywhere with the required tie order. At a shared price of one, A 3961 favors the rival by eight passing surveys to seven. Above one, all five optimal partitions on A 4703 lose to feasible alternatives. The corresponding counts across As are 71 at or below one and 10 above. Across six affected Bs the lower bound is 60, attained by two rows built from fitting prices.

## Numerical correction

Unsigned subtraction could reverse a decision in `attained`. Current scores (4, 2) and charges (6, 1) gave the first choice a wrapped positive value. The corrected helper compares −2 against 1 and picks the second choice. The saved study used signed integers. All seven supplied tests passed, as did 512 additional small random checks of grouping, fixed-row cover and weighted arithmetic.
