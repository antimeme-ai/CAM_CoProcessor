# Cut or calibrate?

[Save the experiment](https://raw.githubusercontent.com/antimeme-ai/CAM_CoProcessor/main/docs/results/advance/lab.html) as an HTML file and open it locally in a browser with WebAssembly and Web Workers. A checkout already includes [the file](results/advance/lab.html). There is no server, dependency installation or dataset download to run it. We tested the local file offline with Chromium 158, including a phone-sized touch viewport.

[![The first action on A with the edge cap selected. A depth-three sweep reads two and leaves four possible bodies.](results/advance/bench.png)](results/advance/lab.html)

## A decision to try

1. On **Move a limit**, switch from **Center cap** to **Edge cap**. The first job stays 3921. The future job changes from 4517 to 4518. Two optional sites near the right edge exchange their upper limits. The learned model's three bits change from 000 to 001. Instead of making a calibration mark, the tool works on A. Read the sensor.
2. Select **Pin 001**. For **Body 3**, jump to B and read the first sensor. Compare the variants at this same point. Both read 2. On the center variant, request 1922 could give that reply on body 2 or 3. On the edge variant, request 2607 would read 3 on body 2. This time a reading of 2 identifies body 3.
3. Choose the next request. The center variant uses 2689, leaving two units of work. The edge variant uses 3374 and finishes. Now pin **000**. Both variants earn 8 of 16. The change to B is valuable only in combination with the earlier choice. The [worked example](../papers/frumentarii/25_counterfactual.md) gives the arithmetic.

The goal at each of 225 sites is a closed interval of abstract depths. Required and optional depths are distinct. The tool can cut, measure one site or stop. Every action must respect the ceiling on every compatible surface. A cut includes one depth reading at its endpoint. The tool must decide before inspection whether all remaining possibilities are complete. One mark can reveal both useful work and the tool's limitations. Nothing in this program has physical units or drives hardware.

### Read the display

- **Learned** runs [Joint, seed 11](results/advance/311.bin). **Geometry** projects a cost estimate through the same fitted dictionary. It pools tied fitting examples on a connected work region. With two separate regions it computes exact B declaration counts using both contact orders. With more regions, two actions cannot finish. Even perfect B counts can lose value through a limited choice of messages.
- **Pin** fixes one of seven active messages on both sides. **Full advance** gives A all future declaration counts, a privileged comparison. All modes follow the same admission and measurement checks. [Study results](results/advance.md) compare many more predictors and separate fitting from evaluation.
- **Body 1–8** chooses which simulated history to see. The planner starts with all eight possible bodies. In the compact numeric mask, bit 0 means body 1 and bit 7 means body 8. B inherits the survivors and starts blank. The same actual body stays through both pieces. A silent replacement can cause [undetected damage](results/experience.md).
- **Read sensor** reveals one paid observation. A zero is a reading. The replay skips missing actions. Solid footprint edges indicate common coverage. Dashed edges indicate possible coverage. Mint underlines mark changed depths. A striped site can have multiple possible depths. Select a site, or use the arrow keys after entering a grid, to inspect its actual set of possibilities. **Simulator stock** shows true depths and physical survey results, unavailable to the tool.
- **Accepted** counts pieces over eight trials of two blanks. A survey pass without a declaration earns nothing. **What changed?** reports the evaluator's completed trials, the selected body's result out of two, both predicted messages, all branches of A's plan and the accepted totals with the message pinned. These comparisons do not supply observations to the tool. A changed message can leave the A tree fixed. The same opening can conceal a changed branch.
- **Choose jobs** loads any of the 672 offered A jobs and 1,176 B jobs on the selected side. Use the B grid and **Apply** to set up to two ceilings on each side between the lower bound and 16. Press Enter in the B grid to edit its site. Restoring an original value frees the slot. The address fragment stores the two edited jobs, active side, method, pin, body, replay step, stock view and selected cells. Copy the fragment to the same file on another computer to restore a view. No storage or network service is used.

### Try to fool the predictors

**Untouchable corners.** The two left corners of B4517 get limits 1 and 4, then 4 and 1. No stroke reaches them. The student changes the message. **A false bridge.** Raising (16,4) from zero to one joins two positive regions. Every stroke that reaches the bridge also touches another zero, so it remains physically useless. Geometry switches branches and changes its message. In both tests A3921 loses one declaration. Every fixed-message physical history is unchanged. Check the [geometry finding](reviews/32_hybrid.md) and [corner analysis](../papers/frumentarii/25_counterfactual.md). These are selected explorations. Their frequencies in manufacturing are unknown.

## Rebuild and compare

Use Python 3.11+ and Rust with the `wasm32-wasip1` target. The build uses only the standard libraries. It compiles the same native command for the browser, remaps build paths and includes the two resources from this repository. A local file with this project’s executable code is sufficient. There is no external motion, storage or inference interface.

```sh
rustup target add wasm32-wasip1
cargo build --release --bins
python3 -m scripts.workbench.build target/lab.html
cmp target/lab.html docs/results/advance/lab.html
```

The comparison assumes the same compiler and target as the released file. Rust 1.99.1 produced a 493,477-byte WebAssembly module. The adapter supplies standard streams, an empty process environment, a random seed for runtime tables and process exit. The requested body, message pin and replay position never enter a physical solve. The [standard-stream format](WORKBENCH_WIRE.md) documents the two operations. The test reader gives a short Python example from the root of a checkout.

```sh
python3 - <<'PY'
from scripts.workbench.protocol import Experiment, pair, run
for job in (pair(3921, 4517), pair(3921, 4517, (116, 1))):
    result = Experiment.read(job, run(job))
    k = result.forecast.hybrid
    print(f"{k:03b}", result.before[k].first, result.score(k))
PY
```

Expected output is `110 3317 (0, 8)` then `010 1860 (1, 6)`. Coordinates start at zero. Site 116 is (16,4).

### Verification

Run the native checks with the project's [NumPy dependency](../requirements.txt). For the browser driver install Playwright in an isolated Python environment and have Chromium on the path or set `CHROMIUM`. For example, with uv and Chromium available, run the following from the root.

```sh
python3 -m unittest tests.test_lab_forecasts tests.test_lab_trials
uv run --with playwright --no-project python tests/browser_lab.py target/lab.html
```

Two longer native checks require the [original experiment regenerated locally](ADVANCE_RUN.md). Point these settings at the run directory and the fitting deployment. Use a new destination for the geometry packer. The page itself ships with these coefficients.

```sh
export CAM_ADVANCE=outputs/advance-reproduction
export CAM_DEPLOY="$CAM_ADVANCE/training/deploy"
python3 -m scripts.workbench.geometry "$CAM_DEPLOY/prices.npz" target/geometry.bin
cmp docs/results/advance/geometry.bin target/geometry.bin
CAM_LAB_THREADS=8 python3 -m unittest tests.test_lab_forecasts tests.test_lab_trials
```

- The [geometry packer](../scripts/workbench/geometry.py) reads only the fitting archive listed in the [original deployment](results/advance/ordinary/deployment.txt) and checks its dictionary against 311. Summing costs within 576 distinct descriptors preserves all 1,532 training examples, including ties with different costs. The [native forecast](../src/bin/cam-advance/lab/hybrid.rs) matched every released B message, including the 24 uniform challenges. Exact predicted counts are checked against full simulation whenever a pair runs.
- The [paired sweep](../tests/test_lab_trials.py) exercised 1,197 distinct pairs spanning both complete job lists. Its 34,713 trees and 135,261 individual body trials agreed with the original tables. It also checks manual edits, surface evolution, support contraction, early completion and [privileged ties](reviews/33_observer.md). It samples the product of those lists. The [original comparison](results/advance.md) exercised the whole ordinary product.
- The [browser checks](../tests/browser_lab.py) compare native and browser bytes for every forecast and selected edited and unedited pairs. They also check keyboard and touch edits, history restoration, the distinction between absent and zero observations, stale successes and failures, malformed responses, and display widths from 320 to 1,920 pixels. Independent reviews cover [the browser](reviews/36_lab.md), [observation timing](reviews/36_observer.md) and [physical interpretation](reviews/36_geometry.md).

[Design](WORKBENCH.md) · [Plan](WORKBENCH_PLAN.md) · [Wire format](WORKBENCH_WIRE.md) · [Sources](../scripts/workbench/) · [Rust calculations](../src/bin/cam-advance/lab/)
