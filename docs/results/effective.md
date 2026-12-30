# Can an irrelevant tolerance spoil the previous piece?

**Yes. On A3929 followed by B4886, lifting one ceiling on B from 4 to 16 cost five declarations on A.** The simulated tool still cut the edited site to 3 on B for every possible body. No legal physical action gained or lost permission. The learned forecast changed the opening on A.

We can eliminate this failure for *every* physically equivalent drawing under the [finite contact law](../EFFECTIVE.md). Give the two forecasters the tightest valid ceilings that preserve all contact limits. On 6,121,816 edited drawings, this removed every message switch caused by an irrelevant edit. It preserved every original message on the 1,152 ordinary and 24 uniform goals. **It also preserved the original mistakes.** One remaining failure below costs a piece even though the next job's chosen plans do not change.

[Try the input switch](../WORKBENCH_RUN.md#follow-a-lost-piece) · [Run the experiment and inspect the tables](effective/) · [Open the control cases](effective/controls.tsv) · [Study the decision rule](../ADVANCE.md)

## Why the first cut changed

The two pieces share a stationary hidden body. The eight possible bodies vary in width, gain and loss. Each piece gets two paid actions. A cut samples its last center. A probe takes a sample without cutting. A declaration means that all bodies still consistent with the observations have finished that piece. Each decision below therefore covers 16 pieces, two on each possible body.

Before A, the predictor sees B's drawing and chooses three bits. Those bits tell A what different kinds of evidence might be worth on B. The [released neural model](advance/311.bin), Joint seed 11, first sent 000. On the changed drawing it sent 001.

| B4886 at (13,3) | Message | A3929 opening | A declarations | B declarations |
| --- | --- | --- | ---: | ---: |
| Ceiling 4 | 000 | 2004, sweep from (12,4) to (13,4) | 8 | 8 |
| Ceiling 16 | 001 | 2010, dwell at (13,4) | 3 | 8 |
| Ceiling 16, effective view | 000 | 2004, same sweep | 8 | 8 |

The sweep can touch both required locations even when narrow. The dwell misses (11,4) when narrow. Request 1163 on readings 2 and 3 misses (13,5) at either radius. Only bodies 4, 5 and 8 can declare on A under 001. The second piece's local constraint is at (12,4), which limits its chosen stroke to 3. See [the full geometry](../reviews/41_geometry.md) and [both trees and declaration masks](effective/examples.tsv).

[![Completed trials by body under the original forecast. On the right A is missing for bodies 1, 2, 3, 6 and 7.](effective/pieces.png)](../WORKBENCH_RUN.md#follow-a-lost-piece)

## What the forecast can discard

For each possible dwell footprint find its smallest ceiling. At any site let E be the greatest such minimum over all covering dwells of either radius, or zero when none covers it. Give the predictor the original requirement L and the ceiling C = max(L,E). Always use the actual drawing for admission, execution and evaluation.

For any dwell with minimum m, every E inside it is at least m. Yet C cannot exceed the original ceiling. Thus the same site attaining m still limits the whole footprint to m. A sweep is a union of dwells, so its limit is also unchanged. By induction from blank stock, the same admitted actions leave the same depths, readings and possible bodies. Different forecast choices can still lead to different actions. The [proof and its boundary](../../papers/frumentarii/26_effective_limits.md) depend on the stationary simulated law. A faulty cut can cause different damage on two otherwise equivalent jobs.

- All 4,815 archived grids retained all 1,370 path and radius minima. The reduced drawings remained distinct. In 48 fitting jobs a demand lies above E. The lower limit stays written on the drawing. No admitted action can meet it. Conversely L ≤ E everywhere does not establish that the tool can succeed.
- Among the ordinary Bs, 1,920 cells in 816 drawings tightened. Every one of the 58,752 positive sites has at least one covering dwell with a positive minimum. The new input retained the original [ordinary and uniform messages](effective/original.tsv). The original ordinary scores were 5,669,730 for this seed of Joint and 5,719,492 for Geometry. Compare 5,664,396 for the best constant strategy in hindsight and 5,720,260 for full planning in [Advance](advance.md).
- Every edit was applied to the original input and run through both released predictors. The returned E maps and complete reduced forecasts matched the unedited ones. The comparison covers [defined finite edit sets](../EFFECTIVE.md#finite-census). The guarantee for other equivalent assignments comes from the proof.

## What changed on the original input

Each row here measures **edited minus original**. The first three numeric columns count drawings and changed messages. The last two count net declarations after trying each drawing with all 576 As and eight bodies. Both orientations of a paired assignment appear. A positive value means the irrelevant edit helped. Switching that edited goal back to the effective input reverses the sign.

| Assignments | Drawings | Joint switches | Geometry switches | Joint net | Geometry net |
| --- | ---: | ---: | ---: | ---: | ---: |
| One ceiling | 3,611,424 | 7,462 | 4,224 | −27,475 | −566,528 |
| Exchange existing ceilings | 5,800 | 0 | 0 | 0 | 0 |
| Two unreachable corners | 276,480 | 158 | 0 | −20,080 | 0 |
| Two positive sites | 2,228,112 | 8,623 | 0 | +244,035 | 0 |
| **All** | **6,121,816** | **16,243** | **4,224** | **+196,480** | **−566,528** |

Of 4,119,480 possible single changes, 3,609,312 increases and 2,112 decreases preserved every minimum. All switches followed increases. Joint switched on 23 single changes to positive optional witness sites, 2,571 at other positive optional sites and 165 at required sites. The remainder occurred at covered protected sites or outside all footprints. The active pairs touching witness stock account for 4,044 of the 8,623 switches. See the [complete strata](effective/population.tsv) and [signed totals](effective/totals.tsv).

The Geometry hybrid counts work regions. Raising site 116 can join two regions without permitting a single new physical contact. Its exact calculation for separate regions then yields to its neighbor estimate. All 4,224 Geometry switches were at this one site, 16 replacements each on 264 jobs out of 384 with this [bridge](../reviews/37_observer.md). A3921 with B4881 loses two declarations when the change affects only a later decision. Of the 174 As losing declarations on this B, 83 do so without changing the opening.

### Hold the histogram fixed

Exchange the two assigned values while keeping the same sites. Here the direction runs from the smaller value on the smaller site to the reverse assignment. The corner comparison changed Joint's message on 100 of 138,240 pairs across three Bs, with a net −12,800 declarations. The active comparison changed it on 1,267 of 1,114,056 pairs across 30 Bs, with a net −7,259. These comparisons have their own denominators. They do not enter the table above.

On B4517 set (13,3) and (20,3) to 5 and 6. Now swap them. **The tool actually marks both sites on every body under either code.** At A3921 the raw message changes 000 → 001 and the score falls from 8 to 7. Across 576 As the exchange changes 104 openings and costs 137 declarations, comprising 82 individual gains and 219 losses. In 39 instances the same body gains B and loses A. On B4518 exchanging the values at sites 37 and 97 instead gains 41, recovering the original score. [Trial checks](../reviews/41_observer.md) · [Matched exchanges](../reviews/37_observer.md)

## Dependence and worst cases

Each predictor has 3,526,166,016 contexts, or 56,418,656,256 pieces, counting repeated uses of the same physical outcomes. A context fixes the first job and the edit. The proof permits us to reuse the actual [comparison trials](../ADVANCE_RUN.md) at a fixed message. We join by the same body and the set of possibilities that A could establish. We compare all five slots of the A tree and the two declaration bits separately. These are dependent calculations on a finite population.

| What changed | Joint | Geometry |
| --- | ---: | ---: |
| Original Bs with any switch | 76 | 264 |
| A opening | 1,748,374 | 769,408 |
| Only a later A decision | 350,235 | 927,616 |
| Changed A tree, same declaration count | 1,214,741 | 1,227,072 |
| Contexts with more declarations | 350,940 | 0 |
| Contexts with fewer declarations | 532,928 | 469,952 |
| A pieces gained / lost | 921,394 / 581,588 | 580,224 / 22,016 |
| B pieces gained / lost | 453,110 / 596,436 | 11,136 / 1,135,872 |

Weighting each original B equally gives [mean switch rates](effective/rates.tsv) of 0.204% and 0.0582%. The corresponding mean changes in declarations per million pieces are +2.87 and −8.18. Joint has more losing contexts than winning ones. The gains can be much larger within a context. Two retrospective checks show how fragile the total is.

- Four [sibling jobs](effective/jobs.tsv), B4901–4904, contribute +199,586. Omitting them gives −3,106.
- Thirteen [first jobs](effective/first_jobs.tsv) each contribute +37,748. Omitting them instead gives −294,244. At B4902, changing site 1 to 1 helps these thirteen As by five and hurts 28 As by one. It leaves every B declaration alone. This single change is worth +37 across the A population. See [the reconstruction](../reviews/41_model.md).

Choose **one** adverse drawing per original B in hindsight. It has to work against the whole A population, with no permission to pick a different edit for each A. Keep the original in a tie. Joint goes from 5,669,730 to **5,667,405**, losing 2,325 on 26 Bs. Another 33 Bs can only improve or tie, and 17 switch messages without changing their aggregate. Geometry goes from 5,719,492 to **5,684,084**, losing 35,408 on 264 Bs. Every strict loss has an [editable witness](effective/worst.tsv). With the effective input, both predictors keep their original scores throughout this test.

## What still goes wrong

Use A3921 and B4517. The [15 controls](effective/controls.tsv) were solved afresh, including the 21 possible handoffs to B.

1. **A limit can matter only in combination.** Raise site 116 or 140 to 1. Each alone is invisible. Together they change one dwell limit and five path limits. Raising 55 and 81 to 1 has a similar effect on three paths. Always compute E from the entire current drawing.
2. **A physical change can leave the chosen actions alone.** Lower (23,4) from 3 to 2. Two path limits change, yet all 21 selected B trees and their physical trials agree. Both raw and reduced Joint switch to 001, dropping from 8 to 7. The guarantee has reached its limit.
3. **A useful difference can escape the model.** With (20,4) at 2, lifting (20,6) from 2 to 3 leaves all contact limits fixed. With (20,4) at 3 the same edit changes 12 path limits. The maximizing A openings change from {3317, 4002} to {1860, 2003, 2004}. Letting A choose separately earns 17 across the two cases. Requiring [one shared opening](effective/shared.tsv) earns at most 16 even with complete freedom afterward. Both versions of Joint send 001 on both. Geometry sends 110 and 001 and earns the separate optima.

The tool can now ignore a provably irrelevant difference in a drawing. To tell which of the remaining differences are useful it must account for *where a stroke leaves material and where the next observation falls*. A [pair of jobs with identical fresh stroke statistics](../../papers/frumentarii/27_capabilities.md) gives a concrete test of that ability.
