# Signed changes of simulated stock

**What does one scalar of state buy?** For a supplied operation and tool, compare a typical signed change in volume with a typical fraction of the blank or of the current stock. The [reader](../../scripts/machineplan.py) takes the exact preceding simulated mesh as given. The comparison asks how accurately the model can describe the effect of this particular archived action.

## Why compute the label again?

[MachinePlan-10K v1.0, record 1201](../../papers/manifests/01_learned_cam.tsv) by Dharmarajan, Arvanitis and Ameta supplies an unsigned removal field. In part 2879, zero-based sequence 2, the reported 471.5115 mm³ corresponds to **−471.511471 mm³** of signed removal. The mesh grew. The [source study](../../papers/frumentarii/01_learned_cam.md#machineplan-10k-from-actual-bytes) documents these simulated, selected sequences and their upstream screening.

For each binary STL, widen the little-endian vertices to binary64 and sum the signed tetrahedral volumes. This assumes a closed, consistently oriented mesh. Start with the blank and subtract each successor volume from its immediate predecessor. Keep the unrounded difference in both fitting and evaluation. Flag a change below −0.00001 mm³ as inverted and a vertex more than 0.01 mm outside the blank's axis-aligned bounds as outside. These thresholds describe the audit. The data supply no physical uncertainty estimate. A positive aggregate cannot establish local containment.

| Split | Groups | Parts | Steps | Inverted | Outside | Either |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Training | 2,581 | 8,231 | 74,387 | 1,533 | 6,592 | 8,013 |
| Validation | 319 | 901 | 8,469 | 149 | 899 | 1,034 |
| Test | 298 | 868 | 8,846 | 163 | 771 | 917 |
| All | 3,198 | 10,000 | 91,702 | 1,845 | 8,262 | 9,964 |

The largest difference between the supplied removal field and the magnitude of the signed label was 0.0000500041 mm³. Of the 1,845 inversions, 1,771 occurred in spot drilling. Agreement on magnitude can conceal a physically important sign.

## Results

The [grouped split](../../papers/frumentarii/01_learned_cam.md#a-grouped-baseline-that-can-be-reproduced-without-cam-software) keeps whole parts and all permutations of the same seven subtype counts together. The complete sequence defines the split only. The numeric inputs are operation type, first template subtype, tool identity, blank volume and prior volume. Each row contributes equally to fitting. The last three models group by subtype and tool. For each scaled model, divide every signed training change by the indicated volume before computing the median, then multiply by the corresponding available volume at prediction. Unseen pairs use the training subtype median in the same units on one validation and five test steps. All flagged rows remain.

Volume errors are in mm³. The percentage averages absolute errors divided by the corresponding blank volume. Part MAE gives equal weight to the mean error of each of the 868 test parts. All columns after validation use the test set.

| Predictor | Validation MAE | Test MAE | Median absolute error | Mean error / blank | Part MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| No change | 62,329.24 | 56,490.22 | 7,665.36 | 0.49633% | 68,905.24 |
| Global median | 59,923.89 | 54,419.88 | 7,552.52 | 0.47611% | 66,175.29 |
| Operation type | 39,794.42 | 36,607.96 | 6,272.38 | 0.34070% | 44,194.40 |
| Subtype | 39,256.13 | 36,025.48 | 5,862.03 | 0.33488% | 43,622.94 |
| Subtype and tool | 32,158.78 | 29,912.30 | 2,770.04 | 0.28248% | 37,061.41 |
| Scaled by blank | 29,357.29 | 27,926.93 | 3,601.27 | 0.24923% | 34,033.15 |
| Scaled by current stock | 29,352.32 | 27,819.24 | 3,602.55 | 0.24812% | 33,927.52 |

**Blank size accounts for most of the average improvement.** Scaling by the blank reduced test MAE by 1,985.37 mm³ (descriptive 95% interval 910.80 to 3,073.77). Replacing blank volume with exact prior volume improved it by a further 107.69 mm³ (40.12 to 181.97). The latter gain was just 4.97 mm³ in validation. Both scaled models raised the median absolute error by over 800 mm³.

### Where does the average come from?

This descriptive breakdown was added after examining aggregate errors in the research records. It did not change any fit or comparison. The table gives test MAE for the final three predictors.

| Subtype | Steps | Unscaled | Blank | Current stock |
| --- | ---: | ---: | ---: | ---: |
| Area mill | 1,676 | 17,501.57 | 16,904.78 | 16,904.70 |
| Floor wall | 1,804 | 122,409.09 | 110,486.07 | 109,901.75 |
| Spot drilling | 1,417 | 408.55 | 408.35 | 408.39 |
| Drilling | 3,082 | 3,904.78 | 5,216.11 | 5,253.97 |
| Deep-hole drilling | 523 | 574.89 | 1,603.37 | 1,631.13 |
| Hole milling | 287 | 5,309.36 | 6,588.28 | 6,484.49 |
| Boring and reaming | 57 | 134.66 | 144.96 | 147.44 |

The 1,804 floor-wall steps account for more than the entire net improvement of the current-stock model over the unscaled one. Errors rose on several smaller operations, particularly drilling. The experiment changes both how medians are fitted and how each prediction is scaled. It cannot establish the value of purchasing an observation. Neither volume identifies the location of remaining stock or tells the tool which action to try.

## Reproduce

Run the [synthetic tests](../../tests/test_machineplan.py) without any deposit. Restore 1201 separately with `python3 -m scripts.corpus fetch 1201` if needed. The CLI verifies size and SHA-256, reads selected ZIP64 members in numeric part order and prints the tables. No extraction or network access occurs during the experiment.

```sh
python3 -m unittest -v tests.test_machineplan
python3 -m scripts.machineplan
```

For each paired reduction, hold the training fits fixed. Draw 298 whole test groups with replacement 10,000 times in first-appearance order with NumPy `default_rng(20261229)`. Divide the sum of paired error differences by the number of rows in each draw. Report its 2.5th and 97.5th percentiles. The source audit had already examined these partitions. These intervals describe variation across resampled archived groups. The corpus supplies one accepted sequence per part and no measured physical responses.
