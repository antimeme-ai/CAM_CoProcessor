# 0018 · 2026-12-29 · What a useful intervention score must remember

[Study 11](../papers/frumentarii/11_value_equivalence.md) investigates a learned ordering of proposed interactions. This pass changed no production code and fitted no policy. I inspected the [18 pinned originals](../papers/manifests/11_value_equivalence.tsv), compared identities, sources and SHA-256 digests with the other ledgers, verified 70,917,615 bytes and extracted all four source archives. Both Drive originals passed an independent download into a fresh root. No acquired code ran. Code permissions differ by archive. The QMDP-Net data, pickle and checkpoint were left opaque.

## Independent finite cases

I used the [design law](../docs/DESIGN_SPEC.md#2-hidden-body-experiment) with [study 11's bands](../papers/frumentarii/11_value_equivalence.md#same-evidence-opposite-choice). In a temporary enumerator, union translated integer discs along each inclusive segment. After the shared reading, each surviving body has gain 3 and loss 0, so its update is simply the pointwise maximum of existing depth and D over the support. A legal stroke is then entirely inside the permitted discs with D ≤ 6. This gives 18 jointly legal strokes, 198 with radius one alone, plus 225 probe positions. The catalogue includes redundant reads for enumeration.

For each remaining budget, admit against every pair. Group successor pairs by returned depth. An entirely complete group earns its size in declarations immediately. An unfinished group earns zero at the deadline. Otherwise optimize separately in each group and add the counts. I broke tied counts with smaller summed W and retained physical completion separately. Cache by budget and full tuples of bodies and stocks. The first actions reaching two declarations numbered 8 and 2 for Tips and Centers with two decisions, and 14 for the extra requirement at 20 with three. For that last task and two decisions no first action earned a declaration. These are conditional counts given the first reading 6.

I compiled the unchanged [Rust library](../src/lib.rs) in scratch and called `run` with full prior 255, dual mode, both actual radii at gain 3 and loss 0, and total budget 3 or 4 including the common dwell. At budget 3 the narrow Tips piece ended at W = 12. Both Centers pieces and the wide Tips piece passed. Removing the unit requirement yielded four passes. At budget 4 with the extra requirement at 20 the narrow Tips piece ended at W = 1 and the wide piece passed. These checks cover one conditional branch of the initial experiment. They do not estimate results over all eight bodies.

## MiniGrid from the raw records

I parsed all 4,083 distinct pairs of JSON configurations and CSVs from 11204 in memory. I read [the notebook's aggregate section](https://github.com/twni2016/self-predictive-rl/blob/dcf9fc7cb37b31ae24a3c1215af064fd1da183ae/minigrid_code/vis.ipynb) and [the filter](https://github.com/twni2016/self-predictive-rl/blob/dcf9fc7cb37b31ae24a3c1215af064fd1da183ae/minigrid_code/vis_tool.py#L29-L69), then independently computed the final point for three end-to-end comparisons. Use the README's Fig. 6a settings. Keep the unaugmented R2D2 entries, ZP with coefficient 1 and moving-average target, and OP with coefficient 0.01. Exclude empty records and require the final evaluation at or past 3.8 million steps, or 3 million on MultiRoom-N2-S4. Take the first nine qualifying log directories in lexicographic order within each task and method. All selected rows followed 10,000-step increments from zero. Three CSVs in a different auxiliary arm contain embedded NULs.

Average the final ten logged values of the evaluation column `return` within each run. This gives the endpoint of the trailing average aligned to four million steps, with the last value held on shorter runs. Sort 180 such endpoints, remove 45 from each end, then average the middle 90. Repeat on the last nine qualifying logs for sensitivity. The short-run column refers to the first selection.

| Arm | Matched | Empty | Below cutoff | Selected | Short of 4M | First nine | Last nine |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R2D2 | 279 | 3 | 21 | 180 | 9 | 0.48396 | 0.45997 |
| ZP moving average | 267 | 6 | 21 | 180 | 8 | 0.69877 | 0.72982 |
| OP | 273 | 21 | 19 | 180 | 11 | 0.92003 | 0.91822 |

The same first selection gave trimmed `rank-3` values of 86.43, 128.00 and 128.00. These are endpoint diagnostics, without the authors' bootstrap interval or a fresh training run. They are sensitive to the benchmark and loss scales. [The launcher](https://github.com/twni2016/self-predictive-rl/blob/dcf9fc7cb37b31ae24a3c1215af064fd1da183ae/minigrid_code/main.py#L77-L94) writes the configuration before resolving negative seeds from process IDs. All 4,083 configurations have seed −1. The directory suffix suggests the later seed. [The training routine](https://github.com/twni2016/self-predictive-rl/blob/dcf9fc7cb37b31ae24a3c1215af064fd1da183ae/minigrid_code/run.py#L23-L34) constructs the agent before explicitly seeding the generators. Record actual initialization seeds before constructing our models and compare by task independently of directory order.

## Restoration

From a standalone checkout run `python3 -m scripts.corpus fetch --lane 11`, then `python3 -m scripts.corpus verify --lane 11`. Use `python3 -m scripts.corpus extract --lane 11` once for isolated source trees. Record 11010 is the author-linked poster. The complete conference paper remains outstanding.
