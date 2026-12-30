# 46 · What should the tool learn from a piece it can already finish?

**Two histories give exactly the same probabilities for every experiment on the next body. Yet the tool should expose a north reading after one history and a west reading after the other.** The difference lies in what that answer can tell it about a subsequent piece.

In [Study 44](44_joint_observations.md#pay-for-learning-during-work) moving a counter threshold from twelve products to seven reduced the gap to optimal play from 0.002446 to 0.000361 over 32 products. I reproduced 5.763450 against 5.763811. Here an extra distinction when a counter returns to zero closes the gap entirely. All examples and prices are exploratory.

## What the tool sees

Use the [Study 41 contact](41_product_or_witness.md) on a fresh zero-based 25 × 9 grid, x east and y south. A stroke at level q marks every center and its east and south neighbors to q, north to N(q) and west to W(q). Keep the maximum at each site. A positive stroke costs 6 and reports the resulting depth at its final center. A point, including a zero-level stroke, costs 1. Level q means request q + 1.

Independently for each piece draw a pair of north and west classes from a common population. For either flank the five possible (level 1, level 2) responses in class order are (0,1), (1,1), (1,2), (2,2), (2,3). Keep the pair throughout the piece. Preserve every ceiling for all surviving profiles and declare immediately on certain completion. No hidden profile, survey or permission mask reaches the chooser.

Use two [pads](42_measurement_transfer.md#a-productive-way-to-ask-a-question). At center Z dwell one site east and one south at the pad level. Sweep east at level 1 from two sites west to Z. Allow 3 on their unit crosses. Demand the exact pad level two sites east and two sites south of Z, and exactly 1 south of the sweep's first center. Protect everything else outside the work regions at zero.

1. **Four earlier pieces and piece A.** Complete the deep pad at (5,4), level 2, both dwells first. Its replies are 2, 2, M with M = max(N(2), W(2)). Then complete the shallow pad at (12,4), level 1. Both dwells report 1. Sweeping between the dwells exposes Y = max(1,N(1)) with the south dwell first or max(1,W(1)) with the east dwell first. The first two pieces expose north and the next two west. On A choose the shallow order after M.
2. **Piece B.** Only after A, draw north or west with equal odds. Repeat the deep pad, calling the last reply m. Require exactly 1 at (20,4) and on its named flank. Permit 1 east and south and 2 on the other flank. Stop or pay for a point r on the deep pad. Read (3,3) for N(1) or (2,4) for W(1). On r = 1 dwell at (20,4) at level 1 and declare. Zero falls short and 2 would violate a ceiling.

The six strokes on each of five pieces cost 180 and earn five declarations worth 10 each. B's pad costs another 18. Compare incremental returns on the remaining work, **+3 on a successful purchase, −1 on failure and zero on decline**. These prices alone would give no reason to undertake the required jobs.

I checked all 36 pad order pairs on all 25 grids. Every order leaves the same surface on each body. On B, among 685 segments at levels 1–3 only the stated finish ever completes the piece. It is legal for 15 profiles and finishes 10. Higher levels violate a ceiling. No m alone certifies success. Of 225 sites, (3,3), (4,3), (5,3) for north and only (2,4) for west distinguish every pass within each m. A later point cannot improve on testing exact success first.

## A population with two unknown associations

Draw α and β independently and uniformly from −1, 0, 1 once per campaign. The exact planner knows the nine possible populations. Write u = 1000α and w = 1000β. These are counts per 8,056 by north row and west column. Every pair stays possible.

    5  1       1         1       2
    1  1       1         1       1
    1  1       1    1001+u  1005−u
    1  1  1001+w  2013−u−w  1001+u
    2  1  1005−w    1001+w       6

Write θ for α on north, β on west. The same counts apply to A's M and B's m. The final three columns describe the **actual point** r on B. A's sweep instead pools 0 and 1.

| Deep reply | Total | Shallow sweep Y = 1 | r = 0 | r = 1 | r = 2 |
|---|---:|---:|---:|---:|---:|
| 1 | 8 | 8 | 6 | 2 | 0 |
| 2 | 4,024 | 1,008 + 1,000θ | 2 | 1,006 + 1,000θ | 3,016 − 1,000θ |
| 3 | 4,024 | 1,008 − 1,000θ | 2 | 1,006 − 1,000θ | 3,016 + 1,000θ |

Multiply the r = 1 column by four and subtract the total. Buying on m = 1, 2, 3 respectively contributes (0, 4000θ, −4000θ) / 8056 per incoming B. Replace θ by its posterior mean. Decline on a tie.

## Two histories where the counter says zero

On each axis suppose the earlier deep replies were 2 then 3. Both north exposures gave 1 and both west exposures gave 2. In the twin exchange those two sequences. For either axis the likelihood is proportional to b² − 1000²θ² with b = 1008 for two ones and 3016 for two twos. The posterior mean is zero either way. The whole predictive distribution on 25 bodies agrees because each cell is affine in α and β.

The second moment is different.

    v = E[θ²] = 2(b² − 1000²) / (3b² − 2 × 1000²)

It is 0.030651 after two ones and 0.640305 after two twos. Given M = 2 on A, exposing that axis moves its posterior mean to +1000v/1008 on Y = 1 or −1000v/3016 on Y = 2. Reverse signs on M = 3. If B asks for the other axis the mean stays zero. Average over Y and B's still unknown requirement before choosing the order.

    Expected gain = 4,000,000 v / (8056 × 4024)
                  = 0.003782 after two ones or 0.079008 after two twos.

**Expose west in the first case, north in the twin.** After M = 2 and a west exposure reading 1, buy on B if it requests west and m = 2. A reading of 2 moves that purchase to m = 3. Sweeping first or last on the shallow pad earns no information about either association here. At an extra 0.05 charge to depart from a pooled order only the better switch pays. Knowing B's request early would make it enough to expose that axis.

## A hand rule and its limits

Set s(2) = +1, s(3) = −1, s(1) = 0. Keep one integer z per axis, initially zero. After exposing that axis add 8s(M) on Y = 1 or −s(M) on Y = 2. The two likelihood ratios for θ = +1 versus −1 on M = 2 are 251 and 2016/4016. With at most three observations per axis these increments give the exact sign of the log odds and hence of the posterior mean. On B buy exactly when s(m)z > 0 on the named axis.

On A if M = 1 either axis works. Otherwise choose the axis appearing **first** in this table. Only at z = 0 distinguish the three ways of getting there in two observations.

| Earlier evidence on that axis | Extra expected return over a pooled shallow sweep |
|---|---:|
| z = 0, both deep replies 1 | 0.082260 |
| z = 0, opposing deep replies 2 and 3, both Y = 2 | 0.079008 |
| s(M)z = −1 | 0.054768 |
| s(M)z = −2 | 0.033838 |
| z = 0, opposing deep replies 2 and 3, both Y = 1 | 0.003782 |
| s(M)z = −7 | 0.000557 |
| Anything else | 0 |

For replication let μ and v be the first and second posterior moments on that axis. Subtract |μ| from

    (|1008μ + 1000s(M)v| + |3016μ − 1000s(M)v|) / 4024

and multiply by 2000/8056. I compared this calculation with summing integer history likelihoods over the nine populations and choosing on each possible B reply. There are five possible ordered pairs (M,Y) per earlier job. The hand rule attained the maximum at all 5⁴ × 3 = 1,875 choices. The two informative orders strictly differ on 64.86% of the probability mass.

| Choice on A, averaging whole campaigns | Incremental return |
|---|---:|
| Pool the shallow reading | 0.205487812 |
| Always expose one fixed axis | 0.231199053 |
| Best with only M and both integer counters | 0.247768626 |
| Hand rule or exact posterior | 0.248076919 |

For the third row I grouped histories by retained inputs, summed returns weighted by their probabilities and maximized within each group. Restoring full evidence after that choice gives the same answer. Grouping by M and the entire predictive body distribution also gives that row. The hand rule buys 0.480227 points and earns 0.182076 declarations on B on average. The two matched histories above, counting either order of the opposing deep replies, together occur on just 0.56% of campaigns before A. Report the large conditional effect separately.

## Change the work contract

Even knowing the population would earn at most 4000/8056 on a fixed-order B. Spending 1 for an extra point on A solely to inform B cannot pay.

Let B reorder its pad before seeing the sweep reply. Exposing its named level-2 flank and buying on 1 or 2 earns 2015/8056 even without A's new information. On the first twin with M = 2, optimizing B's order separately after each Y and task now gives 0.251783 after exposing north and 0.297572 after west. Use the same point. The gains by sweep reply in units of 1/8056 are (5, 2010, −2015) for the named flank, (1, −2010 + 4000θ, 2009 − 4000θ) for the opposite flank, the original pooled gains or zero for a constant.

Allow redesign of A's shallow pad and a simpler option dominates. Merge the east dwell into the sweep, going from (10,4) to (13,4). Keep the south dwell. The stock is identical and both endpoints read 1. Saving 6 outweighs even a free perfect answer for a single B worth at most 4 net. I found four fixed two-stroke routes, all with constant replies. Among 144 fixed three-stroke routes, 94 gave constant replies, 30 west, eight north and 12 pooled. I required admissibility and progress on every profile at every stroke and completion on all 25. The order comparison depends on keeping the required operations.

## A test for predictive memory

Randomize A's north or west exposure a with known positive probabilities. Draw B's task j independently after A. Always pay for the designated point on fitting B jobs. Keep failures. Each campaign earns **one** response block (Y,m,r). No training answer comes from an unissued order. The student sees paid history h through A's M, candidate a and hypothetical j. It receives no population, survey, true stock or future reply.

Predict the six signed entries

    g[t,k] = E[1{Y=t, m=k} (4 × 1{r=1} − 1) | h,a,j].

The earned block supplies one sparse training vector. Average the sum of positive entries over j before choosing a. Buy later only for a positive entry at the actual Y,m,j. On this menu g[t,1] = 0 and g[t,2] = −g[t,3]. Two outputs suffice.

**A stronger prediction control.** For M = 2 or 3 compute three observable features U, V and UV from the same block.

    U = s(M) (4024 × 1{Y=1} − 1008) / 1000
    V = s(m) (4 × 1{r=1} − 1) × 8056/8000

Their expected values are the posterior means of θₐ, θⱼ and θₐθⱼ. Conditional independence of the two bodies gives the product identity. At α = β = 0 the features are centered and pairwise orthogonal since U and V are independent there. Mixing populations can destroy that orthogonality. I checked the identities by summing the paid blocks for each of the nine populations and four axis pairs.

For example g[1,2] equals

    4000 (1008 E[V] + 1000s(M) E[UV]) / (8056 × 4024).

For g[2,2] replace 1008 by 3016 and reverse the second sign. On the twins with a = j the entire decision comes from E[UV]. These normalizations use the known population family. Give competitors the same information or report this as a privileged control.

Compare direct cell regression, a raw joint probability table and a recurrent model branching over possible Y. Try a joint embedding predictive architecture (JEPA) learning a three-coordinate encoding of the paid block and predicting it from h,a,j. Center and whiten targets over fitting receipts. Train both branches by squared alignment. Fit a linear readout of the signed entries on target codes. At inference decode only the predicted code. Compare a fixed code and check decoding separately. For a fixed question the joint probabilities are products of affine terms averaged over populations, leaving at most three varying directions. Whitening alone cannot ensure the useful one survives.

The distinction between predicting an expected feature and a distribution follows [Ni et al., 11008, p. 3](https://arxiv.org/pdf/2401.08898v3#page=3). A history encoder can retain the missing moment. Predicting a fixed feature of the next body alone cannot distinguish the twins. [VariBAD, 16007, Fig. 2](https://arxiv.org/pdf/1910.08348v2#page=5) conditions on past interactions. [SPRII, 16002, §2 and Fig. 4](https://arxiv.org/pdf/2609.34604v1#page=7) varies the relation between episodes. Here redraw the population after A as a zero-value control on the twins. [V-JEPA 2-AC, 6004, Eqs. 2–4](https://arxiv.org/pdf/2506.09985v1#page=9) uses a fixed encoder and separate teacher-forced and rollout losses. The proposed block target tests one specific alternative.

Keep whole campaigns together. Reserve combinations of observation partitions and terminal pass sets with equivalent shapes grouped together. Train the component questions in other combinations. Following [Sharma and Bhardwaj, 29001, Algorithm 1](https://arxiv.org/pdf/2612.32411v1#page=4), check the span of the tests first. At a common paid prefix each event indicator over two bodies is an outer product of two single-body indicators. A held contrast in the span of purchased events can be estimated by a linear combination of their frequencies. Outside that span check for indistinguishable populations demanding opposite choices. Compare equal access, training cost and realized returns. These cases justify testing prediction across two pieces. They leave no advantage over the exact rule here.
