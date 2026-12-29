# 16 · Which part of the last piece should the tool remember?

**Keep the paid observations and their validity. Try learning which fact to retrieve for the next goal.** On the finite example below, the best bit to keep before seeing the goal supports 10 declarations in 16 trials. With the old evidence still available, one yes/no question chosen after seeing the goal supports 14. These methods have different storage costs. An explicit two-line choice rule attains the latter bound.

[Originals and exact revisions](../manifests/16_experience.tsv) · [Body and stock law](../../docs/DESIGN_SPEC.md#2-hidden-body-experiment) · [Declaration rule](../../docs/INTERVENTIONS.md#2--the-exhaustive-answer) · [Validity of old evidence](13_memory.md)

## A productive history and four fresh goals

Use the eight equally likely bodies on a 25 × 9 grid. On the first blank permit 7 on radius-two discs centered at (4,4) and (20,4). Require 1 at x = 4, 18 and 22 on row 4. All unspecified lower and upper bounds are zero. Pay for **three** interactions.

1. Dwell at (4,4) at D = 5. For (gain, lost depth) = (3,0), (3,1), (2,0), (2,1) the endpoint reads 5, 4, 3, 2.
2. Probe (4,2). Zero means narrow. A positive reading means wide.
3. At the same D, sweep (19,4) to (21,4) if narrow, otherwise dwell at (20,4). All eight finish. The second cut repeats the first depth reading on fresh material.

Repeat separately with both requests at D = 7. The readings become 7, 6, 4, 4. All eight again finish. The two histories cost the same interactions and remove different amounts of optional material, 564 and 858 units respectively summed over eight pieces. Freeze this old policy in every comparison. The last segment alone reveals radius. Test a reader of actions alone and one restricted to the first two interactions. To expose only radius, pass the probe's positivity, since its magnitude can also reveal response.

Reset stock to zero, keep the body and give **one** further interaction. The only permitted region is now the radius-two disc centered at (12,4), with constant upper bound U. *Tips* requires depth 1 at (10,4) and (14,4), U = 3. *Center 5* and *Center 6* require their named depth at (12,4), U equal to that depth. *Both* requires 6 at the two tips, U = 6. All other lower bounds are zero.

The observer receives exactly the indicated certified summary of the old history. Reconstruct the set of all possible bodies for that message, each on the fresh blank. Enforce admission for **every** member. Partition by the actual endpoint reading, then declare only in groups where every member conforms. Count declarations confirmed by independent surveys. Each column covers the same eight bodies.

| Old information available | Tips | Center 5 | Center 6 | Both |
| --- | ---: | ---: | ---: | ---: |
| None | 0 | 2 | 2 | 0 |
| Radius | 8 | 2 | 2 | 2 |
| Gain | 0 | 4 | 6 | 0 |
| Lost depth | 0 | 4 | 4 | 0 |
| D7 endpoint | 0 | 6 | 8 | 0 |
| D5 endpoint | 0 | 8 | 8 | 0 |
| D7 endpoint and radius | 8 | 6 | 8 | 8 |
| D5 endpoint and radius | 8 | 8 | 8 | 8 |

On Tips the narrow body needs a sweep. A wide body can dwell at the center. With the full prior, a center dwell at D = 3 physically succeeds four times yet permits **zero declarations**. Its endpoint cannot tell the observer which radius made it. On Center 6 both weak responses reach 6 at D = 10. On Center 5 they need 8 and 9 respectively. A D7 history sufficient for the first goal has permanently lost that distinction for the second.

## Exact check and a test for retrieval

I enumerated 685 segments × 16 depths. A probe cannot finish a fresh positive requirement on the last interaction. For each nonempty support H and fresh goal, maximize the following count over stop and legal cuts. On a blank each member produces a flat depth floor(g max(0,D−ℓ)/3) over the union of the integer-centered discs along the segment.

```text
discard a cut if any member exceeds U anywhere
for each distinct endpoint reading, form the group of members giving it
sum the sizes of groups with zero remaining work in every member
```

A separate count using bit masks for prohibited, completed and equal-reading members reproduced the table. For a fixed binary summary, add the two supports' maxima. The D5 history identifies every body, so consider all 127 nontrivial bipartitions. In [Body bit order](../../src/geometry.rs), enumerate masks 1 through 127 and their complements within 255. A constant message gives the reset row.

* The undominated (Tips, Center 6) counts are (0,6), (1,5), (3,4), (6,3), (8,2). If Tips has probability p independent of body, gain uniquely maximizes expected declarations below p = 1/3 and radius above it. At equality masks 14, 15 and 51 tie, ignoring bit polarity.
* At equal weights reset gives 2/16, the best fixed bit 10/16, goal-dependent retrieval 14/16 and full evidence 16/16. Ask about radius for Tips and gain for Center 6. The query must be selected **before** access to old evidence. Otherwise its identity can convey extra data. Keep query timing, message length, candidate availability and tie behavior free of unintended clues.
* For a declared possible radius replacement, expand each old member to both radii with unchanged response. For a possible response replacement, expand to all four responses with unchanged radius. Uniform independent redraws include staying put. With full D5 evidence the two conditions must reproduce the response-only and radius-only rows, respectively. If either property may have changed without a signal, propagate the union of permitted changes.

Run stale-memory negative controls in simulation. Trusting obsolete narrow reach on Tips can select the D = 3 sweep from x = 11 through 13. A newly wide (3,0) body returns the expected 3 **after** removing 30 protected units. A stale weak-gain bit on Center 6 can select a D = 10 dwell. A newly wide (3,0) body then exceeds the bound by 52 units, despite an immediately contradictory endpoint.

A learned reader can **select a question**. Have a separate exact process compute the answer and expand its support through the allowed changes. A predicted bit cannot remove possibilities from the safety check. Compare the explicit rule, reset, every fixed bit, a random question, full evidence and a reader trained with shuffled old histories. For a frozen reader, swap just one old property at a time in matched synthetic histories and score the resulting proposals against the true observer in replay. Charge rejected proposals and any fallback. Split by whole sequences, include changes of old policy, and report first-action decisions, declarations, physical successes, loss, interactions, bytes stored and bits transmitted separately. A gain over a fixed bit alone establishes the value of choosing a question late. Any result above the corresponding exhaustive ceiling warrants checking access and accounting.

## What the sources establish

**Memory for a predictor.** [LeMémoire, 16001](https://arxiv.org/abs/2611.38780v1), equations 3–6 and algorithm 1, stores executed state/action histories, next embeddings and residuals from a fixed reference predictor. A set reader produces a 16-dimensional dynamics code. The goal enters planning separately. Under fixed dynamics the rows survive episode resets. PushT with LeWM reports 72.3% out-of-range success, 59.8% with per-episode clearing and 72.2% with separate precollection (table 3). The last comparison adds a median 94% interaction cost across the fixed worlds (appendix E.3). After switches every 25 episodes, a 50-transition window gets 66.3% overall versus 56.8% with all memory, yet only 52.5% in episodes 0–4 (table 21). The real DROID evaluation measures rollout error. These results leave the first irreversible choice open.

[SPRII, 16002](https://arxiv.org/abs/2609.34604v1), §2 and figure 4, trains with related but separate histories, then varies one donor factor while keeping the recipient and actions fixed. Its PokeWorld table 53 gives a positive shuffled-minus-persistent error interval while the null-minus-persistent interval spans zero. Beating wrong memory can coexist with little gain over omitting it. [Smirnov et al., 16004](https://arxiv.org/abs/2610.32414v2), equations 1–2 and table 1, separate predictive information at fixed queries from what remains after visitation. Here endpoint prediction on any first fresh cut gets zero information from radius at fixed request and response. Radius can still decide whether the result covers both tips. Score spatial effects and decisions separately.

**How a reset is implemented.** [PhysiCalWorld, 16003](https://arxiv.org/abs/2610.30125v1), figure 2 and table 1, condenses a calibration clip to a token. On Reacher its DINO-WM variant and context prefix both give 61.3% planning success. In [16101, context.py](https://github.com/physical-world/physical-world-release/blob/554000bf1902ff42eb31730b659c2c4b4f560518/physicalworld/datasets/context.py), ContextSampler excludes the query episode and groups by physical condition. SameEpisodeContexts can also draw a later nonoverlapping span. Require the donor to have ended before this decision. [OpTTA, 16005](https://arxiv.org/abs/2610.35636v1), algorithm 1, adapts using observed prediction error and imagined goal cost. [16102, adapter.py](https://github.com/akshaymete/optta/blob/6b0ba9239359133f8c567d6f040ea4faceac961b/lewm/code/lewm_optta/adapter.py#L98-L103) restores parameters and clears the buffer. This is a within-task control. [VariBAD, 16007](https://arxiv.org/abs/1910.08348v2), figure 2 and §5, updates a latent belief from experience. Its [16104 wrapper](https://github.com/lmzintgraf/varibad/blob/57e1795be142ace52d0c353097acf193d9067200/environments/wrappers.py#L90-L139) distinguishes resetting state from resetting the underlying task. Here the goal and surface reset independently of body validity.

**What to learn.** [DREAM, 16008](https://arxiv.org/abs/2008.02790v4), algorithm 1 and figure 6, learns which exploration evidence identifies a task-relevant code. Its distraction ablation favors compression only in some tasks. [16105, main.py](https://github.com/ezliu/dream/blob/d52204c94067641df6e6649b19abb359b87ff028/main.py#L304-L316) disables training IDs at test and passes the exploration trajectory to the instruction episode. [UP-OSI, 16009](https://arxiv.org/abs/1702.02453v3), algorithm 2 and figure 5d, trains identification on trajectories induced by estimated parameters. The learned policy supplied true parameters loses to estimates outside training range. A policy given the truth and an exhaustively solved oracle are different controls.

[Liang et al., 16010](https://arxiv.org/abs/2006.01952v2), equations 1–2 and figure 4, optimize downstream regret. With six noisy lifts the pouring policy favors the relevant cup over a distractor. [ASID, 16011](https://arxiv.org/abs/2404.12308v2), equations 2–4 and table 1, uses sensitivity to choose experiments. Its sphere task reports 28% success with optimization-based identification versus 11% with the learned estimator. Here the exact partition supplies an inexpensive identification control. [IIDA, 16006](https://arxiv.org/abs/2203.05549v1), tables I–II, gives the transformer worse robot prediction MSE than averaging but higher sliding success. The reachable goals reuse earlier endpoints. In [16103, robot sampler](https://github.com/bennevans/iida/blob/583d0ae8fc6d7e063ad1a171e3cfef30340e9561/varyingsim/datasets/ur_robot_push_dataset.py), random context indices can include the query. Test strictly earlier, disjoint records and genuinely different goals.

**Missing evidence.** The [LeMémoire project](https://github.com/SadmanPinon/lememoire/tree/a02984f26ef24aa70160f82361946016337d3d75) contained the site and demonstrations at inspection. Seek reader code, ordered per-world episodes, reset schedules, memory substitutions and seed-level outcomes. The nine rows in 16103's `scripts/experiment_processing/success.csv` cover different objects from the ten in table II. Seek matched source and query trial IDs, split assignments, action selections and outcomes. Five downloaded code trees were inspected statically. The numerical examples above are independent finite calculations, with no transfer claim to hardware.
