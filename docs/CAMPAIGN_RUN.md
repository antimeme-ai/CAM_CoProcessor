# Inspect a piece or finish it?

Run the [four-piece tool](CAMPAIGN.md) locally with Rust 1.88 or later. No outside code, files, equipment or network connection are needed for the native example.

```sh
cargo build --release --bin cam-campaign
target/release/cam-campaign show 13 4 22 12 14 10
target/release/cam-campaign show 13 4 22 14 12 10
```

Both campaigns have four pieces and the same set of hidden profiles. The command gives the simulated **environment** these profiles. The controller has to pay for each reading. Number the pieces 0…3. The trace prints a chargeable event at each interaction. A C mark or T treatment costs 12. The two point checks, west and north, each cost 6.5. The price argument 13 means 13 half units. A certified finish earns 56 once. All quantities are simulated.

In the first run the tool buys west on every piece. Piece 0 shows 3 and the others show 2. The collection rule puts piece 0 aside, then buys north on pieces 1, 2 and 3. Their replies are **2, 3, 1**. The first two prove the marks sufficient. Piece 3 needs treatment. After that treatment the rule returns to 0 and buys the extra measurement. Its 2 saves a stroke. Net is 112.

In the second run it sees **3, 2, 1** instead. This order does not trigger a fourth question. The tool treats piece 0, even though its actual C mark had already been sufficient. Its earned evidence left other possibilities. Net is 106.5. On a piece needing treatment either way, the extra question would lose 6.5. To see it, change 22 to 20 in both commands. The [reason for buying after just one order](../papers/frumentarii/54_four_triggers.md) is to learn a relationship while keeping down the cost.

Try [the actual fitted tool](CAMPAIGN_CONTROLLER.md) to let a model price its next question on a new set of pieces.

### What the trace shows

- The operation and response are followed by its purpose, the number of profiles still possible on that piece and whether the tool can now certify it. The column of possible profiles comes from the independently advanced observer. Knowing a simulated distribution does not permit ruling out any physically possible reply.
- The `paid` line lists (west, north) in original piece order. A zero north is **unmeasured**. The survey below this line belongs to the evaluator alone. It records total depth removed, missing depth and protected loss in grid units. No survey value informs another act.
- Profile number 5a+b gives west class a, north class b. Classes 0, 1, 2, 3, 4 have responses at levels one and two of (0,1), (1,1), (1,2), (2,2), (2,3). C and T both use level two. Two different classes can give the same reading.

### Native interface

Use `--help` for the argument order. The price is 13 or 14 half units. Rule IDs are 0 direct treatment, 1 buy every high-west answer, 2 productive, 3 add a point after three high replies, 4 add a point on 221, 231, 331 or 223, and 5 add one on 221, 331, 223 or 233. See [the schedules](../papers/frumentarii/53_one_extra_point.md). The last two rules use literal ordered triples, which an order-free deployment table cannot in general reproduce.

