# CAM_CoProcessor

**What if the AI is the machine tool?**

Tell the tool what should be true of a piece of material. Give it a body that can sense and change that material. The tool has to discover what it can do, decide where to act or measure, and account for what it actually made. Milling gives this idea a hard test. A wrong cut can destroy the workpiece.

## What did the last cut leave behind?

A second cut stops at depth two. Its sensor lands on a point the first cut already took to three. If the tool imagines a reading of two, it will miss a chance to learn its own width. On [one pair of simulated jobs](papers/frumentarii/40_one_answer.md) that error cost both pieces.

[![One edited prediction changes the first action and recovers both pieces](docs/results/answer/bench.png)](docs/ANSWER_RUN.md)

[Save the experiment](https://raw.githubusercontent.com/antimeme-ai/CAM_CoProcessor/main/docs/results/answer/lab.html) and open it locally. Try **Restore 2**, then **Try zero**. Zero is physically impossible. It still gives the same decision as the correct answer of three. Either answer separates two possible bodies. [Follow the decision](docs/ANSWER_RUN.md) through the two searches and see how a correction that gains 174 pieces overall can cost one on a particular job.

In [the comparison](docs/results/marks.md), an explicit calculation using paid calibration recovered 96.1% of the gain available from previewing unfamiliar contact relations through a seven-message channel. A wide depth predictor recovered 93.1%. The joint embedding model fell behind the best blind planner. [Study 38](papers/frumentarii/38_latent_marks.md) shows one reason the learning target can point away from the correct depth. [Study 39](papers/frumentarii/39_field_of_view.md) shows what the tool can miss if it looks only near the work.

[Try the calibrated and learned predictors or refit a model on a GPU](docs/MARKS_RUN.md). The [model files](docs/results/marks/deploy), [paid simulated calibration](docs/results/marks/calibration) and [full comparison](docs/results/marks/README.md) are included.

## Run the tool on two fresh blanks

[![Cut or calibrate? A learned forecast and an earned reading on the first piece](docs/results/advance/bench.png)](docs/WORKBENCH_RUN.md)

[Save the live workbench](https://raw.githubusercontent.com/antimeme-ai/CAM_CoProcessor/main/docs/results/advance/lab.html) and open the HTML file locally. Switch **Center cap** to **Edge cap**. Moving a limit on the next job changes the opening on the current blank. Pin **001**, jump to B and read the first sensor on both variants. Body 3 reads 2 in both cases. Only one reading identifies it.

Try your own changes to the ceilings on B. The [workbench](docs/WORKBENCH_RUN.md) runs the trained model, the geometry predictor and a complete search for the comparison on your computer. Each cut or probe is paid for. The tool gets only the evidence it has earned. The environment is an offline simulation with a stationary hidden body.

**Can a harmless tolerance on B spoil A?** Choose [08 Five lost pieces](docs/WORKBENCH_RUN.md#follow-a-lost-piece) and switch from **Drawing limits** to **Effective limits**. Raising a ceiling at a site the tool actually cuts cost five declarations on A. A [reduction of the drawing](docs/results/effective.md) preserved every contact limit and eliminated the effect of 6,121,816 irrelevant edits. It also exposed a case where genuinely different contact limits call for different first actions and the model misses the distinction.

## The same reading, two different cuts

Two tools try to make the same part. Both read 6 after the first cut. Each has two interactions left. A measurement two sites away tells one tool to sweep across the next feature and the other to hold still at its center. Both finish. A sweep with the wider body would damage protected stock.

[![Two simulated tools see different readings after probing the same site](docs/results/body/paired.png)](docs/results/body/replay.html)

[Download the offline replay](https://raw.githubusercontent.com/antimeme-ai/CAM_CoProcessor/main/docs/results/body/replay.html) and open the saved HTML in a browser. Step through experiment 01 to reproduce this decision. In experiment 04 a body change makes the tool's estimate disagree with the actual stock. The [experiment report](docs/results/body.md) explains the model and where it fails.

To generate the replay locally, use Rust 1.88 or later. No outside crates, datasets or equipment are needed.

```sh
cargo test
cargo build --release
target/release/cam demo
target/release/cam trace 6 1 5 3
target/release/cam replay > replay.html
```

## What should the tool learn for the next piece?

Change one tolerance on the *next* blank. The best opening on the *current* blank switches from a calibration mark to a productive cut. In another pair of jobs the same reading of 2 calls for two different questions. One next part needs the tool to know its radius. The other needs it to know its depth response.

[![Both simulated surfaces after the radius measurement, with all nine policies compared](docs/results/experience/learn.png)](docs/results/experience/pairs.html)

[Save the two-piece replay](https://raw.githubusercontent.com/antimeme-ai/CAM_CoProcessor/main/docs/results/experience/pairs.html) and open it locally. Switch **Allowance on B** to **Tight**. To see the same observation lead to two different questions, switch back to **Loose**, rewind to **A · 1**, then change B from 912 to 1102. Step forward. Select any cell to see the depths the tool still considers possible.

The [two-piece experiment](docs/results/experience.md) covers 518,400 ordered pairs of goals on eight simulated bodies. Optimizing each job and keeping the evidence earned 1,473,586 accepted pieces. Valuing future work with a small table of averages earned 3,150,556. Giving the tool the exact next goal raised that to 3,157,942. Each policy had 8,294,400 pieces to make.

```sh
target/release/cam-life demo
target/release/cam-life trace 901 912 2
target/release/cam-life trace 901 1102 2
target/release/cam-life swap 1082 0 1 5
```

In the last example the body changes. Both readings agree with the old model while the tool removes protected stock. [Read the traces](docs/results/experience/examples.txt) or [run the entire study](docs/EXPERIENCE_RUN.md).

## Can the tool predict which uncertainty will matter?

Give it three bits about the next job. A message tells the current planner how much it could cost to leave the width or depth response unresolved. On one pair, moving a cap from the center to the end of a future patch makes a productive cut worth more than a calibration mark today.

An explicit method using geometry recovered **98.75%** of the available improvement over the best blind common plan. A joint predictive embedding objective recovered **9.91%**. The [comparison](docs/results/advance.md) covers 663,552 ordered pairs. Eight messages suffice for an ideal assignment on these goals. Adding 24 depth challenges raises that requirement to nine. Those bounds use hindsight.

Try the same simulated body with two different next pieces. The [saved student](docs/results/advance/311.bin) predicts a different message, and the A planner changes its first action. [Reproduce the study](docs/ADVANCE_RUN.md) or inspect the [first forecasts and outcomes](docs/results/advance/).

```sh
target/release/cam-advance demo docs/results/advance/311.bin 3921 4517 3
target/release/cam-advance demo docs/results/advance/311.bin 3921 4518 3
```

## Which actions deserve more computation?

The tool can also [predict which actions are worth examining](docs/results/interventions.md). Given only two physical moves, it can spend more computation on a few opening choices, branch on what it might read and decide how to finish. A simple rule using progress and information matched all 3,412 declared finishes attainable by exhaustive search across 17,280 simulated trials. It examined two openings per state, leaving more unfinished work overall. The rule was designed after studying the shapes in this catalogue.

Across five training seeds the direct ranking model averaged 3,286.2 finishes. A JEPA-inspired auxiliary objective averaged 3,244.6. A [fitted 6,320-byte student](docs/results/interventions/1311.bin) runs offline in the simulator. The [experiment](docs/results/interventions.md#reproduce) includes independent replay of every branch, competing models and the prediction made before implementation.

[![The chosen depth-seven sweep misses two declarations while the fourth proposal would finish eight](docs/results/interventions/choice.png)](docs/results/interventions/decisions.html)

[Download the decision viewer](https://raw.githubusercontent.com/antimeme-ai/CAM_CoProcessor/main/docs/results/interventions/decisions.html) and open the saved file. On goal 1146, inspect the fourth proposal. Increase the search width to four and see which opening now wins. On goal 942, switch replay bodies after the two readings of 6. Only the evaluator can tell which piece passes. The [guided examples](docs/results/interventions.md#inspect-a-decision) explain the selection rules.

## What we have tested

| Question | Evidence so far |
| --- | --- |
| [Can the tool discover how its own body behaves?](docs/results/body.md) | Of 55 feasible simulated task–body pairs, 32 finished with passive sensing, 48 with active probing and 55 with a known body and preparatory cuts at a budget of 16. A silent body change defeated the retained estimate. |
| [Can a predictive embedding decide where to measure?](docs/results/pockets.md) | After eight probes on six held-out machined specimens, a joint-embedding model missed the largest recorded deviation by 1.62 µm on average. A direct predictor missed by 0.92 µm and a model predicting raw readings by 0.85 µm. |
| [When can the tool trust an old measurement?](docs/results/drift.md) | On 128 pairs of real tracker visits, the tool paid for 66 probe results. Seven decisions improved, two got worse. With the new readings priced at 0.25 it still lost to verifying every time. |
| [How much does one load measurement tell us?](docs/results/force.md) | Transferring a local correction across cutting speeds made decisions worse in the first direction of transfer. The reverse experiment behaved differently. |
| [Does the current shape matter?](docs/results/machineplan.md) | On 8,846 held-out simulated operations, scaling by current volume improved mean error over blank volume and worsened median error. |
| [Which measurement belongs to which part?](docs/results/inspection.md) | We traced 4,229 readings through inspection records, including grouped results and missing links to geometry. |

A joint-embedding predictive architecture (JEPA) is a [candidate for the control plane](papers/frumentarii/05_jepa_control.md). It might help choose what to investigate before acting. The physical result, independent checks and competing ways to choose remain available when the predictor is removed.

To repeat the inspection comparison, use Python 3.11+ with [NumPy](requirements.txt) installed. Only the first command downloads data, a 278 kB archive of measured deviations.

```sh
python3 -m scripts.corpus fetch 2302
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m scripts.pockets --tables outputs/pockets
```

## Research trail

Start with the [original question](SEED_NOTE.md), [research synthesis](papers/00_frumentarii_synthesis.md) and [studies and source ledgers](papers/README.md). The [design](docs/DESIGN_SPEC.md), [implementation plan](docs/IMPLEMENTATION.md), [adversarial reviews](docs/reviews/) and [journal](journal/) trace how decisions changed. [Restore a source](QUARANTINE.md) or see [which evidence is still missing](SHOPPING_LIST.md).

This is offline research. It provides no machine connection, machine settings or authorization to cut. Source reports are public. Third-party originals stay outside Git under their respective terms.
