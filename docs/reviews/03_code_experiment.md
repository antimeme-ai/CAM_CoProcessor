# Code review 03 · Can a shortened trial earn a recommendation?

Reviewed [the experiment](../../scripts/pockets/experiment.py), [metrics](../../scripts/pockets/metrics.py), [tables](../../scripts/pockets/report.py) and [command](../../scripts/pockets/__main__.py) against [design §3](../DESIGN_SPEC.md#3-jepa-as-a-candidate-for-directing-attention) and [plan §4](../IMPLEMENTATION.md#4-train-and-compare-attention-rules). I used generated catalogues and controlled curves only. Both findings below are resolved in the reviewed experiment and metrics revisions, SHA-256 prefixes `8ad4687ea6a7` and `25853e7286e5`.

## 1. The screen could promote a different experiment

In the first version the result retained the held-out keys and seeds, dropping the training catalogue and update count. I ran a one-batch synthetic trial with only two training catalogues and six artificial test catalogues carrying the expected identifiers. Substituting controlled miss curves that favored joint in every contrast made `passed()` true. Removing a shuffled-control run also left it true. These were tests of eligibility with constructed effects.

The revision requires all twelve training keys and sizes, all six held-out keys and sizes, the complete seed list, 600 batches and the full exposure. It checks every trajectory and learned diagnostic. Starting with an eligible synthetic positive result, I removed each of 672 outcomes and 40 diagnostic records individually, then repeated with a failed record in each position. Every case blocked promotion. A shortened training recipe and an incomplete training set also failed separately.

## 2. Conversion to physical units could hide a changed decision

At a training RMS of 1.5, the two distinct binary64 scores 0.1 and its next larger representable value both convert to 0.15000000000000002 µm. Swapping them changed the actual highest-scoring candidate. The original sensitivity diagnostic ranked converted values and reported no change to scores, ranking or choice. The correction ranks original outputs with stable numeric ties. It converts centered scores and differences for the physical summaries. The regression case now detects all three changes.

## Other checks

- I compared 2,000 synthetic matrices against sums of integer paired differences, including single-row conventional references. The sign, specimen majority, separate stratum means, seed means and leave-one-out decisions agreed. In a separate check, I gave one competitor effects of (10, 10, 10, 1, 1, −3) µm. Five wins and a positive pooled mean coexist with a losing stratum. Applying that case to each of the ten discovery and two shared-opening controls in turn blocked an otherwise positive recommendation every time.
- For 300 sets of equal-size synthetic catalogues, direct covariance eigenvalues reproduced the pooled and within-catalogue traces, their ratio and both entropy ranks. The prescribed splits have equal test-pool sizes within a comparison. The pooled centered-row implementation weights a longer pool more heavily if used on unequal sizes.
- The paired screen uses differences computed in binary64, with a reporting threshold of 10⁻⁶ µm. A value stored as 20.000001 minus 20 is slightly larger than that threshold. Use the full calculation to interpret a boundary case. The printed eight-decimal table can hide the difference.
- A simulated diagnostic failure in a reduced exposure blocked the CLI recommendation and returned a failure status. A complete synthetic positive control supported follow-up. All 14 [metric](../../tests/test_pocket_metrics.py), [experiment](../../tests/test_pocket_experiment.py) and [reporting](../../tests/test_pocket_report.py) tests passed. These checks address the decision procedure only.
