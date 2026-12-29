# 04 · How a tool learns what it can do

**The intervention that changes the next decision is the unit of evidence.** Change reach, compliance or the sensing channel while leaving the requested surface fixed. Give the same tool different stock. Withhold an observation. See whether the tool notices the right change and acts on it.

The [source ledger](../manifests/04_embodiment.tsv) identifies the editions and complete reference archives. Numbers below refer to its first column. These are readings and proposed experiments. No hardware experiments were performed here.

## What must be learned

| Quantity | Example of ambiguity | Experiment that can resolve it |
| --- | --- | --- |
| Body | A deeper witness mark could result from a longer edge or a shifted datum. | Observe an independent reference, or carry their combined offset without claiming to have separated it. |
| Material interaction | The same engagement leaves different residual heights when the stock or tool flexes. | Repeat across engagements with a common reference. Score a held-out engagement, including the sign of the miss. |
| Channel | Sensor bias can look exactly like a change in material. | Give the observer a second modality or a datum observation. Without it, demand an explicit set of compatible explanations. |
| Workpiece | A command can be accepted without touching anything. | Sense the affected region. Retain the prior state elsewhere only under an explicit locality assumption. |

[Bongard, Zykov and Lipson](https://meclab.w3.uvm.edu/papers/2006_Science_Bongard.pdf) (4001, Fig. 1–2) interleave model search, selection of an action on which models disagree and use of the resulting model for a task. A milling analogue needs to limit **which** disagreement is worth resolving. A witness cut on the finished edge can reveal the body and destroy the job. Restrict experiments to opportunities with enough sacrificial stock or use a measurement. [Kwiatkowski and Lipson](https://papers.creativemachineslab.com/2019%20-%20Task-agnostic%20self-modeling%20machines.pdf) (4002, open and closed loop tasks) motivate learning a response reusable across goals. A useful control is to retain what the tool learned across a goal switch, then change the body while keeping the goal.

[Chen et al.](https://arxiv.org/abs/2111.06389v2) (4003, *Damage Identification and Recovery*) model the occupied body throughout space. In their [implementation](https://github.com/BoyuanChen/visual-selfmodeling/blob/67b6df654f12c6ad8cc3778eabe217bbe9ef915c/models.py#L85-L116) (4101), the signed-distance loss can supervise the surface, off-surface behavior, normals and gradient norm. This is stronger than observing a tip alone for reach and exclusion. Calibration and coverage of the training views remain part of the hypothesis. Separately represent the removing edge, other body surfaces and the observed workpiece. A signed distance predicting clearance at a few samples cannot certify clearance between samples.

[RMA](https://arxiv.org/abs/2107.04034v1) (4005, §III) uses privileged simulation information to train a base policy and learns to infer a surrogate context from recent experience. [In-context identification](https://arxiv.org/abs/2606.26025v3) (4030) and [INSIDE](https://arxiv.org/abs/2612.24804v1) (4031, Fig. 1) suggest two important controls. Remove all body identifiers from the learner. Change observation mappings separately from physical effects. A short context that predicts a training fixture's name is of little use on a new fixture.

## Dual control under irreversible change

In [Parsi, Iannelli and Smith](https://arxiv.org/abs/2003.14120v2) (4025, §§II–IV) feasible actions respect bounded uncertainty. A second prediction estimates the future value of shrinking that uncertainty. Their linear dynamics, affine parameterization and bounded disturbances matter. A gouge is irreversible, contact is nonlinear and the bounds may be wrong. Their guarantees do not transfer. The separation of responsibilities is valuable.

For a finite candidate set, keep every body hypothesis still consistent with the observations and their error bounds. For each offered intervention, ask three questions.

1. Does **any** remaining hypothesis predict damage to material that must stay? If so, remove the intervention from consideration.
2. Do the possible readings lead to different future decisions? Information gain without a consequential change may be wasted effort. Include a passive estimator and a simple repeated-action baseline.
3. Is every possible outcome still recoverable within the task constraints? Local clearance alone need not imply this. Where recovery cannot be checked, say what remains unproved.

Reconcile each observation with prior predictions. An empty set signals incompatible assumptions. Never silently choose the nearest hypothesis and certify the result. A point common to two predicted measurement intervals cannot identify either body. Accept completion only from **observed** evidence at the claimed resolution. The result can remain undecidable after a budget is exhausted.

[Sampling from an ensemble](https://arxiv.org/abs/1805.12114v2) (4014, §§4–5) and [path integral control with uncertain parameters](https://arxiv.org/abs/2006.03106v1) (4033) give ranking alternatives. The [PETS controller](https://github.com/kchua/handful-of-trials/blob/77fd8802cc30b7683f0227c90527b5414c0df34c/dmbrl/controllers/MPC.py) (4107) separates proposal and prediction and can reoptimize after a prefix. A sampled average can miss the only branch that destroys a surface. [DINO-WM](https://github.com/gaoyuezhou/dino_wm/blob/0a9492fa12044b852ae9e001cc74604b79c8bb0c/planning/mpc.py#L72-L125) (4106) re-evaluates accumulated actions from initial conditions. That is a simulator privilege. A physical tool has a single realized history. [TD-MPC2](https://github.com/nicklashansen/tdmpc2/blob/332f19e4aba4bffe2dc736f45ea7f7bdc585903a/tdmpc2/common/world_model.py) (4105) adds reward, value, policy and optional termination estimates. A scalar score could trade a small overcut for a shorter cycle. Keep the reject condition independent of that trade.

## The machining literature already contains part of this loop

- [Dittrich et al.](https://wydawnictwo.not.pl/2019JOM/V1/3_DITTRICH.pdf) (4021, pp. 34–36, Figs. 8–10) tie actual axis motion to a dexel simulation, match local engagement to deviations measured by an on-machine probe and adapt future tool paths. They evaluate transfer from pocket A to B. The [measurements](https://data.mendeley.com/datasets/smyg6cfwpk/1) therefore support a post-process inspection replay. Treat simulated engagement as contingent on the observed process. It is unavailable at the start of an unexecuted job. A measured deviation in those rows is neither a complete surface nor the counterfactual effect of another cut.
- [Bergmann and Reimer](https://doi.org/10.1016/j.cirp.2021.04.086) (4022, Fig. 3 and conclusions) describe learning productive stable regions during milling. Exploration includes unstable observations. Do not copy this exploration rule onto a workpiece where an excursion is unacceptable. A simulator can deliberately exercise those cases.
- [DiSECt](https://arxiv.org/abs/2203.10263v1) (4011) fits a deformable cutting simulation. Its [parameter inference example](https://github.com/NVlabs/DiSECt/blob/ff90165070335bb8033000373d2d20c6aac13edd/examples/parameter_inference.py#L64-L91) (4103) optimizes force-history error. The inserted springs at a predefined plane are specific to that model. A force fit alone cannot determine which spatial material was removed.
- [Robotic wood carving](https://doi.org/10.3389/frobt.2025.1569476) (4024) shows what demonstrations can contribute to the repertoire of actions. Evaluate a proposed action on the resulting work, including untouched stock and lost features. Fidelity to the demonstrator answers a different question.

[Denkena, Bergmann and Stiehl](https://doi.org/10.1016/j.procir.2023.06.034) (4036, §§3.3–3.4, Figs. 7–8) tested identical instructions on different machines. They observed timing discrepancies of seconds over a whole part. After segmentation, milling start varied by 25 ms on average between machines and by 17 ms within individual machines. Segmentation, acquisition and controller cycles also affect the alignment. For a model of body change, keep a clock error as a possible explanation. The two averages cannot apportion the residual between physical response and measurement error.

[Grewe et al.](https://arxiv.org/abs/2607.07863v1) (4034, §7) study a different removal process, abrasive waterjet milling. On 155 examples their Gaussian process varied more with the curation hypothesis than the learners varied at fixed curation. Their nominal 90% intervals covered 86% for a standalone GP and 74% for a hybrid residual model that left the uncertainty of its physical component out. Keep the segmentation choice visible in the force trial. Treat spread in the sensing comparison as a ranking device until measured coverage supports a stronger claim.

## What would change the design

Test whether a measurement changes the next intervention, whether a second goal benefits from memory of the first, and whether a conflicting reading stops the process. Give a learned policy, a simple adaptive law and a feedback-only rule identical observations and action budgets. Report incomplete work and physical violations separately. If a body parameter cannot be identified, a sufficiently narrow bound on the **effect** may still suffice.

Missing from these sources is a joined measurement of body change, full surface before and after each local interaction, synchronized process signals, independent metrology and repeated interventions under randomized conditions. Full-body vision, knife cutting, walking and machining are separate bodies of evidence. None alone validates that joint model.
