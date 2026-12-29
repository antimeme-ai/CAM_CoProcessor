# Advance decisions · independent review

I checked [the scoring functions](../../scripts/advance/decisions.py) against the [decision criteria](../ADVANCE.md#checks-before-interpreting-a-gain). I used synthetic menus and development trials only. Ten [test methods](../../tests/test_advance_decisions.py) passed with the existing development bank substituted at setup. I omitted the fit and tune geometry test and independently obtained multiplicities 1, 2, 2, 1 for the hand quartet.

## Physical joins

For each of 252 A plans and controls I decoded the partition into member sets and joined the terminal mask and physical body to each of nine B jobs. All 18,144 joins agreed on declarations, surveys, remaining work, actions, optional removal, probes, identification, double acceptance and the cost of solving B afresh per trial. All 54 privileged optima including canonical ties agreed, as did B totals and declaration sets for all 387 job and partition combinations.

**Two successes on each piece can give zero double successes.** A1081 partition 4768904 succeeds on bodies 2 and 6. B902 succeeds on 1 and 5. Using the smaller declaration count would overstate double acceptance on 451 of the 2,268 alternatives.

## A reversal can be harmless

On B2193 and B2194, A970 selects openings 4060 and 4745 respectively. Their totals across the eight bodies are (8, 8) and (6, 8). Correct assignment beats exchange by two, yet 4060 alone achieves both optima. The common-tree and common-opening deficits are both zero. On A901 the same edge gives (8, 8) and (7, 9), with both deficits **one**. I checked every quartet edge on all six As directly from opening records and B trials.

I enumerated 500 synthetic games with 11,908 A and B pairs and up to 43 partitions. Direct set intersections, per-opening maxima, every available pairwise price difference and the reported conflict witnesses agreed. The three signed shift, tie and prediction terms added across subgroups when I kept global code selections fixed. Exhaustive subset search matched the maximum clique on all 32,768 simple graphs with six vertices.

## Corrections and caller checks

The old swap calculation accepted one A row repeated across all As, reversed A rows and negative indices. Inconsistent active columns allowed two unavailable scores to overflow to zero. An inactive prediction produced a spurious signed effect of −9,223,372,036,854,775,800. The revised checks rejected these inputs, negative codes and displaced inactive sentinels. Preserve the sentinel when restoring singleton totals.

The edge helper groups consecutive rows in fours. Duplicate or mixed parents can still satisfy that length check. Before edge scoring require distinct B identities, one parent per block, variants 0 through 3 in order and the full expected parent set.
