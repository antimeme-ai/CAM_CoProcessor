# 48 · Which branches and decisions survive?

**Accepted after correction.** I checked the [virtual replay](../../scripts/marks/virtual.py) and [edit scorer](../../scripts/marks/siblings.py) against [phase 7](../MARKS_PLAN.md#7--find-the-mistakes-that-matter). The checks used hand drawings and invented arrays only.

## A stale optimum changes recovery

In the [finite game](../../tests/test_marks_siblings.py) raise `pairs.exact[0,0]` from 3 to 4. Leave the menu, continuation costs, selected trees and all seven issued-price totals unchanged. The original implementation accepted the altered bound. Joint recovery fell from 40 to 38 of 48 contexts. Strict tree hits fell from two to one with the same ten eligible contexts. Subtracting regret from the stored optimum cannot catch the error because the same excess enters both.

The regression test failed before correction. The revised scorer computes the unrestricted optimum from the maximum over available partitions of first declarations minus partition cost, then adds the singleton total. It rejected the original substitution and four independently altered bounds spanning both sides of the 32-row block boundary.

## Independent checks

- I replayed 3,780 synthetic plans by grouping bodies in dictionaries keyed by reading and declaring unanimous finishes within each prefix. All 20 [reported fields](../../journal/0108_marks_virtual.md) agreed, including 844 refused openings, 1,049 missing branches, 253 refused continuations and 115 members routed to another command. The nine virtual tests passed, including the Base example where two predicted declarations became one individual pass and zero declarations.
- I built a separate game with 37 first jobs, five openings, six partitions and three families of eighteen second jobs. Literal maximization over trees and over openings agreed in all 4,995 contexts. Of these, 3,082 needed different trees and 1,895 needed different openings. Seven assignments matched all 24,570 [edge fields](../../journal/0109_marks_siblings.md). All three synthetic sibling tests passed after correction.

The caller still owns alignment of prediction columns to B IDs, registration of the matrix order and the physical origin of the calibrated records. Keep these diagnostic declarations separate from the work earned by the emitted price.
