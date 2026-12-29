# Experience design review · The next tolerance can change the first contact

I checked [Experience §3](../EXPERIENCE.md#3--earn-memory-through-work) and [study 18](../../papers/frumentarii/18_two_pieces.md) by hand, using the existing [single-piece subset values](../../papers/frumentarii/15_rule_limits.md#a-single-retained-bit) to cross-check the catalogue cases. These are predictions before the two-piece search. Tuples below give positive counts (D, P, W, I, O) over eight trials.

## Two independent checks of study 18

On the 13 × 5 pair, order the openings as stop, part 1, then witness depths 1 through 6. The tight B declaration counts are (2, 4, 4, 6, 6, 6, 8, 8). The loose counts are (6, 8, 8, 8, 8, 8, 8, 8). Only part 1 adds two on A. The tight optimum with witness 5 gives **(8, 8, 8, 16, 572)**. Witness 6 costs another 72. The loose optimum gives **(10, 10, 6, 16, 116)**. After part 1 reads zero, a request of 3 reaches 2, 2 and 1 on B for the three remaining responses.

On **1221 → 901**, the predicted winning tree gives **(10, 10, 34, 26, 920)**. After the opening at 14, stop on 14, request 15 on 13 and probe on 9 or 8. The weak bodies leave 22 required units. Optional removal on A is 18 × (14 + 14 + 9 + 8) − 98 = 712. Each unresolved strong pair on B costs four interactions, leaves six units and removes 46 optional units. Each resolved weak pair costs two, leaves zero and removes 58 optional units. The eight probes split evenly between A and B.

The proof needs **two productive cuts** to finish the one-loss strong pair on A. A neutral cut can distinguish radii. After 14 reads 13, a depth-1 dwell at (12,2) removes nothing and reports 0 or 13. It aliases the probe and cannot finish A. After 14 reads 14 the branch stops with mask 17. Allowing an extra probe on that branch would earn an illicit eleventh declaration.

## A reversal in the actual comparison

Keep **A = 901**. Change only the allowance on the two required patches of B. Each B requires a separate fresh contact at depth at least 3 on each patch. For a fixed response the two fresh endpoint readings agree across radii. While both radii remain, the shared positive contact on the first patch must be a center dwell. It misses both tips when narrow. No declaration on B is then possible.

| B | Carry D on A + B | Witness D on A + B | Plan both on A | Plan both total |
| --- | ---: | ---: | --- | --- |
| 902, ceiling 3 | 1 + 2 | 0 + 8 | Witness 5 then ring | (8, 8, 56, 32, 676) |
| 912, ceiling 4 | 1 + 2 | 0 + 8 | Part 3 then ring on every reading | (9, 9, 32, 32, 562) |

**Carry** opens on the part at (12,4) and probes the ring only on reading 3. Readings 2 and 1 lead to requests 4 and 5 on the part, respectively. It passes four surveys on A, declares one and leaves masks 1, 16, 102 and 136. Only the singletons can declare on B. Choose a strategy therefore commits to Witness in both rows.

**Plan both** can earn one declaration on A only by reaching the tips with the first stroke and resolving radius with the second. The sole opening that can do this is part 3. Two productive strokes cannot separate radii on these disjoint discs. Following part 3 by a ring probe at (12,2) on every reading gives masks 1 and 16 after 3, 6 and 96 after 2, 8 and 128 after 1. No body in the last two branches already conforms.

The mixed response after 2 determines the reversal. With radius resolved, the strong one-loss and weak zero-loss responses reach 3 and 2 at request 4 on a fresh patch. At 5 they reach 4 and 3. Ceiling 3 allows only one of them to finish, ceiling 4 allows both. Spending the second slot on A on another productive cut instead leaves radius unresolved. Thus part 3 can earn at most seven across the tight pair, and nine across the loose pair.

To get eight without declaring A, every body must finish B. A first request below 3 leaves a possible zero mark and no way to resolve every radius. Witness 3 has the same ambiguity as part 3. Witness 4 and 7 leave the weak responses tied and these reach 3 and 2 at 5 or 4 and 3 at 6. Only witness 5 and 6 followed by a ring observation identify enough for all eight tight finishes. The lower optional cost selects 5.

For the loose row, A leaves 32 units, removes 144 and uses 24 of those toward the target. On B, depth 3 everywhere on the two strokes costs 38 optional units when narrow and 68 when wide. The mixed pair needs an extra unit over one footprint for the stronger response. Touch the smaller second patch first when narrow, adding 5. Either order adds 13 when wide. Thus O = 120 + 4 × (38 + 68) + 5 + 13 = 562. Both rows use eight probes and sixteen surveys.

## A strict aggregate bound

The same declaration argument covers **80 disjoint comparisons**. Pair each tight goal in the following list with its loose version ten numbers later.

- Use 902, 903, 907, 908, 1083, 1088, 1262, 1263, 1267 and 1268 for each A in {901, 1261}.
- Use the same ten plus their translations by 20 and 60 for each A in {961, 1321}. These give B targets 3, 5 and 7.

Each B needs two fresh contacts. Radius uncertainty blocks a tip in family 6, the second patch's right tip in family 7, or the left diagonal in family 8. Once radius is known, each patch fits one stroke. In family 6 the narrow sweep runs from x = 11 through 13 + s on row 4, the wide sweep from 12 through 12 + s. In family 8 the narrow sweep from 11 through 13 reaches both diagonals. A wide dwell at 12 suffices.

Both new A shapes have the same single-declaration limit for each target. At target 7 the necessary first request of 7 reads 7, 6, 4 and 4. The mixed weak responses, once separated by radius, reach 2q − 1 and 2q − 2 at request 3q − 1, or 2q and 2q − 1 at 3q. For B target 2q − 1 the allowance again decides whether both can finish. At this higher A target a part request of 6 can also identify all responses before the ring. Carry uses a probe only after 7. After 6 it requests 8 and after 4 it requests 9. The latter splits the weak responses with final readings 7 and 6. The resulting masks are 1, 16, 34, 68 and 136. Again, only the singletons can declare on B.

Each tight and loose pair therefore earns **8 + 9** under Plan both and **8 + 8** under Choose a strategy. A single strategy blind to B earns at most 16. To earn nine on loose it must secure the one A declaration, limiting tight to seven. For each of the 80 tight cases the separate cold and known optima would give 1 + 8, one more than Plan both. All other comparisons contribute nonnegative gaps after summing over bodies. Including 1221 → 901, where both preset strategies earn eight and the cold plus known ceiling is twelve, gives these checks.

- Plan both exceeds Best blind by at least **80** accepted pieces.
- Plan both exceeds Choose a strategy by at least **82**.
- Plan both achieves at most **3,376,718**, tightening the cold plus known bound by 82.

## Search and scoring traps

- Use the complete partition of body IDs for the continuation value on the last decision of A. Keep the best current score and then the canonical request **within** that partition. Preserve the selected reading map for replay. Earlier actions also need their paired surfaces. Part 3 and witness 3 on 901 induce identical first groups but have different continuation values.
- The [single-piece terminal solver](../../src/search/terminal.rs) skips probes when no member conforms. Applying that shortcut on A loses the two weak measurements on 1221. A free stop remains a candidate, and certain completion forces it.
- Carry each paid action once per member of its group. In Average future multiply all A terms, including the cost of the opening, by 900 and add each of the 900 B sums once. Best blind uses 720. Its inequality against Average future holds separately for each A after summing over B and bodies. Use wide integer totals.
- On 901 → 912, Radius when known expands the two singleton masks to 15 and 240. Each widened plan declares two of its four members, including the actual singleton. The other histories expand to 255 and declare none. The correct B count is **two**. Adding the two expanded values gives four. Scaling each by 1/4 gives one. Preserve body-indexed outcomes when evaluating deliberate forgetting.
