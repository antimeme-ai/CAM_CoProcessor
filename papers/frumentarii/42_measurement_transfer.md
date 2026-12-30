# 42 · Same work, different evidence

**Change the order of three required contacts. Every hidden body leaves exactly the same final surface as before. The tool can certify nine pieces instead of two.** For another drawing the old order is cheaper. This gives a test of whether a selector understands which earlier mark a paid reading describes.

I evaluated 4,480 development drawings. Choosing a measurement from the live history helped substantially more often than adapting the order of the work. The exact controller is small. These are exploratory simulations, with no machine settings or held evaluation.

## A productive way to ask a question

Use the [25 equally weighted profile pairs, contacts and point coupons from Study 41](41_product_or_witness.md). Depth increases down into the surface, x east and y south. For each profile the north and west responses N and W independently have one of the five prefixes (0,1), (1,1), (1,2), (2,2), (2,3) at levels 1 and 2. Level q means request q + 1. The center, east and south receive q. Each site keeps the deepest mark. Pay one action to make a contact and receive the depth at its final center. The body persists across the whole job.

Make a pad around a site Z. Use a pair (a,b) from 0 through 2 excluding (0,0).

* If a is positive, dwell one site east of Z at level a. Demand exactly a two sites east of Z.
* If b is positive, dwell one site south of Z at level b. Demand exactly b two sites south of Z.
* Sweep east at level 1 from two sites west of Z to Z. Demand exactly 1 immediately south of the starting center.

Permit 3 on the union of the unit crosses of these paths, with the three stated demands taking precedence where present. Protect everything outside the work regions at zero. Each operation supplies a distinct required depth in every ordering. The dwells report their own level. The sweep reports

```text
max(1, W(a) if the east dwell has happened, N(b) if the south dwell has happened).
```

Omit absent terms. Putting both dwells before the sweep pools the two responses. Moving one after it isolates the other. The operation list and final stock stay fixed.

Complete the pad at (5,4), then one at (12,4), choosing the order within each. These are required operations with an external purpose. After them allow one product action and at most one optional coupon on fresh material. The coupon costs two actions to dwell and probe one flank. As in Study 41 the four useful numerical queries are N(1), W(1), N(2), W(2). Stop is free. Protect every ceiling for every surviving explanation. Earn one declaration only when all survivors conform. The independent physical survey never supplies an observation.

## Terminal work

For the first two families put a five-site cross at C = (20,4). Require exactly q at C, permit q east and south, and give the north and west sites independent closed bands from the same row below. Only C at q can finish.

| Family | q | Choices per flank |
|---|---:|---|
| Deep | 2 | [0,3], [0,2], [2,3], [2,2], [3,3] |
| Shallow | 1 | [0,2], [0,1], [1,2], [1,1], [2,2] |

For the **elbow**, replace the cross by the union of crosses centered at (19,4) and (20,3). Require exactly 2 at their common site C. Give the other common site (19,3) any deep band. Allow 2 or 3 independently at (18,4) and (20,2), and 2 elsewhere inside. The western center at level 2 contributes N(2) at the shared corner. The northern center contributes W(2). Centering on the shared corner itself would extend a positive flank into protected stock. Either of the two allowed finishes reports 2.

### Same surface, same three numbers

Consider one (2,2) pad in isolation and the deep cross. Compare east, south, sweep with east, sweep, south. The pooled response is max(W(2),N(2)). The early sweep reports W(2). Both paid sequences can be **2, 2, 2**, even on the same body.

| Both terminal flanks | Pooled, declarations / coupons | Early, declarations / coupons |
|---|---:|---:|
| [0,2] | 16 / 0 | 16 / 20 |
| [2,3] | 2 / 9 | 9 / 15 |

Under [2,3] the last contact is always legal. A pooled 2 establishes that neither value exceeds 2. A single query cannot certify that *both* equal 2. An early 2 already establishes the west demand. Query north. The order and site of the earlier sample are part of the evidence.

