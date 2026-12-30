# 38 · Closer to the embedding, farther from the cut

[Study 34](34_forecasting_marks.md) put a prediction of the first cut between two networks. The first mark T contains 17 depths. The terminal record U gives the high and low marker depths, minimum on the second footprint and endpoint reading. A small search uses predicted depths to test permissions, group compatible hypotheses and declare finishes. Its 21 best counts collapse to one of seven prices. The price can change what A does. Only the hypotheses consistent with A’s paid replies pass to B. The [release](../../docs/results/marks/README.md) records actual declarations on both pieces as J, up to 9,216 per drawing of B over 576 first jobs and eight bodies.

**The main loss is in predicting the continuation.** Passing measured records through the shared encoders and decoders preserves every calibrated price on the primary panel. Supplying the true first mark to the learned continuation increases terminal errors. Keeping the predicted first mark and calculating the continuation recovers 93% of JEPA’s lost declarations relative to calibration and 82% of Depth’s. This retrospective analysis uses the released weights and prespecified interventions. No further fitting or changes to issued forecasts.

## Take the two steps apart

JEPA and Depth both ran 9,800 updates at the [selected rate](../../docs/results/marks/training/selection.tsv) of 0.003. At each of five [paired starts](../../docs/results/marks/deploy/models.tsv) the encoder and decoder parameters, including stored scales, agree exactly. [JEPA and Depth](../../scripts/marks/networks.py) share the predictor architecture, initial conditions, shuffled examples and three terms. JEPA minimizes mean absolute coordinate error divided by fitting standard deviation. Depth minimizes cross-entropy through the fixed decoder. Both predict the first mark, continue from an encoded true mark and continue from their own latent prediction during fitting. Only the last route supplies ordinary U. The first mark displayed to the search is discrete. The second predictor receives its continuous precursor.

On the [primary panel](../../docs/results/marks/inputs/panels.tsv), count each of 14 matrices, eight registered hypotheses, 112 opening cuts and 112 second cuts once per start. This gives 62,720 first marks and 7,024,640 terminal questions. Restore each B's own caps and demands before counting 47,040 support answers and 2,240 price decisions. Count differences against the calibrated small search (method 11). Changes compare each intervention with its own learner's ordinary forecast. Sum payments over all five starts with one vote per drawing.

| First and second | U errors | Support differences | Prices unlike 11 | Price changes | Change in J |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reconstruct both from truth, either codec pair | 9,787 | 0 | 0 | — | — |
| JEPA free | 2,364,683 | 11,906 | 861 | 0 | 0 |
| JEPA measured T, learned second | 2,630,356 | 12,482 | 1,012 | 534 | +5,552 |
| JEPA decode and re-encode T | 2,620,814 | 13,069 | 1,023 | 502 | +1,232 |
| JEPA predicted T, calculated second | 16,414 | 1,128 | 99 | 815 | +120,064 |
| Depth free | 1,321,048 | 11,146 | 882 | 0 | 0 |
| Depth measured T, learned second | 1,943,139 | 14,072 | 836 | 497 | +14,218 |
| Depth decode and re-encode T | 1,949,677 | 14,350 | 866 | 480 | −5,800 |
| Depth predicted T, calculated second | 50,556 | 1,068 | 178 | 812 | +93,859 |

Free T is wrong 1,382 times for JEPA and 2,311 for Depth. Restricting terminal comparisons to physically reachable histories and counting every drawing, support and member occurrence gives 39,458,715 JEPA errors and 24,078,716 Depth errors out of 135,729,550. These are possible questions before maximizing.

The [calculated continuation](../../scripts/marks/contact.py) reads the *predicted* T fields, the geometry and the measured response at the predicted minimum. Translation supplies any missing cell here. Treating a missing response as unavailable instead gives the same decisions. Both arms gain at all five starts. JEPA's positive payment change from teaching depends on start 71 alone, which gains 25,705 while the other four lose 20,153 together.

Reconstruction feeds the measured T and U into their own encoders and decoders independently. Every T survives this round trip. Of the 9,787 U errors, 9,768 occur in the [48 unfamiliar local relations](../../docs/results/marks/inputs/unseen.tsv), just 245,760 of the questions. Supplying the measured U at those 48 locations alone in a free forecast corrects 122,981 JEPA and 83,563 Depth responses. Only 57 and 25 prices move. Gains less losses are 5,008 − 3,290 and 2,330 − 876. The rare patterns do stress reconstruction. Most of the lost payment survives that intervention.

