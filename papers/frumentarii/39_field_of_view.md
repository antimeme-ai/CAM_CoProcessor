# 39 · How much of the drawing does the tool need?

**A drawing made from just the dwells that can reach a required depth retained all 41,160 measured support counts in Marks.** The reconstruction uses at most twelve discs on any comparison drawing. It also suggests two changes to the seven-path forecast. Give the tool a chance to reach each demand safely with either width, and let one sweep prepare both demands for the next contact. Those changes recovered every full-search price code. The restricted search still underestimated completion on 48 drawings.

This is a retrospective study of the [released experiment](../../docs/results/marks/README.md). I inspected the outcomes while designing the questions and testing alternatives. There is no new fitting or change to the original comparison. All references to completion mean *declaration* under the simulated observation rules. [Study 40](40_one_answer.md) shows why declaration, physical conformance and an accurate forecast need separate checks.

## Three different losses

For each drawing B take its maximum declarations on each of the [21 incoming supports](../../docs/results/marks/assessment/support.tsv). Call this vector f. The [calibrated](../../docs/results/marks/calibration/direct.tsv) full search, method 13, recovers f. Method 11 uses the same contact response on seven paths with three probes, giving d. Both project the predicted counts through the same [768 earlier As](../../scripts/marks/value.py) and select the smallest maximizing code. J is the table of what each of the seven codes actually earns across 576 different As. Every actual B gets the complete action library. Only the forecast is restricted.

| Panel | Drawings | d differs from f | Different codes | 13 gains over 11 | Best code gains over 13 | Fully informed planning gains over best code |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Relations](../../docs/results/marks/assessment/1/values.tsv) | 448 | 50 | 2 | 154 | 418 | 2,582 |
| [Shapes](../../docs/results/marks/assessment/2/values.tsv) | 1,080 | 108 | 52 | 17,722 | 1,824 | 13,592 |
| [Detached](../../docs/results/marks/assessment/3/values.tsv) | 432 | 184 | 176 | 45,488 | 0 | 0 |

Counts use one copy per drawing. Every changed code here improved J. Other comparisons can go the other way. The last two columns separate the effect of using the earlier population and its tie order from the loss of restricting the message to seven prices. The [published totals](../../docs/results/marks/comparisons/average.tsv) are methods 11, 13, 17 and 19 at weight zero.

## Can any learner see the distinction?

Group the drawings by identical input. Within each class of size n, the fewest possible wrong vectors from one deterministic answer is n minus the frequency of the most common f. For the best possible common price, sum the seven J columns separately and take their maximum. Subtract that from the sum of the individual maxima. This allows different winners on ties and demands a genuine common optimum over the class. Sum both deficits over classes within a panel. These are hindsight limits, with no penalty for memorizing exceptional cases.

| Input | Relations, wrong vectors / lost declarations | Shapes | Detached |
| --- | ---: | ---: | ---: |
| Both demands | 350 / 15,528 | 756 / 51,519 | 192 / 33,064 |
| 98 attained-depth entries | 56 / 2,088 | 635 / 23,430 | 0 / 0 |
| 99 including the wide-only dwell test | 0 / 0 | 433 / 8,747 | 0 / 0 |
| K, the complete seven-path input | 0 / 0 | 0 / 0 | 160 / 28,904 |
| Small search output d | 50 / 0 | 98 / 17,092 | 176 / 31,096 |
| K plus two width questions | 0 / 0 | 0 / 0 | 0 / 0 |

K consists of the ordered [incidence matrices, caps and demands](../../scripts/marks/geometry.py). On shapes all 270 K values also occur in fitting. The fitted exact lookup, method 2, gained 35,319 declarations over blind planning, against 16,801 for the small physical search. On relations no K was seen in fitting and the lookup lost 4,756 against blind. Even 99 can collapse consequential shape differences. Drawings 154487 and 249749 share it but require codes 2 and 4 respectively. One common code costs at least 219 declarations.

### Two extra bits are necessary and sufficient on these drawings

For **each** required site ask whether a legal dwell that covers it with radius one has a radius-two cap at least its demand. A cap is the minimum ceiling over the footprint. This takes at most five center tests per site. The same test over all sweeps gives the same answer. Take a center from the sweep that hits the site with radius one. Its wider disc is a subset of the wider sweep.

Adding these bits gives 360, 306 and 108 keys respectively. Even pooling all three panels without a panel label gives exactly 750 keys and 750 distinct (key, f) pairs. The two bits extend K enough to describe the observed outcomes by lookup. Fitting contains matches for 0, 1,080 and 48 drawings respectively. This leaves prediction on unseen keys open.

Here is a lower bound against *any* one additional bit. For each marker write a triple of maximum caps across dwells. Take the best narrow cap for a narrow hit, best wide cap for a wide hit and best wide cap for a narrow hit. Use zero for no feasible center. The third number answers the extra question by comparison with the demand. These [three detached drawings](../../docs/results/marks/assessment/3/jobs.tsv) all have the same K, with demands 5 at (14,2) and 2 at (20,6).

