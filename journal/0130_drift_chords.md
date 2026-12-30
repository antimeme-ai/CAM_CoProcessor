# 0130 · Which measured length is comparable?

## Subplan

Implement only the measurement and uncertainty arithmetic in [section 2 of the plan](../docs/DRIFT_PLAN.md#2--readers). Keep delivery, prices, policy predictions and scoring out. A separate adapter will supply the paid sample prefixes. Use zero-based sensor row order exclusively. Keep the lower and upper calculations independent.

1. Make minimal numerical fixtures with a known lower or upper nominal length, rotated and translated actual endpoints and chosen changes. Test the order of subtraction at a strict price boundary, actual vectors in different frames, absence of an endpoint, a reordered nominal prefix, a changed upper site and invalid times. Check the actual projected variance with anisotropic matrices at both endpoints, with a missing block and with a small invalid eigenvalue.
2. Use 25 asymmetric 3D points for the plate. Compare proper-rotation residuals with a direct calculation on translated and rotated instances. Challenge a reflection, swapped index grid, wrong scale, incomplete reading, nonfinite value, incorrect assignment and the [perturbation bound](../docs/reviews/67_drift_geometry.md). Record the fixed mapping's rank, RMS, next-best margin and stability separately from whether the chord was acceptable. No adjustment of correspondence after seeing a new result.
3. After the numerical checks, test the original pilot through the input reader. Require five independent timing, measurement, alignment, cadence and fee examples to agree in their original units. Repeat on the two alternate chords with the same lower decisions when available. Keep all other numerical visits out of these tests.

## Results

The synthetic fixtures initially could not import the measurement code. The implemented [numerical reader](../scripts/drift/chord.py) matched rotated and translated observations, kept scale changes and correctly refused a displaced but correctly oriented plate at the registration boundary. The first implementation could accept a reference chord in error by 1.8 × 10⁻¹⁰ even though the two individual positions differed from accepted ones by less than 10⁻¹⁰. The new failing example led to checking both the template and the recorded nominal span. Computations also reject nonfinite results on artificially extreme finite inputs.

All nine [tests](../tests/test_drift_chord.py) passed. The [independent review](../docs/reviews/69_drift_chords.md) compared 2,048 rigid fits and 1,024 covariance pairs and replayed the reference scan's registration counterexample. A proper rotation in the objective does not establish a general guarantee of site identity. With the original pilot adapter the two scale ranges, November slope and exact June fees agree with the prior calculations.
