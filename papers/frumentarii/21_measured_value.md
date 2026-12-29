# 21 · Would knowing the next goal change which measurement to buy?

**Sometimes, on a small part of the measured catalogue.** One earlier measurement reduced the cost of a later choice between two recorded alternatives. For a fixed rule, only **10 of 946** pairs strictly favored different measurements for two different goals. That distinction matters for [planning two jobs](../../docs/EXPERIENCE.md#3--earn-memory-through-work). A useful memory can leave little to gain from knowing the next job in advance.

These are exploratory replays of archived measurements. We can hide a result, pay to reveal it and score the chosen record against another observed record. We cannot infer what the same piece would have become under a different action, how an inserted inspection would disturb the process, or what either would cost. The fees, goals and weighting below are ours.

## A choice with both outcomes measured

[Pentakota et al. 21002](https://doi.org/10.1007/s10845-026-02981-6), Tables 1–2 and Appendix A, describe external roundness measurements of ground workpieces. In [21203](https://doi.org/10.5281/zenodo.19389542), `DataSet.mat` has 242 rows of 140 features and one roundness value each in µm. I decoded the numeric arrays independently. They agree exactly with `data/InputData.mat` in [21101](https://github.com/lohitpentakota-2311/Bayesian-Roundness-Analysis/tree/4070254babb60a0621660955a11f9420adc6439a). Its feature names and `main_script.m` lines 33–71 identify the last four columns as process parameters. Use those four only. The other features can include information collected while making the piece.

Group by exact four-tuples. There are 141 singletons, 35 doubles, five triples and four quadruples. The paper's 13 repetitions do not describe the number of repeated tuples in the released matrix. The supplied `DataSplit.mat` partitions the 242 rows into 219 and 23 with zero shared tuples. Use a separate split for this question.

- **Calibration.** Use the 141 singleton rows. Divide coordinate differences by the four calibration ranges (11, 130, 144, 25). Take the five nearest singletons by squared Euclidean distance, breaking ties by lexicographic tuple. The prior risk is their average loss under the given goal.
- **Test.** For every unordered pair of repeated tuples choose two distinct specimens in order within each tuple. Hide both second outcomes. An inspection reveals the first outcome of one selected tuple. Average all assignments within each pair, then weight the 946 pairs equally. These 10,504 assignments reuse 101 workpieces. No timestamp or tool continuity is established. Exchanging replicate roles is an assumption.
- **Goals.** Minimize roundness or minimize the indicator of exceeding the calibration median, 4.897399846605423 µm. The latter is a synthetic threshold. Only 688 pairs have any assignment with one specimen on each side.
- **Decision.** For an inspected tuple average its prior risk with the loss of its observed specimen. Keep the other prior unchanged. Select the lower resulting risk. Score the loss on the selected second specimen minus the better of the two second losses. Split all action ties equally, counting differences up to 10⁻¹⁰ as ties. Neither second outcome enters the choice.

| Inspection rule | Readings | Mean excess roundness, µm | Avoidable threshold misses |
| --- | ---: | ---: | ---: |
| No reading | 0 | 0.299876 | 12.65% |
| Uniform choice | 1 | 0.254752 | 10.76% |
| Lower prior mean roundness | 1 | 0.245967 | 10.91% |
| Higher prior mean roundness | 1 | 0.263537 | 10.61% |
| Higher prior chance of exceeding the threshold | 1 | 0.231713 | 9.67% |
| Both | 2 | 0.200199 | 8.82% |

The uniform reading would break even at 0.045124 µm of mean excess or 1.89 percentage points of missed opportunities under the respective goals. A single goal-blind rule in the fifth row performed well on both. At nine neighbors even the sign of the threshold benefit of a uniform reading reverses (8.97% without, 9.34% with). Keep that control.

### Separate memory from advance notice

For each pair and goal average regret separately for inspecting the left tuple and the right tuple. Let Δ be left minus right. Among the 946 pairs, 869 tied on at least one goal, 67 strictly favored the same query, and ten reversed across goals. Those ten share just twelve tuples.

For example, the one-based rows **178, 195** versus **143, 232** give four assignments. Inspecting the former gives 0.365472 µm mean regret against 1.098713 µm for the latter. The latter wins on threshold misses, 37.5% against 50%. The choice of which record to reveal precedes seeing either value.

Price the two goals equally after dividing roundness loss by the calibration median. A retrospective table that knows each pair's mean scores can choose one common query before the goal arrives, or choose separately after learning it. On a strict reversal the improvement is half the smaller absolute normalized Δ. Else it is zero. Mean loss drops from 0.052590 to 0.052264, a **0.000325** gain using unrounded numbers. This measures the gap between two hindsight optima for this fixed decision rule. It gives no prospective query selector.

Giving the observation full weight yields 43 reversals and a gap of 0.002160. It also exposes a trap. If the two prior failure probabilities are p and q, and each reading is treated as perfectly revealing its tuple's later pass or fail, the modeled expected best failure probability is pq whichever tuple is inspected. An apparent preference from that calculation comes entirely from tie handling. The real repeats disagree. Among 74 unordered within-tuple pairs the median absolute roundness difference is 0.89544 µm.

## When the clock is recorded

[Kajmakovic and Werner 21201–21202](https://doi.org/10.5281/zenodo.25184961) provide three tool phases, two dates each, with repeated geometry. Join `production_log.csv` and `parts_measurements.csv` by tool status and part number. The new-tool phase lacks measurements 12, 13, 29 and 30. Of the 186 measured rows, eleven contain 99.9999. Some columns appear displaced. For this sensitivity study keep all three diameters within 0.5 of (22, 8, 16) in file units. This exploratory screen leaves 160 rows and **conditions the analysis on both pieces being measurable**. It cannot serve as a live filter.

In each phase use its first date for calibration and its second for replay. A goal asks which side of that feature’s calibration median a diameter falls on. Compare strictly above versus at or below after rounding file values to eight decimal places. For every ordered pair of the three goals buy one such bit on A and copy it to answer both questions. Fit the query by maximizing correct answers over all adjacent valid calibration pairs, preferring A's own feature on ties then the lowest feature number. On replay pair consecutive production slots (1,2), (3,4), … before exclusions. Never bridge a missing row.

There are 8, 26 and 27 fitting transitions and 15, 13 and 8 disjoint replay pairs. For equal rewards, reading A's own feature is unbeatable under this decoder. If the two true answers agree it gets both. If they differ, any common bit gets one. A perfect future model cannot improve that score.

Give B twice the weight as a stress test. The 36 pairs × 9 questions give 324 comparisons, 972 points possible.

| Rule | A correct | B correct | Points |
| --- | ---: | ---: | ---: |
| No reading, simple position rule | 276 | 288 | 852 |
| Read A’s own feature | 324 | 279 | 882 |
| Read B’s feature on A | 292 | 291 | 874 |
| Fit the query for both goals | 315 | 282 | 879 |
| Position rule on A, measure B afterward | 276 | 324 | 924 |

The position rule answers high when twice the zero-based slot on that date is below the calibration date's production count. It is an exploratory clock control. The joint query sacrifices nine A answers to gain three B answers. Relative to querying A's own feature its weighted gains by phase are +1, +4 and −8. Keeping every measured row except 99.9999 rows reverses the combined −3 to +6 on 45 pairs. The last policy changes the deadline. It cannot answer B before production. All 185 recorded measurements with a successor have timestamps before its start, but the margin is under 30 seconds on 15 of the 36 replay pairs. A timestamp alone cannot establish when a validated reading arrived.

## Smaller checks and the missing experiment

**A lower prediction error can buy the wrong observation.** [Mirres et al. 2304](https://doi.org/10.17632/bvtrxrz9zv.1), `channel_level_data.csv`, gives three channel settings per tool, three repeats each. Use T1 means as priors. On randomized T2 the first occurrences by ascending setting are B11, B10, B12. Reveal one floor roughness mean and replace just that setting’s estimate. Pick the lowest estimate for each later complete group (B14, B15, B13) and (B16, B18, B17). Reading B10 gives the lowest mean absolute error over the six later values, 0.014511 µm, yet misses both winners by 0.0160 and 0.0216 µm. Reading B12 gives 0.023244 µm error and picks both winners. This is one sequence. The three traces per channel are subsamples. Execution order is recorded, inspection availability is unknown.

**Geometry needs a frame.** [Colosimo and Pacella 21102, 21204](https://doi.org/10.6084/m9.figshare.12750968.v2) supply 90 turned cylinders in nine groups of ten. The 210 × 64 entries per specimen in `grigliad` describe [surface deviations](https://doi.org/10.1080/16843703.2016.1226710). The loader assigns an ideal grid, whereas the first archived angle of specimen 1 in `grigliatheta` is about 2.357 radians against −π in the loader. Verify registration and acquisition order before claiming a transfer between corresponding points.

**Next test.** Freeze the two goals, the update and the common-query controls. Hold out entire dated tool and workpiece sequences. Record whether each paid observation was available before commitment, both independent reference outcomes, and the immediate cost on A. Score no reading, one common query, a query selected with advance notice, and waiting where allowed. Require the advance-notice policy to beat the fixed queries at equal cost on fresh sequences after paying for any lost A result. Report failures to obtain readings. Stop at a result about information value if the alternate physical actions were never tested.

The missing panel is close to [Papananias 21001](https://doi.org/10.1007/s00170-025-15174-x), §§5–6. Of 486 holes the paper analyzes 396 on 22 parts with on-machine and independent coordinate measurements. Obtain those paired rows with edge changes, part and feature IDs, order, inspection latency and repeatability records. [Papananias et al. 21003](https://doi.org/10.1016/j.jmapro.2022.01.020), Fig. 1 and §4, also distinguish the intermediate probe, final comparator and calibrated master. The raw sequence behind either paper remains missing here.

[Originals and checksums](../manifests/21_measured_value.tsv) · [Force transfer](../../docs/results/force.md) · [Sampling](10_sensing.md) · [Expiry](13_memory.md) · [Changing contact](17_contact.md)
