# 0026 · 2026-12-29 · Reconstructing the starting pieces

Following [plan §2](../docs/INTERVENTION_PLAN.md#2--set-up-and-independently-inspect-trials), I wrote [fixture tests](../tests/fixtures.rs) first. Running `cargo test --test fixtures` failed with E0432 on the missing fixtures module. After adding [the generator](../src/fixtures.rs), compilation exposed an inferred i32 in the test's site calculation. I specified usize. All three original tests passed.

The independent row profiles and explicit lower-bound sites agreed on every cell of 1,620 distinct paired grids. IDs 1–900 are fitting goals and 901–1,620 are held goals. Each yielded the same 22 ordered observation groups from 40 simulated starts, eight of them blank, giving 35,640 starting observer states. The generator groups actual readings using the forward law. Reconstruction begins from the full prior and replays tickets with two decisions left. On fitting goal 1, the five histories charged 0, 252, 378, 252 and 378 optional units over their eight bodies each. A fourth test confirmed that replacing the two-radius mask 17 by 1 after the depth-five reading of five fails reconstruction.

On fitting goal 588, after readings (5,0), a depth-six dwell at 11 left sites 16 and 22 open. A dwell at 21 left 10 and 16. Both leave 12 required units, with different numbers of unfinished patches. No search or held outcome evaluation was performed.

All four tests passed with `cargo test --test fixtures` and `cargo test --release --test fixtures`. The check `cargo clippy --test fixtures -- -D warnings` passed.

The [review](../docs/reviews/06_fixtures.md) found an uncharged reading in an externally modified prefix was silently ignored. The new rejection test failed on the original code at the extra reading assertion. The revised observer checks grid dimensions, history number and padding before replaying. All five tests pass in release.
