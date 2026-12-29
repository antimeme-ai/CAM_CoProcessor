# Design review 01 · Hidden body, geometry and decision quality

Reviewed [the design, §§1–2](../DESIGN_SPEC.md) and [the research synthesis](../../papers/00_frumentarii_synthesis.md) on 2026-12-29. The review concerns the version using a strict conditional probe threshold of twice current summed gain, lengths 0–4, depths 1–16 and the eight stationary bodies. The calculations below are deductions from that finite law, with no machine interpretation. Coordinates start at zero and the examples start with a completely uncut blank. Write Fᵣ(c) for a dwell footprint.

**Judgment.** The joint estimator and in-model admission invariant are sound under their stated hypotheses. Keep the greedy policies as observable baselines. Their stop conditions and the response to an unidentified body need sharper meanings before an experiment can support the central claim. Three finite examples separate failure of the decision heuristic, failure to elicit information, and physical impossibility. They also give paired decisions with known counterfactual outcomes.

## 1. A useful measurement loses a tie against an imaginary second cut

On a 17 × 9 grid let d = (4,4), x = (12,4), p = (14,4). Put U = 6 on F₂(d) ∪ F₂(x) and zero elsewhere. Put L = 6 on F₁(d) ∪ {p} and zero elsewhere. Use three interactions.

On the first action, every positive stroke must fit its radius-two footprint because the full-response radius-two hypothesis is live. Only the two central dwells fit. The greedy policy chooses d at D = 6. Consider the two actual bodies with g = 3 and ℓ = 0. Both produce the observed endpoint 6, leaving precisely these two possible radii. All of F₁(d) is finished in both. The only required work left is six units at p.

| Second choice | Radius one | Radius two |
|---|---|---|
| Dwell at x, D = 6 | Endpoint 6, p untouched | Endpoint 6, p complete |
| Probe (4,6) | Reading 0 identifies radius one | Reading 6 identifies radius two |

The best immediate **summed** gain is G = 6. A probe followed by the appropriate cut yields 6 + 6 = 12. The strict comparison with 2G rejects the probe. After the x dwell the endpoint is identical in both worlds. A dwell shifted toward p is inadmissible while radius two remains possible. One final interaction cannot both identify radius one and finish p. Physical success in the radius-two world and knowledge of completion can now differ. Probing first permits either a dwell at (13,4) for radius one or at x for radius two, both at D = 6. Each world then finishes within budget.

**Correction.** Retain the stated rule as a two-decision rate heuristic if desired. Judge it against actual two-decision returns on this small case. For any first request, sum its immediate gains, partition its successor pairs by the reading that request really produces, then add the best admissible summed gain separately in each group. Include stopping with gain zero. For the two rows above that gives 6 and 12. Replacing the strict inequality with a weak one repairs this tie but still treats twice present gain as an estimate of two-cut progress.

This example also tests whether a proposal is scored against the right counterfactual. Evaluate both continuations from the **same realized state and information history** after the common first action. A comparison of different realized bodies alone cannot establish that the revised decision helped.

## 2. A zero-gain intervention can be the only way to learn

On the same grid put L = U = 1 on F₁(d), L = 0 and U = 6 on F₂(x), and preserve all other sites. Every initial probe reads zero. No robustly admitted stroke can progress on the tight feature. A radius-two, full-response body would touch protected stock. The active policy sees neither an improving cut nor a separating probe.

A legal dwell at x with D = 6 has zero immediate W gain for every body. Its endpoint identifies (g,ℓ) through 6, 5, 4 or 3. A probe at (12,6) then distinguishes the radii because all four responses are positive. For radius one a dwell at d reaches exactly 1 using D = 1, 2, 2 or 3 respectively. All four radius-one cases can finish in three interactions. The radius-two cases genuinely cannot fit. Without the second region, the same tight feature alone presents a meaningful unresolved ambiguity.

**Correction.** Distinguish an unavailable information channel from a policy that never considers diagnostic cuts. State whether removing optional material solely to learn is permissible and whether it has a cost beyond one decision. If it is allowed, retain the current policy as a comparator and score this three-decision alternative. If it is excluded, record the scope of any conclusion about what the tool can learn by acting.

## 3. Even a known body can stop at an unfinished reachable state

On a 9 × 9 grid let A = (3,4), B = (5,4) and p = (4,4). The two radius-one crosses intersect only at p. Put L = U = 11 on F₁(A) excluding p, L = U = 15 at p, and L = 0, U = 15 on F₁(B) excluding p. Everything else is preserved. Use the known body r = 1, g = 2, ℓ = 0. Only dwells at A and B have room to raise stock depth. In particular a stroke between them covers the preserved side neighbors of p.

- Greedy chooses A at D = 15. Its t = 10 gives 50 units of progress. B would give only 10. A at D = 12 next raises its minimum from 10 to 11 and gives five more units.
- W is now 4 at p. A is limited by its four upper bounds of 11. B has minimum 0, so even D = 16 gives t = 10. Nothing decreases W immediately.
- B at D = 15 can raise its four optional neighbors to 10 while p stays at 11. Subsequent requests at B with D = 16 give t = 14 and then 15. The five-action history finishes with V = 0.
- Starting with those three B actions and then the two A actions also finishes in five actions. Every action in that order is productive. At least two A actions are necessary to reach 11 on its exclusive sites. At least three B actions are necessary because its exclusive neighbors start at zero and the first two updates can raise their minimum to at most 10 and 14. A can never take p past 11.

