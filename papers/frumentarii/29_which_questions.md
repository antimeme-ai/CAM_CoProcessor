# 29 · Which questions reveal the value of the next contact?

**Two drawings give identical answers to all 2,928 entries of the training task proposed in [Study 27](27_capabilities.md). A tool that sends the same three bits for both must give up at least 48 declarations with the released dictionary.** One extra place to start a cut reveals the difference. It matters because of what the *next* sample can tell the tool.

These are constructed development cases in the [two-piece experiment](../../docs/ADVANCE.md). The first piece A and the next piece B start blank. Both encounter the same unknown body. Each piece permits two paid interactions. Before work starts, a forecast of B can send A one price code. A knows its own drawing and can act on its paid observations. Only the surviving set of bodies passes to B. B has its full drawing. An entire group with the same observations can declare completion only if **every** member meets the requirements. A survey can find a finished piece that the tool lacked evidence to declare.

## Three drawings

Use zero-based coordinates on the 25 × 9 grid. Each disc includes sites at squared distance at most four from its center. Begin with zero upper limits U, take the maximum of the following disc heights on overlaps, then set U at (17,4) to 2.

| Center | (4,4) | (11,4) | (14,4) | (15,4) |
| --- | ---: | ---: | ---: | ---: |
| Height | 7 | 3 | 5 | 3 |

Require depth 5 at (14,2) and 2 at (15,6). All other lower limits are zero.

- **Base** uses these limits.
- **Plus** adds one height-5 disc centered at (14,3), again taking the maximum. This raises exactly five sites, (14,1), (13,2), (15,2), (12,3) and (16,3).
- **Shifted** adds that disc to Base at (13,2) instead. The requirements remain fixed in all three drawings.

Call the high and low central dwell positions H = (14,4) and L = (15,4). The offset position is N = (14,3). Each body's radius is 1 or 2. A path's cap for that body is the smallest upper limit over its footprint. The [forward law](../../src/geometry.rs) uses the minimum previous depth m on that footprint, a request d, gain numerator g and loss ℓ.

    floor = m + ⌊g × max(0, d − m − ℓ) / 3⌋
    new depth at a touched site = max(previous depth, floor)
    reading = new depth at the last center

Bodies 1–4 have radius 1 and bodies 5–8 radius 2. Within each set, (g, ℓ) runs through (3,0), (3,1), (2,0), (2,1) in order. A mask uses bit 0 for body 1 and so on. Each set bit has equal weight. A cut requires the floor to fit every surviving body's cap. Preserve each body's own stock. A probe reads one site and uses an interaction.

## Why the original questions miss it

Study 27 asks first for H at 5 or L at 2. For every [handoff mask](../../scripts/advance/data.py) and possible first reply it asks what the opposite dwell can do at each depth 1–16. It records admission, average additional required work removed as a fraction of initial work, and the chance two independent survivors give different readings, 1 − Σ p(reading)². A rejection or mandatory stop contributes zeros.

H has narrow and wide caps (5,5) on all three drawings. L has (5,2). Their footprints, markers, endpoint locations and initial stock also agree. Therefore both orders produce identical first-reply groups and identical answers for every second request. There are 33 nonempty first-reply groups across the 21 masks with H first and 28 with L first. **61 × 16 × 3 = 2,928** entries match exactly, with 23 distinct vectors of length 48. The branch weights agree too. Recording each body's entire stock and terminal reply on just these two central paths would still miss the difference.

The collision concerns the **questions**. The forecast encoder in Study 27 also sees other path features and receives direct decision supervision. It could learn the missing distinction through those inputs. The released student with a joint embedding predictive objective (Joint) trained on [earlier questions](23_representation.md). No student has been trained here.

### Two starts with the same first answer

Take support 17, bodies 1 and 5. They differ only in radius. Both realize the requested depth on fresh contact. On Plus compare two first actions to 5, followed in each case by L to 2.

| First action | First reply | Last reply, narrow | Last reply, wide | Survey passes | Declarations |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dwell at N | 5 | 2 | 5 | 1 | 1 |
| Sweep N → H | 5 | 5 | 5 | 1 | 0 |

Both first contacts have cap 5 and cover the high marker at both radii. They remove identical amounts of required work. In the first row L lies at squared distance 2 from N. Only the wide mark contains L. In the second row L lies one step from H and both marks contain it. On the final dwell the floor is 2 in all four trials. Only the wide body reaches the low marker. With the sweep, both replies stay at 5 and the tool cannot tell which body finished.

