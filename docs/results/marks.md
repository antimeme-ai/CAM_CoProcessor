# Can the tool predict what it will leave behind?

**Keep the calibrated calculation.** On unfamiliar contact relations, using measured responses to plan the next piece recovered **96.1%** of the benefit available to a perfect choice of message. A wide network predicting depths recovered **93.1%**. The joint embedding predictor fell below the best blind planner chosen in hindsight. It remembered earlier actions, but often imagined physically impossible consequences. Knowing the exact first mark helped little. Giving it the physical rule for updating its own predicted mark recovered most of the lost pieces.

[Change one predicted depth](../ANSWER_RUN.md) · [Run one model or train on a GPU](../MARKS_RUN.md) · [Numerical results and column guide](marks/README.md) · [Design](../MARKS.md) · [Comparison plan](../MARKS_PLAN.md)

## A single number

Two contacts overlap. The second cuts a floor at 2, but its sensor lands on a point the first cut already took to 3. Wide predicts 2 there. Correct this one forecast and the tool changes how it starts the **previous** blank. On drawings 3929 and 12052 with actual member 7 (mask 64) it now finishes and declares both pieces. Before, both pieces fell short.

There is a catch. An impossible prediction of 0 works just as well as 3. Any value except 2 distinguishes the two hypothetical bodies the model thought would give the same reading. The model was paid only for its effect on the selection of a plan. The tool still had to earn the actual observations. [Trace that answer](../../papers/frumentarii/40_one_answer.md) and see another case where gaining 767 declarations costs 760 physically passing surfaces. Both examples were selected after the comparison.

## What counts as making a piece?

A 25 × 9 drawing gives a required and a maximum permitted depth at each site. A tool gets two interactions per blank. A cut reports one depth. A probe costs one interaction. The same unknown body persists through two fresh blanks. Its width and response to depth requests are uncertain. A declaration requires **every stock still consistent with paid evidence** to satisfy the drawing. An independent survey can see an actual pass that the tool cannot certify.

The forecast uses B alone, before any work on A. It imagines cuts under eight hypotheses about the body. For every set of members that A could leave possible, predict how many can finish B with a single policy branching only on paid replies. There are 21 such groups. A projection learned on **768 different first jobs** turns these counts into seven scores. Send the code with the highest score. A can use only the price that code names. B receives exactly the set of members still possible after A. Its physical planner gets its own drawing and the full action library. See [Advance](advance.md) for how that price changes the value of discovering something on A.

The **primary score** counts actual simulated declarations across 576 first drawings, eight bodies, 448 unfamiliar second drawings and two pieces, or **4,128,768 opportunities** per policy. The same first drawings were used in Advance. A blind planner in hindsight can pick a different plan for each A while knowing the population of Bs. It earns 2,080,018. A perfect assignment of one price per B in hindsight earns 2,090,790. The difference is **10,772**, about 0.26% of all pieces. A recovery below zero means the preview did harm relative to planning blind. The percentages measure this narrow opportunity. They are not success rates.

## The two tests

The second population has 1,080 drawings from ten new outer shapes, or 9,953,280 pieces. Here the blind and best-message totals are 5,086,229 and 5,122,576. The gain available is 36,347. The smaller action menu sees a key K of contact relations, caps and demands. **None** of the primary test's 360 keys occurs in fitting. **All** 270 shape keys do. [Input counts](marks/inputs/panels.tsv) also give matching rates for older geometric descriptions.

| Forecast | Primary declarations | Primary recovery | Equal groups | New shape recovery |
| --- | ---: | ---: | ---: | ---: |
| Fixed price from fitting | 2,075,262 | −44.15% | −66.31% | −180.01% |
| Exact match of K, else fixed | 2,075,262 | −44.15% | −66.31% | **97.17%** |
| Geometric neighbor, 99 inputs | 2,088,974 | 83.14% | 67.69% | 69.91% |
| Six-bit local lookup | 2,090,218 | 94.69% | 91.37% | 46.22% |
| Measured, seven paths | 2,090,218 | 94.69% | 91.37% | 46.22% |
| Measured, full library | **2,090,372** | **96.12%** | **93.03%** | 94.98% |
| JEPA | 2,064,473.8 | −144.30% | −134.34% | −135.77% |
| Depth, same fixed decoders | 2,067,424.8 | −116.91% | −98.18% | −33.15% |
| Adaptive decoders | 2,089,220.8 | 85.43% | 84.77% | 36.62% |
| Wide depth predictor | 2,090,041.6 | 93.05% | 89.46% | 45.81% |
| Direct fractions from full labels | 2,081,238.4 | 11.33% | 42.37% | 62.46% |
| Time control, Depth | 2,059,156.4 | −193.67% | −214.04% | −255.61% |
| Time control, Wide | 2,090,087.6 | 93.48% | 90.62% | 49.94% |
| Time control, Direct fractions | 2,087,286.4 | 67.47% | 79.93% | 76.71% |

