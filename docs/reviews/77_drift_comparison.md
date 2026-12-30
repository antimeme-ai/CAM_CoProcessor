# 77 · How much can the selector spend?

**No material discrepancy found.** I checked the [comparison arithmetic](../../scripts/drift/compare.py) against the [plan](../DRIFT_PLAN.md#5--score-after-issuance) and [review 57](57_drift_learning.md) with generated records only. All six [tests](../../tests/test_drift_compare.py) passed.

## A fee tie that depends on the weighting

Take c = 3 and p = 1/4. Offer every first plate. Let the matched forecast carry whenever allowed. Method 14 buys on every eligible pair. The free policy 15 verifies on every purchase flag, as does 17 in this example.

| Run | Absolute change | Method 14 | Scored cost |
|---:|---|---|---:|
| 1 | 7 | Buy and verify | 13/4 |
| 1 | 3, late anchor | Compulsory verification | 3 |
| 1 | Missing anchor, valid target | Compulsory verification | 3 |
| 2 | 5/2 | Buy and carry | 11/4 |
| 2 | Missing target | Buy and verify | Undefined |

The last purchase keeps its fee in the unscored account. Methods 1, 15 and 17 tie at 3. Method 14 matches them by pair. By run its mean is 35/12, saving 1/12. Its weighted purchase rate is 2/3, so the same purchases can bear another 1/8 each. Charge for the first plate too and its margin against method 1 falls to −1/6.

## Keep the two perturbations separate

Give the three defined changes scales 1, 1 and 3. Reweighting the covered rows changes the nominal margin against 15 to 1/16. The absolute change in run two can reach zero inside its signed interval. The paired margin spans **−23/16 to 21/16**. Instead hold the targets fixed and allow either verification choice on both scored purchases. The whole scored margin against 15 spans **−5/6 to 1/12**. Against 12 it stays zero, since both purchasers respond to the same indication.

I also evaluated 35 pairs in six uneven runs by direct rational invoices, averaging within runs separately after exclusions. All 108 panels agreed on fee decomposition, hindsight choices, ceilings and contribution weights. Testing the signed interval endpoints and zero when reachable reproduced 4,536 target bounds. Toggling shared actions together reproduced 2,808 input bounds.
