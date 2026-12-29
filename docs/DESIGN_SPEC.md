# A tool that discovers its own effect

**Design question.** What must the tool know about its body and the current piece in order to choose its next intervention? Start with [irreversible removal](../SEED_NOTE.md). Derive each claim from a decision and its measured consequence. The [research synthesis](../papers/00_frumentarii_synthesis.md) explains the choices and the evidence against stronger claims.

The first version has three separate tests. In simulation the tool must change the material. In an inspection replay it can spend a limited number of measurements on each real specimen. In a force study it can carry a response model across changes in the body and recalibrate it. The trials answer different questions. They share no fitted parameters. No machine connection, controller, toolpath format, real-time scheduling or hardware specification is in scope.

## 1. State, evidence and authority

The goal is a set of acceptable physical states. A task may specify forbidden changes separately from unfinished work. The tool carries a **joint** belief over its capabilities and the current piece. The same past choice may have left two different blanks for the next choice. Pair each possible body with the stock it predicts. Combining a fitted body with an independently averaged surface can erase that dependence.

| Responsibility | Knows | Produces | On failure |
| --- | --- | --- | --- |
| Body and environment | Actual state and actual response | One realized change, a sensor reading when asked | Expose missing or inconsistent evidence |
| Estimator | Known initial state, past proposals and received evidence | Surviving explanations and their predicted states | Stop on empty support |
| Admission | Goal, all surviving explanations, currently offered actions | Admissible candidates and reason for exclusion | Remove candidates that violate a hard bound for even one explanation |
| Control plane | Released history, candidates, model summaries, remaining budget | One request to act, sense, finish or defer | No request, stale proposal or exhausted budget gives no further action |
| Evaluator | Independent realized state or archived outcomes | Local violations, remaining work, quality of decisions and costs | Missing coverage cannot earn conformance |

In a physical system the natural evidence record would identify the piece, stage, clock, measurement support, frame, units, calibration and interval of validity. Start with one synchronous simulated frame and integer step IDs. The estimator can have only one request outstanding. An observation must refer to the issued request, piece, step and queried cell. Invalid, stale, absent and duplicate responses cannot advance the tool. A committed cut may already have changed the piece when an observation fails. Never undo that change in the evaluator. Demand a new estimate before any future action. Preserve separate stop reasons for contradictory evidence, unavailable evidence, lack of an admissible improvement, and budget exhaustion.

The machine abstraction is an intention, one irreversible intervention and a new observation. In the first experiment the same cut is both productive and informative. The control plane can use explicit prediction, learned representations or both. Its score cannot relax a material bound or supply an observation. Atomic actions and exact reads are modeling choices. The design makes no claim to bound a continuous trajectory, infer fixture safety or detect an unmodeled change before harm.

## 2. Hidden-body experiment

### Domain and forward law

Use a finite two-dimensional integer lattice. Depth is an integer measured **down** from a known plane. A depth of zero means uncut. All units in this experiment are abstract. The model describes a height field sampled at cell centers. It has no side cavities, subcell features, holder, transport, force or dynamics between interventions. Each site i has a closed interval [Lᵢ,Uᵢ], with 0 ≤ Lᵢ ≤ Uᵢ ≤ 16. Preserved sites have both endpoints zero. A legal partial state satisfies zᵢ ≤ Uᵢ everywhere. Unfinished work is W(z) = Σ max(0,Lᵢ−zᵢ). Irrecoverable loss is V(z) = Σ max(0,zᵢ−Uᵢ). Also retain the worst single-site loss and its location. No cancellation between sites or signs is allowed.

Each candidate is a flat swept disc with center segment a→b and nominal depth D. The initial catalogue contains axis-aligned integer segments of length 0 through 4 in increasing coordinate order, D from 1 to 16. Both centers remain at least two cells from the domain edge. A dwell is a segment of length zero. The footprint F(r) contains every lattice point whose squared distance to the closed segment is ≤ r². Include tangent points and both caps. Measure the endpoint b after every cut. A separate probe reads one requested site without changing stock. Each cut or probe costs one decision. This cost measures interactions, with no claim about time or energy.

A stationary body h has a radius r ∈ {1,2}, response numerator g ∈ {2,3} and lost depth ℓ ∈ {0,1}. Each has prior mass 1/8. For one stroke define

```text
m = min(zᵢ for i in F(r))
t = m + floor(g × max(0, D − m − ℓ) / 3)
z'ᵢ = max(zᵢ, t)     for i in F(r)
z'ᵢ = zᵢ             elsewhere
```

