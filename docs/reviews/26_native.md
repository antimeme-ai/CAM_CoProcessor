# Native advance execution · independent review

**No outstanding defect in the development checks.** I reviewed the [student](../../src/bin/cam-advance/student.rs), [live path](../../src/bin/cam-advance/live.rs), [bank](../../src/bin/cam-advance/bank.rs) and [command dispatch](../../src/bin/cam-advance/main.rs) against [the plan](../ADVANCE_PLAN.md). I used invented models and development cases only. All seven [native test methods](../../tests/test_advance_native.py) passed with a development-only fixture and a fresh optimized binary. Agreement for a fitted student across evaluation inputs remains a separate release check.

## Corrections verified

- A failed student produced the same demo header as a healthy one. With identical message 000 on A 901, B 2194, body 1, only the failed model now reports **Fixed fallback**.
- The initial two-row test student sent 1 on every development B. This could hide a stale message or incorrect indexing. The revised test reads the upper limit at site 112. Goals 2193 through 2196 must send 0, 0, 1, 1. Both plans execute on A 901.
- The original price test covered unit denominators only. A new boundary case on A 901 uses denominator 3 and maximal sums except for 6+96. Joint sum 3 gives partition 16172616 by the A survey tie-break. Raising it to 4 gives 16434824. Charging twice would switch too soon.

## Independent checks

- **Arithmetic.** A separate scalar loop matched 777 messages from 21 invented students on 37 grids, including holes in the active set. All eight codes occurred. Another 52 half-step and range cases passed. Cancellation examples in both layers distinguished a rounded product followed by addition from a fused operation. Both layers also passed bias-last tests. This checks the current platform's scalar tanh.
- **Decision.** I decoded each A partition into body sets and compared integer multiples of A declarations minus the corresponding numerators, counting 6+96 once. I broke ties on the four A secondary measures and then the command vector. All 960 selected rows matched across six development As, with denominators up to one million.
- **Physical replay.** One and three workers reproduced the five current development tables byte for byte. An independent simulation reconstructed all 2,457 trial records from fresh stock, following 4,688 paid requests. I checked the footprint, reading, cap and support after each request and recomputed survey, declaration and removal totals.
- **Handoff.** All 432 live pairs from six As, nine Bs and eight bodies matched both the tables and the independent simulation. Holding A, body and message fixed gave identical A traces across Bs. B always started on fresh stock with A's earned mask, including 236 runs where A had ruled out some bodies while several remained possible. The 1,688 requests included 148 probes. The 116 passing surveys without declarations stayed distinct from acceptance. All four stdout commands reported a write failure on a full sink.
