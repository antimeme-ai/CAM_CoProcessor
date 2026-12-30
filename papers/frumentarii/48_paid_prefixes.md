# 48 · How many pieces must the tool have seen together?

**Even perfect records of two pieces per campaign can leave the next purchase unidentified.** Two ways of drawing a population give exactly the same distribution of every two-piece record. After one paid mismatch and two more west readings, a north inspection loses 0.96 under one law and earns 0.552 under the other.

[Study 47](47_four_jobs.md) found two histories requiring different decisions under one known law. Here the tool has the **same history** under two possible laws. What can it learn about the law from other campaigns if it receives only the readings it buys?

## What counts as an observation

Use the [two crosses in Study 45](45_parked_work.md#leave-a-promising-piece-unfinished) with its original prices. On each fresh 25 × 9 grid require depth 2 at C = (12,4), allow 2 east and south and require [2,3] west and north. Allow 2 at T = (12,2) and east of T, and 3 west and north of T. Protect everything else at zero. T's south site is C's north site.

A positive stroke costs 12 and reports its last center depth. A point costs 7. Dwell at C at level 2 and its endpoint reads 2. Two separate points can now reveal west w at (11,4) and north n at (12,3). Call depth 1 low and 2 or 3 high. A low west makes completion impossible. With west high, treatment at T at level 2 guarantees the north demand. A high north reading before treatment saves that stroke.

Require every ceiling on every surviving profile. Earn 56 and retire immediately on certain completion. Keep failures available. All work is optional, with free switching, no action quota and product stock alone. Opening at C and reading west costs 19. Treating every west high earns **3 per piece** when west is high half the time, since 44/2 − 19 = 3.

Each independent campaign draws an unlabelled population π, a table of probabilities of the nine pairs (n,w). Draw pieces independently given π. Each keeps its marks and profile. On either flank the possible (level 1, level 2) responses are (0,1), (1,1), (1,2), (2,2), (2,3). Draw uniformly within the exact level-2 depth, independently given both depths. This gives a known observation law and all 25 profiles remain possible in the examples.

The log groups actions and replies by campaign and piece. It contains no population label, hidden pass, survey or unpurchased flank. Assume a common logging rule using only public history and independent randomness. All numbers below are exploratory calculations on invented populations.

## A third piece changes what the tool can learn

Let e be the probability that the high or low categories match. Give each matching pair of categories probability e/2 and each mismatch (1−e)/2. Split each high independently and equally into 2 and 3. Draw e once per campaign.

| Family | First possible e | Its probability | Other e | E[e] | E[e²] | E[e³] |
|---|---:|---:|---:|---:|---:|---:|
| U | 0.95 | 8/11 | 0.40 | 0.8 | 0.7 | 0.641 |
| V | 0.88 | 75/83 | 0.05 | 0.8 | 0.7 | 0.6158 |

Every profile probability is affine in e. Every two-piece profile pair therefore has the same probability under U and V. Even an adaptive policy revisiting both pieces sees the same distribution of logs. Unlimited independent two-piece campaigns cannot distinguish the families.

**Earn the prefix on three jobs.** Open the first at C and read west. On a high, checking north immediately saves 12 × 0.8 − 7 = 2.6 in expectation. Suppose north is low. Treat at T and collect 56, net 18. Open the next two and read west on both. Suppose both are high. The tool has paid 76, earned 56 and has two unfinished jobs. This branch has probability (1/2) × 0.2 × (1/2)² = **1/40** in either family. Exact high depths carry no further information here.

The mismatch weights each possible e by 1−e. The updated mean is (0.8−0.7)/0.2 = 0.5 in both cases. The updated second moment v = (0.7−E[e³])/0.2 is 0.295 under U and 0.421 under V. Each remaining piece alone gives a 50% chance of saving T. The chance both can save it is v.

Treating both now earns another 88. Inspecting one north and then acting optimally adds

    −1 + max(0, 12v − 3.5) + max(0, 12(0.5−v) − 3.5).

The first point loses 1 on its own piece. The next two terms price a second point after high and low respectively, already weighted by the first reply's probability. **Treat both under U. Inspect under V and check the other only after a high.** The first inspection's advantage is −0.96 or +0.552.

With one, two or three west highs, the best improvements over direct treatment are 2.6, 5.4 and either 8.2 or 8.3104. For three highs, after a first north high both remaining checks pay even following one subsequent mismatch. After a first north low the branches above apply. Weight by the fair binomial count of highs and add 9. The three-job optima are **13.025 and 13.0388**. The entire difference is 0.552/40.

At equal prior odds for the two families, two-job training leaves the odds unchanged. Optimizing over that uncertainty earns 13.025 on the first new three-job campaign, 0.0069 below the mean with the family specified. Neither controller sees the drawn e. Later three-job campaigns can break the ambiguity. Among three west highs, check north until the first low or three highs. This already measures the event with probability E[e³]. A low settles that event without any further purchase.

## Where a pair table suffices

Write π as a nine-entry column. The law of an ordered pair of fresh pieces is

    K = E[ππᵀ] = μμᵀ + Cov(π),     μ = K 1.

Given only level-2 observations on the pair, sum K on the rectangle of compatible cells and normalize. A repeat on one piece refines its subset. For level-1 observations use the conditional probability of that piece's entire transcript given its depth pair, retaining the same class on repeats. K suffices for every two-piece choice under this observation law.

Preassign m ≥ 2 jobs per campaign. Pay for both depths on every job, including failures. Let c count the nine outcomes. Average the following table equally across independent campaigns.

    (ccᵀ − diag(c)) / (m(m−1))

This removes self-pairs. Crossing campaigns would instead estimate μμᵀ. Keeping only jobs that an adaptive policy chose to inspect twice can bias the estimate. With two component populations the true covariance has rank at most one. Fixed north and west marginals allow at most four varying directions. A finite sample estimate need not itself be a valid population mixture.

For h distinct **earlier** pieces with complete action and reply histories of likelihood Lᵢ(π), the next two fresh pieces have law

    Kₕ = E[ππᵀ ∏ᵢ Lᵢ(π)] / E[∏ᵢ Lᵢ(π)].

Each local likelihood sums profile probabilities over survivors. The public policy factors cancel for the given record. For known populations, multiplying prior odds by these likelihood ratios gives the exact answer. West readings on the two current jobs condition Kₕ directly. Counting them again as two earlier jobs would introduce fictitious draws.

In general each Lᵢ is linear in π, so moments through degree h + 2 suffice. They can be necessary. On the line of populations above, h observed matches give probability E[eʰ⁺²]/E[eʰ] of two more. Choose h + 3 distinct interior values of e. Perturb positive weights slightly along a nonzero vector annihilating powers 0 through h + 1. The next power changes by invertibility of the Vandermonde matrix. Even complete shorter records agree.

**Assumptions can shorten the log.** For exactly two equally likely populations the tables are μ ± d with ddᵀ = K − μμᵀ. A single eigenvector and its eigenvalue recover d up to sign. In Study 47 the three known values of t are −1, 0, 1. Its first two moments determine all three weights. The U and V examples allow unknown unequal weights and unknown component tables.

With unknown but linearly independent population columns and positive weights, three complete jobs per campaign suffice in the population limit. Choose W with as many columns as the rank of K and WᵀKW = I. Then the columns √pⱼ Wᵀπⱼ for mixture weights pⱼ form an orthonormal basis. In that basis the nine matrices

    Wᵀ E[ππᵀ π(k)] W

are diagonal with entries πⱼ(k). Diagonalize a generic linear combination with distinct eigenvalues, then read all coordinates and solve for the weights from μ. This argument needs independent columns and well-resolved moments in practice. Exchangeability alone gives neither. Even the product likelihood assumes conditional independence within a campaign.

## The wrong pairs can hide a profitable order

Draw one of these two tables with equal probability per campaign. Rows are north depths and columns west depths in ascending order. Divide by 800. Call this family A.

    298 100   2          102 100 198
      2  99  99          198   1   1
    100   1  99          100  99   1

Each axis has probabilities (1/2,1/4,1/4) in both tables. The averaged one-job law is their product. Family B swaps west columns 2 and 3 in both tables. All one-job observations agree. Even arbitrarily long sequences of level-2 high or low categories agree.

Suppose the two paid west readings are 2 and 3. In A inspect north on **west 2** first. Its probabilities for depths 1, 2, 3 are 1/2, 1/4, 1/4. The chance of high north on west 3 after those replies is 0.5, 0.9802 or 0.0198. For example, north 2 gives the first table posterior weight 0.99, hence 0.99² + 0.01² = 0.9802. Only on that reply buy the second point. The gain over immediate treatments is

    −1 + (12 × 0.9802 − 7)/4 = 0.1906.

Checking west 3's north first gives −1 with optimal continuation. In B reverse the order. Under A two west 2s give no improvement and two west 3s give 1.3812. Mixed pairs occur with probability 1/8 and each repeated high depth with probability 1/16. Total value in either family is **6.11015**.

Now change A to family A′ by exchanging the two high north cells within west column 2 and compensating their row totals in column 1. The new tables are

    298 100   2          102 100 198
    100   1  99          100  99   1
      2  99  99          198   1   1

Consider two-job logs that always buy both west readings, skip north if either west is low, buy both north readings on equal west highs and at most one on mixed highs. Treat any west high still needing confirmation. No other observations are taken. A and A′ give the same log distribution. In column 2 the component distributions simply exchange places, preserving their average and their same-column pair law. Column 3 stays fixed.

Yet on mixed highs in A′ the second inspection should follow a north **3**. Triggering on 2 earns −1 + (12 × 0.0198 − 7)/4 = **−2.6906**. Paying for the other north specifically after a 2 on west 2 would distinguish these two families. Its high probability is 0.9802 versus 0.0198. That single conditional contrast does not identify a general population table.

At equal odds on A or B, the best first north inspection loses 0.0594 on equal high depths and 0.5297 on mixed ones. At equal odds on A or A′ it still pays 1.3812 on two west 3s and loses 1 on every other pair of highs. In each case the controller can decline an unprofitable inspection.

| Indistinguishable training records | Families at equal prior odds | New jobs | Best expected net | Mean with family known |
|---|---|---:|---:|---:|
| One job per campaign | A or B | 2 | 6 | 6.11015 |
| Two jobs with the missing mixed readings above | A or A′ | 2 | 6.086325 | 6.11015 |
| Two jobs per campaign, even with both depths on each | U or V | 3 | 13.025 | 13.0319 |

## What a purchased pair can price

On two west highs let g = (−7,5,5) give the realized advantage of inspecting north over treating directly. Given the paid history, compare zero with both piece orders. Number the pieces in the proposed inspection order and compute

    E[g(n₁)] + Σₛ max(0, E[1{n₁=s} g(n₂)]).

One fully observed pair prices 17 contingent choices, direct treatment or either first inspection followed by any subset of the three replies triggering the second. Their payoff vectors span exactly five directions. Differences within an order generate all a⊗g or g⊗b, with g⊗g shared. Use the orthogonal vectors g, (0,1,−1), (10,7,7) and keep products containing g. This is a fixed five-coordinate control for this menu. [Grimm et al., 11001, Def. 1 and §3.2](https://arxiv.org/pdf/2011.03506v1#page=3) relate model equivalence to the policies and functions in use. The five directions here price terminal plans only.

With constant west marginals define Yᵢ = E[g(n) | w=i,π] and Dᵢ = P(n=2 | w=i,π) − P(n=3 | w=i,π). For west depths i,j the second return after north 2 on the first piece, including that reply's probability, is

    E[(Yᵢ+7)Yⱼ]/24 + E[DᵢYⱼ]/2.

After north 3 reverse the second sign. The terms for the three possible replies sum to E[Yⱼ], so two means, three symmetric Y products and four ordered DY products suffice across all high contexts. Estimate the products on different jobs. In A and A′, Y₂ is always −1. E[D₂Y₃] changes from +2.8812 to −2.8812. Pooling 2 and 3 erases the entire reversal.

**Cost and precision.** On A, B or A′, buying both north readings whenever both west readings are high and neither otherwise costs 38 for openings, 3.5 for extra points and 9 for treatments in expectation. Take each north reading before treating that piece. Net is 56 − 50.5 = **5.5**, against 6 for direct treatment. This buys the high contexts. Recovering omitted west-low cells by subtraction requires known fixed north marginals. Two separate unrewarded blanks with both readings cost 52. Even the full 0.11015 gain needs 473 future pairs to repay that expense.

On A's mixed pairs the winning plan earns −7, 5, 10 or −2 with probabilities 0.5, 0.25, 0.24505, 0.00495. Its standard deviation is 7.43. A direct sample mean needs 1,521 independent mixed examples just for a standard error below 0.1906. Identification and affordable precision are separate questions.

## Independent check and scope

I checked all 685 segments at all 15 positive levels on the grids. Only dwells at C and T at levels 1 and 2 ever fit. For the two-job values I kept both commanded maxima and the surviving subset of 25 profiles, trying every distinct split from 225 point sites, including on failures. Retired jobs keep their evidence. This gives 587 local states and 172,578 unordered joint states.

For a joint state multiply local surviving masses within each population and average over population weights to obtain mass P. Stopping is worth 56P per retired piece. For each action sum child values and subtract its price times P. Maximize, discarding deterministic actions changing nothing. I used exact rational weights, including the equal mixtures of families in the table.

For three jobs I used the [level reduction in Study 47](47_four_jobs.md#could-another-action-win). A paid exact depth can simulate its lower-level reading by sampling the within-depth class once and retaining it. Both depths are available at C before any treatment. If earlier certification there prevents another point, both exact depths are already known. Keeping level 2 gives 53 local and 26,235 unordered three-job states. The unrestricted values agree with the simpler west-first calculations here.

[SPRII, 16002, §2.1](https://arxiv.org/pdf/2609.34604v1#page=3) makes the relation between episodes part of the evidence. [VariBAD, 16007, Fig. 2](https://arxiv.org/pdf/1910.08348v2#page=5) distinguishes online inference from decoding future interactions during learning. Here a pair of purchased replies can supervise a joint embedding predictive architecture. At choice time only the paid prefix is available. Predicting separate expected features of each piece loses the mixed term, as the distinction between mean and distributional prediction in [Ni et al., 11008, p. 3](https://arxiv.org/pdf/2401.08898v3#page=3) suggests. A model updating on the actual first reply can retain it. No choice of representation resolves the identical training laws above without further observations or assumptions.
