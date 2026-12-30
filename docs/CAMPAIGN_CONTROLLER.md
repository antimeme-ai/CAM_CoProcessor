# A measurement on one piece can save work on another

[Run the simulator](CAMPAIGN_RUN.md) · [Study plan](CAMPAIGN_PLAN.md) · [Controller packages](results/campaign/controller/index.tsv) · [Issued ledger](../journal/0163_campaign_release.md)

The tool has four pieces. After eight paid operations it knows that two cannot be finished. The other two could already meet the drawing. It can treat them both, or it can pay to check one, then act on the answer. **Which piece is worth checking first?**

Use a checkout with NumPy and Rust. The first command restores a fitted width-seven JEPA, prices the options on CPU and emits a 285-byte controller. Only the simulator receives the four actual profiles.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=docs/results/campaign/controller
out=$(mktemp -d)
cargo build --release --bin cam-campaign
python -m scripts.campaign.portable "$d/301.npz" 3010 13 --row 3 \
    --expected 89a06fed680bb0118919267f793b6965bea47f8c3e4cda371df57d994d899a26 \
    --write "$out/plan"
target/release/cam-campaign trace 13 "$out/plan" 0 0 12 22
target/release/cam-campaign trace 13 "$out/plan" 0 0 12 20
```

## Before the reading

The west depths are 1, 1, 2 and 3. Count pieces from zero. Row 3 means no previous north purchases, one waiting piece of type 2 and one of type 3. Strokes cost 12 and checking a point costs 6.5. Fee 13 specifies that price in half units. These are experimental units. Compare the forecast, the true expectation and each realized outcome below.

| Action | JEPA forecast | True expectation | Realized net change, first trace | Realized net change, second trace |
|---|---:|---:|---:|---:|
| Treat both | 0 | 0 | 0 | 0 |
| Check piece 3, always treat piece 2 | −0.3660 | −0.3950 | +5.5 | −6.5 |
| Check piece 3, check piece 2 only after a low | **+0.0393** | **+0.403375** | +5.5 | −1 |
| Check piece 2, check piece 3 only after a low | −0.0102 | +0.370875 | +5.5 | +5.5 |

All gains are relative to immediate treatment. A paid low requires treatment on that same piece first. True expectations use the evaluation population conditional on the west readings. They average over all remaining uncertainty. These two examples share a real high north on piece 2. That fact is hidden from the controller. Even a plan with positive expected value can lose on particular pieces.

Byte 7 means check the type 3 piece and commit, **before reading**, to checking its companion only after a 1. JEPA prices that first purchase alone at −0.365973. The plan to inspect the companion on a low contributes +0.405236 including the chance of that low. Adding gives +0.039263. The actual population gives −0.395 + 0.798375. The controller gets the decision right here and substantially underprices the benefit.

## After the reading

- With profile 22, piece 3 returns 2. The tool can certify it immediately. It treats piece 2 without checking. Five strokes, five points and two finishes earn **19.5**.
- With profile 20, piece 3 returns 1. It must receive treatment before the committed check on piece 2. That check returns 2 and saves a stroke. Five strokes, six points and two finishes earn **13**.

Treating both would earn 14. Even when the survey finds that a piece was already complete, a controller that cannot certify it on earned evidence has to keep working. Read the actual remaining and lost depths in the separate survey.

## Change one assumption

```sh
python -m scripts.campaign.portable "$d/301.npz" 3012 13 --row 3
python -m scripts.campaign.portable "$d/301.npz" 3010 14 --row 3
python -m scripts.campaign.portable "$d/221.npz" 2211 13 --row 3
python -m scripts.campaign.portable "$d/222.npz" 2221 14 --row 3
```

Method 3012 retains the same two individual forecasts from JEPA and removes their dependence. Both immediate means are still negative. It treats both pieces. With the original dependence at price 7 the model also treats both. The eight-component mixture on full logs, 2211, forecasts +0.405312 on byte 7 at price 6.5. The same estimator on ordinary productive work, 2221, would still try byte 6 at price 7. It predicts +0.014212 there. The true expectation is −0.37725.

The first balanced task, first acquisition log at 512, and first neural start were [specified in advance](CAMPAIGN_PLAN.md#6--issue-decisions-without-the-evaluation-laws). These trace examples illustrate one decision in that sample. The study comparison includes all tasks, logs and starts.

## What travels with a fitted tool?

The [index](results/campaign/controller/index.tsv) describes 14 independent files, 30 estimator and planner combinations, and two prices each. Each contains one synthetic acquisition, its input rule and address, any fitted parameters, the retained raw prediction, release identifier, prices, method numbers and exact delivered choices. No task laws, prospective profiles or physical surveys travel with the package. Only one file is needed to compile a price. See the [method key](results/campaign/methods.tsv) for the numerical identities.

| File numbers | Estimator |
|---|---|
| 101 | Smoothed updating predictor |
| 151, 181 | Smoothed pair frequencies and their rank-seven projection |
| 221–225 | Eight-component mixtures on full, productive and three extended acquisition rules |
| 241, 242 | Generator-aware grid on full or productive logs |
| 301, 351 | Width-seven JEPA and matched categorical model |
| 361, 371 | Signed neural returns and single-answer network |

`--expected` checks the package column, a fingerprint of all the numerical arrays including shapes and dtypes. The paid log and each compiled action file also have individual fingerprints. Every invocation checks the estimator, rederives forecasts from the data and parameters, recompiles choices at both prices and checks alternate commitments. The neural programs require no training framework to restore. A match verifies the predictions from the given parameters. Establishing how those parameters were trained and which served in the full experiment requires reproducing the [published release](CAMPAIGN_RUN.md#run-the-comparison). A new numerical environment can fail exact comparisons near ties. Check discrepancies before using new outputs.

To verify all 60 delivered policies against the published index, run `python -m unittest tests.test_campaign_published`. SHA-256 of the index in this checkout is `678668f7010c4201237eb875e74250dfc1e84e14fba042acd56f136ab66926dd`. To repeat the export after preparing the full comparison release, run

```sh
p=outputs/campaign
python -m scripts.campaign.sample "$p/final-fit" "$p/final-issued" "$p/controller" \
    --panel 1 --expected 70dfb212a883cd4754019acb7e7d13859dc64a05f14721ea44abefc5ac1d1aac
cmp "$p/controller/index.tsv" docs/results/campaign/controller/index.tsv
```

To verify the conditional expectations in the example separately, use the following small evaluator. With two finishable pieces on different types the probability of each slot is still 1/8 because west was drawn independently. The conditional probability of a high on a type in that slot is one minus its low probability. This calculation needs no fitted predictor.

```python
from fractions import Fraction
from scripts.campaign.population import task

rows = task(1, 0, 0).tolist()
for fee in (13, 14):
    for first in (2, 3):
        now = later = 0
        for slot in rows:
            a = Fraction(slot[first-2][0], 100)
            b = Fraction(slot[3-first][0], 100)
            now += 12*(1-a) - Fraction(fee, 2)
            later += a*(12*(1-b) - Fraction(fee, 2))
        print(fee/2, first, float(now/8), float(later/8), float((now+later)/8))
```
