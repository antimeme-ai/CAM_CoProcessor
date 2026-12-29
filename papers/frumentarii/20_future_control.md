# 20 · What is an observation worth on another blank?

**Predict how many declarations uncertainty costs on the next goal. Let the existing planner decide how much current work to exchange for that information.** For the [paired experiment](../../docs/EXPERIENCE.md#3--earn-memory-through-work) I find just twelve independent quantities that can affect comparisons of first-piece trees through their future declaration counts. Predicting them is a small, falsifiable job for a control component. The physical limits, admissible actions, information update and final declaration remain with the tool.

In the [measured comparison](../../docs/results/experience.md#what-paid-for-the-improvement), planning both jobs earned 7,386 more accepted pieces than a fitted mean across 8,294,400 pieces. Using the retrospective mix of goals recovers 166 of those. Planning both improves on that blind optimum in only 5,480 of 518,400 ordered pairs. A learner with access to the next goal should have to demonstrate the value of that access. This catalogue is familiar. The examples below are development checks.

## Remove the part no decision can change

Use the declaration component of the fresh-blank Full outcome, denoted by D(B,M). It already sums over every live body in M. Define

```text
H(B,M) = sum over i in M of D(B,{i}) − D(B,M)
```

H is the number of declarations foregone by having to act before the body is fully known. It is zero on singletons. It lies between zero and the size of M. For disjoint supports U,V, H(U ∪ V) ≥ H(U) + H(V) at the same goal. Separate planners can always follow the common admissible tree or finish earlier. I checked this inequality on all disjoint nonempty subsets for the 900 fitting goals in the [cell table](../../docs/EXPERIENCE_RUN.md#one-diagnostic-and-one-new-piece). It concerns the primary count. Optional removal need not follow this ordering.

Every complete first-piece policy partitions the starting bodies into terminal supports, including stops. Hence its primary value is

```text
declarations on A + sum of all singleton D on B − sum of H(B,M) over the leaves
```

The singleton term cancels, including within each first-reading group. More generally, adding any fixed per-body vector summed over a leaf to its future key preserves every comparison, including ties. Use the same shifts on all alternatives. The singleton outcomes themselves need never be supplied to the student at inference. In contrast, the relative price of B versus A matters.

**Direct test.** I repriced the [Rust frontier](../../src/search/cross.rs) on the Cartesian square of fitting goals 1, 2, 3, 4, 5, 12, 43, 142, 181, 191, 193, 201, 245, 365, 385, 611, 721, 762, 803 and 899. For each B I solved its exact required blank starts. I replayed changed trees on all bodies and scored them with the original B prices.

| Substitute in the price for selecting A | Changed openings / 400 | Pairs losing declarations |
| --- | ---: | ---: |
| Add the numerical mask to both D and W, a sum of powers of two | 0 | 0 |
| Replace D by the size of M minus H | 0 | 0 |
| Add one declaration per nonempty leaf | 200 | 60 |
| Double all B prices alone | 50 | 41 |
| Double the A weight alone | 12 | 10 |

Both invariant substitutions preserved complete trees. On 2 → 2 the leaf bonus changes opening 2003 to 3317, from 2 + 8 to 0 + 8 acceptances. The old leaves 17, 34, 68, 136 receive four bonuses. The new eight singletons receive eight. On 1 → 5 doubling B alone changes 8 + 0 to 0 + 4. A normalized embedding or a ranking of future values alone can miss this exchange rate.

### Why twelve suffice

Across all 900 fitting A frontiers the union of possible B supports was the eight singletons and thirteen other masks. Masks 6 and 96 always occur together. To check this with the existing maximizer, price each leaf at

```text
9 × (size of M ± (indicator M=6 − indicator M=96))
```

Set all other future fields to zero. Both maxima were at most 80 on every fitting A. Any imbalance on any available tree would earn at least 81 for one sign because A contributes 0 through 8. Therefore predict H(6)+H(96) jointly and H on each of 12, 17, 34, 68, 102, 136, 192, 196, 204, 238 and 255.

These twelve directions are necessary to specify **all linear differences** between trees for arbitrary future prices on these menus. Here is a witness for independence. On A=899 assign 20 to each singleton, zero elsewhere, then override one requested support with 500. With no override the selected tree gives all singletons. For each of the listed masks except 12, overriding it gives that mask and only singletons elsewhere. Overriding 12 gives 12 and 192. Overriding 6 gives 6 and 96. Subtract the already isolated 192 direction. This argument leaves open a smaller representation for choosing just one optimal policy on these shapes. Recompute the support and contrast tests if the horizon, sensing law or goal family changes.

## Same readings, opposite use

Try `target/release/cam-life trace 2 2 2` and `target/release/cam-life trace 2 191 2`. Both open A at (12,4), depth 3. Reading 2 leaves support 102. One slot remains. Neither choice below can finish A on this branch. Each produces two equally sized groups.

| Next B | D on 255 | D on 102 | Learn radius, probe (12,2), D on 6 + 96 | Learn response, dwell (20,4) at 4, D on 34 + 68 |
| --- | ---: | ---: | ---: | ---: |
| 2 | 2 | 2 | 1 + 1 | **2 + 2** |
| 191 | 2 | 2 | **2 + 2** | 1 + 1 |
| 3 | 0 | 0 | **1 + 1** | 0 + 0 |

All three give one declaration on every singleton. The first two also agree on both unsplit counts. Another failure of compression occurs on goals 1 and 4. Every singleton and every pair earns all possible declarations on both goals, yet the eight-body totals are 8 and 6. A sum of pairwise penalties cannot express this difference.

**How much does a perfect sensor forecast tell us?** I grouped 44,100 fitting executions from `runs.tsv`, history 0 and local policy 1, into 900 goals × 21 reachable masks. Within each mask, sort the multiset of ordered (reading, surviving mask) sequences, one sequence per physical body. Keep sequence length, including genuine zero readings. The vector of these multisets across masks is one profile per goal.

- There are 165 distinct profiles. Of these, 57 contain more than one twelve-component H profile. **Ten contain opposite strict preferences** between the two displayed splits.
- Goals 2 and 3 share this entire sensor profile. At mask 34 even the commands agree. Codes 2688 and 2743 each read 3 and leave 34. Goal 2 needs the second center. Goal 3 needs its right tip. On goal 3 only the wide member passes and neither declares. On goal 2 both declare.
- Including both optimal command codes gives 670 profiles with no observed within-profile H disagreement. Command selection conveys privileged solver information. A teacher using it must be compared to direct imitation on those same labels.

The multisets describe what would be observed **under Full on B**. They cannot be supplied before deciding A. Equal sensor histories need different interpretations given the required shape. This makes an auxiliary forecast plausible and tests a concrete limitation of using it as the sole representation.

## Closest evidence and implementation details

**Policy-conditioned prediction.** [TD-JEPA, 20001](https://arxiv.org/abs/2510.00739v1), Eqs. 5–9 and Algorithm 1, connects prediction of features under a policy to successor features. The predictor receives an encoded state, action and policy vector. Its target is a feature of the next state plus a discounted prediction under the next policy action. The asymmetric version trains a second forward predictor with state and task encoders interchanged. The [20101 update](https://github.com/facebookresearch/td_jepa/blob/840a745455a124f04a58ae7ee31d7d5054e381f5/metamotivo/agents/td_jepa/agent.py#L288-L346) stops gradients through targets, sums squared residuals over features and regularizes both online encodings. The [symmetric arm](https://github.com/facebookresearch/td_jepa/blob/840a745455a124f04a58ae7ee31d7d5054e381f5/metamotivo/agents/td_jepa/agent.py#L369-L414) shares an encoder. Figure 3 compares this change separately from predicting trajectories of the behavior policy.

The test interface matters. The [OGBench launcher](https://github.com/facebookresearch/td_jepa/blob/840a745455a124f04a58ae7ee31d7d5054e381f5/scripts/train/proprio/launch_td_jepa_ogbench.py#L164-L174) asks for 10,000 inference samples. The [evaluator](https://github.com/facebookresearch/td_jepa/blob/840a745455a124f04a58ae7ee31d7d5054e381f5/metamotivo/evaluations/ogbench.py#L90-L110) relabels replay physics and actions under the task. The [model](https://github.com/facebookresearch/td_jepa/blob/840a745455a124f04a58ae7ee31d7d5054e381f5/metamotivo/agents/td_jepa/model.py#L159-L165) fits the task vector by least squares. Reward-free pretraining can coexist with considerable task-specific evidence at evaluation. Requiring solutions on the next blank to infer its task code would spend the computation the tool hopes to save.

**Matched ablations.** [TwinJEPA, 20002](https://arxiv.org/abs/2610.02922v1), §§3.1–3.2, matches nearby states with different actions, chooses a relabeled goal with large reward contrast and drops near ties. Its comparative heads omit the goal latent. Table 1 reports a mean AntMaze gain of 2.3 percentage points across ten matched seeds, interval −2.8 to +7.8. In Table 8 the preference-only arm beats the combined arm on medium navigation and loses on medium stitching. Here use exact common prefixes and give the comparator the actual B geometry. Otherwise 2 versus 191 induces contradictory labels. [Sparse-TD-JEPA, 20003](https://arxiv.org/abs/2610.14400v1), Eqs. 5–6, penalizes the L1 norm of projected task vectors. Its OGBench average rises from 38.0 to 48.4, but Appendix D picks the best final grid point separately for each seed. Use one setting selected on fitting families, and separate any regularizer from the prediction objective.

**Explicit alternatives.** [Universal value functions, 20011](https://proceedings.mlr.press/v37/schaul15.html), Figs. 1 and 5–6, compare direct fitting and factorizing a sparse state-by-goal table. Policy quality saturates before prediction error. [Universal successor features, 20005](https://arxiv.org/abs/1812.07626v1), Eq. 3, distinguish the policy being evaluated from the reward pricing it. [Successor feature sets, 20006](https://arxiv.org/abs/2103.02650v2), §§5–9, recurse over observation-dependent policy trees, including partial observability. Here each complete A tree already provides exact features, its local score and an indicator for each terminal support. The B prices are their coefficients. This linear decomposition holds at the boundary. Transferring a B action tree itself between goals can be illegal because changing an upper band changes admissibility.

**Learning from incomplete choices.** [ICVF, 20004](https://arxiv.org/abs/2304.04782v1), Eq. 1 and Algorithm 1, predicts visitation of an outcome under a separate intention. The [20102 sampler](https://github.com/dibyaghosh/icvf_release/blob/7254554937bb57ba497be3fdba76c9ad0139952d/src/gc_dataset.py#L100-L130) distinguishes outcome and intended-goal indices. The [loss](https://github.com/dibyaghosh/icvf_release/blob/7254554937bb57ba497be3fdba76c9ad0139952d/src/icvf_learner.py#L21-L68) weights a stopped temporal target by advantage under the intention. Its no-intent switch also zeros that advantage. In this experiment removing B should leave sampling and weights unchanged. [USHER, 20008](https://arxiv.org/abs/2207.01115v1), §§4 and 7, separates policy and relabeling goals to analyze hindsight bias. Even with deterministic bodies a prefix can have multiple observed futures. Conditioning the next goal on which body actually succeeded selects favorable branches.

[Zero-Shot Off-Policy Learning, 20007](https://arxiv.org/abs/2602.01962v2), Eq. 12 and Fig. 5, studies biased coverage. The [20103 search](https://github.com/machinestein/Zero-Shot-Off-Policy-Learning/blob/a87c024fcfc0d3851ad550e0bdd128ee223c34e1/metamotivo/agents/fb/agent.py#L647-L721) clips and renormalizes weights and penalizes their dispersion. Lines 702–713 compare loss computed before a step while saving the vector after it. Score the exact vector returned. No reweighting creates data for an unobserved support. [STARC, 20009](https://arxiv.org/abs/2309.15257v3), Definitions 1–3, removes transformations preserving preference over whole returns. [Wan et al., 20010](https://arxiv.org/abs/2602.05340v1), Fact 1 and Algorithm 1, sample designs using disagreement between normalized cost vectors. If acquiring additional labels, compare disagreement in **combined A and B** decisions. Normalizing B alone fails the scaling test above.

## A discriminating experiment

**Predict once per next goal.** Give the student only B's 225 pairs of lower and upper limits divided by 16, in physical site order. Start with 32 tanh units and a linear readout for the twelve counts above. Each output refers to a possible *set* of bodies. Keep the actual body, goal number, family, row order, solution cache, survey and all B traces outside this call. Permuting requests and changing those private fields must preserve every returned price. The current [policy and memory boundary](16_experience.md) stays fixed. Use the same A menu, observations and [decision budget](05_jepa_control.md) everywhere.

**Match the evidence.** Buy k = 4, 8 or 13 nonsingleton support solves per fitting B. Buy 6 and 96 together with probability k/13, then sample the remaining slots uniformly without replacement from the other eleven. Every coordinate has the same chance of observation, independently of outcomes. Add eight singleton solves. Missing prices contribute no loss. Train and tune within families 1–5, withholding entire families for selection and charging validation solves. Give all learners the same draws and solver budget. Compare fitted means, nearest geometric neighbors, a low-rank factorization and direct squared error on observed counts. Include a [pairwise loss](14_ranking.md) on differences of total scores for two feasible A trees only when all uncancelled terms are observed. Weight goals equally and normalize comparisons within goal. Keep explicit geometric rules and the full-table policies as separate references.

**Test the extra signal.** Following [the distinction between prediction and control](06_jepa_foundations.md), keep the strongest direct student and add a training-only prediction head conditioned on the proposed support. Its target encoder sees the ordered sensor histories above, sorted across members, padded with presence bits. Encode each survivor set as eight membership bits. Exclude command codes, outcomes and actual body identifiers. Minimize mean squared alignment, training both branches with [variance and covariance penalties](08_jepa_objectives.md) across goals at fixed support. This controls for the trivial shortcut of encoding just the support. Use only purchased solves and weight 6 and 96 together as one coordinate. Also run regularization alone, direct prediction of the same raw traces, a frozen target encoder and target shuffling across goals within support. Keep the count labels, initialization, batch schedule and inference network paired. Discard both auxiliary heads for scoring. These are policy-dependent labels from a solver. A win would support auxiliary prediction under [that policy](11_value_equivalence.md).

**Preserve the exchange rate.** Clip each predicted cost to [0, support size], the joint cost to [0, 4], then round 256 times the result to nearest even integer q. Use A scale 512. Give B a primary price of 512 times support size minus 2q, subtracting just the joint q at *each* of 6 and 96. Singletons have zero cost. Set other B components to zero for every learner. This retains the local tie rules. Injecting the exact twelve values must recover Plan both's total acceptances on every pair. In a replay of the 400 fitting pairs above, the twelve exact prices preserved all 2,857 acceptances at the pair-total level while changing 20 trees, including seven openings. Secondary scores may differ. After committing A, run B with the real survivors and bill actual costs.

Report regret over all pairs, including losses on pairs where the blind policy already ties the optimum. Show the 5,480 opportunities separately, crossed families, matched seed differences, hidden loss, effort and computation against cached exact solves. Keep families 6–9 descriptive. Require a consistent gain over direct, raw and shuffled controls before crediting latent prediction. If a geometric rule already saturates the count, require a new goal family with demonstrated decision differences before claiming a practical advantage. No learner was fitted in this analysis.

## Materials still needed

The [manifest](../manifests/20_future_control.tsv) pins eleven papers and three source snapshots, 46,371,892 bytes. I inspected the code without running it. I did not locate author releases for TwinJEPA or Sparse-TD-JEPA. Seek exact pair construction, inference samples, split definitions and per-setting seed logs. Snapshot 20103 lacks a top-level license. For a physical test we still need matched trials under a documented persistence contract, with alternate paid choices on equivalent blanks, all readings, failed attempts and independent surveys of protected loss.
