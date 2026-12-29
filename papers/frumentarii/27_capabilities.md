# 27 · When the second sensor lands on the first mark

**Give a forecast the limits of complete strokes, which required sites they can cover together, and which subsequent samples can land in a prior footprint.** Test this representation with direct supervision first. A joint embedding predictive architecture (JEPA) earns credit only for additional accepted pieces at the same information boundary.

The [released comparison](../../docs/results/advance.md) puts 90.3% of Joint's regret on parents where a single code would suffice for all four cap placements. Predicting just the effect of small edits neglects most of that gap. The following calculations use existing banks and one new development example. I fitted no model. Keep the [retrospective test of effective ceilings](../../docs/EFFECTIVE.md) separate from the proposed trial.

## Two reductions, with different guarantees

For fixed lower limits L, give each admissible path geometry F its two caps, the minimum U over its narrow and wide footprints. The [forward law](../../src/geometry.rs) applies one floor to a footprint, keeping deeper marks. From conforming stock a proposed floor is legal precisely when it fits the corresponding cap. Thus equality of all caps preserves admission, physical transitions, sample values and terminal scores inductively from blank stock. Preserve the actual U in the tool. For the forecast use the [least valid map](26_effective_limits.md) C, the larger of L and the greatest covering dwell minimum at each site, with an empty maximum of zero. Recompute jointly after edits. Include the corner exchange and [false bridge](../../docs/reviews/32_hybrid.md) as required exact invariances.

Now label each path with its two caps and the **sets** of required markers it can touch at each radius. Clear hits for a zero cap and omit paths with both caps zero. Retain the sorted demand vector. To compare signatures, minimize the sorted tuple list over permutations of equal-demand markers. Do this jointly over the whole list. Renaming markers separately inside each record would erase whether two strokes covered the same marker.

I grouped the 3,092 Bs from fitting, tuning, ordinary comparison and uniform controls by these keys. A mixed group contains more than one declaration vector over the [21 supports](../../scripts/advance/data.py). The joint key here uses distinct tuples. Multiplicity is tested below.

| Key | Distinct groups | Mixed groups | Bs in mixed groups |
| --- | ---: | ---: | ---: |
| [98 attained-depth entries](../../scripts/advance/footprints.py) | 676 | 33 | 297 |
| Demands and joint caps with hit **counts** | 2,443 | 52 | 140 |
| Demands and joint caps with hit **sets** | 2,736 | 0 | 0 |

Only 125 of 1,152 ordinary comparison keys in the last row occur in fitting or tuning. Perfect consistency of a sparse table establishes little. Conversely, 18 attained-depth groups within ordinary comparison mix declaration vectors, yet every such group has a common optimal fitted code over the 576 As. A collision in value need not cost a decision. Measure the loss from forcing one code on a group by subtracting its best common-code sum from the sum of separate maxima.

## A collision that costs a decision

Use the usual 25 × 9 blank. Give lattice discs of radius two centered at x = 4, 11, 14 and 16 on row 4 upper limits 7, 2, 5 and 2. Take the larger ceiling on overlaps and zero elsewhere. Require 5 at (14,2). Require 2 at **(16,6)** on Near and **(11,6)** on Far. No other site requires work. These are development goals.

The two U maps are identical and already minimal. The histograms of (L,U), all 98 attained-depth entries and even the **multiset** of fresh path tuples agree. Among 685 segments, 56 have a positive narrow cap. For marker bits 1 = high and 2 = low, the multiplicities in lexicographic order are

| Narrow cap | Wide cap | Narrow hits | Wide hits | Count |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 0 | 0 | 0 | 29 |
| 2 | 0 | 2 | 0 | 3 |
| 2 | 2 | 0 | 0 | 1 |
| 2 | 2 | 0 | 2 | 1 |
| 5 | 0 | 0 | 0 | 7 |
| 5 | 0 | 1 | 0 | 3 |
| 5 | 5 | 0 | 1 | 1 |
| 7 | 0 | 0 | 0 | 10 |
| 7 | 7 | 0 | 0 | 1 |

Start B with support 17, bodies 1 and 5. Both realize nominal depth on fresh contact. Only the four center dwells can cut jointly. A first dwell at (14,4) to 5 reads 5 on both. The wide footprint covers the high marker and the future sample (16,4). The narrow one covers neither.

- On Near, dwell at (16,4) to 2. The new floor is 2. The narrow reading is 2. The wide reading **stays 5** while the low marker reaches 2. The wide body can now declare.
- On Far, the required second dwell at (11,4) reads 2 in both cases. In either order the two centers are outside each other's footprints. Only the wide member finishes. No declaration follows. A separate probe would consume a needed contact.

I checked both orders and all alternatives by direct stock enumeration and independently by the formulas below. A first action meeting neither marker for any member can be skipped here because no legal single action can meet both. Near earns one declaration on **every** support. Far earns one on each support of a single radius and zero on each mixed-radius support. This statement concerns the 21 possible handoffs.