**Correction.** Report a greedy stall explicitly. Known-body greedy is a reference for information, with no claim of optimality or ability to finish all feasible tasks. An action can raise the footprint minimum enough to enable later useful work without lowering W immediately.

## 4. Independent geometric feasibility criterion

There is a closed-form test of eventual completion for **one known stationary body**, an initially legal nonnegative integer stock, the full stated catalogue and no decision limit. Let H = 16 − ℓ − 1[g = 2]. For every unmet site i require

1. Lᵢ ≤ H.
2. Some allowed dwell center c covers i and every j in Fᵣ(c) satisfies Uⱼ ≥ Lᵢ.

These conditions are necessary and sufficient.

**Necessity.** The first stroke reaching Lᵢ starts with m ≤ zᵢ < Lᵢ and must have t ≥ Lᵢ. For g = 3 a positive advance cannot pass 16 − ℓ. For g = 2 a positive integer advance from m consumes a deficit of at least two and leaves at least one unit below D − ℓ. Hence newly reached depths cannot exceed H. The whole footprint must tolerate at least Lᵢ. A nearest point on an axis-aligned integer segment to lattice site i can be chosen at an integer center by clamping one coordinate. That center is permitted by the same edge margin and its dwell footprint is contained in the segment footprint.

**Sufficiency.** While an unmet site remains below Lᵢ, its witnessing footprint has m < Lᵢ. Request D = m + ℓ + 1 for g = 3 or D = m + ℓ + 2 for g = 2. This stays within 16 by the cap and produces t = m + 1. Every site in the footprint permits that depth and existing deeper sites remain unchanged. The minimum rises by one. Repeating reaches Lᵢ. Subsequent legal actions preserve the lower bounds already attained. Repeat for each unmet site. A starting site already deeper than H needs no such test if it already satisfies its lower bound.

Equivalently, on each depth slice remove forbidden centers by eroding the permitted site set by the discrete disc, intersect with the allowable center lattice, then dilate by the disc and check required coverage. This tests geometric feasibility and gain limits independently of a search policy. It says nothing about a particular budget or a single policy under hidden bodies.

An independent footprint count for a length-k segment is 5 + 3k sites at radius one and 13 + 5k at radius two. Each unit extension adds one column of 2r + 1 lattice sites. Verify the actual identities of tangent, cap and excluded diagonal sites as well. A count alone can miss a translation. The single m over the whole stroke makes segment splitting physically consequential in this model, even when the footprints have the same union. A sequence of dwells has different intermediate minima and more observations.

## 5. Sensor and authority boundaries

- **Silent transfer failure.** Carry a previously identified radius-one, full-response, zero-loss body to a fresh target L = U = 1 on F₁(d), with all else preserved. Let the actual radius silently become two. A D = 1 dwell gives the predicted endpoint exactly, yet destroys eight preserved ring sites. V = 8, worst local loss 1. The estimator can confidently request finish. No contradictory endpoint need ever arrive. The independent final read must reject. Scope the in-model induction to the unbroken identity assumption.
- **A reading is the post-action depth at b.** If the old endpoint is deeper than t, the reading is the old depth. In the B preparatory action of finding 3 the shared site stays at 11 as its neighbors become 10. Do not equate any arbitrary local reading with stroke response. Similarly a finite interval that contains truth preserves support but generally does not imply equal posterior weights. Restrict equal-weight expectation claims to the noiseless, deterministic, uniform-prior case.
- **Commit and completion semantics.** Propagate the estimator after a committed action, never on a rejected or superseded proposal. Invalid evidence must leave the physical transition intact and withhold further admission. Define precedence for completion on the very last paid action. If all live states meet the goal, the separately charged inspection should remain requestable at zero intervention budget. Record whether the tool requested finish before exposing the evaluator-only terminal result.
- **Repeated feedback.** On a fresh footprint D = 6 with g = 2, ℓ = 0 the successive endpoint readings are 4, 5, 5. The same command will never reach six. Clarify whether “came up short” compares the endpoint to D or the site requirement. If repeated admissible stalling consumes the budget by design, retain that result but include the passive estimator as the consequential comparison. Defeating repetition alone is weak evidence.
- **Probe and tie definitions.** Score a separating probe by the number of unordered live pairs separated, equal to (n² − Σ nᵥ²)/2 for group sizes nᵥ. A sensor reading known at an earlier step may be informative after another action. Test informativeness against current predicted stock. Define gain zero for an empty productive catalogue, merge duplicate length-zero candidates and specify numeric rank order. Count only probes that can affect a remaining decision or distinguish completion.

The core invariant needs no stronger claim. Exact feasibility, a safe action now, knowability of completion, and success under a specific budget are four distinct questions. The examples above make their answers independently observable.
