# Inspect one decision inside the tool

A reproducible [intervention comparison](INTERVENTIONS.md) still leaves a question for the person examining the design. Which possible action was overlooked and what would the tool do after a reading? The [first replay](results/body.md) shows realized histories. This view must also expose alternatives that could have been considered at the same instant.

## A bounded inspection

Produce one portable HTML document showing selected states from the intervention study. A reader can inspect it without running the experiment. Keep the visibility boundary clear. The choice display has the goal, paid observations, surviving body estimates, admissible first actions and the selected order. A labeled evaluator view reveals what every continuation could achieve. Selecting a different possible body must never change the ordering for a fixed state. Only the branch and its consequences can change.

Use data from the actual run. Keep the work offline. No external fonts, scripts, weights, images or service calls in the viewer. Retain the integer grids, physical units of the model, representative requests and Bellman order. Scores for learned methods are predictions. They can lie outside [0,1] and are not probabilities. Only the post-search count and survey can establish whether a simulated piece meets its goal. Label exact hindsight and outcomes for candidates that never received a continuation in the restricted computation. Do not silently let an inspected alternative affect the real decision.

## Comparisons

Give the reader the same state and these choices of ranking. Use Progress, Cut and probe, Progress and information, Direct, Raw, Joint and the unrestricted reference. Each learned method uses its own student fitted with seed 11. Joint at width two and the full reference have independent execution records from the native passes. Label the remaining selections as reconstructed from their proposals and the audited trees. Use widths 1, 2 and 4 for each restricted ordering. A different representative with the same number of declarations earns full primary credit. Show both the difference in declaration counts and the chosen request. Always keep the whole-study decision visible. At each width distinguish the cost of search (how many openings and reading groups were examined) from the work on a particular body (calibration, optional probe or cut, and a final survey). Show the best actual action inside the shortlist, with free stop, even when it is second or fourth by score. Let the reader inspect a different admissible opening while preserving the original choice as a reference. Expose both a declaration and the independent conformance result. Mark the cases where those disagree.

Use these fixed tests.

| Goal | History | Mask | What can be learned |
| --- | --- | --- | --- |
| 1146 | 0 | 255 | A shallow cut on a blank can preserve more options than full immediate progress. |
| 1164 | 0 | 255 | A unit requirement on the second patch offers a place to learn a response. |
| 941 | 1 | 17 | A reading on the witness distinguishes a sweep from a dwell. |
| 942 | 1 | 17 | A physical pass can be unconfirmed. |
| 1461 | 3 | 1 | With a known narrow body two different cuts may be needed. |

Also show the first primary state in generator order where Joint loses to Progress and information, the first where it beats Direct and the first where it loses to Direct at width two, when such states exist. Compare strictly by declaration count using seed 11, on 5,760 primary observer states representing 17,280 trials. Deduplicate identical states and retain all reasons for including them. Mark all outcome-selected examples. Report how many opportunities were scanned, and link to the full result outside the viewer. These examples illustrate choices and cannot estimate performance.

## Integrity of the illustrated branches

Each alternative is a recorded first request and a deterministic continuation per nonempty reading group. Use the existing environment to materialize the initial, intermediate and terminal surfaces. A survey result appears only after the final decision, including an early stop. Distinguish the prior dwell, any prior probe, the scored interventions and the terminal survey. For goal 942 both bodies can read 6 after work on both patches. Preserve the same unresolved mask, zero declarations and one physically conforming piece. Never interpolate geometry between actions. Verify the observations, surviving groups, material counts, order and all displayed decisions against the same cohort's audited records. Treat mismatched outcomes or missing models as errors. A failure to generate a view must not alter any recorded result.

Provide legible keyboard and pointer controls, tabular numerical values, distinct selected and inspected states, and a narrow-screen layout. Show meaningful information on first load without a setup form. Make the physical decision, the observation that changes it and the resource cost visible without reading source code.

## Scope after review

Keep the primary denominator of 17,280 trials in view and identify the paid-ring control separately. Use the original score order, including ties to even. Never reconstruct the ranking by rounding a displayed decimal in a browser. The four recorded proposal slots are the only ordered prefix. List all further choices by canonical code. Keep the distinction between an aggregate declared count and one body's observed result. A reader must be able to inspect the range of possible depths before the evidence resolves it.

The [comparison](reviews/07_view_comparison.md), [material](reviews/07_view_material.md) and [evidence](reviews/07_view_evidence.md) reviews give acceptance cases. Source arrays must come from the same retained run, including offers, proposals, student scores, full and restricted execution and audited outcomes. Reject missing or fallback scores. A standalone output must contain only the selected states and original, offline presentation code.
