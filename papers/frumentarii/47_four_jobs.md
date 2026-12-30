# 47 · Four jobs and a missing second moment

**Two pieces remain. Every prediction about either piece in isolation agrees across two histories. In one history the tool should treat both directly. In the other it should pay for a reading first.** The reading is equally unprofitable on its own piece in both cases. Its value depends on how much it can change the decision on the other one.

[Study 46](46_two_piece_memory.md) found a related choice with required earlier work. Here both histories arise under an optimal controller that pays for all work, chooses its own order and may decline the entire campaign. The contacts and prices are simulated.

## What the tool can do

Use the [two crosses in Study 45](45_parked_work.md#leave-a-promising-piece-unfinished) with the [contact law in Study 41](41_product_or_witness.md#what-the-tool-is-allowed-to-know). Start four blank 25 × 9 grids at zero. Depth increases into the material. East increases x and south increases y.

* Require 2 at C = (12,4), permit up to 2 east and south of C and require [2,3] north and west of C.
* Permit up to 2 at T = (12,2) and its east neighbor and up to 3 west and north of T. Its south neighbor X = (12,3) is C's north site, still required in [2,3]. Protect everything else at zero.

Use [east and south segments of length 0 through 4](../../docs/DESIGN_SPEC.md#2-hidden-body-experiment), including dwells. At each center mark the center, east and south to level q, north to N(q) and west to W(q). Keep the maximum at each site. A positive stroke costs 12 and reports only the resulting depth at its last center. A point anywhere or a zero-level stroke reads one site for p = 6.5. All ceilings must hold on every profile still possible. No private refusal, surface survey or hidden pass is observable. Earn 56 and retire the job immediately when every survivor conforms.

There is no action quota. Use product stock alone. Stop, switch and return freely, even to a known failure. Each job keeps its marks and its profile. At level 2, C exposes the depths w = W(2) and n = N(2). If w = 1 the piece cannot finish. If w ≥ 2, treating at T at level 2 supplies X and finishes the piece. Checking n instead can save that stroke.

## Three populations

Draw t once for all four pieces. Its values −1, 0, 1 have probabilities 1/4, 1/2, 1/4. Draw profiles independently given t. The west probabilities for 1, 2, 3 are 1/2, 1/4, 1/4. The table gives conditional north probabilities.

| w | n = 1 | n = 2 | n = 3 |
|---|---:|---:|---:|
| 1 | 3/8 + 3t/16 | 7/40 − 3t/32 | 9/20 − 3t/32 |
| 2 | 1/4 | 1/4 + 3t/16 | 1/2 − 3t/16 |
| 3 | 1/2 − 3t/8 | 1/10 | 2/5 + 3t/8 |

The five possible pairs of responses at levels 1 and 2 are (0,1), (1,1), (1,2), (2,2), (2,3). Within each level-2 depth draw the axis class independently and uniformly. All 25 profiles remain possible. North alone has probabilities 3/8, 7/40, 9/20 under every t. Neither axis alone distinguishes populations.

Write μ = E[t] and v = E[t²] given the paid record. Every profile probability is affine in t. On fresh work, or given the same single observed flank, equal μ gives identical distributions of the complete profile. That suffices to predict every receipt, certification and charge under any fixed continuation confined to that piece. Two pieces together can depend on v because their conditional probabilities multiply before averaging.

## Two earned histories

Mark C at level 2 and check west on all four. Suppose one piece shows 2 and the other three show 3. Read north on the piece showing 2, then on one showing 3. In the histories below, one checked piece earns a declaration immediately. Treat the other at T because its n is 1.

| North readings in order | Likelihood given the west results | Posterior on −1, 0, 1 | μ | v |
|---|---|---|---:|---:|
| 2, 1 | (1 − 9t²/16) / 8 | 7/46, 16/23, 7/46 | 0 | 7/23 |
| 1, 2 | 1/40 | 1/4, 1/2, 1/4 | 0 | 1/2 |

Both have earned 112 and paid 99 for five strokes and six points. The separate west and north histograms agree. Both have one match and one mismatch by the high/low count of Study 45. Two pieces remain with just the C mark and w = 3.

Each has north probabilities (1/2, 1/10, 2/5) in both histories. But the probability that **both** can omit T is 1/4 + 9v/64, respectively 431/1472 or 41/128.

Direct treatment earns another 44 per piece. Checking one first loses 0.5 on that piece in expectation. After a reply of 1, 2 or 3 the new mean is −3v/4, 0 or 15v/16 respectively. On the last piece the gain from checking is −0.5 + 4.5μ. Only a 3 on the first justifies another test. So the advantage of checking first over direct treatment is

    −0.5 + (2/5) max(0, −0.5 + 135v/32).

| Earlier readings | Check first | Treat first | Advantage of checking |
|---|---:|---:|---:|
| 2, 1 | 87.813587 | 88 | −343/1840 |
| 1, 2 | 88.143750 | 88 | +23/160 |

Treating either piece first retires it and destroys the opportunity. The choice changes at v = 56/135. With the prior fixed, replacing both 0.5 costs in the expression by p − 6 keeps the opposite decisions for 2343/368 < p < 1479/224, about 6.367 to 6.603. At an endpoint one history ties.

## Could another action win?

**Validity gives no signal.** I tried all 685 paths at the 15 positive levels on all 25 profiles. Exactly four commands fit every profile, the dwells at C or T at levels 1 and 2. The other 10,271 fit none. A line through X would mark protected (13,3). Since depths never decrease, no later observation can legalize a rejected command.

Let c and u be the maximum levels used at C and T, initially zero. Their endpoints report only the updated maxima. The only variable sites are C's west W(c), X at max(N(c),u), T's west W(u) and T's north N(u). Every point observes at most one axis, even after both dwells. The survivor set remains a product of class sets. Completion requires c = 2, w ≥ 2 and either u = 2 or n ≥ 2 on every survivor.

**Lower levels and T first.** Replace the first positive mark by C at 2. A point west of C reveals w and a point at X reveals n. To emulate any level-1 or clipped reading, purchase the corresponding depth and sample the within-depth class once. Given the two depths these class details are independent of t and of other jobs. Use the same simulated class on that axis even if the policy switches sites. All positive endpoint replies can be computed. T at 1 cannot raise X above the minimum N(2).

If the original policy certifies without establishing sufficient north, it had to pay for T at 2 as well as C at 2. Deliver T then if needed. If the replacement certifies earlier without T, both axis depths are already known. Further simulated replies on that retired job can add no population information. This reproduces the original evidence at no greater cost. It uses exact point sensing, stable profiles, free deferral, the specified class distribution and immediate retirement without a bonus for delay.

**Either first point.** Opening, checking west and treating on high earns 44/2 − 12 − 6.5 = 3.5 even with t known. After a north-first opening the minimum chances of high west over the three t values are 1/4, 13/56 and 19/48 by north depth. Each times 44 exceeds p. Thus buying west always pays. Collecting all four west readings up front retains every useful option. A west depth of 2 always merits checking north, worth 12 × 3/4 − 6.5 = 2.5 in every population. Take these checks before discretionary ones.

**Information from a failed piece.** After w = 3 the gain from checking north is −5, −0.5 or 4 under the three populations. For a posterior chance s of t = 1, even perfect knowledge improves over the better fixed choice by at most min(4s, 5(1−s)) ≤ 20/9 per such piece. Two cannot repay a point on a failed job. With three untested and one failure there was no other paired evidence, so s = 1/4 and the bound is 3 total. This uses the four-job horizon. At other prices in the interval above the per-piece bound stays at most 9/4 and the three-piece bound stays below 3.1.

Even allowing a separate independent blank, [one mark and two further purchases](45_parked_work.md#can-a-separate-blank-buy-the-evidence-more-cheaply) cost at least 25 at p = 6.5 before any joint evidence. Four times 20/9 cannot cover that price. A blank sharing an active profile can expose the two depths already available on C.

## Reproduce the optimum

Let k count the remaining pieces showing only w = 3. Use current population weights b, the table's predictive probabilities P and the posterior b′ after each paired reply. Relative to treating all directly, use J(0,b) = 0 and

    J(k,b) = max(0, −0.5 + 4.5μ
                   + sum over j of P(n=j | w=3,b) J(k−1,b′(j))).

Average over the four west draws and the paid replies on w = 2. Add 14 for the opening strategy and 2.5 per piece with w = 2. On the displayed west results, checking the 2 first adds 3.685430 over direct treatment against 3.368486 for checking a 3 first. After north gives 2 or 1 there, checking a piece with w = 3 adds 3.939844 or 0.801875 respectively. No one had to prescribe either check.

| Four jobs | Expected net |
|---|---:|
| Forget earlier jobs, check north only for w = 2 | 16.500000 |
| Best serial policy, finish or discard before opening another | 16.603861 |
| Use all w = 2 evidence, then check only for positive immediate gain, updating each time | 16.700662 |
| Optimal with parking | 16.751957 |

For serial work, after each west receipt compare advancing to the next job at unchanged belief with paying for north, adding 12 on two highs and averaging the next value at the updated belief. Include 3.5 per opening.

**Independent check.** I enumerated all distinct partitions from reading any of 225 sites at each active local state (c,u,surviving profiles), retaining completed states as evidence. There were 587 local states, 104 certified. Starting with the four displayed west readings I searched all 52,440 reachable unordered campaign states including both levels. Trying T at level 1 first at the two disputed decisions gives 76 and 76.14375, each 12 below optimal.

Starting instead from four blanks and dropping level 1 by the argument above gives 53 local states and 367,290 unordered campaign states. I kept either entry, actual treatment charges, clipping at X and mandatory retirement. Each population's class-pair masses have common denominator 1,280. Weight a campaign state by multiplying the four surviving masses within each population and summing with weights 1, 2, 1. Each child contributes its weight times the immediate net plus its own weighted continuation. Skip deterministic actions changing nothing. Divide the initial weighted value by the initial weight. The result matches the smaller recursion exactly at **1097856273/65536000**.

## What a model would need to show

* **Test the two histories separately.** The west event has probability 1/64. Under this scheduling rule the histories then have probabilities 23/256 and 1/40, giving campaign frequencies 23/16384 and 1/2560. Always treating on these two branches loses only 23/409600 in the overall average. Balance them for a diagnostic and report natural incidence separately.
* **Measure the missing quantity.** On fitting campaigns with two pieces showing w = 3, commit to checking both before either reply. Charge both points. Score each 4/3 on sufficient north and −4/3 on insufficient north. Each score has conditional mean t. Their product has conditional mean t², so its prediction given history targets v. Collecting the second only after a favorable first reply would bias this test. This normalization uses the known population family.
* **Compare against two numbers.** The weights are ((v−μ)/2, 1−v, (v+μ)/2). A paired count table also suffices. Evidence from retired jobs distinguishes the histories. A learner could use receipt order, treatment target or certification timing as a shortcut. A controller choosing its own schedule might keep information in unfinished work or avoid this pair entirely. These examples rule out deciding from current work and single-piece forecasts alone at the two states.
* **Why three populations and two earlier pieces?** Two distinct laws have a unique mixture weight at any given full fresh-profile prediction. More generally, suppose only one earlier job's transcript differs. Condition first on common evidence. Write P for the random full-profile distribution. Each transcript's likelihood is linear in P because that job uses just one profile. Let g be their difference after dividing each by its prior average. Equal posterior mean profiles give E[P g] = 0. Since g itself is linear in P this implies E[g²] = 0, hence identical posteriors. This argument assumes independent draws given a shared law and common evidence on active pieces. It concerns a complete fresh-profile forecast. Matching a few sensor averages is a weaker test.
