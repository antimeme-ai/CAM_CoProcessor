# Reproduce the three-bit experiment

[Results](results/advance.md) · [Numeric tables](results/advance/) · [Design](ADVANCE.md) · [Implementation plan](ADVANCE_PLAN.md)

The Rust demonstration needs the repository, the included 233,228-byte student and Rust 1.88 or later. No machine, model service or source corpus is needed. The numerical study additionally uses Python 3.11+ and NumPy 2. Run from the repository root. The first run used Rust 1.99.1, Python 3.14 and NumPy 2.5.5 on CPU. Use that environment to compare bytes. Different math libraries can alter fitted weights. The live solver and the forecast do not communicate with any equipment.

## Try a decision

To edit the limits and execute new pairs locally, see the [interactive workbench](WORKBENCH_RUN.md).

```sh
cargo build --release --bin cam-advance
exe=target/release/cam-advance
model=docs/results/advance/311.bin
"$exe" demo "$model" 3921 4517 3
"$exe" demo "$model" 3921 4518 3
"$exe" live "$model" 3921 4518 3
printf '3921\n7001\n' | "$exe" plans "$model"
```

- `demo` explains one trial. The two goal IDs come first, then the actual simulated body 1–8. The observer begins A with all eight possibilities. Each mask uses bit 0 for body 1 through bit 7 for body 8. The body determines responses. It is unavailable to the planner.
- `live` emits two numeric trial rows. `entry` on A encodes the complete terminal partition. On B it is the earned support. `steps` distinguishes a paid zero reading from absent padding. D is the declaration, P the survey pass and V the protected loss. The solver rejects a false declaration or protected loss.
- `plans` solves A once per input job and evaluates every active price. The inactive code 3 has no row. The second through fifth commands are continuations in order of increasing first reading. Request zero stops. Requests 1–225 probe a site. Other numbers are [finite simulator identifiers](../src/search/mod.rs), with no machine units.
- `infer` reads raw grids consecutively from standard input. Each grid has 225 sites in row order, each site a lower byte then an upper byte. It emits one integer per grid. It needs no goal IDs or A plans. For example, after creating the grids below, run `"$exe" infer "$model" < "$run/grids/bands.bin"`. This passes every grid in the file, including earlier jobs.

## From geometry to predictions

Use a fresh directory. The programs reject existing output folders or files. The following shell block uses 18 workers. Reduce both worker settings if needed. The fit command sets numerical thread limits before importing NumPy. Keep the two forecasts in separate processes.

```sh
set -eu
cargo build --release --bin cam-advance
exe=target/release/cam-advance
run=outputs/advance-reproduction
mkdir -p outputs
mkdir "$run"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CAM_THREADS=18
"$exe" bands "$run/grids"
for fold in development earlier fit tune
do
    "$exe" bank "$fold" "$run/$fold"
done
python3 -m scripts.advance fit "$run" "$run/training" --workers 18 --steps 5883

public="$run/predictions"
mkdir "$public"
cp -R "$run/grids" "$public/grids"
cp -R "$run/training/deploy" "$public/deploy"
python3 -m scripts.advance export "$public/deploy" "$public/311.bin"
python3 -m scripts.advance forecast "$public" "$public/deploy" "$public/ordinary"
python3 -m scripts.advance hybrid "$public" "$public/deploy" "$public/ordinary" "$public/hybrid"
```

The comparison directory supplied to the forecasters contains no outcomes. The first messages, wider estimates and every active deployment file have SHA-256 digests. The stronger disconnected control gets a separate output. For byte comparisons on a matching toolchain use `cmp` on the student and compare the ordinary and hybrid directories with the published ones, excluding `seconds.tsv`. A regenerated set of weights must travel with its own forecasts.

The first run determined the extended Direct length from the ratio of median optimization CPU costs. `--steps 5883` reuses that length. Omit it to measure a local length. Then compare outcomes rather than expecting the extended arm to reproduce the original. The other arms use 2,400 steps. [Training settings](results/advance/training/selected.tsv) are shared across seeds. All 170 fits completed. The selected direct objective was pairwise ranking, rate 0.003. Joint used auxiliary weight 0.03. Both initializations with eight slots left seven active, reaching all 9,234,645 fitting declarations. The nested start won the tie. The mean fitting policy on the tuning jobs earned 607,400, the best assigned row 615,150 and full planning 615,168.

## Reveal the held outcomes and score

Continue in the same shell after completing both forecasts.