| B | High triple | Low triple | Extra bits | f(96) | f(17) | All best prices |
| --- | --- | --- | --- | ---: | ---: | --- |
| 20014 | 5, 5, 0 | 3, 2, 0 | 00 | 1 | 0 | 0, 6 |
| 20302 | 5, 5, 0 | 3, 3, 3 | 01 | 2 | 0 | 1 |
| 20310 | 5, 5, 5 | 3, 3, 3 | 11 | 2 | 2 | 2, 4 |

The pairwise common-price shortfalls are 41, 170 and 170. Any one bit forces at least one pair to share. These bits describe the drawing to the forecaster. The message sent to A is still one of the original seven codes.

- Support 96 contains wide members 6 and 7. On 20014 the largest shared safe low request is 3. Both reply 2. They cannot both reach exactly 5 with a shared high request. High first also cannot achieve both. On 20302 a dwell at (20,6) with request 4 gives 3 and 2. Now requests 6 and 8 respectively at (14,4) both give 5.
- Support 17 contains members 1 and 5, differing only in width. On 20310 dwell at (13,2) to 5 then (20,6) to 2. Both pass. On the other two drawings there is no high contact that reaches the narrow marker while fitting the wide footprint. The two separated contacts give no way to distinguish these members.

## A complete solution when the work separates

Suppose the two required sites are in different four-connected positive-ceiling components. **The two triples and demands determine f** under the [Marks law](../../docs/MARKS.md). A positive legal footprint is connected. Each declaration needs one contributing stroke in each component. A probe cannot replace one. Any branch with a chance of success has a fresh second contact and no overlap at its endpoint. The reply on either stroke depends only on the gain and loss, regardless of radius. A zero first depth leaves no chance to complete both sites.

Every mixed-width incoming support in this experiment includes the wide twin of every narrow member. This property survives grouping by a fresh first reading. With only narrow members, a dwell attaining the first maximum suffices at the selected marker. With wide members present, they set the admission constraint because each narrow response also occurs on the wider footprint. If a narrow member must succeed, use the third maximum. Otherwise use the second. In each case a center of any successful sweep supplies a dwell with the needed hit and no lower cap. Replacing it by a maximizing dwell preserves readings and admission and can only add passes.

Enumerate the two orders and requests 1–16. In mixed groups the second maximum can conservatively credit wide hits alone, since a narrow hit at that same maximum is also covered by the third option. Group the first replies, maximize each continuation separately, then credit only unanimous terminal groups. I computed this recurrence from the [recorded response table](../../scripts/marks/calibration.py). It matched all 9,072 entries for detached jobs. Applying it on connected work missed 206 relation and 420 shape vectors.

The [98 features](../../scripts/advance/shape.py) already encode this solution. Sort the two blocks by descending component demand. In each of the narrow, wide and common columns count the nonzero depths among 1–16. With one required site per component those counts are the three maxima. I recovered all triples this way. The 72 ordered keys collapse to 36. Every one of the 216 component exchanges preserves f and J. Yet each of the [nearest 98 and 99 forecasts](../../docs/results/marks/references/codes.tsv) changes code and realized total on 150 exchanges. A good representation can still be compared in the wrong order.

## Reconstruct only the dwells that can do the work

1. Given the two demands, examine each radius and legal dwell covering a required site. Keep a disc with its cap if that cap meets at least one demand it covers. Merge duplicate discs.
2. Start the new ceiling at the original lower demands. Paint each retained disc at its cap, taking the maximum. All other sites stay protected. This requires at most 36 marker–radius–center triples. Every ceiling read lies within four lattice steps of a demand. The original upper limits and the [effective reduction](26_effective_limits.md) give identical disc caps.
3. Run the [calibrated full search](../../src/bin/cam-marks/full.rs) on the reconstruction. Include sweeps formed from the available material. Use the original bands for scoring.

Each retained disc still has its exact cap. Painting cannot exceed the source ceiling. Every plan admitted on the reconstruction is therefore physically available on the original, with the same replies and declarations. The resulting counts are **lower bounds** in general.

| Panel | Retained discs per drawing, mean / max | Mean sites with positive reconstructed ceiling | Positive narrow-cap paths before / after, total |
| --- | ---: | ---: | ---: |
| Relations | 4.95 / 8 | 21.95 | 21,120 / 11,656 |
| Shapes | 5.87 / 9 | 26.62 | 94,140 / 40,032 |
| Detached | 8.50 / 12 | 36.67 | 45,480 / 17,424 |

All bounds were tight. The sum of squared path counts before [pair compression](32_contact_signatures.md) fell from 14,651,500 to 2,687,920. This measures a search workload. The algorithm still needs to enumerate the retained paths. Replacing the painted height by just the largest demand met on each disc missed 138, 506 and 368 vectors respectively. Keeping only the maximum-cap dwell per marker and radius, earliest center on ties, lost 2,200, 32,603 and 32,680 declarations against method 13. Clearance beyond the demand and the choice of *where* to take it both matter.

