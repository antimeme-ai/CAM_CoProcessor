# 0010 · 2026-12-29 · One observation on a new setup

The [physics design review](../docs/reviews/01_design_physics.md) exposed two opposing effects of a single update. The [plan review](../docs/reviews/02_plan_physics.md) clarified setup identity, right-censoring and the complex response calculation. I kept physical records behind the observer boundary, fitted speed-specific responses and compared transfer to all conditions against transfer within the measured speed. The stationary comparison uses separate impacts.

## Development checks

- Before creating `scripts/force/`, `python3 -m unittest discover -s tests -p test_force.py -v` failed with a missing `scripts.force` module.
- After implementing the numerical functions and archive readers, 14 tests passed. I then added two checks for reporting. `python3 -m unittest -v tests.test_force.ReportingTests` failed with missing `scripts.force.report` and `scripts.force.__main__` modules.
- With both adapters in place, `python3 -m unittest -v tests.test_force` passed all 16 cases. Independent checks include a known AC and DC signal, scrambled worksheet addresses, reversed source order, hidden-label perturbations, a tied decision with exact expected regret, an unequal-amplitude complex hammer response and the earlier rounded measurements.

## Real records

`python3 -m scripts.force --impacts --tables docs/results/force` read six verified ZIPs in 2 minutes 33 seconds on the development host. I reproduced all 90 load labels at the audit’s 0.01 N precision, the two identical 02 payloads, and all 12 stationary peak frequencies. Recalculating the 396 rows of errors, choices and tied regret from the published tables agreed within 0.000000016 N after rounding. In a separate tree containing the force and corpus modules, tests, study 03 manifest and four load originals, the 16 tests passed and `python3 -m scripts.force` printed the same nine transfer comparisons. Requesting the missing impact records stopped with source ID 3040 and a restore command.

The [results](../docs/results/force.md) reproduce the sign reversal from the earlier review. On the whole-machine holdout the same observation changed mean regret from 14.14 N to either 26.04 N or zero. Using full-precision input changes one rounded MAE from 24.68 N in the review to 24.69 N. The two related-direction holdouts do not show the same benefit. A gain update with zero regret still misses by 23.69 N on average. Keep both prediction and decision scores, and keep the stationary response separate.

## Independent implementation review

The [reviewer](../docs/reviews/03_code_force.md) found that the reader accepted a conflicting unit label or setup title and an inconsistent impact-channel origin. On the old reader, three worksheet cases (B3, B5, A1) and two one-sample origin changes (IHF or AIH) failed to raise. I checked the fields against both original workbooks, required exact B3 through B7 labels and the setup title, and required zero origin on both channels. A synthetic one-sample delay independently checks phase at 1,000 Hz. All 17 tests passed after these changes.

The review also noted that binary64 fits can separate mathematically equal gaps. I retained exact comparisons at computation precision and documented the limitation. Repeating the source rankings with rational arithmetic from the displayed labels chose the same minimum and maximum disagreement in all nine cases.

I repeated the documented commands with the revised code in a standalone tree containing only the package, tests, corpus utility, 03 manifest and the six originals. The corpus command validated six existing files offline. All 17 tests passed. The full replay ran in 3 minutes 14 seconds and produced byte-identical console output and four identical TSVs.
