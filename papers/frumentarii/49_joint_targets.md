# 49 · Which target should two readings share?

**A single vector can represent a multimodal outcome exactly. It matters which functions the vector averages.** A mean depth may be impossible. A mean of indicators of pairs of depths gives the entire distribution on the pair. In [Study 47](47_four_jobs.md) a single additional product of readings separates two optimal decisions. In [Study 48](48_paid_prefixes.md) a cheap measurement protocol can fail to reveal such a product at all.

The [source ledger](../manifests/49_paired.tsv) records the primary papers and implementations used below. The purpose is to design a control experiment with a learned joint embedding, an exactly soluble version of its loss and a strong alternative that updates after one observation. The work, contact law, paid history and admissibility rule are common to each.

## What conditionals matter?

Use two pieces showing west depths i,j of 2 or 3. Treat each directly or try to save a treatment costing 12 by checking north for a price p. Let G(s) be −p for a north reply of 1 and 12−p for 2 or 3. Start with a record H of earlier paid replies on **other** pieces. All expectations here condition on that record and the two west depths.

The extra return from inspecting i first, with the best response on j, is

    E[G(Nᵢ)] + Σₛ max(0, E[1{Nᵢ=s} G(Nⱼ)]).

The branch probability belongs **inside** the expectation. Treat j if the corresponding term is nonpositive. Compare this plan with the reverse order and zero. Three distinct computations give exactly the same return under the correct law.

1. Predict the nine outcomes of an ordered pair, then add the appropriate cells.
2. Predict the first reply. Append each possible paid reply to the history and ask the same predictor about the remaining piece. Multiply each conditional by the first reply's probability. An accurate one-step predictor with the right update suffices.
3. Predict the signed contribution of the first check and the three possible continuation contributions directly. [Study 48](48_paid_prefixes.md) gives a five-dimensional basis for all seventeen plans across both orders at one price.

Multiplying two unconditioned forecasts for the individual pieces can give a different answer. So can taking the mean of a single depth, revealing a hypothetical answer to select a plan or maximizing separately for every *pair* of unrevealed answers.

