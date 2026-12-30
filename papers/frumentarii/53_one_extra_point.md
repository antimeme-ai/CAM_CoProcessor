# 53 · Which extra question buys the missing experience?

**Retain the fourth piece.** On a particular drawing the tool can do profitable work, learn from its own evidence and still never see whether one decisive action is worthwhile. Occasionally buying **one** further point on the waiting piece makes every four-piece plan priceable in the population limit. Changing *when* to buy that point can reduce its frequency by a factor of six. In finite data even the more expensive rule can approach a coin toss.

We use the exact [geometry and prices of Study 47](47_four_jobs.md) and [two generators in Study 51](51_west_first.md#two-exploratory-populations-of-tasks). West 1 cannot finish. West 2 or 3 identifies the **type** of a piece the tool can finish. On such a piece it can treat directly or first pay 6.5 to read north. North 2 or 3, called H, saves the treatment worth 12. North 1, called L, still requires it. Evaluate four started pieces, including failures. Keep a fixed order within each type. Campaigns are independent draws from a single task. A table drawn once per campaign governs all four pieces.

## A strong starting rule before collecting data

Before seeing any examples, use the two types separately. The following works without fitting to the task.

| Pieces of one type | Which north readings to buy |
| ---: | --- |
| 0 or 1 | None |
| 2 or 3 | Check until L or exhaustion |
| 4 | Stop on a first L. After an initial H, buy both next readings. Buy the fourth unless both were L. |

Here and below actually treat every still unfinished high. Settle a singleton by direct treatment after any questions on the other type. All counts come from four paid west readings on the four C marks.

This is optimal for the first campaign when given only the common task generator. Averaging over the generator, the two selected rows in a campaign are independent. Independence holds across types even when they came from the same table index. Within one type the high probability s has equal mass on the 22 hundredths from .04 through .14 and .88 through .98. Given s, the probability of north 2 is uniform over the hundredths from .02 to s−.02. Write x for this probability, y = s−x for that of 3.

For a record of i twos, j threes and k lows on that type let M(i,j,k) = E[xⁱ yʲ (1−s)ᵏ]. Use the finite average above. Set J(i,j,k,0) = 0. With d available pieces the gain of buying, weighted by M, is

    5.5 M(i,j,k) − 12 M(i,j,k+1)
      + J(i+1,j,k,d−1) + J(i,j+1,k,d−1) + J(i,j,k+1,d−1).

Take J as the larger of this and zero. The initial returns at d = 1,2,3,4 are 0, 1.555, 3.560126 and 5.60657142. Exact high depths can change conditional prices. Here they leave the optimal reachable decisions above unchanged. One high then a low with two others available still makes the next question worth 0.5699. The analogous question with just one other piece loses 0.9673. Spending 7 per point instead of 6.5 changes the former to −0.160608. Recalculate before using the same rule at another price.

For each type, its count has the binomial distribution with four trials at probability .4. Sum the expected returns for both types and add 66.8 for direct treatment. This gives **69.255543** per campaign over new tasks. Buying north on every high instead adds 3.2 × (12 × .51 − 6.5) to 66.8 for **65.584**. The first rule gives the tool experience while learning. Its cost is an appropriate comparator for an excursion into calibration.

## A difference that the rule never records

Use eight equally likely tables as in the balanced family. For type 2 let X be the high probability. Use the four listed X values on each row below. For type 3 use a common high probability Y within each row. Split every H fairly into north 2 and 3. Keep the low-west row and every other assumption from Study 51.

| Row | Four X probabilities | Y in task A | Y in task B |
| --- | --- | ---: | ---: |
| 1 | .08, .10, .88, .98 | .98 | .10 |
| 2 | .04, .14, .92, .94 | .10 | .98 |

Both rows have the same sum and sum of squares. Every one-type record has the same distribution in A and B. So does every two-by-two record since it involves at most second powers of X in each row. On three of one type and one of the other the rule never checks the singleton. Thus the **entire distribution of paid logs agrees** under this rule. The same applies to a tool that adapts across campaigns using only such logs.

When three pieces of type 2 and one of type 3 need a decision, the informed optimum in both tasks checks type 2, continuing with that type up to a low. On the first two highs and a third low, the optimal decision on the singleton differs.

| Quantity | A | B |
| --- | ---: | ---: |
| E[X³Y] | 0.21911256 | 0.21778200 |
| Start with a type 2 check, optimal continuation | 3.567284 | 3.574602 |
| Start with a type 3 check, optimal continuation | 3.547284 | 3.547284 |
| Y check advantage after HHL | −0.259971 | +0.219971 |
| Y check advantage after HHH | −0.000265 | −0.039735 |

The [recursion](51_west_first.md#price-questions-without-enumerating-surfaces) gives the two initial values above treatment. For HHL, multiply the probability X²(1−X) by 12Y−6.5 before averaging and divide by E[X²(1−X)] = 0.033268. The west count probability is 0.1024. This is a decision earned by productive work. After HHH the decision is the same in A and B.

### Even the opening can switch

For a separate example outside the two generators, allow unequal table weights. Use X = .04, .34, .64, .94 with weights (1,3,3,1)/8. At those X values, give Y = .98 probabilities (.65,.95,.15,.95) in one task and (.95,.65,.45,.65) in a second. Otherwise Y = .04. Keep the fair split of H. The differences in the masses at Y = .98 are proportional to (−1,3,−3,1). They cancel for X powers zero through two, and the same holds at Y = .04. Again every log of the starting policy agrees.

On three of type 2 and one of type 3, immediate gains are −0.62 on a type 2 and +0.889 on the singleton. The recursion gives 1.513907 versus 1.444802 with best continuations in the first task, and 1.383354 versus 1.451300 in the second. **Check a type 2 first in the former and the singleton in the latter.** No improvement in the learner can resolve that ambiguity if it never changes the measurement schedule or learns more about the source.

## Learn about HHL by buying on HHH

Keep a singleton active until the majority answers have arrived. On three of one type and one of the other, inspect the singleton after three H replies. All other purchases follow the first rule. A low on the majority rules out the event of three specified high replies. Thus the tool can estimate E[X³Y] from a log by counting the joint event HHH and a final H, assigning zero to every other campaign with those opening counts. The denominator includes **all** those campaigns. The conditional success mass of the singleton after HHL comes from E[X²Y] − E[X³Y], using a separate source of pairs for the first term.

More generally write (x,y) for the conditional probabilities of north 2 and 3 on one type, (a,b) for those on the other. The probability of a particular sequence of up to four north results is the expectation of the product of their individual probabilities given a table. Expand north 1 as 1−x−y or 1−a−b. Every product reduces to a linear combination of the 70 monomials through degree four in (x,y,a,b), including the constant. These price every decision on four such pieces. They need no unique decomposition into populations.

Use the following exposures chosen by **west counts alone**. Fix the exact ordered high replies of interest within the required slots before looking at them.

| Powers needed on the two types | Qualifying west counts | Probability | Evidence |
| --- | --- | ---: | --- |
| (1,0) or (2,0) | At least two of the first type | 0.5248 | First one or two of this type |
| (3,0) | At least three of this type | 0.1792 | First three |
| (4,0) | Four of this type | 0.0256 | All four |
| (1,1), (2,1), (1,2), (2,2) | Two of each | 0.1536 | Respective prefixes on both |
| (3,1) | Three and one | 0.1024 | Three specified highs and the singleton |

Swap types when needed. A required prefix continues on exact high replies. On a low within the prefix, its product of indicators is already zero. With two of each, both type prefixes remain available in this sense even if the first type disappoints. Use two of each for (2,1). With three and one an HHL sequence prevents a singleton observation without settling the product of just the first two and the singleton. Treating every missing value as zero would bias that estimate. These calculations depend on a common west distribution and exchangeability given the table.

## Four particular triggers suffice

For each singleton high category c in {a,b} let tⱼ = E[xʲ y³⁻ʲ c] for j from 0 to 3. The four missing directions for this c in the three-and-one orientation can be recovered with a different set of purchases.

**Inspect the singleton exactly after one of 221, 231, 331 or 223.** These are literal ordered north depths on the majority. The 231 trigger excludes 321. On a low at the third point treat that piece before going back for the singleton. The earlier treatment supplies no further label.

- The first three triggers, each followed by singleton c, estimate E[xʲ y²⁻ʲ c] − tⱼ − tⱼ₊₁ at j = 2,1,0 respectively. Estimate the first term from two of each type.
- The fourth trigger followed by c estimates t₂ directly. Solve for t₃ and t₁, then t₀. Repeat for the other c and the other orientation.
- The prefix probabilities multiply **conditional on the same table**. Use all qualifying three-and-one campaigns as denominator, including those with no singleton reading. Buying only on the first three triggers would still leave an alternating contrast of the four t values.

For unrestricted positive mixtures and this fixed schedule, each trigger can supply at most two new linear functionals. Its probability is already available in the three majority answers. The missing block has eight independent monomials of degree (3,1). They are independent on an open set of positive tables and hence as expectations over arbitrary mixtures. Even the [signed gain span](51_west_first.md#price-questions-without-enumerating-surfaces) needs seven directions in that block. Four triggers are minimal for recovering those linear quantities with fixed ordered patterns. A claim for optimal decisions on a finite family needs a separate argument. [Study 54](54_four_triggers.md) gives one and explains why randomizing the schedule changes the cost question.

### Why keep 223?

A pair of tasks in the independent-bit generator shows that this last contrast can matter. Give j = 0,1,2,3 multiplicities 1,3,3,1 among eight equally weighted populations. Use type 2 row (4,3+30j,93−30j) divided by 100. In the first task type 3 has row (4,48,48) on even j and (94,3,3) on odd j. In the second exchange those assignments. Repeated population tables are allowed.

All records agree under the original policy, even adding every HHL question, including 321, and every singleton question in the reverse orientation. Indeed the alternating binomial sum annihilates any polynomial in j of degree at most two. HHL uses the constant .04 probability of a low and only two varying factors. Given the type 3 row, the first two moments of j agree between assignments.

Now take three type 2 pieces followed by one type 3. Each type 2 point earns 5.02 in expectation in every population. Take all three before deciding on the singleton. The probability of **223** is 0.078192. The conditional gain on the singleton then switches from **+1.018481 to −1.778481**. Weighting max(0, gain) over all 27 triples gives 0.26930016 in both tasks. At equal odds with no distinguishing training data this additional value is zero. The gap contributes 0.02757634 per campaign through the three-and-one state. The fourth trigger buys evidence that even a well-estimated binary response could miss.

## How long would it take to learn?

Over either task generator before seeing a task, the mean probability of HHH is 0.404073. For the four exact triggers the probabilities are 0.0108125, 0.005901, 0.0108125 and 0.0347495. Use the same finite average over (x,y) as above. The two orientations of three and one occur with combined probability 0.2048. Across generated tasks, the singleton has mean net −0.38 independently of the majority. These averages describe the generator. Individual tasks can give very different costs.

| Collection rule | Added points per campaign | Extra point fees | Net over four pieces |
| --- | ---: | ---: | ---: |
| Productive rule | 0 | 0 | 69.255543 |
| Plus HHH | 0.082754 | 0.537902 | 69.224097 |
| Plus four exact triggers | 0.012754 | 0.082901 | 69.250697 |

The extra point can also save a treatment. Counting its fee alone would exaggerate the cost of the data. In one orientation a 231 trigger has mean probability just 0.0006042624. In 512 campaigns from one new task the expected number is **0.309**. A population identity can be a very poor estimator. A moment estimate on a valid exposure can legitimately be zero. No exposures at all gives an undefined estimate.

For the balanced A and B above, the HHH extension distinguishes them **only** on three type 2 pieces with all H and a final type 3 purchase. The reversed orientation involves a single X and cannot distinguish them. The informative event has probability e = 0.1024 × 0.404532. Conditional on it the final probability of H is u = 0.54164457 or v = 0.53835543. Both laws split H fairly. The one-campaign affinity is therefore

    ρ = 1 − e + e (√(uv) + √((1−u)(1−v))) ≈ 0.999999774485.

After N independent campaigns the affinity is ρᴺ. For each record factor the difference of probability masses as a difference of squares of their square roots. Sum absolute values and apply Cauchy–Schwarz. This bounds total variation by √(1−ρ²ᴺ), hence the minimum error at equal prior odds from below by (1−√(1−ρ²ᴺ))/2. At 4,096 campaigns **every** classifier trained only on these logs must err with probability at least 0.4785 averaged over the two tasks. This is a lower bound for this pair of possibilities. It does not characterize an average randomly generated task.

Here the less frequent triggers are actually more informative. They expose 3/4 of HHL sequences and 1/8 of HHH. The HHL singleton success probabilities differ by 0.039995 rather than 0.003289. Repeating the affinity calculation with both contributions gives ρ ≈ 0.999997914304 and error at least 0.4349 at the same N. The extra measurements identify the action in the limit. The rates above give little reason to count on reaching that limit in production.

Compare a fitted model of all paid replies with the explicit moment estimates. Count every check, saved stroke, failed exposure and delivered treatment. Include the useful controller that never tried to identify the missing relationship.
