# Replaying a decision to check the tool

[Physical question](DRIFT.md) · [Study 37](../papers/frumentarii/37_witness_age.md) · [Methods and prices](DRIFT_PLAN.md)

Can a machine decide whether to reuse an old laser measurement? A new touch-probe scan might be worth seeing before it chooses. We charge for opening the numerical result, including on failure. All the archived scans happened. The experiment keeps their motion and timing fixed.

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
