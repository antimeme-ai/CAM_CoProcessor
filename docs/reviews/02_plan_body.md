# Plan review 02 · Inspection identity and the unknown body

I checked [the plan, §§2–3](../IMPLEMENTATION.md) against [the design, §§1–2 and 5](../DESIGN_SPEC.md), [the earlier examples](01_design_body.md) and the six QIF files in [9101](../../papers/manifests/09_measurement.tsv). The forward law and feasibility criterion agree. Settle the following choices before fixing expected traces.

## 1. Test the reference chain, including repeated measurements

The following are direct observations under `tdp/mtc` in 9101.

- **Corrected after testing.** FAIR Plate has **21** actual components for 20 results. My first reading looked only at the first ID in each list and misclassified component 157 as unreferenced. Result 117 references both 156 and 157 (lines 1188–1191). Component 157 lacks a serial and carries an inspection PASS. Keep both references, count each characteristic reading once and exclude component statuses. Incoming Box result 1605 references component 1529, which also lacks a serial. Preserve that result. A missing serial and an unreferenced component are different events. See the [archive test](../results/inspection.md).
- Incoming Box result 219 references component 4. It has **47** characteristic readings on **15** item IDs, eight each for items 62 and 68. All three incoming documents use component 4. Scope IDs to the document and preserve individual actuals. Reject duplicate definitions and dangling targets even when list counts agree. Permuting component declarations must leave the resolved results unchanged.
- Incoming Cover result 612 references component 558. Characteristic actual 572 says PASS and references item 571. The latter declares one feature item and supplies none (lines 905–910). Separately, actual 572 links to feature actual 565, which references feature item 19 (lines 4880–4881 and 5102–5109). Preserve both paths and the defect. Inferring 19 into the missing slot would hide the test failure.

## 2. Compare policy choices with independent witnesses

- **Diagnostic.** In earlier example 2 the constructive D = 6 works. The revised dual policy should choose **D = 5** at x. Readings 5, 4, 3 and 2 distinguish 24 of 28 body pairs. Successor stocks distinguish all 28. D = 6 ties both counts and removes 324 summed units against 252. Smaller requests merge endpoint groups. Enumerate diagnostic depths separately from any monotone progress optimization. With just the two full-response, zero-loss radii left, only a ring probe can reveal the difference after the dwell. Allow that diagnostic with three interactions left and decline it with two.
- **Last probe.** In example 1 after d and x, one branch is complete and robust gain is zero. With one decision left the strict policy can probe (4,2). Finish on reading 6 and report exhaustion on 0. An unrelated partition cannot earn this exception. Recommend giving productive strokes priority on the last decision and requiring at least one resulting group whose members are all complete.
- **Preparation.** In example 3 known-body greedy stalls at W = 4. The preparatory dwell at B should use D = 15, tied with 16 at t = 10. For multiple witnesses specify the first unmet site and first witnessing center in row-major order. Test the reachability criterion by exploring legal successors on a 6 × 5 grid with two possible centers, three segments and 48 strokes. Include already satisfied sites above the response cap.

## 3. Two short regression tests

Take neighboring centers A and B on that grid, radius one, g = 2, ℓ = 0 and D = 6. Start at depth 4 on the three sites exclusive to B and zero elsewhere, with U = 6. A single segment ends at 4. Dwelling at A then B ends at 5. Starting B itself at 5 instead gives endpoint 5 even for the single segment with t = 4.

After a committed cut, withhold its reply. Charge one interaction and retain the changed grid for the survey. On fresh stock issue the same first action and replay the old reply. Step, endpoint and action all agree. Only the piece or job identity distinguishes it. Require rejection with no second transition, no posterior update and no declared success.
