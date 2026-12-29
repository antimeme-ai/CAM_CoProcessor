# Reproduce the effective limits experiment

For the outcome see [the report](../effective.md). The [design](../../EFFECTIVE.md), [plan](../../EFFECTIVE_PLAN.md) and [implementation](../../../scripts/effective/) specify the domains. This is a new evaluation of the existing [311 model and price table](../advance/311.bin). It needs no fitting, downloads, GPU, external services or machine.

Run from the root using Rust 1.88+, Python 3.11+ and NumPy 2. Use a new directory. Adjust thread counts to suit the CPU. The first run used Rust 1.99.1, Python 3.14 and NumPy 2.5.5.

```sh
set -eu
cargo build --release --bins
exe=target/release/cam-advance
run=outputs/effective-repeat
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CAM_THREADS=18
mkdir -p outputs
mkdir "$run"
"$exe" bands "$run/grids"
python3 -m scripts.effective census "$run" "$run/first" --workers 20
"$exe" bank compare "$run/compare"
python3 -m scripts.effective score "$run" "$run/first" "$run/score"
for f in "$run"/first/*.tsv "$run"/score/*.tsv
do
    cmp "$f" "docs/results/effective/$(basename "$f")"
done
CAM_ADVANCE="$run" python3 -m unittest tests.test_effective_census \
    tests.test_effective_lab tests.test_effective_outcomes
```

To reproduce just the scoring, generate `grids` and `compare` and use `docs/results/effective` as the second directory argument of `score`. This command checks the digest of the complete [transition table](transitions.tsv) before using the equivalence to reuse outcomes. Altered intervention domains, physics or models need their own verification. A separate [Advance reproduction](../../ADVANCE_RUN.md) covers training and how the original comparison was kept separate.

## Which drawings and messages?

A job uses a 25 by 9 grid. Site i = 25y + x starts at zero. Each replacement has a site and a new ceiling. A missing slot uses (255, 0). All edits start from the original drawing unless the comparison explicitly exchanges two orientations. Predictor 1 is Joint seed 11, 2 is the geometry hybrid. The three-bit message is stored as a decimal integer. Code 3 is inactive. Code 8 in a tree comparison gives access to B's exact values. A missing second forecast has value 255.

- [Drawings](drawings.tsv) gives counts of original maps, maps tightened, sites tightened, maps with an impossible demand L > E, distinct reduced maps, sites where L > E, sites with positive U, positive sites with E = 0 and possible single-site changes before checking equivalence. Folds 0 through 6 are earlier, fit, tune, compare, lowered, uniform and development.
- [Original](original.tsv) gives the number of tightened sites and both messages under both inputs for each of the 1,152 comparison and 24 uniform goals. The remaining files concern ordinary goals.
- [Population](population.tsv) counts eligible jobs and interventions. Each case has one or two assignments. [Transitions](transitions.tsv) preserves the joint count `n` of original, first and second messages within each B, kind and predictor. Each row gives the first actual example in generation order. `i v j w` assign up to two sites. `i2 v2 j2 w2` give the paired alternative when present. To recover all occurrences use the [generator](../../../scripts/effective/drawings.py). The names “first” and “second” here refer to assignments to B, independent of the order of the pieces.

| Kind | Rule | Original sites |
| --- | --- | --- |
| 1, 2 | Single | No covering dwell, or covered with upper limit zero |
| 3, 4 | Single | Positive optional witness, raising or lowering |
| 5, 6 | Single | Other positive optional, raising or lowering |
| 7, 8 | Single | Required, raising or lowering |
| 9 | Exchange | Swap the two actual ceilings |
| 10 | Corners | Assign a pair of different positive limits to the left corners, then reverse |
| 11, 12, 13 | Active | Two, one or zero witness sites among two positive optional sites |
| 14 | Active | Two required sites |

A witness site is within radius two of (4,4). The active assignments place h+1 at the smaller index and h+2 at the larger, then reverse, where h is the larger original limit. Every paired assignment preserves the same histogram as its partner. Only Exchange necessarily preserves the histogram of the original.

## How to read an effect

One context fixes the original B, its new assignment or pair of assignments, a predictor and a first job A. It includes both pieces for each of eight stationary bodies. The old and new messages use exactly the same physical problem within the comparison. The first plan is selected from the released price table. A final sensor group passes into a fresh B. Compare a declaration with the same piece under the same body. A true declaration requires that the tool can establish completion.

- [Effects](effects.tsv) gives the result of a single B message change on all 576 As. Minima and maxima use the smallest A number on ties. [Totals](totals.tsv) weights these rows by their observed multiplicity. `n` counts assignments or pairs and `switch` counts different messages. `old`, `new` and `net` count declarations and their signed change, new minus old. `changed` counts different A request trees, split into changed `opening` and `later` only. `up`, `down` and `level` count contexts by sign of declaration change. The four combinations with `open` or `later` separate the two causes. `gain_a` through `loss_b` count individual pieces. `a_for_b` means losing A while gaining B on the very same body. `b_for_a` is its reverse.
- Scopes 1–14 match the kinds above. Scopes 101–104 collect Single, Exchange, Corners and Active respectively. Scopes 105–110 collect increasing singles, decreasing singles, positive optional singles, required singles, active pairs touching witness stock and positive optional active pairs. Scope 0 covers the union. Contrasts 1 and 2 compare the original to the first and second assignments. Contrast 3 compares first to second. Contrast 4 adds the available original-to-assignment comparisons once each. It excludes contrast 3. Each row lists jobs eligible and jobs with at least one switch.
- [Rates](rates.tsv) computes ratios within an eligible B and averages them equally over eligible Bs. The denominator for `switch` is assignments or pairs. Divide tree and up/down counts by contexts, old/new/net and individual gains and losses by all pieces, and within-body exchanges by body pairs. The counts acting as denominators have unit rates. The empty witness decrease stratum has no mean.
- [Jobs](jobs.tsv) sums over all As for one B. Original, worst and best are each one choice over that entire distribution, including the original. `parent` links related B variants. `pooled_net` adds the changes over all assignments. [First jobs](first_jobs.tsv) gives this same sum separately for each A. It counts gains and losses after netting the 16 declarations in each context. [Worst](worst.tsv) gives one witness for each strict loss in the worst column of the B table. It keeps the original when tied.
- [Examples](examples.tsv) records an extreme individual context for every observed sign, predictor and comparison type. Here `contrast` distinguishes edits (1) from exchanges of orientations (2). The `direction` column is the contrast number 1, 2 or 3 in the totals table. The four A and B masks encode declarations with body 1 in the low bit. Each opening is followed by up to four continuations in increasing reading order. Zero indicates stop or padding. The [command decoder](../../ADVANCE_RUN.md) uses simulator numbers.

## Physical controls outside the census

[Controls](controls.tsv) reruns both jobs for A3921 and B4517 under 15 assignments. Dwells and paths count changed caps against unedited case 2, each radius separately. Paths include dwells. `same_trials` checks all 21 selected B trees and their complete trials, including depths. `both_marked` counts positive final depths at both edited sites under codes 0 and 1 on all bodies, tested only for cases 12 and 13. `k` columns give the A plus B score on 16 pieces and `d` columns the count on B alone under each [entry mask](../../../scripts/workbench/protocol.py) in increasing numerical order.

[Openings](openings.tsv) gives the A opening representatives reaching the optimum when told B's true values. [Shared](shared.tsv) compares separate optima with the maximum sum using one common A opening. Every later choice may still specialize to the actual case. See [the calculation](../../../scripts/effective/controls.py) and [independent review](../../reviews/41_observer.md).
