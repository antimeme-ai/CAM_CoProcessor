# 28 · Which ceilings can a cut distinguish?

**Use the reduced map as an encoder input. Keep the original limits for editing, admission and inspection.** One future ceiling can change whether a different one matters. On [the workbench](../../docs/results/advance/lab.html), editing the reduced map in place would erase a necessary change of opening.

## What survives exactly

Keep the lower depths L. For each of the 105 legal dwell centers and both radii, take the minimum upper limit U on its footprint F. At site i store

    b(F) = min U[j] over j in F
    R[i] = max({0} ∪ {b(F) for F containing i})
    C[i] = max(L[i], R[i])

For every i in F, b(F) ≤ C[i] ≤ U[i]. Hence the minimum on F remains b(F). Every straight [swept footprint](../../src/geometry.rs) is a union of these dwells, so its minimum also survives. Conversely, any valid upper map preserving the dwell minima must dominate C pointwise. Applying the transform twice gives C again. At each positive depth, R retains the union of complete allowed dwells at that depth.

On fresh stock the [admission test](../../src/tool.rs) compares one proposed floor per body against that footprint minimum. The floor depends on body, requested depth and previous stock. A cut raises each site to at least that floor. Equal histories therefore admit the same next actions, leave identical depths and yield identical endpoint and probe replies. Induction covers arbitrary paid horizons, repeated contacts and stopping. On conforming histories the required work, optional removal, declarations and attainable scores agree. A policy or a geometry shortcut reading the original pixels directly can still choose differently.

I checked all 685 paths at both radii on the 4,815 maps from `cam-advance bands`. Every minimum survived. All maps stayed distinct. The reduction changed 1,341 of 1,532 fitting and 816 of 1,152 ordinary comparison maps. The [frozen Joint student](../../docs/results/advance/311.bin) issued the same codes on all 1,152 before and after reduction. This old comparison alone cannot establish robustness.

- In 48 fitting maps R falls below a requirement. On 2005 at (12,2), [3,4] becomes [3,3] although the best dwell permits only 2. C is a ceiling. It does not certify reachability.
- Radius one alone happens to reproduce C on the entire archive. As a boundary test, permit just the radius-two disc centered at (2,4) to depth 1, requiring its center. The wide dwell can mark (0,4). No legal narrow dwell reaches that site. Include both radii, even if a smaller calculation passes every archived case.

## A necessary change, a harmless one and a trap

Keep A3921 and B4517. Vary only the center ceiling at (20,4) and the tip ceiling at (20,6). I replayed all 21 B supports. For each [A opening class](../../src/search/cross/cold.rs) I maximized A declarations plus the B counts summed once per distinct terminal group. The entries are totals over eight bodies.

| Center, tip | Best total | All optimal opening representatives | Frozen message | Earned |
| --- | ---: | --- | --- | ---: |
| 2, 2 | 8 | 3317, 4002 | 000 | 8 |
| 2, 3 original | 8 | 3317, 4002 | 000 | 8 |
| 3, 2 | 8 | 3317, 4002 | 001 | 7 |
| 3, 3 | 9 | 1860, 2003, 2004 | 001 | 9 |

At center 2 changing the tip affects zero path minima. At center 3 the same tip change affects seven narrow and five wide minima. It raises B declarations on supports 6, 12, 96, 192 and 196 by one each. The two tip settings then earn 17 with separate A openings versus at most 16 with a shared opening even when continuations may adapt. On the original job C reduces the tip from 3 to 2. **Raise the center on raw U and recompute C.** Raising only the stored center would simulate the third row in place of the fourth.

A useful intermediate control lowers only (23,4) from 3 to 2 on the original. The limiting depth falls by one on two narrow paths, a dwell at (22,4) and the sweep there from (22,3). All 21 selected B plans and physical trials stay identical. Joint switches to 001 and earns seven. It still switches on reduced inputs. Preserving every admission retains distinctions an optimal decision can ignore.

Two harmless changes can also interact. On the original B4517 raise (16,4) or (15,5) from 0 to 1. Each alone preserves C. Together they release one narrow dwell at (15,4) and four sweeps ending there. Request 654 becomes legal for known body 1, but remains inadmissible with all eight possible. All 21 selected B trees and trials still agree. On C the [geometry method](../../scripts/advance/forecast.py) now sees one connected region, uses nine nearest examples and sends 010. It drops from eight declarations to seven on A3921.

## Both edited sites are actually cut

On B4517 set ceilings at **(13,3) and (20,3)** to **5 and 6**, then exchange them. Both sites are optional, the band histogram agrees, and both reduce to the original effective limits of 4 and 3. Under either pinned 000 or 001 all eight bodies remove stock at both sites. The entire A and B trial tables match between variants for each fixed policy. Yet Joint sends 000 then 001, earning 8 then 7. Geometry sends 110 twice. Reducing the input makes Joint send 000 twice.

This is a selected counterexample. I enumerated unordered site pairs at x ≥ 9 with positive original ceilings and equal lower requirements on this one B. Exchange two distinct valid positive ceilings through 8, excluding either original value from both choices. Of 21,856 pairs of maps, 7,888 both reduced to the original C. Of these, 165 changed the message. In 40 of those flips both sites were cut on every body under 000. These variants share one task and provide no population rate.

## Where the argument ends

Keep C separate from the physical contract. A new measured starting surface can obey U while exceeding C. A hidden change among the modeled bodies preserves the minimum argument for conforming traces, but a stale observer may authorize a damaging action. For a common floor the occurrence of first excess still agrees. The amount can differ.

Permit the five-site cross at (12,4) to depth 1, require 1 at its center, and leave all else protected except S = (14,4), with ceiling 0 or 1. Both reduce identically. After narrow calibration, a wide depth-one hit loses eight versus seven units. An [asymmetric body](13_memory.md) adding just S loses one versus zero. The same endpoint reads 1 throughout. For a tapered response, allow 1 everywhere on the cross, require an arm, and vary the optional center cap between 1 and 3. Again C agrees. A profile leaving 3 at the center and 1 on each arm is legal only on the latter. Test new contacts against the raw limits before trusting the reduction.

An extra sensor depending only on body, action and stock preserves the equivalence but can change the value of information. On A4753 request 4600, bodies 2 and 6 both read 6. A synthetic sum of depth increments gives 48 versus 108. That could resolve width before the next request if available in time. It is an abstract volume proxy. The [NIST replay](../../docs/results/force.md) found the same load correction helped at the measured speed and harmed transfer to another. It used the whole trace and lacked a finished surface. Real load requires its own calibrated observation law, timing and independent profile check. If a ceiling encodes actual material or fixture properties affecting response, retain those physical variables separately.

## Proposed held experiment

Freeze new work shapes before scoring. Group raw and reduced duplicates, congruent motifs and all edits of each parent within one fold. Keep every example here in development. On each new parent, vary two interacting limits and cross them with matched swaps of spare allowance. Include reachable slack, inaccessible sites, and narrow versus wide boundary cases. Generate without consulting predictions. After freezing the methods, distinguish equal C, changed minima with unchanged optimal choices, a necessary tree change, and a necessary opening change. Report empty strata.

Use the same action budget and fitted dictionary for raw and reduced encoders. Include a constant message, exact B values and a geometry method. For strict cases require attaining **both** optima. Compute the shared-tree deficit and separately the shared-opening deficit with adaptive continuations. For inert changes report message, tree and achieved-score differences separately. Count a constant policy's missed strict cases. Publish the attainable dictionary gap and average within parent before averaging parents. Test drift and extra sensing separately with original surveys, first-loss time, observation availability and sensing cost.
