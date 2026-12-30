# 0111 · How often could a pair of cuts occur?

## Subplan

The [phase 7 comparison](../docs/MARKS_PLAN.md) must count forecasting errors on contacts the tool could have reached, including those outside its winning tree. A T or U record can serve many siblings with different requirements or permissions. A single weight per matrix would erase that variation. Compute occurrence counts after both forecast releases, using the calibrated marks already checked against [literal stock](0110_marks_physical_check.md). Keep this calculation separate from [replaying a proposed policy](0108_marks_virtual.md).

1. Write tests before implementation. Match all seven cut columns of the independent physical audit on hand drawings. Use direct enumeration to detect redistribution between members, commands and matrices that could preserve row totals. Test a refused common opening, conflicting survivors, early completion, a paid zero and repeated drawings.
2. Read numerical T and U, caps, marker demands and matrix indices alone. Require first admission for the whole support before partitioning by the opening reading. Within each survivor set count second permission and mandatory completion separately. Retain the singleton counts too.
3. Use one working set per distinct combination of matrix, caps and demands. Restore multiplicity in the weights and original order in the drawing totals. Check the dimensions, integer bounds, unused matrices and bad inputs.
4. Time the calculation with development or synthetic records on CPU. Record the interpretation of each field and send the code for review. Keep held inputs and forecasts outside development.

## First run

Before implementation `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B -m unittest -v tests.test_marks_reach` failed with `ModuleNotFoundError` on `scripts.marks.reach`.

## What survives compression

[`weights(t, u, caps, needs, index)`](../scripts/marks/reach.py) counts every ordered pair of the 112 cuts. Each body contributes once in each starting support containing it, giving 49 member occurrences per drawing. The singleton columns give eight of those occurrences. The tool must be able to open safely for all members. Once it receives a reading, even zero, only members in that support giving that reading can block the second action. Completion ends that branch if every survivor passes.

The int32 weights are indexed by matrix, body and first cut, then second cut where applicable. Multiply a matching record error by its occurrence count and sum in int64. A repeated drawing contributes again. A matrix with no drawing contributes nothing.

| Scope | Allowed first cut | Required early stop | Both cuts allowed | Second cut reachable |
| --- | --- | --- | --- | --- |
| Member alone | `single_first` | `single_completed` | `individual` | `live` |
| All 21 starting supports | `first` | `completed` | `admitted` | `reachable` |

`before` is `first - completed`, the opportunities to consider each second cut before testing its own permission. A member can have zero singleton opportunities and a positive group count when a peer with the same reading still needs work. These are counts of possible histories. They do not measure how frequently the tool chose a command.

Only collapse discrepancies shared across all occurrences of that record. For example, an incorrect depth prediction is shared. Whether it crosses a permission or completion threshold depends on the drawing. Compare those thresholds within each distinct band setting before pooling. The caller must align matrix identities and drawing IDs. Check the int64 `totals` against the last seven columns of [`admissions.tsv`](../scripts/marks/evaluate.py) for the corresponding drawings in order.

## Checks

`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B -m unittest tests.test_marks_reach tests.test_marks_physical_check` passed all nine tests. On the hand drawings the counts matched the stock audit on every cut column, including 57,556 individually permitted pairs and 237,118 reachable member occurrences across supports. On the [synthetic open blank](../tests/test_marks_physical_check.py) every member could admit every cut pair, giving 49 × 112 × 112 = 614,656 occurrences. Mandatory completion after 1,022 openings removed 114,464 of them, leaving 500,192. The stock audit agreed.

The [scalar check](../tests/test_marks_reach.py) followed individual members for 384 sampled hand or unused entries and a separate 4,096 random synthetic entries. All eight occurrence counts agreed. A 5,000-row test with two distinct requirements retained both the totals in drawing order and large counts for common records. A single CPU run using repeated hand matrices and random caps and demands took 2.76 seconds for 448 rows on 14 matrix indices and 6.69 seconds for 1,080 on three. These were synthetic timing inputs. No held inputs, forecasts or outcomes entered development.

[Review 52](../docs/reviews/52_marks_reach.md) compared 1,214,976 exposure entries to an independent member traversal. Keep each threshold-dependent error on its own drawing until after testing the local limit.
