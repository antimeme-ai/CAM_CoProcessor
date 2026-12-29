# Three bits of advance information

This directory preserves the first [predeclared experiment](../../ADVANCE.md). Its [plan](../../ADVANCE_PLAN.md) specifies that ordinary messages must be saved before any computation of the disconnected oracle or the held outcomes.

## First messages

The [ordinary table](ordinary/normal.tsv) contains one integer per B and predictor. The first 1,152 rows are the comparison. The last 24 are uniform controls at 15 and 16. Column 9 is the shared descriptor for both published and refitted rows. Columns 11 and 12 are the full-band and footprint neighbors. Each remaining column is 100 × arm + seed. Only the integer goes to A.

The [wider price estimates](ordinary/wide.tsv) retain the integer numerator in each column and denominator n for both neighbors and the five cost regressions. [SHA-256 digests](ordinary/sha256.txt) cover both tables. [Separate digests](ordinary/deployment.txt) identify every deployed array archive and the selection table. The first run used [this forecasting code](https://github.com/antimeme-ai/CAM_CoProcessor/tree/2d699b741a01e431c5d8e8eb0917638bed5647b5/scripts/advance).

## Read the tuning results

[Selected fits](training/selected.tsv) use seeds 11, 23, 37, 53 and 71 in that order. The [arm numbers](../../../scripts/advance/network.py) are 1 Direct, 2 Price, 3 Joint, 4 Raw, 5 Full raw, 6 Fixed, 7 Shuffled, 8 Spread only, 9 Blank only, 10 Mixed only, 11 Admission only, 12 Reading withheld, 13 Histogram, 14 Histogram plus sites and 15 Longer Direct. Rate indices 0–2 give 0.0003, 0.001 and 0.003. Auxiliary indices 0–3 give zero, 0.03, 0.1 and 0.3. Ranking uses 1. Every arm transmits a single integer.

- The three tuning rounds preserve [45 direct and price fits](training/round1.tsv), [90 predictive fits](training/round2.tsv) and [35 controls](training/round3.tsv). The [selected scores](training/round4.tsv) are **tuning results**. The two columns for inference time refer to Python evaluation of all 384 tuning goals. [Preparation](training/preparation.tsv) steps 1–7 measure bank loading, the rule, footprints, fitting the table, bounds, simulated questions and saving. Times are seconds.
- The [iteration records](training/iterations.tsv) omit the constant sum of singleton declarations. Starts 1, 2 and 3 mean seven, independent eight and nested eight. [Initial and final prices](training/rows.tsv) use stage 0 then 1. [Assignments](training/assignments.tsv) keep the incumbent on ties. [Chosen start and fallback](training/decision.tsv) also give the RMS of centered training totals. [Bounds](training/bounds.tsv) restore the constant. Tables 1 through 8 give fitting mean, hindsight blind, best code from published rows, refitted rows, seven, independent eight, nested eight and privileged exact. These are attainable ceilings for those rows with access to the true B prices.
- [311.bin](311.bin) contains the Joint student for seed 11, the active price dictionary and an explicit fallback. The other learned parameters are reproducible from the [fitting revision](https://github.com/antimeme-ai/CAM_CoProcessor/tree/5eaf2f998942009a07265f232b81c3b62ea7ce82/scripts/advance). The first run used 18 CPU workers and [5,883 steps](training/budget.tsv) for Longer Direct. Each other fit used 2,400.
