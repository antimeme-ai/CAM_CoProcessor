# 08 · What should a predictive embedding preserve?

**Test whether the prediction improves a specific decision after a new observation.** A state can have full empirical rank, excellent prediction loss and no useful information about the consequence of an action. A constant predictor can even coexist with a rich encoder. Keep the physical measurement, its uncertainty, constraints and outcome scoring independent of the representation. A JEPA could propose what to inspect next or rank archived possibilities. No result here establishes that a JEPA belongs in the core of the tool.

The [ledger](../manifests/08_jepa_objectives.tsv) pins 31 papers and 12 source snapshots. See the [foundation study](06_jepa_foundations.md) for the I-JEPA and V-JEPA families and [control study](05_jepa_control.md) for world models. This report compares objective definitions, gradients and ways to disprove an apparent success. The small numerical checks below were computed independently from the equations. No upstream training code or weights were run. Several of the recent results are preprints.

## Start with a failure that every experiment should catch

Let each episode have a unique, constant, Gaussian nuisance vector, independent of the body's hidden property. An encoder reads only that vector. A predictor copies it and ignores every intervention. Marginals at each time are Gaussian, alignment is perfect and future latent error is zero. A layer trained only to match the encoded future has no reason to fix this. A constant encoding inside each episode can be useful when it represents a persistent body property. The test must distinguish that from an arbitrary identity.

