# Decision viewer review · What changed the choice?

I reviewed the [viewer design](../DECISION_VIEW.md), [comparison rules](../INTERVENTIONS.md) and scoring code before viewing any held artifacts. Four details need to be explicit.

## 1 · A missing winner can cost zero declarations

Show the ranked prefix, its chosen action including free stop, the unrestricted winner and the **declaration deficit** separately. Suppose four bodies yield one declaration and two physical passes under the unrestricted winner, versus one declaration and one pass under the restricted winner. Omitting the former changes the Bellman choice, yet coverage is one and the deficit is 0/4. Test this case, an all-zero declaration tie, and a fourth-ranked proposal winning at width four. Charge branches and legal second requests for every expanded opening, including losers. Keep those totals unchanged when inspecting another body or opening.

## 2 · Keep ranking and evaluation in the experiment

Read one explicit run retained with `--keep-arrays`. The [driver](../../scripts/interventions/driver.py) saves scores and ordered proposals before audit. Check models and score keys against that run, use `compare_public`, [`assess`](../../scripts/interventions/metrics.py) and `check_pass`, and export the decisions. Missing files, swapped arms or an all-zero learned row must halt generation. The evaluator normally treats a zero row as a Progress fallback. Never refit or rewrite experiment outputs to fill a gap.

Only four positions are recorded per restricted ranking. List other representatives in labeled code order. Full examines all representatives. Keep sorting out of browser code. For example, codes 226 and 227 scoring 0.00195312 and 1/512 tie at key 195312 under nearest-even rounding. JavaScript `Math.round` promotes 227. Test this pair and confirm that switching body, alternative or evaluator visibility preserves proposal order and chosen action.

## 3 · Specify the example scan

Compare strict **declaration counts** at width two and seed 11, using Progress and information as the explicit challenger. Scan all 720 × 8 = 5,760 primary observer states in stream order, representing 17,280 physical trials. History 1 begins with mask 136. Report matches per predicate including zero. Keep each first match before deduplicating by (goal, history, mask), preserving every selection reason including overlaps with the fixed list. Label 1461 as a paid-ring control outside the primary scan. On 941 the witness distinguishes radii. The continuation chooses a sweep or dwell.

## 4 · Keep the decision gate visible

Direct, Raw and Joint have separate students. Only Joint at seed 11 and width two has an independent restricted Rust execution. Joint's predictor contributes during fitting. The deployed student ranks from public summaries alone. Display the same run's overall gate decision beside the seed-specific examples and link to the full comparison including the omitted controls. Neither an illustrative win nor a difference from Raw isolates the cause of the ordering change.
