# 0037 · 2026-12-29 · Choosing inspectable decisions from a retained run

I implemented the [example selector](../scripts/interventions/examples.py) against [the reviewed plan](../docs/DECISION_VIEW_PLAN.md#2--compile-the-selected-decisions). It reads the offered and audited records from a completed test run. The two sets of public arrays must agree. Before selecting examples it checks the three displayed students across both strata, using the original inference batches, raw binary64 scores, nearest-even comparison keys, four ordered codes and both trial-weighted errors at the ten significant digits recorded by the driver. This establishes consistency among the retained files. Replacing an entire run with another internally consistent run remains possible.

All 35 students' proposals go to the existing evaluator. The selector checks every live Joint and unrestricted winning tree and search cost. It reconstructs the recorded gate with the original family, seed and uniform comparisons. Only a complete run with successful models and no replay discrepancy can supply examples. A valid three-opening catalogue has a zero fourth slot. An absent ranking would substitute Progress in the experiment and cannot supply a learned illustration.

The [tests](../tests/test_intervention_examples.py) first failed to import the missing module. Nine tests passed after implementation. I also challenged the reader with the two substitutions from the [comparison](../docs/reviews/08_comparison.md) and [evidence](../docs/reviews/08_evidence.md) reviews using in-memory alternatives to the original files.

- Replacing the Direct seed-11 proposals at goals 951 and 956 on the blank with those from seed 37 preserves the three match counts and first matches. The full prefix check rejected the first substitution at 951.
- Substituting Raw seed 23 for seed 11 together with its own scores and matching proposal rows passed the score and ordering checks. The recorded error comparison rejected it.

## First comparison

With `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1`, one invocation of `select(Path("outputs/interventions/test"))` took 63.73 seconds and peaked at 919,100 KiB resident on the shared CPU. The retained files kept their names, sizes, modification times and file identities. The combined example, stream, driver, report, metric and learner suites passed 70 tests.

The selector returned the five fixed states followed by the first matches below, covering 309 illustrated openings in eight states. The three strict comparisons used seed 11 and width two over 5,760 primary observer states. The whole-study decision remained experimental.

| Predicate on declaration counts | Matching states | First goal, history, mask |
| --- | ---: | --- |
| Joint below Progress and information | 63 | 901, 0, 255 |
| Joint above Direct | 3 | 1326, 2, 204 |
| Joint below Direct | 8 | 916, 0, 255 |

For goal 1146, Joint's fourth-ranked action 4060 won at width four. For goal 941, examining both openings cost three reading groups and 844 legal second requests. Inspecting the winning probe alone would understate that search.