## Can a lower latent error buy a worse answer?

Compare the very same question and start. Keep only the 6,638,159 cases where **both** free first marks decode exactly and the true U round-trips exactly. This removes visible first errors and failed reconstructions. The continuous first states can still differ.

| On those questions | JEPA | Depth |
| --- | ---: | ---: |
| Free U wrong | 2,187,575 | 1,219,448 |
| Exact T supplied, U wrong | 2,422,121 | 1,782,019 |
| Supplying T turns wrong into right | 151,652 | 271,012 |
| Supplying T turns right into wrong | 386,198 | 833,583 |
| Wrong with at least one field off by four levels or more | 1,177,487 | 659,559 |

Here encoding the decoded T and encoding the teacher's T give byte-identical answers. The first state produced by the network often works better for its partner than the representation of the mark it ought to match. Both directions occur on many cases. Pure accumulation of first-step depth mistakes cannot explain the failures.

Let L be the mean of `abs(z − E(U)) / scale` over the eight output coordinates. Across **all** primary questions JEPA achieves mean L of 0.2234 against Depth's 0.6363. JEPA is closer on average and makes more tuple errors at *every* paired start. On the restricted set above, JEPA alone misses 1,336,232 answers. In 1,240,792 of them (92.9%) it is closer to the target than Depth's correct output. Depth has no incentive to land near the center of a class. A comparison within a single network is stronger.

Take two different first requests giving the same physical mark in the same slot. Within each such class, map each request to the next in ascending order, wrapping to the first. Hold the second question fixed. Require both decoded firsts and the reconstruction of U to be exact. Among 37,390 JEPA exchanges that turn a correct continuation into a wrong one, **7,113 reduce L**. Keeping only pairs executable on at least one drawing with that hypothesis alone, including mandatory stopping, gives 2,787 of 14,802. Each comparison uses one network, one target and one downstream decoder. These are directed comparisons and can be dependent.

## A bounded test of depth order

On drawing **11142**, matrix 35, take registered hypothesis 5 alone. Slot and hypothesis numbers start at zero. Request slot 1 on a blank, then slot 5 at depth 3. The two caps and the two marker demands are both (8, 2). All three rows are permitted and still live after the first cut.

| First request | First marker depths | Measured U | Finish |
| ---: | --- | --- | --- |
| 2 | (1, 0) | (1, 2, 2, 2) | No |
| 1 | (0, 0) | (0, 2, 2, 2) | No |
| 9 | (8, 0) | (8, 2, 2, 2) | Yes |

All three terminal records reconstruct perfectly at every start. Measure L between their *encoded targets*. From the first row to the adjacent failure the distances in seed order are 0.310, 1.037, 0.472, 0.681, 0.629. To the passing answer seven levels away they are **smaller in every case**, 0.228, 0.577, 0.322, 0.314, 0.451. For the first row [model 153](../../docs/results/marks/deploy/153.npz) predicts (16, 2, 2, 2) with either its own memory or the teacher. Its free L is 0.125. Model 253 predicts the correct record with L of 0.684. The actual disposition of this B still depends on the price and the independent controller.

I checked the 2,330 distinct primary U tuples. Enumerate ordered triples differing in just one coordinate from the same origin, one by exactly one level and one by at least four. Require all three to reconstruct exactly at the start in question. Of 154,717 triple and start combinations, 72,789 put the larger change closer. Among 30,292 triples retained at all five starts, 1,276 reverse the order at all five. This is a geometric test. It gives each distinct triple equal weight, and the general enumeration does not require the histories to share a drawing.

### Would an ordinal derivative say something different?

At the frozen terminal output z of a free JEPA rollout, consider three scalar functions of z. Use L, mean categorical cross-entropy C through its decoder and the mean expected absolute depth error O. For each field with target y the latter sums `softmax(logits)[k] × |k − y|` over k. Compare gradients in the original eight output coordinates. A cosine below −0.1 is a descriptive cutoff for opposed directions. Descending one loss locally increases the other. No model parameters move.

