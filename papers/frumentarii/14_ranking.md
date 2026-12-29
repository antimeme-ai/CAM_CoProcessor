# 14 · Which alternatives deserve another calculation?

An intelligence that can spend a measurement can also decide where to spend a simulation. The [inspection experiment](../../docs/results/pockets.md) buys readings. Here the available resource is the number of proposed actions whose consequences the control plane can examine in detail before making one commitment. A simulated reading does not identify the installed body.

[Source ledger](../manifests/14_ranking.tsv). I read six papers including the proceedings edition of 14001 and inspected the three pinned implementations without running them.

## Two budgets

[Hay, Russell, Tolpin and Shimony, 14003](https://arxiv.org/abs/1207.5879v1), definitions 4 and 6 and theorems 5 and 7, formulate a choice between another computation and stopping to take a real action. Information can require multiple computations to become useful. [Callaway et al., 14004](https://arxiv.org/abs/1711.06892v3), Eq. 5, use features related to one-step information, partial and full perfect information and cost. Neither theorem nor fitted decision rule establishes a price for a machining intervention.

For our finite tool there are two concrete counts.

1. **Interactions with stock.** A probe spends one. A stroke spends one and can change what future strokes can achieve.
2. **Lookaheads.** Expanding a single first action partitions the predicted bodies by its sensor reading. Each group may require a different second decision. Resolve the entire continuation for that proposal before assigning it a value. Include all branches in the computation count. No actual reading is available at this stage.

A budget of k expanded proposals will generally take different time for two goals. A proposal with eight observation branches can cost more to score than one with a single branch. Include counts of evaluated successors and end-to-end timings with preprocessing, admission, scoring and exact work shown separately. If the experiment ranks precomputed outcomes offline it establishes a value at a given search width. It supplies no evidence of a speedup.

## Which prediction error matters?

[Elmachtoub and Grigas, 14006](https://arxiv.org/abs/1710.08005v5), definitions 1–2, evaluate the cost of the decision selected with an estimated objective and discuss a tie convention. In particular an optimistic evaluator can assign an uninformative constant predictor a perfect result by picking the best tied solution after seeing its outcome. Use the actual numeric tie rule for execution. Give *every* truly optimal choice credit. We can compute regret without assuming the conditions for their convex surrogate.

The following calculation uses the [finite tool](../../docs/DESIGN_SPEC.md#2-hidden-body-experiment). On the 5 × 5 task found by the contingent-planning investigator, the only center is (2,2). Require 7 on the inner cross. Permit up to 7 on the entire larger disc. All eight bodies are live. For each admitted first depth, I enumerated all 16 second depths independently within each group sharing a first reading. Reject any second stroke exceeding 7 for a group member. The four response classes repeat at both radii. Probing instead cannot reduce unfinished work or separate two different depth laws that have left identical depths.

| First depth | First readings in body order 1–4 | Greatest number of bodies finishing by interaction two |
| ---: | --- | ---: |
| 1 | 1, 0, 0, 0 | 4 |
| 2 | 2, 1, 1, 0 | 6 |
| 3 | 3, 2, 2, 1 | 6 |
| 4 | 4, 3, 2, 2 | 6 |
| 5 | 5, 4, 3, 2 | 8 |
| 6 | 6, 5, 4, 3 | 8 |
| 7 | 7, 6, 4, 4 | 6 |

Suppose estimator A predicts these counts exactly except it values depth 7 at 8.1. Estimator B subtracts one from every count. A has lower squared error per candidate, 0.63 against 1. Yet A selects a depth that sacrifices two completions. B selects an optimum. Exact expansion of the best two predictions recovers an optimum even for A. An imitation metric that labels only depth 5 as correct would reject a perfectly good depth 6. With k = 1 or 2, a uniform sample of k distinct first depths contains at least one optimum with probability 2/7 or 11/21, respectively. Compare recommendations with those exact chances.

[Garrett, Kaelbling and Lozano-Pérez, 14002](https://arxiv.org/abs/1608.01302v1), §§5–7, use pairwise constraints within a planning problem. The comparison between two alternatives **on the same piece, with the same prior and budget** is what matters. Mixing scores across pieces can make an estimator look strong because some pieces are easy under every action. Even within a problem, ordering two equally doomed actions has no completion value.

## What adding a latent target must beat

[Mandi et al., 14001](https://proceedings.mlr.press/v162/mandi22a.html), Algorithm 1 and §4, fit pointwise, pairwise and listwise losses on a cache of candidate solutions. Table 1 includes reversals across tasks. The degree-eight shortest-path case gives lower regret for their listwise loss than for two-stage prediction, while degree one gives a small advantage to two-stage prediction. This motivates an additional direct ranking baseline when evaluating an auxiliary future objective.

The [released shortest-path losses, 14101](https://github.com/JayMan91/ltr-predopt/blob/688bdb5b3a3471178982a65361854aff6fa3dd4c/ShortestPathExperiment/PO_modelsSP.py#L279-L335) group by unique true objective value for pairwise comparisons and take one representative index. Their ListNet expression averages the weighted log terms over candidates, scaling a query's gradient by the reciprocal of the cache size relative to a sum. The [cache update](https://github.com/JayMan91/ltr-predopt/blob/688bdb5b3a3471178982a65361854aff6fa3dd4c/ShortestPathExperiment/PO_modelsSP.py#L419-L438) also varies cache size during training. In the finite tool, an all-tied state has no strict comparison. Never divide by zero there. If using a ranking objective, weight whole decision states equally and account explicitly for action multiplicity. A second arbitrary command encoding of the same physical change must not make it twice as useful.

[Gasse et al., 14005](https://arxiv.org/abs/1906.01629v3), Tables 1–2, distinguish imitation of a costly branching strategy from the speed, explored nodes and solving outcomes of the resulting search. On easy combinatorial auctions the graph policy uses fewer nodes than LambdaMART yet has slightly higher mean reported time. In the [original training loop, 14103](https://github.com/ds4dm/learn2branch/blob/57e82603fba39c34ff81baf9bd0b5768f5a1a860/03_train_gcnn.py#L78-L97) and [Ecole version, 14102](https://github.com/ds4dm/learn2branch-ecole/blob/57630896fa88db3911fe4acb405f99d854b9e2d9/03_train_gnn.py#L31-L55), training uses a selected candidate label. Top-k accuracy allows any candidate tying the best true score. The Ecole [evaluation script](https://github.com/ds4dm/learn2branch-ecole/blob/57630896fa88db3911fe4acb405f99d854b9e2d9/04_evaluate.py#L116-L162) measures search separately. Strong branching is a heuristic in those experiments. In our small finite problem an exhaustive reference is available.

## An experiment worth doing

Keep the hard bounds, observation partition and final survey independent of any predictor. Give every method the same eligible actions. At fixed k compare exact expected completion from the best of k evaluated continuations, the fraction covering any optimum, and the remaining work when completion is impossible. Include an exact expectation for uniform selection, immediate gain, an observation-separation rule, a direct learned value and a matched future-prediction auxiliary. Score every root history including all-tied cases, and disaggregate histories where choosing well can matter. Group training and held-out examples by underlying goal and history before looking at candidate outcomes. Report the value without a cutoff as well. If a method needs exact expansions for every action just to form its inputs, its ordering experiment is circular.

No paper in this group reports a tool's stock surface or measures the value of its unchosen interventions. Comparisons here support an experimental design. The missing evidence is physical, including the cost and support of an actual observation and the repeatability of a proposed change on new stock.
