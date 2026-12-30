# 79 · Campaign evidence and economics

[Design](../CAMPAIGN.md) · [Task distributions](../../papers/frumentarii/51_west_first.md)

**Keep the productive rule as the economic reference.** Acquiring all north answers gives up about 3.67 per campaign against that rule. A selective extra question can close the gap in what the data identify for under 0.006 per campaign on average. Neither fact guarantees useful accuracy at a finite budget. These are deductions from the published generators and constructed examples. I did not examine evaluation draws.

## Price the work before scoring prediction

For one west type write s for its chance of sufficient north under a drawn table, u = 12s − 6.5 and K for its opening count. With no fitting, the design's productive policy takes the following expected numbers of checks given s and K.

| K | 0 or 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|
| Checks | 0 | 1 + s | 1 + s + s² | 1 + 2s + 2s² − s³ |

On four, stop on an initial low. After a high, inspect **both** next pieces. Omit the fourth only if both were low. Multiply expected checks by u for expected gain over direct treatment. Average over K distributed as Binomial(4,0.4), then sum the two types. For a campaign on a random task in either family, s takes the 22 equally likely values 0.04–0.14 and 0.88–0.98 by hundredths. Its first four moments are 0.51, 0.4375, 0.404073 and 0.37667959. The two types are independent in this generator average. Recalculate for each realized task using its own eight paired rows.

| Acquisition | North checks | Treatments saved | Expected net |
|---|---:|---:|---:|
| Treat directly | 0 | 0 | 66.8 |
| Productive rule | 1.7695194624 | 1.163118305792 | 69.255543163904 |
| Add one after three highs | 1.8522736128 | 1.205322922496 | 69.224096586752 |
| Buy all high-west answers | 3.2 | 1.632 | 65.584 |

On a three-plus-one opening park the singleton until the majority checks settle. Immediate treatment retires the only witness. Write s₂ and s₃ for the two probabilities on the same table. The extra question adds 0.1024 E[s₂³+s₃³] checks and saves 0.1024 E[s₂³s₃+s₃³s₂] treatments. The generator-average charge 0.5379019776 less 0.506455400448 saved gives **0.031446577152** forgone. The difference can have either sign within a task.

For B acquisition campaigns and H subsequent campaigns, report the paired total relative to running the productive rule for all B+H. Keep actual training bills and same-draw reference bills. Add H times the difference in exact subsequent net. Report the no-recovery cases when subsequent benefit is nonpositive and there was a deficit. Common acquisition cancels between learners on a shared log. It still matters against productive work without fitting.

## Which moments are observed?

Use designated prefix positions within each type. Score each product of specified replies 2 or 3 on **all** eligible west openings. A conflicting paid answer proves a zero even if a later position was never queried. A missing required position with no such conflict stays unknown.

| Powers by type, either orientation | Eligibility before north | Probability per orientation |
|---|---|---:|
| One type, degree 1 or 2 | At least two of that type | 0.5248 |
| One type, degree 3 | At least three | 0.1792 |
| One type, degree 4 | Four | 0.0256 |
| Both powers 1–2 | Two of each | 0.1536 |
| 3 and 1 | Three and one, extended rule | 0.1024 |

This covers all 70 monomials through degree four including the constant. Without the extension 16 lack direct coverage. Do not reuse the three-plus-one opening as a complete sample of a two-plus-one question. Two highs then a low leave the singleton unknown even though the required first two replies matched.

### A cheaper challenge

Instead trigger on **high, high, low or the exact ordered sequence 2,2,3**. Let x,y be the majority probabilities of grades 2,3 and z either singleton grade probability. Set Tₖ = E[x^(3−k) y^k z]. For k = 0,1,2 estimate Lₖ = E[x^(2−k) y^k z] on two of each. On three plus one, high, high, low gives

    E[x^(2−k) y^k (1−x−y) z] = Lₖ − Tₖ − Tₖ₊₁.

The 2,2,3 trigger gives T₁ directly. Recover all four by subtraction. Use a fixed order for the mixed first two grades. At a given s the uniform split in Study 51 gives E[x²y | s] = s³/12 + s²/400 − s/30000. Thus the mean trigger probability given three plus one is 0.033427 + 0.0347495. This adds 0.0139625472 checks overall and costs **0.005305767936** in net, yielding 69.250237395968. Compare precision too. Subtracting separately estimated terms can yield negative estimates and large errors.

## Exact failure without the extra question

Use eight equal tables with the usual failure row. Write each high row as (x,2,98−x)/100. Type 2 uses x values P = (2,12,91,91) followed by M = (7,7,86,96). Type 3 takes x = 2 on P and 90 on M. Swap the type 3 assignments for the other law. Both obey the balanced generator. The groups have equal sums and sums of squares. Every unmodified productive log agrees in distribution. Single-type sequences have the same entire law, and mixed paid evidence uses at most two of either type. Every type 2 likelihood through degree two has the same average on P and M.

On three type 2 pieces and one type 3, checking type 2 first gives 3.56698311 or 3.57394699 above direct treatment by the Study 51 recursion. Checking type 3 first gives 3.546243 in either law. Type 2 remains strictly best after 3 and after 3,3. Following **3,3,1**, relative group masses are 116102 and 128702, summing (98−x)²x within each group. The singleton check pays **−0.291760 versus +0.251760**. This branch has mass 0.0031334912 of all campaigns under both optima.

With the three-high extension the logs differ only after three type 2 replies of 3,3,3 and one parked type 3. The event has probability 0.0387885568. The group masses are now 1521478 and 1508878. Conditional singleton probabilities are (0.458170512,0.02,0.521829488) versus (0.461829488,0.02,0.518170512), rounded. Summing square roots of corresponding products over this branch and the common remainder gives affinity ρ ≈ 0.9999997340504816. For B independent campaigns, Cauchy–Schwarz on the difference and sum of square roots bounds total variation by √(1−ρ^(2B)). Equal-prior decision error on the disputed branch is at least (1−√(1−ρ^(2B)))/2, **0.47667 at B = 4,096**. This presumes no other identifying information. Identification alone is a poor success criterion.

## Decision and physical checks

* Weight tasks equally within family, transcripts by their natural mass within task. Use paired task differences for uncertainty. Nest training draws, fits and budgets within tasks. Keep prefixes, seeds and permutations out of the independent sample count. Lock the primary budget, rivals, alternate price and promotion contrast before evaluating. A training failure cannot be dropped. Report aggregate gain recovery as a ratio of sums alongside absolute differences. An independent-bit task with both rows unfavorable everywhere has zero available gain.
* Price common last-two histories under a fixed reference policy and report their reach mass. Changing a predictor can change which histories are reached. Given a chosen first piece, loss from its committed continuation alone is the sum of |Bₛ| on wrong response bits. Add the regret of the first choice assuming optimal continuation. Keep both terms. When erasing dependence at inference keep the same model's immediate gains, checking the second on all replies or none according to its prior sign.
* With K highs overall, I checks and Y sufficient replies, verify net = 44K − 74 + 12Y − 6.5I. On the evaluator side C removes 6+w+n units of grid depth. T adds 4+w+n+max(0,2−n) because the southern site is shared. Each avoided T saves 8–10 grid units. Verify by independent survey. Hidden sufficiency cannot enter a decision. Declaration count is invariant here. Any advantage is in effort and retained material, without established physical time or energy savings.