### Same paid evidence, different action

Run pads (1,0) then (0,1), with the dwell first on each. After sweep readings 2 then 1, W(2) is at least 2 and N(2) is unknown. On the deep cross with both bands [2,3], ask N(2). With both bands [0,2], N(2) is already bounded above by 2. Ask W(2). On the elbow with all three variable ceilings at 3 and shared demand 2, take the **northern** finish directly. Exchanging the two sweep readings selects the western finish.

On the [2,3] cross all product finishes are admissible. Keeping both sweep answers earns 8 declarations, retaining just the last earns 6 and sorting the pair earns 4. Erasing both earns zero even with the coupon. On that elbow both commands are always admissible. Keeping order and sorting each earn 19, but sorting costs 21 coupons instead of 9. These memory comparisons merge indistinguishable histories before choosing, admitting and declaring. The route is fixed so it cannot carry the missing bit through a previous choice.

### When the first answer changes the second pad

Use (0,2) then (2,1) and the shallow cross with north [1,1] and west [0,1]. Read N(2) on the first pad.

* After 1, expose W(2) on the second pad. On W(2) = 1 ask N(1) on the coupon. Two profiles finish.
* After 2, expose N(1) by putting the eastern dwell last. A sweep reply of 1 now identifies north class 3. Ask W(1) to finish three profiles.
* After 3, no finish is possible. The required pad work still counts.

This earns five declarations for 23 additional actions and nine coupons. The best fixed order earns four for 12 additional actions and four coupons. At Study 41's charges the extra declaration costs 11 × 0.05 + 5 × 0.10 = **1.05**. The higher count loses on that tradeoff. Both pay 125 actions for the pads. If work could be declined before those costs, a comparison would also need the value of the pad work.

## What actually has room to improve?

Cross the 64 ordered pad pairs with the 25 deep, 25 shallow and 20 elbow finishes. Each drawing uses every profile once. Maximize declarations D, then minimize paid actions I, then coupons Q. I in this table includes both actions of every coupon and every final product action. Add the common pad costs of 200,000, 200,000 and 160,000 actions respectively.

| Policy | Deep D / I / Q | Shallow D / I / Q | Elbow D / I / Q |
|---|---:|---:|---:|
| Erase pad readings | 8,000 / 33,600 / 12,800 | 8,640 / 34,240 / 12,800 | 15,680 / 57,280 / 20,800 |
| Always sweep last | 13,565 / 40,415 / 13,425 | 14,559 / 48,677 / 17,059 | 22,069 / 45,847 / 11,889 |
| Best fixed orders | 14,125 / 33,041 / 9,458 | 15,233 / 39,841 / 12,304 | 22,287 / 39,711 / 8,712 |
| Preselect coupon question | 14,062 / 32,500 / 9,219 | 14,909 / 38,001 / 11,546 | 22,124 / 38,782 / 8,329 |
| Adaptive orders and question | 14,125 / 32,843 / 9,359 | 15,243 / 39,659 / 12,208 | 22,287 / 39,565 / 8,639 |

Fixed orders are optimized separately for each drawing with adaptive inspection. Preselection fixes one of four questions per drawing but permits adaptive orders and declining the purchase. Restricting coupons to level 2 alone matches the final row on deep and elbow, but earns only 10,424 on shallow. With no coupon the three optima are 9,997, 8,523 and 18,217. Knowing the profile in advance would permit 14,400, 16,384 and 22,592 respectively.

Separate timing from identity. Commit to buying or skipping the preselected question before the first reading. Deliver the coupon result only after both pads. Let the final choice use every paid answer. This retains the preselection counts by buying on all 25 profiles whenever the question improves on no coupon. The costs rise to 22,550, 31,550 and 18,725 coupons respectively, versus 9,219, 11,546 and 8,329 when timing is adaptive.