This deliberate response law depends on the highest stock encountered by the stroke. It permits a different result on repetition. It is an identification problem with computable answers, without a fit to a particular material. For example, on a fresh footprint D = 6 gives 6, 5, 4 or 3 for (g,ℓ) = (3,0), (3,1), (2,0), (2,1) respectively. The endpoint says nothing about radius on that first stroke. A probe two cells to the side can resolve it. On a subsequent fresh footprint the least D that reaches exactly 6 is 6, 7, 9 or 10 respectively. Before the first observation a request for 10 could destroy a required floor.

The simulator keeps the realized stock and hidden body private. A policy never sees the true gain, radius, loss or current surface apart from sensors, except in an explicitly privileged comparison. Update each live stock by the chosen stroke, then retain only explanations consistent with the returned measurement interval. For a probe only filter. Endpoints of the interval count. Use exact point readings in the comparison. Test overlapping intervals separately. A body can remain unidentified while its next effect is sufficiently bounded.

**Invariant.** If the initial true pair is present, the body remains fixed, the law is correct and each interval contains the actual reading, the true pair survives. A probe preserves the actual stock and retains that pair. An admitted cut maps it to the actual successor and the sensor retains it. Induction therefore gives V = 0 for in-model episodes with an initially legal blank. This is a finite conditional statement. Test a changed body explicitly. It can remove protected material *before* an inconsistent reading becomes visible.

### Decisions and comparisons

For each feasible action compute the decrease in W separately for each live pair. Use the sum over pairs, equivalent for ranking to the equal-weight mean. Prefer larger worst-case progress on ties, then a smaller D and a fixed numeric ordering of segments. Zero gain is never productive. Every optimizer must apply the hard bound before ranking.

For each informative exact probe, partition the live pairs by their predicted reading. Sum the best achievable gain within each group, admitting strokes under that group's bounds. Compare to the best gain G from acting immediately. When at least two decisions remain, probe if the best conditional total exceeds 2G. This is a two-decision rate heuristic. It compares a probe followed by a cut with two cuts at the current rate. It does not evaluate the best two-cut sequence. If no productive stroke exists and no single probe immediately helps, allow a separating probe with maximum reduction in the number of indistinguishable pairs. Never ask again for a known fact. Break probe ties by total separated pairs and then site index. If all live states meet the goal, request a terminal inspection. If the budget is spent, or no useful action remains, stop explicitly.

Compare on identical catalogues, goals and interaction budgets.

- **Withheld feedback** propagates the prior and virtual stocks without conditioning on readings. It never requests probes. This isolates what a fixed history of actions can achieve.
- **Repeat feedback** estimates a nominal radius-one, full-response, zero-loss effect. It targets the greatest nominal work decrease among admitted strokes and repeats the last stroke if its endpoint came up short and the stroke remains admissible. Use actual endpoint readings to correct the nominal estimate there. Retain the same admission check as the passive estimator. Report no-effect repetitions and budget exhaustion.
- **Passive estimation** uses the endpoint to prune hypotheses after each stroke, without a dedicated probe.
- **Active estimation** can choose a probe as above.
- **Known body** begins with the correct single hypothesis and uses the same greedy ranking. This is a privileged reference. Greedy choice can waste actions even with perfect information.

For the repeated-command policy, only the estimator enforcing admissibility and completion uses the full set of possible bodies. The nominal ranker has its own approximation. Withheld feedback deliberately loses the information channel. Keep that distinction visible. A terminal inspection is one separate complete read of the grid at the end of each run, unavailable to the policy while acting. Charge and report it separately from interventions. Record achieved physical conformance on *all* episodes and successful declared completion only if the tool requested finish and the complete read agrees. No extrapolation of a partial observation can earn a pass.

### Challenges

Use multiple goals including a channel, a corner or island, unequal depths, a wide feature and a tight feature on the same blank, and a tight feature alone. Specify each by required and permitted sites. Supply no answer sequence. Include a task where the radius-two body cannot fit and the radius-one body could finish if it knew itself. Test a changed body, contradictory and stale observations, and a case where discovering a distinction should leave the decision unchanged. Show paired histories with **identical first choices** and different, better subsequent choices. Compare against the actual alternative at the same state in simulation. On new stock with a different goal, compare retaining only identified body parameters with starting over. Hold identity fixed for this transfer, then break it in the failure case.

