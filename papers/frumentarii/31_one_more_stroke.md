# 31 · Can a recorded stroke be reused after a different start?

A tool trying to save computation might remember a good second stroke by the job, the first reading and the surviving set of bodies. **I found 247 cases where a real second action from such a record would exceed the limits after another first action.** The current tool checks every compatible stock before paying for the move. Keep that check even when using a physical example retrieved from the same job.

## The same two observations conceal a different piece

Use [job 4332](../../src/bin/cam-advance/goals.rs). The required sites in order are (12,2), (10,4) and (13,5), each to depth 3. Start with all eight bodies possible. Issue one of these two openings at requested depth 4. In both cases the sensor ends at (12,4), reads 3 and leaves mask 34, bodies 2 and 6. The bodies differ in radius. Both give up one unit on fresh contact.

| First stroke | Body | Depths at the required sites | Total depth removed | Remaining work |
| --- | ---: | --- | ---: | ---: |
| 2545 from (12,3) to (12,4) | 2 | 3, 0, 0 | 24 | 6 |
| 2682 from (11,4) to (12,4) | 2 | 0, 3, 0 | 24 | 6 |
| Either | 6 | 3, 3, 3 | 54 | 0 |

Now issue 2683 from (11,4) to (13,4), also at 4. Both bodies read 3 again under both histories. All four executions conform to the limits. After 2545 both members finish and the tool knows this. After 2682 the narrow body still lacks the northern site. The wide one finishes but cannot declare. Knowing even the **per-body** sum of stock removed and the remaining work before the last move would leave the ambiguity intact. What matters here is which particular mark the next cut can complement.

## Reuse the whole plan

These actions come from **one** recorded plan, kind 0, partition 4752520 on job 4332. Open with 2545 and choose a different second command for each reading. Now replace the first command with 2682. Compare each branch before trying the borrowed move. For each compatible body the first reading, support, endpoint location and depth, total depth removed and remaining work all match.

| Reading | Bodies | Next request from the record | After 2545 | After 2682 |
| ---: | --- | ---: | --- | --- |
| 2 | 3, 4, 7, 8 | 4737 | Admitted, four readings of 4 | Inadmissible |
| 3 | 2, 6 | 2683 | Both read 3 and declare | Both read 3, neither can declare |
| 4 | 1, 5 | 1998 | Both read 4 and declare | Both read 4, neither can declare |

At 2, the four volumes are 16, 16, 36 and 36. Remaining work is 7, 7, 3 and 3. Request 4737 sweeps (11,4) to (12,4) at depth 7. The [integer law](../../src/geometry.rs) takes the minimum existing depth in the proposed footprint. That minimum is zero after 2545 and 2 after 2682. All ceilings here are 4. The four realized floors would be 4, 4, 4 and 4 in the first case but 5, 4, 5 and 4 in the second. Bodies 3 and 7 would lose eight and eighteen protected units. These are counterfactual losses. The [admission check](../../src/tool.rs) rejects the request after 2682.

At 3 and 4 even the two depths used by the next observation law agree at entry, the minimum in the footprint and the prior depth at its end. At 4 request 1998 covers the same segment as 2683 but asks for 3. Its final reading of 4 hides that the narrow body still has no mark at (12,2).

## Count the opportunity for error

I used the [original comparison bank](../../docs/ADVANCE_RUN.md), `compare/tracks.tsv`, on 576 A jobs. These are alternative policies of a simulator. No extra learned representation or new physical samples enter this audit.

1. Keep kind 0, one canonical tree per available partition, with a nonzero first request. Group rows by goal, y1 and m1. For each of the 8,503 groups collect distinct opening codes i and distinct recorded pairs (j,q) of opening and following action. Use one directed comparison per tuple (goal, y1, m1, i, j, q) with i different from j and q nonzero. This allows different original partitions within a group.
2. Start a fresh surface for each possible body in m1. Replay j and its q in that body. Check the conditioned first reading and that q was legal. Now start fresh again, replay i and check the same first reading. Exclude if all compatible bodies already finished. Reject q if any resulting floor would exceed a footprint limit. A probe cannot violate that test.
3. For the remaining comparisons run q. Compare second readings and physical passes body by body. In each history regroup by second reading and assign a declaration to every member of a group exactly when all its members pass. Keep one count per directed comparison even if multiple members differ. Compare total depth removed and remaining work before q separately for each body.
4. Requests 1–225 probe site (code − 1). For cuts divide code − 226 by 685. One plus the quotient is the requested depth, and the remainder is the zero-based path index in [the enumeration](../../scripts/advance/footprints.py). For body index h starting at zero, radius is 1 + ⌊h/4⌋, gain numerator is 3 − (⌊h/2⌋ mod 2), and loss is h mod 2. Use the same body through both requests and both histories.

