# Replay review · Two trees with the same score can incur different damage

I found no material error in the [physical replay](../../src/life.rs) or the [thirteen lifetime tests](../../tests/lifetime.rs). One important check belongs at the point where a policy selects its stored tree.

## Exercise a wrong-goal substitution

Take a blank, stationary contract, old body 1 and starting mask 1. The unrestricted plans on **902** and **903** have identical outcomes on their own problems. Each declares and passes once, leaves zero work, spends two interactions and removes 38 optional units. Each has first branch 3 → mask 1 and 368 legal continuations. Either tree also produces the same score and readings (3,3) on **902** with actual body 1.

I supplied each tree to the executor on 902 after a silent change to actual body **6**. Both receive 2, conflict on the first action, stop and survey.

| Source goal | Planned codes | W | V | Optional removal |
| --- | --- | ---: | ---: | ---: |
| 902 | 1918, 1998 | 8 | 10 | 14 |
| 903 | 1998, 2063 | 5 | 20 | 21 |

Both are executable policies. Checking the complete first partition and all scores on the assumed body cannot detect this substitution. Bind the stored plan to its goal, history, starting support and policy. Assert release of **1918** in this case. Compare canonical commands when deduplicating plans.

## Independent check

I replayed 6,144 trials on goals 901, 902, 903, 1082, 1121, 1130, 1441 and 1442, crossing every old and new body, all three current protocols and all four contracts. I decoded the selected commands separately, swept integer diamonds along each segment, filtered each possible body by its own predicted readings and counted depth units directly. All masks, conflict and loss positions, costs, declarations and surveys agreed. Of 956 trials with excess, 484 had no contradictory reading. The replay check uses the solver's choices and the existing goal grids. It tests execution and accounting only.
