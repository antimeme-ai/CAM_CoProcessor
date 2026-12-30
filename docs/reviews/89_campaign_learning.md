# 89 · Learning and reloading the pair code

I reviewed [training](../../scripts/campaign/learn.py) and [NumPy inference](../../scripts/campaign/nets.py) against [§5](../CAMPAIGN_PLAN.md#5--learn-a-pair-representation) using synthetic assignments on one CPU thread. The two numerical defects below are closed. All 16 network, learning and issue tests passed.

## A sign changed the fixed control

Use 128 campaigns each for (2,2), (2,3), (3,2) and (3,3). Repeat the same paid receipt on the first three pieces. On the fourth record (1,0), a failed west with unmeasured north. Smooth with 128 campaigns. Use address (0,0,1,1,0).

Renormalizing the bank a second time before decomposition reversed the first fixed column relative to the [finite control](88_campaign_spectrum.md). Its weighted inner product with the reference was −1. The target subspace survived but the paired random predictor retained its original orientation. At rate .03 and 96 updates this changed 23 of 285 shared policy bytes at each price. Using the already normalized bank once gave exact target agreement across 486 synthetic inputs and smoothing settings.

## Two failure paths

- With a −1000 output bias a single-answer probability can round to zero while log loss remains finite. I also forced this in the categorical model. Reload previously logged the rounded zero and rejected both fits. Retaining log probabilities restored agreement.
- A failed fit can leave zero parameters that pass a fresh numerical check in the single, categorical and direct models. Keep the training status with every checkpoint. I inserted a nonfinite start between matched valid starts in each architecture. [Replay](../../scripts/campaign/training.py) combined both statuses and [issuance](../../scripts/campaign/issue.py) delivered only direct treatment for the failed start at both prices.

## Independent checks

I rebuilt Xavier draws at twelve addresses, enumerated signed targets in both receipt orders and replaced Cholesky whitening with weighted Gram–Schmidt. Complex-step derivatives of the explicit objectives agreed with autograd across 8,313 coordinates, including detached blocks, within 1.7 × 10⁻¹⁵. At 96 and 384 steps the alignment and weighted probability loss identity held within 2.7 × 10⁻¹⁵ on the sign witness. Both fixed targets stayed unchanged.

On a separate synthetic log, repeated valid fits alongside failed fits matched isolated parameters exactly. Across all eight architectures at both checkpoints, NumPy reload and PyTorch issued identical decisions at both prices. These CPU checks leave accelerator agreement to the deployment audit.
