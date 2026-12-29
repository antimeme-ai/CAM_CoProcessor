# Plan review 02 · Physical transfer

The revised [design §4](../DESIGN_SPEC.md#4-can-one-observation-calibrate-a-new-body) resolves the main [calibration objections](01_design_physics.md). The [plan §§1 and 5](../IMPLEMENTATION.md#5-measure-the-effect-of-a-calibration) is workable. Two details affect the decision comparison.

1. **Use a unique setup key.** Both experiments have setup 1. Break a closest-source tie by the numeric pair (experiment, setup). Keep this ordering inside the evaluator. In the 01 setup 2 holdout, deliberately tie the two source predictions at calibration while giving their lines different slopes. Reversing input order must leave the selected curve unchanged.
2. **Specify the censored sensitivity.** For 01 → 02 remove pass 1 from the eligible calibration choices, retain both source fits and all four queries, and recompute the uniform mean over five observations. Keep the primary six-choice result. Knowing that a recording ends during engagement is retrospective information. This filter belongs in the evaluator. Removing an 02 row from source fitting in reverse folds would answer a different question.

## Practical checks

The six [originals](../../papers/manifests/03_physics.tsv) total 7,898,779,370 bytes. All needed members use ordinary ZIP deflate. Verify each archive once per invocation and derive all three thresholds from the same pass statistics. No external extractor is needed. On 3037 the folder speed is negative and the workbook gives a positive magnitude. Validate the sign separately from the feed direction. Check worksheets by cell address and pass. Hash the numerical force triples before baseline correction so a changed header or numeric formatting cannot disguise a duplicate.

Two small oracles make the proposed tests more discriminating.

- For one fixed released calibration, change every withheld query label and every unreleased target response. Source ranking, predictions and the distribution over chosen passes must remain identical. Only scoring and the separately privileged fit may change. In the principal fold, persistence should give approximately 38.38 N mean regret at the central threshold.
- At one Fourier bin take hammer coefficients (1, 2) and accelerations (i, 6i). H1 is 13i/5 and squared coherence is 169/185. This catches reversed conjugation and averaging separate transfer ratios. On 3040 and 3042 split each signed direction by run number 1–25 and 26–50. Select the peak by acceleration per force before converting to displacement. [Study 03](../../papers/frumentarii/03_physics.md#a-second-observation-that-actually-distinguishes-the-bodies) lists all twelve expected peak frequencies.
