# 52 · Which imagined contacts could the tool reach?

**Accepted after correction.** I checked [occurrence weights](../../scripts/marks/reach.py), [consequences](../../scripts/marks/consequences.py) and [record fidelity](../../scripts/marks/fidelity.py) against [phase 7](../MARKS_PLAN.md#7--find-the-mistakes-that-matter). All 19 hand and synthetic tests I ran passed on CPU, including the [Far regression](../../tests/test_marks_fidelity.py). I skipped the population test and used no held inputs or outcomes. I also confirmed the detached-group guard from [review 51](51_marks_score.md).

## One error moves from nine opportunities to five

Use [Far, drawing 9002](../../tests/marks_examples.py), body 3, with bodies numbered from one. At the witness, first requests 3 and 4 both leave depth 2. A further request 9 gives terminal record (0,0,6,6). Invent just one error, changing that final reply from 6 to 7 after request 4.

Rotate requests within classes of equal measured first marks, holding the body and opening slot fixed. The error moves to request 3. Priors 6, 102, 238 and 255 now retain body 2 alongside body 3. Body 2 also reads 2 after request 3, then would cut to 8 above the permitted 7. After request 4 it reads 3 and leaves the branch. Two terminal predictions changed. The raw error count stayed at one while **reachable errors fell from nine to five**.

This is an exact check on the [equal-mark control](../../scripts/marks/intervene.py). Each class has identical true terminal rows and the exchange permutes its predicted rows. The total unweighted error count must stay fixed. Peer membership can still change the weights. Measure changed records, reachable errors, winning plans and earned pieces separately.

## Failures reproduced

- Supplying a single changed matrix in place of three to the slot rotation silently broadcast across the hands, inventing 12,690 changes, 8,502 reachable. A single terminal field or a partial missing tuple also passed.
- Swapping the body and opening axes of the reachable weights preserved 237,118 total occurrences yet doubled the count for a single wrong reply from three to six. Casting a Boolean novelty mask to bytes inflated its complement from 218,376 to 60,446,348. Negative exposures passed too.
- The revised checks rejected these inputs. A coherent first mark at depth 16 on request 1 now contributes to a separate above-request count even when every incidence bit matches.

## Denominators

I followed each member through both reading classes for five invented drawings with repeated matrices, varying limits, early finishes and missing records. All 1,214,976 exposure entries and 140 consequence cells agreed. Of 3,073,280 ordered cut pairs, 952,518 passed admission and 752,976 were reachable. Testing the 1,254,848 opportunities **before** second admission revealed 29,055 false permissions. Counting only truly admitted pairs necessarily hides these.

For consequences, column zero counts every proposal with prior and member multiplicity. For fidelity, access zero counts each record once per supplied matrix, including unused matrices. Select the panel's matrices first. Independent per-record checks matched all eleven terminal slices, the substitutions and both memory exchanges.
