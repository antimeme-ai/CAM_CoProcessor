# 53 · Which reading buys which action?

**Accepted after correction.** I reviewed [interventions](../../scripts/marks/intervene.py) and [diagnosis](../../scripts/marks/diagnose.py) against [phase 7](../MARKS_PLAN.md#7--find-the-mistakes-that-matter) and [journal 0113](../../journal/0113_marks_intervention.md). I used hand drawings, synthetic records and CPU inference only.

## Same commands by member, different behavior

On the Base drawing I set T and U to zero except for two invented first replies and two terminal successes. For opening index 0, members 0 and 4 report 1 and 2. They meet both demands only at second indices 1 and 2 respectively. Exchange the two replies alone. All 21 selected rows stay identical when indexed by member. Under support 17 the observer now sends command 3 on reading 1 and command 2 on reading 2, reversing the earlier assignment. Both declarations disappear on replay. The price and payment stay fixed.

The original `later` field missed this change. The revised [test](../../tests/test_marks_intervention.py) preserves that member comparison and checks the new map by reply. I reproduced one changed plan and two changed actions on 17. On 19 further drawings using altered readings, direct maps agreed in all 399 support contexts. Among unchanged openings I counted 212 changed plans, 260 removed replies, 344 added replies and four actions changed at shared replies. A missing reply differs from a branch that chooses stop.

## Three checks at the boundaries

- **Payment.** In a synthetic assessment with only code 0 issued on Base, increasing both J and the B payment by 200 for unselected code 2 passed the old totals check. The published one-record intervention then appeared to gain 30 declarations instead of losing 170. The [assessment](../../scripts/marks/score.py) now binds drawing order and all seven prices before intervention. The revised loader accepted the original and rejected the altered amount.
- **Repair addresses.** Matching two saved lists and four cardinalities allowed an unrelated selection of 48 records. The new check reconstructs the addresses from the actual selection and matrix mapping. A synthetic list with 24, 12 and 12 occurrences passed. Moving one address while preserving the pattern counts failed.
- **Missing measurements.** One missing terminal entry can affect nine support searches on three drawings. The revised columns name both denominators. An independent enumeration matched all 168 synthetic searches, 85 affected. A live group can encounter a missing query even when a different member would also refuse that continuation.

All ten [intervention](../../tests/test_marks_intervention.py) and [diagnosis](../../tests/test_marks_diagnose.py) tests passed. Exact rational averages over groups of 3, 5 and 11 agreed for payments, gains, losses and choice changes under both weightings. Forecasts without contact records contribute no trajectory comparisons. Retain the release failure counts alongside those denominators.
