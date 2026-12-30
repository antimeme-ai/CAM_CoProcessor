# 45 · When is a failed piece worth keeping?

**A failed piece can still tell the tool whether to start the next one.** On the first drawing, three blanks earn positive expected value only if the tool may inspect a piece it can no longer finish. On a second drawing, evidence from a later job changes whether an earlier one needs another stroke.

[Study 44](44_joint_observations.md) priced information after required work. Here every action is optional and charged from the start. The tool can choose any permitted stroke, inspect any site, switch pieces, return to old stock or stop. These are exploratory finite examples with invented responses and prices.

## What survives a change of piece

Use [Study 41's contact law](41_product_or_witness.md#what-the-tool-is-allowed-to-know). Each blank starts at zero on a 25 × 9 grid, x east and y south. A stroke follows one of the [685 straight paths](../../docs/DESIGN_SPEC.md#2-hidden-body-experiment) east or south, including dwells. At each center at level q from 0 to 15, mark the center, east and south to q, north to N(q) and west to W(q). Keep the maximum at each site. A flank’s response at levels 1 and 2 is one of (0,1), (1,1), (1,2), (2,2), (2,3) in class order. At zero its mark is zero. Above 2 add q − 2 to its level-2 mark. A stroke reports the resulting depth at its last center. A point reads one site.

Pay A per positive stroke and p per point, including a zero-level stroke. Enforce all ceilings on every surviving profile. Earn R and retire a piece as soon as every survivor meets every demand. Keep other pieces available, even after a failure. The controller receives no survey, profile label, hidden permission signal or credit for an unverified physical pass. Switching and storage are initially free.

One population persists across the campaign. Each job independently draws a profile from it and keeps that profile and its marks on return. Call a flank **low** if its level-2 depth is 1, **high** if 2 or 3. Draw each axis uniformly from classes 1–2 for low and 3–5 for high, independently given the two categories.

| Population | Both low | Low, high | High, low | Both high |
|---|---:|---:|---:|---:|
| 1 | .45 | .05 | .05 | .45 |
| 2 | .05 | .45 | .45 | .05 |

Start with equal odds. Either flank alone is high half the time in either population. Only the association changes. A depth 2 opposite a 3 counts as a match. Let z count observed matches minus mismatches on distinct jobs. The odds of population 1 are 9ᶻ to one. With posterior probability b of population 1, the chance of a match on another job is e = 0.1 + 0.8b. Each population gives all 25 profiles positive probability. No amount of learning removes a possible profile on a new piece. Looking back at old stock reads an existing mark. It does not require the current profile to reproduce it.

## Check the other side

Allow a unit cross centered at C = (12,4). Require exactly 2 at C, permit up to 2 east and south and require [2,3] north and west. Protect everything else at zero. Use R = 24, A = 6 and p = 1.

Only dwells at C at levels 1 and 2 can make positive marks. Every other center would violate a ceiling. Both dwells have known endpoint readings. Level 2 is necessary to finish and exposes both flanks.

A level-1 experiment cannot improve the answer. At the same price level 2 exposes the more useful marks. Given an exact level-2 flank reading, the distribution of its level-1 response is independent of the population and opposite flank. A controller can simulate that earlier reading from the purchased one, keeping its simulated value on repeats. A later level-2 dwell would overwrite the earlier cross anyway.

For one piece at equal odds the best attempt at completion pays 7 to mark and inspect one flank. After a high, inspect the other. Expected reward is 6 against cost 7.5. Stop before starting.

**With three, inspect both sides of the first piece even after a low.** Stop on a mismatch. A match makes the next two jobs worth 4.815 together. On the second piece inspect the other side only after a high. A mismatch there returns the odds to even and leaves the third blank untouched. Otherwise start the last job at favorable odds.

The first experiment costs 8 against expected reward 6. The campaign earns −2 + 4.815/2 = **0.4075**. It averages 0.64875 declarations, 1.955 strokes and 3.4325 points. Half a point in expectation is spent on a known failure.

| Blanks | Free interleaving | Finish or discard each in turn |
|---:|---:|---:|
| 1 or 2 | 0 | 0 |
| 3 | 0.4075 | 0.4075 |
| 4 | 1.682575 | 1.678750 |
| 5 | 3.0203125 | 2.98673125 |

For three jobs a hard limit of eight total interactions yields zero. Nine suffice. With no interaction cap, changing p to 0.9 or 1.1 gives 0.75075 or 0.06425. Banning the failure measurement still gives zero at both prices. Narrowing the match probabilities to 0.85 and 0.15 respectively removes the profitable start at p = 1.

### A decision that disappears with the old stock

On four pieces observe a match on 1, one low on 2, then a high and a mismatch on 3. The odds are even again. Opening the last blank would lose 1.5. If piece 2 was discarded, stop.

Instead read the untouched flank on **piece 2**. A match makes the last job worth 2.34. A mismatch leaves zero. The reading is worth −1 + 2.34/2 = **0.17** net. Just after the first low on 2, while the odds were favorable, it was better to wait. This branch has probability 0.5 × 0.5 × 0.5 × 0.18 = 0.0225. Its contribution of 0.003825 accounts for the advantage over settling each piece in turn. A return charge of 0.17 erases this opportunity.

### Reproduce the decision

Let V(n,h,l,z) be the remaining value with n untouched pieces, h showing just one high and l just one low. A mark without a first point provides no information and can be deferred. Let B(h,l) average V(n,h,l,z′) with z′ = z+1 at probability e and z−1 otherwise. Maximize among applicable actions.

```text
stop                0
open                −7 + [V(n−1,h+1,l,z) + V(n−1,h,l+1,z)] / 2
read after a high   −1 + 24e + B(h−1,l)
read after a low    −1 + B(h,l−1)
```

Open uses two interactions. Either remaining read uses one. For serial work finish or discard a pending piece before opening another.

**Can a less precise reading get around the failure rule?** Forbid further actions on a piece once no survivor can finish it. Check the cheapest point price above, p = 0.9. After a level-2 high the opposite reading always pays, even in population 2, so take it immediately. After a low it is forbidden. A fresh attempt earns 12e − 7.35 before future work. Only two highs on the first piece justify continuing. Their probability is 1/4. The next two jobs are then worth 2.49 + 0.5 × 2.49 + 0.41 × (12 × (0.1 + 0.8 × 81/82) − 7.35) = 5.1015. The initial attempt earns −1.35 + 5.1015/4 = −0.074625.

A level-1 probe could hide a failure, so check it separately. The stroke and first flank cost 6.9. Each success still requires a level-2 stroke and a reading of the opposite flank, leaving at most 17.1. Grant perfect population knowledge for the other jobs, worth 3.45 each in population 1 and zero in 2. For n remaining blanks this bounds a level-1 opening by

    −6.9 + 17.1(0.05 + 0.4b) + 3.45(n−1)b.

For n = 1 or 2 this never beats the level-2 or stop choices at reachable odds. At n = 3 a first reply of zero, probability 1/4 in either population, forces abandonment with no update and two blanks worth zero. Grant the future advantage only on the other 3/4. The bound becomes −6.9 + 17.1/4 + 0.75 × 3.45 = **−0.0375**. Stopping wins and increasing the point price cannot help.

## Leave a promising piece unfinished

Add a second unit cross at T = (12,2). Permit 2 at T and its eastern neighbor and 3 west and north. Its southern site is C's north site X = (12,3), still required in [2,3]. All original bands stand. This time use R = 56, A = 12 and p = 7.

C and T are the only positive centers. A line joining them would mark the protected site (13,3). A treatment at T at level 2 supplies X regardless of the north response. Only C can supply the west demand. Either dwell exposes both responses on a fresh piece. Start at C instead of T and the same two readings are available while keeping the option to avoid T. The level-1 argument still applies. T at 1 cannot raise X above the minimum mark of C at 2.

A profitable rule marks C at 2 and inspects west. Stop this job on a low. On a high, treat at T and collect 56. This earns −12 − 7 + (56 − 12)/2 = **3 per job** in either population. At equal odds, inspecting north before treating a west-high job saves a treatment with probability 0.5, losing 7 − 6 = 1 in expectation.

**Check west on both jobs before settling the first high.** If only one is high, treat it at T. When both are high, pay to inspect north on the second.

* On a low, treat both directly.
* On a high, the second is finished. The first now has an 82% chance of having sufficiently deep north. Read its own X, treating only if needed.

The experiment loses 1 on the second piece alone. A high makes the next test worth 12 × 0.82 − 7 = 2.84. Conditional gain is −1 + 2.84/2 = 0.42. Both west readings are high with probability 1/4. **Total utility is 6.105** versus 6 for the best serial controller. Both expect one declaration. The active plan reduces expected T treatments from 1 to 0.7725 while increasing points from 2 to 2.375.

| Blanks | Ignore past jobs | Serial optimum | Free interleaving |
|---:|---:|---:|---:|
| 1 | 3 | 3 | 3 |
| 2 | 6 | 6 | 6.105 |
| 3 | 9 | 9.22125 | 9.39875 |
| 4 | 12 | 12.70375 | 12.8573625 |

At six total interactions on two jobs the best value is 6. Seven suffice for 6.105. Charging an extra 0.21 whenever the first high piece is parked consumes this plan's advantage. Without a cap or return cost, for p in [6.768, 7.28] the serial optimum is 2(10 − p). Interleaving adds (10.92 − 1.5p)/4. I checked both endpoints by exact optimization. Each stated policy is affine in p and optimal at both endpoints. No competing affine policy can win in the interior.

### Allow either first inspection

Count jobs showing just west high, west low, north high or north low. Opening costs 19, choosing an axis and observing either category with probability one half. Credit the guaranteed net 44 on west-high jobs in advance for the treatment option. The controller still has to deliver it or certify completion. To measure the other side, pay 7, update z and add the corresponding immediate amount.

| First reading | Match | Mismatch |
|---|---:|---:|
| West high | 12 | 0 |
| West low | 0 | 0 |
| North high | 56 | 0 |
| North low | 0 | 44 |

Maximize over openings, pending questions and stop. This advance is for the price-only calculation. I used literal actions for the hard budgets.

A smaller rule matched this calculation for one through seven jobs. Collect all west results. With k west-high jobs left, decide whether to inspect one more north response or treat the rest directly.

```text
J(0,z) = 0
J(k,z) = max(0, 12e − 7 + e J(k−1,z+1) + (1−e) J(k−1,z−1))
```

Average J(k,0) over the fair binomial count of highs and add 3 per job.

## Can a separate blank buy the evidence more cheaply?

The calculations above use product stock alone. Challenge the unrestricted controller with a separate blank. Give the [coupon](41_product_or_witness.md#what-the-tool-is-allowed-to-know) no reward and allow any number of paid actions. The first straight stroke reports its own level. Its north and west translates never intersect, so a point sees at most one axis. A second stroke reports the maximum of its known level and the old endpoint depth. Thus two actions cannot reveal a joint outcome on a fresh blank. Since A ≥ p, the first possible joint evidence costs at least A + 2p. One dwell and two points attain it.

If a coupon shares an active job's profile, the necessary C mark already exposes both axes for the same price as a coupon mark. One point there can supply either axis. Two can supply the complete level-2 pair. Higher levels are determined by those readings and the remaining level-1 details carry no additional population information conditional on them.

For an independent draw, grant the coupon a perfect population label at the first informative purchase. Earlier isolated replies have the same distribution in both populations and can be simulated until then. Check this rival without an interaction cap.

* On the first drawing at p = 1, knowing the population earns 3.3 per untouched job in population 1 and zero in 2. Compare with stopping or making the ordinary attempt. Perfect information adds at most min(3.3b, 6.3(1−b)) per untouched job, at most 1.65 at the reachable odds. Already exposed highs are worth testing even in population 2. Exposed lows cannot finish. Four jobs cannot justify the separate cost of 8. At five untouched jobs the perfect value is 8.25 against 3.0203125 already available.
* On the second drawing at p = 7 the label adds at most 1.9 per untouched job over the simple rule. On pending work, treat after west high, skip after west low and check west after either north answer. Each gives up at most 3.8 against known-population choice. Four jobs cannot justify 26.

A sensor that spans both axes at once would change the comparison. So would losing the marks or changing the profile on a piece midway through the job.

## Independent finite check

I checked the 685 segments at all 15 positive levels under each drawing. On literal grids I retained every distinct partition of surviving profiles from reading any of 225 sites after every reachable history, including on failed work. The local state has the two maximum commanded levels and a subset of 25 profiles. Every joint tuple remains possible across jobs within those subsets. Keep completed states as evidence while allowing no further action on them.

The class probabilities have common denominator 720. A campaign state's unnormalized weight is the sum over both populations of the products of its local weights. Each child contributes its weight times the immediate net reward plus its own weighted continuation. For a hard budget subtract one interaction on every action. I removed deterministic no-change actions and grouped interchangeable pieces.

The first cross gave 114 local states and 253,460 unordered three-job states. Value was exactly **163/400**. The second gave 587 local states and 172,578 unordered two-job states. Value was **1,221/200**. Both reproduce the smaller recursions with all treatment orders, probes, switches and revisits available.

Can a learned controller spend on the right *piece* at the right time? Compare it to the count rules above. Redraw the population independently for every job and the cross-job incentive should disappear. Keep the tests of an unseen response law separate from inference among known candidates.
