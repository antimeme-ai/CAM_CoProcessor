# 12 · Could a different first cut have finished more pieces?

**Spend the same remaining interactions, expose the same readings and optimize the continuation after each proposed action.** The resulting difference measures an avoidable decision error. Giving each possible body its own next choice before any reading distinguishes them can erase that error completely.

This study extends [the self-model experiment](04_embodiment.md) and [the control-plane comparisons](05_jepa_control.md). Five-digit references are IDs in the [acquisition ledger](../manifests/12_contingent.tsv). The examples below are my finite calculations under [the stated law](../../docs/DESIGN_SPEC.md#2-hidden-body-experiment). They use abstract depths. I inspected the archived articles and source without executing any acquired implementation.

## A deadline changes the best opening

On a fresh **5 × 5** grid the only allowed center is (2,2). Require depth 7 at the center and its four axial neighbors. Allow up to 7 on the radius-two disc and preserve everything outside it. All eight bodies are initially possible with equal weight. Each decision buys one dwell with endpoint feedback or a single-site reading. Finish when every surviving explanation meets the goal. The evaluator's separate survey comes afterwards.

I enumerated 16 requests and 25 probe locations at every unfinished node through two decisions. The following counts are over eight possible bodies. Progress sums the decrease of unfinished work over those bodies. The last column optimizes the second decision separately in each **observed** branch.

| Opening | Immediate progress | Declared finishes by decision 2 |
| --- | ---: | ---: |
| Any probe | 0 | 2 |
| D = 1 | 10 | 4 |
| D = 2 | 40 | 6 |
| D = 3 | 80 | 6 |
| D = 4 | 110 | 6 |
| D = 5 | 140 | 8 |
| D = 6 | 180 | 8 |
| D = 7 | 210 | 6 |
| D = 8 through 16 | Inadmissible | — |

With **one** interaction the unique best opening is 7, finishing two bodies. With **two**, opening at 7 loses two achievable finishes. Its readings in response order (3,0), (3,1), (2,0), (2,1) are 7, 6, 4 and 4. Finish on 7. Request 8 after 6. After 4 the two weak responses still agree on the minimum. Request 9 reaches 7 or 6. Request 10 would give 8 or 7, violating a bound. A final ring probe cannot complete the unfinished cross.

Opening at 6 instead gives four distinct readings 6, 5, 4 and 3. Follow with 7, 8, 9 and 10 respectively. Every case finishes in two. **Radius remains unknown in every branch.** A teacher allowed to see the body after the opening scores every legal first choice, even a blank probe, at eight finishes. That teacher cannot teach this distinction.

The same calculation values a probe. In [Twin](../../docs/reviews/01_design_body.md#1-a-useful-measurement-loses-a-tie-against-an-imaginary-second-cut) after the common reading 6 at the left patch, two radii remain and two decisions are left. A ring probe permits both to finish. A depth-6 dwell at the right center permits one declared finish, after spending the last decision on confirmation. With no remaining probe one body would have achieved the physical goal without the tool knowing it.

## An exact reference for small cases

Let B contain the surviving **body and stock pairs**, indexed by body. Let t be the remaining paid decisions. A committed request maps every pair to its successor, then groups those successors by the exact reading o into B(a,o). A probe preserves every stock. Reject a request that would exceed any upper bound in any pair.

Write F for the maximum number of justified finishes among the members of B. Define S(B) as the size of B if all are complete, otherwise zero. For nonempty support the recursion is

```text
F(B,0)   = S(B)
Q(B,t,a) = sum over nonempty reading groups of F(B(a,o),t−1)
F(B,t)   = max of S(B) and every admitted Q(B,t,a)
```

This is a choice followed by **all** possible observations. Counts add because each original body follows one branch. Induction on t proves achievability by storing one continuation for each observed group. It also proves the upper bound because every policy must share one action within the group. A guarantee requires F equal to the full group size. The count formulation assumes deterministic responses, point readings and the equal original prior. Overlapping error intervals need a different observation model or a worst-case recursion.

Stop early when every member is complete. A physically complete member of a mixed group stays live and constrains all later cuts. Keep the evaluator's count of physically conforming pieces separate. For exact ties I maximized that count, then minimized total remaining work and finally summed interactions over bodies. Each paid action costs the size of its current group in this last statistic. Every path still has the hard t limit. The terminal survey costs one separate inspection per run, including failed runs.

[Bonet and Geffner, 12014](https://cdn.aaai.org/AIPS/2000/AIPS00-006.pdf) formulate planning as search in belief space. [Bonet, 12001, Theorems 1–2](https://arxiv.org/pdf/1205.2659v1) explains why deterministic dynamics and observations constrain branching. [Vessaire et al., 12002, Proposition 1 and Eq. 10](https://arxiv.org/pdf/2301.08567v2) give the finite-horizon recursion with the intersection of admissible actions. Our completion test is an extra condition on the whole group. [Fijalkow et al., 12007, Lemma 3.1 and Definition 3.2](https://arxiv.org/pdf/2602.07473v3) distinguish possible histories from probabilities in a broader model where a state and action can admit several observations.

Cache by goal, t and the ordered pairs, including each stock. At depth 7 in the example, opening 4 and observing 2 leaves exactly the same four body IDs as opening 7 and observing 4. The former needs request 10 for best last progress. Replaying it in the latter can overcut. Equal body masks across steps are insufficient. Within one node merge requests with identical labeled successor stocks and identical partitions. At equal cost, a finer partition of the same stocks can emulate a coarser one. Keep an alias map for scoring proposed actions.

## Bounding unfinished searches

A feasible policy tree supplies a lower bound. Stop at unresolved leaves for zero additional declarations. For an upper bound, reveal the body and solve each known-body problem independently. A **successful** greedy rollout proves one feasible continuation. A **failed** greedy rollout cannot exclude one. [Schutz et al., 12013, §4.3](https://www.ijcai.org/proceedings/2025/0958.pdf) relax partial observability into separate shortest paths for a cost objective. Here the relaxation increases attainable success. [Choudhury et al., 12011, Definition 2](https://arxiv.org/pdf/1705.07834v1) make the distinction between posterior-averaged clairvoyant action values and actual partial-information control especially useful for imitation.

Two further bounds follow from this tool's law.

1. For each unfinished site start at its depth x. Repeatedly replace x by x + floor(g × max(0,16−x−ℓ)/3). Count the visits required to reach its lower bound. This is optimistic because the response is nondecreasing in the footprint minimum, which cannot exceed the site's depth. Stagnation proves impossibility. If the total required visits exceed t times the maximum number of initially unfinished sites covered by one segment, the body cannot finish in time. Also apply the [known-body geometric test](../../docs/reviews/01_design_body.md#4-independent-geometric-feasibility-criterion).
2. Solve smaller groups under their own relaxed admission constraints. Any policy succeeding on a subset in the full problem can be followed when all other bodies are dropped. Thus a subset proved unable to finish **all** its members rules out every larger success set containing it. For pairs, join incompatible bodies by edges. The largest independent set bounds the number of successes. For triples, forbid those triples as well. With eight bodies at most 256 candidate subsets need checking once these conflicts are known. Group solves themselves consume search work.

I repeated the cross calculation for every required depth 1–16, setting the outer allowance to the same depth. These are counts at t = 2 with unrestricted first choice.

| Required depth | Clairvoyant upper bound | After pair tests | After triple tests | Exact |
| --- | ---: | ---: | ---: | ---: |
| 1 | 8 | 8 | 6 | 6 |
| 2–12 | 8 | 8 | 8 | 8 |
| 13 | 8 | 6 | 6 | 6 |
| 14 | 6 | 4 | 4 | 4 |
| 15 | 4 | 4 | 4 | 4 |
| 16 | 2 | 2 | 2 | 2 |

Depth 1 defeats pairwise compatibility. With the full response present the first cut must request 1. The three remaining response classes all report zero. Request 2 completes two classes. Request 3 would damage stock in the others. Yet any pair alone could finish. For the **forced** opening 7 at target 7, reading 4 leaves four slow bodies. Each of the two zero-loss bodies conflicts with each of the two one-loss bodies, giving four edges. At most two of those four can succeed. This closes the action bound at six. The triple bound happened to be exact on these 16 tasks. In general a relaxed subgroup may still be blocked by a body the relaxation removed.

With lower and upper action counts L and U, certify an incumbent when its L reaches every competitor's U. For a proposed action a, its avoidable loss lies between max(0, max L − U(a)) and max(0, max over other actions U − L(a)). Include stop as an alternative. Divide by the current group size for a conditional fraction. If the incumbent is the only choice its loss is zero. Preserve unresolved intervals. [Barenboim and Indelman, 12006, §5.2.3](https://arxiv.org/pdf/2310.01791v5) develop action elimination and early stopping under partial tree exploration.

## What to borrow and what to retest

- [DetMCVI, 12107](https://github.com/ori-goals/DetMCVI/blob/5e20d23098c3890961615458300a85ccb68278d0/src/BeliefTree.cpp#L39-L94) groups successors by observation and weights child bounds. Its terminal-state skip must never silently discard a finished-looking body in a mixed group. [pomdp-py, 12105](https://github.com/h2r/pomdp-py/blob/bd0e4392247aebfe9a95b449275237dcc25e7737/pomdp_py/algorithms/value_function.py#L55-L124) shows a compact recursion. It iterates over the belief's keys even for successor states. A sparse dictionary of only current stocks would omit newly cut states.
- [Incremental pruning, 12015, Fig. 3](https://arxiv.org/pdf/1302.1525v1) combines alternative continuation vectors by observation and discards dominated vectors. Compare the [C implementation, 12101](https://github.com/cassandra/pomdp-solve/blob/4f5d399f260f7789bc1d95baab069eef5c93aaf9/src/inc-prune.c#L391-L435), [Julia, 12102](https://github.com/JuliaPOMDP/IncrementalPruning.jl/blob/e1c560c180bb4fc482bc278825aef07165220ecb/src/vanilla.jl#L267-L277) and [C++, 12106](https://github.com/Svalorzen/AI-Toolbox/blob/05c935cc470353f307e182f318f53045d5ce1c7e/include/AIToolbox/POMDP/Algorithms/IncrementalPruning.hpp#L164-L249). For one fixed initial group, first compute only reachable contingencies. Preserve the domain of admissibility when comparing values.
- [DESPOT, 12016, Theorem 3.1](https://arxiv.org/pdf/1609.03250v3) treats sampled scenarios probabilistically. [Its search, 12103](https://github.com/AdaCompNUS/despot/blob/37a3e2175eabe6d351914b6c00e10ec29f462bb5/src/solver/despot.cpp#L30-L65) prioritizes optimistic actions and uncertain observations. Borrow the ordering while retaining all eight bodies for admission. [Almost-sure reachability, 12003](https://arxiv.org/pdf/1411.3880v1), [threshold guarantees, 12004, Proposition 1](https://arxiv.org/pdf/1611.08696v2) and [shielding, 12005](https://arxiv.org/pdf/2309.10216v2) distinguish preserving winning possibilities from optimizing expected return. An almost-sure eventual goal alone cannot supply a deadline. [GPOMCP, 12104](https://github.com/gaperez64/GPOMCP/blob/ab9372dabd34a7ce8a3c81ad49cdccd6653ff9bd/BWCPOMCP.hpp#L488-L512) tracks permitted actions. Its comparator at lines 502–504 returns true for an unsafe action compared with itself. Filter first, then rank.
- [Adaptive submodularity, 12008, Definition 3](https://arxiv.org/pdf/1003.3967v5) requires diminishing conditional gains. [Equivalence classes, 12010](https://proceedings.neurips.cc/paper/2010/file/1e6e0a04d20f50967c64dac2d639a577-Paper.pdf) and [overlapping decision regions, 12009](https://proceedings.mlr.press/v33/javdani14.pdf) help explain why several bodies may share an adequate decision. Their test outcomes are fixed by a realization. Here a ring measurement initially says nothing, then can distinguish radii after a dwell. In the [preparation trap](../../docs/reviews/01_design_body.md#3-even-a-known-body-can-stop-at-an-unfinished-reachable-state), a request of 16 at B earns zero until a request of 15 there unlocks three units. A greedy diminishing-returns guarantee has no basis in these examples.
- [Garrett et al., 12012, Algorithm 1](https://arxiv.org/pdf/1911.04577v2) and [SS-Replan, 12108](https://github.com/caelan/SS-Replan/blob/da4ae12fe8e345ba636aff4cc787f9e35c4d12e7/src/policy.py#L82-L161) execute prefixes and update belief. [Pajarinen et al., 12017, §IV](https://arxiv.org/pdf/2010.13565v1) consider uncertain object composition during manipulation. Both motivate retaining alternatives when interacting with the object changes what can be seen. In machining, [D’Souza, 12018, Tables 2–5](https://doi.org/10.1016/j.rcim.2005.06.001) compares feature and setup choices and [Yao et al., 12019, §6](https://www.cs.umd.edu/~nau/papers/yao2003algorithms.pdf) use a least-cost graph over cutters. The cost graphs assume a given body and supply no observation branches for this experiment.

## Next experiment

Compare fixed order, current dual control and a learned ordering on identical search frontiers. Count candidate-by-body transitions, including work spent on bounds and fallback plans. Cap expansions and memory separately. Report cache hits, time and a fully checked incumbent at interruption. Leave unevaluated possibilities in the upper bound. The learned score may prioritize work. It cannot certify a prune.

At the same history force each proposed action and reoptimize its continuation. Compare the guaranteed loss interval, achieved declarations, actual violations, remaining work and paid decisions. Preserve a small replayable tree with action IDs, group stocks, predicted readings, child references and reasons for discarded alternatives. Use the cross family for correctness. Reserve unseen geometries for judging whether an ordering actually saves search work. These examples establish no hardware claim.
