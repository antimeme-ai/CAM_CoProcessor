# Held learning review · A score can improve while the decision gets worse

**Keep Joint experimental.** At width two the explicit Progress and information rule recovered all 3,412 possible declarations on 17,280 primary trials. No ranker could improve strictly on that count. Joint averaged 3,244.6, a loss of 0.96875 percentage points against exhaustive search. Family 8 accounts for 107.6 of the mean 167.4 missed declarations.

## Independent reconstruction

I read the first completed held run without refitting. A separate C++ implementation decoded the 35 four-layer students and public offers, accumulated each affine map in input order without fused products, applied tanh after the first two layers, and inserted candidates in descending nearest-even score-key order with ascending code ties. On this CPU the 75,707,660 predictions matched the saved binary64 values exactly. All 554,400 ordered prefixes of up to four codes matched.

I separately parsed the binary audit and matched its public bytes to the offers. A Python tuple comparison over the proposed records and free stop reproduced the measured declarations, physical passes and secondary totals. I compared the complete winning records and summed expansion costs to all 15,840 live Joint and 15,840 unrestricted Rust records. Both matched. This checks the evaluation of the existing trees. It does not independently simulate the material law.

## Seed and family comparisons

Counts below sum declarations over primary states once per run. Each family contributes 4,320 trials. Family columns average the five runs.

| Ranker | 11 | 23 | 37 | 53 | 71 | Mean | Family 6 | 7 | 8 | 9 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct | 3325 | 3186 | 3328 | 3317 | 3196 | 3270.4 | 490.2 | 2077.6 | 426.6 | 276.0 |
| Ranking | 3312 | 3259 | 3276 | 3306 | 3278 | 3286.2 | 487.8 | 2078.0 | 432.4 | 288.0 |
| Joint | 3315 | 3178 | 3304 | 3278 | 3148 | 3244.6 | 482.2 | 2076.8 | 414.4 | 271.2 |
| Raw | 3290 | 3158 | 3267 | 3298 | 3199 | 3242.4 | 482.0 | 2077.2 | 410.4 | 272.8 |
| Frozen | 3313 | 3143 | 3309 | 3300 | 3140 | 3241.0 | 482.6 | 2076.0 | 412.4 | 270.0 |
| Blind | 3322 | 3191 | 3310 | 3273 | 3148 | 3248.8 | 482.0 | 2076.0 | 418.6 | 272.2 |
| Shuffled | 3296 | 3160 | 3288 | 3268 | 3151 | 3232.6 | 477.4 | 2074.0 | 413.0 | 268.2 |

The [decision gate](../INTERVENTIONS.md#5--decision-and-reporting) gives zero of five common seed wins and zero of four common family wins over Direct and Raw. Joint lost to Direct in every paired run by 10, 8, 24, 39 and 48 declarations. Against Raw the paired differences were +25, +20, +37, −20 and −51. Their mean of +2.2 is sensitive to training variation. Omitting one seed at a time gives means from −6.5 to +15.5. Blind also edged Joint by 4.2 on average. These runs give no consistent advantage to an auxiliary head that observes the reading. The seeds share the same catalogue and cannot establish generalization to another tool.

## Calibration and representation

I reproduced all 60 held mean squared errors, averaging over representatives within each state and weighting states by live count. The target is attainable declarations divided by live count. Primary means were 0.046068 Direct, 0.046157 Joint and 0.047031 Raw. With the same weights, Joint overpredicted by 0.04981 on average and 40.91% of its scores lay outside [0,1]. For Joint's first-ranked proposal alone the mean overprediction was 0.17704. Treat these values as ordering scores. The pairwise Ranking arm has no calibrated regression target.

Exact grouping of the 2,163,076 held feature rows gave 662,387 distinct inputs with no conflicting declaration labels. On fitting data I regenerated the common sampled rows and recovered all student bottleneck variances and effective ranks, Raw and Frozen target moments, and the five shuffle identity and equality rates. The exported students omit the moving teachers and auxiliary heads, so their final target statistics and auxiliary losses cannot all be reconstructed from these files.

## A reversal on the same blank

Across 5,760 primary states and five paired seeds, Joint beat Direct on 38 state-seed pairs and lost on 111. These differences added 72 declarations and cost 201. Eleven states showed both directions across seeds. The first in generator order was **goal 956, history 0, mask 255**.

Only one of its 49 openings earned declarations. Code 4745 requests depth 7 along (12,4) to (14,4). Readings 7 and 6 each lead to probe 63 at (12,2), distinguishing the two radii and certifying two wide bodies in total. Reading 4 leads to another cut. Four bodies physically pass. A dwell at (13,4) at depth 5 or 6 also leads to four physical passes but zero declarations.

| Seed | Direct first two | Joint first two | Rank of 4745, Direct / Joint | Declared, Direct / Joint |
| --- | --- | --- | --- | --- |
| 11 | 4745, 3380 | 4065, 3380 | 1 / 3 | 2 / 0 |
| 53 | 3380, 2010 | 4745, 2010 | 4 / 1 | 0 / 2 |

At seed 53 Direct's average squared error on these 49 openings was 0.02103 against Joint's 0.03913. Direct predicted the successful sweep at 0.18754 behind two zero-declaration choices scored 0.19350 and 0.19069. Its lower error put the only success outside the search budget. This example was selected after observing reversals and illustrates why the gate measures actual decisions.
