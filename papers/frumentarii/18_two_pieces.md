# 18 · When should the tool spend a piece on learning?

Suppose a tool can make one more change to the stock. It may make a useful cut on the part or mark a witness somewhere else. Change only the tolerance on **the following piece**. Can that change the right cut on this one?

The motivation is concrete. [Pinon et al., LeMémoire](https://arxiv.org/abs/2611.38780v1) condition a JEPA predictor on prior transitions across episodes. In their [paper](https://arxiv.org/pdf/2611.38780v1), §4.6 reports improved wrist-view prediction in 60 of 64 held-out episodes using memory from the corresponding scene. A different scene's memory raised mean error. Section 5 describes a fixed world while the memory grows and a separate test of adaptation after a switch. For irreversible work there can be a cost before adaptation begins. [Study 13](13_memory.md) gives an example in which the first contact after a change already destroys the piece.

The [single-piece comparison](../../docs/results/interventions.md) asked which alternatives a learned model should examine. The issue here is what a useful model would have to value. We can compute that target exactly in a small case. The following calculations use the project’s [finite response law](../../docs/DESIGN_SPEC.md#2-hidden-body-experiment). No additional articles or external software are needed to reproduce the arithmetic.

## Change only the next tolerance

Consider two fresh 13 × 5 blanks, one interaction per piece, the same fixed body throughout. The eight equally weighted bodies have radius 1 or 2, response numerator g in {3, 2} and loss ℓ in {0, 1}. On a fresh footprint a request d removes floor(g max(0, d − ℓ) / 3) at each site and reports the depth at the endpoint. Every action must respect the upper limit on every surviving surface. A declaration requires all surviving explanations to conform. The independent surveys never feed back into the choices.

- On piece A allow depth 1 everywhere on the radius-two disc centered at (3,2) and **require 1 at its center**. Allow up to 6 on a second disc at (9,2) as a witness. Preserve all remaining sites.
- On piece B permit the first disc only. Require its center to reach 5 with a limit of 5 on the disc in the **tight** version. Require just 1 with a limit of 2 in the **loose** version.

Only a dwell at a permitted disc's center can remove anything on piece A. A wide, full-response body is possible. Any displacement of its center or extension of its path leaves the disc. The two permitted areas are disjoint. The radius stays uncertain after the one observation because the two radii give the same reading. The same center restriction therefore applies to positive work on B. A probe on a fresh blank gives no information.

Here is the complete primary calculation. Counts sum over eight possible bodies, so up to sixteen pieces could pass. Each second choice can depend on the first reading. A new blank never inherits the prior surface.

| A opening | Readings for (3,0), (3,1), (2,0), (2,1) | A declared | B tight declared | Total tight | B loose declared | Total loose |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Stop or probe | No information | 0 | 2 | 2 | 6 | 6 |
| Part 1 | 1, 0, 0, 0 | 2 | 4 | 6 | 8 | **10** |
| Witness 1 | 1, 0, 0, 0 | 0 | 4 | 4 | 8 | 8 |
| Witness 2 | 2, 1, 1, 0 | 0 | 6 | 6 | 8 | 8 |
| Witness 3 | 3, 2, 2, 1 | 0 | 6 | 6 | 8 | 8 |
| Witness 4 | 4, 3, 2, 2 | 0 | 6 | 6 | 8 | 8 |
| Witness 5 | 5, 4, 3, 2 | 0 | 8 | **8** | 8 | 8 |
| Witness 6 | 6, 5, 4, 3 | 0 | 8 | **8** | 8 | 8 |

To reproduce a B column, group equal A readings. In each group compare d from 1 through 16 against the upper limit for every response. Among legal choices maximize the number that reach the lower limit. Feedback reveals the center exactly, so the count also gives the declarations. Multiply by two for the radii and sum the groups.

**Tight B.** Witness 5 selects requests 5, 6, 8 and 9 respectively on B. All finish. Witness 6 works too but spends 72 extra optional depth units on A over the eight bodies. The immediate part choice earns two now, yet the six bodies reading zero include a strong one-loss response. It prevents requests above 6. Only two of those six can then finish, in addition to the two with full response. Giving away the first two declarations buys four later.

**Loose B.** Use Part 1. After 1, ask for 1 on B. After 0, ask for 3. All eight finish B. The best diagnostic gives up two declarations for no benefit. In both versions the information already gathered at the start is identical. Ranking the next action by information alone misses the reversal.

## The value that survives the reset

Write M for the set of compatible bodies after a complete reading history. Define G(B,M) as the exact [two-intervention value](12_contingent.md) for a **new blank** with goal B and equal support on M. Use the actual remaining budget, which was one in the example. Values sum over possible bodies and carry the declaration count, physical pass count, remaining work, interventions and optional removal. Use the same priority order as in [the intervention study](../../docs/INTERVENTIONS.md#2--the-exhaustive-answer).

At a leaf on A, add G(B,M) to the current terminal value. At a paid choice add the effort on A and sum over its nonempty reading groups. Optimize within a group **before** summing over groups. The recursion follows by induction on the actions remaining on A. Any feasible policy has one choice on each observed history, and the fresh state on B depends only on M. Optimizing each B separately is therefore achievable. Equally, a policy with those readings cannot beat the optimal value on B. Sums count each body once per piece. No second multiplication by the group size belongs on G.

A useful reduction follows. On the last paid action on A, two legal choices giving the same partition of body IDs contribute exactly the same future term, even if they leave different stock or report different depths. For that partition retain the better **current** outcome, breaking ties by the canonical request. Do this separately for each possible opening and first reading. Earlier in a piece, the same reduction can fail because a later cut still touches that surface.

Two complications affect implementation.

1. In a one-piece problem a terminal probe cannot help if no body has finished. Here it can pay even when no member could finish A. A last measurement on a witness can reveal the radius needed on B. Pruning all such probes would reproduce the single-piece answer for the wrong reason.
2. Finishing A early makes further actions on it unavailable under the existing commitment contract. Do not silently use the spare interaction to inspect that piece, move a budget slot between pieces or grant a free view of its survey. These change the experiment.

For a new blank under a possible body change, M is a historical statement. Apply the specified transition before using M to admit a fresh action. An unannounced replacement with no bound can restore all eight possibilities. The old reading can remain correct for its piece while being useless for the next. If the stock persists instead, a new prior must preserve the paired surfaces of all still-possible histories. A reset on a fresh blank and a change midway through a piece are different problems.

## A strict prediction in the main catalogue

Take goal **1221** followed by **901**, two actions on each. Reuse the body across the boundary. The first target requires 14 in the middle and 1 immediately to its left. It has a radius-two permitted disc with ceiling 14 and a separate witness. The second requires 3 at x = 10 and 14 on row 4, and 1 in the middle. It has a radius-two permitted disc with ceiling 3. No second work patch occurs on either piece.

From the already measured [single-piece comparison](../../docs/results/interventions.md), the first job alone selects a center dwell at 14. It reads 14, 13, 9 or 8. The first group completes immediately. A request of 15 finishes both bodies in the second. The two weak groups request 15 as well, reaching 13 or 12. Neither can reach 14. Even taking the most productive legal first stroke and following with 16 limits them to 13 and 12. All four responses remain paired across radii. These outcomes give four declarations.

On 901, if **only** the response is known, the tool can hit the two outer tips with the wide body and then confirm with a ring probe. The narrow body cannot reach either tip with the admissible center dwell. No displaced center is legal while a positive wide footprint is possible. From blank the first productive contact alone cannot resolve the radius. If the radius is already known, a sweep from (11,4) to (13,4) when narrow or a dwell at (12,4) when wide suffices. The depth request is 3, 4, 5 or 6 for the four responses. The resulting comparison across eight possible bodies is

| First job strategy | First declared | Second declared | Total |
| --- | ---: | ---: | ---: |
| Make 1221 and carry what that reveals | 4 | 4 | 8 |
| Use both slots for a dedicated witness and ring | 0 | 8 | 8 |
| Make the center cut at 14 and probe the ring at (12,2) only after 9 or 8 | 4 | 6 | **10** |

In the last row the two weak responses use a measurement after they have **no** chance of completing the first piece. It preserves their chance to complete the second one.

Ten also bounds this example. Each weak response can earn only its two pieces on 901. For either strong response, a history resolving radius on 1221 must spend a slot sensing the earlier footprint. At most one cut remains. The only possible one-cut finish on the first piece is a depth-14 center dwell with full response, and it stops automatically before any probe. Reaching that target with the other strong response takes two cuts. Two material-changing center cuts on these disjoint discs cannot distinguish the radii. A second cut that cannot deepen the stock can act as a probe. For example, after a depth-14 request reads 13, asking for 1 at (12,2) reads 0 or 13 without completing the first piece. Therefore a strong response can earn either both first pieces and one wide finish on the second, or at most the two second pieces. Together these bounds give 4 + 3 + 3 = 10. The argument relies on the rule ending action at certain completion. An extra inspection after finishing can change the answer.
