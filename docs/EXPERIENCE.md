# What should the tool learn on this piece for the next one?

A blank changes when it is replaced. Some facts about the body may survive. The tool can cut for the present goal, make a measurement that helps later, or find an action that does both. Treat deciding *what to learn* as part of making the parts.

This experiment follows the [body study](results/body.md), [two-intervention comparison](results/interventions.md), [limits on inherited evidence](../papers/frumentarii/13_memory.md), [one-bit calculations](../papers/frumentarii/15_rule_limits.md), [cross-episode memory study](../papers/frumentarii/16_experience.md), [measured contacts](../papers/frumentarii/17_contact.md) and [two-piece reversal](../papers/frumentarii/18_two_pieces.md). [LeMémoire](https://arxiv.org/abs/2611.38780v1) motivates a memory-conditioned predictive model as a possible control component. The earlier learner missed chances to finish even within one piece. Before fitting another neural model we want to know the attainable value of memory, how to acquire it and when carrying it into a new job violates the premises of a decision.

## 1 · What belongs to a piece

Use the existing [body, stock and observation law](DESIGN_SPEC.md#2-hidden-body-experiment). All actions, readings and costs are abstract and offline. At the start of an independent trial make all eight bodies equally likely. Body index i from 0 to 7 encodes radius r = 1 or 2, gain numerator g = 3 or 2 and lost depth ℓ = 0 or 1. Its binary digits are (r−1, 3−g, ℓ). Show the reader numbers 1 to 8. Body i has mask 1 << i. Keep private truth strictly in the environment. The policy operates on the goal, the action and reading history and the set of compatible body and surface pairs. Every proposed action must respect the upper limits in all surviving pairs.

Within a piece preserve those pairings. At a piece boundary leave every surface, transaction, outstanding request and budget with its original job. Start a **fresh blank** with a new job number. Transfer only what still follows from the actual paid evidence and the stated persistence assumption. A future survey never supplies an observation, even after its piece ends. No policy receives a raw body index, an answer from an unexecuted action or a privileged feasibility label. Record a declaration precisely when all surviving estimates meet all requirements. A fault prevents a declaration. When every estimate is complete, no more paid actions are available on that piece.

Give every piece exactly one independent full survey after the decision. Record declarations D, conforming surveys P, accepted pieces C (both), required work left W, protected loss V, interactions I, probes and optional removal O. Optimize the sum over possible bodies in the order (D, P, −W, −I, −O) as in the [intervention study](INTERVENTIONS.md#2--the-exhaustive-answer). Break exact ties by the canonical request, stop first. Under valid persistence require V = 0 at every step and C = D. No gain in the objective can pay for a violation.

Use the same [1,620 goals](INTERVENTIONS.md#3--problems-fixed-in-advance). Families 1–5, goals 1–900, supply fitting values. Families 6–9, goals 901–1620, supply comparisons. All shapes have already been studied. The analytical examples, property totals and the one-bit ranking informed this design. Treat them as predictions to reproduce, without claiming an unseen test distribution.

## 2 · What is worth remembering?

Separate the value of an answer from the cost of obtaining it. Use goal 1 as a preceding diagnostic piece. It requires three units at the center of its work patch, so it remains unfinished after two interactions on its separate witness. On that witness dwell at (4,4) at depth 5 and probe (4,2). Observe the endpoint and ring through the normal tool. This costs two actions, one probe, the witness stock and one survey. The four endpoint depths 5, 4, 3, 2 resolve the four responses. The ring distinguishes radii. Use these readings to construct the compatible set. On the next piece the body is stationary and the stock is new. Supply only the specified answer from the previous history.

As in the original comparison, consider three current-piece protocols. Start from the blank, after a depth-5 witness dwell or after a depth-7 witness dwell. The paid current history is separate from the previous witness and has the usual cost. Each leaves two further actions. Match the no-memory reference to the original 17,280 trials. Do not mix in the two extra ring histories. Record costs on both pieces separately. As a lower-cost material check, dwell at 3 instead and retain just the positivity of the ring reading. The narrow bodies all read zero and the wide ones read 3, 2, 2 and 1. This also takes two interactions, spending 144 optional units across eight old pieces instead of 252. Report it separately from the common acquisition. The preceding witness is a diagnostic expense in this comparison. Section 3 instead charges learning to a real goal.

- **Properties.** Keep every subset of radius, gain and loss, including none and all. Reinitialize all forgotten possibilities. Reproduce the [analytical counts](../papers/frumentarii/15_rule_limits.md) by summing the measured current outcomes over physical bodies. Compare the explicit two-opening rule with unrestricted search. The rule has no exemption from counterexamples outside its original starts.
- **A fixed binary question.** A one-bit code separates the bodies into a nonempty proper subset and its complement. Test masks 1 through 127 for the side excluding body 8. Uneven splits have their actual trial weights. Select a single question by the greatest number of declarations under unrestricted search across all 21,600 fitting trials, ties by smaller mask. Use it unchanged in the comparison. Record all 127 totals in each fold under unrestricted search and the explicit rule. Publish the maximizing held question as a retrospective bound.
- **A question chosen for the present goal.** Keep the old transcript available, select one binary query **before** seeing its answer, after seeing the current goal and any current paid readings. For each query sum the exact attainable declarations over the nonempty intersections of its two sides with the current support, then maximize over queries, ties by smaller mask. A constant question within the support is allowed. Report the exact result under unrestricted search. This asks for one bit from a larger memory. The fixed code cannot ask a different question after discarding the transcript. Charge the distinction in storage, information and lookahead explicitly. Also choose a question for the goal alone by summing those counts across all three current protocols and their reading groups, then maximizing once. Predict 10,564 for this timing and 10,594 for the later question [from the subset values](../journal/0040_experience_studies.md). A recorded summary never gets to encode unreported facts in its timing, query selector, transaction numbers or presence.

Compute the coupled starts from the actual old reading groups and new paid readings. Factoring identical subproblems across questions is valid. The evaluation must recover each physical run, including observations, survivor masks, actions and final survey. A one-bit experiment diagnoses relevance. There is no physical limit of one bit on the proposed tool.

## 3 · Earn memory through work

Use every ordered pair (A, B) of the 720 comparison goals, including equal goals on separate blanks. Start each pair cold with a fixed hidden body. Allow **two interactions on A and two on B**. No prior calibration is provided. No slot can be banked. Both pieces count. There are 518,400 goal pairs, 4,147,200 two-piece trials and 8,294,400 pieces per policy. These are repeated exact evaluations on shared goals, not independent samples of machining.

For a new goal B and surviving mask M let G(B,M) be the unrestricted, two-action outcome on a fresh blank summed over M. The prior is uniform on the subset. A leaf on A contributes the outcome of stopping there plus G(B,M). Optimize backwards over shared actions and their complete observed reading groups. The [derivation](../papers/frumentarii/18_two_pieces.md) explains why the group sizes must not be multiplied in again. Include late probes when **no** member can finish A. A measurement can change what is possible on B. Reaching certain completion still ends A.

The following policies all use unrestricted search for the new piece B with their designated prior. Only Choose a strategy and Plan both use the identity of B on A among the nonprivileged policies.

| Policy | On A | At the boundary |
| --- | --- | --- |
| Reset | Optimize A alone | Discard all evidence |
| Radius when known | Optimize A alone | Retain only the radius if every surviving explanation agrees. Otherwise admit both radii and all responses. This record includes an unknown state. |
| Carry | Optimize A alone | Carry the surviving mask |
| Witness | Spend both actions on the depth-5 witness and ring | Carry the surviving mask. A is unfinished. |
| Average future | Optimize A plus the mean future over 900 fitting goals | Carry the surviving mask |
| Best blind | As in Average future, using the comparison mix of 720 possible B goals in hindsight. Choose once per A, before the specific B is known. | Retrospective upper bound for a policy ignorant of B on A |
| Choose a strategy | Compare the combined outcomes of the complete Carry and Witness strategies for this B | Commit to one strategy for A, ties favor Carry |
| Plan both | Optimize A with G(B,M) at its leaves | Carry the surviving mask |
| Known | Start with the correct body on both pieces | Privileged upper bound |

On B the only input about the preceding piece is the specified support mask. In particular, Radius when known uses 15, 240 or 255 even if the old policy and the existence of an answer could reveal additional information. Evaluate all traces on their **actual** bodies. An old singleton conservatively widened to four bodies still contributes one trial. Reusing the sum or mean over that wider group can give the wrong answer. Verify counts of 162 narrow, 162 wide and 5,436 unknown messages per B across all A, as [predicted from cold histories](reviews/09_cross_learning.md).

The Average future policy fits 255 continuation values by sample mean on the fitting goals only. At a leaf with surviving mask M, add the sum of G over those 900 goals to 900 times the current outcome. Include the same factor on all current effort. This makes the comparison exact on integers. At execution on B use the real goal. This policy has no B-specific foresight on A. It is a small explicit control model that can be removed or replaced. Apply the same arithmetic with 720 in Best blind. The gap between Plan both and Best blind prices exact knowledge of the next goal. The gap between Best blind and Average future measures the effect of using the fitting mix.

The primary comparison is the number of accepted pieces. Report A and B separately, both pieces accepted, neither accepted, and the total. Show counts of gains and losses on matched trials, including pieces A forgone to finish B. Count different openings, different continuations on the same opening, and how much the tool learned from its own work by the boundary. Include the full distribution of possible bodies, the proportion that resolve radius and the actual cost of probing and optional removal. Report timing for generation, fitting and reuse separately from physical actions. Any gain from knowing the next goal should be visible separately from any gain from remembering the last one.

Check the following bounds per goal pair after summing over bodies. Plan both must equal or beat Choose a strategy and Average future. Choose a strategy must equal or beat either strategy. Carry can always attain the Reset declaration count by ignoring evidence. Giving every decision perfect knowledge bounds declarations from above. For each A summed across all B and all bodies, Plan both must equal or beat Best blind, which must equal or beat Average future and Carry. A tighter upper bound than Known gives A its best cold count and B its best known-body count. There are at most (766 + 3,924) × 720 = 3,376,800 accepted pieces. Witness always yields 3,924 × 720 = 2,825,280. These inequalities concern counts over bodies. Individual bodies need not improve. Verify the cases with an independent uncompressed oracle on small grids and by executing the chosen branches through the actual observer and environment.

### Predictions before the comparison

The [independent search review](reviews/09_cross_search.md) tightens that last upper bound to **3,376,718**. Expect Plan both to exceed Choose a strategy by at least 82 and Best blind by at least 80. For each of 80 identified pairs of second goals the same opening on A cannot attain both optima. These are aggregate bounds after summing the eight physical trials in each case.

- On 901 → 902, spend both slots on the witness. The pair should earn 8 declarations.
- Change only the allowance on the next piece, 901 → 912. Open on the work patch at 3 and probe after every reading. The pair should earn 9. After readings of 2 or 1 no continuation can declare A. Spending the second slot on a cut could still get three more pieces to pass a survey.
- On 1221 → 901 expect 10. Only the two weak responses use a second slot to learn the radius. The full zero-loss response stops before any further measurement.
- Treat a difference from these predictions as a reason to compare the actual histories to the hand calculation. Preserve all first measurements and any correction.

## 4 · When evidence expires

Analyze a body change between pieces only. Keep the piece boundary outside every pending transaction. Acquire the previous depth-5 dwell and ring as in §2. For every comparison goal and current protocol, cross all eight previous bodies with all eight current bodies. That gives 138,240 trials per rule, including 17,280 unchanged controls. Break down by unchanged, changed depth response only, changed radius only and both. This is an exhaustive challenge, not a model of failure rates.

The [contact study](../papers/frumentarii/17_contact.md) shows why even a measurement can entail a remount. The contract must cover any such disturbance. At the boundary consider a stationary contract, a contract preserving radius while allowing any response, a contract preserving the response while allowing either radius, and an unconstrained replacement. From the old witness, initialize the **union** of compatible new bodies specified by the contract. Apply the current paid prefix and unrestricted search. A contradicted reading ends that run immediately. A contradiction after an action cannot undo its effect. No observer ever changes its prior using the hidden transition label. The evaluator stratifies after execution.

Each contract is valid on some strata and deliberately false on others. On valid strata verify zero loss and no false declarations. On invalid strata report damaged pieces, protected depth lost, false declarations, conforming but undeclared pieces, conflicts before contact with the work patches, conflicts later, and loss despite entirely compatible readings. Include one fully traced pair of indistinguishable histories. A consistent old reading is insufficient authorization after the assumed persistence period ends. The widening operation here uses fresh surfaces only. It offers no claim about a body that can change within a piece.

Use the [contact review](reviews/09_cross_contact.md) to check a silent shortfall, silent excess and a contradictory response received after loss. Record the first excess and first conflicting observation separately, even when they occur on the same paid action. Measure conformance with both W and V zero. A piece can meet every lower bound yet have lost protected material.

The old response and radius can be remembered separately. A surviving restriction follows from the assumed contract alone. A hidden change in a forgotten property need not invalidate a still-true assertion. Release the canonical request actually chosen under that belief, even if a different command was equivalent under it. A new body can distinguish the commands. In particular, two requests may have given the same depth only at the old loss.

| Contract | Valid current trials | Expected valid acceptances | Expected current calibration conflicts over all trials |
| --- | ---: | ---: | ---: |
| Stationary | 17,280 | 11,772 | 63,360 |
| Same radius | 69,120 | 41,792 | 0 |
| Same response | 34,560 | 7,584 | 63,360 |
| Unrestricted | 138,240 | 27,296 | 0 |

Compare accepted counts on valid rows to the corresponding unrestricted planning runs in §2 multiplied by the number of compatible earlier bodies. The old diagnosis is always charged separately. The current dwell cannot reveal a pure radius change. Dwell 5 detects every response change, dwell 7 leaves weak responses with the two losses together.

## 5 · Decisions the evidence can support

Use the exact comparisons to identify whether learning from work, paying specifically for diagnosis, or choosing a diagnostic in view of the next goal changes outcomes. If a simple strategy recovers everything, establish that limit. If room remains, state the amount and identify which decisions can change. A neural control component must beat a baseline with the same observations, memory, physical and computational budget. Comparing a memory-conditioned predictor to an amnesiac learner cannot isolate a benefit from the predictive objective. No change in this study promotes the earlier Joint model or grants a learned component authority over a material limit.

Keep the complete study available without external inputs. Publish readable comparisons, exact selected traces and compact numerical tables. Retain the intermediate data needed to check each claim locally. No connection to a machine, settings or actuation code belongs here.
