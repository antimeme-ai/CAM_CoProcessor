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

## What a bad imagined mark does

For each of [new relations](diagnostics/1) and [new shapes](diagnostics/2), the diagnostic repeats the small search after interventions on what it thinks the marks will be. In all cases the earned result is read from the same J for the price sent. No intervention can change the physical fate of the pieces when the price stays fixed.

| Mode | First mark T and subsequent marks U |
| --- | --- |
| 0 | Issued forecast |
| 1 | Encode measured T and U separately and decode them. Adaptive uses its updated decoders |
| 2 | Measured T and learned continuation from that T |
| 3, 4 | Predicted T with a calculated continuation. In 3 refuse queries outside the table. In 4 fill only those queries by translation |
| 5 | Decode the first prediction and supply this to the second model as a teacher would |
| 6 | Hold the first prediction fixed. Supply the next slot's incoming memory at the same request to the second model, wrapping the seventh to the first |
| 7 | As 6, rotating among requests with identical measured T at the same slot instead. The last request uses the first |
| 8 | Replace only the unfamiliar six-bit U entries by calculated ones |
| 9, 10 | Starting at method 11, erase the endpoint or old minimum only at the unfamiliar six-bit entries |

- [First](diagnostics/1/first.tsv) counts erroneous 17-field records and selected errors. `endpoint` and `minimum` cover seven locations each. `reply` and `own_floor` test the current slot. `inconsistent` compares the entire tuple with multiplying its binary row by its predicted reply. [Last](diagnostics/1/last.tsv) counts erroneous four-field records, their individual fields and internal contradictions evaluated against **the proposed T**. Absent records have a separate count. Subtract them from n before dividing. A receding marker gets shallower after the new cut, a shallow floor falls below the old minimum, an excessive one exceeds both the request and old minimum, and `below` means the reply is below the new floor. The consistency checks use the geometric update with that predicted floor. Errors overlap.
- **Access for First and Last**. At 0 use every distinct matrix once with each member and all 112 cuts or 112² ordered pairs. At 1 count each drawing with each member alone and all permitted histories. At 2 further require no prior mandatory finish for Last and no immediate mandatory finish for First. At 3 and 4 repeat 1 and 2 over **all** starting supports containing each member and apply permissions to every surviving member. These counts retain repeated drawings. A single cut or pair can occur many times outside the winning plans.
- **Slices for Last**. 0 all, 1 unseen ordered row pairs including radius and slots, 2 the subset with two familiar rows, 3 unseen local six-bit patterns. Slices 4–6 complement 1–3 respectively. Slice 7 considers the pattern with radius and both slots. Slices 14, 50 and 51 split 3 by pattern. Average the three error rates for an equal-pattern score on the first panel. All three are absent on the second.
- **Access for [Permission](diagnostics/1/permission.tsv) differs**. The first and second steps are separate. At 0 use all actions across drawings, supports and members. At 1 count each member alone on admitted histories. At 2 count all permitted member occurrences across supports. At 3 also require no earlier compulsory stop. At 4 require all earlier permissions and no compulsory stop, but ask about **every** proposed action, including those correctly refused. This last population reveals false admissions that would be invisible in 2 or 3. Individual and group errors use separate denominators. [Survivor changes](../../../journal/0112_marks_consequences.md) compare whole sets on the same member's histories. A changed reading need not change its group.
- [Changes](diagnostics/1/changes.tsv) compares mode 0 with method 11. Other modes compare with their own mode 0. `counts`, `vectors`, `openings`, `later` and `switched` count changed support entries, whole drawing vectors, support openings, support continuations at fixed opening and prices. `later` compares member assignments. `reply_plans` instead checks the map from readings to actions, with removed branches, added branches and changed actions on retained branches. `wrong`, `incorrect_vectors`, `over`, `under`, `off_price`, `fit_loss` and the columns naming calibration always compare with 11. `gain` and `loss` compare actual earnings to the stated starting mode. [Decisions](diagnostics/1/decisions.npz) contains four numerical arrays in order. Read with NumPy and pickle disabled. The arrays give drawing IDs, method and mode pairs, their price by drawing and the 21 support counts per entry.
- [Prior](diagnostics/1/prior.tsv) breaks the comparisons to 11 down by starting support. `predicted` and `optimal` sum maxima. `replayed` gives what the *proposed small tree* would declare with the correct marks and permissions, following the actual readings, stopping when required and crediting no continuation on missing or illegal branches. See the [replay units](../../../journal/0108_marks_virtual.md#what-replay-measures). This stress check is distinct from the true B policy, which gets the full menu. [Partial](diagnostics/1/partial.tsv) compares 3 with 4. A missing entry can affect a search without changing its winner.
- [Swaps](diagnostics/1/swaps.tsv) counts reassigned first records under 6 and 7. Class 0 is all, 1 different true T, 2 equal zero, 3 equal positive, 4 identical decoded first records and 5 different decoded first records. Each eligible record gets 112 terminal questions. `reachable` weights those questions by the recipient's access 4 from Last. [Donors](diagnostics/1/donors.tsv) splits classes 1–3 as kinds 0–2. `live` selects unweighted (0) or recipient-reachable (1) questions. It imposes no extra permission test on the donor. `different` marks unequal true terminal answers. Predictions before and after the exchange are each marked 0 for matching the recipient, 1 for matching just the donor, 2 for neither. With different targets, a 0 to 1 transition answers both correctly for the memory supplied. Count changed predictions even inside a 2 to 2 cell.
- [Fractions](diagnostics/1/fractions.tsv) compares all methods issuing counts with small (1) and full (2) maxima. Divide `over` and `under` by `scale`, including scale 1,024 on Direct. `negative` counts supports whose forecast exceeds the sum of singleton forecasts and `rows` counts affected drawings.
