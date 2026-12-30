# One reading, two pieces

[Save the experiment as an HTML file](https://raw.githubusercontent.com/antimeme-ai/CAM_CoProcessor/main/docs/results/answer/lab.html) and open it locally. A checkout includes [the same file](results/answer/lab.html). The two searches run in your browser. The forecast records are the CPU outputs already issued for the [Marks comparison](results/marks.md). There is no model download, server, machine connection or live training.

[![The wide model gives a reading of two on a point the first cut already took to three](results/answer/bench.png)](https://raw.githubusercontent.com/antimeme-ai/CAM_CoProcessor/main/docs/results/answer/lab.html)

## Make the first decision move

1. **A missed reading** opens with one edit already applied to the wide model. On the dark grid choose **First** and **Both**. At the second center (11,4), the reference depths go from 0 to 3 to 3. The second cut asks for depth 2. That request cannot put material back.
2. Select **Restore 2**. The forecast now says bodies 1 and 5 would produce the same reading of 2. Only body 5 meets both demands. The tool cannot declare a finish while 1 is possible. The winning plan for that starting group stops without attempting a cut.
3. Choose **Use calibration 3**. The two bodies now give different answers. Expand **Compare the two winning plans**. Out of 21 starting groups, two gain a possible declaration. That changes the winning message from 001 to 010. The three bits tell A what it might cost to leave the body uncertain.
4. Go to **Paid work**. With message 001 the physical planner opens with cut 2010. With 010 it opens with 3317. On actual body 7 the two paths eventually narrow down to the same body. One ends with two unfinished pieces and the other with two declarations. Body 5 was only a hypothesis in the forecast.
5. Now **Try zero**. This answer is impossible and the instrument tells you why. It earns exactly the same message as 3. In this example every alternative to 2 separates those bodies. The decision alone cannot tell you whether the model has learned the right physics.

## Try to break that story

| Experiment | What to look for |
| --- | --- |
| 02 · A piece lost | Leave the same forecast in place. On A 3932 with body 1 the correction costs one piece. Across all 576 first jobs and eight bodies the same correction earns 174 additional declarations. |
| 03 · A hidden pass | JEPA predicts that a site outside the second footprint goes from 1 to 11. Correcting it causes the tool to pay for a probe on A. In **Survey** switch the actual body between 7 and 3. For message 100 their paid histories agree while the deficit on B changes from 0 to 13. Across all first jobs, message 010 gains 767 declarations and loses 760 surfaces that passed inspection. |
| 04 · An impossible B | A demand exceeds the effective limit of the complete library. Even a B that cannot finish can change what the planner does on A. |
| 05 · An impossible opening | The second record agrees with calibration. The first is inconsistent. JEPA forecasts a common opening at depth 6 with replies of 6 and 5 on bodies 3 and 7. Both calibrated bodies would reach depth 9 against a limit of 7. The proposal is refused. |

These cases were chosen after the experiment. [Study 40](../papers/frumentarii/40_one_answer.md) gives the individual actions and calculations. The [full results](results/marks/README.md) include all drawings, including those on which no change helped.

## Read the numbers

- **Depth** increases into a blank. Each of the 225 sites has a required depth and a limit. The two markers H and L identify the demands. The floor is the minimum over a footprint. The reply is the depth at the last center. Either reading can be zero. At a probe, only the sample point matters.
- **Hypothetical contact** shows calibrated contact for the chosen possible body, even if the group could never take that action. Click a site or use the arrow keys to inspect both contacts and all three depths. Home returns to the second endpoint. Changing the forecast never changes this drawing.
- **Forecast** uses [Wide 411](results/marks/learned/answers/411.npz), [JEPA 111](results/marks/learned/answers/111.npz) or calibrated responses. Select any of 1,960 B drawings, eight hypotheses, two cuts and one of four final fields. P indicates path and D requested depth. Changing that address discards the edit. Changing the starting group, A, the actual body or the drawing view keeps it. Reset restores the selected example.
- **Search** has seven paths at 16 depths and three point probes. A group number is the sum of the bits of its members. For example, 17 is 1 + 16, bodies 1 and 5. All remaining bodies must allow the next action. When all satisfy the drawing the tool must finish. Other plans can stop voluntarily. The proposed branch, a winning branch and an executable branch are three different questions.
- **Message** comes from the 21 winning counts projected through 768 first jobs used in fitting. The best of seven scores wins. If scores tie, the smallest active code wins. The eighth code, 011, is unused. The price of a group is the assigned loss for leaving its uncertainty unresolved. There is no cash unit.
- **Paid work** uses the full library of 685 paths at 16 depths and 225 probes. Command numbers here differ from the forecast menu. Only the message can select an A policy. Only the group surviving A carries across to B. The actual body is fixed across the two fresh blanks. Its identity selects one completed path for the reader, and is hidden from both searches.
- **Survey** counts physical passes separately from declarations. Short is the sum of unmet depth units. Open each surface's site table for numerical depths and limits. Read the totals at three scales, out of 2 pieces on the chosen body, 16 over eight bodies on the chosen pair, and 9,216 over all 576 first jobs with this B. The last totals are from the published original trials at the selected prices.

A pending solve hides the previous outcome. Use **Restart calculation** if a worker stalls. On an error **Try again** repeats the last valid selection. The complete file requires a browser with WebAssembly, Web Workers, Web Crypto and DecompressionStream. We tested offline with Chromium 158, including touch and keyboard at phone widths.

## Regenerate and check

From the repository root use Python 3.11+, [NumPy 2](../requirements.txt), Rust and the WASI target. Building uses only the public data. Matching the page byte for byte also depends on the compiler, target and compression library. The published build used Rust 1.99.1.

```sh
rustup target add wasm32-wasip1
cargo build --locked --release --bin cam-advance --bin cam-marks
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 -m scripts.answer.build --threads 6 target/one.html
cmp target/one.html docs/results/answer/lab.html
```

With Node, Chromium and Playwright installed, run the numerical and browser tests. The example uses uv to provide the Python browser driver. Set `CHROMIUM` to an executable if necessary.

```sh
export CAM_WASM_MARKS=target/web/wasm32-wasip1/release/cam-marks.wasm
python3 -m unittest tests.test_answer_trials tests.test_answer_commands tests.test_answer_payload tests.test_answer_core
uv run --with playwright --with numpy --no-project python tests/browser_answer.py target/one.html
```

The [builder](../scripts/answer/build.py) compiles both Rust searches. It embeds the [validated numerical inputs](../scripts/answer/payload.py), including the issued records, and two independent command tables for checking physical ties. Each edit sends only two small-menu numerical problems to the forecast worker. A [separate request](WORKBENCH_WIRE.md) supplies A and the original B bands to the physical worker, which calculates all plans in one pass. The reader checks the maximizing decisions, including stops, replays the histories and checks the physical commands before rendering. No survey data enter either request.

After [regenerating the physical banks](MARKS_RUN.md), the following also rebuilds the two command tables. Adjust paths to match the run. The extra bank checks in the Python tests use `CAM_ADVANCE` and `CAM_MARKS_RUN`.

```sh
export CAM_MARKS_RUN=outputs/marks-repeat
export CAM_ADVANCE="$CAM_MARKS_RUN/advance"
python3 -m scripts.workbench.prior "$CAM_ADVANCE" target/first.bin
python3 -m scripts.answer.commands "$CAM_ADVANCE" "$CAM_MARKS_RUN/physical" target/other.bin
cmp target/first.bin docs/results/advance/commands.bin
cmp target/other.bin docs/results/answer/commands.bin
```

[Design](ANSWER.md) · [Plan](ANSWER_PLAN.md) · [Programs](../scripts/answer/) · [Browser tests](../tests/browser_answer.py) · [Refit the models](MARKS_RUN.md)
