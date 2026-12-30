# How to read the Marks experiment

[Design](../../MARKS.md) · [Run one drawing, refit one model or reproduce the comparison](../../MARKS_RUN.md)

## Read one line

In [average.tsv](comparisons/average.tsv), filter to `panel=1, weight=0, method=400`. This is the wide model on unfamiliar relations. Divide `total` by `starts` for mean declarations across 448 next drawings. Divide again by `mass` for declarations per next drawing. The latter is out of 9,216 pieces, since each B is paired with all 576 earlier jobs on eight bodies with two blanks each. Divide `gain` by `room` **only when room is positive**. This measures the fraction of the benefit available to a perfect assignment of seven price messages over the best blind common plan. It is not a fraction of all pieces.

`weight=1` gives each geometric group the same total mass. Use the mass column from that population. Selections made in hindsight were redone with those weights. Group totals use the same assignments that win across that population. The former can lose to an individual policy in one group. `half` indicates whether at least half the positive opportunity was recovered, with −1 for a nonpositive opportunity. `exact_loss` is the difference to the more informed planner 19. The aggregates are integers summed across starts, including their denominators. `starts`, `drawings` and `mass` are separate factors. The weighted number of pairs of pieces is 4,608 × starts × mass.

[Paired comparisons](comparisons/paired.tsv) give JEPA minus the indicated alternative at the same five starts. Count strict wins, ties and losses first on starts and then on geometric groups. A win in a group requires the sum over its five paired starts to improve. `strict_scores` requires a positive total, four or five wins on starts and a strict majority of groups. It does not evaluate memory, failure, cost or transfer requirements. [Individual differences](comparisons/groups.tsv) give the weighted denominators for recomputing every sign. [Failures](comparisons/failures.tsv) separates training, selected training, CPU and accelerator counts.

## Methods

Single models have numeric ID 100 × arm + seed. Seeds are 11, 23, 37, 53 and 71. A multiple of 100 in a summary stands for all five starts. Special IDs 1–22 each stand for a single policy.

| Arm | Trained prediction |
| --- | --- |
| 1 | JEPA, normalized error on fixed mark embeddings |
| 2 | Depth, categorical error through the same fixed decoders |
| 3 | Adaptive, the same categorical error with trainable decoders |
| 4 | Wide, raw categorical depth predictions with expected depths passed to the second model |
| 5, 6, 7 | Direct small-menu fractions, score regression, pairwise ranking |
| 8, 9, 10 | Direct full-menu fractions, score regression, pairwise ranking |
| 11, 12, 13 | Time controls for Depth, Wide and the tuning-best Direct source, here 8 |

| ID | Reference or hindsight comparison |
| --- | --- |
| 1 | Fixed price, chosen on fitting goals |
| 2, 3 | Mean fitted scores at an exact match of the menu input K or the 98-value geometry vector, else method 1 |
| 4, 5, 6 | Nearest fitted scores in K, the 98 entries or those entries plus the wide-dwell bit |
| 7 | Fitted six-bit local lookup with the [specified substitutes](references/missing.tsv) |
| 8 | Central dwells and three probes |
| 9, 10 | Retain only the new floor at the endpoint, or force the old minimum to zero |
| 11, 12 | Seven-path search with measured responses or the shorter translation schedule |
| 13, 14 | Full geometric search with the same two calibration alternatives |
| 15, 16, 17 | Best one price, one price per identical K, one price per drawing, all in hindsight |
| 18 | Best blind plan for each first drawing, chosen in hindsight without knowledge of the individual B |
| 19 | Exact plan for A given the individual B's full continuation values |
| 20, 21, 22 | Carry and the two fixed witness procedures from Advance |

K comprises the two ordered arrays of contact bits, both sets of caps and both demands. The wider input of methods 3, 5, 6, 13 and 14 may distinguish goals within one K. They do not have bound 16. Methods 18–22 are not limited to the seven messages.

## Before the comparison