| Operation | Input | Output |
|---|---|---|
| `show` | Price, collection rule and four profiles | A trace with the actual final survey |
| `trace` | Price, file containing one [285-byte policy](CAMPAIGN_PLAN.md#a-deployable-policy) and four profiles | A deployment trace with the actual final survey |
| `log` | Price, collection rule, new audit path and four profile bytes per row on standard input | Eight paid bytes per row on standard output and separate audit file |
| `audit` | Price and a sequence of 285-byte policies on standard input | 2,401 six-byte audit records per policy on standard output |

The native runner gives each campaign a fresh synchronous sensor over its own four pieces. Tickets identify the piece, operation and interaction within that call. A custom sensor passed to `Engine::operate` must supply fresh replies. A matching ticket alone cannot distinguish a plausible old value.

A policy contains **already priced decisions**. Of the 285 entries, 119 can receive a new decision in live execution. A singleton after a purchase is governed by the preceding commitment. The other 166 entries are reserved for uncommitted singleton choices and validated even when unreachable. Changing the price argument alone changes the bill. Compile decisions from the retained forecast at the new price to change a learned policy. Input is raw bytes without headers. Use new paths and require exit status zero and the exact expected length before consuming a batch.

Each audit record contains strokes, points, declarations, physically passing pieces, total depth removed, then the order of north purchases packed in two-bit piece IDs, earliest in the low bits. The order has length points−4. The `audit` cases use four digits in base seven, last piece fastest. Digit 0 represents failed west with north 1. Digits 1 through 6 are (2,1), (2,2), (2,3), (3,1), (3,2), (3,3). [Population accounting](CAMPAIGN_PLAN.md#7--evaluate-the-work) adds .99 per failed piece to restore the mean removed under the experiment's failure row. A supplied actual profile in `log`, `show` or `trace` always uses its own survey instead.

## Reproduce the decisions and collect development experience

Use Python 3.11+ with NumPy. Build the release tool above before collecting experience. Scripts run from the project root. The first calculation uses only the published example laws. The second runs six acquisition policies on the same development draws, creating a new output directory. Add `--example` for one repeat of 512 campaigns on just the first task from each family.

```sh
python3 -m scripts.campaign.examples
python3 -m scripts.campaign.acquire outputs/campaign/development
```

- **47** gives the optimum on four pieces, 16.751957, then two offers to check the first of the remaining pieces. In [one history](../papers/frumentarii/47_four_jobs.md#two-earned-histories) that offer loses .186413 and in the other it earns .143750. Both have already paid 99 and earned 112. The first forecast on either remaining piece is identical. Which answers were paired on the earlier pieces matters.
- **48** gives the optimum for two pieces and which type to check first. **50** gives both four-piece optima with the price of the next north reading after HL and HHL. H means a high north and L a low. Both sources merit a final point after HHL, even though only one merits the prior purchase after HL.
- **79** shows the two repricing examples from the [model](reviews/79_campaign_models.md) and [physical](reviews/79_campaign_physical.md) reviews. A continuation changes sign at a new price. Keep reply probabilities if a price might change.
- **51** allows either point first on [a different law](../papers/frumentarii/51_west_first.md#where-the-reduction-fails). Even there west wins on the first piece. North wins on the fourth after three high west readings. The calculation then compares the two schedules on eleven interactions and their separate switching example. These are limits on applying the reduction outside this study.

Each of the six `paid` arrays has axes family, task, repeat, campaign, piece, axis. The first axis reading on each piece is west. Fit only from the selected acquisition array, keeping a whole campaign together. `private` contains the actual sampled profiles, unobserved table parameters and six arrays of audit records. Keep these out of training. The class draws for the small example use a prefix of exactly the full development stream.

### How much prior information?

Fit the single-answer predictor on the first 512 campaigns of every full-collection development log. Combine their counts with the specified Dirichlet prior in three proportions. This command prices the decisions on the original 24 development laws. It requires the complete development directory.

```sh
python3 -m scripts.campaign.development outputs/campaign/development outputs/campaign/strength.tsv
```

| Prior equivalent in campaigns | Balanced | Independent | Mean |
|---:|---:|---:|---:|
| 2 | 69.679580 | 69.821562 | 69.750571 |
| 16 | 69.688006 | 69.822608 | 69.755307 |
| 128 | 69.715334 | 69.841766 | 69.778550 |

Use **128** for the smoothed estimators. This choice uses information from other tasks during development. These estimates are subsequent net per campaign under each development law. They do not include the earlier cost of data acquisition. [Individual totals](results/campaign/strength.tsv) have one row per family, task and acquisition repeat, all numbered from zero.

## Run the networks with only paid receipts

The [small input](results/campaign/example/paid/1.npy) contains 512 campaigns from the first development log of each family. It contains only the readings released by the physical simulator under full collection. Use it for a CPU check with three starts, 16 updates and both fees. This check does not select settings or score work. From the project root, in a Python environment with NumPy 2 and PyTorch, run

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUBLAS_WORKSPACE_CONFIG=:4096:8
python -m scripts.campaign.tune docs/results/campaign/example --smoke
```

To restore the example independently use `python -m scripts.campaign.acquire outputs/campaign/small --example` after building the release tool. Compare `outputs/campaign/small/paid/1.npy` with the published input. Other files in that working directory include private simulation data.

In a fresh [Colab notebook](https://colab.research.google.com/) with a GPU, NumPy 2 and CUDA PyTorch, the same test needs only one cell. These calculations are small. A CPU is also sufficient. The reported fits here used a local P100 and a separate CPU reload, Python 3.12.15, NumPy 2.5.5 and PyTorch 2.6.0+cu118. A change of device or library can change a fitted policy.

```python
%%bash
set -eu
git clone --depth 1 https://github.com/antimeme-ai/CAM_CoProcessor.git
cd CAM_CoProcessor
git rev-parse HEAD
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUBLAS_WORKSPACE_CONFIG=:4096:8
python -m scripts.campaign.tune docs/results/campaign/example --smoke --device cuda:0
```

## Select settings before comparing on new tasks

After collecting development experience as above, use a new output directory. Set the same thread and CUDA environment as for the CPU check. The complete sweep requires the release executable. Omit the device argument for CPU.

```sh
python -m scripts.campaign.tune outputs/campaign/development outputs/campaign/tuning --device cuda:0
```

Here are the settings chosen by the mean subsequent net across both development families at point price 6.5. Selection uses 512 campaigns and all three repetitions and starts. All use the common smoothed predictor outside the final pair except the single-answer network, which runs the whole decision tree.

| ID | Architecture | Trainable weights | Setting | Steps | Rate | Balanced | Independent | Mean |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | JEPA 7 | 1,090 | 1 | 96 | .01 | 69.731744 | 69.856241 | 69.793993 |
| 1 | JEPA 2 | 860 | 3 | 384 | .003 | 69.692059 | 69.833646 | 69.762852 |
| 2 | JEPA 9 | 1,182 | 1 | 96 | .01 | 69.728644 | 69.858291 | 69.793467 |
| 3 | Fixed random | 943 | 2 | 96 | .03 | 69.420459 | 69.649789 | 69.535124 |
| 4 | Fixed optimal target | 943 | 1 | 96 | .01 | 69.726260 | 69.857432 | 69.791846 |
| 5 | Categorical pairs | 1,090 | 1 | 96 | .01 | 69.731792 | 69.864171 | 69.797982 |
| 6 | Signed returns | 993 | 0 | 96 | .003 | 69.708526 | 69.833838 | 69.771182 |
| 7 | Single answer | 918 | 1 | 96 | .01 | 69.733702 | 69.877130 | 69.805416 |

The matched controls use setting 1. For fixed optimal and categorical this is also the chosen setting. For fixed random it gave 69.518687. Settings 0–2 are the increasing rates .003, .01, .03 for 96 steps. Settings 3–5 keep this order at 384 steps.

**The best training loss gave a different answer.** At width seven, 384 updates at .03 came within .000497 of the optimum on average, yet earned 69.781756. The selected model was .055484 from the optimum and earned 69.793993. A better fit to the training table can yield a worse choice on fresh work. These are development results. They do not establish which estimator generalizes.

- [All 48 settings](results/campaign/tuning.tsv) give seconds per batch of 216 independent fits. Count preparation once per architecture, training through the final checkpoint once per rate, reload and planning once per checkpoint. The 96-step checkpoint is included in the 384-step time. These measured components sum to 101.309 seconds including 97.236 seconds for optimization, transfers and checkpoint capture. The device was shared. This excludes acquisition, common table construction, warm-up, validation of action differences and physical evaluation.
- [Every checkpoint](results/campaign/development.tsv) gives one policy value at 12 decimal places. The sweep fitted 5,184 independent trajectories with two checkpoints each. No fit failed and NumPy reload changed zero of 2,954,880 policy bytes. A failed fit would have earned direct treatment and remained in the comparison.
- In the settings file `loss` is the objective for this architecture, `gap` is excess alignment loss above the unrestricted optimum at this width, undefined on other objectives. `center` and `white` are the largest absolute weighted mean and identity covariance errors on the code, zero placeholders on other objectives. `max_error` compares individual outputs on the training device with the NumPy reload. `bytes` and `active` count all changed action bytes and the subset callable in live execution.

## Keep the predictions and decisions independent of evaluation

Use [the method registry](results/campaign/methods.tsv), regenerated by `python -m scripts.campaign.registry`. It lists 83 entries at all budgets plus 26 at 512. The primary method is **3010**. The first nine rows are unfitted references or evaluator-only controls. There are 19 named promotion contrasts as specified in [§7](CAMPAIGN_PLAN.md#7--evaluate-the-work). Seventeen are distinct because of the two coincident settings. No method is selected on comparison work.

Read the last two digits separately. For example, 3010 is arm 30, source 1, view 0. Method 3060 is the crossing control with the same rates, starts and decision procedure. The `model` field is the method without the view digit. The `fit` field identifies the stored numerical estimator, which can be shared. Direct treatment throughout is 1, productive is 101 and the optimum with distribution knowledge is 401.

| Digit | Source of training evidence | Planner view |
|---:|---|---|
| 0 | No training | Shared single predictor except on the final two pieces |
| 1 | Full high-west collection | Complete decision tree for that method |
| 2 | Productive | Remove dependence, retain both marginals in the chosen order |
| 3 | Add the singleton question after three high replies | Condition locally without marginal transport |
| 4 | Four sparse triggers | Independent simultaneous forecasts before a reply |
| 5 | Intermediate triggers | |
| 6 | Full log with the pieces crossed between campaigns | |

The crossed fit recomputes even its shared predictor from the crossed input. It never uses the intact pairs. The selective mixtures and indicator products have only their own eligible data. The [crossing checks](reviews/91_campaign_crossing.md) concern source identity, including when a donation has exactly the same reply as the recipient originally had.

### Build a small release

This runs every method, unlike the short neural check above. Use the same numerical environment and the release executable. Fitting takes only the five training arrays in `paid`. Issuance, verification and physical evaluation run on CPU with NumPy. Neither fitting nor issuance reads a population file. These commands create new directories.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUBLAS_WORKSPACE_CONFIG=:4096:8
p=outputs/campaign/trial
python -m scripts.campaign.acquire "$p/work" --example
python -m scripts.campaign.fit "$p/work/paid" "$p/fits" --panel 2 --workers 2
python -m scripts.campaign.release "$p/fits" "$p/issued" --panel 2 --workers 2
python -m scripts.campaign.release "$p/fits" "$p/issued" --panel 2 --verify
```

Small panel 2 has one acquisition repeat on the first development task of each family. Expect 146 fits and 688 learned policies, counting both fees. The release totals exclude unfitted references. The number of fits counts distinct estimators including each neural start. A mixture uses four initializations to deliver one estimate. Several planners read the same fitted surface. All have a separate set of decision bytes.

### Rehearse on the full development sample

This assumes `outputs/campaign/development` already exists from above. Each block contains 12 tasks in one family, each with three acquisition logs, and 108 neural fits per architecture including starts. Budgets 64, 512 and 4,096 are nested. The workers handle different blocks in CPU stages. The training device handles one block at a time. Omit `--device cuda:0` to fit on CPU.

```sh
p=outputs/campaign
python -m scripts.campaign.fit "$p/development/paid" "$p/rehearsal" --panel 0 --workers 6 --device cuda:0
python -m scripts.campaign.release "$p/rehearsal" "$p/offers" --panel 0 --workers 6
python -m scripts.campaign.release "$p/rehearsal" "$p/offers" --panel 0 --workers 6 --verify
```

The [development ledger](results/campaign/development-release.tsv) covers 14,616 fits and 58,176 policies. Each block digest binds the task addresses, exact receipt arrays and donor permutations, observed assignment banks and spectra, fitted parameters, numerical forecasts, statuses, fees, methods, actual decisions and reload differences. Timing, archive packaging and human-readable names are outside the digest. The numerical release on this build was `ff904b7ccd4a57030ebafdee0f770cf00603cea01e56c2128446ea75ed0d8a78`. The [independent checks](reviews/93_campaign_estimators.md) include a case where the same mixture likelihood can yield two different policies.

Verification includes recomputing the CPU estimates on the retained paid inputs. Tolerance for a numerical estimate never excuses a different decision. The final EM comparison renormalizes each candidate and uses the platform's `np.longdouble` accumulator for its nearly tied objectives. On the tested host this has 63 explicit fraction bits. Other platforms may use double precision for that type. Small arithmetic differences can also change the order or signs of nearly degenerate singular vectors. A different training run can give another digest. Do not copy one run's forecasts into another's reports.

## Score a sealed release

Start a fresh process. Only this stage and acquisition need the native executable. Fitting and compilation consume paid records. The expected digest is the `numerical release` line returned when those records, predictions and prices were sealed. Save it before opening the evaluation data. The example below uses the development release from this build. Substitute the corresponding digest for your run.

```sh
p=outputs/campaign
digest=ff904b7ccd4a57030ebafdee0f770cf00603cea01e56c2128446ea75ed0d8a78
python -m scripts.campaign.evaluate "$p/development" "$p/rehearsal" "$p/offers" "$p/bills" --panel 0 --workers 6 --expected "$digest"
python -m scripts.campaign.evaluate "$p/development" "$p/rehearsal" "$p/offers" "$p/bills" --panel 0 --workers 4 --expected "$digest" --verify
```

To score the small example, use the four paths `"$p/trial/work" "$p/trial/fits" "$p/trial/issued" "$p/trial/bills"`, panel 2 and its own digest. The example run here had release `9592a68335719f8f6f54cc2eb3ef85c39ac3a3f273be4cc41c85f95315354279` and evaluated to `0e1cd5cadc29ab446fadda89bb1676550bf70bdfc9a73c19125e2ea438ea1761`.

1. Match the private account, original paid files and stored receipts to new executions under the [six acquisition rules](reviews/96_campaign_envelope.md). Verify the release including addresses and regenerate the price decisions from the retained forecasts. This scoring step does no fitting.
2. Insert the unfitted schedules and informed comparators. Execute each policy on every response case. Reuse an identical table across starts or methods of the same task only after checking all 285 entries for validity. Compare the 119 callable entries to decide equality. Audit the purchased readings and order, declaration, payment, physical result and corrected removal. Check the bill against a [second calculation](reviews/94_campaign_account.md) using the probability of reaching each paid history.
3. Reweight actual outcomes for the original task and for a fresh population draw per piece. Treat every failed fit as direct treatment. Compare the final two decisions again on [common histories](reviews/95_campaign_common.md) of mass .9728 per start. Forecast quality uses the [same task and fee](reviews/97_campaign_diagnostics.md). Retain initial and alternate prices in separate columns, using the same parameters.

The four- and six-worker development runs gave identical numerical scores. The evaluated checksum includes floating-point diagnostics. On the tested build it was `5a4703de65aa11730e38d415827a04ebfffa0a1e122ce343a93d2c8cdd67b38b`. The test below checks 1,944 comparable settings against the separate [development sweep](results/campaign/development.tsv).

```sh
CAM_CAMPAIGN_SMALL="$p/trial" CAM_CAMPAIGN_DEV="$p" python -m unittest tests.test_campaign_sealed tests.test_campaign_scores tests.test_campaign_diagnostics tests.test_campaign_evaluate
```

## Compare the bills

Make a new report directory. Use the digests from the two previous commands. These numerical values are from the development rehearsal.

```sh
p=outputs/campaign
digest=ff904b7ccd4a57030ebafdee0f770cf00603cea01e56c2128446ea75ed0d8a78
scored=5a4703de65aa11730e38d415827a04ebfffa0a1e122ce343a93d2c8cdd67b38b
python -m scripts.campaign.report "$p/rehearsal" "$p/offers" "$p/bills" "$p/reviewed-results" --panel 0 --expected "$digest" --scored "$scored"
python -m scripts.campaign.readback "$p/reviewed-results"
```

See [the table guide](CAMPAIGN_TABLES.md) for formulas, controls, units and direction of comparisons. The [small independent reader](../scripts/campaign/readback.py) takes only `identity.tsv`, `tasks.tsv.gz` and `challenge.tsv`. It needs NumPy and no machine or training code. It reconstructs the 38 primary comparisons with Python integer sums over actual lists of resampled tasks. Then it reports any one contrast. Its default is 2211 minus 2221, comparing the same eight-component model with full collection and productive collection. Optional arguments after the directory are the two method numbers followed by `--budget`, `--fee` and `--redraw`. A payback value of −1 means no expected recovery. Zero includes an immediate tie with possible later loss.

To check the whole exercise after the development and small runs from above, execute

```sh
CAM_CAMPAIGN_SMALL="$p/trial" CAM_CAMPAIGN_DEV="$p" CAM_CAMPAIGN_REPORT="$p/reviewed-results" \
python -m unittest discover -s tests -p 'test_campaign*.py'
```

## Run the comparison

Use one working directory per run. Each stage exits on mismatched inputs and creates its output in a fresh directory. The GPU argument below uses the second available device. Change `cuda:1` to `cuda:0` for a single accelerator or `cpu` for a CPU run. Use the [same numerical settings](CAMPAIGN_PLAN.md#5--learn-a-pair-representation) throughout. The GPU stage needs PyTorch, the rest uses NumPy and the native executable. On this host the training environment has Python 3.12.15, NumPy 2.5.5 and PyTorch 2.6.0 with CUDA 11.8. The NumPy-only stages use Python 3.14.10 and NumPy 2.5.5.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUBLAS_WORKSPACE_CONFIG=:4096:8
p=outputs/campaign
cargo build --release --bin cam-campaign
python -m scripts.campaign.acquire "$p/comparison" --split 1
python -m scripts.campaign.fit "$p/comparison/paid" "$p/final-fit" --panel 1 --workers 8 --device cuda:1
python -m scripts.campaign.release "$p/final-fit" "$p/final-issued" --panel 1 --workers 8
checked=$(python -m scripts.campaign.release "$p/final-fit" "$p/final-issued" --panel 1 --workers 8 --verify)
printf '%s\n' "$checked"
digest=$(printf '%s\n' "$checked" | awk '/^numerical release / {print $3}')
```

This is the decision boundary. Record the printed release digest and `"$p/final-issued/release.tsv"` before proceeding. There are 96 tasks in each of two families. Acquisition uses three independent logs on each. It generates 2,359,296 campaigns and repeats those physical starts under six schedules. A different numerical environment can result in a different digest. Keep the verified `digest` from the previous block in the same shell for this evaluation.

```sh
checked=$(python -m scripts.campaign.evaluate "$p/comparison" "$p/final-fit" "$p/final-issued" "$p/final-bills" --panel 1 --workers 8 --expected "$digest")
printf '%s\n' "$checked"
scored=$(printf '%s\n' "$checked" | awk '/^scored / {print $2}')
python -m scripts.campaign.report "$p/final-fit" "$p/final-issued" "$p/final-bills" "$p/final-results" --panel 1 --expected "$digest" --scored "$scored"
python -m scripts.campaign.readback "$p/final-results"
```

The main claim is [fixed in advance](CAMPAIGN_PLAN.md#7--evaluate-the-work). All methods are scored at both prices and on both deployment laws. The code only considers promotion on panel 1. Changing the training choices, task membership or a required contrast after evaluation would need its own study.
