# Decision view review · evidence and interpretation

These hand checks use the [integer response law](../DESIGN_SPEC.md#domain-and-forward-law), [goal generator](../../src/fixtures.rs) and [decision rules](../INTERVENTIONS.md). They describe possible requests. Cases give goal, history and mask. Body numbers start at one. The [viewer](../DECISION_VIEW.md) should identify the actual winner from the recorded comparison.

## Keep the observation attached to its request

- **1146 / 0 / 255.** Dwell at (12,4). Reading 4 after a request for 6 leaves bodies 3 and 7 (mask 68). Reading 4 after a request for 7 leaves 3, 4, 7 and 8 (mask 204). Repeating on the latter footprint at 9 yields 7 or 6. At 10 it would yield 8 or 7, violating the ceiling of 7 for some survivors. A cache indexed by reading alone can recommend an inadmissible cut. Switch between these openings with the same displayed reading and verify the new support and mass, even when both branches choose 9. After a first reading of 7 the piece is finished. Show immediate stop and a survey.
- **941 / 1 / 17.** Probe (4,2) after the paid witness dwell. A zero permits the narrow sweep from (11,4) to (13,4) at 6. A five permits a wide dwell at (12,4) at 6. Switching the evaluator body can select a branch. It must leave the pre-probe stock hypotheses, scores, shortlist and chosen opening unchanged. Inspecting another opening always restarts from the same calibrated piece. Every member of a reading group receives the same second choice.
- **942 / 1 / 17.** Dwell at (12,4) and (20,4) at 6. Both bodies report (6,6) and mask 17 survives. Remaining work is 12 narrow and zero wide. Display zero declarations, one conforming survey and zero accepted pieces out of two. Even free stop ties the best declaration count here. Perfect primary coverage can accompany zero success. Keep the evaluator survey out of the evidence for declaring.

## Make quantities readable without color or hover

Use zero-based coordinates and a keyboard-readable cell table with lower bound, upper bound and depth before and after the action. Explain increasing depth downward from zero, protected cells and optional removal. Work and optional removal sum abstract depth over cells. The model supplies no length scale or elapsed cutting time.

- **1164 / 0 / 255.** A dwell at (20,4) requesting 5 and reading 5 satisfies one required unit. Narrow and wide remove 25 and 65 cell-depth units, of which 24 and 64 are optional. A single endpoint cannot distinguish these totals.
- **1461 / 3 / 1.** Dwells at (12,3) and (13,4) at 5 cover eight distinct cells. Count overlapping removal once. Optional removal totals 50 including 25 from calibration. This extra history costs two prior interactions, two later cuts including endpoint readings and one independent survey.

## Verify the comparison

Count all expanded openings, reading groups and legal second requests, including losing alternatives. Separate these counts from ranking all representatives and from one body's actual interactions. Validate even unselected branches by changing one recorded final reading and requiring generation to fail. Check the displayed winner against free stop and the entire shortlist under the full tie order. A strict example requires a declaration count difference. Scan in generator order including observed prefix order, since sorting numeric masks can change the first example. Keep the whole-study decision visible alongside outcome-selected illustrations.
