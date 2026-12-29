# Intervention review · What can the scorer distinguish?

I checked [the design](../INTERVENTIONS.md) against the [finite law](../DESIGN_SPEC.md#2-hidden-body-experiment). The revisions resolve three material defects in the draft. The remaining choices below belong in the plan before any comparative scores are seen. These are deductions and test cases. I ran no fits.

## 1 · A probe could disappear during reduction

After the depth-7 calibration reads 4, the four weak bodies survive, spanning both losses and radii. A depth-1 dwell at (4,2) leaves every surface unchanged and reads 0 or 4. A probe there gives the same answer. The draft's cut-first tie order removed the only separating probe class from a ranker scanning probe flags. The same issue arises for depth-5 readings 2, 3 and 4 and depth-7 reading 6. This affects three quarters of the body mass in each dwell-only history.

The revised probe-first representative, mapping of original Dual and certificate requests, and Constant comparison resolve this. Test both actions explicitly. They must occupy one shortlist slot, with one probe charged if selected. Keep a distinct stroke changing optional material even when it yields the same partition. The equivalence test needs labeled successor stocks too.

## 2 · Identical inputs can hide a lost finish

Two fitting cases expose the original feature loss.

- Family 1, no B, s = 0, T = 7, blank. A depth-7 dwell at 12 returns 7, 6, 4 or 4 independent of radius. After 4, a request of 9 gives 7 or 6. A request of 10 gives 8 or 7. Increasing e from 0 to 1 changes attainable declarations from six to eight while preserving every first effect and reading. The revised tight-site fraction distinguishes these goals.
- Family 4, B right tip, s = 2, T = 6, e = 0, history 3 reading (5,0). The known narrow body needs sites 10, 16 and 22 on row 4. Depth-6 dwells at 11 and 21 each remove one third of W, return 6 and leave two sites spanning six cells. After 11 the remaining sites straddle protected material. After 21 the sweep from 11 to 15 finishes both. The old identical score inputs and successor summaries forced a tie on labels 0 and 1. The revised component fields separate them. Connected controls for the added geometric fact.

Keep feature collisions distinct from action aliases. A contradictory strict pair with identical score inputs has zero net score-parameter gradient. Yet another action can win outright. In the second example the sweep also works first. Report lost declarations under the tie rule separately from conflicting labels. As a ranker-only check, three identical feature rows with declaration counts (0,0,1) in canonical order must miss at width two even if the input rows arrive reversed.

## 3 · The teacher was unconstrained along the crucial direction

Every root in histories 0–2 has wide fraction ½. Adding δ to the corresponding input column and subtracting δ/2 from the encoder bias preserves all root activations. It shifts teacher preactivations by ±δ/2 after a radius-revealing probe. Detached targets alone cannot identify that column from those roots. Histories 3–4 expose both extremes during fitting. The revised Frozen comparison also tests whether moving targets improve on the initial projection.

Check 12 singleton, eight two-body, one four-body and one eight-body state per goal. Their fitting masses are 12, 16, 4 and 8 out of 40. Hold the primary denominator at 720 × 24 = 17,280 trials per seed. The two paid-ring controls use 11,520 separately. A gain restricted to singletons cannot establish that learning distinctions between possible readings improved action choice.

## 4 · Lock the training and inference boundaries

- Sample a state by physical mass. Average scalar losses over representatives inside it, and each auxiliary loss over readings with weights equal to group size divided by n. Average strict comparisons within each state. Give an all-tied state zero ranking contribution. Pooling pairs globally overweights large catalogues.
- Shuffle entire bundles of reading, successor and branch mass among representatives of the same state, preserving scalar labels. Record unchanged bundles. Blind tests the reading input separately. Freeze the teacher throughout a gradient check and update its moving average only after the student step.
- Permute or replace stored branch targets and continuation labels while holding the public vectors fixed. Scores and the selected shortlist must be identical. Evaluate the winning continuation only after fixing that shortlist. Use the same frozen scorer in the independent replay. A passing result supports a training objective for this bounded search. The deployed student never supplies an observation or executes a learned transition.
