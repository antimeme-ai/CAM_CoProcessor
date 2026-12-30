# 50 · The fourth answer the tool might already be buying

**Two factories send the same distribution of every record on three pieces. On the fourth, a decision worth +0.617 in one factory is worth −0.273 in the other.** There is another branch where both factories already pay to learn the distinction. The tool can use that evidence if it understands which pieces are interchangeable.

These are two simulated sources of work. [Study 47](47_four_jobs.md) separated histories under one known family. [Study 48](48_paid_prefixes.md) separated families with identical logs for two pieces. Here the aim is to find a difference in the fourth observation with substantial exposure in a policy that would actually be used.

## Same three-piece logs

Use the [drawing, observations and prices of Study 47](47_four_jobs.md#what-the-tool-can-do). There are four initially blank pieces. A positive stroke costs 12, a point 6.5 and a declaration earns 56. Opening at C and reading west costs 18.5. West 1 makes completion impossible. With west 2 or 3, treating at T guarantees completion. Reading north first can save the treatment. Use the same rule for drawing a flank class within a depth. Every profile has positive probability.

Keep one of two families across campaigns. At the start of **each campaign** draw r anew from that family. Each piece independently draws west 1, 2 or 3 with probabilities 1/4, 3/8 and 3/8. Conditional on west 1, north is high with probability 1/2. On either high west, north is high with probability r. Split each north high fairly between depths 2 and 3.

| Family | r | Mass |
| --- | --- | --- |
| J | 13/80, 67/80 | 1/2, 1/2 |
| K | 1/20, 1/2, 19/20 | 9/32, 14/32, 9/32 |

Write mⱼ = E[rʲ]. Both have m₁ = 1/2, m₂ = 2329/6400 and m₃ = 3787/12800. But m₄ is 10089841/40960000 in J and 656449/2560000 in K. Each full profile probability is affine in r. Consequently **any experiment involving up to three distinct pieces in the campaign** has the same distribution in both families, even with arbitrary adaptive ordering, inspections or revisits. Its probability is an average of a polynomial of degree at most three. The bound also covers a fourth piece if only its uninformative west depth is inspected. A north reading on an otherwise untouched profile can be informative about r. Record actual exposures.

## The paying decision

The [level reduction](47_four_jobs.md#could-another-action-win) still applies. Under any r, opening, reading west and treating a high nets 44 × 3/4 − 18.5 = 14.5 per piece in expectation. After observing north first the chance of high west is at least 3/13 for either category in every population. Buying west for 6.5 can realize at least 44 × 3/13 before its fee. Collecting west on all pieces at the outset is therefore optimal. North on a west failure gives no information about r. On high west, the exact split between north 2 and 3 is ancillary. These claims concern this specific law.

Count paid north highs h and lows l on distinct west-high pieces. The probability of a particular such sequence is

    L(h,l) = E[rʰ(1−r)ˡ].

For k still uninspected west highs let V(h,l,0) = 0. Put s = L(h+1,l)/L(h,l). Relative to treating all k directly the best gain is

    V(h,l,k) = max(0, 12s − 6.5 + s V(h+1,l,k−1) + (1−s) V(h,l+1,k−1)).

Any deterministic treatment required after a low still has to be delivered. When all four west readings are high, both families check one north. If high, both check another. Call north categories H and L. Suppose this paid sequence is **HL**. The first piece retired after inspection. The second needed treatment. The tool has earned 112, paid 99 and retained two pieces. Both offer s = 1/2.

A third north question initially loses 0.5. On another H, both families want the final question. On L both decline. By exchangeability the final probability of H given HLH is the same as after HHL. Write

    b = L(3,1) / L(2,1) = (m₃−m₄) / (m₂−m₃).

The net advantage of the third check is −0.5 + (12b − 6.5)/2 = **6b − 3.75**.

| Family | b | Check instead of treating both | Decision |
| --- | ---: | ---: | --- |
| J | 0.7278125 | 987/1600 = +0.616875 | Check |
| K | 0.5795121 | −5943/21775 ≈ −0.272928 | Treat both |
| Equal prior on J and K | 0.6536623 | +0.171974 | Check |

This state has probability (3/4)⁴ × (m₁−m₂) = **70551/1638400 ≈ 4.3061%** of started campaigns. For fewer west highs the disputed decision never arises. With one high, treat. With two, inspect one and continue on H. With three, check until the first L or completion. With four, stop testing after an initial L. After HH **inspect both remaining pieces even on HHL**. The last question on HHL earns 2.23375 or 0.454145. Stopping mechanically at the first L gives up both work and evidence.

| West highs | Extra over direct treatments under J | Under K |
| ---: | ---: | ---: |
| 0 or 1 | 0 | 0 |
| 2 | 0.616875 | 0.616875 |
| 3 | 1.801797 | 1.801797 |
| 4 | 3.070672 | 2.986719 |

Add 58 to the binomially weighted extra with four trials at probability 3/4. The optimum is **59.861835** in J and **59.835272** in K. An independent recursion used the 53 local and 367,290 unordered four-piece states from Study 47 after eliminating level 1. Keeping both entry orders, deterministic treatments, point choices and immediate retirement reproduced all values including the pooled family calculation. Under equal family odds, any amount of prior training on independent campaigns of three pieces leaves **59.842677** as the best first four-piece value. Knowing the family before starting earns another 0.005876 in expectation. Neither comparison supplies r.

## A cheaper way to learn b

Using K's policy, the tool will **never** see the fourth north under HLH. But both policies pay for the fourth under HHL. The HHL branch has frequency (3/4)⁴(m₂−m₃) ≈ 0.02153. For each such branch retain whether the last check was H. Within the assumed observation law the empirical fraction estimates b directly. The third-check decision after HL is to buy when this fraction exceeds 5/8. Do not silently use zero observations as evidence for one family.

There is a direct falsifier for this use of symmetry. Keep a fixed order of pieces and all K histories except the two unobserved north replies after HL with all four west depths high. There, substitute their conditional joint distribution from J. Each marginal remains 1/2 for high and the whole K-policy log law is unchanged. The purchase decision reverses. This modified source violates the exchangeability assumption. No number of HHL examples alone could reveal the substitution.

An alternative is to buy north on all west highs during training. This earns 58 − 3/2 = **56.5** under either family. It gives more observations, at a production cost of over three units per campaign relative to either informed policy. All successful sequences of four would identify m₄ by themselves with m₂ and m₃ known. HHHH counts alone discard useful information from the fourth question.

Under equal prior odds for J and K, full information on a single campaign cannot reverse the optimal HL choice in the next campaign. Let θ denote the probability of J. The switch is at **θ = 18112/59049 ≈ 0.306728**, or odds about 0.44244. The most unfavorable full record has two H and two L on four high west pieces. Its likelihood ratio is about 0.6473, still above the boundary. Two such records put the odds below it. A censored record has a likelihood ratio which is a weighted average over its compatible complete records.

A small fixed comparison would use 112 such purchased HHL continuations, assigning J if at least 74 are high. Summing the exact binomial tails at the two b values gives error probabilities 0.04691 under J and 0.04883 under K. This particular threshold discriminates the two alternatives. It is different from the utility threshold on b. Gathering those 112 replies takes about 5,202 campaigns in expectation.

### What learning during production can cost

For just these two alternatives the tool can do better than waiting for that subset. Update the posterior odds from every paid transcript while choosing the policy that maximizes the next single campaign's expected return. Any record with fewer than four informative replies has likelihood ratio one. On completion with h highs add log(Lⱼ(h,4−h)/Lₖ(h,4−h)) to the log odds. The common policy's exposure probability cancels. Starting at equal odds, choose the J schedule at the start of the next campaign when the odds exceed 18112/40937 (log odds about −0.81546).

| Schedule | Mean checks after west | Probability of four informative replies | Net in J | Net in K |
| --- | ---: | ---: | ---: | ---: |
| K | 1.8076 | 0.11514 | 59.8353 | 59.8353 |
| J | 1.8722 | 0.13667 | 59.8618 | 59.8235 |
| J with the last point also after HLL | 1.8938 | 0.15820 | 59.7922 | 59.7922 |
| Every high west | 3 | 0.31641 | 56.5000 | 56.5000 |
| Both axes on every piece | 4 | 0.31641 | 50.0000 | 50.0000 |

At equal initial odds the mean net if told the family is 59.848553. The gap over the pooled policy is just 0.005876 per campaign. Paying for both axes on every piece once gives up 9.842677 compared with the pooled policy. At that exchange rate even perfect information would take 1,675 later campaigns to repay. Paying for north on failures supplies no information about these laws.

There is also a bound for **any number of future campaigns**. The J and K schedules have one-campaign affinities Σ√(Pⱼ Pₖ) of 0.999365628 and 0.999629380 respectively. To reproduce them, collect complete strings beginning HH or HLH for J's schedule and just HH for K's. Weight each four-letter string by (3/4)⁴ L(h,4−h). Combine all other transcripts into one residual cell, identical between families. Conditional on the same past the policy uses the same schedule in both. Summing the square roots of products over the latest campaign reduces the preceding affinity by a factor at most ρ = 0.99962938.

Let aⱼ = 0.02656320076 and aₖ = 0.01175251465 be the respective losses for following the wrong schedule for one campaign. With equal initial odds, the mean regret of the posterior choice after n campaigns is

    ½ Σ_history min(aⱼ Pⱼ(history), aₖ Pₖ(history)) ≤ ½ √(aⱼ aₖ) ρⁿ.

Summing the geometric series gives a total expected regret below **23.84** against knowing the family, with no special calibration campaigns. This argument uses two specified alternatives and a constant family across independent campaigns. With the family itself redrawn independently each time, earlier campaigns have no value for identifying the current one.

## If one more campaign is coming

A small illustration separates the value of the next answer from the value of the next **campaign**. Keep the two families fixed across the two campaigns, with a new draw of r each time. At the disputed HL choice, let the current odds correspond to θ = 0.3065. The expected advantage for this campaign alone is −0.00020315. Compare treating both now with taking the check and following the same within-campaign continuations as above. Optimize the next whole campaign from the resulting odds.

Let a = 70551/1638400 and let A,B denote the two signed advantages in the table for J,K. Write bⱼ,bₖ for their two conditional high probabilities. The only nonlinear part of next campaign's optimal value is a max(0, θA + (1−θ)B). On H the present policy buys the last result, on L it does not. The resulting additional value of learning is

    a/2 × [max(0, θ bⱼ A + (1−θ) bₖ B)
           + max(0, θ (1−bⱼ) A + (1−θ)(1−bₖ) B)
           − max(0, θA + (1−θ)B)].

This adds 0.00060117. The check now wins by **0.00039802 conditional on reaching HL**. At equal prior odds the same expression is zero. This narrow comparison is a constructed policy improvement, with no allowance for storage, handling, observation noise or a discount. It does not imply a measurable benefit on hardware.

**Test cheap controls.** Use a count of the actual HHL continuations, an estimator using all complete and censored logs under the stated assumptions, and an estimator that discards grouping. Keep the price of acquiring those logs in the report. Separating J and K does not require identifying every population. The ability to reuse a different order here comes from conditional independence, exchangeability and the fixed split of high depths. The [mixed-depth counterexample](48_paid_prefixes.md#the-wrong-pairs-can-hide-a-profitable-order) removes such a shortcut.
