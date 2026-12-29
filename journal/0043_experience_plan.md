# 0043 · 2026-12-29 · What to compute once

We have 518,400 ordered pairs of new blanks. Eight bodies each. A new exhaustive search for every pair and branch would spend most of its time answering the same question about the next piece. The [implementation plan](../docs/EXPERIENCE_PLAN.md) factors that question by goal and support. Within one unfinished piece we still need each body's actual paired surface. At the change of blank the surviving set suffices under the stationary assumption.

- The [search reviewer](../docs/reviews/10_search.md) found two futures that demand different splits of the same four bodies into equal halves. The identity of each survivor matters. The review also caught misleading wording in the 901 prediction. I corrected the [design](../docs/EXPERIENCE.md). A second cut can produce three more conforming pieces despite making no more declarations possible.
- The [contact reviewer](../docs/reviews/10_contact.md) found a stale tree for which the visited path agrees exactly. Its unvisited branch gives it away. Verify the partition before use. A silent excess case on 1082 checks that a survey on the true surface never stops a second action that is still legal to the observer.
- The [learning reviewer](../docs/reviews/10_learning.md) supplied a separate count of each subset's multiplicity across the 127 questions, plus a timing example on 1130. Check which questions get asked. Distinct reading groups can share an optimal full-support question even when their first maximizing IDs differ.

The full corpus check succeeded on all 558 originals. This stage uses only the simulator. No data downloads are needed.