Of 103,171 JEPA misses on the 48 unfamiliar relations in the restricted set, L opposes C on 574 and O on 17,467. Both L and C oppose O on 10,921. Reweighting the L versus O comparison by [reachable recipient histories](../../scripts/marks/reach.py) gives 475,105 of 2,535,872 occurrences. A pure switch from latent to categorical supervision and the addition of ordinal information probe different mechanisms.

For example, on **10504**, matrix 15, hypothesis 2 alone, cut slot 2 at 14 and slot 3 at 6. The first leaves depth 9 at the second endpoint and a zero minimum there. Both commands fit. The correct U is (4, 4, 4, 9). JEPA 111 gives (4, 4, 4, 4). Depth 211 is correct. At model 111 the gradient cosine between L and O is −0.853 and between L and C is +0.829. The directional derivative of O along minus the gradient of L is +0.001746, also by centered difference with step 0.0001. The endpoint error illustrates a real reachable disagreement. Its effect on the winning plan is unestablished. Gradient signs at an output cannot predict an optimizer step shared across records or a change in discrete price.

## Which memory did the answer follow?

[Rotate the first slot](../../scripts/marks/intervene.py) at fixed request. Retain the recipient's T for first admission, grouping and completion. The second predictor receives only the donor's memory and the unchanged second question. At fixed matrix and registered hypothesis, the first readings agree. For 4,451,150 exchanges the correct terminal answers differ. Asking only whether U changed credits changes between two different mistakes.

| Rotation with distinct targets | JEPA | Depth |
| --- | ---: | ---: |
| Answer changed | 4,039,326 | 4,344,075 |
| Correct for recipient before and donor after | 1,514,387 | 2,653,289 |
| Changed between two answers matching neither target | 686,799 | 222,977 |
| Both correct with recipient reachable, out of 80,887,115 | 26,445,885 | 46,803,228 |

The [two-target test](../../scripts/marks/fidelity.py) uses 0 → 1 for the second row, 2 → 2 with a changed answer for the third. A deterministic predictor that ignores the memory cannot pass a single 0 → 1 case. This count also reuses the ordinary donor forecast. It provides paired evidence, with no second independent trial. The final row weights by actual drawings and support-member contexts where the recipient's history is reachable. The donor need not be allowed there. Rotation costs 54,419 JEPA declarations in aggregate but helps on three of five starts. Depth loses 34,841 in total and loses on four starts.

Now hold even the true first mark and slot fixed and cycle requests within each repeated class. All 2,195,200 eligible true U answers stay fixed. Raw error counts cannot change under that permutation. Among exchanges with *identical decoded T* on the two requests, U still changes in 161,806 of 2,171,680 JEPA and 179,948 of 2,130,912 Depth cases. The full equal-mark exchange changes 49 and 47 prices, gaining 1,892 for JEPA and losing 5,516 for Depth. A continuous first state carries distinctions beyond what its reader displays. Nothing here identifies an intentional request tag.

### A single support changes the payment

These two [equal-mark exchanges](../../docs/results/marks/diagnostics/1/decisions.npz) have exactly one changed support count apiece. In both, every first history whose U changed had identical, exact decoded T on recipient and donor. I enumerated all openings, grouped by the first reply and maximized the continuation in each group. In each case just one opening promises both declarations after the exchange. Each example uses the full registered exchange.

- **10802, JEPA 153, support 192** covers hypotheses 6 and 7. Open slot 3 at 5. Hypothesis 7 reports 2. Its donor at request 4 makes the same mark. Slot 5 at 3 changes from the correct (2, 1, 1, 1) to (8, 1, 1, 1). The high demand is 3. This invents a finish on the branch that previously stopped. The support maximum rises from 1 to 2. Price 6 led price 2 by 31 fitting points. Now 2 leads 6 by 81. A earns 284 more and B loses 454. **J falls from 5,076 to 4,906.**
- **10397, JEPA 171, support 6** covers hypotheses 1 and 2. Open slot 6 at 4. Hypothesis 2 reports 2, just as at donor request 3. Slot 4 at 6 changes from (13, 4, 4, 4) to (13, 4, 3, 4). The minimum now appears to fit cap 3. The true answer (4, 4, 4, 4) fails that permission. Again the count rises from 1 to 2 and the price moves from 6 to 2. Here **J rises from 1,276 to 1,560**. This B is [impossible](../../docs/results/marks/assessment/1/jobs.tsv) and earns zero under either price. The entire gain comes from A.

