# What did that cut tell the tool?

**A measurement changed the action.** On a fresh piece, two bodies both read 6 after the same first cut. Both have removed the required depth at its center. They disagree about what happened two sites away. The tool spends one of three interactions looking there. Given a reading of 0 it chooses a short sweep. Given 6 it holds the center still. In each case that last action achieves the goal. The same action for both would either leave unfinished work or remove protected stock.

This is a deterministic [finite experiment](../DESIGN_SPEC.md#2-hidden-body-experiment). Depth, distance, cost and material are abstract. The tool receives a grid of desired and maximum depths, with zero maximum preserving a site. It estimates the joint state of its body and the piece. It never sees the actual radius, response or entire surface during a run, except for two privileged comparisons that start with the correct body.

## Try it

Download [the portable viewer](body/replay.html) and open it locally, or generate it with the commands below. The file embeds all ten trials and uses no network. Use the left and right arrow keys to step. Select a site, then toggle from the tool estimate to actual stock. In experiment 04, select (4,2) after the first cut.

Use stable Rust with edition 2024 support and let chains (1.88+). There are no external crates, datasets or machine interfaces.

```sh
cargo test
cargo build --release
target/release/cam
target/release/cam trace 6 1 4 3
target/release/cam trace 7 1 5 3
target/release/cam trace 9 3 7 8
target/release/cam memory
target/release/cam bench
target/release/cam replay > replay.html
```

The four trace arguments select task, body, policy and budget. See `target/release/cam --help`. Every cut includes a sensor reading at the **endpoint**. A probe costs one interaction and measures any single site. A withheld trace marks the physical reading as available only to the evaluator. In all modes a separate full inspection follows the final decision.

## Two choices after the same observation

Task 6 (Twin) asks for depth 6 both in a small cross around (4,4) and at (14,4). The permitted areas are radius-two discs about (4,4) and (12,4). Body 1 and body 5 both have full depth response and zero loss. Their radii are 1 and 2. At the outset all eight body hypotheses are live.

| Interaction | Body 1 | Body 5 |
| --- | --- | --- |
| 1 · dwell at (4,4) | Endpoint 6, two explanations | Endpoint 6, two explanations |
| 2 · probe (4,2) | Depth 0, narrow | Depth 6, wide |
| 3 · remove material | Sweep from (11,4) to (13,4) | Dwell at (12,4) |
| Full inspection | Accepted | Accepted |

A dwell at (12,4) misses (14,4) with the narrow body. The sweep would reach (15,4) with the wide body, a forbidden site. At the second choice a common cut is worth 6 units of work summed over both explanations. Knowing the reading allows 12. The strict-rate policy prefers a cut on that exact tie between the estimated two-interaction rates. Both possible bodies would again read 6, so one subsequent decision cannot finish both. The [continuation test](../../tests/policy.rs) enumerates legal strokes and depths from these states. Its actual totals are 12 after sensing first and 6 after cutting first. The dual policy buys the probe here. Its tie rule offers no general two-step optimality guarantee.

## What the different policies achieve

Of 72 task–body pairs, 55 are achievable given full body knowledge and unlimited interactions. A [separate reachability test](../DESIGN_SPEC.md#independent-reachability-of-a-known-body) determines that denominator before evaluating policies. An accepted run requires both a finish request and full conformance on the survey. Each number in the first four columns is a count out of 55. The final columns give physical conformance regardless of the finish request and the total resources used across those 55 trials at budget 16.

| Policy | 3 | 8 | 16 | 32 | Conforming at 16 | Cuts | Probes | Cuts with no effect |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Withheld | 0 | 0 | 0 | 0 | 13 | 408 | 0 | 100 |
| Repeat | 2 | 6 | 8 | 8 | 8 | 577 | 0 | 471 |
| Passive | 2 | 21 | 32 | 32 | 36 | 233 | 0 | 0 |
| Strict rate | 4 | 33 | 44 | 44 | 44 | 241 | 12 | 0 |
| Dual | 9 | 37 | 48 | 48 | 48 | 245 | 16 | 0 |
| Known, greedy | 34 | 50 | 54 | 54 | 54 | 182 | 0 | 0 |
| Known, with preparation | 34 | 51 | 55 | 55 | 55 | 185 | 0 | 0 |

At budget 16, dual uses four diagnostic cuts on feasible pairs. It removes 4,477 optional depth units across those pairs versus 4,407 with strict rate and 4,287 with passive observation. Optional removal is allowed by the goal and still consumes material. The seven feasible dual misses are all stalls on the fresh Tight (four narrow bodies) and Trap (three narrow bodies) problems. With the broad initial prior, no stroke can reveal the difference without risking an upper bound. Doubling the budget leaves these decisions unchanged.

The 17 infeasible cases remain in [the episode table](body/episodes.tsv). At 16 interactions dual identifies eight as infeasible. It stalls on the other nine. It cannot infer the installed body by assuming the task must be possible. No in-family trial exceeded an upper bound. Across the 2,016 runs, 856 physically met the goal and 765 also requested finish. There are repeated bodies, hand-constructed counterexamples, overlapping budgets and distinct policy privileges. These counts describe the catalogue and its assumptions.

## Where an experiment is possible

- **Witness vs Tight.** The same tight cross gains a remote patch where optional removal is allowed. A diagnostic dwell at (12,4) with request 5 separates four depth responses. A second reading at (12,2) distinguishes radii. Neither action does any required work. Each narrow body now finishes on the third choice. The wide ones recognize that the cross cannot be cut. Remove the patch and all eight stall on a fresh blank.
- **Memory.** Start another Tight task with only the body hypotheses left by Witness, before its survey. Reset the piece and all other state. Four narrow bodies finish in one interaction. Four wide bodies report infeasibility immediately. See [the complete transfer table](body/memory.tsv).
- **Silent change.** Carry body 1 and actually install body 5. The sensor says 1, exactly as predicted. The tool requests finish. The full inspection finds eight protected sites damaged by one unit each and rejects the part. A changed response can also reveal itself through a contradiction after a cut. Neither observation can restore material. The zero-loss result above requires the true body to be in the model and remain fixed.
- **Trap.** Even knowing body 3, greedy cuts leave four depth units unfinished. Preparing the neighboring patch raises the minimum under a later stroke. Two more productive visits finish in five interactions. The first preparatory cut makes no immediate progress on a required site.

## Reading the evidence

[Cases and trials](../../src/episode.rs) define the bands. [Geometry](../../src/geometry.rs) defines effects, [the tool](../../src/tool.rs) owns admission and observation, and [the policy](../../src/policy.rs) ranks decisions. The table uses one-based task, body and policy IDs. Each bit of a prior mask corresponds to body ID minus one. The `gain` column is a numerator over three. `remaining` sums unmet lower bounds, `lost` sums violations of upper bounds and `worst_site` is a zero-based row-major index or −1 for no violation. `optional` counts permitted depth beyond required depth. `live` counts surviving explanations before inspection. The `survey` column counts one full grid read per trial including early stops. See the [independent replay](../reviews/03_code_policy.md) for what was recomputed and [geometry review](../reviews/03_code_environment.md) for test failures found in review.
