# Which counterfactuals reached the learner?

**No discrepancy in the fitting questions.** I independently reconstructed the [phase 4](../ADVANCE_PLAN.md#4--ask-counterfactual-questions-without-optimal-actions) schedule and responses for all 1,532 fitting grids. I read only their band records, skipping the development quartet. No training or search was needed.

I enumerated 685 paths by starting cell and direction, taking the union of integer discs along each path. I used the known work region to exclude the witness, sampled from the widest live radius and removed the first index before drawing the second. All 4,596 draws over 2,298 sibling pairs, plus the 383 geometry summaries, agreed with [the generator](../../scripts/advance/questions.py). Of the 9,192 opening paths, 1,411 hit only optional sites for every live member.

I replayed per-body sparse surfaces, read the endpoint, grouped equal readings and tried depths in reverse order from independent copies. I checked every changed surface against both ceilings and computed gain by subtracting remaining work. Both input arrays, both label arrays, reading masses and all seven counts agreed exactly, including padding. There were 455 real zero-reading branches, 449 partially complete path and reading groups and 177 entirely complete groups.

| Question type | Active rows | Nonzero rows | Nonzero probability | Raw RMS |
| --- | ---: | ---: | ---: | ---: |
| Blank | 9,192 | 2,741 | 29.8194% | 0.124704209 |
| After a reading | 7,358 | 1,347 | 18.3040% | 0.092644145 |

**What the reading can add.** Give each draw equal weight and integrate its actual reading probabilities. Of 2,133 draws with multiple readings, 507 have a mixed target that varies across readings. Of the 1,347 nonzero mixed rows, 573 carry only useful gain. A predictor blind to the reading can do no better on a fixed draw than the weighted mean of its raw targets. Averaging the squared residual across 32 coordinates and all draws gives a lower bound of **0.002165945**, or 25.24% of the mixed target mean square. This bound applies before target encoding. A learned embedding can discard the distinction.

**Keep the cost units separate.** The 1,861,632 nominal member-depth slots include unavailable continuations. The fully complete groups had 103 singleton, 73 two-member and one three-member occurrence. That removes 5,664 sibling proposals covering 8,064 member-depth slots, leaving 1,853,568 slots before reuse. These counts do not measure CPU time.

**Sampling regression.** The [tests](../../tests/test_advance_questions.py) check repeatability against a second call and admissibility against shared footprint tables. A seed change can preserve both. The independent first two (mask, first path, alternate path, shared depth, prospective path) tuples are (192, 414, 407, 5, 414) and (17, 408, 414, 2, 407). The last is (12, 166, 419, 15, 419). These include both draw modes and make a short check of the specified stream.