[All forecasts and references](marks/comparisons/average.tsv) include the six Direct objectives, alternative erasures and privileged planners. Learned results average five paired starts. The equal-group column gives the six primary geometry groups equal mass and allows each hindsight rival to choose anew. All ten shape groups already have equal mass. Full knowledge of B's continuation values, with no price bottleneck on A, yields 2,093,372 and 5,136,168 respectively. The seven prices therefore cost at least 2,582 and 13,592 declarations.

Count wins separately across starts (pool groups) and groups (pool starts). Individual start-by-group cells can go the other way. Under either primary weighting JEPA beat matched Depth on two starts and two groups, tied one group and lost on the rest. It lost to Wide and Adaptive on **every start and every group**. Against the shortened Depth run it led in mean but won only three starts and three groups. On the second panel it lost to ordinary Depth, Adaptive, Wide and the time-controlled Direct method on every start and group. [No required comparison](marks/comparisons/paired.tsv) met the joint conditions for recommending JEPA. Even the best individual primary JEPA start earned only 2,076,815. These are paired counts in a finite experiment. Five starts are not five independent sets of jobs.

### Which piece benefited?

Against blind planning on the primary panel, the full calibrated method changed 47,182 openings and 18,562 later plans at unchanged openings across 258,048 drawing pairs. It gave up **32,752** net declarations on A and gained **43,106** on B. In total it had 2,131,192 physical passes versus 2,130,994 for blind planning. Only **198** more surfaces passed, yet **10,354** more could be certified. Requiring both pieces to be declared succeeds on 346,740 actual pairs versus 337,496. A tool that optimizes later independent inspection could choose differently. [Paid totals](marks/assessment/1/scores.tsv) and [gains and losses](marks/assessment/1/moves.tsv) retain the separate outcomes.

JEPA changed 49,324.6 openings on average, with 956.4 new A declarations against 41,122.2 lost. Its B gains and losses were 35,753.8 and 11,132.2. It identified the body at handoff more often than full calibration, 1,428,116 versus 1,393,124 times. Knowing more about the body by the end of A was insufficient to justify those choices.

Of the 448 primary Bs, 364 are ordinary, 42 have work beyond the small menu's usable limits and 42 exceed even the effective ceiling. Keep them all. [Ordinary jobs alone](marks/assessment/1/strata.tsv) account for a shortfall of 7,206.2 for JEPA relative to blind planning. Even when B is impossible it can cost declarations on A to prepare for it.

## Find the bad prediction

The forecaster is allowed to be wrong about the future. Compare it with the original contact law at each stage. The first record T has 17 depths. The terminal record U gives the two marker depths, new minimum and final reply. Ask each of 112 first cuts about all 112 possible followers on all eight members. There are 14 different contact matrices on the primary panel. The 1,404,928 terminal questions include actions that could never be admitted. Reweighting by [permitted, still unfinished histories](marks/assessment/admission_totals.tsv) gives 27,145,910 occurrences, with repetitions over drawings and starting groups.

| Primary forecast | Wrong T of 12,544 | Wrong U | Wrong U on reachable histories | Wrong maxima of 9,408 | Changed prices of 448 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Six bits | 0 | 46,080 | 1,059,542 | 0 | 0 |
| JEPA | 276.4 | 472,936.6 | 7,891,743 | 2,381.2 | 172.2 |
| Depth | 462.2 | 264,209.6 | 4,815,743.2 | 2,229.2 | 176.4 |
| Adaptive | 52.4 | 42,135 | 567,227.8 | 158.2 | 27.2 |
| Wide | 6.4 | 11,283.8 | 233,849 | 36 | 2.8 |