```sh
for fold in compare lowered uniform
do
    "$exe" bank "$fold" "$run/$fold"
done
python3 -m scripts.advance score "$run" "$public/deploy" "$public" "$run/results"
python3 -m scripts.advance verify "$run" "$public/deploy" "$public" "$run/results" "$run/checked"
python3 -m scripts.advance bandwidth "$run" "$run/bounds"
python3 -m scripts.advance limits "$run" "$run/limits"
python3 -m scripts.advance diagnose "$run" "$run/training" "$public" "$run/results" "$run/diagnostics"
export CAM_ADVANCE="$run" CAM_DEPLOY="$public/deploy"
python3 -m unittest discover -p 'test_advance*.py'
```

The `score` command reconstructs all physical totals. `verify` runs the exported student in the native executable and compares the messages, A plans and a fixed selection of live examples. The last three commands analyze the finished experiment. They never update a prediction. Compare, for example, `"$run/results/1/summary.tsv"` to [the original](results/advance/comparison/1/summary.tsv). The [table guide](results/advance/README.md) explains denominators, method numbers and missing values. The untracked pair archives hold the chosen A row numbers, total declarations and emitted messages, when applicable. Timings and optimizer logs are kept separately.

## What the computation cost

**Trial generation.** The [first run](results/advance/comparison/banks.tsv) took 52.1, 16.9 and 66.9 wall seconds for fitting, tuning and comparison respectively. Their respective user CPU times were 722.6, 232.8 and 954.7 seconds. A blank A requires one complete search over its alternatives. A B job requires 21 support solves and 49 individual member trials. In fitting, the [768 A and 32,172 B starts](results/advance/comparison/effort.tsv) yielded 266,240 and 75,068 member trials. In the three held banks there were 25,368 starts, 29,964,688 admitted openings, 7,275,432 representatives and 16,408,061,421 admitted continuation requests. The latter is a count of possibilities across reading branches. It does not measure time.

**Training.** [Preparation](results/advance/training/preparation.tsv) included 7.73 wall seconds to simulate 4,596 questions. There were 1,853,568 available member-depth tests before reuse, 100,987 blank refusals, 150,035 conditional refusals and 5,664 conditional proposals withheld after completion. The [question audit](reviews/22_questions.md) reproduces the conditional masses. Keeping all zero effects left 29.82% informative before contact and 18.30% informative in the mixed comparison. Only 11.05% of the latter population changed admission.

The 170 fits took [287.6 wall seconds and 4,493.5 summed optimization CPU seconds](results/advance/training/finished.tsv) after preparation. Counts below include biases. The deployment price and reference arrays are separate. A fixed target counts toward stored parameters even when it receives no gradient.

| Selected model | Stored model scalars at fit | Student scalars | Median CPU s | Median wall s |
| --- | ---: | ---: | ---: | ---: |
| Direct | 29,096 | 29,096 | 13.87 | 13.97 |
| Price regression | 29,228 | 29,228 | 11.56 | 11.65 |
| Joint | 31,144 | 29,096 | 34.00 | 34.27 |
| Raw | 31,144 | 29,096 | 34.22 | 34.50 |
| Full raw | 31,752 | 29,096 | 34.15 | 34.49 |
| Fixed | 31,144 | 29,096 | 33.30 | 33.54 |
| Shuffled | 31,144 | 29,096 | 35.76 | 36.01 |
| Spread only | 30,856 | 29,096 | 32.38 | 32.60 |
| Longer Direct | 29,096 | 29,096 | 28.67 | 28.88 |

Joint's question controls use its dimensions. The two histogram controls use Direct's dimensions. The extended Direct control actually took less CPU than Joint. [All individual measurements](results/advance/training/round4.tsv) remain available.

**Forecast and planning.** Over 1,176 goals, [ordinary inference](results/advance/ordinary/seconds.tsv) took a median 0.152 wall seconds for Joint and 1.060 for the attained-depth neighbor. The [explicit hybrid](results/advance/hybrid/seconds.tsv) took 0.148 for topology, 0.762 for connected neighbors, 1.167 for 600 disconnected solves and under 0.001 for projection. These Python batch costs exclude loading the fitting library.

In the additional [native timing run](results/advance/replay/native.tsv), the first batch of 1,176 messages took 0.0345 wall seconds. Planning 576 As and replaying all seven active prices on all bodies took 15.41 seconds. Executing 224 individually launched live pairs, including startup, A planning, actual B search and audit replay, took 7.28 seconds. Child CPU time uses operating-system ticks. Small subprocesses can register zero. The [score run](results/advance/comparison/seconds.tsv) took 108.86 wall seconds for the main report after preparation. Factoring identical trials permits all 97 policies to share physical records. Each summary's B work columns instead charge a fresh solve on every trial. None of these measurements establishes a physical response deadline.