There were **15,418** comparisons across 551 jobs. Of these 185 had already finished and 247 would fail admission. On the 14,986 remaining comparisons, 6,762 second reading vectors differed, 6,184 produced a different final partition, 1,570 had different pass vectors and 1,138 had different declaration vectors.

| Restrict the legal comparisons | Comparisons | Different pass vector | Different declaration vector | Jobs with different declarations |
| --- | ---: | ---: | ---: | ---: |
| No further restriction | 14,986 | 1,570 | 1,138 | 307 |
| Same second reading on every body | 8,224 | 506 | 448 | 203 |
| Also same initial remaining work and removed volume per body immediately before q | 499 | 7 | 7 | 4 |
| Also same depth at the next endpoint and same minimum inside its footprint | 289 | 6 | 6 | 3 |

In all seven cases with equal volume, work and second replies the transferred continuation loses two declarations. Even the final restriction leaves six failures, on 4332, 4460 and 4492. For probes use their single location for both depth checks. At 4763 replacing 4870 with 4743 and retaining 4736 gives the same totals before **and after** the second action, respectively (35, 91) and (56, 126) on bodies 1 and 5, with both readings 7 throughout. The old history allowed both declarations and the replacement allows neither. Among the 247 refused moves, 34 on 22 jobs have matching work and volume before the second action.

This count concerns choosing q by a weak state description. The tool has access to its own earlier request. It can recover the location of material from the full history or keep a record of what still needs to be done in each compatible world. The counts apply to these recorded alternatives with repeats removed. They are not frequencies of mistakes made by a deployed algorithm.

## What to learn from the new reference implementations

These [paper and source revisions](../manifests/29_which_questions.tsv) address planning on other tasks. The joins above are our diagnostic. We did not run the external systems on CAM.

- [Zhao et al., 29021, §4 and Appendix C](https://arxiv.org/abs/2612.09657v1) compile empirical transitions. In [29102, graph.py lines 103–167](https://github.com/fndrkanlayte/jepa_cts/blob/9e1a9f98ae549d5d6eaee80e9f6852a67409679d/code/src/graph.py#L103-L167) the neighbor graph uses a distance cutoff and weakly connected components. Within-episode records supply transitions. Multiple close steps can join two distant states. The [edge audit](https://github.com/fndrkanlayte/jepa_cts/blob/9e1a9f98ae549d5d6eaee80e9f6852a67409679d/code/src/analysis/edge_audit.py#L24-L64) compares a one-step forecast from a centroid to the destination centroid. For material removal, ask whether the old request still fits and whether it leaves the same ability to finish.
- [Jin et al., 29023, §§3.1–3.3](https://arxiv.org/abs/2612.21260v1) also consider new transitions between trajectories. [29101, planner lines 30–101](https://github.com/Zihan-Zoe/PreplayWM/blob/9ed4ab2ad5a4ee11cbf6ea4ae3beda4a3e47ca48/preplaywm/bvp_planner.py#L30-L101) retains recorded edges and proposes additional actions between nearby frames from different episodes. It clamps an inverse prediction and checks the normalized squared forward error. The default threshold is 0.25. At 4332 even *exact* final observations and a correct one-step sample predictor cannot establish the finish. A proposed transition must retain stock consequences separately.
- [Chen, 29017](https://arxiv.org/abs/2612.26987v1) constructs a case with a nonconstant representation and a loss of control information even at a global optimum. Read [29103, normalized theorem, lines 9–20](https://github.com/jsmy-CTH/why-jepa-can-fail/blob/cb374ec23ceb2db6fd827fa88c400dd51a0a979c/lean/LeWM36Result.lean#L9-L20) with its assumptions. The stated 99% and 1% concern a constructed process and class of objective. I inspected the statement without rebuilding the proof. A spread diagnostic alone cannot tell us whether a predicted alternative will leave the right physical evidence.
- [Ren et al., 29020, Tables 1–2](https://arxiv.org/abs/2611.35007v1) separate latent geometry from retained task content. Six-seed SVReg means of 90.4% on hard first-person U-maze and 62.9% on their harder Cube subset change to 95.6% and 81.9% with the slow variant. The relevant comparison here is within a fixed choice set on the same histories.
- [Hammer et al., 29025, Tables 1–2](https://arxiv.org/abs/2611.21882v1) test the effect of low precision on planning. In our own [near tie](../../docs/reviews/32_lab.md) even changing to ordinary single precision changes the selected action. Count changed branches as well as mean score error when moving a predictor onto another device.

A possible memory for fresh two-action work is the [pair of geometric relations in Study 27](27_capabilities.md#strongest-explicit-challenger), together with marker identities, contact limits and the surviving responses. Check the entire family of possible second queries against the explicit simulator. Only then measure whether a smaller learned representation preserves the decisions we care about.
