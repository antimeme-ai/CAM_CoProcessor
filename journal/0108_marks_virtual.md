# 0108 · Would the proposed second action still work?

## Subplan

The [phase 7 diagnostic](../docs/MARKS_PLAN.md) asks what the forecast's winning small tree earns if the calibrated replies occur. Run it after forecasts have been saved. Keep it independent of the full physical observer. A missing branch earns no continuation. Choosing the most convenient action for the actual member would supply a hidden measurement.

1. Write tests first. On the five published drawings compare with known counts. Use invented records for the [observation counterexamples](../docs/reviews/44_marks_observer.md), changed roles, early completion, same terminal readings under different prefixes, refusals, every probe and invalid submitted plans. Use an independent scalar interpretation for arbitrary plans and replies.
2. Verify that a plan is legal under its own predictions. Check the first and second permissions, one choice per reported reading, certain completion, padding and the declared count. Accept explicit stops. Trust the caller for search optimality and the provenance of the calibrated records.
3. Use the same opening on the actual records, requiring admission for the entire prior. For each observed group stop at certain completion, otherwise look up the proposed continuation by actual reading. Check the choice against every survivor. Regroup by the full reply history and declare only unanimous finishes. Keep membership and per-body errors separate from branch counts.
4. Vectorize on the 49 support and member pairs per drawing. Time the calculation with repeated hand drawings, check against the independent interpreter and document the metric units. Generate no new Marks panel outcomes.

## First run

Before implementation `python3 -B -m unittest tests.test_marks_virtual` stopped with `ModuleNotFoundError` on `scripts.marks.virtual`.

## What replay measures

Call [`replay(plans, predicted_t, predicted_u, actual_t, actual_u, caps, needs, index)`](../scripts/marks/virtual.py). Supply the [small-menu plans](../scripts/marks/search.py) and the two pairs of T and U arrays with the same matrix order. Each drawing uses its own 14 caps, two demands and a matrix index. The routine checks the submitted tree against its predictions. Set `missing=True` only for the measured-continuation diagnostic. A predicted cut using a missing record on any original branch member is invalid even in that mode.

The output contains signed int32 arrays with one row per drawing and one column per [prior](../scripts/advance/data.py). A member can occur under several priors. Keep those contexts when measuring a forecast. Only the [physical evaluation](0105_marks_observer.md) on the support actually earned by A scores the real simulated pair.

| Quantity | Unit and meaning |
| --- | --- |
| `count`, `passes` | Members declared after replay and members individually meeting the requirements |
| `false_positive`, `false_negative` | Members declared only in prediction and only on replay respectively. Predicted count minus replay count equals the difference |
| `pass_changed` | Members whose individual finish changed |
| `illegal_first` | One if any member blocks the proposed opening. No opening measurement follows |
| `branches` | Distinct actual first readings on admitted openings, including zero |
| `completed`, `missing`, `stopped`, `illegal_next`, `continued` | Partition of branches into certain finishes, absent predicted readings, explicit stops, refused follow-ups and admitted follow-ups, in precedence order |
| `fabricated` | Distinct predicted first readings absent after an admitted opening |
| `first_paid`, `first_changed`, `support_changed` | Members taking an opening, members with different first readings and members with different first survivor sets. The last two use only paid openings |
| `rerouted` | Members in unfinished groups with an available branch selecting a different second command, including stop, before checking permission |
| `second_paid`, `last_checked`, `last_changed` | Members taking a second action, members taking the same second action as predicted, and changed readings within that matched subset |

## Checks

Build `cargo build --release --bin cam-marks`, then run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B -m unittest tests.test_marks_virtual`. All nine tests passed. On the five hand drawings an exact forecast reproduced all 105 counts. For the [altered Base prediction](../papers/frumentarii/34_forecasting_marks.md) on 17, the imagined two declarations yield one individual pass and zero declarations on replay. A separate example exchanged which member could declare while keeping the total fixed. Another gave both members the same actual reply despite their forecasts prescribing different actions. Both received the same continuation.

I also compared all 20 fields to an independent scalar interpreter for 6,720 invented trees, including central-only choices. They agreed. Twenty calls on 1,528 rows cycling over the five hand examples took 1.38 seconds total, median 0.063 seconds per call with one numerical worker. This measures replay only. No new Marks panel outcomes entered these checks.

[Independent review](../docs/reviews/48_marks_diagnostics.md) matched all 20 fields on a further 3,780 invented trees, including refusals and rerouted replies. The loader must still bind the calibrated answers and model predictions to the same matrix order.
