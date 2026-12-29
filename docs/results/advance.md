# Three bits about the next piece

**Changing the tolerance on a future piece can make a calibration mark worth more than a productive cut now.** An explicit calculation with the geometry recovered **98.75%** of the available improvement over the best blind plan. A model trained with a joint predictive embedding objective recovered **9.91%**. Direct training recovered **10.41%**. Keep the explicit method as the reference for this simulator. The predictive objective did not meet the [conditions for promotion](advance/comparison/1/gates.tsv).

These are simulated outcomes under a stationary body and a short action budget. Each result depends on the specified stock, response and observation laws. No model in this experiment controls equipment.

## A case you can run

[Open the guide to the live workbench](../WORKBENCH_RUN.md) to change the limits, hold the message fixed and follow each observation.

A has two chances to act. It can mark a witness at depth five and measure how far the mark extends. This identifies the tool completely but leaves A unfinished. Alternatively it can work at depth three on the part and probe the edge of that mark. One of eight bodies then finishes A. A few possible bodies still look alike. Whether that matters depends on the **next** piece.

Exchange two upper bounds on B at (20, 4) and (23, 4). The required work stays fixed. The following totals count accepted A + accepted B over the same eight tool bodies.

| Decision on A 3921 | B 4517 | B 4518 |
| --- | ---: | ---: |
| 000 · Identify the body | **0 + 8** | 0 + 8 |
| 001 · Work and measure | 1 + 6 | **1 + 8** |

The saved Joint student sends 000 then 001. Try body 3 on both jobs.

```sh
cargo build --release --bin cam-advance
target/release/cam-advance demo docs/results/advance/311.bin 3921 4517 3
target/release/cam-advance demo docs/results/advance/311.bin 3921 4518 3
```

Pinning 001 would leave bodies 2 and 3 indistinguishable after the probe. On B 4517 their first working strokes would both return 2. Body 3 would miss two units of work. The cap move on 4518 makes a deeper first contact legal. That contact returns 3 or 2, resolving the ambiguity while doing useful work. Body 3 can now finish. [Inspect the native histories](advance/replay/trials.tsv) or [compare the four cases](../../papers/frumentarii/25_counterfactual.md).

## What the tool could know

Each of 576 first goals A was paired with each of 1,152 future goals B. The two blanks share one unknown tool. Each allows two interactions. Only a three-bit message computed from B's requirements reaches the A planner. That message must serve **every** A. At the handoff the tool retains all bodies compatible with the paid readings. B gets its full goal, a blank surface and two fresh interactions. An accepted piece requires a declaration by the tool and a passing survey. A passing survey alone earns nothing.

One message selects a row of twelve costs for leaving specific groups of bodies indistinguishable. A chooses a branching plan using these costs, including the option to stop. B uses exhaustive local planning on its surviving possibilities. The [design](../ADVANCE.md) explains why twelve costs suffice here and why measuring more is sometimes worse. All arms use the same physical commitment checks.