## The cost of the imagined successes

On the primary panel the [winning small trees](../../docs/results/marks/diagnostics/1/prior.tsv) predict 58,133 JEPA and 58,911 Depth declarations across all supports and starts. Following their choices by the correct readings with real permissions in the small menu yields only 29,715 and 33,309. The calibrated optimum there is 46,780. This replay measures the consequences of trusting the proposed plans inside the forecast. On the actual two pieces the tool receives only a price.

[Paid work](../../docs/results/marks/comparisons/average.tsv) totals 10,322,369 for JEPA and 10,337,124 for Depth. The best blind planner earns 10,400,090 and the calibrated small search earns 10,451,090 over the same five repetitions. JEPA gains 50,118 over Depth on favorable drawing and start pairs and loses 64,873 on unfavorable ones. The [net difference](../../docs/results/marks/comparisons/paired.tsv) of −14,755 includes two winning starts. Equal group weights preserve the sign. On the separate shape panel JEPA loses to Depth by 186,498 and loses at every start. There the contact matrices were familiar. Giving true T to Depth [costs another 147,449](../../docs/results/marks/diagnostics/2/changes.tsv) on that panel.

**The strongest evidence about the fixed decoder comes from Adaptive.** At the same rate and update count it lets both decoders move during categorical training with the encoders held fixed. Feeding the true encoded marks to those updated decoders now misses 58,776 T and 6,415,898 U. Yet its ordinary U errors fall to 210,675 and J reaches 10,446,104, within 4,986 of the calibrated small search. Wide gets to 10,450,208. Reliable reconstruction of the original targets and compatibility with the actual predictive outputs are separate properties.

A prospective test could hold the questions, schedule and comparison populations fixed on new work and cross fixed versus trainable decoders with categorical supervision alone versus the same supervision plus an ordinal term. Include unchanged latent prediction and calibration as references. Require better marker and permission decisions after maximization, fewer changes under equal-mark exchange and better paid work. A lower depth error alone leaves the control claim open.

## Reproduce the checks

Use the [public run](../../docs/MARKS_RUN.md) at `2e8cb07`. The [diagnostic key](../../docs/results/marks/README.md#what-a-bad-imagined-mark-does) gives all modes. Sum [first](../../docs/results/marks/diagnostics/1/first.tsv) and [last](../../docs/results/marks/diagnostics/1/last.tsv) at access 0, slice 0 for all U and 3 for rare. Use [changes](../../docs/results/marks/diagnostics/1/changes.tsv) with weight 0 and group −1. Mode 0 in those files compares with method 11. I set its changes to zero for comparisons against the free learner. For the donor checks sum [swaps](../../docs/results/marks/diagnostics/1/swaps.tsv) by class and [donors](../../docs/results/marks/diagnostics/1/donors.tsv) by target agreement. Apply [matrix_scores](../../scripts/marks/value.py) to the stored counts and read J by drawing and code from [values](../../docs/results/marks/assessment/1/values.tsv).

For the additional probes I used PyTorch 2.6.0 and NumPy 2.5.5 on one CPU thread. Filter [comparison](../../scripts/marks/forecast.py) to panel 1, rebuild Questions and map its matrices back to global IDs with the [index](../../docs/results/marks/inputs/index.tsv). Regenerate T and U from calibration and compare to reference 11. Load methods 100 + seed and 200 + seed for 11, 23, 37, 53 and 71. Use a forward hook to capture the output of `model.second` during ordinary [predict](../../scripts/marks/neural.py). Stack in matrix, hypothesis, first cut, second cut order. Cut index is 16 × slot + request − 1. I matched every primary JEPA and Depth free T and U to the [issued records](../../docs/results/marks/learned/answers). Encode the distinct true U rows once per start, then look up each target and use `model.encoder.u.scale` in float32. For distances between encoded targets take differences in float64. For derivatives promote the stored output, encoded target, scales and decoder to float64, differentiate only the eight output coordinates, and check unchanged argmaxes. Use `sources(Mode.EQUAL, T)` from the neural module for the within-slot donors. The diagnostic mode in the price files is 7.
