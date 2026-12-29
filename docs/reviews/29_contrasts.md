# Paired promotion criteria · independent review

I checked [the contrasts](../../scripts/advance/contrasts.py) against [the decision criteria](../ADVANCE.md#checks-before-interpreting-a-gain) and [the population plan](../../journal/0077_advance_cohorts.md). I used invented forecasts and development trials only. All six [unit tests](../../tests/test_advance_contrasts.py) passed.

## Same cases on both sides

The initial loader accepted identical strict hits (0, 2, 0) on different parent counts, (2, 4, 0) for Direct and (4, 2, 0) for Joint. This gave Joint an artificial gain of 1/4. Changing only the jointly new counts from (1, 1, 2) to (1, 2, 1) with totals (6, 6, 12) gave a gain of one. Matching the aggregate count missed both errors.

The revised loader rejected both changes, a wrong subgroup size, impossible strict counts, excessive declarations and a swap advantage of 9,999 on one favorable edge. It also rejected 2211 as a failed model. A failure of model 211 correctly marks both its projected and wider policies.

## Exact gates and interpretation

- I constructed three synthetic families by rearranging the development quartet on A901 and A970. For all 97 policies I recomputed family totals and parent-weighted rates, and exchanged the assigned plans on each edge. The results agreed. Only the primary population emitted promotion gates.
- For seven parents with 1,800 through 1,806 strict cases, let Direct recover 900 on each. Add (1, −6, 15, −20, 15, −6, 1) to obtain Joint. The two displayed means coincide in binary64. The exact difference of **1/602190306406236378600** correctly passed the strict comparison.
- Independent arithmetic matched all 36 criteria on 300 randomized comparisons, 243 signed seed patterns and 27 family patterns. Each of the 75 single-model failures blocked an otherwise positive recommendation. A failed comparator or empty required slice left that comparison unresolved.
- The gates count wins separately against Direct and Raw. In an invented pass, ties on different seeds gave four wins apiece and three in common. Each comparison won two B families with one in common. The separate overlap table reported (3, 1). Read that table alongside the paired contrasts.
