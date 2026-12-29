# Three bits of advance information

[Read the findings](../advance.md) or [repeat the comparison](../../ADVANCE_RUN.md). This directory preserves the first [predeclared experiment](../../ADVANCE.md). Its [plan](../../ADVANCE_PLAN.md) specifies that ordinary messages must be saved before any computation of the disconnected oracle or the held outcomes.

**New experiments.** The [offline workbench](../../WORKBENCH_RUN.md) embeds the [student](311.bin) and [fitting descriptors](geometry.bin). Edits and new trials run locally and leave the following tables unchanged.

## First messages

The [ordinary table](ordinary/normal.tsv) contains one integer per B and predictor. The first 1,152 rows are the comparison. The last 24 are uniform controls at 15 and 16. Column 9 is the shared descriptor for both published and refitted rows. Columns 11 and 12 are the full-band and footprint neighbors. Each remaining column is 100 × arm + seed. Only the integer goes to A.

The [wider price estimates](ordinary/wide.tsv) retain the integer numerator in each column and denominator n for both neighbors and the five cost regressions. [SHA-256 digests](ordinary/sha256.txt) cover both tables. [Separate digests](ordinary/deployment.txt) identify every deployed array archive and the selection table. The first run used [this forecasting code](https://github.com/antimeme-ai/CAM_CoProcessor/tree/2d699b741a01e431c5d8e8eb0917638bed5647b5/scripts/advance).

## Read the tuning results

[Selected fits](training/selected.tsv) use seeds 11, 23, 37, 53 and 71 in that order. The [arm numbers](../../../scripts/advance/network.py) are 1 Direct, 2 Price, 3 Joint, 4 Raw, 5 Full raw, 6 Fixed, 7 Shuffled, 8 Spread only, 9 Blank only, 10 Mixed only, 11 Admission only, 12 Reading withheld, 13 Histogram, 14 Histogram plus sites and 15 Longer Direct. Rate indices 0–2 give 0.0003, 0.001 and 0.003. Auxiliary indices 0–3 give zero, 0.03, 0.1 and 0.3. Ranking uses 1. Every arm transmits a single integer.

- The three tuning rounds preserve [45 direct and price fits](training/round1.tsv), [90 predictive fits](training/round2.tsv) and [35 controls](training/round3.tsv). The [selected scores](training/round4.tsv) are **tuning results**. The two columns for inference time refer to Python evaluation of all 384 tuning goals. [Preparation](training/preparation.tsv) steps 1–7 measure bank loading, the rule, footprints, fitting the table, bounds, simulated questions and saving. Times are seconds.
- The [iteration records](training/iterations.tsv) omit the constant sum of singleton declarations. Starts 1, 2 and 3 mean seven, independent eight and nested eight. [Initial and final prices](training/rows.tsv) use stage 0 then 1. [Assignments](training/assignments.tsv) keep the incumbent on ties. [Chosen start and fallback](training/decision.tsv) also give the RMS of centered training totals. [Bounds](training/bounds.tsv) restore the constant. Tables 1 through 8 give fitting mean, hindsight blind, best code from published rows, refitted rows, seven, independent eight, nested eight and privileged exact. These are attainable ceilings for those rows with access to the true B prices.
- [311.bin](311.bin) contains the Joint student for seed 11, the active price dictionary and an explicit fallback. The other learned parameters are reproducible from the [fitting revision](https://github.com/antimeme-ai/CAM_CoProcessor/tree/5eaf2f998942009a07265f232b81c3b62ea7ce82/scripts/advance). The first run used 18 CPU workers and [5,883 steps](training/budget.tsv) for Longer Direct. Each other fit used 2,400.

## Explicit geometry

The [ordinary forecast commit](https://github.com/antimeme-ai/CAM_CoProcessor/commit/2685853f615a4d9f80ec546e3e0a9b8ed6965449) preceded the explicit calculation. The second process derived connected components from positive upper bounds. It used the nearest footprint vector on 576 connected jobs. For 600 disconnected jobs it enumerated both task orders with fresh attainment on each component. The [hybrid messages](hybrid/hybrid.tsv) preserve the code, denominator and prices. The [support table](hybrid/support.tsv) records the calculation in ascending [mask order](../../../scripts/advance/data.py). A zero work row for a connected job is padding. The final six columns give first candidates, admitted firsts, second candidates before and after branch reuse, admitted seconds after reuse and groups with both successful and unsuccessful first hits. [Elapsed seconds](hybrid/seconds.tsv) measure topology, connected neighbors, disconnected outcomes and projection separately. The [digests](hybrid/sha256.txt) cover the numerical forecasts and support counts.

## Read the comparison

All policies used the [same scoring revision](https://github.com/antimeme-ai/CAM_CoProcessor/commit/06068787c8fb4d062aeff5e4849406bf5360840c). Each summary row is a complete experiment. Its unit of work is an ordered pair on eight bodies with two blanks per body. The primary total counts individual accepted pieces. A physical pass without a declaration adds nothing. Use the same body on A and B.

| Folder | A | B | Ordered pairs |
| --- | --- | --- | ---: |
| [1](comparison/1/summary.tsv) | All 576 | All 1,152 | 663,552 |
| [2](comparison/2/summary.tsv) | 96 ordinary at demand 3 | Same 1,152 | 110,592 |
| [3](comparison/3/summary.tsv) | Same 96 with witness ceiling 4 | Same 1,152 | 110,592 |
| [4](comparison/4/summary.tsv) | All 576 | 12 uniform at 15 | 6,912 |
| [5](comparison/5/summary.tsv) | All 576 | 12 uniform at 16 | 6,912 |

**Methods.** Each learned method is 100 × arm + seed. In [contrasts](comparison/1/contrasts.tsv) the last two digits are zero for an average over the five starts. The digits in all other tables refer to actual fits. Add 2000 to a price regression number to bypass the dictionary. No other student sends a wider message.

| ID | Choice before A |
| ---: | --- |
| 1 | Carry, maximize A alone |
| 2, 3 | Witness at four or five then a ring probe. Five is absent in population 3 |
| 4 | Mean fitting prices |
| 5 | Best blind policy for the evaluation mix, in hindsight |
| 6 | Full advance information, maximize accepted pieces then apply A's local secondary order |
| 7, 8 | Best single code per B in the fitted seven or eight slots, using the evaluation A mix and true outcomes |
| 9, 10 | Published seven-way rule with its original or refitted table |
| 11, 12 | Nearest full bands or nearest attained depths projected through fitting A |
| 13 | Hybrid, calculate disconnected prices and use the attained-depth neighbor elsewhere, then project |
| 14 | Project the true costs using fitting A |
| 15, 16, 17 | Same estimates as 11, 12 and 13, sending all costs directly |

- [Summary](comparison/1/summary.tsv) and [groups](comparison/1/groups.tsv) report totals. D counts accepted pieces, P surveys passing, W unfinished material, I paid interactions and O optional removal. `both` counts two successes on the same body. `known` counts singleton support after A. B effort sums a cold solve per actual trial. `reweighted` is accepted pieces per eight-body pair after inverse work-class weighting. The last six summary fields count strict wins and losses over 4 and 5, pairs tying 6 and declarations lost to 6. Reweighting and subgroups retain the original choices.
- [Parents](comparison/1/parents.tsv) preserve integer counts per group of four Bs. `tree` and `opening` count (A, edge) cases where the respective common decision incurs a loss. A hit achieves both exact optima. In the summary `edges` counts edges with at least one such case and `all` counts those recovered on every eligible A. Rates give each eligible parent equal weight. `assignment` averages assigned minus exchanged totals per endpoint. `same_tree` counts identical plan records. Joint profiles are new on both A and B against earlier, fitting and tuning. This use of “joint” applies to every method. Empty rates are −1. Populations 4 and 5 have no cap edges or sibling-parent comparisons.
- [First](comparison/1/first.tsv) and [second](comparison/1/second.tsv) identify new profiles. For B, `contrast` checks all observable price differences. `excluded` requires conflict with every old profile. `best`, `first` and `shared` fix respectively the best evaluation code, smallest best fitting code and best evaluation code among fitting ties. For methods 8, 11–14 and the projected students, `shift`, `retention` and `prediction` give signed contributions to regret relative to method 8. An unavailable decomposition has a negative shift. A negative **prediction** effect is legitimate.
- [Strict](comparison/1/strict.tsv) records deficits per sibling edge. [Code](comparison/1/code.tsv) instead compares the best *dictionary code* shared across both Bs to independent global codes. Its `over_common` uses the actual method minus this shared-code reference even for methods outside the table. [The conflict witnesses](comparison/1/clique.tsv) give a first job at which the two second jobs share no optimal A plan.
- In [contrasts](comparison/1/contrasts.tsv), `d_` means Joint minus the named method. `d11` through `d71` are paired differences, `omit` the means with each seed removed. `fraction` compares gains over method 5 to the gain of 8 over 5. Values can exceed one for a wider channel. `half` flags at least half the gain with positive headroom and no failed member. The [gates](comparison/1/gates.tsv) use 1 for pass, 0 for fail and −1 for unresolved. Criteria 1–4 test fit success, half gain, positive assignment and overall superiority. Criteria 5–9 require strict tree and opening improvement, jointly new improvement, four seeds and two families against each of Direct and Raw. [Overlap](comparison/1/overlap.tsv) counts wins against both simultaneously. The exact fractions, before display rounding, determine all comparisons.

**Costs.** In [bank times](comparison/banks.tsv) and [effort](comparison/effort.tsv), folds 0–6 mean earlier, fit, tune, comparison, lowered, uniform and development. Roles are 1 for A, 2 for B. `seconds` in an effort or summary table **counts admitted second requests**. In [elapsed times](comparison/seconds.tsv), wall and CPU columns measure seconds. Steps 1–3 cover forecasts, prior banks and new banks. Steps 11–15 prepare each population. Steps 21–25 score and write results.

## Replays and retrospective tables

The [native checks](replay/cases.tsv) list the selected examples. Rules 1–6 give the first pair, largest loss and signed extremes against blind and hybrid. Rules 7–10 give both ends of a recovery or miss on a strict tree or opening. Rule 0 denotes development with blind and hybrid fields unused. Repeated selections share [trials](replay/trials.tsv). The [first timings](replay/seconds.tsv) measure the checking process including waits in wall time. [Native timings](replay/native.tsv) give subprocess wall and child CPU time on a separate repeat with identical trials. Modes 1–3 mean message inference, A plans and live pairs.

[Bandwidth](bandwidth/sizes.tsv) adds population 6, all ordinary As on the 1,176 ordinary and uniform Bs together. For each population, [nodes](bandwidth/1/nodes.tsv) and [pair witnesses](bandwidth/1/witness.tsv) give a lower bound. Optimal sets use one bit per sorted complete partition. [Assignments](bandwidth/1/assignment.tsv) index [a new table](bandwidth/1/prices.tsv) with the denominator and twelve integer sums. The last two assignment columns instead give an earlier or fitting job whose literal prices would suffice. A column of −1 means no assignment from those individual old prices sufficed. These tables use outcomes and demonstrate what would be possible with complete knowledge of this finite population. They never enter forecasting.

## Diagnostics after scoring

[Profile outcomes](diagnostics/profiles.tsv) split every method by novelty on each piece. [Message use](diagnostics/messages.tsv) shows how often each code was sent, how many single-cap edges or parents changed code and the gaps to the best fitted assignment. `equal_gap` sums those gaps on parents where the best common code already attains the best separate total. `other_gap` uses the remaining parents. `above` and `below` count the parents strictly beating or losing to the [best common code](diagnostics/parents.tsv). The raw and [projected cost errors](diagnostics/costs.tsv) count exact B vectors and average the absolute and squared errors across all twelve entries. Topology 0 pools both types of job.

The [fitting spectra](diagnostics/diagnostics.tsv) have stage 0 for student embeddings, 1 for the initial proposal question and 2 for the mixed effect after a reading. Axes 1 and 2 are the predicted and target vectors. Group 0 covers the whole fitting set. Variance is the trace of the covariance matrix. Rank is the exponential of entropy of its normalized eigenvalues. `conditional` measures mean squared variation over readings at fixed question, `null` the probability of zero raw target and `null_error` the mean squared residual on that subset. Unavailable entries and eigenvalue padding are −1. Compare [penalties](diagnostics/penalties.tsv) within a method. Different targets have different scales.

[Study 24](../../../papers/frumentarii/24_bandwidth.md) explains the numerical limits. [Seven](limits/lower1.tsv) and [eight](limits/lower6.tsv) anchors test the cost of one fewer message in populations 1 and 6 respectively. Each column gives the regret incurred by grouping a profile with one anchor, including actual profile frequencies. Self-pairs and unused entries are −1. The group loss repeats on each forced member. Count it once per anchor. [Upper 1](limits/upper1.tsv) and [upper 6](limits/upper6.tsv) give attaining assignments at those budgets. In the [equal-price test](limits/sides.tsv), each row marks whether every true optimum has a defeating alternative on the specified side of one. The [attained loss](limits/symmetry.tsv) uses an equal mixture of the prices of 2004 and 2321 plus the price of 2001 as a second row.
