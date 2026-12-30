# 91 · One donor per campaign and recipient

[Intervention](../CAMPAIGN_PLAN.md#6--issue-decisions-without-the-evaluation-laws) · [Crossing](../../scripts/campaign/crossing.py) · [Tests](../../tests/test_campaign_crossing.py)

**Resolved search failure.** Give five campaigns four type 2s each, four campaigns four type 3s each and two campaigns one type 3 each. Fill the rest with west failures. The four full type-3 recipients need 16 pieces and can obtain at most 12 from one another plus two elsewhere. The previous fallback could repeat the same forced type-2 donor sets in (4!)⁵ orders before exhausting the search. The revised degree check rejects this case before search. Choosing unordered donor sets also removes the redundant orders.

Keep the exact fallback. In (type 2, type 3) counts the five rows (0,1), (1,1), (2,0), (2,0), (3,1) pass the separate and pooled degree checks. Type 2 forces donations both ways between the second and fifth campaigns. The required type-3 cycle among the first, second and fifth must repeat one of those donations.

An independent dynamic program assigning both donor sets per recipient agreed on all 3,060 four-row count multisets and 11,628 five-row multisets, with 105 and 1,413 feasible respectively. Both rare types in any column passed at 32 seeds each, including the final-column repair. All five tests passed.

**Development only.** At 512 campaigns across 72 logs, all 117,843 high pieces moved once, preserving west, with no self or repeated campaign donor. Reversing the batch and changing every paid north grade preserved the addressed permutations. Among same-west high pairs, agreement on whether north suffices fell from 30,104 to 17,601 of 35,328 in balanced and from 30,011 to 18,794 of 35,343 in independent. Each recipient gets independent population draws that can coincide. Other recipients can use other pieces from the same donor. Keep comparisons paired by task.