Here the reference for maxima and prices is **calibrated seven-path** planning. A predicted maximum that happens to be right can still come from a bad proposal. For example, on overlapping starting groups the measured optima sum to 9,356. JEPA forecasts 11,626.6. Running its chosen small trees against the correct paid replies gives just **5,943**. Wide forecasts 9,376.8 and the trees recover **9,236.8**. Those [replays](marks/diagnostics/1/prior.tsv) count actual replies, reject illegal actions and give no continuation to missing branches. They never enter the price or execute as the tool's B policy.

Of the 75,357,184 member occurrences where the preceding cut was admitted and work still needed doing, JEPA would [mistake](marks/diagnostics/1/permission.tsv) 573,158.8 permissions in the direction of admission and 372,697.8 in the direction of refusal. It predicts 137,841.8 terminal records with a receding marker among the unweighted questions. Wide also imagines 2,434.4 such records. Hard physical enforcement is necessary even when selection is accurate.

### The unseen contacts

Errors in the four-field terminal record, counted once per hypothetical member and command pair at each location, from [the slice tables](marks/diagnostics/1/last.tsv). Each location has four members of the relevant width and 16 × 16 depth combinations.

| Locations | Six bits | JEPA | Depth | Adaptive | Wide |
| --- | ---: | ---: | ---: | ---: | ---: |
| All 1,372 | 3.28% | 33.66% | 18.81% | 3.00% | 0.80% |
| 398 unseen ordered pairs | 11.31% | 40.57% | 23.70% | 5.05% | 1.30% |
| 250 of those recombine familiar rows | 18.00% | 41.67% | 25.36% | 5.52% | 1.56% |
| 48 of those have new six-bit patterns | 93.75% | 50.04% | 34.00% | 9.04% | 4.03% |
| Same 48, equal weight to patterns 14, 50 and 51 | 93.75% | 53.02% | 34.83% | 8.11% | 4.19% |
| Other 1,324 locations | 0% | 33.07% | 18.26% | 2.78% | 0.69% |

Only the high marker is wrong in the local lookup's 46,080 failures. The lookup would miss many completions, yet every winning plan and price matches the calculated one. Even removing the old endpoint only on these 48 locations or setting just their old minima to zero left every price unchanged. Doing it **everywhere** costs 3,090 and 440 primary declarations respectively. Restricting the menu to the two central dwells and three probes costs 72,090. On the shapes the corresponding losses are 37,445, zero and 273,947. Which questions the tool asks matters more than the sheer number answered wrongly.

### Was the first mark useful?

[Change one part of the computation](marks/diagnostics/1/changes.tsv) and rerun the entire search. The following differences are in earned primary declarations against each method's own original mean. The interventions overlap and cannot be summed.

| Intervention | JEPA | Depth | Adaptive | Wide |
| --- | ---: | ---: | ---: | ---: |
| True first mark for prediction and planning | +1,110.4 | +2,843.6 | −1,033.2 | 0 |
| Predict first, calculate second from the prediction | **+24,012.8** | +18,771.8 | +997.2 | +176.4 |
| Decode first, then feed it back as a teacher | +246.4 | −1,160.0 | −962.8 | 0 |
| Rotate slots at equal request and true reading | −10,883.8 | −6,968.2 | −16,865.8 | −20,064.6 |
| Rotate requests producing exactly equal T | +378.4 | −1,103.2 | 0 | 0 |
| Supply correct U just at the 48 locations of new patterns | +343.6 | +290.8 | 0 | 0 |

An imagined minimum can be outside the paid calibration table. [Refusing unmeasured continuations or filling only those holes by translation](marks/diagnostics/1/partial.tsv) yields identical winners under the two conventions. Supplying the true first mark leaves JEPA with *more* terminal errors, 526,071.2. The fixed encoder and decoder on the measured terminal targets themselves miss only 1,957.4 and lose no decisions. Thus the representation can reproduce the observations quite well, but this training procedure rarely predicts them well enough.

