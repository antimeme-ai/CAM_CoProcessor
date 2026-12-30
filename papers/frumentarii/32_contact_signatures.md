# 32 · What must a second stroke know about the first?

**For two strokes from blank stock, keep the highest demand each stroke misses and whether the two footprints together cover every demand.** Add each footprint's ceiling and one of four geometric relations between cuts. This suffices to answer whether a given continuation fits, what the sensor will say and which bodies can declare completion. On nine development jobs a search using these facts reproduced all 189 declaration counts with 611 second-path entries across opening classes, down from 16,940 ordered pairs of paths.

[Study 27](27_capabilities.md#strongest-explicit-challenger) kept the identities of required sites and two geometric tests per radius. [Study 29](29_which_questions.md) showed why checking just two selected starts misses a useful choice. [Study 31](31_one_more_stroke.md#reuse-the-whole-plan) found two starts with identical first readings and remaining work where borrowing one recorded plan fails on every branch. Here the representation answers the entire family of second requests under the [two-piece law](../../docs/ADVANCE.md). The search can discard more information than the query interface can.

## A test for one named request

Fix the drawing. Let M be its largest lower requirement L. For any footprint F, store its cap c(F) = min U inside F and **b(F) = max L outside F**, using zero for an empty maximum. Compute both numbers at each radius. For a first footprint F and candidate second footprint G, store whether **F ∪ G contains every site with positive L**. Call this bit C. It can hold for neither radius, wide alone, or both. Compile it before discarding marker identities.

Discard an empty job immediately as complete. Within one first-reading branch the prior stock is exactly y on F and zero elsewhere, with F specific to the candidate body. The second sample is at the last center e of G. One relation serves both radii.

| Relation | Minimum m in G | Old depth at e, narrow / wide | Ordered pairs |
|---|---:|---|---:|
| Second centerline contained in first | y | y / y | 4,515 |
| Otherwise, e in both first footprints | 0 | y / y | 39,079 |
| e in the wide footprint alone | 0 | 0 / y | 37,900 |
| e outside both | 0 | 0 / 0 | 387,731 |

Centerline containment implies footprint containment by taking the union of equal-radius discs. Conversely, if G lies in F then its bounding box lies inside F's. Removing the same radius from each side restores the centerline boxes because no disc clips the boundary. The first centerline is axis aligned, so its box is the line itself. I checked both inclusions at both radii on all 685² ordered path pairs in the [lattice](../../src/geometry.rs).

For a probe use the stored first footprint's membership at the requested site and leave stock unchanged. For a cut by a body with gain numerator g and loss ℓ, the second request d gives

    q = m + ⌊g × max(0, d − m − ℓ) / 3⌋
    reply = max(q, old depth at e)
    pass = C and y ≥ b(G) and q ≥ b(F) and max(y,q) ≥ M

Require q ≤ c(G) for **every** survivor before committing. The first floor y uses the same law at m = 0 and must fit c(F). The pass test is exact. Every site missed by G depends entirely on y, every site missed by F depends entirely on q, and their overlap gets the larger floor. Any positive demand outside both defeats both strokes. Necessity of the last inequality follows because no depth exceeds the larger floor.

This preserves the answer for each body separately. Regroup by actual reply *within* the paid first branch. Count the whole final group only if every member passes. A narrow and a wide body that give the same reading can still have different finishes. No survey splits the group.

## Compress the search for declarations on the last piece

1. Retain all named paths for answering queries. For optimization, omit paths with zero narrow cap. Their wide cap is also zero. Whenever admitted they add nothing and read like a probe. A first probe gives zero on a blank and spends a move. Its only later cut can instead go first and stop. A **zero reply to a cut** can be informative. At request 1 from prior 255 a legal opening leaves 238 on reply zero. Continue on that branch with blank stock and the smaller support.
2. Within each opening path, keep a set of second records comprising both G caps, both b(G), the two C bits and the relation. At fixed relation discard a record dominated by another with caps at least as large, missed demands no larger and coverage bits at least as good at both radii. The same request then remains legal, gives the same reply partition and can only add passes. Merge first paths with identical caps, b values and remaining sets. Retain a path witness per entry for each actual opening.
3. For each of the [21 priors](19_prices.md) maximize over first classes and depths 1–16. Sum the independent maxima within each resulting reply group. Include free stop and stop immediately when all members already finish. A body already passes exactly when b(F) = 0 and y ≥ M. If just some pass, y is positive and completion is constant within each radius. One paid probe anywhere in the wide footprint outside the narrow one distinguishes the radii and certifies all current passes. A probe cannot improve on that. Also consider all surviving second records at depths 1–16.

This computes the maximum number declared on B. To price a future job after A, retain terminal partitions, including informative probes when nobody passes. To reproduce exact commands and secondary ties, keep the literal alternatives. For example, with H(F,t) = Σ over F of min(Lᵢ,t), required work removed is

    H(F,y) + H(G,q) − H(F ∩ G, min(y,q)).

Replace H(F,t) by area in sites times t to get total volume. Their difference gives optional removal on conforming histories. The smaller descriptor alone cannot recover these sums or a complete surface.

## What the smaller calculations miss

I used the [development bank](../../docs/ADVANCE_RUN.md) only, jobs 901, 902, 912, 1102, 2193–2196 and 8003. Compare column D of each B row with the maximum above. Check the five published drawings Near, Far, Base, Plus and Shifted separately. Sum sizes per drawing, excluding depths and probes. The nine jobs have 374 paths with positive narrow cap. Their 16,940 ordered pairs shrink to 1,519 second entries across 146 first classes by set equality alone, then to 611 across 138 classes by pruning before merging. These are storage counts. Constructing the records still requires inspecting the pairs.

| Change to the calculation | Different development counts of 189 | Different hand counts of 105 |
|---|---:|---:|
| Full records, with or without dominance | 0 | 0 |
| Keep only dwells for both actions | 39 | 0 |
| Always read the second floor on cuts | 0 | 18 |
| Always start the second cut at m = 0 | 0 | 0 |
| Assume every pair covers the requirements | 82 | 59 |
| Omit the probe option after zero-cap paths are removed | 9 | 0 |

All 18 endpoint errors are on Near and Plus. All nine probe losses occur on 901. From mask 17, opening 2003 leaves both bodies reading 3. Only body 5 finishes. Probe 63 reads zero or three and earns one declaration.

**Equal optima hide incorrect transitions.** I checked both score sums and the replies on all 441 recorded B trials. Setting m to zero changes 15 second readings. On 901 mask 6, opening 2683 finishes body 2 at reading 3. Body 3 reads 2, then repeats 2683. Its floor rises from 2 to 3. The fresh calculation predicts 2. On [4332](31_one_more_stroke.md) the same shortcut would wrongly admit 4737 after 2682. At the opposite extreme a body with g = 2 and ℓ = 0 cannot exceed 10 then 14 in two contacts even at the largest request. It cannot reach the depth-16 tips of 8003 regardless of geometric coverage. Conversely, repeating a dwell in a fully permissive region reaches 14 on that body. A single marker demanding 14 there would defeat the fresh shortcut even after maximizing.

Compare approximate predictors against named-request admission, per-body replies, finishes and declarations **before** maximizing. Then score the 21 counts and the resulting [choice on A](29_which_questions.md#what-the-missing-distinction-costs-on-a). Measure construction, lookup and projection separately. The proof uses a blank, two paid actions, stationary bodies, exact point samples and the fixed floor law. Longer histories or changing contact require a new sufficiency argument.
