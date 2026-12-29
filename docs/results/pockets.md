# Can a joint embedding choose the next measurement?

**Keep learned probe selection in the experiment. The joint-embedding objective did not earn a control role here.** Given eight measurements, the joint model missed the largest recorded deviation by 1.62 µm on average. A direct predictor missed by 0.92 µm. Adding a simple prediction of the same four signed readings as an auxiliary task gave 0.85 µm. That raw-patch model beat the joint model on all six held-out specimens after averaging seeds.

This is a fixed test of a small supervised model with a JEPA-inspired auxiliary objective. It compares ways to spend an inspection budget on an already machined part. It cannot say which cutting action to take. Other choices of architecture, future target and control task remain open.

## What was withheld

The measured source is [Florian Uhlich, Marc-André Dittrich and Berend Denkena, version 1](https://doi.org/10.17632/smyg6cfwpk.1), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), source IDs [2302 and 2324](../../papers/manifests/02_geometry.tsv). These are our derived orders, unit conversions, models and comparisons, 2026-12-29. The source authors did not run this experiment.

The reader checks all 30 CSV files, 4,966 observations, two short systematic files and one exact spurious header. It converts signed deviations from mm to µm. Only random selections enter the comparison. Twelve Pocket A specimens supply 1,500 training sites. The entire Pocket B family stays out of fitting. Six B specimens supply 200 sites each, three specimens per compensation condition. Earlier [source inspection](../../papers/frumentarii/02_geometry.md#paired-probe-deviations-and-simulated-conditions) saw summary properties of both families. All development runs used A only. The [procedure](../IMPLEMENTATION.md#4-train-and-compare-attention-rules), [screening criterion](../DESIGN_SPEC.md#keeping-the-comparisons-interpretable) and [implementation](https://github.com/antimeme-ai/CAM_CoProcessor/tree/19cb386/scripts/pockets) preceded this first comparison on B.

Give every policy the same post-cut catalogue of XYZ and five simulated process descriptors from achieved motion. Withhold all deviations initially. A query reveals one signed reading and makes the site unavailable for the rest of the trial. A policy scores all remaining sites and the evaluator buys the largest score, resolving exact ties by numeric XYZ order. For measurement budget k, report the difference between the largest absolute deviation in the catalogue and the largest found so far. Lower is better. Finding one maximum closes the gap to zero forever. A single number says nothing about uncovered surfaces, the sign of a tolerance violation or total inspection time.

## First result on the six B specimens

The entries are mean misses in µm. Average the five seeds **within each specimen**, then average specimens equally. The last two columns separate compensation conditions at eight probes. Uniform is the exact expectation over samples without replacement. The other rules follow one realized order per fit. No trial failed.

| Rule | 1 | 4 | **8** | 16 | Without compensation, 8 | With compensation, 8 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Joint embedding | 11.51 | 5.50 | **1.62** | 0.00 | 1.21 | 2.02 |
| Direct | 10.71 | 4.70 | **0.92** | 0.00 | 0.00 | 1.84 |
| Direct with student regularization | 11.01 | 4.68 | 1.08 | 0.00 | 0.31 | 1.84 |
| Raw patch | 11.70 | 5.36 | **0.85** | 0.33 | 0.35 | 1.34 |
| Raw patch with student regularization | 9.59 | 5.47 | 1.11 | 0.00 | 0.58 | 1.63 |
| Ridge | 18.29 | 9.21 | 5.30 | 1.66 | 4.73 | 5.87 |
| Gaussian process, absolute posterior mean | 18.29 | 7.05 | 4.59 | 4.59 | 0.00 | 9.17 |
| Gaussian process, mean magnitude plus one SD | 18.29 | 7.84 | 6.55 | 4.59 | 3.93 | 9.17 |
| Gaussian process, expected improvement | 18.29 | 7.84 | 6.63 | 5.24 | 4.10 | 9.17 |
| Farthest from previous sites | 32.83 | 21.22 | 15.91 | 6.59 | 23.15 | 8.66 |
| Uniform expectation | 28.70 | 18.55 | 13.82 | 9.58 | 17.35 | 10.30 |

**Averaging can hide the actual decision.** The Gaussian process using just its absolute posterior mean found the maximum by eight on all three uncompensated specimens. It missed by 7.69, 10.61 and 9.21 µm on the three compensated specimens. Those errors explain its entire mean miss. Conversely, the direct learner was never worse than joint on a specimen after seed averaging. It tied on two.

**Repetition is material.** The five seed means at eight probes were 4.88, 0.00, 0.69, 0.44 and 2.07 µm for joint. They were 1.66, 0.00, 0.00, 0.00 and 2.94 µm for direct. Joint found the maximum in 19 of 30 specimen–seed replays. Direct and raw each did so in 24. There are only six specimen units. Training variation is not replication of the physical experiment.

## Does the observation help?

All policies now spend their first probe at the site nearest the centroid. This is canonical site 62 on all six full-precision catalogues, counting from zero. It never held the largest error. We compare the paid reading to two controls. The static rule retains the ordering generated by joint *before any reading*. Blind joint has its own matched training, with only the locations and count of paid sites in context. Both controls exclude paid sites. These comparators ask different questions.

| Rule after common opening | Without compensation, 8 | With compensation, 8 | Mean, 8 |
| --- | ---: | ---: | ---: |
| Adaptive joint | 1.88 | 4.80 | **3.34** |
| Static joint order | 2.78 | 2.77 | **2.77** |
| Blind joint | 4.71 | 5.82 | **5.26** |
| Direct | 1.88 | 2.69 | 2.28 |
| Raw patch | 2.50 | 2.57 | 2.54 |

Joint beat blind joint on all six specimen means, but the improvement vanished at two seeds. Relative to its own static ordering, adaptation **helped every uncompensated specimen** by 0.70, 0.24 and 1.76 µm and **hurt every compensated specimen** by 2.36, 2.38 and 1.35 µm. The pooled loss against static remained when deleting any one specimen. Compensation, catalogue structure and the distribution of readings may covary. Six specimens cannot identify the cause of the reversal.

For a separate sensitivity test, give all scorers the same four coverage sites. Raise just the last signed reading by 10 µm. Joint changes its scores and order in all 30 cases but changes the next choice in seven. Direct changes the choice in five. Blind joint changes no scores. This is a fixed-context perturbation. The measured result of choosing the new location in an altered physical world is unknown.

## What does the representation contribute?

The student compresses an eight-field summary of paid readings, conditions on the candidate and projects to four channels. A linear readout predicts the scaled absolute deviation. The training-only target takes the query's signed value and the three nearest other unrevealed values. The joint variant predicts a learned embedding of these readings. Both branches receive gradients. The raw variant predicts the readings through a separate linear projection. Regularized variants give the student the same variance and covariance terms as the joint branch. See the [learner notes and cost](../../journal/0014_learner.md) and [implementation](../../scripts/pockets/learner.py). All full students have 849 parameters. Raw adds 20 and joint adds 112 during training.

- **Matched controls.** Shuffling joint targets within each training batch gave 1.00 µm at eight probes. Shuffling assignment of joint scores to candidate sites during replay gave 16.64 µm. Correct assignment matters. These results provide little evidence that the learned target supplied the benefit.
- **Variation.** After four common probes, on average 76% of pooled joint feature variance lay within catalogues. Effective rank within catalogues was 1.29 for joint and 2.64 for direct on four channels. The measured quantity is the exponential of entropy of normalized eigenvalues of centered feature covariance. Variation alone gives no evidence that the right action is ranked first.
- **Exposure.** With XYZ alone, miss at eight rose to 7.27 µm for joint, 3.63 for direct and 3.16 for raw. With XYZ rounded to a millimetre before any geometry calculation and all five descriptors retained, the three values were 1.13, 0.62 and 0.99 µm. The coordinate fields describe probed locations. We do not know that they are available independently before measurement. The process fields also assume achieved motion. Coarsening can affect real geometry and acquisition shortcuts. The comparison is conditional on a supplied catalogue.

The prespecified rule asks for a positive mean effect in **both conditions, every seed and every leave-one-out mean**, along with a majority of specimen wins for each primary comparison. It requires the same pattern against both feedback controls. Joint cleared five of ten discovery comparisons and neither feedback comparison. The [paired contrasts](pockets/contrasts.tsv) show every sign. Differences within 10⁻⁶ µm count as ties at reporting precision. The rule decides whether to invest in this specific recipe. It carries no statistical significance or metrological resolution claim.

## Reproduce

Use Python 3.11+ and NumPy from [requirements.txt](../../requirements.txt). Only the first command accesses the network. The development command holds out A uncompensated specimens 7–9 together. The main command takes about two minutes on the development CPU.

```sh
python3 -m scripts.corpus fetch 2302
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 -m unittest discover -s tests -p 'test_pocket*.py'
python3 -m scripts.pockets --dev --tables outputs/dev
python3 -m scripts.pockets --tables outputs/pockets
```

[Trials](pockets/trials.tsv) give every purchased order and miss through 16. Each site is a zero-based rank within one file in the original numeric XYZ order. Uniform expectation has no realized order. Seed zero means a deterministic comparator. The five training seeds are 11, 23, 37, 53 and 71. `common=1` charges the shared first purchase. `SHUFFLED` permutes training targets. `PERMUTED` permutes remaining scores during replay. `COARSE` preserves site IDs despite collisions.

[Summary](pockets/summary.tsv) gives complete curves. [Contrasts](pockets/contrasts.tsv) subtract joint miss from reference miss at eight, so positive means joint helped. Specimen columns run 1–3 uncompensated then 1–3 compensated. Seed columns use the order above. [Diagnostics](pockets/diagnostics.tsv) report feature traces, rank, within-catalogue score dispersion in µm and effects of the 10 µm perturbation. The four tables use eight decimal places to support reproduction. Rounding does not enter selection. Small changes in floating arithmetic can affect close rankings on another host.
