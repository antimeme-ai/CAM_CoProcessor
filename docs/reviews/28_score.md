# Scoring the earned support

I reviewed [the scorer](../../scripts/advance/score.py) and [its tests](../../tests/test_advance_score.py) against [the decision contract](../ADVANCE.md), [implementation plan](../ADVANCE_PLAN.md) and [scoring plan](../../journal/0075_advance_scoring_plan.md). I used development trials and invented forecasts only. All four test methods passed with a development-only fixture.

## One numerical defect corrected

Three parents each contribute three eligible cases. Recovering 3, 3 and 1 cases gives the same mean as recovering 1, 3 and 3. The original floating reduction returned 0.7777777777777778 and 0.7777777777777777. A strict comparison could award a win for a tie.

The revised calculation sums exact fractions before formatting. Both permutations give 7/9. I checked 60 random sets of 73 parents against an independent fraction sum in both orders. The parent table now retains integer counts for jointly new profiles as well as both strict criteria. Use these counts for the promotion gate. The displayed rates round to binary64.

## Independent checks

- I combined the six development A jobs with three groups of four B records. One group was the worked quartet. I formed two synthetic groups by rearranging other development trials to exercise indexing and weighting. I varied the dictionary and the A jobs used to project its prices across three runs. No fitted model or evaluation population entered these checks.
- For each run I ranked plans by integer value and the physical tie order, decoded the terminal masks and joined each A body to its B trial. All 6,984 choices across 97 policies agreed. I checked job totals, two-piece successes, identified bodies, effort at B, strict recoveries, swap advantage and jointly new profiles against the summaries, including 582 family and topology rows per run.
- Maximizing over the raw opening relation and separately over complete trees gave six strict openings and fourteen strict trees in the fixture. The per-parent counts and common-code losses agreed. I checked the score of a common code by summing across As before maximizing.
- Exhaustive enumeration on 96 small synthetic instances agreed with the maximum pairwise conflict bound. All 476 reported witnesses had disjoint optimal sets at the stated A. This is a lower bound on message count.

A signed prediction effect of −1 can be genuine. One shared policy had shift 5, retention 0 and prediction −1, giving regret 4 relative to the dictionary ceiling. Determine applicability from the policy or the nonnegative shift field. Treating every −1 as missing would erase this case.