This problem has experimental precedents. [Slow features](https://arxiv.org/abs/2211.10831v1) (8115, fixed-noise and three-dot experiments) can dominate time-varying state. [The study code](https://github.com/vladisai/JEPA_SSL_NeurIPS_2022/tree/03eb1730c3c8e5e4326cda63dd587c193239bea9) (8207) varies static and changing noise separately. Its `vicreg.py` combines prediction with projected variance and covariance. [The temporal variance study](https://arxiv.org/abs/2611.41351v1) (8110, Eq. 1 and Fig. 7) separates within-trajectory from between-trajectory diversity. Measure both before pooling.

[Physical information in predictive representations](https://arxiv.org/abs/2607.27017v5) (8109, Eqs. 5–6, Figs. 5–7) goes further. In its robot payload test, a hidden weight was much more readable when effort and force were both input and prediction targets. The reported readout R² values were 0.55 with both, 0.08 with input only and 0.03 with target only. In other tests a quantity readable by a probe could still be ignored by the forecast. On frozen representations, the head trained to predict **differences in action effects** improved materially over a head trained on future embeddings. Score representation readout, predicted differences and realized decision quality separately.

## Choose a loss by its actual reductions

Use B independent examples, V corresponding views, D projected coordinates and M projection directions. In a temporal model, distinguish a view of one event from a later event changed by an action. Declare which axis supplies independent samples. All expressions here describe equal weights unless stated otherwise.

### LeJEPA alignment

[Balestriero and LeCun](https://arxiv.org/abs/2511.08544v3) (8101, Algorithms 1–2 and §5) align projected representations across views and regularize each view's distribution. Let H be the set of global views, h its size, and `z[v,i]` a vector in D dimensions. The implemented center version with squared error averaged over coordinates is

```text
μ[i]      = sum(g in H) z[g,i] / h
r[v,i]    = z[v,i] − μ[i]
I         = sum(v,i) ||r[v,i]||² / (V B D)
∇z[v,i] I = 2/(V B D) (r[v,i] − 1[v in H] sum(w) r[w,i] / h)
```

This last term differentiates through the global center. It vanishes when all views are global. Detaching the center changes the partial-global case. The [minimal example](https://github.com/galilai-group/lejepa/blob/c293d291ca87cd4fddee9d3fffe4e914c7272052/MINIMAL.md#L164-L177) (8201, also lines 88–93) uses all views, a projected tensor shaped V × B × D and a detached backbone feature for the separate supervised probe.

**A correction to 8101 Appendix B.6.** The equality asserted in Eqs. 21–24 drops the variance of the global views. Expanding the mean squared differences between all views and every global view gives

```text
pair loss = I + sum(g in H,i) ||z[g,i] − μ[i]||² / (h B D)
```

For two all-global scalar views −1 and +1, the average over the four ordered pairs is 2. Their center loss is 1. In general with all views global, the pair loss is twice I. With a proper subset it adds a separate spread term. This affects gradients and the balance with regularization. Specify the implementation even when citing the equation.

### SIGReg

For each v and direction m, draw a normalized Gaussian direction `u[m]`, shared across examples. The minimal example shares the same directions across views. Let `a[k] = exp(−t[k]²/2)` be the standard-normal characteristic function. With `θ[i,m,k] = t[k] u[m]ᵀ z[v,i]`, define `c[m,k]` and `s[m,k]` as the **means over i** of cos θ and sin θ for that view. Write w for quadrature weights including the Gaussian window. Suppress v on the right where clear.

```text
G         = B/(V M) sum(v,m,k) w[k] ((c[m,k] − a[k])² + s[m,k]²)
∇z[v,i] G = 2/(V M) sum(m,k) w[k] t[k] u[m]
              × ((a[k] − c[m,k]) sin θ[i,m,k] + s[m,k] cos θ[i,m,k])
L         = (1 − λ) I + λ G
```

The B prefactor cancels the 1/B from differentiating the empirical means. The outer gradient is the same weighted sum. These are gradients at the projected features, prior to the projector Jacobian. Directions and frequencies have no trainable gradient here. A collapsed zero tensor has positive G and **exactly zero gradient**. The formula can discourage nearby collapse without providing a force out of every stationary point.

| Version | Actual convention |
| --- | --- |
| 8101 Algorithm 1 | 256 directions by default, 17 frequencies on [−5,5], Gaussian window, trapezoid integration, B multiplier. The pseudocode returns one value per direction. Make the final mean explicit. |
| [8201 minimal](https://github.com/galilai-group/lejepa/blob/c293d291ca87cd4fddee9d3fffe4e914c7272052/MINIMAL.md#L57-L75) | M = 256, t = 0, 3/16, …, 3. Include both halves of the integral with `w = a × Δt` at endpoints and `w = 2a × Δt` inside. Mean over views and directions after integrating. Resample directions per call. |
| [8201 library](https://github.com/galilai-group/lejepa/blob/c293d291ca87cd4fddee9d3fffe4e914c7272052/lejepa/univariate/epps_pulley.py#L62-L99) | Same half-grid defaults. The shown forward method uses trapezoid weights. Cosine and sine means are reduced before squaring. [Slicing](https://github.com/galilai-group/lejepa/blob/c293d291ca87cd4fddee9d3fffe4e914c7272052/lejepa/multivariate/slicing.py#L131-L153) synchronizes a step seed, increments it per call and allows mean, sum, no reduction or a clipping threshold. |
| [8203 experimental loss](https://github.com/klindtlab/lejepa-identifiability/blob/de7503f1b2291ba1e9fc03d9c433180794803440/experiments/lejepa_id/losses.py#L11-L41) | Flattens leading axes before forming the characteristic function, so repeated views can change both the sample and the multiplier. |
| [5102 LeWorldModel](https://github.com/lucas-maes/le-wm/blob/8edfeb336732b5f3ce7b8b210d0ba370a09e2cac/train.py#L17-L41) | The [single-device regularizer](https://github.com/lucas-maes/le-wm/blob/8edfeb336732b5f3ce7b8b210d0ba370a09e2cac/module.py#L10-L36) defaults to 1,024 projections. Input is T × B × D. Form a distribution over B per time. Add `λ G` to prediction MSE. All observed latents enter G. A future target in the shared graph has gradients. The code replaces action NaNs with zero. Preserve a separate validity mask in this project. |
| [5104 EB-JEPA BCS](https://github.com/facebookresearch/eb_jepa/blob/966e61e9285b3a876f49b9774e9720d9a99a7925/eb_jepa/losses.py#L345-L401) | Two-view MSE plus a weighted average over views and slices. Ten knots on [−3,3] with **no B multiplier**. Its distributed helper uses an in-place collective. Test global gradients against a single-device reference. The step used for sampling is a Python counter. Replaying a checkpoint needs that state too. |

For matched integrands, converting `(1−λ) I + λ G` to `I + α G` gives the same relative weight for `α = λ/(1−λ)` when λ < 1. The global scale changes. An implementation without the B multiplier also needs a factor B for the regularizer. Different quadrature and grouping cannot be corrected by one universal constant.

**Distributed check.** Share directions across ranks, reduce valid counts and sums of sines and cosines for each group, then normalize once and square. Averaging rank-local losses omits cross-rank terms. Averaging local means gives equal-example weighting only for equal valid counts. The library multiplies local B by world size. For an uneven last batch or a missing sensor, count actual valid observations. Test parameter gradients after the optimizer's distributed reduction and verify that replay or gradient accumulation has the intended definition of a batch.

### What the regularizer can and cannot tell us

For one slice let φ[k] be the true characteristic function. With independent examples, unit modulus of the complex exponential gives the following exact finite-grid expectation for the B-scaled statistic.

```text
E G = sum(k) w[k] (B |φ[k] − a[k]|² + 1 − |φ[k]|²)
```

This is the finite quadrature version of the bias in 8101 Theorem 6 after multiplying by B. At a true unit Gaussian the expected value is **1.05246** on the minimal grid. At zero collapse it is **0.40205 B**. For B = 1 collapse scores better. For an independent Gaussian of variance q substitute `φ = exp(−q t²/2)`. The slope at q = 1 is positive, `Σ w t² exp(−t²) ≈ 0.48240`. Scanning q from 0 to 1.05 by 0.0005 yields minima near 0.554 for B = 4, 0.879 for B = 16 and 0.969 for B = 64. These are expectations for G alone in a restricted family. Dependence adds cross-sample covariance terms. A dozen overlapping windows do not buy a dozen independent observations.

- 8101 Theorem 1 concerns integrated bias for particular downstream estimators, under covariance and regularity assumptions. Theorem 2 is asymptotic. Theorem 5 assumes smoothness and exact projected agreement on its sampled directions. None establishes that an empirically low score identifies material, preserves dimensions in mm or yields calibrated uncertainty.
- **Blind directions.** Fixed directions spanning a strict subspace cannot see changes in its orthogonal complement. A finite regular frequency grid also aliases a one-dimensional shift by an integer multiple of `2π/Δt`. On the minimal grid with a single scalar projection, a balanced ±1 sample of size 64 and that sample shifted by `32π/3` both give G ≈ 6.58110. Resampling and an independent grid are useful checks. [ATLAS](https://arxiv.org/abs/2609.36333v2) (8124, Theorem 1 and Proposition 2) gives a stronger finite-frequency ambiguity and separates marginal from relational constraints. Its Theorem 3 bounds regret relative to an anchor geometry on a finite candidate set.
- **Power against partial collapse.** [Das and Chaudhari](https://arxiv.org/abs/2611.31216v1) (8107, Proposition B.1) examine trace-D Gaussian covariance Σ. Variance across random directions of the projected variance is `2 ||Σ−I||²_F/[D(D+2)]`. With r equal active eigenvalues this reduces to `2(D−r)/[r(D+2)]`. More directions reduce directional Monte Carlo noise. The examples on which all directions depend remain the same. Their PolarReg instead targets magnitude and directional statistics separately, allowing dependence. Evaluate held-out covariance spectra directly.
- **What alternative tests measure.** [Weak-SIGReg](https://arxiv.org/abs/2603.05924v1) (8114, Fig. 3) and [8206](https://github.com/kreasof-ai/sigreg/blob/51a5097f0e90d3ca4c32ae8f61923758e6f7769d/GAN/train.py#L29-L49) use the unsquared Frobenius distance from identity of a centered sketched covariance. Sketched directions have entries scaled by 1/√D. They need not be orthogonal. [VISReg](https://arxiv.org/abs/2606.02572v1) (8122, Algorithm 1) separates mean and population-scale penalties, detaches scale in a shape term and compares ordered projections with Gaussian quantiles. Specify a floor at zero scale and behavior at ties. [Rectified LpJEPA](https://arxiv.org/abs/2602.01456v2) (8127, §4.2) compares sorted projections with samples from a rectified target. Negative physical values such as reaction forces still need a signed observation model.

### VICReg as a transparent alternative

The [paper](https://arxiv.org/abs/2105.04906v3) (8102, Eqs. 1–6, Algorithm 1) and [official implementation](https://github.com/facebookresearch/vicreg/blob/4e12602fd495af83efd1631fbe82523e6db092e0/main_vicreg.py#L194-L220) (8202) differ in reductions. For projected matrices X and Y in B × D define `Xc` by subtracting its column means and analogously for Y. In each branch let `C = XcᵀXc/(B−1)`, `σ[j] = √(C[j,j]+10⁻⁴)` and `O = C − diag(diag C)`. With B > 1, the implementation's default objective is

```text
P = ||X−Y||²_F / (B D)
V = sum(branch,j) max(0, 1−σ[j]) / (2D)
K = sum(branch) ||O||²_F / D
L = 25 P + 25 V + K

∇X P = 2(X−Y)/(B D)
∂V/∂X[i,j] = −1[σ[j]<1] Xc[i,j] / (2D(B−1)σ[j])
∇X K = 4 Xc O / (D(B−1))
```

For Y swap branch names. At the hinge use zero for the inactive branch. Both ordered off-diagonal entries count. The paper's Eq. 5 sums over features inside the norm, while code averages over features. Algorithm 1 sums branch variance losses, while `main_vicreg.py` halves that sum. The implementation uses locally averaged MSE, gathered features for variance and covariance, and a configured global batch size for the covariance denominator. A partial batch can invalidate this equality. The variance term has a lower threshold. Larger variances need not be pushed toward one.

A zero tensor gives a positive loss of 24.75 and zero gradient. Also `rank(C) ≤ B−1`. With every coordinate at exactly unit variance and rank r, the sum of squared eigenvalues is at least D²/r. Thus the per-branch off-diagonal penalty is at least D/r − 1. Requiring simultaneously vanishing off-diagonals and unit variance is impossible for D ≥ B.

[EB-JEPA's other losses](https://github.com/facebookresearch/eb_jepa/blob/966e61e9285b3a876f49b9774e9720d9a99a7925/eb_jepa/losses.py#L84-L111) (5104) average squared off-diagonals over D(D−1), changing scale by D−1 for D > 1. Its composite regularizer offers time and spatial pooling (lines 259–285). Lines 240–243 permute the projected B × T × H × W × C tensor with H first before reshaping to T × B × features. For the optional projected temporal and inverse losses, verify indexing with distinct batch, time and spatial markers. A shape check would miss the mix-up.

## What identifiability would buy

[Klindt, LeCun and Balestriero](https://arxiv.org/abs/2605.26379v2) (8103, §§3.1, 4 and 5) give a precise positive case. The latent variables are independent standard Gaussians. The paired state evolves as `z′ = ρ z + √(1−ρ²) η`, with independent standard Gaussian noise and 0 < ρ < 1. The representation has equal dimension and satisfies an exact distribution constraint. Hermite components of degree k have correlation ρᵏ, so reaching the optimal alignment forces first-degree features. The remaining ambiguity is an orthogonal transformation. Theorem 3's approximation bound depends on `δ/[2ρ(1−ρ)]`. Very close or very weakly related pairs weaken this bound for a given error δ.

Theorem 4 assumes pushforward of the transition law through that map and rotation-invariant costs. The [Lean planning file](https://github.com/klindtlab/lejepa-identifiability/blob/de7503f1b2291ba1e9fc03d9c433180794803440/lean/LeJEPA/Planning.lean#L110-L135) (8203) takes stage and terminal pushforward as axioms. The [Hermite file's status table](https://github.com/klindtlab/lejepa-identifiability/blob/de7503f1b2291ba1e9fc03d9c433180794803440/lean/LeJEPA/ThmHermite.lean#L12-L25) distinguishes analytic assumptions from verified consequences. These inspections are not independent proof builds.

A fixed cost for cutting through a protected wall is directional and asymmetric. Interchanging excess stock and missing stock may preserve Euclidean distance exactly while reversing the acceptable choice. Real stock removal is irreversible and lacks the stationary paired law above. [Anisotropic predictors](https://arxiv.org/abs/2612.24874v1) (8126, Eq. 7) use per-coordinate lag regression to select axes where temporal structure permits. Equal correlations still allow rotations. [SCALE](https://arxiv.org/abs/2608.16287v3) (8125, Eqs. 9–11) correlates latent and privileged-state squared distances over both local and cross-episode pairs. This is explicit additional supervision. A high correlation leaves absolute scale and one-sided cost unresolved. [The free-energy interpretation](https://arxiv.org/abs/2607.13612v1) (8131, introduction and Appendix D) assumes successful distribution matching and a constant-noise encoder. Do not equate G with posterior calibration or expected information gain.

## Candidate objectives and their failure tests

### With recorded interventions

Use a causal context, an intervention available at that decision time, and a distinct future observation. If the forward term is MSE over U valid latent scalars, the predictor output receives `2(pred−target)/U`. The differentiable target receives its negative. A stopped target receives zero. An exponential moving average (EMA) target is updated by a separate parameter rule. Do not enforce view invariance between two different physical outcomes merely because they occur close together.

- [Delta-JEPA](https://arxiv.org/abs/2606.31232v1) (8111, Eqs. 1–5) decodes the observed action from the difference between adjacent encoded states. The auxiliary sends opposite gradients to the two endpoints. It can miss slowly changing but important material properties. Compare endpoint-pair, difference and action-free heads. Make sure a visible actuator display or recorded action field cannot answer the inverse problem directly.
- [AC-MTM](https://arxiv.org/abs/2608.17542v1) (8123, Eqs. 3–5) and [8214](https://github.com/jackboyla/action-contrastive-jepa/blob/2c3716c478690febdeecfbbad2ba8b716c879063/train.py#L420-L440) score N observed action blocks as candidates for each transition. With logits `−||âᵢ−aⱼ||²/(τ dₐ)`, row probabilities p and mean cross-entropy, the derivative on the inverse estimate is `2(Σⱼ pᵢⱼ aⱼ−aᵢ)/(N τ dₐ)`. Identical encoded pairs force identical prediction rows with loss at least log N. Repeated actions, unobservable effects and schedule clues invalidate a simple interpretation of this test. An action predictable from the current state alone need not have altered the next one.
- [JEPA-Bisim](https://arxiv.org/abs/2602.18639v2) (8116) uses rewards and future-state distance. [8211, lines 458–513](https://github.com/jd-anderson/dino_bsmpc/blob/b5ba1a0e23aea8350968a283f8a7f645283a44ff/models/bisim.py#L458-L513) implement an option to remove reward differences. Check whether a proxy reward merges states with different irreversible risk.
- [LRC-JEPA](https://arxiv.org/abs/2609.34375v1) (8117, §3.3) separates a predictive state from more stable context and also reconstructs patches. [Motion-guided contrast](https://arxiv.org/abs/2611.06901v1) (8118, §4) compares within-episode candidates with optical-flow-derived soft targets. An analogous sensor comparison should use calibrated observed changes. Tool motion without contact is an essential negative control.
- [ContactWorld](https://arxiv.org/abs/2606.13877v3) (8130, ablations before Fig. 9) varies sensor encoding, total dimension and whether touch enters scoring. Its four-task comparison retains most of the multimodal gain even when the planning cost sees only vision. Vary what a sensor contributes to prediction separately from its contribution to the cost.

### With passive time series

[TS-JEPA](https://arxiv.org/abs/2509.25449v1) (8113, §2) predicts masked embeddings. [8205, pretrain.py](https://github.com/Sennadir/TS_JEPA/blob/830ee5c3a7d4e85623bd5a07992732be7fda9bc2/pretrain.py#L114-L182) runs the full sequence through a no-gradient EMA teacher, layer-normalizes features and then selects masked targets. Its helper on lines 26–31 averages absolute error per paired item and averages the items. The momentum value advances each epoch, the EMA parameters each batch. A bidirectional mask tests interpolation. Use strictly earlier windows to claim forecasting. Keep interpolation, conditional inference and long rollouts separate.

[CHARM](https://arxiv.org/abs/2605.31580v1) (8105, ablations and §4) makes channel metadata informative. Compare against anonymous channel IDs and shuffled descriptions to detect shortcuts. [ACTS-WM](https://arxiv.org/abs/2610.37963v1) (8112, §2.3 and model section) infers latent actions with access to future observations. A latent cause inferred afterward cannot be supplied when choosing an intervention. [PhaseJEPA](https://arxiv.org/abs/2612.26644v1) (8106, Proposition 2) uses spectral rotation over a time gap. Test this on regular periodic motion, damping, changing speeds and discontinuous contact separately. The [linked implementation](https://github.com/AAU-Multimodal-Reasoning-Research-Group/phasejepa) returned 404 during acquisition.

[Saturn](https://arxiv.org/abs/2612.23735v2) (8119, Fig. 8) conditions a predictor on the difference between time warps while a contrastive loss acts on a separate pooled representation. Changing a clock in milling can change speed and force. A warp is a valid nuisance only with a physical justification. [Kumo-TS](https://github.com/NVIDIA/Kumo-TS/tree/ad459475d1302fc8365e7117e39837a8ecb6a7e3/Kumo-Forecast) (8212), cited as an external baseline in that report, has a missingness-aware forecasting example. The snapshot contains no Saturn training implementation or acquired forecasting weights. [The transfer study](https://arxiv.org/abs/2605.19462v2) (8108, matched controls and Table 2) motivates frozen random features and supervised training from scratch as separate comparisons.

### Alternative ways to avoid trivial representations

| Method | Gradient route and distinguishing test |
| --- | --- |
| [Barlow Twins](https://arxiv.org/abs/2103.03230v3) (8120), [8208](https://github.com/facebookresearch/barlowtwins/blob/8e8d284ca0bc02f88b92328e53f9b901e86b4a3c/main.py#L205-L220) | Normalize both views, form cross-correlation, penalize diagonal deviations from one plus weighted off-diagonal squares. Compare to VICReg's two within-branch covariances. Check batch statistics across ranks. |
| [SimSiam](https://arxiv.org/abs/2011.10566v1) (8121), [8209](https://github.com/facebookresearch/simsiam/blob/a7bc1772896d0dad0806c51f0bb6f3b16d290468/simsiam/builder.py#L55-L61) | A shared encoder and predictor produce both directions. Each target is detached. The training script averages negative cosine similarity across both directions. Verify zero gradient through the target occurrence while allowing gradients through its predictor occurrence. |
| [BYOL](https://arxiv.org/abs/2006.07733v3) (8128), [DirectPred](https://arxiv.org/abs/2102.06810v4) (8104), [8210](https://github.com/facebookresearch/luckmatters/blob/625b5f7de69dc321f24376f5c6fe3446af3a364b/ssl/real-dataset/byol_trainer.py) | BYOL predicts a normalized moving target. DirectPred examines predictor and covariance dynamics in simplified settings. Test lag after a real change in sensing or body. Stop-gradient and parameter averaging are distinct interventions. |
| [DINO](https://arxiv.org/abs/2104.14294v2) (8129, Algorithm 1) | Cross-entropy from a centered, sharpened teacher with a moving center and moving parameters. Track per-sample entropy and marginal entropy. Uniform outputs and assignment of every observation to one category fail differently. |

## A concrete control-plane test

For the [inspection replay](10_sensing.md), let p encode the available evidence and proposed query, and let v encode a signed local patch revealed only during training. Use a scalar head `ŷ = wᵀp+b` for the expected magnitude in a scale learned on training specimens. This is an asymmetric supervised problem with an optional joint-embedding auxiliary. An interpretable candidate is

```text
L = mean_i (ŷ[i]−y[i])² + α P(p,v) + β V(p,v) + γ K(p,v)
```

Use the VICReg definitions above on both branches. The scalar term sends `2(ŷ[i]−y[i])w/B` to p and zero to v. The two branches receive opposite alignment gradients and their own variance and covariance gradients. Record coefficients, B, D, reduction axes, scale, optimizer and random draws before evaluating the held-out family. A small coefficient in one convention can dominate another. A model with the same observations and scalar loss but no auxiliary is indispensable. Also compare direct prediction of the same patch with matched capacity. This separates extra supervision from a learned target.

**Counterexamples to test before trusting a score**

1. Hold the evidence fixed, alter only unseen outcomes, and require exactly the same predictions and choice. Exclude query outcome, future neighbor values, hidden metadata, unmasked normalization statistics and target-network features from replay. Distinguish no measurement from a measured zero.
2. Keep the candidate fixed and permute the measured deviations over the revealed positions. Also permute contexts between specimens, erase all history and compare a geometry-only scorer. If a method still wins unchanged, investigate a location prior or a process descriptor acting as a shortcut. Ask separately whether past *observations* improved the next choice.
3. Shuffle training patches between examples of comparable geometry. Preserve their empirical marginal distribution and destroy correspondence. In another control, replace one branch with its mean. Compute held-out matched versus permuted latent errors, predictor and target variances, centered singular spectra and the scalar head's variance. A high-rank target alone cannot rule out a predictor that emits its mean. Batch variance can come entirely from position, time index or a catalogue ID.
4. Calculate within-specimen and across-specimen variation separately. For equal-weight time sequences use `mean_episode tr Cov_time(z) / tr Cov_episode,time(z)`, with common population denominators. Mark zero total variance explicitly. For spectra use entropy effective rank `exp(−Σ pⱼ log pⱼ)` with p normalized covariance eigenvalues and zero eigenvalues omitted. Declare a zero-trace matrix collapsed before normalizing. Report the rank ceiling and independent specimen count. Overlapping targets on one part are dependent.
5. Where actual interventions exist, compare predictions for alternate actions using identical prior evidence. Compare observed paired effects with the predicted difference and with the effect of shuffled action labels. Respect support. Different probes on a fixed surface reveal information. They do not model changing the surface. The [force records](03_physics.md) support pass-level comparisons with stated confounds. They cannot provide arbitrary counterfactual trajectories.
6. Score each available budget and specimen, with regret measured in physical units relative to the best offered location. Record the first and later actions. Keep a direct learner and an explicit estimator competitive. A failed transfer, a stale observation or an unidentifiable hidden change is a reportable result.

### Independent checks of the reductions

Using binary64 arithmetic and central differences of step 10⁻⁶, the largest absolute coordinate error was 1.18 × 10⁻¹⁰ for `0.8 I + 0.2 G` and 6.29 × 10⁻⁹ for the default VICReg loss above. To reproduce the arithmetic, use NumPy's PCG64 default generator with seed 42. Draw a standard-normal array in order V = 3, B = 5, D = 3, then a 3 × 7 matrix of Gaussian directions normalized by column. Hold directions fixed for perturbations. Use the first two views as global and the 17-knot positive half-grid. Use those same two views for VICReg. Losses were 0.6324837861 and 34.9358272401. Zeroing all features gave zero gradients in both cases.

For a nuisance-only check, reset the generator to 20261229. Draw and normalize 8 × 64 directions, then draw 64 independent eight-dimensional Gaussian episode codes and repeat each across four times. Copy prediction has zero error. Per-time G is 0.61621 even though the predictor never sees actions. Pooling time into the batch gives 2.46484, solely from multiplying by the larger apparent count. Averaging the G values on the two disjoint 32-episode halves gives 0.75206. This is a small explicit oracle for testing reduction axes and distribution across workers. It is not a training result.

### Reference access

8201 and several other upstream implementations restrict commercial use. The [VISReg code license](https://github.com/altoslabs/visreg/blob/f967dd522cfb03ecc7d7873cfe4b3e70a7a372df/LICENSE.md) additionally specifies academic affiliation in §2.4. That repository is excluded from automatic restoration. [PolarReg's project page](https://www.engineering.upenn.edu/~richeek/polarreg/) listed its code as forthcoming. For 8205 and 8206 no code license was identified. A public paper, code snapshot and downstream dataset may all have separate terms.