For each [active row](../../docs/results/advance/311.bin), I selected the original A tree with its [physical tie order](../../scripts/advance/data.py) and summed local declarations plus those B counts once per leaf. Totals across the same 576 As are

| B | 000 | 001 | 010 | 100 | 101 | 110 | 111 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Near | 5,275 | 5,112 | **5,405** | 4,273 | 4,551 | 5,398 | 5,223 |
| Far | 4,988 | 4,851 | 4,861 | 2,378 | 3,342 | **5,072** | 4,771 |

Forcing one code loses at least **seven**. Even without the dictionary, 48 As have no common optimal A tree. On A3932 the best separate totals are 12 and 9. The best common tree earns 20 across both jobs. This pair distinguishes a missing physical relation from inadequate learner capacity.

## Strongest explicit challenger

For first footprint F giving y and second footprint G ending at e, retain two extra bits per radius. They specify whether G is contained in F and whether e belongs to F. Within a first-reading group, evaluate each stationary body h with its own footprints.

    m = y · 1[G ⊆ F]
    q = m + floor(gain(h) · max(0, request − m − loss(h)) / 3)
    second reading = max(q, y · 1[e ∈ F])
    final depth at marker i = max(y · 1[i ∈ F], q · 1[i ∈ G])

A proposed second cut requires q within the G cap for **every** survivor. A probe reads the old endpoint without adding depth. Include stop, certain early completion, a blank probe and the witness. Keep zero replies. Group by actual replies before counting declarations. A group counts in full only when every member meets every demand. Maximize separately within each first-reading group, then maximize over openings. For the primary objective, identical first tuples may merge only if their full sets of second tuples including these bits also agree. A zero-cap second stroke at both radii, when admissible, acts like a probe. Keep the literal paths for secondary ordering and replay. This reduction applies to the primary declaration count with two fresh actions.

This is an exact two-contact declaration calculation under the finite law. Compare all 21 counts to Full before using it as a speed reference. Charge enumeration and projection. It uses much more arithmetic than supplying static caps. A cheap rival runs the [disconnected calculation](../../src/bin/cam-advance/lab/patches.rs) on C, otherwise nearest fitting prices using joint tuple multiplicities and the two sample bits. Also compare nearest attained depths, the [refitted seven-way rule](19_prices.md), mean fitting prices, best blind plan and projection of exact B costs.

## A prospective test

**Change B while keeping the A population fixed.** Freeze the released rows and the fitting A distribution for training and code projection. Use the same 576 ordinary As for all model evaluations. This tests unseen B geometry. Reserve new A distributions for a separate shift check. Use one deterministic message per B for every A. Transfer only paid support to the next blank. No learner handles admission, observation, execution or certification.

One candidate generator puts high work at x = 14, near or detached work at 14 + u and another option at 14 − v, all on row 4. Use u in {1,2,6}, v in {3,4}. Independently extend each work center by an extra disc one row north or leave it alone. Use the same disc rule and witness as above. Put depth p in {3,5,7,9,11,14} at the north tip of the high center and q in {1,2} at one low south tip. Set the high ceiling to p and low ceilings to q+1, with the larger winning. Cross the choice of required low tip with placing a single cap q at the left or right **outer equatorial tip** of the low discs. This yields up to 48 stencils × 12 demand pairs × 4 siblings. Retain harmless moves. Add unreachable corner exchanges separately as exact negative controls. Exclude the worked example and old geometries.

Before solving, group by work stencil, putting siblings, demands, congruent shapes, component exchanges and equivalent C maps together. Partition complete groups about 60/20/20 for fit, tuning and test, stratified by u. Publish the exact list, duplicates and class sizes before generating labels. Reserve multiple geometry groups with overlapping and separated sample locations. Report unseen fresh and relational signatures separately. Never select groups by outcome. Seal forecasts before any held support solves.

**Represent the available contacts.** Sort markers by distinct demand. For every path with positive narrow cap encode the two normalized caps, four marker bits and both normalized demands. Append, for each marker and each of the three possible narrow/wide endpoint memberships 00, 01, 11, a bit indicating whether some second path can hit that marker wide, has wide cap at least its demand and samples with that membership in the first footprint. This 14-entry input is geometric. It contains neither an optimal action nor a post-action reading. Include all paths in fixed order. Pool a shared 14 → 32 tanh map by mean and maximum with count, then 65 → 32 tanh and a linear message head. In a direct enumeration on the hand pair, the 56 active paths give 19 distinct augmented records on Near and 16 on Far. For the high central dwell the low-marker flags are 010 versus 100 in membership order. The counts across all paths are (28,8,20) versus (31,5,20). Require this check before fitting. Ablate the six bits and replace sets by counts separately. Also compare direct training on raw and reduced bands.

