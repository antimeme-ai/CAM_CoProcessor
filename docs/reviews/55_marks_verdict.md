# 55 · Can these comparisons justify a recommendation?

**Accepted after correction.** I checked the [verdict calculations](../../scripts/marks/verdict.py) against [the comparison plan](../../journal/0115_marks_comparisons.md) and [the decision criteria](../MARKS.md#which-differences-decide-the-test). All inputs were invented. No study fits, drawings, forecasts or outcomes entered the computations.

## Counterexamples and corrections

- Raising every JEPA grade in the [small fixture](../../tests/test_marks_verdict.py) to 200 per unit mass, keeping A and adjusting B and totals, originally gave strict wins despite losses to exact planning of −2,750 and −6,000. The corrected checks enforce the exact and best-price ceilings within each group. They also reject a fixed submitted price worth 1,000 per drawing against a supposed best fixed price worth 999.
- Swapping the two blind assignments preserved valid row totals. Pooled planning then earned 1,098 despite an available 1,110. Equal-group planning earned 2,280 despite an available 2,432. The revised checks price each assignment at both weightings and reject this substitution. A blind plan may still beat the seven-price limit. In that case the halfway criterion remains unanswered.
- A file with 200 copies of a zero training row was enough to report zero failures. The new reader rechecks the tuning schedule and selected failures. It rejected the duplicate roster and a separate change of group identity. A complete synthetic publication produced 210 averages, 72 comparisons and 2,640 group rows.

## Independent calculation

For 64 synthetic games with all 87 method and start identifiers, I priced the available hindsight alternatives separately at each weighting. Integer sums and strict sign counts agreed on all 1,536 paired comparisons, including ties, unequal groups and nonpositive headroom. The checks still allow a policy that sees only the menu key to beat the best common assignment in one group while losing across the panel. All six unit tests passed.

## Interpretation

Read `strict_scores` as one arithmetic condition per rival and weighting. A recommendation also needs the failure veto, positive headroom, fidelity, strict edits, complete families, transfer limits and measured cost. The two weightings change start totals but preserve the sign within each fixed group.

For the wrong-memory test, distinguish exchanges where the donor and recipient require different true terminal records on the same second cut. Count changes from a correct recipient answer to a correct donor answer and the reverse. Keep unchanged targets and equal-mark exchanges separate. Report the physically reachable denominator and signed declaration change. A different first mark can leave the entire terminal answer unchanged.