Among **16,177,423** reachable exchanges in which the first marks differ and the correct final answers also differ, both predictions match the respective supplied histories on 32.7% for JEPA and 97.6% for Wide. When the marks differ but the correct final answers agree, JEPA still changes its answer 1,573,406.4 times in 5,337,803. This [donor test](marks/diagnostics/1/donors.tsv) requires a reachable recipient, without requiring the donor to be available on that particular drawing. The separate exchange of requests with equal measured T moves 9.8 JEPA prices and no Wide prices. JEPA is sensitive to which action it was given, even after the physical distinction has disappeared.

On [shapes](marks/diagnostics/2/changes.tsv) rotating slots costs 129,824 JEPA declarations and 59,551.8 Wide declarations. Rotating equal marks costs 2,796.8 and zero. Calculating the continuation of JEPA's own mark gains 63,293.6, versus 2,315.2 for giving it the right first mark. In both tests the clearest weakness is the learned update after the first cut.

## Where the other losses occur

For each B start at the best permitted price in hindsight. First project the full continuation values with the old A population and fitting tie order. Then restrict the menu. Finally predict its answer. Reprice each of those choices on the **actual** As, keeping signs.

| Shortfall from best price | Population and ties | Menu | Prediction | Total |
| --- | ---: | ---: | ---: | ---: |
| Relations, JEPA | 418 | 154 | 25,744.2 | 26,316.2 |
| Relations, Wide | 418 | 154 | 176.4 | 748.4 |
| Shapes, JEPA | 1,824 | 17,722 | 66,149.4 | 85,695.4 |
| Shapes, Wide | 1,824 | 17,722 | 151.2 | 19,697.2 |

The [primary](marks/assessment/1/loss.tsv) JEPA prediction term includes 25,969.2 losses and 225 gains. On [shapes](marks/assessment/2/loss.tsv) the corresponding numbers are 81,417.6 and 15,268.2. Wrong predictions can accidentally improve a choice. On that population even a perfect small calculation falls below the 50% criterion. Predicting the seven-path answers more accurately cannot solve this.

### Change just one feature

Compare pairs of Bs that differ by one controlled drawing edit. Sometimes the same A policy can achieve the separate optima. On a strict edge the choice actually matters. Require **both** optima. Average the proportions over eligible families to avoid giving large groups of related decisions most of the weight.

On the [primary panel](marks/assessment/1/edits/summary.tsv), among 448 edges there are 5,248 first-job comparisons requiring distinct trees, of which 2,976 require different openings even after independent optimization of later actions. Each rate below has 54 eligible families. At price level 88 edges require different codes. In 68 of the 112 families one common price would be adequate. The last column credits all siblings together or none.

| Method | Strict trees | Strict openings | Strict price edges of 88 | All optimal of 68 |
| --- | ---: | ---: | ---: | ---: |
| JEPA | 16.07% | 11.32% | 5.2 | 43.2 |
| Depth | 10.21% | 6.40% | 4 | 42.8 |
| Adaptive | 75.59% | 72.63% | 68 | 57.2 |
| Wide | 90.27% | 90.21% | 88 | 58.2 |
| Full calibration | 92.22% | 92.16% | 88 | 59 |
| Geometric neighbor, 99 inputs | 99.63% | 99.56% | 88 | 47 |
| Direct time control | 51.82% | 49.37% | 51 | 66 |

The neighbor detects nearly every strict opening yet loses more elsewhere. On the [shape panel](marks/assessment/2/edits/summary.tsv) the 2,700 edges give 35,691 strict tree comparisons, 28,247 strict openings and 848 strict price edges. The corresponding JEPA results are 30.13%, 26.98% and 192.6. Wide gets 75.98%, 74.25% and 607.2. Full calibration gets 73.84%, 71.78% and 650. Exact fitted K lookup gets 80.79%, 78.72% and 698. No shape family qualifies for the common-price test.

### A limit on what the tool can see

On the [detached stress cases](marks/assessment/3/edits/summary.tsv), each of the 216 sibling pairs admits a common optimal policy. There are no strict edges. Across the **different** families, however, identical K can require incompatible prices. Even the best common price per K in hindsight earns 2,147,474, only **9.68%** of the 32,002 available over blind planning. Full calibration earns 2,176,378, the entire opportunity. On 4,320 [equivalent edits](../EFFECTIVE.md) of the shape panel every method keeps the same price and paid outcome.

