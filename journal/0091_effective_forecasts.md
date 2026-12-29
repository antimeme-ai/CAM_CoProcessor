# 0091 · Keep two views of a drawing

## Scope

Implement [step 1](../docs/EFFECTIVE_PLAN.md) only. Add `Problem::effective_depths` returning E, computed from the dwell supports shared with the physical law. It concerns a fresh blank, full horizon and sitewise limits across bodies. Construct C at the interface to the two predictors. Give the observer, scoring and B solver only the actual drawing.

## Checks before implementation

Use independent lattice distances to enumerate achievable site depths at each level, without consulting the predictor or its generated results. Check all segment minima before and after reduction, idempotence, the 153 necessary caps, impossible demand and the reach of a wide disc at the boundary. Run identical interactions with both drawings from blank. Check body-dependent histories, admission and a fault causing different losses under equivalent ceilings.

Test operations 3 and 4 by reading numerical bytes independently of Rust. Compare every original batch field to the existing command and the pair suffix byte for byte. Test tight arithmetic, mixed grids, connected vs disconnected methods, malformed requests and the maximum batch. Keep the existing forecast protocol. Reassign an old malformed-operation test to a code still undefined in the new protocol.

## Related research

A new collection of papers, models and engineering data is available for inspection. Separate readers are assessing paper relevance, predictive modeling and actual data. Use the existing formal experiment here. Evaluate any additions to the corpus and the next design separately. This small, deterministic arithmetic needs no remote accelerator.
## First run

`cargo test --release --test effective` failed to compile because `effective_depths` did not exist. Three numerical browser protocol tests failed on the old command rejecting operations 3 and 4. After implementation all four new Rust tests passed. The 17 Python lab tests passed with the full Advance data and fitting deployment. The maximum batch response had 393,967 bytes. One native run on the 1,176 original jobs took 0.60 seconds for operation 1 and 1.23 seconds for 3. Use straightforward repeated inference for the census. Clippy and Ruff passed.
## Review

[Geometry](../docs/reviews/39_geometry.md) recomputed edited limits on 1,176 drawings, including 83 with an impossible requirement. [Prediction](../docs/reviews/39_model.md) checked both views against the scalar release and all lookup fields on a separate batch and tried 81 invalid requests. [Physical outcomes](../docs/reviews/39_observer.md) compared original traces and exact declaration vectors on 20 pairs. No material defect found. Added the three suggested topology regressions, including a change from two work regions to four. They passed.