Report every body × goal combination at common budgets. Include remaining W, V, worst local excess, interactions by type, live hypothesis counts, terminal status and stop cause. Preserve a trace sufficient to see what the tool knew when it acted. Uncertainty, a greedy local failure and physical impossibility have different meanings. Only assert impossibility with a separate argument for the specific task.

## 3. JEPA as a candidate for directing attention

### Decision and exposure

Give the policy a post-cut catalogue of recorded locations on one specimen. Its only action is to request the deviation at one previously unmeasured site. It gets that value and can revise its next choice. At a fixed budget k, let eᵢ be signed measured deviation in µm and score

```text
miss(k) = max over the whole catalogue |eᵢ| − max over the first k requests |eᵢ|.
```

Lower is better. The best possible policy that already knew the recorded answers has zero miss from the first request. The exact uniform baseline is derived in [study 10](../papers/frumentarii/10_sensing.md). The principal endpoint is miss(8). Report 1, 4 and 16 for context, the entire curve, individual specimen outcomes and both compensation strata. Average optimization seeds within each specimen first. Count the six B files as six specimen catalogues. Do not treat the 1,200 readings or multiple seeds as independent parts. There is no tolerance certification, time estimate or off-pool claim. Even the best policy could miss a defect outside the catalogue.

In [2302 and 2324](../papers/manifests/02_geometry.tsv) preserve the file's pocket, compensation condition, specimen number and selection method as numeric identities. Read signed deviation in mm and convert to µm. Keep XYZ in mm and five process descriptors in their declared units. Accept the exact stray header in A uncompensated, systematic sample 1 at the known position only. Validate all 30 CSV files, counts, finiteness, column order, decimal convention, and distinct positions within files. Missing sites stay missing. Do not pool random and systematic measurements of a single part. For this comparison use **only random selections**. Fit with the 12 A catalogues (1,500 sites). Hold back all six B catalogues (1,200 sites) from normalization, masks used to train, fitting, model selection and policy development. Descriptive properties of both families were inspected during the source audit. This is a declared family holdout after exploratory data inspection.

The release supplies the coordinates of the probed points and process summaries inferred from achieved motion. Assume the entire descriptor table is given *after* machining. A measurement releases one deviation. The policy cannot see the other deviations, any statistic of them, row order, sample identity, condition label or selection method. Provide a limited XYZ-only comparison. Establish a deterministic ordering by numeric coordinates for ties. Center spatial coordinates relative to the catalogue using only its public XYZ. Standardize from A. Preserve physical coordinates for distance computations. There is no evidence all these descriptors would be available prospectively or free of measurement effects on a running machine.

### Predictive model

Build a small joint-embedding predictor with a directly supervised readout. Its role is restricted to ordering available probes. At any decision each candidate q has visible geometry and optionally the five process descriptors. A permutation-invariant summary of observed values C includes presence, count, global signed and absolute statistics, and local readings with a distance to the query. A zero deviation and no observation must give different summaries. Encode context and condition on the offered query. Produce a vector p(C,q), then a scalar magnitude estimate w·p+b. Greedily select the largest score, reveal one signed value, update C and rescore.

For training, sample a whole A specimen uniformly, a budget prefix of 0 through 15 distinct sites, and a query outside that prefix. Build a target patch of the true signed value at q and its three nearest still-hidden neighbors by XYZ. Never include a revealed site in the target. An independent learned encoder produces v(patch). Both branches receive gradients. The target branch is entirely absent during replay. This is a small **joint-embedding auxiliary objective** inspired by [JEPA](../papers/frumentarii/06_jepa_foundations.md) and [VICReg](../papers/frumentarii/08_jepa_objectives.md). It is a test of the idea on measured patches, with no imported backbone, videos or pretrained weights.

The base loss is mean squared error in scaled absolute deviation. The auxiliary combines mean squared distance between p and v, a variance floor per channel and squared off-diagonal covariance on both branches. Compute statistics over the batch, guard zero variance and keep coefficients fixed before evaluating B. Match the student network, initialization, batch draws, normalization, update count and decision budgets for these ablations.

| Variant | What it tests |
| --- | --- |
| Direct | Same scalar objective without the auxiliary |
| Direct plus regularization | Does the student variance and covariance penalty alone explain a change? |
| Raw patch | A training-only readout predicts the same signed values directly. Does extra supervision suffice? |
| Joint embedding | Is there value in predicting a learned target for that patch? |