**Train for the whole goal.** Reuse [centered realized scores](23_representation.md) and strict gap-weighted ranking as direct alternatives. Preserve ties. Choose by accepted pieces on tuning. For Joint, add an absolute prediction task on individual goals. In both orders, first dwell on the center associated with a required tip at the tip's demanded depth. Enumerate all 21 hypothetical supports and every possible first reading. These first requests are legal by construction. Check that premise. For the opposite center at each nominal depth 1–16 record admission, fraction of initial work removed by this action averaged over survivors, and probability that two independent survivors give different second readings, 1 − Σᵧ Pr(y)². Use zeros on rejection or mandatory stop. These 48 entries Y contain no maximization. For support 17 on the hand pair at second depth 2 the third statistic is 1/2 versus zero. Include absolute effects across parents even when all siblings have the same answer.

Predict an eight-vector from the pooled 32-vector, support bits, order bit, requested depth and hypothetical first reading. Use a 32-unit tanh hidden layer. The target sees only Y through 48 → 16 tanh → 8. Train both sides by squared alignment with [variance and covariance penalties](23_representation.md) on each, monitoring spread within fixed questions. Weight parents, siblings, orders and supports equally, then replies by surviving fraction. Never pass the realized body, solver record, sibling position or queried coordinates. Remove the auxiliary heads at inference.

**Identify the cause.** Pair starts, optimizer, score examples, tuning allowance and compute accounting as in [the first plan](../../docs/ADVANCE_PLAN.md). Compare Direct at equal updates and equal CPU, Raw decoding through the reversed bias-free target map with the same bottleneck, unrestricted Raw predicting 48 entries, frozen target, spread alone, and targets permuted across goals at fixed support, order, depth and reading. Keep whole branch groups together by matching the full first-reading distribution. Report unshufflable cells. Blank the reading alone. Remove the split statistic alone. Repeat Direct and Joint without the six relation bits. A question-only head should fail on Near versus Far. A model that succeeds only through extra geometric inputs establishes a feature effect.

**Decide in declarations.** Report signed gaps to best blind, best one code per B and privileged planning, including dictionary and A-mix losses. Separately report regret where one common code suffices for the four siblings, gain over the best common code where it does not, strict changes of tree and opening, and matched exchanges of assigned messages. Keep all losses. Require exact invariance on equal C, no physical violation, positive headroom, at least half the gain available over blind, and gains over Direct, compute-matched Direct and both Raw controls on at least four of five paired starts and a majority of held stencil groups. Require positive mean gains on both whole-parent and strict decisions and superiority to the nuisance controls. Empty slices leave the claim unresolved. Report CPU and latency including feature construction. Keep an explicit method that matches or beats the learner at comparable cost. A joint training win alone says nothing about frozen transfer.

## What the sources support

- [Li and Song, 5010, §§3.2–3.3, Table 1 and §5](https://arxiv.org/abs/2612.07779v1) report 72.2% versus 90.2% held-distractor PushT success after adding inverse prediction on latent changes to predictive equivalence. Their separate 300-start, 257-plan test compares rankings to simulator outcomes. Here exact cap invariance removes one nuisance. The hand pair tests a useful distinction that survives it.
- [Toso et al., 8116, §3.2 and Table 2](https://arxiv.org/abs/2602.18639v2) find lower degradation under background changes in a small PushT sample, alongside lower clean success, 0.36 versus 0.48. The [8211 implementation](https://github.com/jd-anderson/dino_bsmpc/blob/b5ba1a0e23aea8350968a283f8a7f645283a44ff/models/bisim.py#L470-L511) averages patches before one distance term. Pool only after constructing relations that would vanish under averaging.
- [Boylan and Hokamp, 8123, Eq. 5 and Table 3](https://arxiv.org/abs/2608.17542v1) derive a chance floor against a collapsed action classifier. Their [8214 loss](https://github.com/jackboyla/action-contrastive-jepa/blob/2c3716c478690febdeecfbbad2ba8b716c879063/train.py#L420-L440) uses every other batch entry as an alternative. Repeated commands and observationally equivalent controls are genuine ties here. Predict the distinguishable outcomes.
- [Liu et al., 5024, Eqs. 1–2 and Table 5](https://arxiv.org/abs/2609.24749v2) combine success mass, local ordering and bounded corrections. The [5111 ranker](https://github.com/NEBULIS-Lab/D-JEPA/blob/9d9c049ecd8e55795d71c4944b78a2377668c342/src/djepa/models/relational.py#L78-L122) requires both outcome classes and falls back from a uniform shortlist to all candidates. Here all codes can tie. Give that row zero ranking loss and full evaluation weight.
- [Ni et al., 11008, §3 and Fig. 6](https://arxiv.org/abs/2401.08898v3) distinguish matching a next-state law from its latent mean. Their [11103 agent](https://github.com/twni2016/self-predictive-rl/blob/dcf9fc7cb37b31ae24a3c1215af064fd1da183ae/minigrid_code/agent.py#L519-L575) exposes raw observation prediction alongside several gradient choices for latent targets. Compare both on exactly the same hypothetical outcomes.

These revisions are pinned in [05](../manifests/05_jepa_control.tsv), [08](../manifests/08_jepa_objectives.tsv) and [11](../manifests/11_value_equivalence.tsv). Their reported results concern different domains. The proposed experiment concerns a deterministic simulated tool.
