# What the first piece taught the tool

A tool making one piece at a time kept the evidence it gathered and earned **1,473,586 accepted pieces**. Valuing the next job while working on the first earned **3,157,942**. Almost all of that improvement was available before the tool knew what the next job would be.

These are results of the [two-piece experiment](../EXPERIENCE.md) on a finite simulator. A trial starts with an unfamiliar body, two fresh blanks and two actions per blank. Both jobs count. The tool can cut or measure. An accepted piece needs both a declaration by the tool and a passing independent survey. Eight bodies and 518,400 ordered pairs of goals give **8,294,400 pieces per policy**. The repeated cases share bodies and shapes. They describe a catalogue exactly and provide no sample of real production rates.

[![Investigate a pair of trials in the offline replay](experience/learn.png)](experience/pairs.html)

[Download the replay](https://raw.githubusercontent.com/antimeme-ai/CAM_CoProcessor/main/docs/results/experience/pairs.html) and open it locally in a recent browser. Try **A · 1**. The first reading of 2 leaves four explanations. Inspect the site at (12,2). Its possible depths are 0 and 2, even though the depth under the reading marker is certain. Switch between **Tool estimate** and **Actual**. Only the evaluator can see the latter. The [run guide](../EXPERIENCE_RUN.md#rebuild-the-offline-replay) explains how to reproduce this file.

## One observation, two different questions

Try [the recorded examples](experience/examples.txt) or run these from a checkout.

```sh
cargo build --release --bin cam-life
target/release/cam-life demo
target/release/cam-life trace 901 912 2
target/release/cam-life trace 901 1102 2
```

Both traces start on 901. The tool makes a mark on the work patch at 3. It reads 2. Four bodies could have made this mark. What should the tool learn with its one remaining action?

- If the next goal is **912**, the tool measures the edge of this mark. It learns the radius. The mark is narrow on body 2, which makes the next piece's sweep admissible. A wider tool would need a different stroke.
- If the next goal is **1102**, the tool makes a second mark on the separate witness at 4. It learns which depth response produced the mark. On the next blank it can request 6 at both centers to reach 5. Either remaining radius can do that work.

Each question splits the four possibilities into two groups of two. The two answers have equal information content in bits. What matters to the tool is which actions the answer makes possible.

Now keep the first goal identical and tighten the next allowance by one unit, from **912 to 902**. The best **first** action changes. Spend both slots on the witness, give up the first piece and finish the second under all eight possible bodies. The easier allowance had let the tool work directly on the part while still learning what it needed.

| A → B | Opening on A | Declared A | Declared B | Passing surveys across both | Paid actions |
| --- | --- | ---: | ---: | ---: | ---: |
| 901 → 902 | Witness at 5 | 0 | 8 | 8 | 32 |
| 901 → 912 | Part at 3 | 1 | 8 | 9 | 32 |
| 901 → 1102 | Part at 3 | 1 | 8 | 10 | 32 |
| 1221 → 901 | Part at 14 | 4 | 6 | 10 | 26 |

Each row sums over the eight bodies. The [four measured prices](experience/demo.tsv) agree with the [tolerance calculation](../reviews/09_cross_search.md), [equal-sized split](../reviews/10_search.md) and [two-piece derivation](../../papers/frumentarii/18_two_pieces.md). On 1221, readings of 9 and 8 leave no way to finish the first piece. Only then does the tool use a slot to measure its radius. After 14 the tool must stop on the completed piece. After 13 it spends the slot finishing that piece.

## What paid for the improvement?

All policies use the same second-job search. They differ in what they did on the first piece and what they carried across the boundary. All valid stationary trials preserved every protected limit. Thus every declared piece in this table also passed.

| Policy | Accepted A | Accepted B | Total | Both accepted | Neither accepted |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reset | 551,520 | 551,520 | 1,103,040 | 97,972 | 3,142,132 |
| Keep radius when known | 551,520 | 673,020 | 1,224,540 | 152,404 | 3,074,664 |
| Carry every surviving explanation | 551,520 | 922,066 | 1,473,586 | 180,416 | 2,854,030 |
| Spend A entirely on a witness | 0 | 2,825,280 | 2,825,280 | 0 | 1,321,920 |
| Average future from 900 fitting goals | 542,880 | 2,607,676 | 3,150,556 | 189,996 | 1,186,640 |
| Best blind to B, in hindsight | 540,000 | 2,610,722 | 3,150,722 | 191,066 | 1,187,544 |
| Choose Carry or Witness knowing B | 448,768 | 2,603,440 | 3,052,208 | 135,268 | 1,230,260 |
| Plan both | 536,700 | 2,621,242 | **3,157,942** | 190,442 | 1,179,700 |
| Known body on both, privileged | 2,825,280 | 2,825,280 | 5,650,560 | 1,983,440 | 480,080 |

The [policy table](experience/policies.tsv) includes all costs. The [family totals](experience/families.tsv), [first-goal totals](experience/first.tsv), [matched trials](experience/trades.tsv) and [boundary masks](experience/masks.tsv) separate the effects.

**Keep what the work already revealed.** Carry gained 370,546 over Reset without changing any A choice. But the single-job policy learned the radius in only 233,280 of 4,147,200 trials. The three-message radius rule delivered narrow, wide or unknown 162, 162 and 5,436 times per B. It deliberately discarded other clues. Simply remembering a useful property cannot help if the tool seldom measures it.

**Choose work with the next piece in mind.** Average future gained 1,676,970 over Carry. Its entire prediction is a [table of 255 expected outcomes](experience/future.tsv) learned by averaging over the fitting goals for each possible surviving set. It recovered **99.56% of the gain** from Carry to Plan both. Its cost was 8,640 fewer A acceptances in exchange for 1,685,610 extra B acceptances. The policy never got to see which B was coming. Best blind uses the actual mix of B goals to price the same alternatives in hindsight. It changed the A decision tree only on goals 1186 and 1236, earning another 78 and 88 pieces respectively.

**Give the tool the next goal.** Plan both gained 7,220 over Best blind, or 0.087 percentage points of all pieces. It improved the total in 5,480 of 518,400 pairs after summing each over eight bodies. These improvements occur on 76 first goals. The other pairs tie on declarations. Effort, physical passes and the actions themselves can still differ. The exact next goal changed the opening on at least two possible B choices for 461 of the 720 first goals. It changed some part of the tree for 700. A different decision is weak evidence of a better outcome.

Across matched bodies Plan both gained on 10,643 trials and lost on 3,423 against Best blind. On 5,795 more it traded an A-only finish for a B-only finish. The opposite trade occurred 162 times. Best blind finished both pieces more often. Our objective counts all accepted pieces equally. A requirement to complete entire pairs would need its own objective.

**Use evidence from productive cuts.** Plan both earned 105,734 more than choosing the better of two complete strategies, Carry and Witness. The tool opened on a work patch in 508,084 of the 518,400 pairs. In 2,884,774 individual trials that opening was followed by a probe, and in 440 by a cut on the separate witness. Carry followed work with a probe only 233,280 times. The probe can buy the next piece even when it cannot earn a declaration now.

**Account for the price.** Plan both used 15,537,726 interactions including 3,007,594 probes. Carry used 15,358,468 including 652,996 probes. Average future used 15,612,004 including 3,708,756 probes. Plan both resolved the radius on 72.41% of first pieces and completely identified the body on 59.62%. Average future did so on 90.10% and 86.60%. It paid for more information while accepting slightly fewer pieces. Optional material removal across both jobs was 830,752,031 units for Plan both, 793,578,960 for Average future and 952,007,756 for Carry. These costs are available separately because they need not move together.

## Which fact does a new job need?

This separate comparison prescribes the same diagnosis on an unfinished earlier piece and charges it separately. The learning policy cannot use that earlier piece for production here. Spend one action on a witness at 5 and the other on its ring. Then use a new blank under one of three current protocols. Each column has 5,760 trials. The two paid starts spend one extra current interaction on a witness. All three have two interactions left for the decisions.

| Earlier fact retained | Blank | Paid dwell 5 | Paid dwell 7 | Total |
| --- | ---: | ---: | ---: | ---: |
| None | 766 | 1,344 | 1,302 | 3,412 |
| Lost depth | 860 | 1,344 | 1,344 | 3,548 |
| Gain | 984 | 1,344 | 1,302 | 3,630 |
| Gain and lost depth | 1,104 | 1,344 | 1,344 | 3,792 |
| Radius | 2,708 | 3,924 | 3,816 | **10,448** |
| Radius and lost depth | 3,046 | 3,924 | 3,924 | 10,894 |
| Radius and gain | 3,492 | 3,924 | 3,816 | 11,232 |
| All three | 3,924 | 3,924 | 3,924 | 11,772 |

Every count from the [prior subset analysis](../../papers/frumentarii/15_rule_limits.md) was recovered with actual paid histories. The two-opening rule matched Full on declarations for each property subset. On the fixed radius question Full still left 929 fewer units unfinished. The [complete table](experience/retention.tsv) contains all 127 fixed binary questions under both methods. On 69 of these questions the rule lost declarations to the unrestricted calculation.

Radius won uniquely among the fixed questions on 21,600 fitting trials with 13,392 declarations. The runner carried that same question forward. It also came first if selected in hindsight on the comparison fold. Its 10,448 acceptances recover 84.16% of the gap between no memory and full memory. The [witness transcripts](experience/witness.tsv) show how to acquire just this fact. Requesting 3 and retaining only whether the ring reading was positive gave the same decisions at 144 optional units per eight old pieces, down from 252. Both diagnoses require two actions, a survey and an unfinished earlier job. Forgetting the result of a paid witness gives the same current-piece outcome as skipping it entirely. Skipping it saves that old cost.

**Choosing a question later requires keeping richer evidence until then.** Selecting one question after seeing the goal earned 10,564. Waiting until the current protocol was known earned 10,594. Waiting for the actual reading also earned 10,594 while saving 88 current interactions. Distinct reading groups are disjoint, so a question chosen for the whole protocol can encode the best split within each group. The [chosen questions](experience/queries.tsv) can still differ by timing because ties go to the smallest ID. On 1130 a question fixed for the goal earned nine declarations across its three protocols. The later choices earned ten.

The last gain of 146 over a fixed radius bit requires keeping the record available and looking up the values for every possible split. It also comes with more work left on the unsuccessful pieces. Across all trials the late policy left 159,991 units, against 116,404 with the fixed radius bit. Questions were selected for declaration count alone. This is a reason to state the choice criterion alongside any claim of better retrieval.

## When a true observation becomes stale

We crossed all eight old bodies with all eight current bodies between blanks. The observer received a contract describing what could have changed. The evaluator labeled a contract valid if it included the actual transition. Every valid transition preserved the limits and produced zero false declarations. For example, with only radius guaranteed, any combination of gain and lost depth must be admitted.

| Assumed to persist | Valid trials | Accepted when valid | Invalid trials | Damaged when invalid | Damaged without conflict | False declarations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole body | 17,280 | 11,772 | 120,960 | 25,356 | 9,416 | 11,256 |
| Radius | 69,120 | 41,792 | 69,120 | 34,560 | 34,368 | 37,584 |
| Depth response | 34,560 | 7,584 | 103,680 | 9,360 | 0 | 8 |
| Nothing | 138,240 | 27,296 | 0 | — | — | — |

The denominators and kinds of change differ. This is an exhaustive challenge to each assumption. It gives no estimate of the probability of a real substitution.

For a **radius-only change under a stationary assumption**, 8,640 of 17,280 pieces lost protected stock. Every one of those losses was silent. There were 10,656 false declarations in this stratum. A declaration can be wrong because the footprint fell short or because it removed protected stock. The endpoint can still read as predicted in both cases.

Try `target/release/cam-life swap 1082 0 1 5`. The narrow footprint predicted two legal marks at depth 3. The actual wide body returned the expected 3 both times. The independent survey found 15 excess units at each mark. It was never visible to the acting tool. Permitting either radius while keeping the correct response gave two different centers, no excess and a verified declaration.

Even an informative contradiction can arrive too late. In the stationary comparison across *all* changes, 15,760 damaged trials first incurred excess on the very action producing the contradiction. A further 180 incurred loss earlier. The remaining 9,416 never contradicted the observer. The [strata](experience/expiry.tsv), [joint event counts](experience/events.tsv) and [full example histories](experience/examples.txt) preserve the distinction. These results concern changes between blanks. Widening a set on a new blank cannot restore already removed material.

## Limits and reproduction

The strongest effect here was learning through work. This experiment measured an explicit expected-value model and exhaustive search. It did not train a JEPA. A learned control component has to compete with the fitted table on the same histories. On this distribution a predictor given B has room for only 7,386 additional acceptances over the fitted table. A useful comparison must also measure computation and the cost of the questions. Shapes, the simulator and earlier subset counts were already familiar. These results give no evidence of transfer to a machine.

The [comparison code](https://github.com/antimeme-ai/CAM_CoProcessor/commit/1dba9057f10868629975fd18b35c95cb0cd7ef4f) was published before the full run. See the [run and column guide](../EXPERIENCE_RUN.md) to reproduce all 16 tables. On the first run with 22 CPU workers, constructing the 466,560 local states, searching, replaying and scoring questions took 151.162 s for fitting and 120.527 s for comparison. Reducing the 900 fitting goals to the fixed question and expectation table took 0.005 s. With the local solutions available, pricing the paired choices, executing the first trees and evaluating the paired outcomes took 1.076 s. The full command took 277.894 s including diagnostics, expiry and file output. A cached computation for a whole catalogue gives no estimate of a real-time control deadline.

An independent numerical reconstruction joined 3,499,200 single-piece transcripts and 34,680 first-piece records by goal, history, mask and actual body. It recovered the nine policy totals, all 518,400 paired rows, all family and first-goal totals, matched outcomes and delivered-mask counts for **37,324,800** policy trials. The earlier subset experiment agreed on both declaration totals, Full passes and the number of openings at every one of the 466,560 states. This checks accounting and implementation agreement. The [raw search review](../reviews/11_search.md) and [direct geometry and replay checks](../reviews/12_expiry.md) address the separate question of whether the simulator produced the right consequences on independently checked cases.

A second checkout of that public commit rebuilt and ran the study from scratch with 18 workers. It took 328.247 s. All 16 files were byte-identical to the first run, and all five [external numerical checks](../../tests/test_experience.py) passed again.
