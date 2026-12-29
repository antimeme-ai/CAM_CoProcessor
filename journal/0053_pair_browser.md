# 0053 · What the instrument knows at each step

The first browser check failed without the document. I built the replay in [one template](../scripts/pairs.html). It shows both surfaces, the complete strategy comparison over eight trials and the single body being replayed. A single observed depth can leave a disconnected set of possible values at the adjacent site. Preserve that set. An early test expected 21 work units and 517 optional units from two actual bodies. The observer could only narrow those to 15–21 and 235–517. The tests now check each view separately.

Three independent reviews changed the result.

- [Decision review](../docs/reviews/16_view_decisions.md). Reset planned the two hypothetical splits as though it would remember them. In 901 → 912 this credited the probe with four successes in four trials. Make B plan with all eight possibilities after reset, and count just the four trials in question. The probe now earns zero. At Start on 951 → 1081 the tolerance comparison also revealed a branch before a reading. Count how many branches differ until the first reading arrives.
- [Surface review](../docs/reviews/16_view_surfaces.md). The second action can deepen the site of the first observation. Reproduce on 970 → 912. Show the current depth at the marker and keep both historical readings in the log. Offset the sweep line so it leaves the digit legible.
- [Navigation review](../docs/reviews/16_view_navigation.md). Leave modified arrow keys to the browser. Make the custom example label a disabled placeholder. Add an enlarged map with a cursor that stays visible during traversal on narrow screens.

Each of the changes to the splits, early comparison, old readings and arrow handling followed a reproduced failure in the [browser suite](../tests/browser_pairs.py). Independent checks covered 4,665,600 policy selections, 69,240 trace rows and 4,243 browser stages for the decision comparison. Phone widths used Chromium emulation. The corrected document passed all nine widths offline. The help now explains that the timeline previews the evaluator's trajectory. Only paid readings reach the tool.

The [released document](../docs/results/experience/pairs.html) takes 305,025 bytes. The release Rust suite passed 100 tests and the Python suite passed 216 with the local source and full experiment options enabled. Reference images use the default comparison.