On Base, N has caps (5,0). With support 17 only the dwell at H can supply the high depth to a wide body. The low contact must be either L or H → L, both ending at L inside both marks from H. In reverse order the high cut reads 5 on both. No first action can separate these two bodies on blank stock. No jointly admitted low cut reaches the low tip on the narrow body. Hence zero declarations.

### Full check over handoffs

Enumerate the 685 increasing horizontal or vertical paths of length 0–4 with centers in x = 2–22, y = 2–6, counting dwells once. The numbers with positive narrow/wide caps are 53/5, 61/7 and 79/14 on Base, Plus and Shifted. The only positive-cap footprint containing both markers is the wide sweep H → L with cap 2. Thus each successful body must meet one requirement per action. A probe, stop or zero first floor cannot contribute a declaration for that body. Keep failures in their actual reply group.

For each first path and depth 1–16 admitted on the whole incoming mask, partition by actual reading. In each resulting group independently maximize the number declared after a second legal path and depth, grouping again by actual reading. Add once per completed group its number of members. Sum the first groups and maximize over openings. The resulting counts per mask are

| Entering masks | Base | Plus | Shifted |
| --- | ---: | ---: | ---: |
| 1, 2, 4, 8, 16, 32, 64, 128 | 1 | 1 | 1 |
| 6, 12 | 2 | 2 | 2 |
| 96, 192 | 1 | 1 | 1 |
| 17, 34, 68, 102, 136, 196, 204, 238, 255 | 0 | 1 | 0 |

For a check on the nontrivial narrow counts, start with mask 6. Request 4 at (15,5). Replies 3 and 2 distinguish bodies 2 and 3. Request 6 and 8 respectively at N. Both reach 5. On mask 12 request 5 at (15,5), then 8 and 9 at N after replies 3 and 2 respectively.

Keeping dwells alone reproduces the full count vector on each drawing. Artificially setting the second minimum m to zero also preserves every count. Replacing the endpoint reading by the new floor erases **all nine** Plus gains. These checks apply to these examples only.

Base and Plus differ in a simpler feature too. At zero-based indices 2, 5, 8, 11 and 14 of the [98 attained-depth features](../../scripts/advance/footprints.py), common progress changes from zero to 1, 2, 3, 4 and 5 respectively. **Shifted and Plus agree on all 98 features and every central answer**, yet Shifted has Base's declaration vector. The extra high dwell on Shifted puts L at squared distance 8, outside both footprints. Their full fresh path multisets still differ. The [Near and Far pair](27_capabilities.md#a-collision-that-costs-a-decision) controls those multisets separately.

One geometric bit separates Plus from both other development cases. Find two dwells whose wide footprints can meet the high and low demands respectively. Does any such pair put the second sample inside the first wide footprint and outside its narrow footprint? Test this rule on new geometries before crediting a larger model.

## What the missing distinction costs on A

Use the [ordinary Advance comparison](../../docs/ADVANCE_RUN.md) with its 576 A jobs and eight bodies. Score one declaration per accepted piece. For an A tree t with D(t) declarations and terminal partition P(t), and the B counts d above, the total is

    V(t,B) = D(t) + Σ over S in P(t) of d(B,S).

Each leaf contributes **once**. Its count already includes its members. For each active price in the [released dictionary](../../docs/results/advance/311.bin), select the A tree before looking at the B counts. Use the [integer price rule and physical tie order](../../scripts/advance/data.py). Then score that tree on each drawing. The 4,032 selections yield

| B | 000 | 001 | 010 | 100 | 101 | 110 | 111 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base or Shifted | **5,076** | 5,015 | 4,906 | 2,378 | 3,386 | **5,076** | 4,913 |
| Plus | 5,363 | 5,276 | **5,450** | 4,273 | 4,595 | 5,402 | 5,365 |

**Dictionary comparison.** Score Base and Plus once each. The best single code per B, held fixed over all As, gives 10,526. The best common code 110 gives 10,478. Any deterministic selector receiving only the common answers loses at least **48**. The released [student](../../src/bin/cam-advance/student.rs) and [geometry hybrid](../../src/bin/cam-advance/lab/hybrid.rs) both send 010 twice for 10,356. On Base the hybrid ties 010 and 100 at an integer score of 2,996 and takes the smaller code. On Plus 010 wins outright. Different internal estimates can produce the same message.

**Unrestricted comparison.** Allow separate exact A plans for each B. The ceiling rises to 5,076 + 5,498 = **10,574**. Impose two different restrictions, each evaluated against this ceiling.

| Restriction | Total | Loss | A jobs losing one / two |
| --- | ---: | ---: | ---: |
| Same opening for both Bs, later choices may depend on B | 10,525 | **49** | 47 / 1 |
| Same whole contingent A tree for both Bs | 10,524 | **50** | 46 / 2 |

