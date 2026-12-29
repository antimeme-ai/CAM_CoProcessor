# Which two actions should the tool examine?

**A short rule matched exhaustive search on declared finishes.** It found all 3,412 attainable finishes across 17,280 simulated trials by examining two openings per state. It left more work unfinished overall. The best learned alternative was a direct pairwise ranking loss, averaging 3,286.2 finishes. Adding a predictive embedding of the next observer state to an ordinary value estimate gave 3,244.6. Keep JEPA experimental for this decision.

The explicit rule used hand analysis of the held geometries. Its success is specific to this catalogue. The [prediction](../reviews/04_search.md#is-there-room-to-beat-progress-and-information) and [implementation](https://github.com/antimeme-ai/CAM_CoProcessor/commit/d1acc96) were public before the first comparison. No result here establishes how to cut physical stock.

## What the tool could know

The tool starts each piece with eight possible bodies. They differ in radius, gain and lost motion. The unknown body remains fixed. Each possible body stays paired with the surface it would have made under the readings so far. A cut returns only its endpoint depth. A probe reads one site. Every request must meet every surviving upper bound. The tool can declare a finish only if every surviving explanation meets the goal. The evaluator then surveys the actual piece. A conforming piece may still have been impossible for the tool to certify.

The tool has **two physical interactions left**. The scorer sees a twelve-number state summary and nine first-effect features for every distinct admissible opening. It ranks the actions that receive more search. Given an opening, the planner predicts its possible readings, then finds the best last decision for each reading group. The chosen opening can be a probe. Stop is always free. Ties on declarations favor physical conformance, then less unfinished work, fewer interventions and less optional removal.

For every goal we start once on a blank and once after each of two different calibration dwells. Count all eight bodies under each protocol. This gives 24 trials in eight observer states per goal. Two additional protocols pay for a ring reading before the two remaining interactions. Those have a larger total measurement budget and are reported separately. See the [design](../INTERVENTIONS.md) and [fit and evaluation protocol](../INTERVENTION_PLAN.md).

## Why a smaller cut can win

In goal 1146 the tool has to reach depth 7 at a center and depth 1 at its left neighbor. No body is known. A first dwell at depth 7 often makes more progress than a dwell at 6. The distinction that counts is in what the reading leaves possible.

| First request | Possible readings | What the tool can do next | Declared finishes |
| --- | --- | --- | ---: |
| 7 | 7, 6, 4 | Finish on 7, ask for 8 on 6. On 4, both weak responses remain possible. Request 9 reaches 7 or 6. Request 10 could exceed the limit. | 6 / 8 |
| 6 | 6, 5, 4, 3 | Ask for 7, 8, 9 or 10 respectively. Each reading resolves exactly enough about the response to finish. | 8 / 8 |

Radius remains unknown in all four winning branches. Finishing does not require full system identification. Goal 942 illustrates the opposite limit. After a calibration reading of 5 the two radii are still live. Two dwells can produce readings (6,6) on either body. The wide piece meets the goal. The narrow one is short by 12 units. With no remaining measurement the tool cannot declare either piece finished.

## Inspect a decision

[Download the self-contained HTML](https://raw.githubusercontent.com/antimeme-ai/CAM_CoProcessor/main/docs/results/interventions/decisions.html) and open it locally, or use [the file in a checkout](interventions/decisions.html). It contains eight observer states and every distinct opening in each, with the actual evaluated choices and material history. Choose the proposal rule and how many openings it may examine. The replay body is hidden from the rule. Inspecting an alternative leaves the chosen action and the cost of the original search unchanged.

| Goal | Try this | What changes |
| --- | --- | --- |
| 1146 | Keep Joint and body 4. Compare search widths two and four. | Width two selects its second proposal. The fourth proposal gives a more useful reading and allows two additional declarations. |
| 1164 | Compare Progress and information with Full. | Both certify eight. Full spends 54 fewer optional units across the eight pieces. |
| 941 | With Joint at width two, change the body from 1 to 5. | The probe reads 0 or 5. The next cut changes from a sweep to a dwell. |
| 942 | Under Full inspect both surveys. | Both read 6 twice and keep mask 17. Only body 5 passes. Neither piece can be declared complete. |
| 1461 | Compare Joint at width two with Full. | Both use the extra paid probe history. The two sweeps share seven sites and the two dwells share two. |
| 901 | Compare Joint with Progress and information, then inspect #2003. | At width two the explicit rule gains a declaration. On #2003 bodies 2 and 5 both read 3 last. Their first readings lead to different continuations. |
| 1326 | Compare Joint and Direct at width two. | Joint gains one declaration. Full can certify two. |
| 916 | With body 5 inspect #2695 and #2690 under Full. | Both read (4,4). The first ends at mask 17 and the second at mask 16. The same physical pass becomes certifiable. |

The first five cases were [chosen by hand](../DECISION_VIEW.md). The last three are the first strict differences in primary generator order, at width two and seed 11. Joint trailed Progress and information in 63 of 5,760 states. It beat Direct in three and trailed Direct in eight. These are examples selected to explain a difference. Use the complete comparisons below to judge performance.

The browser displays recorded ranks, decisions, continuations, grids and observation groups. Native Joint at width two and Full have separate execution passes. The other rankings were reconstructed against the exhaustive audit. Counts for omitted alternatives are evaluator information. See the [compilation checks](../DECISION_VIEW_PLAN.md).

## What the rankings bought

We fit on families 1–5, totaling 900 goals. The other four families supplied 720 distinct goals. All histories of a goal stayed together. These families share the same response law and many subproblems. Repeated decisions and five training seeds are not new physical experiments. Counts for learned methods are means over seeds. Uniform is the exact expectation over subsets of distinct openings. Higher counts are better.

| Opening order | One examined | Two examined | Four examined | Coverage with two on states where it matters |
| --- | ---: | ---: | ---: | ---: |
| Full reference | 3,412 | 3,412 | 3,412 | 100% |
| Progress and information | 2,800 | 3,412 | 3,412 | 100% |
| Cut and probe | 2,800 | 3,270 | 3,278 | 93.46% |
| Immediate progress | 2,800 | 2,802 | 2,824 | 70.38% |
| Separation | 2,228 | 3,026 | 3,106 | 75.38% |
| Connected | 2,900 | 2,934 | 2,954 | 75.96% |
| Uniform | 1,138.5 | 1,499.0 | 1,987.9 | 24.47% |
| Direct value | 3,251.2 | 3,270.4 | 3,314.6 | 86.72% |
| Pairwise ranking | 3,209.2 | 3,286.2 | 3,365.4 | 93.77% |
| Joint | 3,208.4 | 3,244.6 | 3,299.8 | 84.84% |
| Raw successor | 3,202.2 | 3,242.4 | 3,292.0 | 85.15% |
| Frozen target encoder | 3,204.6 | 3,241.0 | 3,293.4 | 84.51% |
| Joint without reading | 3,219.6 | 3,248.8 | 3,297.0 | 85.17% |
| Shuffled successors | 3,200.2 | 3,232.6 | 3,285.2 | 83.16% |

Full always examines every representative. The [complete table](interventions/summary.tsv) also includes constant order, Dual and the completion certificate. The latter two do extra work before ranking. At width two they yielded 2,919 and 3,261 declarations respectively.

**The denominator matters.** Even exhaustive search could declare no successes in states accounting for 12,616 of 17,280 trials. Opening declaration counts varied in 1,316 states accounting for 4,160 trials. The final column weights each such state by the number of bodies it represents and credits any opening tying the best declaration count. Joint covered 96.35% of all trials and only 84.84% of this subset. See the [conditional comparisons](interventions/subsets.tsv).

### What the explicit rule does

1. Examine the cut giving the largest total immediate reduction in required work.
2. With one unfinished patch, examine the best separating probe when available. Otherwise favor an opening that distinguishes many pairs of bodies. With two unfinished patches, first favor leaving only one patch for the final cut in as many bodies as possible, then favor separation. Break that tie by useful progress.
3. Pick among these openings and free stop using the exact observation-dependent last choice.

The rule and Cut and probe differ by **142 pieces**, all in family 7. The [review](../reviews/05_metrics.md) predicted this gap by hand. A small required change on the second patch can reveal the response needed to work on the first. Spending a whole interaction on a pure measurement would then leave two patches to work in one cut.

### Which distinction did prediction learn?

The common student has 789 parameters. For Joint, a training-only predictor receives its four bottleneck coordinates and a hypothetical reading. It predicts the detached moving-average encoding of the corresponding updated public belief. Branch masses sum to one per candidate. At inference only the student ranks. The exact observer and planner supply the physical predictions and authorization.

| Seed | 11 | 23 | 37 | 53 | 71 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct | 3,325 | 3,186 | 3,328 | 3,317 | 3,196 |
| Joint | 3,315 | 3,178 | 3,304 | 3,278 | 3,148 |
| Raw | 3,290 | 3,158 | 3,267 | 3,298 | 3,199 |

Joint trailed Direct in every paired seed and every held family. It averaged 2.2 more finishes than Raw, with variation much larger than that difference. Masking the predicted branch's reading during fitting improved the mean by 4.2. The joint teacher had mean effective rank 5.41 on its 12 coordinates. Variance alone cannot show that a model kept information useful to control. See the [diagnostics](interventions/diagnostics.tsv), [paired breakdown](interventions/breakdown.tsv) and [decision gate](interventions/gate.tsv). All 35 fits completed and no replay discrepancy occurred.

Compared with Direct, Joint changed the two proposals on states representing 4,996 trials on average. It changed the actual opening on 3,498.4. In states representing 28.8 trials it gained declarations, and in states representing 106 it lost declarations. The net was 25.8 fewer accepted pieces. A changed action is weak evidence of a benefit.

An [independent reconstruction of all 35 students](../reviews/06_held_learning.md) matched the 75,707,660 saved predictions and 554,400 shortlists. Omitting one seed at a time changes Joint's mean advantage over Raw from as little as −6.5 to as much as +15.5 declarations. Across the primary trials, 40.91% of Joint's scores fall outside the unit interval when weighted as in the error calculation. Scores serve to order actions. Treating them as probabilities would mislead the tool.

**Which choice changed?** Eleven states had seeds favoring each learner in the Joint versus Direct comparison. The first, goal 956 on a blank, has 49 distinct openings. Only the depth-7 sweep from (12,4) to (14,4) allows any declaration. On readings 7 or 6 it leaves time to probe (12,2). That certifies two wide bodies in total. With seed 11, Direct ranks the sweep first and Joint ranks it third. With seed 53, Direct ranks it fourth and Joint ranks it first. Even though Direct has lower mean squared error over those openings at seed 53, it spends the two chances on choices that certify nothing. This example was selected after observing the outcomes.

### Search, work and material

Across the 5,760 primary observer states, the explicit rule expanded 11,520 of the 243,684 distinct openings. It considered 17,742 reading groups versus 349,260 for full search. The legal second catalogues contained 16,523,378 and 331,485,089 requests respectively. These counts include whole ranges ruled out analytically. Neither count measures CPU time.

| Method at width two | Declarations | Conforming surveys | Mean W | Interactions after calibration | Mean optional removal |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full | 3,412 | 6,802 | 13.75 | 1.94 | 135.21 |
| Progress and information | 3,412 | 6,802 | 15.24 | 1.87 | 139.04 |
| Cut and probe | 3,270 | 6,452 | 13.84 | 1.94 | 133.73 |
| Pairwise ranking | 3,286.2 | 6,680 | 15.18 | 1.88 | 148.18 |
| Joint | 3,244.6 | 6,583 | 16.14 | 1.87 | 141.86 |

Every piece had one final survey. These simulated trials had zero protected removal given stationary bodies, complete support and exact readings. [Changing a body without notice](body.md) can break that result. W and optional removal sum abstract depth over cells. Optional removal includes all 453,600 units spent on prior calibration across the primary trials. Equal finish counts can conceal differences in material and time.

All 25,788 extra units of remaining work under the explicit rule came from 740 observer states in which no declaration was attainable. Across the 1,532 states admitting at least one declaration, both methods left 10,123 units of work and spent 8,756 interventions including 1,752 probes. The explicit rule removed an extra 1,332 permitted units on 22 of those states. In goal 1164 it asks for depth 5 on the second patch. Depth 4 gives less information but still permits every finish while saving 54 units across the eight possible bodies.

A [separate simulation](../reviews/06_held_search.md) checked every opening on every live body. The explicit rule and Full agreed on the identity of **each** passing and declared piece. Of the 6,802 physically conforming pieces, 3,390 remain unconfirmed. Revealing the body for free would allow 11,772 finishes in two interactions. This upper bound follows from the paid depth-5 witness and ring history, which identifies the body without changing either work patch.

With the extra paid ring measurement, 7,740 of 11,520 trials could be declared. The explicit two-choice rule reached that count, as did Connected examining only one opening. Joint averaged 7,731.2. These protocols start with a different information state and a larger overall budget.

## Reproduce

Use the release build and Python with [NumPy](../../requirements.txt). No third-party data or trained weights are needed for fitting. The first comparison used seven Python fitting processes and 12 Rust workers. For a smaller memory footprint reduce both settings. A single fitting process reads both training and scoring arrays. The final command retains the working arrays for inspection.

```sh
cargo build --release
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CAM_THREADS=12
python3 -m scripts.interventions --small --jobs 2
python3 -m scripts.interventions --check-fit
python3 -m scripts.interventions --jobs 7 --keep-arrays
```

To rebuild the inspection from the retained arrays, use the directory printed by the last command. The compiler checks both strata, every displayed model’s saved predictions and both execution passes. It writes a new file outside the run. The browser test is optional and uses Playwright and Chromium.

```sh
python3 -m scripts.interventions.view --run outputs/interventions/test --out outputs/decisions.html
uv run --with playwright --no-project python tests/browser_decisions.py outputs/decisions.html
```

To run the same student inside the tool without training, use the [seed 11 Joint student](interventions/1311.bin) from this synthetic study. The following two commands write compact evaluator records to local binary files. The [format](../INTERVENTION_PLAN.md#7--exact-file-and-replay-contracts-after-review) describes the body words.

```sh
target/release/cam-rank play test docs/results/interventions/1311.bin > joint.bin
target/release/cam-rank full test > full.bin
```

The first end-to-end comparison took 223 s on the development host. With the same 12-worker configuration across both strata, the live Joint pass took 1.97 s versus 19.89 s for full search, each including verification of its own winner. The restricted method lost 97 primary declarations at seed 11. The evaluation separately checked all 3,032,224 forced opening–body replays across 15,840 states. Descriptive timing is specific to this implementation and batch. The explicit rule's cost in the [effort table](interventions/effort.tsv) is computed from its selected branches. It had no independent wall-time pass here.

## Reading the evidence

- [Support](interventions/support.tsv) records masses, openings and replays by history. [Collisions](interventions/collisions.tsv) counts identical numerical scorer inputs with contradictory labels. There were none within the combined test fold. The [fitting fold](../../journal/0033_scoring.md) contained such collisions.
- [Headroom](interventions/headroom.tsv) reports opportunities to improve on the two explicit challengers. [Disagreements](interventions/disagreements.tsv) lists selected width-two differences on states with at least one achievable declaration. In that table `probe` means Cut and probe. Learned columns use seed 11. Canonical code zero is stop.
- [Ordering](interventions/ordering.tsv) compares each learned reference with Joint using the same seed. Groups 0–3 are all, singleton, multiple bodies and possible split. Improved and worsened masses include every trial in the affected state. The final column gives the actual change in declarations.
- In the tables stratum 0 is primary and 1 is the extra paid ring protocols. Seed 0 denotes an average or a deterministic rule. Family 0 and history −1 denote all members of that category. An empty subset has no defined rate.
