# How much of the next goal changes a decision?

In the [two-piece experiment](../../docs/EXPERIENCE.md#3--earn-memory-through-work), **seven possible messages about B suffice to choose an A plan that maximizes total declarations across both jobs**. Six messages cannot do this if the encoder sees B alone. If B can be revealed before the second action, six messages suffice for the opening and five cannot. An encoder allowed to see A as well can do better still.

These are results of a retrospective analysis of the entire finite catalogue. The rule below uses geometry at inference and values from fitting goals only. Its design benefited from seeing the comparison. The [first measurement](../../docs/results/experience.md) remains unchanged.

## The useful part of a price

The tool optimizes declarations D, passing surveys P, remaining work W, interactions I and optional removal O in the signed order (D, P, −W, −I, −O). Sum over the eight bodies once each. Body i from 1 to 8 contributes bit 2^(i−1) to a support mask. A legal A plan t ends in a partition π(t) of body IDs by complete observed histories. On B let G(B,M) be the fresh two-action score summed over surviving set M. Define

    K(B)   = Σ_i G(B,{i})
    L(B,M) = Σ_{i in M} G(B,{i}) − G(B,M)
    pair   = score(A,t) + K(B) − Σ_{M in π(t)} L(B,M).

A singleton has zero uncertainty cost. K cancels for every comparison on A. The loss is nonnegative in lexicographic order. Individual coordinates can be negative, for example when uncertainty leads to fewer paid actions. Keep the signs and count each leaf once. This identity assumes exact carry into a fresh blank and the same stationary body. Deliberate widening needs [actual member traces](../../docs/EXPERIENCE_RUN.md#two-goals-with-two-actions-each).

The [frontier](../../src/search/cross.rs) already merges terminal choices giving the same partition within a reading. For this calculation merge complete A trees with the same partition too. Only the best current score and canonical requests per partition matter. For declarations alone the resulting A vector R has entries equal to the greatest D at each partition, with impossible entries excluded. The B vector H contains the sum of L's declaration component at each partition. Maximize R − H, then add back the known-body total for reporting.

### What two actions can distinguish

Starting cold, the [goal generator](../../src/fixtures.rs) and [body law](../../src/geometry.rs) yield only 43 complete partitions across the catalogue. There are 43 on a span-2 primary patch with upper limit at least 4, otherwise 35. The possible terminal sets are the eight singletons and the following 13 masks.

    6  12  17  34  68  96  102  136  192  196  204  238  255

These sets include unchosen alternatives. Only 18 occur as final masks of the selected A trees. The [widened B supports](../../docs/EXPERIENCE_RUN.md#two-goals-with-two-actions-each) add 15, 240 and 255 to those 18, a different collection of 21.

Mask 196 illustrates why the old surface still matters. On 916 dwell at (12,4) at 4. Reading 2 leaves 204. Dwell at (14,4) at 3. Both wide bodies still read the old 2 there. The narrow bodies read fresh values 2 and 1, giving sets 196 and 8.

Masks 6 and 96 occur together. To keep bodies 2 and 3 together while separating them from their wide counterparts requires a positive shared first response of 1 or 2, at request 2 or 3. A zero first mark cannot expose radius on the next fresh contact. A ring probe splits the group by radius. On a second cut the one-loss strong endpoint is the maximum of its old depth and request minus one. Its two radii can differ only on the old ring with the request at most the old mark. Then both wide endpoints retain that mark, while both narrow endpoints agree at request 1 or 2. Thus either split gives both masks.

Only their summed price matters. The remaining 12 price directions per score coordinate are independent for arbitrary prices. Partitions with a single nonsingleton isolate 17, 34, 68, 102, 136, 192, 196, 204, 238 and 255. Subtract the 192 partition from the one with 12 and 192 to obtain 12. A partition with 6 and 96 gives the last direction. In the actual data the declaration losses at 17 and 34 also agree, leaving **11** directions. Elimination modulo 1009 gives 11 pivots for the matrix of H rows in each fold, meeting that upper bound.

| Quantity | Fitting goals | Comparison goals |
| --- | ---: | ---: |
| Goals | 900 | 720 |
| Distinct D vectors on the 21 sets | 42 | 42 |
| Distinct D loss vectors on the 13 sets | 34 | 34 |
| Distinct H vectors on the 43 partitions | 33 | 33 |
| Distinct R vectors on those partitions | 72 | 63 |

Every comparison R and H occurs in fitting. In particular a split by shape family left **no new combination of these two input vectors** in the full Cartesian comparison. This result is specific to the declaration objective. The detailed requests, surfaces and costs still vary.

## How early does B have to be known?

| Information on A | Maximum accepted pieces | Shortfall |
| --- | ---: | ---: |
| Hide B through both actions, optimize for the comparison mix | 3,150,722 | 7,220 |
| Reveal B after the common opening, before deciding whether and how to continue | 3,153,864 | 4,078 |
| Reveal B before choosing the opening | 3,157,942 | 0 |

For the middle row fix the first request, maximize over all contingent seconds separately for each B, sum over B, then maximize over openings for that A. Even using the measured Best blind opening and changing only the continuation attains this bound. Its residual losses occur on 3,002 ordered pairs. This is a calculation with fresh decisions, separate from the nine measured policies.

For each A, consider the smallest menu from which an informed selector could always choose an optimum. For a full plan, take each partition's set of B columns maximizing R − H and cover all columns with the fewest sets. For just the first action retain all openings separately and allow the best continuations once B is known. Enumerating sets of one, then two, then three options gives the following exact counts.

| Choices required | Complete A plans | Openings only |
| ---: | ---: | ---: |
| One | 644 | 667 |
| Two | 29 | 53 |
| Three | 47 | 0 |

For 504 A goals no cold declaration is possible. Spending both slots on the witness and ring identifies all eight bodies and suffices for D. In all, 570 A goals can use some fully identifying plan for every B. Of the 150 remaining goals only 76 need to change plan to protect D. A different optimum under later tie criteria can change the opening far more often.

## A seven-message encoder

Read the required depth T, uniform allowance e above T on the work patches, and secondary patch type b from B. The [fixture definitions](../../src/fixtures.rs) use 0 absent, 1 center at T, 2 right tip at T, 3 center at one unit and 4 a tight cross. Classify the primary patch by single-stroke coverage. A stroke fits if its footprint stays in the permitted patch and covers every required site. Ignore gain at this stage.

| Class | Geometric test | Fitting families | Comparison families |
| --- | --- | --- | --- |
| Common | One stroke fits at both radii | 1, 3 | 7 |
| Separate | Each radius has a fitting stroke, with no common one | 2, 4 | 6, 8 |
| Multiple | Only the wide radius has a fitting stroke | 5 | 9 |

The narrow sweep across opposing tips goes from x = 11 through 13 + span on row 4. The wide sweep goes from 12 through 12 + span. On family 8 a narrow sweep from 11 through 13 covers both diagonals. A wide dwell at 12 suffices. For Multiple, the narrow body needs two strokes even on the primary alone. The tests can be computed directly over the 685 segment footprints with no depth search or observations of B.

Apply the first matching rule.

1. Common with b = 1 gives code 5.
2. Common or Separate with b = 1 or 2 gives code 6 for T ≥ 12, code 1 for T = 3 and e = 1, code 4 for odd T with e = 0, and code 0 otherwise.
3. Separate with b = 3 gives code 1 below 12 and code 6 otherwise.
4. Separate with b = 0 gives code 3 at T = 12 and code 6 at T = 14.
5. Everything else gives code 2.

These thresholds reflect the finite response law. A weak fresh cut reaches at most 10. Two successive requests at 16 on the same footprint reach 14 or 13 depending on loss. At tight odd targets a shared fresh request cannot hit the same target with both weak responses. At 3 with one extra allowed unit, request 5 gives 4 and 3 for the strong one-loss and weak zero-loss pair.

For each code use the **mean continuation price over its fitting goals**. This changes only the conditioning of [Average future](../../docs/EXPERIENCE.md#3--earn-memory-through-work). At inference classify B once, use the stored row to choose on A, then solve the actual B with the paid final support. For D the following integer table suffices. Multiply A's declarations by the fitting count n and subtract the listed sums for the leaves. Use column 17 twice if both 17 and 34 occur. Charge the combined column once for the 6 and 96 pair. The comparison count is descriptive.

| Code | n | Comparison | 6+96 | 12 | 17 or 34 | 68 | 102 | 136 | 192 | 196 | 204 | 238 | 255 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 96 | 80 | 192 | 0 | 192 | 192 | 384 | 192 | 0 | 240 | 384 | 576 | 768 |
| 1 | 60 | 58 | 0 | 0 | 120 | 120 | 240 | 120 | 0 | 120 | 240 | 360 | 480 |
| 2 | 524 | 416 | 154 | 30 | 344 | 248 | 658 | 244 | 12 | 276 | 510 | 982 | 1,386 |
| 3 | 8 | 8 | 0 | 0 | 8 | 16 | 24 | 16 | 0 | 16 | 32 | 40 | 52 |
| 4 | 36 | 30 | 72 | 36 | 72 | 72 | 144 | 72 | 36 | 108 | 144 | 216 | 288 |
| 5 | 72 | 36 | 88 | 12 | 0 | 0 | 88 | 0 | 12 | 12 | 24 | 184 | 264 |
| 6 | 104 | 92 | 0 | 0 | 200 | 16 | 216 | 0 | 0 | 16 | 16 | 216 | 420 |

For every A and code, maximizing summed D over the corresponding fitting goals gives the sum of the individual maxima. The individual regrets are nonnegative, so **every** maximizer is optimal on each of those B goals. The H rows within each code coincide as sets between the two folds. This verifies the primary objective across all 1,620 × 1,620 combinations. It permits arbitrary later tie breakers. For the opening-only variant merge codes 5 and 2, pool the fitting sums and counts, and reveal B before selecting the continuation. I checked every opening tied for the pooled maximum against the individual optima with free choice of the continuation.

### Why fewer cannot work

In the table below each entry names an A for which the two B columns need incompatible optimal plans. To check a cell for B and B′, compare twice R minus H(B) minus H(B′) maximized over one shared plan, with the sum of the two separate maxima. The shared value falls short by one or two declarations in every cell. Each pair of B goals must therefore receive different messages from any B-only encoder.

| B against B′ | 904 | 901 | 1031 | 902 | 1082 | 1022 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 932 | 901 | 901 | 901 | 951 | 911 | 901 |
| 904 | | 1146 | 1086 | 951 | 911 | 1146 |
| 901 | | | 1216 | 951 | 911 | 1186 |
| 1031 | | | | 951 | 911 | 1216 |
| 902 | | | | | 911 | 951 |
| 1082 | | | | | | 901 |

For the opening-only bound use B goals 1081, 1022, 1031, 904, 932, 902 in that order. The upper triangle of A witnesses by row is (1236, 1216, 1086, 901, 901), (1216, 1086, 901, 901), (1086, 901, 901), (901, 901), (951). Maximize each continuation separately before enforcing the common opening. Both seven and six messages fit in three fixed-length bits. This is a question about describing a future goal, distinct from [retaining a bit about the body](15_rule_limits.md).

## Forecasts a learned control component should face

Keep the same exact A alternatives and actual B execution. For all five criteria use fitting sums of the original G entries at the 21 supports and scale A by the fitting count. Three inexpensive predictors are available.

- **Seven means** use the code above.
- **Geometry means** use the finer key (class, T, e, b). Each of the 270 keys has two or four fitting examples. A lookup matches D and P on all 720 × 21 comparison entries. The 13 nonsingleton loss pairs have just 49 distinct rows.
- **Nearest geometry** additionally matches span and minimizes the difference in number of primary sites requiring T. The chosen fitting families for 6, 7, 8, 9 are 4, 1, 4, 5 respectively. Keep the same T, e, span and b. This requires only one fitting example per query.

| Price on A | D | P | W | I | O | Different A trees from exact |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Seven means | 3,157,942 | 3,291,660 | 118,136,390 | 15,593,448 | 803,398,368 | 180,106 |
| Geometry means | 3,157,942 | 3,435,526 | 118,013,773 | 15,538,440 | 829,674,429 | 15,559 |
| Nearest geometry | 3,157,942 | 3,435,526 | 118,000,876 | 15,538,381 | 828,127,095 | 9,143 |
| Exact Plan both | 3,157,942 | 3,435,526 | 117,928,685 | 15,537,726 | 830,752,031 | 0 |

All totals use the 518,400 comparison pairs and eight bodies. The nearest lookup changes 907 openings and 8,236 other trees. On 920 → 1445 it selects opening 2688, leaving 224 units over both jobs, against 222 after the exact opening 2690. Both give zero declarations and passes. Fewer optional units cannot buy priority over more required work left. For ablations, dropping e from Geometry means costs 820 declarations, dropping class costs 4,068 and dropping b costs 4,406.

### Hand check and a falsifier

On [901 → 912](../../docs/reviews/09_cross_search.md), opening on the part at 3 and probing its ring yields one A declaration, four singleton leaves and the pair 6 and 96. Under code 1 this costs zero B declarations. Tightening to 902 gives code 4, charging 72/36 = 2. The same plan earns 1 + 6 = 7. A witness at 5 followed by its ring earns 0 + 8 = 8. For 1102, code 5, splitting the four bodies by response into 34 and 68 instead costs zero. An equally sized split can change the price.

Now change only two sites of 912. Set the upper limits at (10,4) and (20,4) to 3. Leave the permitted footprints and maximum upper limit of 4 on each patch unchanged. Any completion requires one fresh contact per patch. Both contacts must reach 3 exactly at a required site. At known radius, bodies 2 and 3 cannot both do this with a shared first contact. Request 4 gives 3 and 2, request 5 gives 4 and 3 and violates a limit. The wide pair behaves identically. The naive extension taking maximum allowance still predicts 912. Its chosen A plan now earns **7 instead of 8**. Full search on this modified B with A 901 selects witness 5 and ring, giving (8, 8, 56, 32, 676) in positive counts. The local limits must remain explicit.

For a new experiment vary the locations of binding limits, the number of strokes needed even at known radius, and whether a shared path can satisfy requirements at several depths. Include matched goals that collide under these keys. Split by genuinely new R and H profiles as well as by shapes. Compare against these lookups, an explicit test of local limits on feasible strokes, and exact search at a measured compute budget. Report regret on the competing plans, coverage of the descriptors, and the cost of obtaining fitting prices separately from the cost of using them. On the existing comparison there is no primary or secondary headroom over the nearest lookup.

## Checks and scope

I independently enumerated the 685 segments using integer diamonds, the 16 depths, site probes, free stop and mandatory stop upon certain completion. All blank probes have the same effect. Within each opening, group bodies by reading and enumerate legal continuations separately. Keep the best current score for each final partition in each group and combine these choices over disjoint groups. Including stop and one blank-probe representative gives 531,500 fitting and 426,136 comparison (A, opening, partition) rows. Check a potential shared first request before merging across openings. A blank probe can be dropped for whole-tree optimization because a lone productive second request could have been made first.

After merging, there are 27,920 comparison (A, partition) rows. Repricing with blank Full `cells.tsv` scores reproduces every opening and every body-specific second request of Plan both in `pairs.tsv` and `trees.tsv`. The [file contract](../../docs/EXPERIENCE_RUN.md) specifies how to regenerate those inputs. For a second check I computed the geometric classes from the actual footprints, selected with the native frontier, replayed A with the [simulator](../../src/geometry.rs) and added the original Full values on the resulting B supports. This reproduced every forecast total and changed-tree count. These are numerical re-evaluations under the same law. Classification and table lookup save B-specific search before A. They still require the A alternatives, fitting labels and the actual B solver after handoff.
