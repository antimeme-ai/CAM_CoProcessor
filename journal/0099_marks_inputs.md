# 0099 · Drawings and contact geometry

## Subplan

Implement [phase 1](../docs/MARKS_PLAN.md) only. Generate the illustrated cases, both panels of new work and their controls from [Studies 33](../papers/frumentarii/33_stencils.md), [34](../papers/frumentarii/34_forecasting_marks.md) and [35](../papers/frumentarii/35_unseen_relations.md). Recompute equivalence classes and connected clusters before assigning splits. Keep original bands, numerical IDs, parent and group membership separate from the model input.

First exercise the missing API with specification tests. Check drawn cells independently, including discs, cap placement, marker priority and detached movement. Verify paths against Euclidean distance to each finite segment, set containment, contact ceilings and the published rotation and missing-contact witnesses. Compare all caps on the original and least drawing. Verify the input-only counts, collisions, group boundaries and stress pair invariants in [reviews 43](../docs/reviews/43_marks_geometry.md) and [44](../docs/reviews/44_marks_geometry.md).

Extract the existing geometric primitives for shared use without importing any Advance response constants. Compile from bands alone. Emit a sorted numerical drawing index and geometry audits to a fresh directory, with optional comparison to the archived Advance bands. Check the command, isolated imports, reference hand drawings and unchanged Advance path order and features. No training, outcome generation or execution of the physical solver in this phase.

## Red

`python3 -m unittest -v tests.test_marks_inputs` failed at import with `ModuleNotFoundError` on `scripts.marks.grids`. The two-marker repeated-center test uses sites 64 and 164. Moving the low marker to 114 would instead give a valid east-facing placement.

After the seven drawing checks passed, the command test failed on the missing `scripts.marks.input_audit` module. With the counting routines present and the alignment and edge assertions added, the same test failed on the missing `publish` entry point.

## Geometry

[Drawings](../scripts/marks/grids.py) exposes `make()` with the original bands under `.grid`, strictly increasing 32-bit IDs, panel, fold, geometric group, parent and matrix number. The two hand groups have parents 9001 and 9003. Ordinary parents start a sibling family, detached parents start a pair, and the equivalent controls point back to their own original. The 76 relation matrices precede Plus, Near and Far at 76, 77 and 78.

`compile_grid(grids)` consumes only the integer bands, preserving batch order. It finds the two distinct demands, constructs seven distinct legal paths, calculates [E](../papers/frumentarii/26_effective_limits.md) from both radii and replaces U in a copy by C. It emits `.sites`, `.needs`, `.paths`, `.bits`, `.caps`, `.reduced`, `.effective`, `.features` and `.wide_only`. The last entry asks about every pair of wide dwells in [Study 29](../papers/frumentarii/29_which_questions.md). Both batch types support `.take(index)`, including repeated rows. The [shared geometry](../scripts/advance/shape.py) keeps the existing Advance exports available in `scripts.advance.footprints`. Only the latter knows the old response constants.

## Green

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 -m unittest -v tests.test_marks_inputs
python3 -m scripts.marks.grids NEW_OUTPUT_DIRECTORY
```

All eight [input tests](../tests/test_marks_inputs.py) passed. The independent distance check covers all 685 paths at both radii. All 12,481 E maps agree with the earlier implementation. The [audit](../scripts/marks/input_audit.py) checks every segment minimum before and after reduction. I also reconstructed the cells of each of the 2,432 relation and 5,292 ordinary drawings by the individual squared-distance test, verified the legacy feature examples for the nine Advance development jobs, and checked formatting and lint on the changed Python files. No outcomes entered these comparisons.

Add `--advance outputs/advance/v1` to compare with the 4,815 archived bands. Two runs with different hash seeds produced byte-identical reports in about 12 seconds each. Of 72 archived drawings meeting the marker and path rule, 18 use matrix 46 in fitting group 29 and 54 use Far.

## Read the audit

- `index.tsv` and `panels.tsv` use panels 0 through 4 for hand, relations, ordinary shapes, detached and equivalent drawings. Folds 0 through 3 are development, fitting, tuning and held. Limited excludes the 279 impossible drawings. Seen counts drawings sharing a key with fitting. The three keys are the complete menu, the 98 features and the same features with the wide-dwell bit.
- `coverage.tsv` numbers the four query keys in Study 35 order starting at one. `unseen.tsv` lists the 48 absent local occurrences with the first bit most significant. Positive and sufficient count siblings by cap alone. Neither measures how a body responds.
- `stencils.tsv` numbers the five keys in Study 33 order starting at one. `edges.tsv` numbers the axes from one in drawing order, with alternatives from zero. The 448 held relation edges include 88 equal-key tips. The 2,700 held shape edges include 36 equal-key high permissions.
- `overlap.tsv` removes the witness and compares aligned binary work, role-marked work, individual components and work marked without distinguishing roles. The near column counts component pairs within two sites after alignment. Diagonal rows count each ordered component pair including self. Equivalent controls are already checked by C. The optional older bands use panel 5 and have their menu matches in `archive.tsv`. Independent cropped-array rotations give 11, 7 and 8 unmarked relation shapes in fitting, tuning and held respectively. Five of eight held shapes occur in fitting. No common marked shape crosses those folds.

## Independent review

I checked the marker direction, signed tip offsets, contact order, translated component boundaries, cap preservation, cluster-size conventions and extraction of geometry from Advance. I compared the compiled reports with the previous independent placement screen, local-pattern counts, the cross-panel neighbor 11128 and the published hand drawings. The [input index](../docs/results/marks/inputs/index.tsv) covers 12,481 IDs, including every specified stress case. The [panel summary](../docs/results/marks/inputs/panels.tsv) preserves the geometry limitations reported during design. No additional split or contact rule was needed.
