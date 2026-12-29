# 0047 · 2026-12-29 · Pairing the decisions

## Before implementation

Build the [experience runner](../docs/EXPERIENCE_PLAN.md#4--execute-the-plans-over-ordered-goals) around the three library units. Start with red checks against the published single-piece totals, the four exact two-piece trees and the two silent histories. Use the original ranking evaluator for the wider comparison of the two-opening rule. Test that unknown commands and existing output paths fail. Give the fast demo only the second goals and supports it needs. Keep all 288 states per goal in the study.

For each state generate both local plans, execute a plan once per possible body, and compare the actual sum to the local objective. Reuse an execution only for identical plans. Keep the unconditioned current reading group in the report. Record both the initial mask before a late query and the subset delivered to the search after the query. A fixed earlier answer can instead be intersected with the current prefix in advance. In both cases the observer's surviving surfaces result from the actual calibration.

A row for an ordered goal pair should allow independent reconstruction. Retain the checked single-piece actions and observations. Within a fixed first goal store each distinct selected first tree's eight transcripts under one numeric ID. Identify the first tree per policy and goal pair. Record both the final observed support and the delivered support counts. Use the second goal's stored transcript for the actual body and delivered support. Sum both complete strategies before deciding between Carry and Witness. Compare the search price with both pieces across all eight bodies. Never let the evaluator's actual body, change label or final survey choose a command.

For the expiry comparison, take the contract's widened prior from each actual previous diagnosis. Let the independent replay obtain the current paid readings and dispatch the current tree. Record faults and excess separately. Verify against the known examples and totals. Write all timings to the diagnostic stream. Use a new directory for the numerical files. Order records before aggregation and output so that a second run with different parallelism can be compared directly.

## Small experiment and corrections

The initial tests stopped at a missing Cargo binary and undefined `CARGO_BIN_EXE_cam-life`. After implementing the [runner](../src/bin/cam-life/), all four hand-derived prices were exact. The development run over five fitting goals, ten comparison goals and one hundred pairs earned 818 acceptances under Plan both, 803 for each mean-value policy, 790 for Choose a strategy and 589 for Carry. These goals exercise specific cases and have no claim to being representative.

The first version evaluated a redundant placeholder for Choose using the previous B's selected tree ID, then replaced the result with the correct winner. Supplying no previous tree gave an index panic. The [failing case](../src/bin/cam-life/pairs.rs) now passes. I removed the mutable input and select between the two whole results directly. An independent development run with nine workers in place of six reproduced all sixteen tables byte for byte.

The [replay review](../docs/reviews/11_contact.md) showed that goals 902 and 903 can have identical scores, readings and first partitions on a known body. After a hidden change they diverge on the first action. The [experiment checks](../tests/test_experience.py) require the command for 902 and its true W, V and O after the contradiction. A separate expectation for 1082 used the wrong code for (20,3). There are 179 segments on row 2 followed by 143 segments before x = 20 on row 3. Thus 226 + 2 × 685 + 322 gives 1918, the code actually chosen. I corrected that test.

A malformed non-UTF-8 body ID on Unix first produced a panic and status 101. The [CLI](../src/bin/cam-life/main.rs) reads operating-system arguments, keeps output paths in their native representation and displays a usage error for malformed numeric arguments. The regression case now returns 1 with readable help.

## Integration review

The [pair review](../docs/reviews/12_pairs.md) noted that the initial selector summed the eight hypothetical full histories on B to choose between strategies. This is equivalent to pricing the exact terminal partition in this simulator. It still exposed more information at the selector interface than required. The new isolated selector test initially failed with missing `Forecast` and `choose`. The selector now receives only the two first-piece forecasts and the B value table. It picks Witness on 1221 → 1130, where declarations and passing surveys tie at four and W falls from 246 to 240. A subsequent comparison checks both forecasts against the actual outcomes.

A separate calculation used only 902 as a possible next piece after 901. Using goal 1 as the entire fitting set, Average future earned 3 declarations. Using all five development fitting goals gave 7. Best blind, Choose and Plan both gave 8 each time. This checks separation of the two prices even though the average and retrospective results coincided in the original small run.

The [table review](../docs/reviews/12_tables.md) compared all development shortlists against the earlier Python implementation. The [expiry review](../docs/reviews/12_expiry.md) reconstructed every changed-body execution and checked the command-line output against the numerical histories. With isolated pricing, all 16 development tables still matched. Formatting, Clippy with warnings denied and 99 release tests passed. Four external study checks passed, one is specific to the full run. See the [reading guide](../docs/EXPERIENCE_RUN.md) to follow any single pair without an outside dataset.
