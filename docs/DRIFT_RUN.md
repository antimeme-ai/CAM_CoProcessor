# Replaying a decision to check the tool

[Physical question](DRIFT.md) · [Study 37](../papers/frumentarii/37_witness_age.md) · [Methods and prices](DRIFT_PLAN.md)

Can a machine decide whether to reuse an old laser measurement? A new touch-probe scan might be worth seeing before it chooses. We charge for opening the numerical result, including on failure. All the archived scans happened. The experiment keeps their motion and timing fixed.

[Read the result](results/drift.md) or [inspect the published tables](results/drift/README.md).

## Inputs and software

Start at the repository root. The programs use two ZIPs of [Sanders, Bodenbenner, Wolfschläger and Schmitt, v1, 2025](https://zenodo.org/records/15045981), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See [records 2307 and 2312](../papers/manifests/02_geometry.tsv) for the exact versions. The commands below fetch 3,731,098,104 bytes when missing. They inspect individual Parquet members in place. A later replay works offline. Allow for reading the entire ZIPs to verify them on each opening.

The reference run uses CPython 3.12.15, NumPy 2.5.5 and PyArrow 27.0.0 on Linux. Use one numerical thread throughout. The calculation uses binary64 and strict decisions. Different numerical libraries can disagree close to a tie.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.5.5 pyarrow==27.0.0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m scripts.corpus fetch 2307 2312
CAM_DRIFT=1 python -m unittest discover -s tests -p 'test_drift_*.py'
```

The tests use generated records, the original directory listings and the earlier pilot. Omitting `CAM_DRIFT` skips the two archive checks. To fit and issue development choices without any July or August numerical record use the first command below. The second repeats the entire calculation and adds decisions for the two later months.

```sh
python -m scripts.drift.issue earlier outputs/drift/earlier
python -m scripts.drift.issue issue outputs/drift/issue
```

Both write below the chosen local directory. Keep the `private` subdirectory out of Git. The [archive adapter](../scripts/drift/source.py) permits one timestamp and no further data at a second development or test visit during issuance. The policy sees no future calendar. The deliberate mismatch in method 20 is computed afterwards using the purchases and plate readings alone.

## Issuance tables

The public decision table and summaries are adaptations of the two measurement archives above. Changes include pairing, assumed release times, registration checks, fitting, charging, decisions and aggregation. Those data tables are shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). A dash indicates a missing statistic. Months are six-digit calendar labels. Numeric settings and methods are defined in the [plan](DRIFT_PLAN.md).

- `choices.tsv` holds one row for each setting, pair and price. Read `quarters` as four times the fresh reading fee. `first_offered` determines the extra possible first charge for methods 7–20. `forced` means verification is compulsory. `eligible` precedes the attempt and `success` gives its numerical validity for the always-buy comparator. Only the buyers see this validity. For method k, inspect bit k of `paid` and `verify`, counting from the right starting at zero. In Python use `(word >> k) & 1`. The remaining masks describe possible carries and verifications for an input perturbation on 9–14. For other methods these encode the nominal choice alone. `uncertain` flags a conservative pair of possibilities. `donor_run` is zero if no rotation applies. `alternate` gives the decision for 20 on removing that donor run, or −1 if inapplicable.
- `calendar.tsv` counts all visits including unpaired tails. `pending` includes every announced scan withheld by the release check. `future` counts the subset selected before the first actual sample. `stale` is released but over-age. The final eight columns count pairs. `repeated` requires both scans offered. `out_of_sequence` requires two distinct offers and a delivered tracker prefix, but excludes simultaneous or reversed ordering from possible purchases.
- `ages.tsv` covers every released scan at a trigger including stale scans. Fields 0–2 are the ages of plate rows 0, 20 and 24. Field 3 is scan duration. All are in seconds.
- `quality.tsv` gives counts by terminal status of each reader on pairs. Readers 0–3 are the tracker anchor, first plate, purchased plate of the always-buy comparator and fitting target. `withheld` includes a result never requested. The last columns describe plate registration among computed fits. `unstable` counts valid cases whose acceptance under the perturbation cannot be guaranteed by the stated bound.
- `fit.tsv` gives sample and run sizes for the predictors, selector and matched fits. `changes` counts held training pairs on which F and M made different verification choices. Positive, zero and negative count the signs of gross benefits on eligible pairs with a defined target. The last two flags say whether each slope could be estimated. The held predictions supply targets for the selector. They do not measure its performance.

The optional local arrays use NumPy's ordinary numerical format. `notices.npy` gives setting, visit, selected scan, future flag, three ages (−1 for withheld) and duration in nanoseconds. `exposures.npy` gives setting, pair, the four reader statuses in the same order as the public summary, their four residuals, the two plate RMS values, ranks and margins and the purchased change. `forecasts.npy` gives magnitude and signed forecasts in decision row order for methods 0–20 followed by the alternate donor. Missing numerical values use NaN. The scoring program must regenerate its decisions independently of these arrays.

## Score the public choices

```sh
cmp outputs/drift/issue/choices.tsv docs/results/drift/choices.tsv
python -m scripts.drift.score outputs/drift/score
```

The scorer repeats issuance itself. It compares all the bytes of the resulting decision table with the [public choices](results/drift/choices.tsv) before requesting the later tracker samples. Altering the publication or getting a different decision stops the run. There is no need to run issuance separately to score. See [the record of the first publication](https://github.com/antimeme-ai/CAM_CoProcessor/commit/62cdc5e).

Each panel is a comparison on one population at one price and setting. Use the same numerical panel identity across the tables. The publication displays effects to 12 significant digits. Comparator membership, signs and the verdict use exact sums with rational weights on the computed binary64 changes. Use the masks and signs in preference to comparing rounded columns.

### Populations

`panels.tsv` gives the comparison keys, denominators and interpretation.

- `upper` 0 scores the lower tracker change. 1 uses the later, upper outcome for the same decisions. `window` is a single month, 0 for July and August together, or 1 for May and June together. `omit` removes one test run when nonzero. `equal` 0 gives equal weight per pair. 1 averages within each nonempty run, then across runs. Recompute the weights for each applicable population.
- `scheduled` counts intended pairs, `n` the common scored pairs and `runs` their runs. `eligible` counts purchase opportunities among those pairs. `defined` counts pairs for which the signed change exists. `oracle` averages min(c, |y|) on that subset. `known` counts defined changes with the additional projected scale available.
- `free`, `plain` and `constants` are method bit masks of all minimizers among the 12 free alternatives, the seven using neither numerical plate result, and the two constant actions. A zero mask means no comparison is available.
- `effective_runs`, `purchase_runs` and `change_runs` give concentration in run units for common work, purchases by 14 and changes of verification by 14 versus 8. For each, sum the original comparison weights per run on the contributing pairs. Square the total and divide by the sum of squared run weights. These are concentration descriptions.
- `rate` is the weighted purchase probability for 14. `best_free` is the best free control's cost less 14's. Divide it by `rate` to get `additional`, the extra charge affordable for that same purchase set. `neither` compares 14 including first plate fees with the cheapest plain method. **Positive margins favor 14.**
- Relative to 8, `benefit` is the gross saving and `paid` the fresh bill, averaged over all comparable work. Relative to 12, `avoided` is the fee saved and `forgone` the gross saving sacrificed. The net advantages are the respective differences.
- `best_selector`, `best_perfect` and `best_valid` are retrospective savings over 8. In turn, select perfectly between M and F, replace F by a perfect indication on every eligible pair, or give this perfect indication only on a successful reading. All charge for each chosen reading. `value_selector`, `value_perfect` and `value_valid` are the corresponding savings over the best free comparator. None is an available policy.

### Costs and comparisons

`methods.tsv` has one row per method and panel.

- On the entire scheduled population, `attempts` and `checks` count new plate purchases and tracker verifications. `failed` counts invalid purchases and `first` counts chargeable anchor plates. `unscored` counts pairs with no individual score. `lost_checks` and `lost_reads` count their verifications and purchases. The verification bill there is c times `lost_checks`. `lost_fees` and `lost_first` sum their new and first plate charges. `individual_n` and `individual` describe the remaining count and individual mean. A valid verification with no valid anchor can have a cost without a change.
- All comparisons use common scores. On the lower outcome, a missing anchor forces verification. On the upper outcome require a defined change even if the individual verification could be scored. `purchases`, `verified`, `flexible` and `uncertain` count purchases, verifications, actions that could change under the input perturbation and the unresolved subset. `gross` averages the verification or carry loss, `spend` the new reading fees and `mean` their sum. `every_fee` also charges for the first plate. `low` and `high` give individual cost extremes under the plate perturbation.
- `missed` counts carried changes larger than c and `avoidable` counts checks with a change at most c. `regret` averages excess over the oracle including new fees. All three require defined changes. `forecasts` counts available numerical estimates on defined changes. `signed` and `risk` give the respective mean absolute errors of predicted change and carrying loss there. `matched` and its two errors compare methods 9–11 only where both slopes exist and the new purchase succeeded.

`versus.tsv` compares method 14 with each rival. All amounts subtract the cost of 14 from that rival's cost.

- `to_verify` and `to_carry` count changes of action toward checking and carrying. `helpful`, `hurtful` and `neutral` count better, worse and equal action losses for 14. `gain`, `harm` and `tie` repeat this after new fees. `by_verify` and `by_carry` are the gross savings from each direction of change per common scored pair. Adding `fee` gives `mean`, with `sign` before rounding. `every_fee` includes first charges too.
- `missing_changes` counts disagreements without an illustrative target scale. `covered` is the nominal advantage on the subset with scales. `hidden_low` and `hidden_high` bound it after target perturbation. Separately, `input_low` and `input_high` bound the margin on all common work for the free alternatives and method 12, moving shared choices together. Interpret these conditional tests with the [assumptions on covariance, registration and inputs](DRIFT_PLAN.md#5--score-after-issuance).

`runs.tsv` reports **sums** and counts on the primary setting and price for each test run. Its mismatch choices keep the donors in the full-month policy. The omission panels in `panels.tsv` instead exclude that run throughout the comparison and recompute the rotation. `checks.tsv` lists all 558 required strict comparisons. Each pass requires a positive exact margin on a nonempty population. The overall conclusion requires every pass.

`tracker.tsv` counts tracker reader statuses at the two visits by month and elevation. `lag.tsv` measures the later upper sample's delay in seconds on complete ordered prefixes. Visit 0 is the anchor, visit 1 the target. Endpoint 0 is row 30 relative to 5 and endpoint 1 row 35 relative to 10. `scale.tsv` gives counts and ranges in ppm under the illustrative covariance assumptions.
