# Does one observation improve a transferred force estimate?

**The answer depends on where the correction is applied.** The same load reading improved all three choices on the held-out machine when the correction stayed at the observed speed. Carrying that correction to both speeds made the average choice worse. Neither result establishes a law of machine transfer.

## What was observed

Gregory W. Vogl (2023), NIST [Cutting Force Monitoring Experiment 01](https://doi.org/10.18434/mds2-3023) and [Experiment 02](https://doi.org/10.18434/mds2-3121), accessed 2026-12-29. NIST supplied the original measurements. This project derived the labels, exclusions, estimates and decision scores on 2026-12-29. See the [NIST use terms](https://www.nist.gov/open/license), [ledger](../../papers/manifests/03_physics.tsv) and [study 03](../../papers/frumentarii/03_physics.md) for sources, units and limitations.

Of 55 force records, 30 match across three setups. The import checked all 55 pass identities, calculated labels for 30 distinct numerical records and confirmed identical force triples for experiment 02 passes 11 and 12 despite conflicting feeds. Both were excluded. The other 23 have no three-way match. Neither windows nor alternative calibration choices constitute repeated physical measurements.

At 50 kHz the retrospective label subtracts the initial half-second mean per channel, finds sustained variation in 120 ms bins, trims both edges and takes the median resultant RMS. It needs the complete trace. The observer receives one scalar and a nominal condition. It has no access to the trace or the identity of the target setup.

## The principal transfer

Use both directions on 01 as sources and the single direction on 02 as target. At each speed fit one affine response per source to nominal feed per tooth on the available calibration conditions. Average the two predictions. Hold out passes 2, 4, 8 and 10 everywhere. Pass 10 extrapolates from only two feed levels. Each comparison minimizes distance to three illustrative load targets of 150, 200 and 250 N. Regret is the extra absolute miss compared with the best recorded option. Zero regret means only that the best recorded option was chosen.

At the central activity threshold of 0.50, the sources disagree most at pass 7. Their mean predicts 112.76 N. The released label is 146.08 N. The +33.32 N correction helps predict the two higher-speed queries, where mean absolute error falls from 18.01 to 15.31 N. Applying it to both lower-speed queries pushes their error from 2.11 to 34.07 N.

| What changes after pass 7 | Choices for 150, 200, 250 N | MAE, N | Mean regret, N |
| --- | --- | ---: | ---: |
| No reading | 8, 2, 10 | 10.06 | 14.14 |
| Add residual at both speeds | 8, 8, 2 | 24.69 | 26.04 |
| Add residual at observed speed | 2, 8, 4 | 8.71 | 0.00 |
| Multiply by gain at both speeds | 8, 8, 2 | 55.59 | 26.04 |
| Multiply by gain at observed speed | 2, 8, 4 | 23.69 | 0.00 |
| Use closest source at both speeds | 8, 2, 10 | 13.43 | 14.14 |
| Use closest source at observed speed | 8, 2, 10 | 11.80 | 14.14 |
| Keep last reading | Four-way tie for every goal | 79.90 | 38.38 |

**The reading matters to the choice.** As a sensitivity check, substituting 120 N at the same condition would move the predicted pass 8 load to 170.69 N, below pass 2 at 171.81 N. The observed-speed additive rule would choose 8, 2, 4. With the actual reading, it chooses 2, 8, 4. The resulting misses are still 23.18, 9.07 and 16.45 N. The observed-speed gain makes the same choices despite much worse predictions. Persistence gives exactly the expected regret of a uniform random choice.

**The improvement is conditional.** Pass 5 has the closest source agreement. With that reading the observed-speed additive rule leaves mean regret at 14.14 N. Uniformly averaging over all six possible readings gives 10.19 N MAE and 7.07 N regret. Excluding pass 1 because engagement reached the end of capture gives 10.21 and 5.66 N over five readings. The source fits stay fixed. A separate six-reading diagnostic fitted within 02 achieves 1.83 N MAE. It spends six times the observation budget.

The other directions give a useful check. Holding out setup 1 on 01, the frozen estimate already gets zero regret. The largest-disagreement observation raises it to 0.04 N under the observed-speed additive rule. With setup 2 held out, that rule and the frozen model both score 16.97 N. These folds each share one machine between training and evaluation. On the principal transfer the direction of the global versus local result survives both alternative activity thresholds, 0.35 and 0.65. The largest label change across matched passes relative to 0.50 is 0.453 N. That sensitivity covers only the segmentation choice.

Keep the ability to restrict the scope of an update. These records give little reason to assume that the strongest source disagreement identifies the best next observation on another setup.

## Independent observation of dynamics

Pass 3 gives similar loads on 01 setup 1 and 02, 228.81 and 226.14 N. A separate stationary hammer measurement distinguishes the assemblies. At each frequency the H1 estimate divides the summed force–acceleration cross spectrum by summed force power. The table shows the largest acceleration per force in the 100–2,000 Hz band and the displacement per force at that same frequency. Each direction includes 50 one-second impacts.

| Experiment and axis | Peak, Hz | Peaks in disjoint halves, Hz | Squared coherence | µm/N at peak |
| --- | ---: | --- | ---: | ---: |
| 01 −X | 1,510 | 1,510 and 1,510 | 0.9984 | 0.213 |
| 01 +Y | 1,225 | 1,226 and 1,224 | 0.9970 | 0.138 |
| 02 +X | 1,681 | 1,683 and 1,681 | 0.9964 | 7.619 |
| 02 −Y | 1,706 | 1,704 and 1,706 | 0.9960 | 6.332 |

The peaks occur at different frequencies on different assemblies. Direction, holder, overhang, machine and instrumentation change together. These measurements establish neither static stiffness nor a causal account of the errors. Neither experiment measures the stock left by these passes.

## Reproduce

Use Python 3.11+ with NumPy 1.22 or newer and the [verified originals](../../papers/manifests/03_physics.tsv). Only the first command may access the network. Omit 3040 and 3042 and the `--impacts` option for the load replay alone.

```sh
python3 -m scripts.corpus fetch 3031 3032 3036 3037 3040 3042
python3 -m unittest -v tests.test_force
python3 -m scripts.force --impacts --tables outputs/force
```

[Loads](force/loads.tsv) are derived labels in N with a right-censoring flag. [Trials](force/trials.tsv) give ordered predictions, signed errors (prediction minus measured), choices and regret for each target. Slash-separated pass IDs share equal probability. [Policies](force/policies.tsv) aggregate by the rule for buying an observation. A zero pass ID means no single calibration applies. The diagnostic uses six target readings and sits outside the competition. [Impacts](force/impacts.tsv) report signed axis 1 for X and 2 for Y, acceleration per force in (m/s²)/N and displacement in µm/N at the peak. Outputs use eight decimal places to support reproduction. The decimal places express display precision only.

Comparisons use binary64 values before formatting. Exact ties in source disagreements or source proximity favor the lowest pass or setup pair. A mathematical tie can split under rounding. The [independent review](../reviews/03_code_force.md) reproduced every choice with rational arithmetic from the published load table. Among choices with a unique prediction winner, the smallest gap to the second closest predicted load is about 0.147 N.

The [design](../DESIGN_SPEC.md#4-can-one-observation-calibrate-a-new-body) and [counterexamples](../reviews/01_design_physics.md) used prior inspection of these same records. The replay holds out labels from individual estimators. It gives no independent estimate of population performance or of how another first cut would have changed the stock.