## Can seven paths still do it?

I tried alternate dwell selections and one or two cross sweeps after inspecting the missed histories. The following rule keeps seven distinct slots here. It uses geometry beyond K to select them. Keep the three original probes and the existing [search and price projection](../../scripts/marks/search.py).

- **Dwell.** For each marker find the center giving the third maximum above, breaking ties by larger narrow cap then smaller site number. If it meets the demand and improves the wide cap available for a narrow hit from that marker's two original dwells, replace that marker's sweep by this dwell. Skip a duplicate.
- **Sweep.** For a fixed radius take one retained center serving the high demand and another serving the low one. Require distinct centers joined by a legal straight sweep with cap at least the low demand. Prefer radius two, then larger sweep cap, then shorter length, then smaller library index. Replace the optional witness dwell with the best such sweep unless already present. Keep the witness if no replacement qualifies.

Recompute incidence, caps and [both physical marks](../../scripts/marks/contact.py) after selection. Arithmetic uses the existing 115 choices per stage. The new selector reads additional caps. It has no new body observations.

| Changes to method 11 | Extra declarations on relations | Shapes | Detached |
| --- | ---: | ---: | ---: |
| Dwell only | 0 | 3,244 | 45,488 |
| Sweep only | 154 | 14,478 | 0 |
| Both | 154 | 17,722 | 45,488 |

In a separate check, adding the other radius’s distinct sweep in an available self-sweep slot gave no improvement. Replacing the two anchor dwells as well to maximize their own radius's cap cost 355 declarations on shapes, despite fewer relation-vector errors. These choices were explored on the released answers.

**Why a sweep earns 708 declarations.** On shape 144057 the high demand is 11 at (14,2), the low 2 at (15,6). Wide member 7 can achieve at most 10 from a fresh cut. Sweep (14,4) to (15,4) at request 3. The mark of depth 2 meets the low demand and covers the whole subsequent high dwell. At request 16 the new high depth is 2 + ⌊2 × 14 / 3⌋ = 11. The neighboring low dwell by itself leaves part of the high footprint untouched. Its minimum would still be zero. The revised forecast moves from price 5 to 6, earning 4,094 against 3,386.

**A correct price can hide a missing branch.** On relation 10386 the wide connecting sweep recovers support 96. For narrow support 6 there is another sweep from (11,3) to (12,3) at request 2. Both members read 1. Dwell at (12,3) at request 4 and both reach 3 because the first mark covers the entire second footprint. The rule missed that alternative. In total the revised menu still undercounts 222 support entries on 48 relation jobs, while matching every shape and detached vector. On all 42 [menu-limited relation drawings](../../docs/results/marks/assessment/1/jobs.tsv) it gives an all-zero vector. The [projection](../../scripts/marks/value.py) then ties at 1,498 for prices 2 and 4. Choosing 2 matches the full forecast. Choosing 4 on just these ties would cost **45,450** actual declarations.

For checks I regenerated the [drawings](../../scripts/marks/grids.py), matched the numerical index, restored the [released answers](../../docs/results/marks/references/inventory.tsv) for 11 and 13, and reproduced both count vectors with the original searches. I checked the revised menu separately with original and reduced caps. Its 32 incidence matrices give method 13's prices on all 6,280 rows, including the 4,320 [inert edits](33_stencils.md). Every inert edit also reproduces its parent's sparse drawing. The edits add no independent evidence.

## When the optional cut is the sensor

A counterexample outside the comparison limits the claim. Use radius-two discs centered at (4,4) and G = (14,4) with ceilings 7 and 3. Require 3 at (14,2) and 1 at (15,5). Elsewhere start at zero. Compare adding a disc at F = (12,4) with ceiling 8, taking maxima. K, the extra bits, 98, 99 and the sparse drawing all agree. **From support 255 the true maximum rises from one to four.**

Only the listed centers admit positive wide dwells. G alone touches the demands with radius two and misses both with radius one. The initial paired widths have the same gain and loss, hence identical first replies. Without F, a remote witness followed by G cannot separate them. Starting with G, the largest common legal request is 3. Only member 5 reaches the high target and a probe can certify it. Repeating G preserves the width ambiguity.

With F, request 8 there. Its footprint misses both demands. The replies 8, 7, 5 and 4 identify the four response classes. Use G at requests 3, 4, 5 and 6 respectively. Everyone cuts to 3 there. The final center is inside the old wide mark and outside the narrow one. Each wide member retains its larger reading and declares. No narrow member can succeed, since only contacts legal for its paired width are available before the final observation. I verified the two maxima with the full search. The sparse reconstruction gives one in both cases. Even this difference projects to price 2 on both drawings.

A future test could vary an optional disc independently of work geometry, require an answer on each incoming support, and vary which supports affect the preceding job. Include separate controls for translating a component, moving a cap and changing where a second reading falls. A tool needs to recognize the material that can carry evidence as well as the material it must remove.
