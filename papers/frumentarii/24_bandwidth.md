# 24 · What the eighth message buys

**Eight messages are necessary and sufficient on the ordinary comparison. Seven can recover all but 18 of 5,720,260 declarations.** The frozen eight-slot table left one slot inactive and lost 72 even with hindsight assignment. Its entire deficit occurs on one A. The distinction matters for the next experiment. A rare decision can determine the exact bandwidth while contributing very little to the aggregate score.

This is a retrospective calculation on the [five populations](../../scripts/advance/evaluation.py) opened at `0606878`. All assignments and prices constructed below used the revealed banks. They provide bounds on a channel and diagnostics of its decoder. The [frozen forecasts](../../journal/0073_advance_forecasts.md) and [promotion comparison](../../journal/0079_advance_comparison.md) stand unchanged.

## The exact problem

Use the [two-piece contract](../../docs/ADVANCE.md#the-physical-contract-and-the-information-boundary). One message about B must serve **every** A, independent of body, paid readings or history. Given A and that message, the tool chooses an entire contingent A tree. It can transfer the final support to the exact B planner. Score only the number of declarations over the eight bodies. Optimal trees can differ in surveys and work.

A and B prefixes identify goals. In a support mask bit i−1 denotes body i, so 17 contains bodies 1 and 5. For a terminal partition p of the bodies, Rₐ(p) is the highest A declaration count with that partition. Exclude absent alternatives. Write dᵦ(S) for B declarations starting with support S and Kᵦ for the sum on singletons. The cost Lᵦ(S) is the sum of singleton declarations on S minus dᵦ(S).

    Hᵦ(p) = Kᵦ − Σ over S in p of dᵦ(S)
    vₐᵦ(p) = Rₐ(p) − Hᵦ(p)
    Vₐᵦ = max over p of vₐᵦ(p)
    Oₐᵦ = all p attaining Vₐᵦ.

The physical total is Vₐᵦ + Kᵦ. For each B group G assigned one message, require

    for every A, the intersection of Oₐᵦ over all B in G is nonempty.

This is necessary because the decoder has one decision at each A. It suffices even for a decoder using price rows. Give the group its mean H. A shared optimal partition attains the sum of the separate maxima, so every maximizer at the mean is individually optimal. Secondary ties are then harmless. For a prescribed row from a different source, ties can matter.

I used all 43 partition coordinates including the missing indicators on A. For primary optima, equal R and equal H permit compression. For fixed decoding I retained every actual A with its own passes, work left, interactions, optional removal and ordered requests. To enumerate maximal feasible B groups, start with every H together. For each distinct A menu form one set per available p containing all H for which p is optimal. Intersect the current groups with these sets, dropping empty sets, duplicates and proper subsets at each step. This preserves every feasible subgroup. The main instance ends with nine maximal groups. I checked the full intersections for the covers below. On this instance the nine maximal pairwise-compatible groups happen to agree with the nine maximal feasible groups. That shortcut fails in general. Three optimal sets {1,2}, {2,3}, {1,3} intersect in pairs yet have no partition in common.

## Five answers and two unions

| Population | A × B | Distinct R × H | Exact declarations | Minimum messages |
| --- | ---: | ---: | ---: | ---: |
| Ordinary comparison | 576 × 1,152 | 70 × 52 | 5,720,260 | 8 |
| Matched depth-three A | 96 × 1,152 | 18 × 52 | 954,274 | 7 |
| Lowered witness on those As | 96 × 1,152 | 19 × 52 | 939,274 | 7 |
| Uniform fifteen B | 576 × 12 | 70 × 2 | 43,236 | 2 |
| Uniform sixteen B | 576 × 12 | 70 × 2 | 31,362 | 2 |
| Both uniform depths together | 576 × 24 | 70 × 4 | 74,598 | 3 |
| Ordinary plus both uniform B sets | 576 × 1,176 | 70 × 53 | 5,794,858 | 9 |

The last two rows ask for one common code across jobs. A fixed three-bit channel cannot be lossless on the last row. The same nine messages suffice for all five evaluations with no population flag. Do not sum those five scores as independent observations. The matched As recur in the first population.

### Constructive upper bounds

A number in a price list denotes the exact H row of that B goal. Parentheses denote an arithmetic mean, including repeated entries. For a mean of n rows maximize n times R minus the sum of their H values, then use the [ordinary secondary order](../../docs/ADVANCE.md#what-should-three-bits-buy). For each queried B select the row with smallest total primary deficit across **all** relevant As, breaking ties by list order. This defines one retrospective map from B to an integer. It never picks a code for a single (A,B) pair.

- On ordinary jobs alone, either of these lists is lossless using only unmixed old prices. The earlier catalogue gives `721 301 3 13 2 33 123 181`. The fitting set gives `2025 2197 2198 2217 2226 2321 2001 2129`.
- On the union of ordinary and lowered As with ordinary Bs use `2059 2129 (2197 2233) 2198 2217 2226 2321 2001`. Its eight groups contain 318, 32, 48, 48, 496, 96, 96 and 18 B jobs. An earlier-only solution is `(35 181) 301 3 13 2 (3 33 33) 123 181`.
- For just the matched As omit 2226 from the first mixed list and reassign. For just the lowered As omit 2129 instead. **Sharing one map between these two sets requires eight.**
- For uniform fifteen use `123 1`. For sixteen use `6002 6008`. Together use `6001 6002 6007`. Adding 6002 to the eight-row mixed fitting list covers ordinary and uniform Bs. For the common five-population map retain the ordinary-B assignments computed over all ordinary and lowered As.

### Constructive lower bounds

In the triangle each entry is an A where the two indicated Bs have disjoint optimal sets. Compute the best separate total minus the best sum using one common partition. Every listed difference is between one and three. The first eight Bs certify the main lower bound. Adding 6002 certifies nine.

| B | 4049 | 4113 | 4114 | 4209 | 4241 | 4861 | 4881 | 6002 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3977 | 4699 | 4699 | 4699 | 4699 | 4699 | 4331 | 4331 | 4025 |
| 4049 | | 4329 | 3929 | 4329 | 4699 | 4699 | 4699 | 4699 |
| 4113 | | | 4329 | 4777 | 4699 | 4699 | 4699 | 4699 |
| 4114 | | | | 4329 | 4699 | 4699 | 4699 | 4699 |
| 4209 | | | | | 4699 | 4699 | 4699 | 4699 |
| 4241 | | | | | | 4699 | 4699 | 4699 |
| 4861 | | | | | | | 4331 | 4331 |
| 4881 | | | | | | | | 4331 |

**One decision by hand.** On A4777, B4113 uniquely wants partition 16434824, eight singletons. It earns zero now and eight on either B. B4209 uniquely wants partition 14337160, with supports 1, 2, 12, 16, 32 and 192. It earns one now. Its later cost is two on B4113 and zero on B4209, giving totals seven and nine. The separate maximum is 17 and the best shared total is 16. The openings are 3910 and 4601.

For the matched seven remove 4209 and 6002. All remaining witnesses are matched As. For the lowered seven keep the same triangle after those deletions, relabel the ordered B list as `3957 4113 4114 4209 4241 4861 4881` and replace A labels `4699 4331 4329 3929` by `7075 7059 7009 7057` respectively. For the combined matched and lowered sets take the original eight and replace 4777 with 7057.

A3961 separates 6001 from 6007 and 6002 from 6008. For the two depths together, A4699 separates 6001 from both 6002 and 6008.

## Exact price of one fewer message

For a group G of H profiles with multiplicities wᵦ, the minimum regret of forcing a common row is

    C(G) = Σ over A of [ Σᵦ wᵦ Vₐᵦ − max over p of Σᵦ wᵦ vₐᵦ(p) ].

Use all actual As or weight distinct R by frequency. Equal H may always be assigned together. Given any decoded policies, moving every duplicate to its best message cannot hurt. The group mean realizes C(G), and adding members cannot decrease it.

Use the six extra H profiles represented by `4457 4460 4489 4492 4861 4863`, with multiplicities 5, 3, 5, 3, 1, 1. Each row below gives a set of B representatives that must occupy different messages to beat the stated loss.

| Population and budget | Representatives in order | Least C of two representatives | Least C of an extra with any except the first | C of first plus all six extras |
| --- | --- | ---: | ---: | ---: |
| Ordinary, seven | 3957 4049 4113 4114 4137 4146 4241 | 42 | 44 | 18 |
| Ordinary and both uniform depths, eight | 3977 4049 4113 4114 4137 4146 4241 6002 | 66 | 44 | 12 |

The weights for the first row are 42, 18, 32, 48, 12, 70, 96. For the second they are 12, 18, 32, 48, 12, 70, 102, 6. With any smaller loss the representatives consume all messages, so every extra must join the first. That group by itself reaches the proposed lower bound.

Both bounds are attained. On ordinary jobs remove 2001 from the unmixed fitting list and reassign. This earns **5,720,242**. On the larger rectangle take `(3921 4175) (3980 6002) 2217 2226 2129 2197 2198 2321`. The assigned counts are 618, 66, 168, 96, 30, 48, 48, 102. Only the twelve Bs with profile 3977 lose one each, giving **5,794,846**.

## Where the fitted dictionary lost 72

The selected [fitting procedure](../../scripts/advance/prices.py) left seven active rows. Even with the best available message per B, its entire ordinary deficit comes from A4331. Four H classes represented by 3957, 3977, 3980 and 4041 lose one per B, with multiplicities 42, 12, 12 and 6. All four occur in fitting, at 2053, 2059, 2060 and 2121. The R of A4331 occurs once in comparison and once in tuning at 3563, with no fitting occurrence.

On A4331 code 2 selects partition 16156232, earning two now with forecast cost 635/812. Partition 14337672 earns one now with zero charge. Against B3977 their true costs are two and zero. One extra A finish loses two B finishes. Retaining the frozen active rows and allowing one additional fitting price, 2059, suffices to remove the entire deficit even with a common assignment over ordinary and lowered As. Finding that row and assigning the messages used hindsight.

## Where mixing old prices provably fails

On B6002 only bodies 1 and 5 can declare from singletons. They cannot declare together on support 17. Thus L(17) = 2 and L(34) = 0. Every actual B price in the earlier, fitting and tuning libraries has L(17) = L(34). Every affine combination preserves the equality. Call the shared forecast x.

- On A3961 the sole optimal partition 6866568 earns seven now and splits 17. Retaining 17 in 6850184 earns eight now and has eight passing surveys against seven. Every other support is unchanged. The optimum needs **x > 1** because the rival wins the tie.
- On A4703 all five primary optima earn four now and retain 34. Splitting only 34 gives five feasible rivals earning three. The corresponding partition pairs are `4768904→4899976`, `4769416→4900488`, `6866568→6997640`, `14206088→14337160` and `14206600→14337672`. Any true optimum requires **x ≤ 1**.

The tie rule is essential here. Sixteen of the 50 distinct old H vectors have some optimum in common with B6002 on every A, while none makes the right canonical choice everywhere.

I repeated these two tests for **all** optimal partitions on each A. On 71 As, for each optimum there is a rival retaining 17, gaining one current declaration and winning the secondary tie. On ten As every optimum has a rival splitting 34 at a cost of one current declaration. These ten are `4703 4731 4735 4763 4767 4795 4799 4831 4859 4863`. Whichever x is sent, at least ten declarations are lost per B of this profile.

The profile occurs on `6002 6004 6006 6010 6012 6014`. The lower bound of **60** is attained by `(13 125) 1` from the earlier catalogue or `(2004 2321) 2001` from fitting. The best pure old price for the hard profile loses eleven each. It also fails on 4699. The six other depth-sixteen Bs can be served exactly.

On ordinary plus both uniform depths, eight old-price mixtures lose at least **66**. If 6002 shares a message with any other representative in the second row of the regret table or any of the extras, that pair costs at least 66. Otherwise seven rows must serve the other representatives and extras, losing at least twelve in addition to the sixty. The unmixed fitting list attains 66. A ninth row `(2004 2321)` brings this down to sixty. A ninth row with the actual asymmetric price 6002 eliminates the loss.

## Checks and limits

The [cover calculation](../../scripts/advance/bandwidth.py) searches by extending a clique while preserving every per-A intersection. Its selected groups can differ from the explicit price lists above. The [regret certificates](../../scripts/advance/limits.py) check the one-fewer-message budgets and the equal-price obstruction.

I reconstructed the H coordinates from `b.tsv` and decoded the terminal blocks of `a.tsv` from the [bank exporter](../../src/bin/cam-advance/bank.rs). I separately joined `tracks.tsv` by surviving mask and body, evaluated all physical A alternatives against the eight B declarations, and recomputed the witnesses, weighted collision bounds and example rows with literal secondary ordering. The totals match the [scoring convention](../../scripts/advance/score.py). The [development obstruction](22_unseen.md#when-a-price-table-cannot-work) predicted the cost asymmetry. The two A witnesses above come from the comparison itself.

These are finite, primary-value certificates. They depend on the stationary body, two decisions per blank, available partitions and a message sent before A. The old-price obstruction also depends on the specified tie rule. The calculations establish neither a way to identify the right group cheaply on a new geometry nor a channel requirement for another physical law.
