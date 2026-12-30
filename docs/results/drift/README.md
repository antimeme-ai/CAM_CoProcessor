# Issued measurement choices

[Question](../../DRIFT.md) · [Plan](../../DRIFT_PLAN.md) · [Column guide and reproduction](../../DRIFT_RUN.md)

The following five tables were computed from the [published implementation](https://github.com/antimeme-ai/CAM_CoProcessor/commit/567a229) before opening the second tracker measurements in July or August. Refit for every timing setting. Use the first timestamp only at the second tracker visit. Only the retrospective mismatch borrows another pair's paid indication.

| Table | Contents |
| --- | --- |
| [Choices](choices.tsv) | Purchase, verification, sensitivity and alternate donor bits for 21 methods, 140 pairs, nine timing settings and nine fee pairs |
| [Calendar](calendar.tsv) | Timing, sequence and eligibility counts including unpaired triggers |
| [Ages](ages.tsv) | Released scan duration and age ranges |
| [Quality](quality.tsv) | Registration margin, residual checks and reasons for missing values after acquisition |
| [Fitting](fit.tsv) | Earlier pairs and runs used, including disagreements and the signs of training benefits |

At the primary price, method 14 bought **53 of 65** eligible readings in July and **13 of 55** in August. Compared to method 8 these purchases changed eight decisions in July and one in August, all toward verification. The largest scheduled test run is 73, with 38 August pairs. Twenty July runs and five August runs contain a decision. A further 12 runs have one visit each.

One August anchor plate failed registration. Another pair incurred a charge but produced no valid new indication for the always-buy method. The selective rule declined that purchase. All valid plate registrations cleared the stated perturbation check. No assumption about the later tracker changes enters these counts.

These tables adapt [Sanders, Bodenbenner, Wolfschläger and Schmitt, v1, 2025](https://zenodo.org/records/15045981). Pairing, release assumptions, registration checks, fitted forecasts, simulated choices and summaries are changes. Data tables are licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The original archives, source coordinates, individual instrument readings and fitted parameters stay outside this repository. A run can contain just one pair or one switch. Some individual changes in ppm can be inferred from aggregate costs.

## Scoring tables

[Result and interpretation](../drift.md) · [Column definitions](../../DRIFT_RUN.md#score-the-public-choices) · [Scoring implementation at first use](https://github.com/antimeme-ai/CAM_CoProcessor/commit/c13921a)

The eight additional tables below were produced **after** publication of the five above. They add the later tracker observations in the form of evaluation, sensitivity and timing summaries. The same attribution and CC BY-SA 4.0 terms apply. No individual coordinate or fitted parameter is distributed.

| Table | Contents |
| --- | --- |
| [Panels](panels.tsv) | Comparison population, fee, timing, omissions, best free controls and hypothetical limits |
| [Methods](methods.tsv) | Actions, charges, errors and regret on each panel |
| [Versus](versus.tsv) | Paired margins of 14 against each rival, action changes and perturbation ranges |
| [Runs](runs.tsv) | Sums within each test run at primary prices |
| [Checks](checks.tsv) | All required comparisons and their signs |
| [Tracker](tracker.tsv) | Counts of available and missing outcomes at both heights |
| [Scale](scale.tsv) | Ranges of projected scales of the changes |
| [Lag](lag.tsv) | Delay between the two elevations |

For the primary comparison start at panel **123** in the first three tables. Method 14 spends 3.062979 per pair. Rival 8 spends 3.118022. Positive margins favor 14. Panel 124 gives each nonempty run equal weight. Panels 119–120 and 121–122 separate July and August. Panels 169–170 exclude the longest run. Panel 185 prices the same decisions at a different height and time.
