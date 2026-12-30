# What would make the AI part of the tool?

**The tool should learn, through its own actions, which changes it can still make to this piece of material.** The [project brief](../SEED_NOTE.md) poses this as a design question. The evidence suggests a first experiment small enough that we can tell when it is cheating.

A request to lower a patch by six units might lower it by four. A second identical request might remove more, make no change or cut into material that must stay. The answer depends on both the state of the material *and* the body that acts on it. Swapping the body between otherwise indistinguishable episodes gives us a test. Keep its identity hidden. Watch what the tool chooses before and after the first observation. Check what it actually makes.

## What we learned from acquiring the material

Each study links to editions, source snapshots, individual files and counterexamples. Numbers in the studies are [manifest IDs](manifests/). Some evidence contradicts a convenient reading of an upstream label. Those cases are useful.

| Study | Observation | Consequence |
| --- | --- | --- |
| [01 · Learned CAM](frumentarii/01_learned_cam.md) | Of 91,702 synthetic operations in MachinePlan-10K, 1,845 increase signed mesh volume. Labels agree with the magnitude of the change to rounding. | Preserve sign and spatial support. Compare against doing nothing and a training median conditioned on the candidate. A tool label can already explain a surprising amount. |
| [02 · Geometry](frumentarii/02_geometry.md) | A through slot can share its proposed motion with an interrupted cut in a pre-existing void. A drawing, exchange model and a visually matching specimen can disagree in scale. | Keep an observed blank, an explicit frame, a local history, and separate lower and upper bounds. State what lies outside the representation. |
| [03 · Process physics](frumentarii/03_physics.md) | The two NIST testbeds give comparable resultant readings in some matched passes and sharply different stationary frequency responses. Two differently labeled passes share the same force samples. | Keep body calibration distinct from stock. Group by complete physical trial. A fitted force statistic alone cannot identify material change. |
| [04 · Embodiment](frumentarii/04_embodiment.md) | An intervention can both do useful work and separate response hypotheses. Distinct body descriptions can imply the same next action. | Keep competing joint explanations until observations separate them. Measure whether identifying the difference helps finish a goal. |
| [05 · JEPA for decisions](frumentarii/05_jepa_control.md) | In the direct CNC case, normalized alternatives compete strongly. Matching 1,503,915 raw cycles still leaves the preparation of the learning tables unresolved. | Supply only available inputs. Test physical decisions and simple estimators under the same budgets. |
| [06 · JEPA foundations](frumentarii/06_jepa_foundations.md) | A robot learner can be given differences of achieved poses. A good forecast with that conditioning says little about a proposal before it is executed. | Split the proposed change from the realized change. Withhold future measurements. Test for candidate sensitivity. |
| [07 · Spatial and tactile representations](frumentarii/07_jepa_spatial.md) | A local feature can be erased by masking, pooling or the resolution of the sensor. | Deliberately put a small protected feature at risk. Keep a direct check at the specified resolution. |
| [08 · JEPA objectives](frumentarii/08_jepa_objectives.md) | Diverse embeddings can vary with the body or specimen while ignoring the change that matters within a specimen. | Inspect conditional variation and decision loss with the latent objective removed. Keep targets available only at training time. |
| [09 · Inspection records](frumentarii/09_measurement.md) | The box has 20 machining records and 19 first-article serials in a different order. A cover characteristic has a missing association. | Make the observation answer a specific question on a specific instance at a specific step. Stop on conflict. Never silently join by row. |
| [10 · Choosing a measurement](frumentarii/10_sensing.md) | A sampling policy can look good at the points it selected while missing the only large error. | Compare adaptive and fixed policies on a complete recorded catalogue. Report how much error escaped detection, in micrometres. |

Three kinds of truth survive this review. A drawing specifies what should remain. A physical measurement constrains what exists at a particular place and time. A simulation predicts what would follow from an action under assumptions. Store all three separately. Use the disagreement to decide what to observe next.

## Where the control plane begins

Consider two questions at one moment in a cut.

