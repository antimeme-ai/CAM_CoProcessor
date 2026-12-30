# 63 · Which paid history earned that total?

**The shared replay checks pass. Use the command comparison as well for the registered drawings.** I tested the [decoder](../../scripts/workbench/physical.js), [observer](../../scripts/workbench/data.js) and [command checks](../../scripts/answer/commands.js) with existing release binaries. The two price swaps in [Review 61](61_answer_wire.md) now fail. I verified 685 centerlines, 1,370 footprints, all 672 A command rows and rejection of each of the 21 individually disturbed support counts on 3929 and 12052.

## Three ties that fooled replay

These substitutions on operation 5 keep every declaration count and the comparator bound. Byte ranges start at zero and exclude the right endpoint.

- **3921 and 249795.** Replace [40532,41544) with `44000000030044000d0000000000070044000d0000000000` in hexadecimal. The B plan on support 68 stops immediately. At price 4 member 7 loses its hidden pass. Work remaining rises from 0 to 13 and total passes fall from 9 to 8. Both histories withhold completion.
- **3921 and 12052.** Copy [1589,5488) over [29133,33060). The privileged opening changes from 1860 to 3317. Both plans earn 8.
- **4880 and 20428.** Copy [1589,5520) over [29233,33224). Both plans earn 6 and open with 10080. A later cut 10903 becomes probe 38.

Both [evaluators](../../scripts/answer/commands.py) now reject all three. I reconstructed B commands from the 49 trials per drawing grouped by first reading. I chose each privileged plan by adding future declarations once per terminal set to current declarations and then applying the A tie order. Among 576 first drawings and 38 distinct count rows, 15,167 of 21,888 combinations tie on declarations across partitions. My 640,296 bytes matched [the entire file](../results/answer/commands.bin).

## What the observer learns

I grouped 3,954 visible phase records on six pairs by tree, phase and paid request and reading sequence. All 1,742 repeats had identical observer records. The checks included 150 survey records with different deficits among surviving members. A pending action disclosed no reply or changed stock. The Node buffer alias that altered 78 reply bytes on 3929 and 12052 is fixed.

The command comparison also rejected a stale decoded result after correction. On B 12052 the comparator and all totals agree for A 3921 and 3926, yet price 4 opens with 1860 and 2003 respectively. Checking A’s drawing catches the mismatch.

All twelve [physical](../../tests/test_browser_physics.py) and [command](../../tests/test_answer_commands.py) tests passed. The packaged WebAssembly run in Node returned the native bytes on 3929 and 12052, 3921 and 249795, and 4880 and 20428. The final display must use the same current request for decoding and command comparison and keep the evaluator table out of planner inputs. Arbitrary drawings outside the inventory still rely on the solver for optimality.
