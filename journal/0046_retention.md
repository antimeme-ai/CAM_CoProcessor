# 0046 · 2026-12-29 · Choosing a question before seeing its answer

## Plan

Implement [retention §§3 and 6](../docs/EXPERIENCE_PLAN.md#3--value-a-record-of-the-preceding-piece). Each row contains summed outcomes over one subset of one observed current history. Validate the complete domain of 288 rows, the earlier witness and the separate low-depth ring reading. Group old observations by the information retained. Intersect each group with the current readings and add each resulting row once, with calibration material already included. Compare eight property selections, all binary questions, and questions selected per goal, protocol or reading. Use only Full declarations to select, then lower numeric question. The driver owns physical replay, calibration charges, fold separation and reporting.

First test the missing API. Then check uneven outcomes and ties, disjoint readings, elapsed calibration costs, invalid rows and observations, arbitrary input order, and all fixed questions against the independent [multiplicity calculation](../docs/reviews/10_learning.md). Exercise the [design's](../docs/EXPERIENCE.md#2--what-is-worth-remembering) two witness strengths and wide arithmetic for selection. Leave complete solver runs to integration.

## First test

With the integration tests in place and the evaluator absent, `cargo test --test retention` failed with E0432 at the import of `cam_coprocessor::retention`. The test table is synthetic. Its irregular group at 1442 uses the earlier independent subset counts for declarations and passes. The other fields distinguish lookups and accounting.

## Result

[The evaluator](../src/retention.rs) accepts rows in any order. Six groups of size two, one of size four and one of size eight have 288 nonempty subset rows. An unconditioned current support is unique for each history and nonempty subset. Distinct in-domain keys therefore establish complete coverage. Old observations must agree with the corresponding physical trial. Only answer classes reach the current table. Query selection uses summed Full declarations and lower numeric ID. The three protocols together use 64-bit addition in `fit`.

The first seven tests passed in debug and release. I then exercised two impossible rows. The original validator accepted both, returning success where each new test required `InvalidTask`. On four members, three cuts and two probes cannot include any shared opening. An immediate stop also cannot win here. A depth-3 dwell over a required site of fresh patch A gives positive progress for a possible wide body. With only narrow bodies, move the center at most one grid step toward that site to reach it within A. Every response removes at least one unit there and all limits permit three. Both methods consider a productive opening. The corrected validator requires at least one common opening's worth of cuts or probes.

All nine [tests](../tests/retention.rs) pass with `cargo test --test retention` and `cargo test --release --test retention`. Clippy with warnings denied and the edition 2024 format check pass. The independent all-question counts are 254, 764 and 621 nonempty intersections. The 288 rows represent 1,080 member outcomes per method. Of these, 16 begin after depth 5 and 40 after depth 7. Their paid material is 504 + 1,620 = 2,124. This accounting is separate from the 24 trials for one fixed question on one goal. Physical validity of every row beyond the aggregate checks requires the driver's replay.

## Review correction

The [independent review](../docs/reviews/11_learning.md) found that a probe opening still leaves an untouched work patch in every reading group. The exhaustive second choice must spend a cut, since a depth-3 action offers progress under any remaining support. I reproduced both rejected cases in a new test. For four members of mask 204 with four probes, the old validator accepted both four and seven interactions. Both now fail the stronger check that cuts must number at least the group's size. All ten tests pass in both build profiles. Clippy and the format check pass.
