# 0109 · Did an edit need a different decision?

## Subplan

Implement the [sibling comparisons](../docs/MARKS_PLAN.md#7--find-the-mistakes-that-matter). Draw edges within one fixed-demand parent by changing exactly one axis. Test the complete incidence and equal-input counts from the drawings alone. Start with failing checks on missing interfaces, including a literal small numerical game, distinct codes tied for first, a blank eligible slice, and [the published Base and Plus losses](../papers/frumentarii/29_which_questions.md#what-the-missing-distinction-costs-on-a). Limit development to invented values and previous examples. Leave the new comparison trials untouched.

Reuse [Advance](../scripts/advance/decisions.py) to maximize the sum for a shared A tree or a shared opening with subsequent adaptation. A common price instead maximizes the sum over all As for both Bs. Precompute the regrets of all seven messages, validate supplied totals and retain the whole set of winning codes. Keep these calculations outside the loop over methods. Measure recovery of both unrestricted optima per A and edge, then average the eligible fractions [within family and across families](../docs/reviews/44_marks_learning.md). Count whole-family recovery wherever one code suffices. Distinguish the gain against one common code from the gain against exchanging the issued messages.

Publish numeric tables per edge, family, group and edit. Keep exact numerators, denominators, ties and empty cases. Test the reported quantities against direct counts, then check performance on synthetic values with real input dimensions before independent review.

## Red

`python3 -m unittest -v tests.test_marks_siblings` failed at import on the absent `scripts.marks.siblings`. The finite game uses three A menus. One permits a common opening but needs different continuations, the next needs different openings and the last can never switch. Its two eligible families distinguish 1/2 family recovery from 1/5 pooled. A third has a common best price yet can gain over an exchange. In the fourth every pair shares a winning code but the four endpoints have no common winner.

## Score the edges

Call [`report(batch, pairs, choices, j, labels, predictions, output)`](../scripts/marks/siblings.py) once per complete comparison panel. Pass the original Drawings, the Advance Pairs with matching second IDs, the 576 × 7 selected first-tree row indices, the B × 7 declaration totals summed across As and positive distinct method numbers. Predictions are method × B with actual code numbers 0, 1, 2, 4, 5, 6, 7. The output directory must be new.

The scorer checks family order, fixed demands, equal-key edits, the selected first rows and each supplied score. It uses every available opening class before the final partition merge. It subtracts shared-tree and shared-opening maxima separately from the sum of two unrestricted optima. These calculations are per A. Maximizing a shared code instead adds the two code-score rows after summing across As, then maximizes over seven offers. Store regret for every (B, price, A) in a signed byte. Its range is 0–16. Two regrets and their exchange fit in the same type. Sum across rows in wide integers. Reuse the opening alternatives, eligibility and regrets for the full list of methods.

- **edges.tsv** holds the two B IDs, parent, group, changed coordinate and levels. Axis 1 moves the high disc. In relations axis 2 moves the low cap. In shapes axis 2 moves the required site and 3 changes the low permission. Levels start at zero. `exact` sums separate full optima. `tree` and `opening` count strict As. Each loss sums the deficit across As. `best` sums the two best code scores, `common` uses one price, `code` is their difference. `winners` is a mask with bit k for every best common price k.
- **families.tsv** has one row per method and fixed-demand family. **summary.tsv** totals those rows by group and for the panel at group 0. **edits.tsv** separates edit levels and equal versus different menu keys. In method tables `cases` counts A and edge pairs. `changed` counts edges with different messages. Tree and opening changes count contexts where the selected row or first command differs. Later changes count tree changes with a common opening. `both` counts recovery of both unrestricted optima. For each of tree and opening retain strict contexts, their hits, eligible edges and eligible edges recovered on every strict A. Subtraction gives the indifferent contexts and their hits.
- In method rows `code` counts edges with positive common-code loss. `code_hits` counts recovery of both best price values on those edges and `code_both` counts it across all edges. `earned` sums the issued values over edge endpoints. `over_common` subtracts each edge's best common price. Wins and losses count the two strict signs per edge. `swap` is the issued total minus the total after exchanging messages between siblings. Its wins and losses count signs per A and edge. Zero differences stay in the denominators.
- On a family, `best`, `common` and `actual` count each B once under separate best codes, one best price for the whole family and the issued prices. `weak` requires the first two totals equal. A weak hit requires the issued total equal the first. Group and panel rows sum the family figures. `weak_regret` counts missed declarations on weak families. For strict tree and opening rates average within-family fractions equally over eligible families, using rational arithmetic before display. The rate is −1 on an empty slice. The family table retains the integers for exact comparisons.

## Green

```sh
CAM_ADVANCE=outputs/advance/v1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m unittest -v tests.test_marks_siblings
```

All five [tests](../tests/test_marks_siblings.py) passed. Base and Plus give common-code, opening and tree losses 48, 49 and 50. Both physical restrictions are strict on 48 of the earlier 576 As. The drawing-only checks give 448 and 2,700 edges with the expected 88 and 36 equal-key edits. A separate direct enumeration checked the 26 edge counts on all 2,401 assignments of seven prices to four sibling positions in each of four invented families.

To check the reporting path I repeated only the earlier Base, Plus and Shifted examples with invented IDs and 80 synthetic methods. The two panel sizes took about 1.5 and 4.1 seconds. These timings cover few distinct prices and need no forecast training. The new comparison drawings entered only the input checks. I generated no new comparison contacts, plans, counts or outcomes.

## Review

[Review 48](../docs/reviews/48_marks_diagnostics.md) found that an overstated maximum could corrupt joint recovery and pass an accounting check that subtracted the same overstatement. Reproduced the failure by raising one toy-game value by one. Now maximize over the available partitions in each block using only the two job tables. Check every unrestricted pair value against that maximum. Six sibling tests including Base and Plus and all nine virtual replay checks passed.