Adaptive orders beat the best fixed orders in D on just **10 drawings**, all shallow. They save actions at equal D on another 106. Adaptive question choice improves D over preselection on **28 deep, 186 shallow and 71 elbow** drawings. Even restricting to cases where every intended finish is legal under every profile, those counts are 7 of 576, 95 of 576 and 9 of 192. Keep this stratum. A large gain over erasure alone could mean the selector learned a simple threshold.

### Independent checks and a cheap competitor

For each drawing keep a 25-bit set H of compatible profiles. Intersect with the set predicting each received reply. For each possible finishing action store a mask of bodies on which the entire drawing would pass. A set H contained in one such mask earns |H| for one action per member. Otherwise for each coupon split H by its reply and add the sizes of children each covered by a single finish. A question rescuing m profiles costs 2|H| + m actions. Include free stop. The last useful product contact always reports its own level, so a coupon bought after that action cannot improve on making the same purchase just before it. Optimize orders by summing children before choosing their parent action. A fixed second order must serve all first replies.

I independently replayed every permutation of the pad contacts on literal grids, checking progress and final stock equality. I enumerated all catalogue contacts that could supply the last demand and built the passing masks from those surfaces. Optimizing these masks reproduced the numerical flank calculation on all 4,480 drawings. At the end of two pads there were only **74 distinct nonempty H** across orders and readings. A small explicit comparison of masks is a serious baseline.

**The operation list matters.** On (1,0) followed by (0,1) and the [2,3] deep cross, merge the first sweep and its adjacent dwell into one longer sweep. The stock is identical. This sacrifices the W reading but saves a product action. Keep the second pad's N indication. Only when it reads 1, check N(2) on a coupon. When N(2) suffices, mark C and use the saved ticket to read the actual west depth. This earns all nine feasible declarations in 135 total actions including 15 coupons, versus eight in 132 with the original list. The table bounds scheduling under the stated contract. It cannot bound a controller free to redesign the work.

## A transfer test worth reserving

* **Separate the questions.** Hold the routes fixed first to test which observation to purchase. Then permit reordering. Compare the explicit controller, fixed and depth-two alternatives above, a learned direct selector and a learned predictor of the response to each proposed query. Give the learned methods the same drawing, operation list, action history, paid answers and budget. Keep the actual profile, posterior mask, simulated survey and action values outside their inputs. Score declarations and purchases on the same starts. Show misses on strict choices separately from ties, and charge failed attempts.
* **Blind the selector carefully.** Compare complete erasure with a second control in which only the question chooser is blind. Let the independent certifier retain all genuine evidence in the latter. Record the choice before exposing an admission mask. Veto unsafe proposals under the full paid history, end that attempt and score the missed work. No retry through a refusal. Require identical pre-decision inputs on indistinguishable histories. A remembered order can encode a prior answer. Test memory deletion on a fixed route before interpreting a free-order result.
* **Separate a new session from a new law.** Reset each blank and draw the persistent profile anew. A fresh session from the same 25 possibilities tests inference within a known support. To test response uncertainty, withhold curve combinations from training while retaining them in the independent admission envelope. An unobserved class cannot be discarded by a learned confidence score. State separately any paid calibration sessions or oracle labels used in fitting.
* **Reserve genuinely different relations.** All numbers above are development evidence. The eight pad settings have only three occupied shapes. Translation and reversing pad order alone are weak holdouts. For a new catalogue, change which strokes meet at a sample, the depth that clips it and whether a previous mark survives inside the terminal work. Group drawings by the partitions of profiles induced by their candidate readings and the masks of successful finishes. Keep relabelings and siblings together. Report what is new at the level of occupied sites, available partitions and reached beliefs separately. If a surviving earlier mark makes H alone insufficient across histories, restore the [joint profile and stock alternatives](../../docs/DESIGN_SPEC.md#1-state-evidence-and-authority) before optimizing.