[The latent analysis](../../papers/frumentarii/38_latent_marks.md) finds a physical example in which the encoded finish is closer to one failure than an adjacent depth with precisely the same failure. [The geometric analysis](../../papers/frumentarii/39_field_of_view.md) asks how little of the rest of the drawing would expose the missing opportunities. Both analyses are retrospective. Neither provides an independent test of a new predictor.

## What it cost and what was checked

- **Measurement.** The [full schedule](marks/calibration/summary.tsv) used 1,646 simulated blanks and 3,288 paid interactions for 1,760 response cells. The shorter schedule used 72 blanks and 136 interactions for 128 fresh responses. It additionally assumes translation of the response with old depth. Optional removal totals were 140,922 and 7,488. Median simulated acquisition times on seven [repeats](../../journal/0117_marks_release.md#time-to-measure-the-response) were 79.0 and 5.1 ms respectively. Both schedules yield the same predictions here. They presume stationary sessions, repeatable contact, known footprint families and exact sensors.
- **Targets.** [Construction](marks/training/construction.tsv) used 4,744 fitting drawings, 50 matrices, 44,800 first records and 5,017,600 terminal records. On twelve workers fitting geometry took 2.196 seconds, marks 0.042, restricted planning 0.228 and full labels 1.573. Tuning used 1,452 drawings and 18 matrices. The old A projection and prices are previous supervision.
- **Fitting.** There were 200 successful fits including encoders, comparisons at shared rates and time controls. The first schedule took 3,342.9 seconds after warmup on a P100 with CPU evaluation. [The time controls](marks/training/budget.tsv) missed their target of 22.870 seconds by running longer. Their actual medians were 23.751, 25.455 and 23.439 seconds for Depth, Wide and Direct respectively. [The trained models](marks/deploy) were saved before scoring.
- **Use.** On the 6,280 drawings, including controls, compiling the [input geometry](marks/learned/geometry.tsv) took 3.49 seconds. The 17 distinct matrices can be reused. [After loading](marks/learned/timing.tsv), CPU prediction, search and selection averaged about 7.80 seconds for JEPA and 13.32 for Wide. [The calculation](marks/references/timing.tsv) took 0.25 seconds for seven paths and 2.76 seconds for the full library. These figures use one numerical thread and eight search workers. On one precompiled drawing JEPA and Wide took about 504 and 809 ms, against about 5 ms for either calculation. They are implementation measurements. Reuse, hardware, language and the number of threads matter.
- **Paid work.** The independent physical observer found the same 21 counts as full prediction on every drawing. Running the new B bank took 106.6 seconds with 18 workers. [Both physical banks](marks/assessment/work.tsv) include 516,104 member trials and 1,005,078 paid actions. The replay found zero protected loss and zero false declarations. No equipment was involved.
- **Order and limitations.** Before fitting, one [early test](../../journal/0102_marks_values.md) computed virtual terminal depths on the 17 comparison matrices to check a lookup, beyond the intended input-only check. I saw a passing assertion. It used no caps, permissions, plans, counts or outcomes. I replaced it with a fitting-only value check and input-only coverage on the comparison. No split, method or setting changed. The [learned forecasts](https://github.com/antimeme-ai/CAM_CoProcessor/commit/6a9951d) and then the [references](https://github.com/antimeme-ai/CAM_CoProcessor/commit/74d8070) were public before the physical evaluation. CPU and CUDA differed on 28 of 51,179,520 terminal tuples but agreed on all 408,200 learned messages. The CPU answers stand. See the [run journal](../../journal/0117_marks_release.md) for staging and checks.
- **Reproduction.** A [second P100 run](../../journal/0117_marks_release.md#a-clean-second-accelerator) repeated all 200 fits in 3,478.9 seconds after warmup. With the same update counts it reproduced every selected archive, price, comparison and intervention result. Regenerating the two paid banks with 13 workers produced byte-identical commands and trial records. This is a second execution on the same host and architecture.

The next useful version of this tool should distinguish predicting a transformation, discovering an informative action and being able to defend a declaration. A poor prediction can preserve a useful distinction. A perfectly calculated response to a poorly chosen set of actions can still miss the work.
