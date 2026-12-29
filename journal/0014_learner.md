# 0014 · 2026-12-29 · A matched student for probe selection

Implemented the [learner](../scripts/pockets/learner.py) in NumPy against [design §3](../docs/DESIGN_SPEC.md#3-jepa-as-a-candidate-for-directing-attention) and [plan §4](../docs/IMPLEMENTATION.md#4-train-and-compare-attention-rules). The [JEPA study](../papers/frumentarii/06_jepa_foundations.md) motivates prediction in a learned space. Here both the patch encoder and the predictor receive gradients. The target is a four-reading spatial patch on an already machined specimen. This is a supervised scoring experiment with a joint auxiliary loss. It learns no transition of the machine.

## What survives training

A context of eight values feeds a 16-unit tanh layer. Concatenate that output with either three spatial coordinates or those coordinates and five descriptors. A 24-unit tanh layer and two linear maps produce the four-channel vector p and a scalar. The student retains only these four layers and a blind-mode flag. Scoring uses the scalar directly, including negative outputs. Blind training and replay suppress context columns 2 through 6, zero-based. Presence, count and distance stay visible.

| Model | Student with 8 query fields | Student with XYZ | Additional training parameters |
| --- | ---: | ---: | ---: |
| Direct, regularized direct, blind direct | 849 | 729 | 0 |
| Raw patch, regularized raw patch | 849 | 729 | 20 |
| Joint, blind joint, shuffled joint | 849 | 729 | 112 |

Counts include biases. The raw projection maps p to four signed readings. The joint target branch maps those readings through 12 tanh units to a linear vector v. The objective uses mean squared scalar error against the magnitude of the first signed reading. Raw and joint add a coordinate-wise mean square with weight 0.25, predicting the patch or v respectively. The shuffled control permutes complete target patches within each batch and preserves the scalar association.

The [variance and covariance study](../papers/frumentarii/08_jepa_objectives.md#vicreg-as-a-transparent-alternative) gives the derivatives. For each regularized branch, use 0.1 times the mean standard-deviation shortfall below one and 0.02 times the sum of squared ordered off-diagonal covariances divided by four. Use sample covariance, 0.0001 inside the variance square root and zero hinge derivative at equality. Regularized direct and raw apply both terms to p. Joint applies them to p and v. Constant outputs still have zero penalty gradient, so a nonzero penalty alone gives no assurance of useful variation.

Use separate PCG64 streams `[seed, 1]`, `[seed, 2]` and `[seed, 3]` for student initialization, training heads and patch permutations. Initialize each matrix uniformly within ±√(6 / (input width + output width)) and biases at zero. Each 64-row batch gives one Adam update with step size 0.003, moments 0.9 and 0.999, bias correction and 10⁻⁸ outside the square root. Return the final student. The caller supplies the same ordered batches across arms.

## Checks with synthetic arrays only

The [tests](../tests/test_pocket_learner.py) first failed to import the missing module. After the architecture and gradients landed, hand losses and numerical derivatives passed while the optimizer and blind-fit cases still failed on missing functions. After implementing Adam and fitting, all nine tests passed. Reproduce with `OPENBLAS_NUM_THREADS=1 python3 -m unittest -v tests.test_pocket_learner`.

- With three query columns, seven synthetic examples and central step 10⁻⁶, the independent scalar calculation differed from the analytical gradients by at most 2.09 × 10⁻¹⁰ across all 841 joint parameters and 2.25 × 10⁻¹⁰ across all 749 regularized raw parameters. The nearest standard deviation lay over 0.23 from the hinge. Separate hand calculations exercised active and inactive channels, repeated columns and exact collapse.
- A two-case check used a purchased reading r of −1 or +1 at a fixed location with identical absolute statistics. Each training patch was (1 + 0.5r, −r, r, 0). After 600 updates with seed 11, direct predicted 0.5 and 1.5, joint 0.501 and 1.501. Each blind arm gave one value for both cases. This checks access to the reading and supplies no evidence about discovery utility.
- For a timing check, draw standard normal arrays of widths 8, 8 and 4 in that order with `default_rng([11, 0])`, 38,400 rows each. Fit each arm three times with seed 11. On the shared CPU with Python 3.14.10, NumPy 2.5.5 and one BLAS thread, median elapsed time per 600 updates ranged from 0.41 to 0.81 seconds across arms on the corrected code. Direct took 0.41 s, raw 0.50 s and joint 0.81 s. Repeated fits returned bitwise-identical scores and vectors on the first 200 rows. Times exclude data construction, replay and reporting. No pocket measurements entered these checks.

## Independent review and correction

A repeated candidate could win solely from its position in a batch. On the original code a matrix-vector kernel reduced the last rows differently, giving two bitwise-identical vectors scores of 0.027287387378039006 and 0.027287387378039013. That difference selected row 4 over row 0. A new exact tie test failed in all six cases across both widths, with five and 199 rows.

The shared training and prediction path now sums the four scalar products in the same row order. All ten tests pass. On synthetic probes I checked the first 200, reversed, repeated and shorter sets down to one row, preserving exact scores and vectors for all arms. The independent reviewer confirmed equality on 5,100 synthetic arrays and checked 240 gradient directions by complex steps across all arms and widths.