The same 48 of 576 As lose in both tests. On A4699 the separate optima 10 and 12 fall to 21 under common opening 2815 and 20 under a common tree. On A4827 both common bounds are 20 against 22 separate. On A3932 the optimal opening representatives are {2533, 2540, 2545, 2688} for Base and {3317, 4002} for Plus. Both common bounds are 20 against 9 + 12 separate. These are simulator identifiers.

To reproduce the comparisons, generate the `compare` bank with [the published command](../../docs/ADVANCE_RUN.md#reveal-the-held-outcomes-and-score). Use kind 0 of `a.tsv` for the best A tree per terminal partition, with group labels carried in the partition key. Each three-bit field of the partition key, low field first, identifies the group of the corresponding body. Gather all bits with the same label into one support mask. For a common tree maximize the sum of the two V values within A. For a common opening use `open.tsv`, maximize V separately for each B within each (A, opening), then add and maximize over openings. Count each opening class once. Using just the winning tree for each partition can hide a shared opening. The shared-opening test deliberately gives extra information after the opening and measures how early a distinction is necessary.

The two losses of 48 have different causes. Restriction to the fitted dictionary already costs 48 versus unrestricted separate planning. Collapsing the two jobs onto the best common dictionary entry costs another 48. Picking 010 for both costs an additional 122. The 49 and 50 above answer separate questions and must stay out of that sum.

## What the new papers change

The [source ledger](../manifests/29_which_questions.tsv) identifies the exact revisions. Page numbers below count from the first PDF page. The papers test other systems. The examples above are calculations under the CAM law.

### Choose separating tests before choosing a loss

[Sharma and Bhardwaj, 29001, 2612.32411v1, pp. 4–5, Algorithm 1 and Eqs. 2–3](https://arxiv.org/pdf/2612.32411v1#page=4) close a basis of future test rows under action and observation transitions of a supplied finite model. A positive-mass observation permits a normalized update. Their Appendix D, Theorem 6, p. 13 gives the useful test here. If two inputs coincide, every exactly decoded task must agree on them. Compare equalities separately at the raw features, question answers, learned representation and issued code. The current surface, remaining budget and body hypotheses all matter to the state. Certification and optimization still require the group calculations above.

[Chen, 29017, 2612.26987v1, §6.1, Theorem 6, p. 10](https://arxiv.org/pdf/2612.26987v1#page=10) gives a finite-state separation condition for a fixed scalar target. For a simple local check, ask whether N at 5 is admitted on mask 17. The answer is zero for Base and one for Plus. An equal-weight predictor forced to give a common answer has mean squared error at least 1/4. The central target permits zero error on both. Chen's §8.1 counterexample has a specific scalar objective and hidden transition law. It provides no failure theorem for a directly supervised CAM selector.

[Li et al., 29007, A²-JEPA, 2612.28528v1, pp. 5–9, Proposition 3.1, Eqs. 3–5 and Tables 1–2](https://arxiv.org/pdf/2612.28528v1#page=5) explain why a fixed-encoder predictor can fit observed actions while misranking alternatives along directions with little conditional action variation. For seven simulated manipulation tasks with the same planner, shifted-goal success averages 23.9% on demonstrations, 23.6% with inverse dynamics, 45.4% with varied actions and 71.9% with both. Their inverse head sees two encoded observations. A predicted observation already conditioned on the action could simply transmit its identity. For CAM, vary actions on the same virtual blank. Challenge a model with N and N → H, including their later samples. Preserve genuinely indistinguishable actions as ties.

### Keep the physical outcome attached to the same body

[Balestriero, LeCun and Varaku, 29010, 2611.24778v1, Proposition 2.1, Eq. 6 and Table 2, pp. 7, 10 and 19](https://arxiv.org/pdf/2611.24778v1#page=7) show why separate action marginals can miss which outcomes belong together. Their residual correction adds the difference between predicted means to a factual outcome. On Plus, suppose we observe the terminal reading 5 after N → H and L. Even perfect means over mask 17 give 5 + (3.5 − 5) = 3.5 for the alternative dwell and L. The alternative would give 2 for narrow and 5 for wide. The contrast depends on width. Contact and saturation violate key conditions of their smooth approximation. Preserve the same body within counterfactual trials and keep both possibilities alive when evidence cannot select between them.

[Nateghi, Wu and Nüske, 29006, 2612.42690v1, §2.1, pp. 3–4 and Eqs. 9–15, pp. 7–8](https://arxiv.org/pdf/2612.42690v1#page=3) preserve slow relaxation modes under reversible ergodic dynamics. A two-action removal process may merge histories permanently. Its useful rare event can be a single sample. Test that event directly.

### Measure how a representation changes the choice

[Feng et al., 29004, 2612.44217v1, §5, Fig. 5, p. 6 and §6, p. 7](https://arxiv.org/pdf/2612.44217v1#page=6) report a 0.97 post-event probe accuracy and a mean decoded search shift of −0.009 on 400 paired videos changing whether an agent saw a move. Even a predictor trained to respond showed a pooled steering effect about 1% of its natural response. Test actual input pairs and the resulting decisions alongside any probe.

[Wasinger, Götz and Castro, 29008, 2612.07580v1, pp. 3, 8 and 16, Table 2](https://arxiv.org/pdf/2612.07580v1#page=8) compare the same 300 candidate plans per episode against simulated results. Under a larger, slower agent, ranking correlation was 0.77 for encoded outcomes and −0.09 for predicted outcomes. Their test missed a hidden change in the center of mass. Here test all seven prices against physical V, then separate representation, score ordering and dictionary limits.

[Laitenberger, Haller and Akbik, 29002, 2612.34388v1, Eqs. 7–11, Tables 1, 4 and 7, pp. 4–7, 10 and 16](https://arxiv.org/pdf/2612.34388v1#page=5) introduce both backward prediction and backward subgoals. In Two-Room with the ordinary forward planner an added two-step forward objective reaches 52.3% versus 51.8% with bidirectional training (§4.4, p. 9). Backward search reaches 82.7%, versus 59.8% with the better expanded forward budget on the same model. Keep search fixed for a training claim. Even a perfect forward check cannot recover which of two previous marks at depths 1 and 2 preceded the same nominal depth-5 contact on one footprint with body 1.

## A discriminating next experiment

1. **Vary the questions.** Compare central questions with a fixed set also containing the offset dwell and sweep, in both orders with L. Include an explicit first-admission target. Ask on every drawing, including refusals. Weight hypothetical replies by branch mass only after admission. Holding the question fixed, swap drawings. Holding the drawing fixed, swap the first path. Keep the requested geometry identifiable. Hide any realized response until the corresponding virtual action. Reserve another endpoint relation as a probe. Keep the three worked drawings and their equivalent forms in development.
2. **Vary the target independently.** Compare the existing three statistics with exact conditional counts for (second reply 0–16, survey pass or fail), plus rejection and prior stop. Keep the work target in both. For n survivors divide the 36 counts by n. A final reply contributes its passes precisely when its fail count is zero. [Lee et al., 29005, RwR, 2612.36271v1, Eqs. 1–5, Fig. 4 and Table S4, pp. 3–5 and 13](https://arxiv.org/pdf/2612.36271v1#page=3) supervise an aggregation kernel directly and vary that kernel while holding the values and probe fixed. The useful analogy is testing the relation that an average can hide. For true frequencies P and predicted probabilities Q, KL(P ∥ Q) below 1/(2n²) in natural units suffices by Pinsker's inequality for every nQ entry to round to the exact count. Score recovery per question. Only the exact evaluator can certify completion.
3. **Vary training.** Keep direct score supervision in every arm. Compare Direct alone at equal updates and again at equal CPU. Compare direct prediction of the auxiliary labels (Raw), Raw with a bottleneck, frozen target embeddings and jointly learned targets (Joint). Give each predictive arm the same hypothetical labels, query weights and geometry. Include a direct probability head on the count target, extra central samples at equal budget, matched shuffles, and the explicit one-bit and exact two-contact controls. [Hasan and Tozal, 29003, 2612.41656v1, §6.2, Example 8 and Table 5, pp. 21–22](https://arxiv.org/pdf/2612.41656v1#page=21) show how shrinking a learned target can reduce squared error a hundredfold with unchanged normalized error. Report spread and normalized error within fixed questions, physical decoding, code regret and paid outcomes separately.
4. **Decide on new geometry.** Freeze whole shape families and all edits together before scoring. Remove the auxiliary heads at inference. Keep the same A population, dictionary, cost accounting and [Study 27 decision gates](27_capabilities.md#a-prospective-test). Require invariance to [equivalent ceilings](28_reachable_contact.md), recovery on strict opening and tree changes, and improvements across parents where one code suffices for all siblings. A gain shared by Raw and Joint supports better questions. A distinct benefit of joint prediction requires more declarations than the matched controls on held geometries.

The next decision is whether a learned representation earns a forecasting role. The observer, admission test and declaration rule remain independent of it.