[Littman, Sutton and Singh, 49001, §1 and Theorem 1](https://proceedings.neurips.cc/paper/2001/file/1e4d36177d71bbb3558e43af9577d70e-Paper.pdf) make predictions of the results of possible experiments part of the state. Their tests specify actions as well as observations. [Boots, Gretton and Gordon, 49007, §§2–4](https://arxiv.org/abs/1309.6819v1) embed conditional distributions and distinguish intervention from observation. Here a pair of purchases on designated pieces is the experiment. No motion on one piece changes the other. The second answer is censored if the acting policy stops early. A second reading on the first piece samples the same profile.

[Poupart and Boutilier, 49002, §3.1](https://proceedings.neurips.cc/paper/2002/file/14ea0d5b0cf49525d1866cb1e95ada5d-Paper.pdf) connect exact preservation of linear policy values to retaining rewards and a subspace closed under the relevant updates. The span of the terminal plans above only prices two remaining pieces. To decide which of three pieces to open first, the planner also needs the value of the two-piece test **after** a reply. A fixed price can hide a further limitation. At two different prices the two vectors G span the constant vector and the high indicator. On a mixed (i,j) context, pricing all plans at either price now requires the span of

    a ⊗ G₁, G₁ ⊗ b, a ⊗ G₂, G₂ ⊗ b      for arbitrary three-vectors a,b.

Its dimension is 3×2 + 2×3 − 2×2 = 8. Normalization supplies the constant, leaving seven independent numbers. The missing direction is (0,1,−1) ⊗ (0,1,−1). Both signals can distinguish depths 2 and 3. Neither plan needs to know their correlation if it does not change the probability of avoiding treatment. This result uses a common success threshold. A change of drawing can make the omitted direction useful.

## One or two targets

Consider an unlabelled campaign with a population Z. Each job independently draws a profile given Z. Take a paid level-2 high-west result X = (W,N) with six outcomes. The distribution of W is fixed across Z. Choose pieces independently of their still-hidden north outcomes. Let u_z be the six-vector of probabilities given Z and high west. Take an unordered pair of such outcomes on distinct jobs. Its 21 indicators have conditional mean given by the upper triangle of u_z u_zᵀ with off-diagonal entries doubled. To query a particular pair of west depths, restore symmetry and condition on those depths. This last operation requires positive mass. With named west depths fixed in advance one can instead work directly with the conditional answer tables.

If Z is constant within a campaign and has m possible values, posterior averages of either target over histories lie in an affine space of dimension at most m−1. For a family on a line u_z = a + t_z b, a single piece can only encode μ = E[t | H] in its conditional mean. The pair also contains v = E[t² | H], multiplying bbᵀ. The two quantities can be recovered when the two directions survive the observed categories. This follows by summing to find the one-piece mean, then subtracting the constant and linear terms from the second moment. With b nonzero, bbᵀ has a nonzero entry.

In Study 47 a west 3 is particularly convenient. Assign a score S of +4/3 for sufficient north, −4/3 otherwise. Its conditional mean is t. On two distinct west 3 jobs the product S₁S₂ targets v. On a repeated reading of one piece S² is just 16/9. Across unrelated campaigns the product has expectation zero under the stated prior. Correlated observations, repeat readings and accidental cross-campaign pairs have different targets even though their marginal depth histograms agree.

## An exact control for joint embedding prediction

Let P be a normalized table with rows of paid histories and columns of future outcomes. Choose the exposure weighting explicitly. Remove zero rows and columns for this calculation. Let r and c be the row and column masses and D denote diagonal matrices. For a target encoder Z with d columns, impose

    cᵀ Z = 0,       Zᵀ D_c Z = I.

Learn a context predictor F(H) by squared prediction error of the target codes. With one free vector per history, the optimum at fixed Z is F = D_r⁻¹ P Z. The loss is d − tr(Fᵀ D_r F). Therefore take the top d nonconstant right singular vectors V of

    M = D_r⁻¹ᐟ² (P − r cᵀ) D_c⁻¹ᐟ²,       Z = D_c⁻¹ᐟ² V.

This is correspondence analysis. [Hsu, Salamatian and Calmon, 49009, §§2–3 and Eq. 6](https://arxiv.org/abs/1902.07828v1) give the connection between principal functions and a one-sided orthogonality constraint. Here the target side is whitened. Realize the context encoder by the corresponding left vectors scaled by D_r⁻¹ᐟ² and the predictor by the singular values. Thus one finite joint prediction objective can be fitted without gradient optimization. This is a comparator for a neural joint embedding predictive architecture (JEPA). A shared network, an exponential moving average teacher, different loss, training distribution or dimension constraint can all change the solution.

To predict the mean of an outcome function g, use

    cᵀg + F(H) Zᵀ D_c g.

For the optimal F this recovers every conditional expectation when all nonzero directions of M are kept. Indicator functions give a raw probability table. A truncation can return negative entries, so report how often that occurs and specify a projection before conditioning or comparing actions. A rank-deficient table admits multiple equally good latent directions. Compare the decoded probabilities, actions and payoffs. No choice of coordinates changes a repeated singular subspace when the full block is retained.

A small error in the learned code does not bound the price of an omitted direction. A first control gives each future outcome a fixed indicator. Another supplies the exact payoff functions above. A third keeps the same target dimension but learns from unrelated campaigns. A model trained to predict only one receipt can still simulate **conditioning on a reply**. Comparing solely with independent marginal products would exaggerate the value of a two-reply target.

## What grouped observations identify

There are two distinct objectives. The tool may want the law of future **observations** for a bounded set of actions, or a decomposition into the **populations** from which work is drawn. A unique answer to the second can be much harder to obtain and unnecessary for the first.

- For independent pieces from a common random law, [Vandermeulen and Scott, 49004, Theorems 4.1–4.6](https://arxiv.org/abs/1607.00071v2) distinguish identification among mixtures with at most m components from uniqueness even against larger mixtures. Without a further component assumption the uniform group sizes are 2m−1 and 2m respectively. For linearly independent component measures these bounds reduce to three and four. They concern exact group distributions. More records of a given short length need not resolve an ambiguity.
- [Vandermeulen and Saitenmacher, 49005, Theorems 4.1–4.2](https://arxiv.org/abs/2207.11164v1) give sufficient sizes for partially independent sets. For example, if every k members are linearly independent, m ≥ 2 and (k−1)n ≥ 2m−1, n observations suffice for identification among mixtures of size at most m. In Study 47 the three laws on a line are linearly dependent. Observing two axes on one piece gives one joint draw. Six independent probability vectors are already impossible on the affine four-dimensional family of six cells at fixed west probabilities.
- [Anandkumar, Hsu and Kakade, 49003, §§2.2–2.4 and Algorithm A](https://proceedings.mlr.press/v23/anandkumar12/anandkumar12.pdf) give a constructive comparison. With full column rank, a matrix of two distinct draws supplies a subspace and a contraction of the third moment supplies an operator whose eigenvalues separate the components. Check rank, eigengaps and nonnegativity in data. Neither a rank estimate on a noisy table nor a numerically successful factorization can supply the missing assumption.
- [Ritchie, Vandermeulen and Scott, 49006, §§4–6](https://arxiv.org/abs/2006.07459v1) separate learning a grouped density from recovering its components, with identifiability required in the latter claim. In their [NDIGO implementation, 49103](https://github.com/alex-ritchie/NDIGO/blob/2e79505873fd003669f45539484cf3485599c270/NDIGO.py#L206-L223), the two records with the same pair identifier supply a kernel product. That particular routine takes the first two in the group. For our variable number of purchases use every eligible distinct-job assignment and report the number of source campaigns. A group with four answers cannot be counted as twelve independent campaigns.

When high west is equally frequent in every population, conditioning on a prescribed number of high pieces alone does not bias the population sample. Stopping as soon as the first low **north** appears is different. A test of two north replies that purchases the second only on first successes yields a selected pair law. A model fitted to those observations must use the exposure rule or show how censored answers can be recovered. Grouping by complete campaign before any expansion prevents the same paid work from contributing to both fitting and evaluation.

## Checks from reference implementations

I read the pinned source snapshots without executing them. Data, examples and dependencies can have terms different from a code license.

| Source | Concrete operation | Implication |
| --- | --- | --- |
| [Downey et al., 49008, §§3–4](https://arxiv.org/abs/1705.09353v2) and [PSRNN, 49101](https://github.com/cmdowney/psrnn/blob/fd13b60f1cb62f2aed00348fe839ed9358655c79/two_stage_regression.py#L48-L63) | The training routine arranges contiguous past, future, observation and shifted future windows. [The recurrent cell](https://github.com/cmdowney/psrnn/blob/fd13b60f1cb62f2aed00348fe839ed9358655c79/psrnn_cell_impl.py#L19-L42) normalizes an observation-dependent update by its norm. | Keep windows inside one campaign. A normalized state still needs calibrated branch weights to price a measurement. Include an explicit update on a newly purchased answer. |
| [Hsu et al., 49104](https://github.com/HsiangHsu/2019-AISTATS-CA/blob/b865fec650155fbe14e1fb34a4de5f0059844ef9/Wine/fgnet.py#L12-L58) | The wine implementation regularizes the inverse of one second moment by 10⁻⁴ and takes square roots of absolute eigenvalues. The separate normalization function centers the nonconstant channels on training samples. | For a small table separate the constant and use a direct singular value decomposition. Detect missing support. Reusing an ill-conditioned inverse or taking absolute values can mask a failed constraint. |
| [Ryu et al., 49010, Theorems 3.1–3.3](https://arxiv.org/abs/2402.03655v2) and [NeuralSVD, 49102](https://github.com/jongharyu/neural-svd/blob/742f56793ef675afcd3166480ce3241151c4d1a4/methods/nestedlora.py#L40-L55) | Joint nesting accumulates weights over prefixes of the retained functions. Sequential nesting uses an upper triangular mask. | To compare different code lengths fit each separately, or use an objective ordering their importance. Arbitrarily dropping the last dimensions of a learned subspace need not find its best smaller predictor. |

[Huang, 49011, §§3–4](https://arxiv.org/abs/2603.26799v1) studies joint Gaussian and mixture alternatives for uncertain latent correspondences. [Oji and Fieguth, 49012, §§4.2–4.4 and 5.4](https://arxiv.org/abs/2602.05639v4) model directional and radial information and evaluate uncertainty in representation space. [Branch-JEPA, 5015](https://arxiv.org/abs/2607.05238v3) separates support, mass and selection among predictions. On these finite jobs we can evaluate the full response table and the consequences of acting on it. A model can assign uncertainty to the right piece yet miss the sign of a continuation value. Score both the distribution and the return. Never use a forecast to eliminate a possible physical response.

**Design implication.** Keep paid single and joint targets with their actual piece associations. Give a one-reply predictor the right to plan down both sides of a branch. Include a likelihood fit across unlabelled campaigns, a direct return estimate, the finite decomposition and an independent physical observer. Check the costs of learning from the work. On some laws a purchase pattern chosen for production is already informative. On others even unlimited production logs cannot answer the question.