- [Index](inputs/index.tsv) assigns each drawing to a panel, fold, family, geometric group and matrix. Panel 0 is for hand examples, 1 new contact relations, 2 new shapes, 3 detached pairs and 4 inert edits of panel 2. Folds 1, 2 and 3 are fitting, tuning and comparison. [Counts](inputs/panels.tsv) retain duplicates, impossible demands and menu limitations. [Unseen](inputs/unseen.tsv) uses global matrix identities, radii 1 and 2, slots 0–6 and six-bit pattern numbers.
- [Calibration](calibration/summary.tsv) records blanks, sensor uses, optional depth removal and distinct response cells. Both full and short transcripts were observed on simulated blanks. [Construction](training/construction.tsv) counts hypothetical contacts and searches made from those readings. Counts over overlapping supports are checksums.
- [Fits](training/fits.tsv) records all 200 attempts including five encoder fits numbered 0. Rate indices 1–3 mean 0.0003, 0.001 and 0.003. The encoder has rate index 0 and learning rate 0.003. [Tuning columns](training/tuning.tsv) after ID and mass have label 10 × model ID + rate. Reprice each message against the full targets. [Selection](training/selection.tsv) sums over all five starts with combined denominator 622,080. [Shared](training/shared.tsv) gives JEPA minus Depth at each shared rate. [Losses](training/loss.tsv) give first, last and mean per term before updating. Unused terms are zero.
- [Fit times](training/timing.tsv) are seconds. Capture time is inside setup. Standalone costs include appropriate [target preparation](training/preparation.tsv), encoders, labels, setup, optimization and finish. They exclude the separate tuning inference. [Lengths](training/match.tsv) were calculated before running the final 45 fits. [Budget](training/budget.tsv) gives intended and measured medians. Reuse lengths when comparing numerical archives.
- [Deployment](deploy/models.tsv) gives the selected rate and length, actual source, failure and fallback fields for each arm and seed. [Weights](deploy/weights.tsv) binds the schedule as item 0 and each numerical file under its method number. [Learned forecasts](learned/inventory.tsv) were released before the [references](references/inventory.tsv). Each directory includes timings, local matrix indices, a drawing digest, raw numerical answers and a price per method and drawing. See [Answer.read](../../../scripts/marks/forecast.py) to restore ordered arrays including marks, count numerators or scores. [Devices](learned/devices.tsv) counts unequal complete records or values, drawings with count differences and changed messages. CPU predictions are authoritative.
- [Physical](physical/inventory.tsv) indexes the local observer tables `a, b, open, effort, tracks` in order 1–5. Generate them with `evaluate observe`. The original drawing and global price table are checked separately.

## Outcomes and changes of drawing

[Work](assessment/work.tsv) gives raw counts for the first-job bank (0) and each B panel. The A trials include plans that a given message never selects. The B trials cover all 49 support-member combinations, once per drawing. [Support](assessment/support.tsv) records the optimal declaration count for every possible B starting support. [Admissions](assessment/admission_totals.tsv) separates all proposals, permitted groups and opportunities after compulsory stopping. `cut_` columns use cuts only. Sections 1–3 of the assessment repeat the same analysis. Panel 4 requires identical physical trials, prices and consequences under the original bands.

- [Values](assessment/1/values.tsv) gives all seven messages per job. J is the earned total, `fit_full` and `fit_small` are projections under 768 fitting As. [Jobs](assessment/1/jobs.tsv) includes fixed, shared and individual hindsight choices. `winners` marks all tying prices by bit position. `full` and `small` are projected choices. Stratum 0 is ordinary, 2 has a requirement above the effective limit and 1 is further restricted by the small menu. [Strata](assessment/1/strata.tsv) retain those outcomes.
- [Scores](assessment/1/scores.tsv) have group −1 for all jobs. A and B count declarations. For each blank `survey` counts physically passing pieces, `missing` sums depth deficits, `paid` counts actions, `optional` sums optional removed depth and `probes` counts point measurements. `both` counts pairs earning two declarations. `known` counts singletons at the handoff.
- [Difference](assessment/1/loss.tsv) gives the signed decomposition of regret relative to 17. Shift is best less fitted full, menu is fitted full less fitted small and prediction is fitted small less issued on the actual work. Positive and negative contributions are kept separately. Fitting shortfalls under each label source are nonnegative. [Moves](assessment/1/moves.tsv) compares each assignment with 11, 13 and 18. `opening` and `later` compare A plans per A and B, counting later changes only at an unchanged opening. A and B gains and losses count individual declarations. Pair changes sum over eight bodies before taking signs. Job changes sum over all first jobs before taking signs.
- [Edges](assessment/1/edits/edges.tsv) list comparisons with just one coordinate changed. On panel 1 axes 1–2 change the higher disc orientation or lower tip. On panel 2 axes 1–3 change orientation, required site or low ceiling. On panel 3 each pair is one family. [Families](assessment/1/edits/families.tsv) and [summary](assessment/1/edits/summary.tsv) use group **0** for the aggregate in the latter. Detached group IDs here are 1–6, one more than in the drawing index. `tree`, `opening` and `code` count strict choices. Tree and opening count first jobs on each edge. Code counts edges. Hits recover both separate optima. `tree_rate` and `opening_rate` average within each eligible family first, with −1 if none. `weak` counts families for which one common message would suffice, `weak_hits` counts those achieving every optimum. A positive `swap` favors the issued assignment over exchanging the messages. `over_common` uses the best common price for that edge. Edges repeat drawings.
