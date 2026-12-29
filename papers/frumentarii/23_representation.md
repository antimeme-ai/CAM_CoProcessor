# 23 · Which cut changes what can be done next?

**Train the next-goal encoder to predict how a change of first contact changes the set of useful second contacts.** Test whether that helps the tool decide what it should learn on the preceding piece. A training question crosses two possible first contacts with two placements of the same tolerance. This removes any answer obtained from the action alone or from the goal alone. It uses no optimal B action as a target.

[Study 19](19_prices.md) already recovers all declarations and passes with a geometric lookup on the original comparison. [Study 20](20_future_control.md) finds opposite measurement preferences even with identical sensor profiles. In the [earlier learned comparison](../../docs/results/interventions.md#which-distinction-did-prediction-learn) a predictive auxiliary trailed direct supervision in every paired seed. A new task needs both decision headroom and a stronger test of what the representation learns.

This is a proposal and a hand calculation under the [finite law](../../src/geometry.rs). No new trial or fit was run.

## A decision that must change

Take the [development quartet in study 22](22_unseen.md#a-four-way-intervention-to-check-by-hand). A is 901. Each B work patch requires depth 3 at its two vertical tips. Move one optional depth limit per patch from tail to center, tightening that center from 4 to 3 while keeping the histogram of (lower, upper) pairs fixed. Call the two-tail goal B1 and the two-center goal B2. With the working cut and ring probe on A, the combined declarations across eight bodies are 9 on B1 and 7 on B2. Diagnosis on A's witness earns 8 on either. Either mixed placement earns 9 under the working plan. Which patch the tool contacts first on B matters.

**Why the opening has to change.** On A the full prior permits positive cuts only at the centers of the witness and work discs. A fresh cut gives the same endpoint at both radii for a fixed response. Only the wide member can cover both work tips with the center dwell. Certifying it needs a subsequent distinguishing observation. Thus earning any A declaration requires opening at 3 on the work disc, with at most one declaration.

That opening's reading 2 leaves 102. A probe can split by radius. A fresh witness cut can split by response. A repeat at the center preserves the pairing by radius. A shifted footprint crossing a protected site must add zero for both wide members, leaving only an old-depth observation. The best possible refinements are therefore 6 + 96 or 34 + 68. On B2, 6 and 96 earn one apiece. Sets 34 and 68 each earn zero. Their same-response members cannot learn radius on fresh disjoint contacts, and a narrow stroke covering both primary tips would extend a wide stroke into protected stock. Keeping 102 together cannot improve on separating it. Hence this opening earns at most 1 + 4 + 2 = 7 on B2. The witness earns 8. B1 reaches the absolute ceiling of 1 + 8.

## A prediction with two independent controls

Use **hypothetical** B support 6. Compare opening u, the vertical sweep at x = 12 from rows 3 to 5 at depth 4, to u′, the same sweep at x = 20. Both are legal on both goals. For either opening the possible readings are 3 and 2. Condition on 2, which leaves body 3. Ask about the same second sweep at x = 12, depth 5, in all four cases.

| First contact | Minimum over second footprint | Predicted floor | Admitted on B1 | Admitted on B2 |
| --- | ---: | ---: | ---: | ---: |
| u | 2 | 4 | 1 | 0 |
| u′ | 0 | 3 | 1 | 1 |

A repeat reaches 2 + floor(2 × 3 / 3) = 4. A fresh contact reaches floor(2 × 5 / 3) = 3. The second-contact limit changes from 4 to 3. For any output F define

    ΔF = F(B1,u) − F(B2,u) − F(B1,u′) + F(B2,u′).

**Δ admission = 1.** The contrast for the first reading is zero. Even the contrast of signed slack (limit minus floor) is zero. It takes the boundary crossing to expose the decision. Any additive predictor g(B) + h(action) gives zero identically. Swap either axis and the sign must reverse. No rejected request is released and no observation is fabricated for it.

## Training questions independent of the chosen policy

Use [study 22's grouped split](22_unseen.md#a-proposed-domain-with-whole-families-withheld). A parent has four cap placements sharing the lower map, permitted sites and upper histogram. Take its six unordered sibling pairs twice each before inspecting any answers. Exclude the development quartet. No sibling or transformed copy crosses folds.

1. Choose a hypothetical support M uniformly among the [13 nonsingletons](19_prices.md#what-two-actions-can-distinguish). Draw two distinct segments uniformly from those whose footprints stay inside the permitted work patches at every live radius. For both use the same request depth. On draw one take the largest depth in 1–16 whose maximum fresh response over M fits the smallest positive work limit. On draw two choose uniformly among depths up to that maximum. These choices depend only on quantities shared by the siblings.
2. On draw one repeat the first segment as the proposed second segment. On draw two pick uniformly from the same segment list. Hold that second segment fixed across all four cells. Enumerate every first reading. Fresh response depends only on request depth and response law, so each reading has the same group in each cell. Weight it by group size divided by |M|. Keep each possible body paired with its own first surface.
3. For each second depth d from 1 through 16 compute a bit a(d) for admission in the whole group with another action available. A completed group has no further action. For an admitted proposal compute g(d), the mean reduction in required work across this group divided by the positive initial required work of B. Give rejected or unavailable proposals zero gain. Concatenate a and g to obtain 32 numbers Y. No maximization, chosen continuation, survey, actual body or declaration label enters Y.

All 16 tests start from the same first surface per member. One question costs at most 4 × 8 × 17 simulated member transitions before reuse. For 383 fitting parents with 12 questions each, the upper bound is 2,500,224 member transitions. Count geometry preparation and rejected tests as well. These are inexpensive simulator labels. The experiment cannot establish how to recover them from a single physical trace.

## The student and what it sends

Use the same dictionary of up to eight numeric messages fitted as in [study 22](22_unseen.md#keep-the-prices-and-the-messages-separate). Exclude inactive rows everywhere. Each row prices the terminal supports of A. Verify the support envelope and co-occurrence of 6 and 96 on every new A frontier before using the [combined coordinate](20_future_control.md#remove-the-part-no-decision-can-change). Keep all other coordinates separate. Equal prices on 17 and 34 in the old data need not generalize.

For each fitting B and message j compute s(B,j), the mean actual two-piece declaration count over a fixed fitting distribution of A when j selects the A tree and Full solves B. Subtract the row mean and divide by one global fitting RMS, leaving ties equal. If there is no variation there is no selector experiment. The [tree decomposition](19_prices.md#the-useful-part-of-a-price) allows these labels to be computed from A partitions and B solves without training on action identities.

Feed each B site in physical order as lower/16, upper/16, required bit and permitted bit. Use a 900 → 32 tanh encoder z and a linear 32 → 8 score head, 29,096 parameters with biases. Emit only the highest scoring message, ties by smaller index. Neither the full scores nor their timing may reach the planner. A sees its own observations, exact alternatives and the selected price row. After A, transfer only the paid surviving support to a fresh B observer. [Admission](../../src/tool.rs), sensing and declaration stay exact. Replacing cached labels, actual body, goal number, family, sibling order or survey must leave the message unchanged for fixed bands.

Compare direct squared score error with strict within-B pairwise ranking. For target scores sᵢ > sⱼ and predictions r, take (sᵢ − sⱼ) softplus(rⱼ − rᵢ). Average over all unordered message pairs including zero loss on ties. Select by decision regret on the tuning motif. Keep the stronger direct objective for every auxiliary arm. Include the twelve-price regression and projection control from study 22 as a separate competitor.

## Make the latent claim falsifiable

During training let q contain M's eight membership bits, normalized endpoints of both segments, the first requested depth and hypothetical reading. Scale coordinates by 24 and 8 respectively, and both depths by 16. The same 50 → 32 tanh → 4 linear predictor p(z,q) serves all predictive arms. Omit the output bias, which cancels. Set X = Δp and Y′ = ΔY. The teacher never sees the question, goal or any semantic class. Apply the difference **before** its nonlinear map, so an additive raw answer cannot generate a spurious interaction inside the teacher.

| Arm | Auxiliary task |
| --- | --- |
| Joint | Match X to T(Y′), a bias-free 32 → 8 tanh → 4 linear target encoder. Train both sides. |
| Raw | Decode X to Y′ through the reverse bias-free 4 → 8 tanh → 32 map. Both maps have exactly 288 weights. Divide raw targets by a common fitting RMS. |
| Fixed | Hold the initial target encoder fixed, rescale each coordinate by fitting RMS and report zero columns. |
| Shuffled | Each update, randomly exchange the two action labels **on the target side alone** for half the sampled questions. This flips the entire contrast including all its reading branches, preserving every magnitude and zero. Keep the decision labels unchanged. |
| Spread only | Keep the predictor and its variance and covariance penalties without alignment. |

Use the direct loss plus λ times the sum of prediction error and penalties. Take mean squared error over output coordinates, average over the possible readings with their probabilities, then average the 128 question draws. Randomize axis order independently on each draw, moving all four cells and their targets together. For each trainable four-vector branch use the [VICReg construction](08_jepa_objectives.md#vicreg-as-a-transparent-alternative) with a specified population covariance C under those weights. Add the mean positive shortfall of sqrt(Cjj + 0.0001) below one and the sum of squared ordered off-diagonals divided by 100. Use it on X and, for Joint and Shuffled, on T. The bias-free target maps are odd and map zero to zero. A zero fitting RMS or no nonzero questions invalidates the auxiliary test. Report the nonzero fraction by motif and support, within-motif spectra, collapse and residuals on null questions. Repeat with the goal bands sorted as a histogram. The predicted sibling contrast X and the change in message scores must vanish even when Y′ differs. No rank score establishes decision utility.

Pair the [existing five seeds and Adam settings](../../docs/INTERVENTION_PLAN.md#4--fit-scores-on-the-training-families), 2,400 updates and 128 question draws per update, sharing student starts and uniformly sampled parents and questions. Reuse the two sibling goals for the direct loss in all arms. Give each direct loss three learning rates (0.0003, 0.001, 0.003). Keep the selected rate for all auxiliaries and tune λ over 0.03, 0.1 and 0.3 for each. Select one setting per arm across the five seeds on the tuning motif. Repeat direct at equal CPU cost. Remove the predictor, teacher and decoder at inference. Joint and Raw each add 2,048 training parameters and zero inference parameters.

Also let a wider raw control output 32 coordinates directly from p and fit their mixed difference to normalized Y′ with squared error alone. This costs 608 more training parameters than Joint. A win against compressed Raw alone may just expose the burden of decoding.

For a separate transfer check, train each predictive arm for 1,200 steps on all fitting questions without any score labels. Freeze z. Fit the same linear readout for 1,200 steps using only a common random quarter of complete fitting parents. Compare random features and direct training from scratch for 2,400 steps at that label budget. Rebuild the table from that quarter. Run selection afresh without the other fitting labels. Charge every B solve used in constructing the table, selecting parameters and training. A jointly trained win alone establishes an auxiliary benefit. A win with z frozen would show that useful distinctions were present before the score labels.

## Measure the benefit of the right edit

Write d(B,j) for the mean realized declarations under message j over the evaluation A distribution. Compare the selected message to **max over j of d(B,j)**. Maximizing separately for each A would give the selector extra information. Report the difference from unrestricted Plan both separately. The former loss belongs to the selector and the latter ceiling gap to the shared menu.

Swap just the two messages between sibling jobs and replay on their original goals. With chosen messages i and j, the advantage per goal of correct assignment is

    [d(B1,i) + d(B2,j) − d(B1,j) − d(B2,i)] / 2.

A constant message earns zero. As a unit test, use just A 901 and the two development plans as the menu. Correct assignment earns (9 + 8 − 8 − 7)/2 = 1. Count all pairs, including unaffected edits and ties. Separately report edits where the best single shared message falls short of separate choices. Check for new support-price profiles only after scoring. Repeated A contexts do not create independent B samples.

Apply [study 22's decision gate](22_unseen.md#what-would-count-as-a-result) to direct, Raw, Fixed, Shuffled and Spread only. Additionally require positive swap advantage and report the wider raw comparison. Show paired seed differences, sensitivity to dropping each seed, physical costs, protected loss and decision time. Compare against fitting means, local footprint-limit rules, nearest geometric neighbors and the exact two-disjoint-patch calculation. Mark any control with extra information or computation. If an explicit rule saturates, report that bound. On overlapping strokes a learned advantage must survive a separate comparison.

## Basis in the corpus

[An et al., 5008, Eqs. 1–3](https://arxiv.org/abs/2608.12939v1) hold action sequences fixed across a visual perturbation. Here a physical tolerance edit can legitimately demand a different choice. [Branch-JEPA, 5015, Eq. 2](https://arxiv.org/abs/2607.05238v3) and [study 11](11_value_equivalence.md#why-an-accurate-prediction-can-miss-the-probe) motivate retaining the exact finite branches. [SPRII, 16002, Eqs. 2–4](https://arxiv.org/abs/2609.34604v1) varies donor context with the recipient fixed. The message swap applies that intervention to paid decisions. [Cheung and He, 6012, Table 1](https://arxiv.org/abs/2610.19375v1) find further prediction improvement after the first epoch with little planning change. The quantity that matters here is accepted work.
