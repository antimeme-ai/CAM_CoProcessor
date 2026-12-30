# 41 · Which measurement should the work earn?

**Start with three productive contacts. Two of their readings tell the tool whether to inspect the north flank, the west flank or neither.** On the ten-site drawing below, that policy earns 15 declarations across 25 hidden profiles. Picking the inspection site in advance but choosing its timing freely earns at most 12. A second drawing makes advance inspection preferable. Both results depend on the sensor and what it costs.

These are constructed finite examples. They test an adaptive choice inside the tool. A few comparisons and a two-bit rule solve the main case. A learner claiming a benefit needs a harder transfer test.

## What the tool is allowed to know

Keep the [25 × 9 grid and segment catalogue](../../docs/DESIGN_SPEC.md#2-hidden-body-experiment) with x increasing east and y increasing south. Depth is an integer from 0 to 16, increasing into the material. Change the contact law. For a request d from 1 to 16 put q = d − 1. At every center of the straight path mark the center, east and south neighbors to q, the north neighbor to N(q) and the west neighbor to W(q). Take the maximum of all marks and the previous depth at each site. A zero mark changes nothing. All examples below specify the **mark level q**.

Each unknown flank r has r(0) = 0, lies within one unit of q for positive q, and increases by 0 or 1 between successive **positive** levels. Here are all possible prefixes. Cross the two flanks independently and give each of the 25 pairs equal weight. For numerical extensions use r(q) = r(2) + q − 2 above 2.

| Class | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|
| r(1) | 0 | 1 | 1 | 2 | 2 |
| r(2) | 1 | 1 | 2 | 2 | 3 |

One paid contact reports only its final center's resulting depth. One paid point probe reports only its chosen site. The tool can interrupt the product to use a separate blank called a coupon, then resume on the **same stock with the same profile and frame**. A coupon has two actions, permits 16 everywhere and earns no declaration. Two distant demands of one at (2,2) and (22,6) keep its first stroke from ending the episode early. One fresh dwell at (4,4) and one flank probe suffice for the ordinary point sensor.

Start each surface at zero. Track each still-possible profile with its own surface. Admit a move only if it preserves every upper bound for **all** survivors. A hidden refusal, survey, volume or completion on the actual profile cannot inform the choice. Group by paid replies to the issued requests. Declare and finish as soon as every survivor meets every lower bound. Stop otherwise for zero credit if no further work is chosen. Report totals D for declared pieces, I for paid actions including failures, Q for coupons and S for summed coupon depths. S measures sacrificial material in this lattice. None of these prices measures elapsed time.

## First check the easier decision

At C = (12,4), permit 2 on the five-site cross and zero elsewhere. Require at least 1 at C and its north neighbor. Allow three product actions and one coupon. Any positive mark away from C would violate a bound at its center, east or south. Repeated centered contacts leave only the largest commanded level. The endpoint reveals no flank.

1. Mark C at 1 and probe north. A positive result finishes 20 cases.
2. A zero establishes N(2) = 1. Buy W(2) on a coupon. Mark C at 2 only if W(2) ≤ 2. Four more finish. The remaining profile cannot finish even with its identity known.

| Control | D | I | Q | S |
|---|---:|---:|---:|---:|
| No coupon | 20 | 50 | 0 | 0 |
| Best single coupon before the product | 24 | 104 | 25 | 240 |
| Delayed W(2) | 24 | 64 | 5 | 44 |
| Four product actions, no coupon | 23 | 58 | 0 | 0 |
| Four product actions, one coupon | 24 | 63 | 2 | 19 |

Both three-action policies earning 24 remove 153 product depth units including the unfinished piece. With only north classes 1 and 5 crossed with west classes 4 and 5, the first three rows become 2/8, 3/17 and 3/13 for D/I. Without a north observation one centered mark at 1 leaves 20 physical passes and **no declarations** on the 25.

The three-action frontier in (D,I) is (0,0), (20,50) and (21,61) through (24,64) in unit steps. For D − λI with nonnegative λ, policy changes occur at 2/7 and 2/5. A fee b per coupon makes the incremental purchase over 20/50 worthwhile when 4 > 14λ + 5b. This case only tests **when** to buy the same W measurement. It needs one bit at each decision. W(1) and W(2) on the five unresolved cases have identical unordered group sizes 1, 2, 2. W(1) leaves classes 4 and 5 together and can certify just three additional pieces. No number of product probes can separate those two before the disputed contact.

## Give the next cut two jobs

Call the west neighbor of C site X and the north neighbor Y. Permit 2 on the union of their three crosses, except for two sites marked * which require exactly 1. Require exactly 2 at C. Dots are protected at zero. Other letters and circles have no lower demand. Allow **four product actions and one optional coupon**.

```text
         x   10  11  12  13
       y 2    .   .   o   .
         3    .   o   Y   *
         4    o   X   C   o
         5    .   *   o   .
```

Mark C, then X, then Y, each at 1. These contacts reduce the deficit on **every** profile, one unit apiece. The last two readings are max(1,W(1)) and max(1,N(1)). Earlier material survives at the endpoint. Neither reading needs a separate product probe. The remaining demand requires C at 2. The two exact wing sites exclude level 2 through X or Y. Other possible centers that could reach C would extend outside the allowed region.

| Replies at X, Y | Profiles | Query on coupon | Safe finishes |
|---|---:|---|---:|
| 1, 1 | 9 | None | 9 |
| 2, 1 | 6 | W(2) | 3 |
| 1, 2 | 6 | N(2) | 3 |
| 2, 2 | 4 | Stop | 0 |

The missing sixteenth legal finish is the class pair (4,4). Before the disputed contact, product readings cannot separate 4 from 5 on either flank. A point on one coupon can decide only one of those two unknowns. Holding the uninspected flank fixed at class 5 gives the same transcript and would exceed its ceiling. Likewise a policy preselecting one flank can rescue at most four classes there times three on the other. The 15-piece policy costs 75 initial product actions, 24 coupon actions and 15 final contacts.

| Best declaration count, then fewest actions | D | I | Q | S |
|---|---:|---:|---:|---:|
| No coupon | 9 | 74 | 0 | 0 |
| One prior coupon | 12 | 102 | 25 | 240 |
| One fixed flank, optional timing | 12 | 89 | 6 | 59 |
| One adaptive coupon | 15 | 114 | 12 | 118 |
| Up to two prior coupons | 16 | 138 | 45 | 426 |
| Up to two adaptive coupons | 16 | 122 | 18 | 183 |

For the fixed-flank rival, read the other side through productive work first. Stop early if that side reports 2. With two coupons, check a risky X immediately after its reading and skip Y on five failures. Check a risky Y when reached. At λ = 0.05 and b = 0.10, maximizing D − λI − bQ over all policies allowing two coupons gives **8.1**, attained by the 15-piece policy. The extra completion at 16/122 costs eight actions and six coupons more. Charge for the resource that actually constrains the decision.

## What geometry changes

Give the ten-site figure three product tickets. Raise just Y's ceiling to 3. Sweep Y→C at 1, then dwell at X at 1. Both exact wings are filled. Reading 1 on X permits C at 2 immediately. On 2 buy W(2) first. This gives **20 declarations for 90 actions** including ten coupons. With the opposite opening sweep X→C the first reply is still 1. The next productive dwell can read Y but the needed W information was at X. Even with optimal continuation, completing 20 now costs 115 actions and 25 coupons. Raising X's ceiling instead reverses the preferred opening.

For a change in **occupied shape**, move C to (12,6). Extend X west into a row of k centers starting next to C. Add their crosses to the allowed region with ceiling 2 and require exactly 1 immediately south of each. Keep the northern wing. Use three product tickets and at most one coupon. Results below maximize D first.

| k | Raise Y to 3, D/I | Raise X to 3, D/I | Same two cases without a coupon |
|---|---:|---:|---:|
| 4 | 20/90 | 20/90 | 15/65 and 15/65 |
| 5 | 20/90 | 20/110 | 15/65 and 0/0 |
| 6 | 0/0 | 0/0 | 0/0 and 0/0 |

Five western centers fit in one length-four sweep **ending at X**. They cannot fit in one ending at C. When Y is released, Y→C followed by the western sweep still reads X. When X is released, the reverse strategy needs length five. It is cheaper to check N(2) before the product, then spend three product tickets only on the 20 eligible profiles. Six western centers need two strokes just to fill the southern sites. A northern stroke and C at 2 would require two more. All zeros here mean voluntary stop under the specified budget.

## How I checked the optima

I enumerated 685 increasing segments, 16 requests and 225 possible coupon sites. Across the 25 profiles the first coupon endpoint always read q. Of 2,466,000 segment, request and point triples, 60,150 gave a nonconstant reply. Every such partition was a coarsening of one of N(1), W(1), N(2), W(2) under the specified extensions. A straight axial line cannot place both a north and a west translate on one site. A second cut reads the old endpoint floored by its own known level. It cannot reveal more than a direct point probe. A first probe of a blank is constant. These facts permit replacement of the coupon library by four paid two-action queries. Delaying its uninformative preparation until needed costs no more under persistence and zero switching cost.

For the product, compute each candidate's full marks separately on each profile. Remove a candidate if even one live profile violates a ceiling. On the ten-site drawing only nine positive-level actions fit any profile at all. Five fit every profile, one fits 16, and three fit only one. Retain all point queries. A level-zero stroke duplicates a point query. Ignore actions that change neither stock nor knowledge. At each joint state of profile–stock pairs and remaining tickets, split by observed value, solve each child and sum outcomes. Add one action per live profile for a product move or two plus one coupon per profile for a witness. Count indistinguishable histories once with their full surviving mass. Return all surviving declarations immediately on certain completion. Include voluntary stop. For a fixed D retain least I, breaking ties by Q then S. For the priced comparison optimize the stated utility directly. I also recovered 15/114 with all product probes and all contacts lacking guaranteed immediate progress excluded.

## Three ways to break a claimed advantage

**Change the instrument.** Suppose a single paid inspection after a coupon dwell at 2 reports whether *both* flanks are at most 2. Buying it before the product yields 16/98 on the ten sites, spending 25 coupons and 240 material units. It is one bit spanning two sites. A scalar with a different spatial support can have different value.

As a second instrument, pay one action after marking a fresh coupon for an exact reading of its total removed depth. For a horizontal length-one sweep at 2, write n = N(2), w = W(2). Summing distinct sites gives

```text
horizontal     8 + 2n + w + max(2,w)
vertical       8 + 2w + n + max(2,n)
```

In the horizontal case the western center also receives its neighbor's west mark. If n is known to be 2 or 3, the horizontal total is at most 16 exactly when both flanks fit. Without that earlier evidence (n,w) = (1,3) and (2,2) both give 16 and require opposite decisions.

Sweep X→C and dwell at Y at 1. If Y replies 2, inspect a horizontal coupon. Otherwise read X on the product, inspecting a vertical coupon only for X = 2. Complete with C at 2 when allowed. This earns **16/113** using 16 coupons and 268 sacrificial units. Across the same catalogue with only this coupon sensor, the best fixed sweep orientation earns 15, a fixed dwell earns 14. For length k the horizontal total at level q is (k+3)q + (k+1)N(q) + W(q) + k max(q,W(q)). Enumerating these sums and their transposes gives six distinct informative partitions. This is an invented aggregate reading. No force or current trace is assumed to measure it.

**Change the error bound.** Return a real number within a closed distance ε of the integer depth, without a probability model. For ε below 0.5 nearest-integer decoding suffices. At 0.5 the ten-site guarantee with four product actions and one ordinary coupon falls to **two**. For an upper bound consider this allowed adversary before the level-two product contact. On product site depths 0, 1, 2 return 0.5, 1.5, 1.5. Use the same rule for a coupon at 1. At positive coupon levels q ≥ 2 return q − 0.5 for depth q − 1 and q + 0.5 for q or q + 1. A clipped second reading can be made constant if its floor obscures the lower group. Repeating the search with these partitions gives two declarations, zero if every product contact must reduce the deficit and no product probes are allowed. Every successful plan needs both wings and C at 2, leaving at most one separate product probe. The productive first replies can all coincide.

For a matching guarantee, dwell at X at 1 and probe immediately north of X. A reading ≤ 0.5 proves N(1) ≤ 1 and hence N(2) ≤ 2. Ask W(2) on the coupon. A reading ≤ 1.5 permits finishing with Y at 1 and C at 2. Even under worst errors this certifies north class 1 crossed with west classes 1 and 2. This tests robust decisions and does not estimate an instrument's real uncertainty.

**Change the prior or let the evidence expire.** Equal mass over five prefixes differs sharply from equal mass over complete curves. The offset q − r(q) starts at −1, 0 or 1 and can stay or rise by one up to 1. Over levels 1–15 the five prefixes have 1, 1, 14, 14 and 92 extensions respectively. Under uniform independent complete curves only 900 of 14,884 profiles permit C at 2. A controller with any prospect of success must spend two actions on every profile because no first observation distinguishes them. At 0.05 per action the cost already exceeds 900. Stop wins. Even r(3) = 3 is compatible with both (2,2) and (2,3) when the extension rule is withheld.

After an unobserved change retain the actual old stock alternatives. W class 4 at the coupon and class 5 back on the product changes a legal west depth 2 into a violation at 3. The final center reports 2 either way. An endpoint consistency alarm would be too late even if it fired. With uncertain registration, a probe one site east of the intended west flank can read the center instead. Vary registration, access and profile persistence separately.

## What would justify another model?

[Liang et al. 16010, §V.A and Figs. 4–5](https://arxiv.org/abs/2006.01952v2) give a comparison where the downstream task changes which cup is worth weighing. Here a specific **paid consequence of useful work** can change the best question within the very same drawing. Keep [Study 36](36_calibration.md)'s anonymous paid sessions, separate continuity from body identity and supply the same response bounds to every method. A session restricted to repeated fresh center measurements cannot identify these spatial responses. A controller given the envelope can nevertheless solve the two examples without learning the full curves.

Compare the two-bit policy, a paid lookup, an exhaustive planner, a predictor of the next mark and a direct policy. Withhold whole sessions and whole families of occupied shapes, including changes in which productive paths fit together. A translated copy tests coordinate handling. A cap change tests admission. Changing the number of centers that must fit in a sweep tests planning. The examples printed here are development checks. Choose new comparison families before training. Count declarations, individual undeclared passes, actions, detours, removed material, missed feasible work and every false admission. Preserve the joint body–stock state for permission checks. Swapping the two informative product readings in the decision policy must leave the true safety check intact. If an algorithm beats exact search with the same observations and budgets, check its information access first.

Test whether X is remembered. The histories (1,1,1) and (1,2,1) on C, X, Y have the same last reading. The second requires a W coupon to rescue the safe cases. A model shown the admissibility of C at 2 can infer the missing bit for free in this pair. Keep the hard check. Compare policies before exposing its mask, and disclose any availability signal the decision stage actually receives.

The sensor comparisons suggest measuring a local profile separately from an aggregate. [Flack 10005, Fig. 16 and Table 1](https://eprintspublications.npl.co.uk/2044/1/mgpg41.pdf) explains how three points can define a circle while leaving form error unobserved. [Shen et al. 10006, §§4–5](https://doi.org/10.1088/2631-7990/acc76e) treat access, probe compensation and uncertainty as separate parts of inspection. [Attanasio 17001, Table 4](https://doi.org/10.3390/mi8070221) reports channel widths of 805.5–807.2 µm for a measured tool diameter of 802.2 µm. [Alhadeff et al. 17004, conclusion iii](https://doi.org/10.1177/0954405420969347) identify difficulty recovering the earlier tool state after removal for measurement. These observations motivate testing spatial support and the interruption cost independently. None validates the integer flank law, its orientation, exact endpoint sensing or a damage-free return. The [measured replay in Study 17](17_contact.md) has no paired intervention that settles those assumptions.
