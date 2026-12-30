# Refit a model that predicts the next cut

[Marks](MARKS.md) asks what an action leaves in the stock, what a second action would find there and how much the tool should learn on an earlier part. All the drawings, readings and models in this experiment are simulated. The command line never communicates with equipment.

## Try one drawing

From the repository root with Rust 1.88+, Python 3.11+ and NumPy 2, run the calibrated calculation. This route needs no Torch or model download.

```sh
cargo build --release --bin cam-marks
python3 -m scripts.marks.one show --calibrated
python3 -m scripts.marks.one show --calibrated --drawing 9004
```

Look at members **1** and **5** on the first drawing, Base. They both report 5 after cut 37 and 5 after cut 82. The second footprint has an old minimum of zero and an old endpoint depth of five. The new floor reaches two. The endpoint still reads five. The narrow body misses both required sites. The wide one reaches five and two there. The joint support 17 contains both bodies and the calibrated answer gives it zero declarations. The messages for Base and Plus are 000 and 010. [What if the two bodies were confused?](../papers/frumentarii/34_forecasting_marks.md#what-goes-wrong-in-a-single-cell)

With PyTorch installed, try three of the selected predictors. The first is a joint predictive embedding model, the second is trained to predict depths through the same decoders and the third is trained directly on full-menu success fractions.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 -m scripts.marks.one show --method 111
python3 -m scripts.marks.one show --method 211 --drawing 9004 --cuts 21 82
python3 -m scripts.marks.one show --method 811 --drawing 9004
```

- There are seven cut paths. In order they are the witness dwell, the intermediate dwell, center dwell and sweep for the higher demand, then the latter three for the lower demand. Use `16 × path + request` with paths numbered from 0, requests 1–16. `--cuts` illustrates a hypothetical pair before admission. The price still uses all the alternatives. The model never learns which of the eight members it actually has from the query.
- Each physical model decodes two depth predictions. Its continuation can depend on information that the printed first depths omit. Direct predictors have no mark display. The estimate for each support is a number of declarations, with the printed divisor. When using decision scores alone the units are arbitrary. All models project or select among seven active prices, reserving 011.
- Use `--bands file.tsv` instead of `--drawing` for a new job. Give exactly 225 rows, two unsigned decimal integers in 0–16 per row, lower then upper bound, no header. The site in row i, counting from zero, is (i mod 25, i div 25). Two sites must have distinct positive lower bounds and admit the seven distinct paths of the [menu](../scripts/marks/geometry.py). Impossible requests remain in the comparison. The input describes a small synthetic world. No physical units are implied.
- For a model on its own use `--weights file.npz`. The single model, drawing, code and [fitting projection](results/advance/geometry.bin) suffice. Dynamics also use the Rust menu executable. `--method` checks every model in the supplied release. A malformed file raises an error. On a numerical failure a registered method reports its fixed fallback. An arbitrary file has no registered substitute.

## Refit one model in Colab or locally

This is a full fit at a **previously selected** rate, with no tuning, evaluation, Rust build, Drive mount or private inputs. The program regenerates 44,800 first marks and 5,017,600 terminal records from the fitting geometries and the [paid direct readings](results/marks/calibration/). It verifies the arrays before training. Only those arrays go into the neural updates. The target encoders use 4,900 updates and the regular contact predictors use 9,800. For the wide model the encoder stage is absent.

In a fresh [Colab notebook](https://colab.research.google.com/) with a GPU runtime, use these two cells. [Availability and runtime limits vary](https://research.google.com/colaboratory/faq.html). Use an environment with NumPy 2 and a CUDA-enabled PyTorch. The original build used Python 3.12.15, NumPy 2.5.5 and Torch 2.6.0+cu118. A different processor, build or math library can produce a different model.

```python
%%bash
set -eu
git clone --depth 1 https://github.com/antimeme-ai/CAM_CoProcessor.git
cd CAM_CoProcessor
git rev-parse HEAD
python -c 'import numpy, torch; print(numpy.__version__, torch.__version__); print(torch.cuda.get_device_name(0))'
```

```python
%%bash
set -eu
cd CAM_CoProcessor
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUBLAS_WORKSPACE_CONFIG=:4096:8
python -u -m scripts.marks.one fit outputs/jepa11 --method 111 --device cuda:0 --graph
```

Locally, run the last two lines in a shell from the root of the checkout. For CPU remove `--device cuda:0 --graph`. Graph capture is optional on CUDA. Use an unused output directory each time. The program reports training costs, archive equality and differences from the published CPU predictions on **one example**. A byte difference does not by itself establish a different decision. After building `cam-marks` use `python -m scripts.marks.one show --weights outputs/jepa11/111.npz`. Change the method to 211, 311 or 411 for the other three physical models at seed 11. The method number is 100 × arm plus seed. The same refit route supports time-matched physical arms 11 and 12.

## Regenerate the study

Use one shell. Run from a fresh checkout with Cargo and the numerical environment above. For CPU-only inference or training omit the CUDA options. Allow separate output directories and several GB of space. The Rust computations accept a worker count. Numerical updates and authoritative inference use one thread each.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUBLAS_WORKSPACE_CONFIG=:4096:8
export CAM_THREADS=12
m=outputs/marks-repeat
public=docs/results/marks
mkdir -p "$m/advance"
cargo build --release --bin cam-advance --bin cam-marks --bin cam-calibrate
target/release/cam-advance bands "$m/advance/grids"
python -m scripts.marks.grids "$m/inputs" --advance "$m/advance"
python -m scripts.marks.calibration "$m/calibration"
diff -r "$public/inputs" "$m/inputs"
diff -r "$public/calibration" "$m/calibration"
python -m scripts.marks.material "$m/ready" --threads 12
cmp "$public/training/construction.tsv" "$m/ready/construction.tsv"
```

The material generator consumes the published transcript, checked against the new one above. If you only want to evaluate the published forecasts, skip the next block and use `release=$public`. Otherwise, make a **new release directory**. The first run measured the training times before selecting the three lengths. `--lengths` reuses the originally chosen update counts. Remove it to measure the local lengths. A changed winning Direct source invalidates reuse of the published schedule.

```sh
release="$m/release"
mkdir "$release"
cp -R "$m/inputs" "$m/calibration" "$release/"
python -u -m scripts.marks.train "$m/ready" "$m/study" --device cuda:0 --graph --workers 8 \
    --lengths "$public/training/match.tsv"
python -m scripts.marks.selection "$m/study" "$m/ready" "$release/training"
python -m scripts.marks.forecast freeze "$m/study/deploy" "$release/deploy"
python -u -m scripts.marks.forecast learned "$release/deploy" "$release/learned" --threads 8 --device cuda:0
python -u -m scripts.marks.forecast references "$m/ready" "$release/references" --threads 8
```

The second device argument measures integer differences between CPU and accelerator inference. Only CPU answers are issued. The first release kept the learned forecasts separate and published them before the reference answers. A repeat can compare `weights.tsv`, `inventory.tsv` and `codes.tsv` directly, then compare numerical arrays where machine-dependent bytes differ. Keep each release together. The assessment checks drawing order, model identity, assignments and numerical records.

```sh
target/release/cam-advance bank compare "$m/advance/compare"
python -u -m scripts.marks.evaluate observe "$m/physical" --threads 12
python -u -m scripts.marks.evaluate assess "$m/advance" "$m/physical" "$m/assessment" \
    --release "$release" --threads 8 --workers 6
python -m scripts.marks.verdict "$m/assessment" "$m/comparisons" --base "$release"
python -u -m scripts.marks.diagnose "$m/assessment" "$m/diagnostics" \
    --release "$release" --threads 8 --workers 4
CAM_MATERIAL="$m/ready" python -m unittest discover -p 'test_marks*.py'
```

`compare` regenerates the first-job bank of [Advance](ADVANCE_RUN.md). Only its first jobs enter the payment. `observe` runs the new second jobs on the unreduced drawings using the original simulator. `assess` uses the independent replay and counterfactual checks. `diagnose` can be memory intensive. Reduce `--workers` to 1 to run those methods in sequence. Report the two main panels separately. The detached stress pairs and unchanged physical edits have their own denominators.

To include the tests that count leaves directly on the original fitting jobs, supply the additional Advance banks. In the same environment after the full comparison, run the following lines if the extra two banks do not exist yet.

```sh
target/release/cam-advance bank fit "$m/advance/fit"
target/release/cam-advance bank development "$m/advance/development"
CAM_ADVANCE="$m/advance" CAM_MATERIAL="$m/ready" python -m unittest discover -p 'test_marks*.py'
```

Without `CAM_ADVANCE` the contact test builds a temporary development set. The tests that require earlier Advance trials skip, as do the device tests without CUDA.
