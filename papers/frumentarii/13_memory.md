# 13 · When does memory permit the next cut?

**Give the tool a test of reach and an explicit time at which its result expires.** A reading can describe the old piece perfectly while giving no information about the present body. Even with a fixed body, the existing witness can miss an extra contact at a single site. These failures call for different experiments.

The [hidden-body results](../../docs/results/body.md#where-an-experiment-is-possible) make the distinction concrete. A diagnostic dwell and one probe resolve the original eight bodies. The [memory trials](../../docs/results/body/memory.tsv) then carry a body estimate to a new blank. Substituting body 5 for body 1 gives the expected endpoint of 1 and destroys eight units. Studies [03](03_physics.md), [04](04_embodiment.md) and [09](09_measurement.md) cover process response, learning from action and metrology. Here the question is which histories still justify the *next* irreversible action.

## An extra contact outside the model

Keep the [Witness bands](../../src/episode.rs#L104-L109) and [depth law](../../docs/DESIGN_SPEC.md#domain-and-forward-law). In this proposed test, each footprint has the five sites of a radius-one cross plus an arbitrary subset S of eight offsets, the four diagonals (±1,±1) and four axial offsets at distance two. Hold S in a fixed orientation. Together with the four depth responses this gives 1,024 possible bodies. The original catalogue covers only empty and full S. This abstract fault tests a spatial assumption about reach.

On fresh stock, fix one diagnostic dwell at W = (12,4), allow point probes, then either stop or dwell once at C = (4,4). Request **6** at W, increasing the original 5 within the optional patch's allowance of 6. The two footprints are disjoint. At each fresh occupied site the depth is floor(g max(0,D−ℓ)/3).

| (g,ℓ) | W endpoint | Minimum request at C for depth 1 |
| --- | ---: | ---: |
| (3,0) | 6 | 1 |
| (3,1) | 5 | 2 |
| (2,0) | 4 | 2 |
| (2,1) | 3 | 3 |

Let S contain only (+2,0). With response (3,0), the tool sees 6 at W and 0 at (12,2), exactly as on the narrow body. It requests 1 at C and sees 1. The survey finds a unit lost at (6,4). A policy that uses just this history must give both bodies the same distribution of decisions.

For each body I updated the 17×9 grid, read n distinct ring sites at W and proceeded on all zeros. I summed positive upper-bound violations over the entire grid. These are exhaustive fixture counts with no probability attached.

| n | Stops | Conforming finishes | Damaging finishes | Total loss | Worst loss in one trial |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 4 | 1,020 | 4,096 | 8 |
| 1 | 512 | 4 | 508 | 1,792 | 7 |
| 6 | 1,008 | 4 | 12 | 16 | 2 |
| 7 | 1,016 | 4 | 4 | 4 | 1 |
| 8 | 1,020 | 4 | 0 | 0 | 0 |

All 256 probe subsets agree with the count. Any unchecked site can still be a singleton, even if probes are chosen adaptively along the all-zero branch. There are 4(2^(8−n)−1) damaging finishes. Each unchecked site contributes one unit in half the surviving cases. Under this fixed protocol, clearing a narrow body with point readings takes 1 + 8 + 1 = **10 interactions**. At budget eight, retaining every possible body requires deferring. This bound leaves other diagnostic strokes open.

Compare a single acquisition returning the **maximum over all eight registered ring sites**. It reduces the narrow path to three interactions if the acquisition truly costs one. Count measured sites and latency separately. Reject missing coverage. With bounded additive error ±ε at each correctly registered site the maximum also has error ≤ ε. Zero and the smallest positive response 3 separate for ε < 1.5. At equality they share 1.5. Decoding the four endpoint labels uniformly requires ε < 0.5. At 5.5 both 5 and 6 remain possible. Requesting 1 could leave the cross uncut and requesting 2 could overcut it. Neither calculation covers registration mistakes or reach beyond the assumed ring.

## A change after the check

Repeat with S empty at W and switch to each possible S after the last check, keeping (g,ℓ) fixed. For each response every prior stock reading, even a complete witness map, is identical. Proceeding gives 1,020 damaging finishes and four conforming ones. All final endpoints read 1. Another inspection of **the same old stock** still cannot distinguish the new bodies before contact.

Carry joint hypotheses (body, stock). For a possible change without contact, expand each (h,z) to every permitted (h′,z). Preserve the stock left by h. Apply a valid observation only at its acquisition time, then propagate through the entire irreversible action. Changes within a stroke require bounds over the reachable paths. [Bujarbaruah et al. 13006](https://arxiv.org/abs/1909.13473v4), assumptions 1–2, equations 3 and 7–8 and proposition 1, propagate bounded variation of an additive offset. Their rate assumption would need independent justification here. An unconstrained jump can erase the entire benefit of calibration immediately.

Run three matched cases with the same pending action and response. Hold an extra contact fixed throughout, introduce it between earlier calibration and W, or switch after W. Include unchanged narrow controls. Compare point probes, the ring maximum and an independent body measurement valid through commitment and effect. Log the first distinguishing reading's **availability**, the last time the action could be withdrawn, the first loss and the final survey. Score completed tasks, damaging releases, unnecessary deferrals, loss and sensing cost. If the last possible change follows all informative readings, defer any action unsafe under that change.

## What counts as evidence in time?

- [Grastien 13002](https://arxiv.org/abs/1508.00683v1), definitions 1–3, relates prediction to shared observation histories and lead time in observable events. [Harirchi and Ozay 13003](https://arxiv.org/abs/1609.05921v2), definition 7 and proposition 2, test disjoint length-T behaviors after fault onset. That window can end after loss. In [MI4Hybrid 13202](https://github.com/data-dynamics/MI4Hybrid/blob/d6cc2cbaadec25eb1392a153a58cb45487827758/lib/Tdetect_uswa_milp.m#L821-L837) the routine checks literal solver infeasibility messages. Keep unresolved solver status separate from both proven separation and a concrete compatible history.
- [Scott et al. 13011](https://web.mit.edu/braatzgroup/input_design_for_guaranteed_fault_diagnosis_using_zonotopes.pdf), definition 1 and discussion after equation 19, motivate positive separation. [Ni et al. 13001](https://arxiv.org/abs/2606.19590v1), §V-A and proposition 2 discussion, allow intersections of measure zero. Their [13201 helper](https://github.com/gtfactslab/Ni_RAL2026/blob/19ef5d0032b866330ac998f0096cebedee671315/unicycle/car_separating_input.py#L28-L33) multiplies clipped intersection widths. Touching closed intervals score zero volume while allowing a common reading. Use the score to rank experiments. Require disjoint readings to eliminate alternatives.
- [Gopalan et al. 13004](https://arxiv.org/abs/2107.10492v3), §2 and theorem 2, link delay to information available under selectable actions and modeled distributions. Identical reading laws supply zero divergence. [Howard et al. 13007](https://arxiv.org/abs/1810.08240v10), equation 1 and definition 1, give time-uniform coverage for statistical targets under stated conditions. This alone supplies no bound on an unmeasured offset.
- [Shin et al. 13005](https://arxiv.org/abs/2203.03532v4), theorem 2.4 and definitions 2.6 and 2.11, control mean time to a false alarm. Take independent null increments L equal to 100 with probability .01 and zero otherwise. Starting at zero, update M ← (1+M)L and alarm at 100. Mean waiting time is 100, yet the chance of a false alarm by interaction 16 is 1−.99¹⁶ ≈ **14.85%**. [13204](https://github.com/shinjaehyeok/stcp/blob/c9ff9a69bc18a82c909f6c4c8e17cc0def0069ae/R/e_detectors.R#L20-L30) implements log-space sum and maximum recursions. The [13203 study](https://github.com/shinjaehyeok/e_detector_paper/blob/2fbf585457e31495978cdf7c075f43d0b15961d2/README.md#L7-L9) points to [13205](https://github.com/shinjaehyeok/stcpR6/blob/9eaafb491f315094861d1eea712677c4468dfb51/R/stcp.R#L88-L91) for method-specific threshold guidance. An alarm can trigger a recheck. Silence cannot exclude a physically possible contact.

## Does checking a reference transfer?

[ILAC-G24 / OIML D 10, 2022, 13012](https://www.oiml.org/en/files/pdf_d/d010-e22.pdf), §§6.1 and 6.5, identify limits of fixed intervals and in-service checks, including unchecked parameters and changes to the reference itself. In milling, [Abeni et al. 13014](https://doi.org/10.3390/mi15030305), v2 table 8, report 14 paired estimates of cutting-edge radius. Slot-derived values span 0.38018–0.40104 mm and the analytical force-based estimates span 0.39450–0.39484 mm. Signed discrepancies change direction. Burrs complicate the reference. The raw records require a request.

I tested a narrower transfer question on resistivity measurements by Carroll Croarkin, NIST, accessed 2026-12-29. Using [13101](https://www.itl.nist.gov/div898/handbook/datasets/MPC61.DAT) after line 50, average column 8 over the six rows per run, wafer and probe. Subtract the five-probe mean for that wafer and run to get relative bias b, following [NIST/SEMATECH 13013](https://www.itl.nist.gov/div898/handbook/toolaids/pff/mpc.pdf), §2.6.3.2. For each probe let Δ(w) = b₂(w)−b₁(w). Refresh using the entire five-probe panel on one wafer w. On the other four wafers u compare mean |Δ(u)| with mean |Δ(u)−Δ(w)|.

Across 25 overlapping probe and reference choices, 9 improve, 13 worsen and 3 tie exactly. Mean absolute error moves from 0.0275491 to 0.0298607 Ω·cm. For probe 2362, wafer 138 improves 0.0266983 to 0.0156250 while wafer 139 worsens 0.0160142 to 0.0402558. These project calculations measure relative transfer. They establish neither absolute bias nor a change time. The 300 rows have 252 distinct run, wafer, probe and date combinations. The [separate check series 13102](https://www.itl.nist.gov/div898/handbook/datasets/MPC62.DAT) has 25 rows on 11 dates and steps backward in time at lines 61 and 67.

The missing physical record pairs registered witness coverage and independent body inspection with timed changes, unchanged controls and full post-action surveys. Until then, keep measured alarm performance separate from assumed physical bounds. The [manifest](../manifests/13_memory.tsv) pins all 18 originals. Source inspection was static. No license was identified for 13201.
