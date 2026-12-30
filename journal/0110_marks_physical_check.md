# 0110 · Which proposed histories could the tool reach?

## Subplan

The [phase 6 check](../docs/MARKS_PLAN.md) audits all proposed contacts after forecast release. The [virtual replay](0108_marks_virtual.md) handles chosen trees separately. Use the original bands and an independent implementation of the [stock and sensor law](../src/geometry.rs). No learned table, path matrix, prediction, price or policy determines a physical answer.

1. Write tests before implementation. Match the five [published hand cases](../papers/frumentarii/34_forecasting_marks.md) and a separate scalar count over the 21 priors. Exercise altered records, rejected proposals, retained endpoint depths, misordered markers, zero readings, contradictory limits and mandatory completion. Include a mixed group in which an individual finish still needs an observation.
2. Locate both demands on the drawing. Build literal discs at every center of each of the seven menu paths. For all eight bodies apply every opening and follow-up on 225-site stocks. Check the first 17 fields and the four terminal fields, including samples and minima. Include all three paid probes at either position. Reuse an expansion only for identical ordered marker positions.
3. Check raw upper and lower bands on the stock and compare with the supplied cap and marker tests. Require the opening to fit the entire prior. For each member consider all peers reporting the same opening reading. Require second admission by every peer and stop on unanimous completion. Report all candidates, admitted and reachable ordered histories separately, retaining member multiplicity inside each starting support.
4. Run only on the hand examples and synthetic drawings during implementation. Record the counts, runtime and limits, then return the checker for independent review.

## First run

Before implementation `python3 -B -m unittest tests.test_marks_physical_check` failed with `ModuleNotFoundError` on `scripts.marks.physical_check`.

## What the checker measures

Call [`check(grid, t, u, caps, needs, index)`](../scripts/marks/physical_check.py) with the original 225 lower and upper pairs per drawing. Supply byte arrays and an integer index mapping each drawing to its T and U matrices. It checks every referenced matrix. The caller must bind the original drawing IDs and order. The checker reads no calibration, projection, forecast, action tree or physical trial file.

For each placement and body, simulate 115 first actions and 115 × 115 ordered pairs. A second probe reads the first stock. A first probe leaves fresh stock. A sweep visits two adjacent centers and samples the greater site ID. Verify upper limits and lower demands separately against all 225 sites. Removal is irreversible, so any upper violation on the first action persists in the terminal stock. A rejected history can still have an accurate hypothetical reply.

Every reported matrix has one row per drawing and one column per [support](../scripts/advance/data.py). A member contributes one unit in each support that contains it. This gives 49 support and member combinations per drawing. The nested `cuts` report excludes probes from both positions. A free stop never counts as a proposed action.

| Field | What one unit counts |
| --- | --- |
| `first` | Member and opening permitted for the entire starting support |
| `completed` | Such an opening with every survivor of that member's reading already finished |
| `proposals` | Member and ordered action pair before either admission test |
| `admitted` | Such a pair with a permitted opening and second action permitted for all survivors of the reading |
| `reachable` | Such an admitted pair whose opening did not require a stop |
| `stopped` | Admitted pairs excluded at mandatory completion |

The one-dimensional `individual` and `individual_reachable` sum the eight singleton columns of `admitted` and `reachable`. A member may finish alone and still face another contact in a larger support. These are counts of possible histories. They do not reveal which support was earned on A or which plan a forecast selected.

## Checks

`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B -m unittest tests.test_marks_physical_check tests.test_marks_contact` passed all nine tests. The [independent count](../tests/test_marks_physical_check.py) groups members by reading one opening at a time. It matched every column on the five hand drawings, three constructed cases and a separate check on twelve synthetic drawings with random ceilings. Changing one U field on a rejected pair failed the check, as did changing one of two matrices for the same placement.

| Hand drawings 9001–9005 | All actions | Cuts only |
| --- | ---: | ---: |
| Singleton proposals | 529,000 | 501,760 |
| Individually admitted pairs | 66,568 | 57,556 |
| Proposals across 21 supports | 3,240,125 | 3,073,280 |
| Allowed opening members | 7,728 | 6,993 |
| Mandatory first finishes | 0 | 0 |
| Reachable pairs across supports | 281,281 | 237,118 |

On an open synthetic blank, two members of support 17 would finish on 24 and 36 openings respectively if identified. They return identical first readings. Only 24 openings finish both, so mandatory stopping removes 48 × 115 otherwise admitted pairs from that support. On a second drawing every path cap is zero. Support 255 permits only the three probes. Support 238 also permits seven paid zero cuts, leaving 600 reachable member and pair combinations.

One CPU run took 0.56 seconds on the five drawings and 2.87 seconds on 100 rows repeating those placements. Each distinct placement requires a fresh stock expansion. No held inputs or forecasts entered this check.

[Independent review](../docs/reviews/50_marks_records.md) confirmed the counts on staggered openings, nonuniform limits and same-row markers. In the staggered case mandatory stopping removed 8,737 of 105,936 admitted member and action pairs. Before counting require every supplied matrix to be paired with its actual drawing in the forecast loader.