*Which parts of this surface could still be too high?* A set of possible stock states answers in physical coordinates. An average of two plausible surfaces may be a surface that neither body can produce. For the first tool, carrying all surviving explanations is cheap.

*Which unresolved difference should I attend to first?* This is where a learned predictive representation might pay for itself. It might select observations, allocate detailed simulation to a hard contact or rank feasible local changes. An action-conditioned predictor is only one possible implementation. A direct estimate, a Gaussian process and a small explicit search each have cases where they should win.

In [LeCun's architecture](https://openreview.net/pdf?id=BZ5a1r-kVsf), the cost and actor have work of their own. [V-JEPA 2](https://arxiv.org/abs/2506.09985v1) illustrates how prediction can support planning. [The machining preprint](https://arxiv.org/abs/2609.16071v2) gives us industrial observations and concrete baselines. None supplies evidence that proximity to a goal embedding can certify a one-sided tolerance. Treat JEPA as a **candidate for a particular decision**. Keep the tool functional when the learner is absent. Account separately for usefulness of the observations, the attention rule, the representation and the admission rule.

## Three experiments and the limits of each

1. **A body hidden inside a material-removal process.** Start with a known blank. Compare a tool that retains and actively refines a set of possible bodies with a passive estimator, a repeated command, an unconditioned prediction and privileged knowledge of the body. Score remaining work, lost material, stop causes, actions and final observed conformance separately. Demonstrate both a consequential distinction and an unresolvable ambiguity. Simulated responses let us examine both branches of a fork. A passing result says nothing quantitative about an actual cutting force or a real tool radius.
2. **Real recorded measurements with limited attention.** On [Uhlich et al.](https://doi.org/10.17632/smyg6cfwpk.1), learn with Pocket A, score each untouched Pocket B specimen and reveal only chosen outcomes. Compare the same predictor with a learned joint-embedding target, raw auxiliaries and no auxiliary. Add a strong conventional estimate updated by each reading. All methods can fail. The target is a consequential observation among the offered sites after machining. The record does not say how a different cut would have turned out.
3. **A physical check on transfer.** In the NIST records, compare a response carried across setups with one updated after a small number of new observations. Preserve machine and pass boundaries. Explicitly exclude ambiguous duplicates and show sensitivity to segmentation. This is a retrospective test of memory and the limits of nominally matched conditions. A new measured process response is still a long way from an independently measured final part.

The first two experiments deliberately use different evidence. Their common principle is to hold back the result until the tool asks a question, observe how the next choice changes and score a physical consequence outside the learner. Avoid claiming a single trained policy spans those domains.

## What would change our minds

A simple response estimator that wins on a new body is a good reason to keep it. A latent predictor that learns structure yet leaves decisions unchanged is a useful diagnostic. A consistently better sensing policy could earn a narrow role even if it is a poor account of geometry. An unmodeled body that destroys a feature before producing a contradictory reading is a reason to challenge the prior and the available sensing, even if the simulator passes every in-model case.

The most valuable [missing record](../SHOPPING_LIST.md) follows one object across measured blank, proposed intervention, realized motion, process observation, independent intermediate measurement, revised decision and final inspection. Repeated starts with controlled changes would let us distinguish adaptation from a fortunate initial guess. Until then the design should make it easy to replace the body, the sensor or the learning rule independently and discover where an apparent result disappears.

## After the first comparisons

The [inspection trial](../docs/results/pockets.md) showed why changing the ranking is a weak test. Raising one observation by 10 µm changed the joint learner's ranking in all 30 specimen–seed cases, its next choice in seven. The raw-patch control found larger errors after eight probes on every held-out specimen mean. The [finite tool](../docs/results/body.md) gave us the missing alternative outcomes. A dedicated measurement let two tools with identical first sensor readings choose different successful actions. A stale body estimate could give the right center reading on a damaged part. These outcomes motivated four more studies.

| New evidence | Implication |
| --- | --- |
| [11 · Value equivalence](frumentarii/11_value_equivalence.md) constructs two goals with the same prior, budget, total work, immediate gain and probe entropy. Their best first actions differ. A pure probe leaves the expected posterior probability at its prior even if it resolves the uncertainty. | Score what can be achieved after the observation. Compare branch-conditioned prediction of the updated belief with raw targets and a branch-blind conditional mean. |
| [12 · Contingent control](frumentarii/12_contingent.md) enumerates legal openings on one cross. A smaller depth can finish all eight bodies in two moves. Maximizing immediate removal finishes six. | Optimize the continuation once per reading group. A planner with free access to the actual body cannot supply the training label. |
| [13 · Memory](frumentarii/13_memory.md) extends the two circular supports to 256 possible footprints. A single added point can escape the existing witness. | The claim of zero protected loss has a support assumption and a time limit. Test the assumption outside the acting model. |
| [14 · Ranking](frumentarii/14_ranking.md) shows that the better squared-error estimate can discard both optimal actions. | Give a ranker a limited number of continuations to expand. Measure the loss against exhaustive search and include tied optima. Account for physical and computational costs separately. |

A narrow next role for a co-processor is to **allocate exact calculations** while deciding between a probe, useful work and a cut that reveals how the body behaves. Keep the learned preference removable. The same evaluator can then price what the exact rules already get right and what the predictor adds.

## After measuring the cost of search

The [intervention results](../docs/results/interventions.md) changed which scarcity looks most important. An explicit two-opening rule recovered every attainable declaration on the original test catalogue. Joint trailed the direct value learner in all five paired runs. Giving the exact planner a better understanding of its own body had a much larger effect on which finishes were attainable. How can the tool acquire the relevant knowledge before it needs to act?

[Study 15](frumentarii/15_rule_limits.md) ranks every binary partition of the eight bodies. Remembering the radius wins on both folds. A partly worked surface gives a different answer. A deeper endpoint can hide different responses at the edge, so remembering the radius alone still leaves the hand rule choosing a bad opening. [Study 16](frumentarii/16_experience.md) distinguishes keeping a fact from keeping the underlying evidence available for a later question. It reads the new work on cross-episode JEPA memory against explicit estimation and adaptive planning.

[Study 17](frumentarii/17_contact.md) tests prior measurements on actual parts. A past width can beat a nominal tool diameter and still lose to a measured one. In one wear series a prior change across other tools helped more than retaining just the last diameter. Measuring can itself require removing and remounting the tool. A record must say when it was available and what changed during its acquisition.

The point of [study 18](frumentarii/18_two_pieces.md) is a choice the tool itself must make. When one job can no longer be completed, the tool can still use its last interaction to learn how to finish the following job. Charge both pieces to the policy. Change the next tolerance and test whether the current diagnostic remains worth buying. Give both learned and explicit methods the same rights to the history and separately challenge the premise that the body has stayed the same.

## What the two-piece result changes

[The experiment](../docs/results/experience.md) separates four benefits. Keeping every explanation consistent with the previous job gained 370,546 accepted pieces over forgetting everything. Pricing the next job with 255 fitted averages gained another 1,676,970. Replacing the fitted mix with the actual comparison mix in hindsight gained 166. Knowing the exact next goal on the first piece gained a further 7,220. Each policy had 8,294,400 simulated pieces, half on each side of the change of blank.

The fitted policy identified its body completely on 86.60% of the first pieces. Knowing which job came next reduced that to 59.62% while improving outcomes. Information that leaves the next choice unchanged can have a real acquisition cost. This suggests testing a forecast of the value of an observation. A candidate has to compete with the fitted table and any cheap rule that can determine which distinctions the next shape needs.

This value has a premise. Under a false assumption of an unchanged body, half of the 17,280 radius-only substitutions damaged a piece. Every such loss was silent. A model can learn an accurate fact and then use it outside its lifetime. Evidence about what has changed at a boundary belongs with the decision to reuse it.

## What the next job needs to tell the present one

For any possible set of bodies, compare the number of declarations a completely informed tool could earn on B with the number it can earn while those bodies are still indistinguishable. The difference is the cost of uncertainty. Every A plan ends in a partition of the bodies. Add those costs over its leaves and subtract them from its A declarations. This gives exactly the ordering for total declarations. [Study 20](frumentarii/20_future_control.md) identifies twelve independent contrasts for the current two-action menus. The exchange rate matters. Ranking two future costs correctly can still trade away too much present work.

For choosing just one plan that maximizes declarations, the familiar catalogue makes the question easier. A [three-bit description of B](frumentarii/19_prices.md) can distinguish seven messages. With A fixed at any one of the 720 comparison goals, this suffices to attain the optimum for all 720 possible B goals. If the description must be made from B alone, seven are necessary. This compresses advance knowledge of a job. It says nothing about how many bits of physical experience should persist. The rule is retrospective. It gives up some independent survey passes, and two local limits defeat its natural extension. Test a predictive model on truly new combinations of binding limits and contacts. Charge what it takes to acquire labels.

There is a corresponding warning from [measured workpieces](frumentarii/21_measured_value.md). A useful observation can be useful for several goals at once. In the repeated-condition study only 10 of 946 pairs strictly changed the preferred query. On the chronological data a different screening rule changed even the sign of the gain. The deadline matters as much as prediction quality when the next piece is already starting.

## A test that can separate two representations

Moving an optional depth limit across a patch leaves the amount of required work and the distribution of limits unchanged. Place it where a promising stroke must go. The tool may now have to resolve how its body responds **before it gets to that piece**. [Study 22](frumentarii/22_unseen.md) proposes four such siblings, together with a test on families of new shapes. A comparison that blurs location should fail on the hand example.

The useful effect can be invisible in the next sensor reading. Cross the moved limit with a change in the first contact, then ask what the tool would still be able to do. In [study 23](frumentarii/23_representation.md), reading and signed clearance give zero interaction while admissibility changes. A joint predictive objective could learn that distinction. Compare it to learning the effect directly and to explicit footprint geometry. Pay for every extra simulation query. The test is how much additional work the trained tool actually gets right.

## What survives contact with the next drawing?

[Study 24](frumentarii/24_bandwidth.md) and [the new drawing trial](../docs/results/advance.md) separated the value of a message limit from the ability to predict a useful message. The best common price code recovered almost all the possible gain. A predictor given contact geometry recovered **98.75%** of the available improvement over the best blind choice. A learned joint embedding recovered **9.91%**. The cheap representation mattered. To see which predictions actually change a decision, [edit a drawing](../docs/WORKBENCH_RUN.md) and watch the first piece.

One experiment in [Study 25](frumentarii/25_counterfactual.md) made the tool abandon five certifiable pieces in response to a harmless relaxation. [Studies 26](frumentarii/26_effective_limits.md) and [28](frumentarii/28_reachable_contact.md) give the remedy and its limits. At fixed possible footprints replace each ceiling by the lowest value preserving all the admissible cuts. In [6,121,816 equivalent edits](../docs/results/effective.md), the unmodified joint predictor changed 16,243 messages. The reduced input changed none. A sharp ceiling can still matter under an unmodeled change of body.

### Predict the mark that survives

A catalogue of fresh strokes loses information about what the next point sensor can reveal. [Studies 27](frumentarii/27_capabilities.md), [29](frumentarii/29_which_questions.md) and [31](frumentarii/31_one_more_stroke.md) show how. A trace of an earlier action can remain under a later, shallower one. Moving where the point lands can change which bodies the tool will be able to separate. [Study 32](frumentarii/32_contact_signatures.md) checks which contact relations suffice. [Studies 33](frumentarii/33_stencils.md), [34](frumentarii/34_forecasting_marks.md) and [35](frumentarii/35_unseen_relations.md) separate a new drawing from a genuinely unfamiliar contact.

[Study 36](frumentarii/36_calibration.md) trades known geometry for paid calibration. In [the resulting comparison](../docs/results/marks.md) an explicit calibrated predictor recovered 96.1% of the available improvement on the unfamiliar relations. A wide model recovered 93.1%. The joint embedding lost to the best blind planner. [Study 38](frumentarii/38_latent_marks.md) locates a representation whose distance improves as the depth error grows. The information outside a proposed local view matters too, as [Study 39](frumentarii/39_field_of_view.md) shows.

In [Study 40](frumentarii/40_one_answer.md) a single reply restored to the correct depth recovered two declarations. So did an impossible zero. Both distinguish the same two responses. A second example recovered 767 declarations while losing 760 physical passes. [Change the answer yourself](../docs/ANSWER_RUN.md). Count what actually passes independently of what the evidence entitles the tool to claim.

## When to pay for another observation

[Study 30](frumentarii/30_contact_measurements.md) connects earlier force measurements to later finish. The margin of a direct finish reading over the best force axis depended on one later measurement. Check sensitivity to the experimental unit and to the choices that exist at the moment of decision. In [Study 37](frumentarii/37_witness_age.md), a clock beat a direct probe indication for choosing when to renew an old laser reading. Joining by a timestamp alone could admit evidence more than 24 minutes early.

We [issued choices on a later schedule](../docs/results/drift/README.md) before reading the outcomes. Of 66 new probe results purchased, nine changed the tool's decision, all in favor of verification. [Seven helped](../docs/results/drift.md). Paying 0.25 per result left a small gain against the matched predictor using old readings, a loss against always verifying and a reversal against the matched predictor on a second elevation measured later. In August even perfect selection between the two available responses would have lost. Assess the opportunity in the observation, the quality of the response to it and the value of deciding in advance when to acquire it separately.

## The stock itself can hold evidence

A cut into the product can expose information that would otherwise cost another blank. [Study 41](frumentarii/41_product_or_witness.md) compares the two. [Study 42](frumentarii/42_measurement_transfer.md) reaches the same final surface through different histories of what can be learned. Two pieces with the same remaining work and uncertainty still call for different points to inspect in [Study 43](frumentarii/43_remembered_work.md). The tool needs to know where a useful mark can still be found.

On several pieces in succession an observation can cost more than it is worth to the piece under the sensor. [Study 44](frumentarii/44_joint_observations.md) prices the benefit to the other pieces. When the tool has freedom to return, a failed piece can be worth keeping as a source of evidence. On another drawing in [Study 45](frumentarii/45_parked_work.md) all the pieces are individually worth attempting. Keeping two unfinished saves expected effort on one of them. The price of a return can erase the advantage. [Study 46](frumentarii/46_two_piece_memory.md) finds a deeper ambiguity. Knowing the exact distribution of the next body can still leave the best experiment undecided. Compare a forecast of observations on **different pieces together** with the smallest explicit memory that solves the same problem.

## What one piece tells us about another

Two tools have spent 99 and earned 112. Each knows the same distribution of every action on either of two remaining pieces considered alone. One should pay to inspect a piece. The other should treat both straight away. [Study 47](frumentarii/47_four_jobs.md) shows why. The likelihood of finishing **both** without another stroke differs. The tool needs the expected value of a decision after a possible reply.

That quantity may not be identifiable from the available experience. [Study 48](frumentarii/48_paid_prefixes.md) gives indistinguishable training records even with complete two-piece surveys. [Study 49](frumentarii/49_joint_targets.md) connects a finite joint embedding to correspondence analysis. Compare it with a single-reply model that recalculates its predictions after each possible answer. [Study 50](frumentarii/50_fourth_answer.md) finds a branch where ordinary production is already buying the necessary evidence. A theoretical advantage of a special calibration set can be smaller than its acquisition cost.

[Study 51](frumentarii/51_west_first.md) gives many instances where a check costs more than it is worth to the piece under the sensor. Replanning with just one informative reply in mind comes remarkably close to optimum. [Study 52](frumentarii/52_piston_rods.md) identifies an opportunity to test an inspection decision on groups of four machined rods. There we can vary the order of looking at recorded measurements after production. We cannot infer what different cutting actions would have produced from that archive.
