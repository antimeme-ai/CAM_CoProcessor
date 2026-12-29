# Code review 03 · Force calibration and measurement identity

Reviewed [the force package](../../scripts/force/) and [tests](../../tests/test_force.py) against [design §4](../DESIGN_SPEC.md#4-can-one-observation-calibrate-a-new-body) and [plan §5](../IMPLEMENTATION.md#5-measure-the-effect-of-a-calibration). The first 16 tests passed. I reproduced two import failures using altered copies in memory. Both are resolved in [the revised reader](../../scripts/force/evidence.py), SHA-256 prefix `c036e2b8cbb3`. All 17 revised tests passed, including the one-sample phase oracle.

## 1. Numerical agreement can conceal inconsistent units

In workbook 3031, changing the unit in B3 or B5 from inches to millimetres left all 18 passes accepted. Changing the setup title to a different holder and Y direction also passed. The original reader checked the numerical properties and only a prefix of the title. The revised reader checks the full title and B3 through B7. I repeated all three cases and confirmed rejection. The original declarations in 3031 and 3036 agree with the intended interpretation.

## 2. Equal sampling rates permit a relative phase offset

I checked all 200 selected impact headers in 3040 and 3042. Both force and acceleration declare zero time origins. In one record per experiment, changing only the acceleration origin to one sample later previously yielded identical accepted transforms. This conflicts with the simultaneous samples assumed by H1. The revision enforces both origins, and both altered records now fail.

## Independent calculation

- Recomputed the [load labels](../results/force/loads.tsv) for experiment 01 setup 1 pass 3 and experiment 02 passes 1 and 7. I used whole-block Euclidean norms, inclusive percentiles and explicit contiguous runs. All nine values across the three fractions agreed within 10⁻⁷ N. Only the second experiment's first pass reached the recording end among these cases.
- Refit the two speeds separately by the normal equations with exact fractions from the eight-decimal table. All choices matched in [396 trial rows](../results/force/trials.tsv), including ties. The largest prediction difference was below 2 × 10⁻⁸ N. Every metric of [228 policy rows](../results/force/policies.tsv) agreed within 10⁻⁶ N, including the five-choice sensitivity. The smallest winning margin outside persistence was 0.1469 N.
- The [observer](../../scripts/force/model.py) receives the two source fits and one shared descriptor with its reading. Query measurements enter scoring only. The six-reading diagnostic stays separate. I found no leakage or weighting error.

Ties refer to stored binary64 values. Parallel source loads (80, 87, 94, 101, 135, 210) N in calibration order and those same loads plus 40 N can produce a fitted gap of 40.000000000000014 N on pass 6. This distinguishes numerical equality from an assertion of physical resolution. It does not change the recorded comparisons.
