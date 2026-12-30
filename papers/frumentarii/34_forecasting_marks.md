# 34 · What will the next stroke find?

**Make the forecast depend on predicted stock at inference.** Give a model a proposed contact on a blank and predict a latent mark for each possible body. Ask the same mark about many different continuations. Decode the physical consequences, regroup the hypothetical bodies by predicted readings and work out which information would help the next piece. Remove every learned score for a message from this route. Its only way to influence A is through the predicted histories.

The [Advance boundary](../../docs/ADVANCE.md) stays fixed. B's drawing alone produces one of the seven active three-bit prices in [release 311](../../docs/results/advance/311.bin). Use the original fitting A population for projection and the 576 ordinary As for evaluation. Each A sees its own drawing and the one code. Only paid evidence determines B's starting support. The actual tool retains its full menu, original bands, independent admission check, physical observer and declaration rule. The small menu below lives inside the forecaster. I checked the five named development drawings and candidate geometry counts. No fitting or new held outcomes enter this study.

## A small menu with an exact answer

Order the two required sites by descending demand. Each has a center two lattice steps inward and an intermediate point one step inward. For [Near and Far](27_capabilities.md#a-collision-that-costs-a-decision) and [Base, Plus and Shifted](29_which_questions.md#three-drawings) inward means toward row 4. Use seven paths in order.

1. Dwell at the witness center (4,4).
2. For each requirement, dwell at the intermediate point, dwell at the center, then sweep the segment joining these points in increasing site order.

Cross each path with requests 1–16. Add probes at (6,4) and the two required sites. Stop is always available. This gives **115 paid alternatives**. Keep zero responses, repeated contacts and both orders.

For each hypothetical body and proposed first path F form a row of 17 bits. The first three say which required sites and witness probe F covers. The next seven say which path endpoints lie in F. The last seven say which entire footprints G lie in F. Use that body's radius for both footprints. Stack the seven rows at each of the two radii to describe a geometry. Keep both caps per path, obtained on the [least valid drawing](26_effective_limits.md), and both demands separately.

The following two physical targets have an inexpensive exact implementation.

- **First mark T.** The 17 depths in the same order, with minima over the footprints in the last seven slots. On a blank T equals the bit row times the fresh realized floor. A probe leaves the stock unchanged.
- **Terminal mark U.** Both required depths, the minimum on the just-requested footprint and depth at its end. For cut G, take its old minimum m and old endpoint depth e from T. Under the [integer law](../../src/geometry.rs), the new floor is `q = m + floor(g × max(0, d − m − loss) / 3)`. The new minimum is q, since a site attaining m now reaches q and no site is shallower. The endpoint reads max(e,q). At each covered requirement take the greater of its old depth and q, retaining uncovered depths. A probe just reads its site from T.

Compute these consequences before testing caps, on virtual copies. Even a rejected proposal has a well-defined hypothetical floor. A cut is available to the forecast only if every surviving member's predicted minimum fits its cap. Within each equal-reading group, stop and count all members if every member meets both demands. Otherwise maximize second-step declarations over one common continuation. Regroup by the final reading **within** the first group. Sum the first groups and maximize over common openings. Call the resulting 21 counts d. The same physical predictions serve every incoming support. Grouping before maximizing prevents choosing the continuation separately for each hidden body.

This is also the strongest cheap explicit rival. Calculate T and U exactly. Cache by geometry, request and body, then apply the actual caps and demands. A full table of four bytes per terminal cut pair takes 401,408 bytes per geometry. A streamed implementation needs much less. The activation law and the geometric rows already explain the requested targets in this simulator.

## What goes wrong in a single cell

I independently replayed full 225-site stocks and evaluated the mark formulas. Both matched all 105 published unrestricted counts on the five drawings. A legal history below is an ordered pair of paid requests admitted for one specified member alone. The maximum is 8 × 115² = 105,800 per drawing. The support sums are checksums over overlapping masks.

| Drawing | Legal histories | Sum of d | Sum if cuts read only the new floor | Exact menu projected on fitting As | Best code on comparison As |
| --- | ---: | ---: | ---: | --- | --- |
| Near | 11,072 | 21 | 12 | 110 | 010 |
| Far | 11,072 | 12 | 12 | 110 | 110 |
| Base | 13,156 | 14 | 14 | 000 | 000 or 110 |
| Plus | 16,372 | 23 | 14 | 010 | 010 |
| Shifted | 14,896 | 14 | 14 | 000 | 000 or 110 |

Projection uses the eight rows of 13 little-endian unsigned 16-bit integers at byte 12 of [geometry.bin](../../docs/results/advance/geometry.bin). Exclude row 3. Form each support cost as the sum of singleton counts minus the support count. Use the [twelve columns](../../scripts/advance/data.py), charging 6 and 96 together. Maximize the intercept minus the dot product, breaking ties by smaller code. On Near the exact forecast still loses seven declarations because the A populations differ.

**Change one terminal record on Base.** Body 1, high center (14,4) at 5 followed by low center (15,4) at 2, yields U = (0,0,2,5). Both narrow central footprints miss their respective targets two rows away. Body 5 produces (5,2,2,5). Keep every other prediction exact.

| Body 1 prediction | d on 17 and 255 | Fitting scores for 000, 010, 110 | Winner | Actual declarations across As |
| --- | --- | --- | --- | ---: |
| Correct | 0, 0 | 543, 433, 542 | 000 | 5,076 |
| Misread endpoint as 2 | 1, 1 | 556, 529, 569 | 110 | 5,076 |
| Predict both required depths as (5,2) | 2, 2 | 569, 625, 596 | 010 | 4,906 |

Changing only the low mark to 2 still leaves the high requirement unmet and preserves the correct counts. No other support counts change in the table. One false pass among 13,156 legal histories costs **170 declarations**. A different false prediction changes the code for no loss. Reproduce this by changing the one decoded tuple before grouping, then using the [existing A totals](29_which_questions.md#what-the-missing-distinction-costs-on-a). Measure harmful false positives on winning plans and the true outcomes of the chosen messages alongside average prediction error.

The converse matters too. Forcing the old minimum m to zero when computing each second floor changes 228 individual second admissions on Base after an individually legal first request. All 21 maxima stay fixed. Preserve the [4332 replay](31_one_more_stroke.md#reuse-the-whole-plan) as a separate unit test of the mark calculation with three requirements. After 2545 versus 2682, reading 2, the minimum for 4737 is 0 versus 2. At reading 3 the narrow depth vectors (3,0,0) and (0,3,0) give different finishes under 2683 even with identical final readings. The proposed two-marker network has no three-marker transfer claim.

## Generate unseen contact relations

For this menu the [earlier proposal](27_capabilities.md#a-prospective-test) supplies only three distinct pairs of bit matrices across five low-marker offsets. A table can memorize the dynamics, leaving apparent generalization to changes in permission. Here is a larger geometry-only screen.

Choose the high marker in x = 12–15, y = 2–6 and low in x = 11–20, y = 2–6. The outward unit vector n is north above row 4, south below it, west on row 4 for x below 14 and east otherwise. The center is marker − 2n. Set two candidate tip sites at the low center plus and minus twice its perpendicular unit vector. Exclude coincident markers, repeated paths in the seven and either tip coinciding with a marker. Of 1,000 placements **811 remain, with 79 distinct ordered pairs of bit matrices**. The signatures represented by Plus, Near and Far account respectively for 16, 15 and 438 placements. Keep those three signatures for development. The remaining 342 placements give 76 candidate classes.

Take one placement per remaining class by increasing pair of marker indices. Cross high demand p in {3,5,8,12} with low demand l in {1,2}. Give radius-two discs at witness, high and low centers heights 7, p and l+1. Add a height-p disc one step from the high center along either +n or −n. Take maxima over overlaps and zero elsewhere. Set one of the two low tips to l. These two choices give four siblings. Include inert edits. Recompute the effective map on the whole drawing.

Before any solves, remove prior drawings and group congruent work, equivalent maps and siblings together across demand settings. Publish resulting counts. Allocate whole groups roughly 60/20/20 for fit, tuning and test. Give each relation class equal weight. Report unseen individual rows and unseen ordered row pairs as well as unseen full matrices. The latter can consist entirely of familiar transitions. A test lacking new combinations cannot support a compositional claim.

## Learn transitions and use them twice

Train small state encoders E₁ and E₂ on fitting T and U. For each depth use 17 categorical values. A 64-unit hidden layer maps each concatenated input to a 16-coordinate first or eight-coordinate terminal vector. Decode through a 64-unit layer to categorical logits per depth. Fit by mean cross-entropy, include the blank and then hold both encoders and decoders fixed. Check exact tuple recovery and the decision obtained from encoding and decoding true marks. Loss at this stage reveals a representation problem before training the dynamics.

For a cut let x contain its seven-way path index, requested depth, current 17-bit row and the hypothetical radius, gain and loss. Predict z₁ from the blank embedding and x₁, then z₂ from z₁ and x₂. Each predictor has two 64-unit hidden layers. **The second predictor gets no other record of the first command.** The emitter evaluates all eight hypotheses. It receives no actual body, A, future reading, teacher feature, solution, goal ID or generator data. Use the known identity transition on probes. A probe first leaves the next cut on a blank. A probe second reads the predicted T.

Train the action-conditioned JEPA variant on three equally weighted mean absolute errors, each per coordinate normalized by fitting spread. Predict E₁(T), predict E₂(U) from E₁(T), then predict E₂(U) from the model's own z₁. Allow the last gradient through both predictors. At inference use only the last route for second cuts. Decode by largest logit with lower depth first on ties. Use the earlier grouping rule and project d. Record inconsistent outputs such as a minimum exceeding the endpoint or a retreating marker. Keep erroneous predictions in the comparison. They never authorize physical action.

Compare on identical hypotheses, histories, weights, fitting labels and search.

| Rival or intervention | What it tests |
| --- | --- |
| Raw through the same fixed decoders, trained on the same three predictions by depth cross-entropy | Incremental benefit of matching learned embeddings |
| Raw with trainable decoders and a wider direct physical predictor of T and U | Whether the bottleneck handicaps supervision |
| Substitute true encoded T at step two, then shuffle predicted marks within equal body, drawing and first reading | Propagation error and dependence on the particular earlier mark |
| Exact T with learned continuation, then learned T with the explicit continuation | Which stage changes the decision |
| Direct regression of 21 counts and direct ranking of seven codes on the same rows, caps and demands | Whether planning adds value over supervised compression |
| Exact restricted menu, full [two-contact calculation](27_capabilities.md#strongest-explicit-challenger), geometric neighbor and best blind | Menu omissions, extra computation and useful headroom |

Use the direct labels derived from the exact fitting menu first. Also give Direct the stronger full-solver fitting labels and charge their generation. Score shuffles only as diagnostics after forecasts are fixed. Include matched starts, equal updates and an equal-time Raw run. Start with 4,096 Adam steps for state encoding and 4,096 for prediction, batches of 256, the three [Advance rates and five seeds](../../docs/results/advance/README.md#read-the-tuning-results). Draw classes, bodies, paths and depths uniformly. Reuse the same contact consequences across siblings and demands. Keep refusals in the hypothetical training grid.

Even all 76 classes require only 7,626,752 ordered member cut pairs and 29.1 MiB of four-byte terminal targets. Generate only fitting targets for training. Use dense float32 layers with the same batch indices on CPU, a compatible P100 runtime or one Colab accelerator. Expand the categorical depths per batch. Count target learning, inference, cache construction, grouping and projection. Keep the integer decision calculation on CPU and check accelerator-emitted depths, codes and ties against CPU execution.

## Evidence required

Use tuning declarations to choose settings. Save one forecast per unseen B before computing its full outcomes. Report disagreement on the 21 counts and which proposed continuations created false certainty. For each B let J(k) count real declarations over all comparison As, P project on fitting As, f be full counts, d exact restricted counts and p predicted counts. Report the three terms of selector regret separately.

    max J − J(P(f))       A distribution and fitting ties
    J(P(f)) − J(P(d))     restriction to the menu
    J(P(d)) − J(P(p))     prediction

The last two are signed. Require positive headroom, recovery of at least half the gain from best blind to best code per B, and improved declarations over both Raw and Direct across four of five paired starts and a majority of held classes. Check strict tree and opening decisions separately from families where one code suffices. Require a loss on swapping genuinely different marks and exact invariance on equal effective drawings. Empty discriminating slices leave the claim open. An equal or better explicit method at equal or lower cost wins the engineering decision. An accidental improvement from erroneous forecasts under A shift gives no evidence of better dynamics.

## Why these comparisons

The [foundation ledger](../manifests/06_jepa_foundations.tsv) and [recent papers](../manifests/29_which_questions.tsv) pin the sources. Their tasks differ from this finite contact law.

- [V-JEPA 2, 6004, Eqs. 2–4](https://arxiv.org/abs/2506.09985v1) and [6103, training lines 389–449](https://github.com/facebookresearch/vjepa2/blob/204698b45b3712590f06245fbfba32d3be539812/app/vjepa_droid/train.py#L389-L449) separate a fixed target encoder from action prediction. The implementation scores the first prediction twice and supplies recorded state prefixes. Here count it once and make the second forecast consume only predicted memory.
- [A²-JEPA, 29007, Table 2, p. 8](https://arxiv.org/pdf/2612.28528v1#page=8) reports shifted-goal success of 23.9% from demonstrations, 45.4% with action variation and 71.9% adding inverse dynamics. Enumerate alternative requests on the same surface. Distinct requests that lead to identical marks need no inverse label.
- [Drift-JEPA, 29022, Eqs. 3–5, pp. 3–4](https://arxiv.org/pdf/2612.22331v1#page=3) compares propagated errors with teacher-forced errors under the same actions. Two steps let us replace the first prediction directly. [Wasinger et al., 29008, p. 8](https://arxiv.org/pdf/2612.07580v1#page=8) report rank correlations 0.77 on encoded states and −0.09 on predicted states for a fixed choice set. Check the decoder and rollout separately.
- [CoWM, 29024, Table 12, p. 19](https://arxiv.org/pdf/2612.28519v1#page=19) scores the same candidate pool by physical regret. On PushT the reported means are 0.0542 versus 0.0573 for separate modules. Here every model can face every same-menu alternative and the exact physical comparator. A tiny scorer advantage warrants a cost comparison.
