# 51 · Which price changed a decision?

I checked the [scorer](../../scripts/marks/score.py), [assessment](../../scripts/marks/evaluate.py) and [accounting plan](../../journal/0107_marks_scoring.md) on the five hand drawings, earlier Advance A jobs and synthetic examples. I used no held Marks forecasts or outcomes and ran on CPU.

The revised [score tests](../../tests/test_marks_score.py) and [assessment tests](../../tests/test_marks_evaluate.py) passed. I found no remaining arithmetic error in the reported baselines on development examples.

## What broke

- **Duplicate records.** On A3921 both Witness 5 and the primary plan for price 0 issue (3317, 55, 55, 55, 55). Counting different row numbers as changes after a shared opening produced 58 false continuation changes across the 576 As. Carry against price 4 gave 482 changes where only 74 occurred. The actual reporting references used primary rows throughout. The corrected comparison of commands agreed with the individual trials on all 21 control and price combinations.
- **Unavailable information.** I assigned Near and Far the same synthetic K. Codes 2 and 6 separately earn 10,477 against 10,470 for the best common code. A method seeing only K cannot beat 10,470 on this pair. The revised scorer rejected the split for 111 and 611 while allowing 3, 5 and 6 to use their broader inputs.
- **Detached groups.** Repeating Plus twice and Near twice with different IDs and paired parents, change just the group labels from (0,0,1,1) to (0,1,1,0). At code 6 the first group earned 10,800 in the population table but 10,804 in the edit summary. Only left endpoints determined edit groups. The published generator keeps pairs together. Require equality of both group labels before aggregation.

## Independent accounting

- I priced each primary A row by its actual final masks and sorted ties by survey, shortfall, interactions, optional removal and the five commands. All 4,032 selections agreed. Rejoining every A trial to B by final mask and body reproduced all 35 J values and all 2,880 informed choices. With masses (1,1,99,1,3) the blind solution changed and gave 533,650 weighted declarations. I also compared changes of openings, later commands, individual declarations, paired and job totals to the traces.
- On the five hands, the best code for each B earned **26,079 against 26,083 blind**. Equal group weights gave 62,635 against 62,682 at masses (3,3,2,2,2). Both gaps are negative. The [positive headroom criterion](../MARKS.md#which-differences-decide-the-test) cannot be evaluated as a percentage on these fixtures.
- Exact rational averaging over 120 synthetic populations matched all fixed, per-K and per-drawing choices under both weightings. Of 2,666 signed decompositions, 1,215 had opposite menu and prediction signs. I also forced restricted counts to zero on three hands and checked the grouped losses and gains.
- In a 28-drawing rehearsal I used hand copies, inert corner edits, all 14 reference submissions, the two physical inspections and the full earlier A table. I substituted the invented roster, drawings and family sizes. All 98 pooled group and total scores agreed with the sibling summaries. Use group −1 for totals in the score table, 0 in the edit summary and add one to detached group numbers only in the latter.
