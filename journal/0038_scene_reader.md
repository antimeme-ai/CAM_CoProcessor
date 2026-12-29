# 0038 · 2026-12-29 · Read a verified material history

The [scene reader](../scripts/interventions/scene.py) serves [plan §§2 and 4](../docs/DECISION_VIEW_PLAN.md). Match the case, catalogue and all candidate audit words before exposing arrays. Check calibration against the fixture, bound every depth and use the sites inside the stated footprint to test the recorded floor. Recompute work and optional removal separately for each body. Refine the observation groups by both readings and check each group's declaration against all its final surfaces. Rust supplies the action responses.

Begin with [synthetic records](../tests/test_intervention_scene.py) for the overlapping sweep in goal 916 and the misplaced material in 1461. Then compare the native export to the retained case arrays for each selected state. All study inputs remain read-only.

## Verification

- `python3 -B -m unittest -v tests.test_intervention_scene` first failed with `ModuleNotFoundError` on the missing reader. The first eight tests passed after implementation. A further test exposed acceptance of floating and column-shaped case keys and a `TypeError` instead of `ValueError` for an absent key. After checking the integer shape and identity, all nine tests passed.
- I piped `target/release/cam-rank scene GOAL HISTORY MASK` into the reader and compared the retained test audit for the eight illustrated states. All 309 proposals, 1,319 opening–body pairs and 2,720 intermediate and final grids including free stop passed. The native streams totaled 690,413 bytes. Another 88 states across all four held families and every prefix added 12,067 proposals, including the three-choice control at (901,4,16).
- I compared the actual grids for both 916 alternatives, the 941 ring probe and the 1461 dwells cell by cell against the hand fixtures. At 916 opening 2695 a depth-three sweep leaves both tips at three and the endpoint at four for body 5. The pair (4,4) leaves mask 17 there and mask 16 after opening 2690. At 1461 the two dwells remove 50 optional units including 25 from calibration. The reader rejected both a split floor at 916 and a relocation from (13,5) to (12,5) at 1461 in memory while the original audit and aggregate numbers were unchanged.

The reader checks the recorded geometry and complete observation history. The native replay remains responsible for the gain and loss response. Legal second-request counts come from the matched audit records.
