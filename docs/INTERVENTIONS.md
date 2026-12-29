# Which intervention merits a closer look?

The tool's body is uncertain. It can change the piece, measure it or stop. A digital prediction of the result of a proposed action costs computation. Actually making the change costs time and material and might close off other possibilities. Can a small learned model allocate the computations well enough to improve the outcome on the piece?

This is a second, independent control question after [choosing inspection sites](results/pockets.md). The design follows the [decision counterexample](../papers/frumentarii/11_value_equivalence.md), [contingent planning study](../papers/frumentarii/12_contingent.md), [limits on inherited evidence](../papers/frumentarii/13_memory.md) and [ranking study](../papers/frumentarii/14_ranking.md). A JEPA-style predictive objective is one candidate. It has no authority over the tool's constraints or memory.

## 1 · What is available to the tool

Use the [finite body and stock law](DESIGN_SPEC.md#2-hidden-body-experiment) unchanged. Assume an initially uniform distribution on the eight bodies, a fixed body, deterministic dynamics, a known blank and exact readings. A state S is the goal with an ordered set of n surviving pairs (body, current surface). Each pair has weight 1/n. Keep every pair even when one already meets the goal. The pair that is actually generating the readings is private to the environment.

Only an idle observer with complete evidence may ask for a decision. A committed request without a reply, any observation fault and exhausted time preclude a new request. An accepted trajectory uses the existing ticket, admission, commitment and exact observation protocol. Every proposed cut must preserve all upper bounds in every surviving pair. A probe reads one site and a cut reads its endpoint, even if it made no change. A measurement takes one interaction, just like a cut. Recompute the final decision from the updated pairs. Declare completion exactly when all live surfaces meet their lower bounds. Otherwise a voluntary stop or exhaustion means no declaration. After the decision every run gets an independent full survey, even on failure. The evaluator counts a piece as accepted only on both a declaration and a conforming survey.

Two different resources are limited.

- There are **two remaining physical interactions**. Previous calibration, if any, is recorded and charged separately. There is no information from the future survey.
- At the first choice, compute all admitted immediate outcomes. Examine the best possible *continuation* of at most k distinct first actions. The primary limit is **k = 2**. Also evaluate k = 1, k = 4 and unrestricted. For the second choice search every legal action. Stop is always free.

The limit bounds how many openings get this calculation. Different openings can have different numbers of branches and legal continuations. Compare actual counts and timing as well. If a method does extra lookahead during ranking, identify and charge it separately.

## 2 · The exhaustive answer

Use an additive outcome across pairs. Maximize the tuple in lexicographic order.

1. Number of declarations.
2. Number of physically conforming pieces.
3. Negative total remaining required work W from the surface law.
4. Negative number of interventions summed over pairs.
5. Negative total optional removal at the terminal surfaces.

Stop now has the current physical scores, n declarations if every pair conforms, zero declarations otherwise, and zero interactions. V, the excess over upper bounds, must remain zero throughout this experiment. A violation is a failed invariant, never a penalty to trade. Preexisting calibration cost is constant within a state.

Let F₀(S) be stop now. At t > 0 compare stop with each admitted action a. Simulate a separately in each pair and partition the updated pairs by the actual reading y. With S'ᵧ the nonempty groups,

```text
Qₜ(S,a) = sum_y Fₜ₋₁(S'ᵧ) + (0,0,0,−n,0)
Fₜ(S)   = max(stop now, max_a Qₜ(S,a)).
```

Optimize once per reading group. Individual body identities within that group cannot choose different continuations. At t = 2 the full calculation gives both a reference value and a supervised declaration fraction for every first action. At fixed k replace only the outer action set by the selected subset. Break final ties with stop first, then probes by row-major site, then cuts by increasing (depth, segment index). Count **any** tie on declarations for the primary coverage metric. Report the other outcomes of the chosen lexicographic winner. On a completed state stop immediately.

Consider all catalogue segments and all depths 1 through 16, plus every probe. Requests are equivalent here when they have identical successor surfaces for each labeled pair and the same partition of pairs by reading, up to renaming the readings. They have the same continuation value because only the updated pairs matter. Keep the first representative in tie order and retain the mapping from aliases. This prefers the actual probe whenever a no-effect cut could impersonate it. Count the executed representative when reporting probe and cut totals. A request that leaves every surface unchanged and separates no pair is dominated by acting earlier or stopping. Omit those requests. Do retain information from unchanged surfaces when it distinguishes pairs, and preparatory changes with no immediate required work. This reduction applies to this exact observer only. Scores and auxiliary targets use the representative's own readings.

## 3 · Problems fixed in advance

Use a fresh 25 × 9 grid with integer coordinates starting at zero. All disc centers below are on row 4. Set L = U = 0 except on these disjoint patches.

- A witness disc of radius 2 at x = 4 has L = 0 and U = 7.
- Patch A permits U = T + e on the radius-two sweep from x = 12 through 12 + s. Its lower bounds come from one of the families below.
- Patch B is either absent or permits U = T + e on a radius-two disc at x = 20. Require one of a center at T, the right tip at T, or a center at 1. The fifth case replaces the entire disc by the radius-one cross with L = T, U = T + e there. Outside that cross patch B is protected.

In A use offsets relative to (12,4), with C = (0,0), P = (−2,0), R = (2+s,0). Lower bounds on listed sites are T except where specified. All remaining lower bounds are zero.

| Family | Required sites | Fold |
| --- | --- | --- |
| 1 | C | fit |
| 2 | R | fit |
| 3 | radius-one cross at C | fit |
| 4 | P and R | fit |
| 5 | radius-two disc at C | fit |
| 6 | P and R plus C at 1 | test |
| 7 | C plus (−1,0) at 1 | test |
| 8 | (−1,−1) and (1,1) | test |
| 9 | (0,−2), C and R | test |

Cross every family with T ∈ {3,5,6,7,8,10,12,14,15}, e ∈ {0,1}, s ∈ {0,2} and all five B cases. This makes 900 fitting goals and 720 test goals. All histories of a goal stay together. This split tests changed spatial arrangements and recombinations, including small changes to a known arrangement. It shares the grid, response law and goal generator.

Generate every history by the actual forward law from a fresh blank with the original eight-body prior. Charge every calibration action and use its observations and resulting stock. The first three histories are the **primary** comparison. In those histories the tool must decide whether to spend one of its two remaining actions resolving ambiguity about its radius. Two controls give the tool experience of having already paid for this information. They break a constant feature in fitting and measure the consequences of that extra observation separately.

| History | Already paid | Observer states | Sizes by increasing first reading |
| --- | --- | --- | --- |
| 0 | nothing | 1 | 8 |
| 1 | dwell at (4,4) at 5 | 4 | 2, 2, 2, 2 |
| 2 | dwell at (4,4) at 7 | 3 | 4, 2, 2 |
| 3 | as in 1, then probe (4,2) | 8 | each splits 1 + 1 |
| 4 | as in 2, then probe (4,2) | 6 | splits 2 + 2, 1 + 1, 1 + 1 |

A goal has 22 observer states and 40 equally weighted physical trials for fitting, n/40 per state. For primary evaluation use all 24 trials of histories 0–2, n/24 per state. For the two extra histories use 16 trials per goal, n/16 per state. Report each history separately as well. Average goals equally. Never filter to feasible goals or informative actions before computing the primary statistic. An extra observation raises the total physical budget. This is a comparison of information and cost, with no causal claim at equal spend.


## 4 · What can guide the search

The ranker sees two vectors. The state summary x contains twelve entries in this order.

1. n/8 and the fractions of wide, weak and one-unit-loss bodies.
2. Mean number of connected components of {U > 0} containing an unfinished site, divided by two. Compute components once on the permitted grid using four-neighbor connectivity.
3. Across pairs, the means of unfinished site count/32, W/512, largest deficit/16, x span of unfinished sites divided by width − 1, y span divided by height − 1 and fraction of unfinished sites with U = L.
4. Fraction of grid sites permitting any removal.

Use zero for empty spans, maxima and fractions. The same summary describes each hypothetical state after a reading. The upper bound matters even for actions that leave the same surface. For instance, on a fresh isolated depth-seven cross, permitting one extra unit changes which last cut is admissible after a reading of four.

The action summary u has nine entries. Use a probe flag, requested depth/16, segment length/4, mean and minimum across pairs of fraction of W removed immediately, fraction physically complete after the action, fraction of unordered pairs distinguished by its reading, mean remaining spatial extent (sum of raw spans divided by width + height − 2) and fraction of pairs with at most one unfinished component after the action. A complete pair earns zero further progress. A singleton has zero separation. A probe has zero request and length. Use the same first-effect fields in all learned arms. They are lossy by design. Check collisions in (x,u) with different attainable declaration counts. Report the ambiguity and whether a shared score can distinguish any optimum in each such state.

The shared scorer encodes x by a 12-unit tanh layer, concatenates u and passes through a 24-unit tanh layer and a four-dimensional bottleneck. A linear readout estimates the declared fraction after optimal continuation. Possible readings enter only the auxiliary loss while fitting. At inference learned scorers may use only x and u. All policies are denied the actual body, a reading from an unexecuted action, an outcome label, a survey and the family ID. Only the two separately costed lookahead baselines may compute conditional second choices while ranking. Each returns a score per representative. A fixed numeric tie rule applies to everyone. Discard the auxiliary predictor and target encoder before ranking.

### Comparisons

- **Constant** takes the first k in canonical order, testing the effect of the tie rule itself. **Immediate progress** ranks by summed useful removal, then least progress across bodies. **Separation** ranks by distinguished pairs, then summed useful removal. **Connected** prefers more pairs with at most one unfinished component after the proposed action, breaking ties in progress order. A productive action occupies a connected support where every U is positive, so each pair with two unfinished components needs at least two more cuts. **Cut and probe** starts with the progress leader, promotes the most separating available probe to second place if distinct, and fills in progress order. All five are computed before examining continuations.
- **Progress and information** starts with the progress leader. If one patch remains unfinished, promote the best separating probe when available. With no such probe, promote the remaining candidate maximizing separation, then useful removal. If two patches remain, promote the remaining candidate maximizing the number of pairs with at most one patch left, then separation, then useful removal. Fill further positions in progress order. All comparisons use canonical ties. This explicit challenger was designed after hand analysis of the held-out geometries. Its score measures the room for a different control rule on this catalogue. It has no claim to a blind geometry test.
- **Dual** uses the existing first choice followed by the same exhaustive continuation. It computes hypothetical gains after probes. Also test the stronger **certificate** of [study 11](../papers/frumentarii/11_value_equivalence.md) first. If no common cut finishes every piece and a probe leaves every branch complete or finishable with one common cut, prefer that probe, breaking ties by site. Otherwise use Dual. For both, map the original request to its representative, promote it to first and fill all remaining slots in progress order. A Dual stop promotes nothing. These are rankings with exact continuations. Compare the original stopping decision and rollout separately on the reversed preference examples. Account for the extra work separately from equal-budget comparisons.
- **Uniform** takes k representatives without replacement. Compute the expectation exactly. For m representatives and g attaining the best declaration value, coverage is 1 − C(m−g,k)/C(m,k). For the full outcome use the distribution of the best order statistic under the same tie rule. Cap k at m and include free stop. If stop ties the best declaration value, coverage is one for every method, even if m = 0.
- **Direct** regresses the declaration fraction. **Ranking** learns to prefer higher declaration fractions on strict pairs within a state. Omit comparisons on ties. Give states equal weight under the stated trial distribution before omitting those with no comparison.
- **Joint** adds a branch-conditioned auxiliary predictor to Direct. From the bottleneck and a hypothetical reading y/16, predict the detached encoding of x(S'ᵧ) from a slowly updated copy of the state encoder. Weight by branch probability. **Frozen** keeps the original target encoder at initialization while training the scorer and auxiliary predictor. **Raw** predicts x(S'ᵧ) directly with matching loss normalization and predictor capacity. **Blind** uses the joint target but masks y. **Shuffled** permutes whole auxiliary bundles (readings, masses and successor summaries) among candidates within a state, preserving its scalar supervision. This is a JEPA-inspired hypothesis about a representation of consequences under feedback. It does not claim to learn a transition law from scratch.

### Comparability and failure

Use the same parameter initialization for all shared layers, same training draws, same number of optimizer updates, fixed learning schedule, same five seeds (11, 23, 37, 53, 71), final iterate only. Fix all details before inspecting test scores. If a fit fails numerically, report the failure and use progress for every affected trial. Record representation dispersion, effective rank, prediction errors and effects on ordering. Identify constant training coordinates. Compare the effect of conditioning on readings separately on singleton states, ambiguous states and states with at least one action that splits the belief. An improvement with a collapsed teacher or after shuffling cannot by itself support the explanation that modeling the particular observation was helpful.

## 5 · Decision and reporting

The primary result is the **loss in accepted fraction against exhaustive search at k = 2**, averaged over goals, three histories and eight bodies in the held-out fold. Compare paired changes on the same goals and report each held-out family, each history and each training seed. Items within a generated family and five random training runs are not independent physical replicates. Include all states, a separate breakdown where opening declaration counts differ and a breakdown where even exhaustive declarations are zero. Also give coverage conditional on at least one attainable declaration and the exact room for improvement over cut and probe and over progress and information by family. With the radius unknown, the fifth B case alone accounts for one fifth of the goals. A narrow body needs another interaction to resolve its radius before working B, leaving too little time to work both patches. Verify that all those primary states give zero physical completions and declarations. In the held-out fold, at least 504 of 720 goals have zero possible declarations in the primary histories, including all two-patch cases in families 6, 8 and 9. Give explicit denominators and conditional results. These restrictions need not hold in histories 3 and 4. Report coverage of tied optima, physical passes, W, V, optional removal, intervention and survey counts, distinguishing probes, candidates, outcome branches and legal second requests examined. Also report calibration work. Give exact unlimited and uniform comparisons. Count search effort on all expanded candidates, including the ones that lose. Time generation, ranking, search and verification separately and compare end-to-end passes doing the same verification work. Timing is descriptive for a particular CPU, implementation and batch size.

For any selected first action, verify the promised outcome by replaying the chosen policy with each possible body hidden from the observer. An exact label can be shared across methods that select the same action. Such sharing belongs to evaluation and conveys no online speed claim. Also run at least one fitted scorer end to end using only offered one-step features before selection, with search restricted to the proposed subset. Compare it to the same decisions looked up in the exhaustive evaluation.

Recommend a specific joint objective for further control tests only if it strictly improves the primary statistic on the mean over seeds against direct, ranking, raw, frozen, blind, shuffled, constant, progress, separation, connected, cut and probe, progress and information, Dual, certificate and uniform, with no numerical failures. Require strict improvement over both direct and raw on the same four or more of five paired seed means and on the same three or more of four family means, with zero constraint and replay discrepancies throughout. Failure of any gate leaves it experimental. Even a win here cannot establish the value of the objective on a real piece of material.

## 6 · Falsification

Check all 16 target depths in the [5 × 5 cross](../papers/frumentarii/12_contingent.md), both [reversed preferences](../papers/frumentarii/11_value_equivalence.md), unchanged but informative probes, completed members in a mixed group, nonuniform stock and the effect of aliasing two requests. Check the fitting example with three tips at x = 10, 16, 22. In family 4 at s = 2, T = 6, e = 0, with B tip and history 3 readings (5,0), a depth-six dwell at 21 leaves one active component. A dwell at 11 leaves two. Only the former admits a declared finish after one more cut. Independently search uncompressed small problems. Compare the synthetic labels, selected trees, real simulated readings and final surveys. Check zero gradients through auxiliary targets, finite differences of trainable gradients, resistance to candidate reordering and independence from withheld information.

A change to the body, an unmodeled contact or a missing measurement can invalidate the paired state. Keep those as separate falsifications of the support assumption. No optimization on this family certifies preservation outside the model. The [witness study](../papers/frumentarii/13_memory.md) explains why even a complete check of one footprint can expire before an irreversible decision.
