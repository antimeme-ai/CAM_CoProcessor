# 43 · What the tool must remember

**Two pieces need exactly the same remaining work. The same six bodies are possible. Even the only useful finish is the same. Yet a point worth measuring on one piece is useless on the other.** An earlier mark covered the evidence.

In a second example every body leaves identical stock under two schedules. The schedules call for different measurements because they exposed different facts. Both effects have small exact solutions. On this contact law 225 bytes can describe the effects of earlier work on every possible body, with one more byte for the surviving set.

These are constructed finite simulations. I replayed the actions on one literal depth grid per body, separately from the compressed representation below.

## A paid history

Use [Study 41](41_product_or_witness.md) on the [25 × 9 grid](../../docs/DESIGN_SPEC.md#2-hidden-body-experiment). Start at zero, with x east, y south and positive depth into the stock. Give equal weight to all 25 pairs of north and west classes. Each axis has the following response r. Keep the same pair throughout the job.

| Class | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|
| r(1) | 0 | 1 | 1 | 2 | 2 |
| r(2) | 1 | 1 | 2 | 2 | 3 |

Set r(0) = 0 and r(q) = r(2) + q − 2 above 2. Level q means request q + 1. Each center marks itself, east and south at q, north at N(q), west at W(q). Keep the maximum everywhere. The only contact reading is the **resulting** depth at the last center. A separate point reads any one site. Every move must stay within all ceilings on every surviving body. Declare immediately when all survivors meet all demands. Stop for free otherwise. A physical pass on the actual body alone earns nothing.

Use the [Study 42 pad](42_measurement_transfer.md) at Z with levels (a,b). Dwell east of Z at a and south of Z at b, omitting zero levels. Sweep east at 1 from two sites west of Z to Z. Permit 3 on their unit crosses. Demand exactly a two sites east and b two sites south where the respective dwells exist, and exactly 1 just south of the sweep's first center. These exact depths override the ceilings. Each operation reduces unmet demand. Put the dwells first unless specified.

### Same answers, different work

Require at least 2 at P = (10,3), C = (12,5), X = (11,5) and Y = (12,4). Permit 3 on the unit crosses of these three paths, with ceilings 2 at C and (11,4).

* **V** goes from P to (10,5) at level 2. It fills X.
* **H** goes from P to (12,3) at level 2. It fills Y.
* **Finish** dwells at C at level 2.

Add pads (1,0) at (4,4) and (0,1) at (19,4). Protect everything else at zero. Assign V or H independently of the body, then complete both pads in that order. Both histories return

    2, 1, w, 1, n       w = max(1,W(1))       n = max(1,N(1)).

After V the missing sites are C and Y. After H they are C and X. Each still needs two units. Give the selector one more positive contact and one optional point before or after it. I tried all 685 increasing axis-aligned segments of lengths 0 through 4 at each level 1 through 3. Higher levels violate a center ceiling. Only Finish could legally complete even one body. It is legal for all 25, always reports 2 and physically completes 15 per route.

On the same body with w = 2 and n = 1, **finish directly after H and measure (10,2) after V**. H needs W(2) ≥ 2, guaranteed by w. V needs N(2) ≥ 2. The low n leaves north classes 1–3. Only class 3 suffices. V has already written N(2) at (10,2). Proceed on 2. Exchanging the cues exchanges the decisions, using (9,3) for W(2). On two low readings the route determines which axis to inspect.

### Charge the selector for forgetting

Across both routes and 25 bodies count declarations D, extra positive contacts A and point readings R. Value the remaining work at 10D − 6A − R. The 250 assigned positives have already been paid. These arbitrary prices compare continuations. They give no reason to begin an optional job.

Forget features **only at the selector**. The certifier retains the entire issued history and its legitimate receipts. Expose no stock, permission mask, individual pass or survey. A selector must make one choice for each identical retained input, including any subsequently purchased answer. In the last column restore the forgotten history immediately after its first choice.

| Retained | D | A | R | Value | Value with restoration |
|---|---:|---:|---:|---:|---:|
| Route, w, n | 30 | 30 | 30 | 90 | 90 |
| Route, n | 30 | 30 | 40 | 80 | 80 |
| Route | 30 | 30 | 50 | 70 | 70 |
| w, n | 20 | 20 | 24 | 56 | 72 |
| n | 16 | 20 | 6 | 34 | 58 |
| Nothing | 0 | 0 | 0 | 0 | 50 |

For each group compare stop, Finish and all 225 first points. After a point split by the visible result. In a child of size b, count d members whose full evidence would certify them on Finish. Issue it when 10d > 6b. For Finish first, pay on the entire group and remove immediate declarations. On the remaining group compare stopping with each of 225 post-contact points, charging everyone still there. Calculate certification separately within each full history and new reply. With restoration, subdivide by full history before the second choice. No other positive action can finish, even after a point.

In the table physical passes equaled D. The distinction matters. With n alone, Finish on high n gives 16 physical passes in 20 attempts. Fourteen are immediately certifiable. A point on the six still running certifies two more. Without any point the full selector earns 80 with 20 declarations. On a low relevant cue the chance of success is 1/3, so buying the pre-read beats stopping exactly when its price is below (10 − 6)/3. A blind first reading can buy access to old history in the restoration control.

## Give the tool the route

Collect w first. Choose H on 2 and V otherwise. Collect n. Inspect only on two lows. This earns **19 declarations, 19 finishes and nine points** on 25 bodies. Either fixed route earns 15, 15 and 15. Both pay 125 earlier contacts. The remaining values are 67 and 45. Sixteen bodies have at least one high cue. Of the nine with both low, V rescues the three in north class 3. Sweeping the first pad before its dwell erases w.

**Can another path beat 19?** Keep the four pad operations. Allow any two additional positives and a single point. Even granting both pad cues before choosing the central work, 19 is the declaration ceiling.

1. Among 2,055 positive candidates only Finish ever legally supplies C. Marks commute and never decrease. Starting from the completed pads, try every partner with Finish and check every ceiling and demand per body. There are 22 partners with any success. Their six distinct passing sets have sizes 4, 6, 6, 9, 15 and 15. Each lies within V's or H's passing set. Their union has size 21.
2. On two lows only 12 partners can succeed. Each covers at most three of nine, all in north class 3 or all in west class 3. Its paid endpoint is constant across the nine in either order with Finish. Thus once a partner is chosen without a point, at most three can pass, whatever is read later.
3. Before choosing the partner, each nonconstant site on the two-low group reads N(1) or W(1), plus N(2) at Y and W(2) at X if Finish has happened. I compared all 225 sites across those nine grids for every subset of the four pad operations, with and without Finish. A level-1 response cannot separate classes 2 and 3. A level-2 reading isolates just one successful row or column of three. No other child fits any partner's passing set. The upper bound is 16 + 3.

Two changes break the intended test.

* Raise just (11,4) to 3. On two lows, N(3) and W(3) lie in [2,3]. A level-3 line from (10,4) to (11,4) supplies P, X and Y safely. Finish completes all nine without a point.
* Allow redesign of the pad operations. A single level-1 sweep from (2,4) to (5,4) leaves exactly the first pad's stock. Keep the second pad, take V, H and Finish. **Six positives, no sensing decision, all 25 declarations.** Six is necessary in the worst case. No legal contact can meet demands in separate regions or both demands on the second pad, by the same segment scan. The pads therefore need at least three. Four bodies need three central contacts even if identified. This blind policy uses 150 positives versus 144 and nine points for active routing. Valuing the entire job at the stated prices gives −650 versus −683. A free operation list changes the question.

## Two stronger collisions

### Same uncertainty and same remaining demand

Keep V, Finish and the two pads. Remove H's extra permitted sites. Add a dwell at (14,3) at 2 and two possible sweeps on row 2 at 1, from x = 11 to 13 or 13 to 15. Permit 3 on the added crosses for both schedules. Require at least 1 at (13,2) and 2 at (15,3). Execute one sweep, V, the added dwell and both pads. The replies are (1,2,2,1,w,1,n).

At w = 2 and n = 1 both schedules leave the same six bodies, north 1–3 crossed with west 4–5. Both need two units each at C and Y. Only Finish can complete any. The sweep writes W(1) = 2 over one exposed copy of N(2). The other remains readable.

| Sweep | Covered | Only useful pre-read | Certified on a 2 |
|---|---|---|---:|
| 11 to 13 | (10,2) | (14,2) | 2 of 6 |
| 13 to 15 | (14,2) | (10,2) | 2 of 6 |

I tested every point before and after Finish. Y works afterward on either route, at the price of first paying for six finishes. Each correct pre-read earns 2 in total value across six starts. With the sweep forgotten and both schedules equally represented, **stop is optimal**, even with restoration. A fixed pre-read can rescue only two in twelve, worth at most 8 against 12 readings. Remembering the distribution of bodies and unmet work loses where the evidence is.

### Same stock and same marginal class sets

Instead put pads (2,1), (1,2), (2,2) at (4,4), (10,4), (16,4). At (21,4) use the shallow cross of Study 42, demanding exactly 1 at its center, permitting 1 east and south and requiring [1,2] north and west. Protect the rest. Pick one of the first two pads. Do its level-2 dwell, level-1 dwell and sweep. On the other do sweep then dwells in descending level. Do both dwells then sweep on the last pad.

Both orders can report (2,1,2,1,2,1,2,2,2). The stock matches between orders on every fixed body. For the (2,1) pad first, the evidence gives max(W(2),N(1)) = max(W(2),N(2)) = 2. Exchange axes for the other order. Both supports have ten members and allow classes 1–4 on each axis. Their north row lengths are (2,2,2,4,0) and (1,1,4,4,0), each nonempty row ending at west 4.

Only a level-1 dwell at (21,4) can finish. Seven of ten physically pass in each order. Only four can be certified with one point. In the first order read N(1). A 1 leaves north 2–3 crossed with west 3–4. In the other read W(1). The ten useful pre-read sites in the first case are on row 3 at x = 2–4, 8–11 and 14–16. In the other the three are on row 4 at x = 1, 7 and 13. Testing the four individual flank questions in Study 42 also leaves just the indicated question in each case.

This defeats keeping only the possible classes on each axis. Exact marginal probabilities preserve more information.

## An exact comparator

At each site store three maxima of issued levels, initially zero. Use k for nominal marks, u for marks reaching it through north response and v through west response. Monotonicity gives the depth under every hypothetical body exactly.

    z = max(k, N(u), W(v))

Include the new stroke before reading its endpoint. Retain the surviving set S, intersecting it after each observation with the bodies predicting that reply. I checked this reconstruction against all 25 literal surfaces after each operation on both route and covered-site examples. The field reconstructs all hypothetical surfaces. S records what was learned while producing them. Add the drawing, remaining operation constraints, resources and known profile weights. Check ceilings on every survivor and sum values over reply branches using the weights. This suffices by induction over the remaining choices. A frequency estimate cannot erase a safety hypothesis.

I enumerated every triple, deduplicated its ordered vector of 25 depths and then the partition into equal readings. Starting at the full set, intersect each current support with every reply class. Keep all distinct nonempty results including previous supports. The fifth round added none.

| Levels | Triples | Depth vectors | Partitions including constant | Supports through 0, 1, 2, 3, 4 informative readings |
|---|---:|---:|---:|---|
| 0–2 | 27 | 17 | 15 | 1, 29, 127, 185, 189 |
| 0–3 | 64 | 26 | 17 | 1, 33, 141, 201, 203 |
| 0–15 | 4,096 | 134 | 17 | 1, 33, 141, 201, 203 |

Level 1 gives eight vectors. Each larger level adds nine. With largest flank level j, the other flank matters only at j or j − 1. Below nominal clipping this gives five patterns, either dominant axis alone, either axis one level ahead, or equal levels. A nominal floor j leaves three patterns, either axis alone or their maximum. Add the constant j. Each nonconstant new vector reaches j + 1. From j = 3 onward the patterns simply translate in depth.

**The support counts are attainable.** On a permissive drawing with ceilings 16 keep one remote unmet demand at (22,6). For each of up to four readings use a fresh center (3,3), (8,3), (13,3) or (18,3). Dwell there at k, east at v and south at u, skipping zeros. The three setup endpoints are independent of the body. Probe the center. This realizes any desired triple in at most three setup contacts. I replayed one such construction per support and recovered them all. Particular drawings and budgets can exclude most of them.

Each exact reply bounds both axes above and, when it exceeds k, requires equality on at least one axis. Within the resulting upper bounds the remaining constraints are increasing in both classes. Each nonempty row is a suffix ending at the same largest west class. The last occupied north row contains every possible west class. This proves a useful qualification to the second collision. With a known strictly positive prior and exact posterior marginals, divide the prior mass of that last row over possible west classes by its posterior row probability. This recovers total surviving prior mass. Multiply each posterior row probability by that total. The prior suffix sums identify the unique row of that mass. Rounded probabilities or weights with zeros need separate care.

A byte can index each site's depth vector. Future marks combine by componentwise maximum, so two equal vectors stay interchangeable. A byte also indexes S. The 226 bytes exclude shared tables, bands, weights and task bookkeeping. Counts depend on this stationary law, exact readings, fixed registration and the specified high-level extension. A learned controller here should face this explicit comparator and the simple route rule. Matching either on these examples shows no need to have learned a new contact law.
