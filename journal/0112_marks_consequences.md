# 0112 · When does a mistaken mark change a permission or a group?

## Subplan

[Phase 7](../docs/MARKS_PLAN.md#7--find-the-mistakes-that-matter) asks how often a forecaster mistakes the consequences of a proposed action before any plan wins. Given aligned predicted and reference T and U, compare the same hypothetical member on each side under all 21 priors. Keep the 112 cuts and their 112² ordered pairs. Separate the [chosen-tree replay](0108_marks_virtual.md), which also considers probes and matches branches by observed values. This diagnostic receives no stock, action tree, pricing weights, simulator or response table.

1. Write tests against a missing module. Use the five published drawings to check eligibility against [literal stock inspection](0110_marks_physical_check.md). Use invented replies for exact counts of false admissions, missed permissions, mixed group completion, prefix errors, unequal survivor sets, and unmeasured continuations. Test repeated input weights and invalid records.
2. Expose `counts(t, u, truth_t, truth_u, caps, needs, index)`. Take the same dimensions and matrix mapping as the physical checker. Return an integer array per field with two rows and five columns. Retain prior and member multiplicity. For the individual column use each body once in its singleton prior. Count actual admission and mandatory completion separately.
3. Group on complete reading prefixes even when a proposed action would have been refused. Compare the sets of surviving members around the same hypothetical member. A missing terminal prediction excludes the corresponding individual comparison. Exclude a group when any predicted peer needed for that branch has no terminal record. Count both kinds of absence.
4. Reuse identical inputs at their actual multiplicities. Measure runtime on synthetic inputs. Run only on the hand drawings and synthetic cases, then send the unit for independent review.

## Before implementation

`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B -m unittest -v tests.test_marks_consequences` stopped at import with `ImportError: cannot import name 'consequences' from 'scripts.marks'`. The tests include a scalar set oracle, hand-derived prior multiplicities, the physical hand examples and malformed input cases.

## What is compared

The [implementation](../scripts/marks/consequences.py) groups equal keys formed by the matrix number, 14 caps and two demands. After comparing one key it restores its full multiplicity in signed 64-bit totals. A byte holds the eight possible peers at a fixed action address. Intersect the prior with the first reading class, then intersect that result with the second reading class. Equal last replies alone cannot reunite two branches. Packing each row of 112 or 112² candidate bits into whole words lets repeated population counts reuse the same eligibility masks.

`Counts` fields in `FIELDS` order each have shape (2, 5). Row 0 counts openings, row 1 ordered pairs. Each prior containing a member contributes separately. The five overlapping columns use only reference eligibility. Their `n` values on drawings 9001–9005 were as follows.

| Column | Reference population | Openings | Pairs |
| --- | --- | ---: | ---: |
| 0 · ALL | Every proposal | 27,440 | 3,073,280 |
| 1 · INDIVIDUAL | Admitted under a singleton prior | 1,442 | 57,556 |
| 2 · ADMITTED | Entire history fits its successive groups | 6,993 | 237,118 |
| 3 · REACHABLE | Admitted with no mandatory earlier finish | 6,993 | 237,118 |
| 4 · LIVE | Earlier actions admitted and still unfinished, before testing this action | 27,440 | 783,216 |

All 112 follow-ups count on each live opening. A group can finish even on a hypothetical cut that exceeds its cap. Report the population with the error. A false group admission is invisible on ADMITTED and REACHABLE by construction. LIVE includes those mistakes at genuine opportunities to choose.

- `missing` counts absent U entries for this member. Subtract it from `n` for current-cut `member_false_admit` and `member_false_refuse`, individual marker `false_finish` and `missed_finish`, changed current `reading` and changed full `prefix`.
- `group_missing` includes all members whose predicted first branch requires an absent U, including the missing member. Subtract it from `n` for `false_admit`, `false_refuse`, `false_complete`, `missed_complete` and `survivor`. Each side uses its own observation classes. Admission requires every preceding permission and a fitting floor for every current peer. Completion requires both markers for every survivor. A survivor error is one changed set per context, regardless of how many peers moved.
- No censoring uses a forecast's own decision to stop. A forecast that would stop early can still be asked the second question. Group completion and mandatory stopping are separate from physical permission. A wrong opening permission can propagate through every pair. Compare the local floor errors separately before attributing the disagreement to U.

## Verification

The [seven tests](../tests/test_marks_consequences.py) passed under the same command after implementation. Ruff format and check passed. The hand eligibility totals match literal stock inspection. The tests also cover one false opening refusal affecting 11 members of three priors, a changed reply on every body with no group change, a mixed finish, an absent member and the multiplicity of repeated proposals. An independent synthetic check varied all seven slot records, caps, demands and matrix order on seven drawings, including missing U and noncontiguous arrays. Set enumeration agreed in all 140 cells. Repeating one hand drawing 8,192 times returned 5,035,261,952 pair proposals.

A single CPU run with 1,528 synthetic rows repeating 630 distinct inputs over 17 random matrices took 7.34 seconds, down from 10.55 seconds with unpacked event masks. Peak process memory was about 64 MiB. This measures the diagnostic on invented data. The caller still owns matrix alignment and the reference records. No held inputs, physical runs, GPU, price projection or winning-tree search entered the test.

[Review 52](../docs/reviews/52_marks_reach.md) verified all 140 cells against member enumeration. The review's synthetic example has 29,055 false permissions before actual second-cut admission. Requiring a truly allowed pair in the denominator would hide every one.