We chose parameters on separate fitting and tuning families. We published the [ordinary forecasts](https://github.com/antimeme-ai/CAM_CoProcessor/commit/2685853f615a4d9f80ec546e3e0a9b8ed6965449), [explicit disconnected calculation](https://github.com/antimeme-ai/CAM_CoProcessor/commit/28cf436b8a6f9224c9b620e86a0884c9a0ca27c8) and [scorer](https://github.com/antimeme-ai/CAM_CoProcessor/commit/06068787c8fb4d062aeff5e4849406bf5360840c) before generating any held outcomes. The comparison includes 663,552 ordered pairs, 5,308,416 two-piece trials and **10,616,832 pieces per method**. The 1,152 B goals form 288 groups of four related variations. Repeating each B across many As supplies decision contexts, without increasing the number of independent future goals.

## Where the gain came from

The best common A policy for the evaluation mix earns 5,664,396. This is a strong hindsight baseline. Perfectly assigning one fitted code to each B earns 5,720,188. The difference is **55,792**. Recovery divides the gain over the former by this difference. The unrestricted planner knows the entire future goal. It can earn another 72. [All 97 methods](advance/comparison/1/summary.tsv) include paid work, probe counts, survey passes, double successes and remaining material.

| Approach | Accepted A | Accepted B | Total | Recovery |
| --- | ---: | ---: | ---: | ---: |
| Optimize A, carry evidence | 1,797,120 | 2,760,788 | 4,557,908 | |
| Always identify at depth five | 0 | 4,355,712 | 4,355,712 | |
| Mean fitting prices | 1,714,176 | 3,934,032 | 5,648,208 | |
| Best blind plan | 1,795,968 | 3,868,428 | 5,664,396 | 0% |
| Earlier seven-way rule, refitted prices | 1,720,848 | 3,996,500 | 5,717,348 | 94.91% |
| Nearest full geometry | 1,684,888 | 3,992,316 | 5,677,204 | 22.96% |
| Nearest attained-depth features | 1,697,776 | 3,994,388 | 5,692,164 | 49.77% |
| **Explicit hybrid** | **1,721,712** | **3,997,780** | **5,719,492** | **98.75%** |
| Best fitted code per B | 1,721,888 | 3,998,300 | 5,720,188 | 100% |
| Full advance planning | 1,722,992 | 3,997,268 | 5,720,260 | |

The hybrid gave up **74,256 accepted first pieces** relative to the blind policy and gained **129,352 second pieces**. It finished both pieces on 1,108,916 bodies across pairs, against 1,073,796 for blind. The hybrid improved on blind on 46,952 pairs and lost on 72. Giving less weight to congruent work shapes retained the ordering, with 8.62348 accepted pieces per eight-body pair for the hybrid, 8.55046 for Joint and 8.54140 for blind.

The [topology split](advance/comparison/1/groups.tsv) explains the scale of the result. When the two work patches are disconnected, finishing takes at least one action on each. A specialized solver computes the future cost of ambiguity from which markers each fresh stroke can cover and what response it would reveal. Its results equaled exhaustive search on all 21 supports for all 600 disconnected Bs, including the 24 depth challenges. On the 576 ordinary disconnected goals, projection to three bits lost **zero** declarations. This calculation uses detailed knowledge of the law. On a connected patch the first mark can change what a later contact does. Here the hybrid uses the nearest fitting example in attained-depth features. Its 696 losses to the best code and the table's 72 losses to full planning all occurred on connected goals.

[The price errors](advance/diagnostics/costs.tsv) tell a different story. The hybrid estimated the twelve costs exactly on 1,068 of 1,152 goals. Its mean absolute error per cost rose from 0.050 to 0.507 when replacing the forecast by the implied dictionary row. Yet sending all twelve estimates directly yielded **5,707,256**, losing 12,236 to the three-bit hybrid. Projecting through the fitting A population removed some costly errors. The experiment gives no general preference for a narrow channel.

## Did Joint learn the intervention?

We compared five paired starts per method. Joint used the same direct supervision and encoder, plus a training task predicting how an edit and a hypothetical first contact change what a second contact could do. A raw predictive control received the same questions. The training-only heads were removed. The [individual fits](advance/training/selected.tsv), [mean contrasts](advance/comparison/1/contrasts.tsv) and [learning audit](../reviews/30_learning.md) preserve failures, other controls and sensitivity to omitting a seed.

| Method | Mean accepted | Recovery | Both optima on strict moves¹ |
| --- | ---: | ---: | ---: |
| Direct | 5,670,205.2 | 10.41% | 0% |
| Price regression | 5,666,360.6 | 3.52% | 8.95% |
| Joint | 5,669,927.4 | 9.91% | 0.64% |
| Raw | 5,669,704.6 | 9.51% | 0% |
| Full raw | 5,670,266.8 | 10.52% | 0% |
| Shuffled targets | 5,670,315.0 | 10.61% | 0.16% |
| Longer Direct | 5,671,202.4 | 12.20% | 4.15% |
| Explicit hybrid | 5,719,492 | 98.75% | 85.71% |

¹ On each edge a single cap moves between two sites. A strict move requires a different A plan to attain both exact optima. On these jobs every strict plan change also required changing the opening. The rate gives each eligible parent equal weight. Only 88 of 1,152 edges, in 42 parents, had any strict case. The hybrid recovered 2,456 of 2,468 individual cases. The twelve misses were concentrated on six parents. Sending its estimates without projection recovered all strict cases while hurting the overall score.

- Joint trailed Direct by 277.8 and beat Raw by 222.8. It beat Direct on two paired starts and one B family, Raw on three starts and two families. Removing seed 53 changes the mean difference against Raw to −47.75. Joint failed the required four-start and two-family comparisons and the half-gain threshold. Its assignment advantage over exchange was positive but only 0.000176 accepted pieces per endpoint.
- Joint's strict successes came from just two starts on two edges of parent 4517. A shuffled control also recovered one. In the [fitting diagnostics](advance/diagnostics/diagnostics.tsv), the four-dimensional Joint predictor had mean effective ranks of 1.01 before contact and 1.01 after the hypothetical reading. The corresponding target ranks were 1.02 and 1.18. The mixed prediction's mean within-question variance across readings was 0.000294 per coordinate, compared with 0.03888 for its learned target. Dispersion alone did not guarantee informative dimensions.
- Of the held goals, 29 As had a declaration menu absent from earlier, fitting and tuning data. Twelve Bs had a new price profile. Every new B shared some optimum with at least one old price on every A, allowing a different common plan per A. On the 348 [jointly new pairs](advance/diagnostics/profiles.tsv), Joint, Direct and Raw tied at 11.1954 with equal weight per eligible B parent. The hybrid matched the privileged 11.6858. There is no evidence here of a learned advantage on unseen combinations.

**An after-the-fact check.** Requiring one common code across all four siblings of each parent would score 5,715,876 with hindsight. Permitting different codes buys just 4,312 more. The [246 parents where one code already suffices](advance/diagnostics/parents.tsv) account for 90.3% of Joint's 50,260.6 lost declarations relative to the best code. Insensitivity to local edits cannot explain most of the gap. A useful next test should separately measure the representation of whole patches and the value of the individual edit.

## How many messages would suffice?

The trained eight-slot dictionary used seven slots. Every one of the 72 missed declarations occurred on first job **4331**. On a particular pair, at least one active row always produced an optimal A plan. Choosing that row separately for each A would give the encoder access to information outside the experiment. With B 3957, for example, code 2 earns four across bodies on A 4331. Code 0 earns five. Across all As on this B, code 2 earns 3,291 against code 0's 3,218. [See the physical accounting](../reviews/30_physical.md).

The following are **retrospective bounds**, obtained after observing outcomes. They say what advance information is sufficient for the primary objective on these finite job sets. They do not give an encoder for unseen work.

| Same 576 As | Least messages for no loss | Least declarations lost with one fewer |
| --- | ---: | ---: |
| 1,152 ordinary Bs | 8 | 18 |
| Also include the 24 uniform-depth Bs | 9 | 12 |

For the [eight ordinary Bs](advance/bandwidth/1/nodes.tsv) in a conflict set, every pair has some A with disjoint optimal plan sets. Each needs its own message. A matching [eight-row assignment](advance/bandwidth/1/assignment.tsv) attains all optima. With the extra Bs, [nine mutually conflicting jobs](advance/bandwidth/6/witness.tsv) rule out every fixed three-bit code independent of A. The different losses in the last column compare different message budgets. [Study 24](../../papers/frumentarii/24_bandwidth.md) gives the constructions and [numerical bounds](advance/limits/lower6.tsv).

## Two physical changes

**Reduce the diagnostic allowance.** Lower only the ceiling on the witness, from seven to four. On the 96 matched As the best possible result fell from 954,274 to 939,274. The first job can no longer identify all eight bodies. The old projection of true prices lost 198 to the best available code on this population. Retaining fitting ties cost zero. At fixed B 4509, one learned message actually beat the true-price projection by 28. The [signed prediction effect](advance/comparison/3/summary.tsv) can be favorable even with imperfect predictions.

**Raise the required depth from 15 to 16.** On A 4699 with B 6001, the exact opening earns five first pieces and four second pieces. At 16 on B 6002 only two bodies could finish B even with perfect information. The optimal plan switches to eight first pieces and zero second pieces. The fitted table keeps the old opening and earns five plus two. On the twelve jobs at 15, the hybrid matches the exact 43,236. At 16 it earns 31,296 against 31,362. Sending the full prices earns all 31,362.

On six of those Bs it costs two to leave bodies 1 and 5 indistinguishable, and zero to leave 2 and 6 indistinguishable. Every earlier, fitting and tuning price equates these two costs. Even a convex mixture of those prices must lose at least 60 declarations with the physical tie rule. If the common cost is at most one, 71 A jobs each lose at least one per affected B. Above one, ten A jobs each lose at least one. A fitting-price mixture [attains the bound](advance/limits/symmetry.tsv). The [two sets of As](advance/limits/sides.tsv) show why providing independent price coordinates matters.

## Scope and reproducibility

An [independent physical replay](../reviews/30_physical.md) checked 289,176 held bank trials and 546,895 paid actions, with no protected loss or false declaration. There were 24,476 survey passes without a declaration among these cached alternatives. A silent body change can still defeat the observation model, as shown in the [replacement experiment](experience.md). A rigid simulated response and a two-action memory are substantial limits.

A separate public checkout reproduced all 170 fits, all ordinary and hybrid forecasts, all three held banks and 553 numerical score files byte for byte. The native seed 11 implementation agreed on 4,359 message checks, every candidate A price and 224 complete live pairs. [Run the study](../ADVANCE_RUN.md), [read the tables](advance/README.md) or inspect the [code](../../scripts/advance/).
