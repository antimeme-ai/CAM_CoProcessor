# Code review · Terminal partitions and the second piece

**No material discrepancy found** in [catalogue](../../src/search/mod.rs), [terminal enumeration](../../src/search/terminal.rs) or [future selection](../../src/search/cross.rs) against [the plan](../EXPERIENCE_PLAN.md). All eight [cross tests](../../tests/cross.rs) passed with optimization, overflow checks and debug assertions enabled.

## Independent search

I checked small problems with a separate raw enumerator. It generated segments in start and end order and took the union of Manhattan balls along each segment. These balls coincide with the two integer discs at radii 1 and 2. I computed stock, readings, admissibility and per-site costs directly, grouped by the exact readings and tried every raw request and free stop. Pricing used signed 128-bit arithmetic. The reference used neither the production footprint nor its application, cap, partition or scoring routines.

Across 319 one- or two-slot starts from 5 × 5 through 6 × 6 and 8 × 5, 154 had different surfaces among the surviving bodies. I tested zero future, varied future at scales 1, 2 and 900, and large counters at maximum u32 scale. Entry zero carried a spurious reward. All **1,595** selections matched, including the complete command tree, unscaled score, price, raw admissions and reachable masks. In 259 cases some branch chose a second-slot probe.

This exercises a necessary distinction in the reduction. Equal group sizes do not identify the same future. Equal partitions of original body bits do, once the present outcome has been counted and only fresh stock follows. Within each partition the retained winner can have a higher code than its predecessor. Sorting again before choosing between partitions restores the specified tie order.

## Physical checks

I also replayed 11 directed pairs on the 25 × 9 grid and five fixed mixtures of those futures. I independently applied the selected commands and measured each body, then compared against the ticketed replay. The 515 second-piece member checks across reachable supports matched. For each pair I charged the same body's second run under its actual terminal mask. Summing those eight trajectories recovered the price. Costs here are positive.

| A → B | Declarations | Passing surveys | Remaining | Interactions | Optional | Probes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 901 → 902 | 8 | 8 | 56 | 32 | 676 | 8 |
| 901 → 912 | 9 | 9 | 32 | 32 | 562 | 8 |
| 901 → 1102 | 9 | 10 | 28 | 32 | 874 | 2 |
| 1221 → 901 | 10 | 10 | 34 | 26 | 920 | 8 |

On 901 after the first reading 2, the continuation leaves masks 6 and 96 for 912, but 34 and 68 for 1102, as [predicted](10_search.md). When the choice on 901 must serve all three second goals above, the single selected tree totals 24 declarations, 24 passes, 168 remaining, 96 interactions and 2,236 optional units. This is a fixed choice before seeing B.

## Maximum price check

A reproducible stress case sets scale M = 2³² − 1 on cold 901. Set all counters in future rows 0 and each singleton to M, all others to zero. This artificial price forces all eight leaves. The selected depth-5 witness and ring returned local (D,P,W,I,O) = (0,0,56,16,252) with eight probes and 3,686 admitted raw second requests. The signed result was exactly **M × (8,8,−64,−24,−260)**. Physical replay returned each singleton once. This checks widening before summation. The larger study still needs separate 64-bit totals across goals.
