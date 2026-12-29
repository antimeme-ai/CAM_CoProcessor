# Independent review of the inspection decision

Reviewed [design §3](../DESIGN_SPEC.md#3-jepa-as-a-candidate-for-directing-attention), lines 68–101, SHA-256 prefix `ecfc4c8b4680`, and the [research synthesis](../../papers/00_frumentarii_synthesis.md), prefix `08c5b8badc74`. This is a design review. The examples below are counterexamples constructed for the review unless explicitly attributed to the corpus.

**Verdict.** A retrospective, finite-pool comparison of where to spend eight probes is well motivated. Three claims require separate evidence. A policy can find a large error, benefit from seeing previous readings, or owe that benefit specifically to the joint-embedding objective. The current comparison can establish the first. I would resolve findings 1–3 before claiming the other two, and fix the evaluation choices in 4–6 before any comparative run on Pocket B.

## 1. A better initial guess can explain the entire apparent improvement

**High impact, lines 78, 86 and 101.** Suppose a geometry-only scorer hits the largest recorded deviation on probe one. Its miss is zero forever. A model that learns an equally good static ranking can win over an adaptive baseline even if every later score is invariant to every reading. Conversely, an adaptive policy that starts poorly has more room to reduce miss. Comparing the decline between probes one and eight alone reverses the confound.

Retain the full-policy comparison. Alongside it, distinguish two tests.

* **Dependence.** From an identical prefix, change just one purchased reading while preserving its location, count, candidate pool and validity. Compare the candidate scores, ranking and next choice. A changed vector with the same ranking gives no evidence that the measurement changed the decision.
* **Usefulness.** Evaluate a common starting location, fixed without outcomes, for each policy on each specimen. Compare the subsequent seven choices with a fixed descriptor-only ranking and a policy deprived of readings. Keep the visited sites and budget visible in the deprived case. The scorer still evaluates the actual purchased sites. A policy that misses less with real readings shows value under this comparison. Report when the shared start already discovered the maximum.

Withholding by setting observations to zero would fabricate evidence. Feeding an empty-history token at every later budget can itself be out of distribution. Include a static opening ranking from each fitted scorer, or a matched model trained with locations and count but without readings. State which control was used. Never retune a prefix from B outcomes. A fixed-history sensitivity test and a freely diverging replay answer different questions.

## 2. A missing crossed control can credit the learned target for a regularization effect

**High impact, lines 88–99.** The joint arm gets neighboring signed labels through a learned target **and** regularizes the student vector. The raw-patch arm is only specified to get signed labels. A possible table of misses in µm is direct 8, regularized direct 7, raw 6, joint 4. If the missing raw-plus-student-regularization arm achieves 3, the conclusion about the learned target reverses. Separate individual controls do not rule out an interaction.

Include a raw-patch arm with the same student variance and covariance terms as the joint arm, whether in addition to the current raw arm or as the primary matched raw comparison. Use the same signed patch, masks, scaling and reduction over examples. Disclose the extra target-side parameters and gradients. Preserve the same student initialization, actual minibatch identities, contexts and update counts even when one arm consumes extra random draws. Equal seeds alone do not ensure equal draws. A win then supports this particular joint-target recipe. It cannot isolate every contribution of the target architecture.

## 3. Available columns can contain the answer even when the target column is sealed

**High impact, lines 80–82 and the synthesis's inspection trial.** On a plane with normal along X, suppose a reported coordinate is the achieved X coordinate and the intended plane is fixed. Then a linear function of X can recover deviation. Removing the process descriptors leaves this shortcut intact. Permuting hidden outcomes while freezing the public coordinates would pass a software isolation test. The [source definitions](../../papers/frumentarii/02_geometry.md#paired-probe-deviations-and-simulated-conditions) identify probed locations but do not establish that each coordinate is a nominal target available independently before probing. The deposit leaves this possibility unresolved.

Keep the claim conditional on a supplied post-cut catalogue and preserve a separate XYZ-only result. A strictly prospective claim requires independently available query coordinates and descriptors. In the absence of that evidence, a useful sensitivity is a second, coarser public coordinate representation fixed on A, calculated without deviation values. Changes under coarsening could also reflect real spatial structure.

There is an additional shortcut in [study 02](../../papers/frumentarii/02_geometry.md). Random A catalogues have 100 sites without compensation and 200 with it. B has 200 in both strata. Pool size, sampling density and the distribution of centered coordinates can proxy a hidden condition. Hiding the condition label does not make the groups exchangeable. Exclude file and row identities from the features, state the access to full-pool statistics, retain the two compensation strata and balance specimens explicitly. Reset all history, caches and fitted per-specimen corrections. Many B coordinates recur across compensated specimens.

## 4. Magnitude regression and discovery reward can prefer opposite probes

**Decision utility, lines 75, 86 and 99.** At the last probe, let the current largest absolute reading be 10 µm. Candidate A is certainly 11. Candidate B is 0 or 20 with equal probability. Regression on absolute values prefers A, since 11 exceeds 10. The expected increase of the discovered maximum is 1 for A and 5 for B. Even perfect conditional means can give the worse decision.

Use the same readout and ranking for the primary representation comparison. Describe its scope as a greedy magnitude policy. A useful additional control directly ranks the conditional expectation of `max(|e| − b, 0)`, where b is the observed best and starts at zero. This quantity is computable as a training label on A from the supplied prefixes. A GP alternative must specify whether it models signed error or magnitude. For a signed predictive variable X, the improvement is the sum of the positive parts of `X − b` and `−X − b`. A magnitude GP uses only the upper tail. Zero spread reduces to a deterministic improvement. The final-probe comparison is exact. Earlier choices may gain information valuable later, so this control is greedy as well.

## 5. Some apparently minor conventions can choose the winner

**Reproducibility, lines 82–101.** Four evenly spaced neighbors can be tied for the three target slots. Rotating file order then changes the auxiliary objective, even when the deployed argmax has deterministic ties. A GP with tied scores can make the same mistake at evaluation. Specify the following conventions together.

* Order all ties, including the first coverage query, target neighbors and score ties, by one public coordinate key. Exclude q itself from the three neighbors. Keep q in a fixed slot. Distinguish raw physical distances from feature standardization. Independently permuting input rows should preserve the trajectory when mapped back to locations.
* Define how prefix length, prefix sites and queries are sampled. A uniformly chosen prefix is a useful diagnostic but may leave a model unfamiliar with the clustered locations selected by its own high-score policy. Specify the specimen weighting in normalization and conventional fits. A pooled row fit gives a 200-site specimen twice the influence of a 100-site one.
* Freeze inference parameters, learned normalizers and batch statistics. Score the same specimen alone and beside a different one. The second specimen must not affect its choices. For a fixed prefix, replace every unrevealed value including q and all its target neighbors. Require unchanged per-candidate outputs before the next release. Recompute the evaluator separately. An unchanged argmax alone can conceal leakage.
* At a fixed specimen and prefix, inspect variation across candidate q and the relation of that variation to the scalar score. Batch variance can come entirely from between-specimen differences. Even within-specimen variation can reside in a subspace ignored by the readout. Preserve a deterministic failure outcome for invalid or duplicate choices, nonfinite scores and failed solves. Report failures in the original denominator.

## 6. “Stable” needs an interpretation before the protected comparison

**Inference, lines 78, 80 and 101.** Consider six paired improvements, measured as competitor miss minus joint miss in µm, of +8, −1, −1, −1, −1 and −1. The mean is positive while five specimens lose. A pooled seed average, a different comparison for each specimen or selecting the most favorable budget could make this look convincing.

Lock the principal descriptor exposure, budget 8, control list, checkpoint rule, seeds, numeric tie tolerance and the definition of a consistent benefit before examining comparative B scores. If a method is selected on A, keep both A selection schemes of each specimen together and respect the reported tool-change blocks. The systematic files must stay outside the random-only fit. Use the same fixed comparator across specimens for each contrast. Report all six paired deltas, the mean in each compensation stratum, wins, ties, losses and the effect of deleting each specimen. Keep seed variation nested. Mixed or negligible effects deserve an inconclusive verdict. Six catalogues from one family cannot support a population-level claim that JEPA improves control.

## No finding on physical authority

Sections 1 and 3 and the synthesis keep the learned probe ranking outside admission, measurement and terminal scoring. The proposed performance metric measures discovery among offered sites. It cannot certify unsampled stock or predict what a different intervention would have made. Preserve that boundary even if the replay succeeds.