Document branch sizes, losses, normalization, fixed seeds and cost differences. Compare against conventional ridge regression from descriptors, the same mean plus GP residual updating, farthest-site coverage and exact expected uniform discovery. Give each the identical available pool. For the GP bonus use a specified multiplier on the posterior standard deviation. This is a heuristic spread term with a fixed kernel and diagonal term. It has no calibrated coverage claim.

Inspect what the network uses. Withhold the observed values during replay while still preventing duplicate selections. Shuffle candidate assignments at fixed context. Record predicted-vector variation *within* specimens as well as over all specimens. Evaluate a changed last reading and a perturbation of unseen future outcomes separately. A learner may vary globally yet ignore q, or score well from visible descriptors alone. Report the paired effects even if the learned objective loses. Consider JEPA for this role only if it improves held-out decisions against the direct, raw and conventional alternatives, with stable effects across specimens, both conditions and seeds. A promising result here merits further trials. It cannot determine the core architecture.

## 4. Can one observation calibrate a new body?

This is a descriptive replay of the [two NIST deposits](../papers/frumentarii/03_physics.md). The source audit already examined the recordings. At each of ten nominally matched conditions, compare Experiment 01 setup 1, Experiment 01 setup 2 and Experiment 02 setup 1. Treat the first two as different directions on a related physical setup. The comparison to 02 holds out an entire machine together with several other factors. There is no independent estimate of causality or population uncertainty.

Derive one retrospective load label per pass from the supplied three force channels. Use the exact idle correction, 120 ms bins, longest active run, trimming and median of resultant RMS specified in study 03. Preserve the censoring flag and repeat with 0.35 and 0.65 instead of 0.50 of the 99th percentile. Check the original sampling rate and relative sample times. Require a unique physical pass identity and consistent setup and condition metadata from the workbook. Reject conflicting labels or unmatched records. Exclude the two ambiguous duplicate passes and unmatched conditions. There is no fusion of clocks or use of future samples to drive an early decision.

Rotate the held-out setup. The principal comparison is 01 → 02. Use a fixed common test set of passes 2, 4, 8 and 10 (two feed levels at both speed magnitudes). Withhold these combinations on **all** setups when fitting. Use 1, 3, 5, 6, 7 and 9 on the source setups for a least-squares line in feed per tooth per speed. Give an observer exactly one target response from these six calibration conditions. Compare every possible choice on the same four queries. The observer sees the descriptor and measured response, with setup identity hidden. Test a frozen source estimate, persistence of the reading, additive residual, multiplicative gain and selection of the closest source response. Compare a calibration choice driven by agreement or disagreement of source models with the average over the six possibilities. A single calibration does not determine two free coefficients.

Score absolute prediction errors in N and a decision. Among the four held-out recorded options choose the one predicted closest to each abstract target load of 150, 200 and 250 N. Regret is the absolute distance of that option's **measured** label to the target minus that of the measured best option. These illustrative targets lie in the range inspected during the audit. They convey no operating recommendation. Report per target, per held-out setup and per calibration. Do not select a winning calibration on test outcomes and call it a policy. A good mean load prediction might leave the wrong ranking, and a matched load might conceal very different dynamics. Check the latter independently against the stationary impact result in study 03.

## 5. Reproducible evidence

Restore individual inputs by numeric ID from the [ledgers](../papers/manifests/). Verify the expected size and SHA-256 before use. Preserve existing files on a failed transfer. Keep acquired archives unchanged in ignored directories. Extract regular source files only into fresh working trees. Reject archive escapes, avoid links, executables and nested repository metadata. Preserve observations about an upstream revision even if a fresh download changes. Record missing or restricted inputs in the [shopping list](../SHOPPING_LIST.md). Separate third-party terms for literature, data, code and weights. Git contains original implementations, compact derived results and provenance.

Make the most consequential data failures reproducible. In the MachinePlan-10K audit use the signed difference across each pair of successive oriented triangle meshes. Compare magnitudes with the supplied removal field, flag inverted changes and retain part grouping in the median baselines. This tests the meaning of the import, with no assumption that a triangulation is a physical observation. In the NIST digital thread, require explicit serial and characteristic references for any association. Surface the unmatched and missing cases. No attempt is made to repair a join using row order.

All simulations run offline on a CPU. Downloading an input is a separate, explicit operation. No test silently retrieves a corpus or runs acquired code. Reproducible examples must also work in a standalone checkout without a sibling Blackbird workspace. Publish fixed conditions, negative results, decision traces or small aggregate tables and commands sufficient to reproduce them. No upstream files, absolute personal paths or local design materials belong in the repository.
