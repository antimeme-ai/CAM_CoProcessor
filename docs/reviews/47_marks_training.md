# 47 · Choosing a predictor before comparison

**Accepted after four corrections.** I reviewed the [training driver](../../scripts/marks/train.py) against [phase 5](../MARKS_PLAN.md#5--train-a-memory-that-must-answer-the-second-cut). I used the registered fitting and tuning inputs and synthetic schedules. I ran no scientific fits and examined no comparison outcomes.

## Selection and timing

I independently summed each code's intercept, singleton credit and support losses from the raw fitting projection, charging masks 6 and 96 together. All 43,372 full-library scores agreed across 4,744 fitting and 1,452 tuning drawings. Both panels have the prescribed masses. The fitting fallback is code 2. Restricted and full fitting score RMS are 946.212107 and 933.640793.

In a simulated accelerator call for arm 13, source 10, I intercepted fitting and checked the full-label ranking input. The driver saved and reloaded the model, then requested CPU scores. Cycling the seven active codes in tuning order gave **625,746,433** weighted declarations by both the scalar calculation and the driver. This is a wiring check. No learned performance follows from those assignments.

The driver sums integer tuning totals across paired starts, favors the lower rate on ties and selects a single Direct finalist. Standalone cost includes applicable target preparation, the same seed's encoder when needed, setup, updates and finishing. The setup column includes graph capture. The driver reports tuning separately. Report the achieved median alongside each budget. A replayed update count cannot guarantee matching wall time across devices.

## Counterexamples and closure

- A zero score spread originally aborted training. The revised numerical failure path retains the failure flag and emits the fixed code. Structural input errors still fail.
- On the [schedule fixture](../../tests/test_marks_train.py), making arm 7 fail in 10 μs per nominal 100-update fit produced a **50,000,000-update** target. The revised driver marks that comparison unmatched and requests one update. A failed selected JEPA fit invalidates all three matches.
- The original replay accepted steps computed for source 7 after source 9 became the finalist. It now checks the source identities before reuse.
- Empty and mixed deployment tables previously passed. The driver now checks full coverage, shared settings by arm and one fallback. I confirmed a 13-row rehearsal loads only with its explicit seed subset.

All six targeted schedule, material and failure tests passed. Keep failures and unmatched budgets visible when applying the promotion criteria.
