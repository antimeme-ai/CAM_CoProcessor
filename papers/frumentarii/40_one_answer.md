# 40 · A sensor that forgot a cut

**One imagined sensor reading on B changed both pieces.** The wide predictor understood the first cut. It then predicted that a point on the already cut surface would grow back by one unit. That number told the planner the second reading would be useless. The planner decided to start the previous piece differently.

These are deliberately chosen [post-comparison examples](../../journal/0119_single_answers.md). The [primary test](../../docs/MARKS.md) uses every drawing, including all the predictions that make no difference. Member numbers below start at one. Hypothetical cut numbers 1–112 are local to the planning menu. Numbers in the physical trial tables are from the actual simulator library. All depths are discrete.

## The branch that vanished

Take B **12052**. The high and low sites are (12,5) and (11,6), with respective demands 3 and 2. Compare candidate members 1 and 5, with the same fresh depth response and different radii. Use cut 35 at (12,3) to depth 3, then cut 82 at (11,4) to depth 2. Both histories are permitted under the original drawing. Both members report 3 on the first cut.

| Member | Earlier depth at second center | Old minimum under second cut | High, low after both | New minimum | Final reading |
| --- | ---: | ---: | --- | ---: | ---: |
| 1 | 0 | 0 | 0, 0 | 2 | 2 |
| 5 | 3 | 0 | 3, 2 | 2 | 3 |

The two centers are √2 apart. For member 5 the first cut reaches the second center but misses part of the second footprint. Cutting the remaining material to 2 leaves the center at 3. Member 1 misses the other center and both required sites. At the final reading the planner can therefore declare the piece for 5 alone. [Study 34](34_forecasting_marks.md) distinguishes a center from the minimum across a footprint.

[Wide 411](../../docs/results/marks/learned/answers/411.npz) predicts the 17 first depths correctly on both members. It then gives both a final reading of 2. Its terminal record on member 5 is (3,2,2,**2**). The markers suffice, but the predicted leaf also contains member 1. No declaration. In fact the model predicts that *no* tree on that support can declare. Change just the last 2 to 3 and rerun the search without touching the actual sensor. On both support 17 and support 255 the predicted maximum goes from zero to one. The other 19 maxima stay fixed.

| Forecast | 000 | 001 | 010 | 100 | 101 | 110 | 111 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original fitting projection | 6,911 | **6,971** | 6,910 | 3,552 | 5,009 | 6,820 | 6,908 |
| One changed reading | 6,924 | 6,971 | **7,006** | 3,848 | 5,062 | 6,847 | 6,992 |
| [Earned on the 576 As](../../docs/results/marks/assessment/1/values.tsv) | 5,363 | 5,276 | **5,450** | 4,273 | 4,595 | 5,402 | 5,365 |

The two projection rows use 768 fitting As. The payment row uses different jobs. The field changed the price from 001 to 010. The actual work changes only through that price. In particular **member 5 is a hypothesis**, never information supplied about which body the tool has.

**Try an impossible correction.** Sweep the changed reading through every depth 0–16. All sixteen alternatives to 2, including 0, select exactly the same 21 opening and continuation plans, maxima and price as 3. A zero reading with a floor of 2 contradicts the stipulated observation law. It still distinguishes the two members. Only the original 2 pools them. Payment for the message is blind to this distinction between a physically accurate prediction and a fabricated discriminator.

## The physical consequence

Use actual member **7** and A **3929**, with B 12052 as before. Only the surviving group passes between pieces. The B planner has a fresh blank and the full library. All action numbers in the table below are physical. Brackets give the purchased readings. Each final support is a bit mask.

| Price | A actions | A support | A deficit | B actions | B support | B deficit | Declared |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: |
| 001 | 2010 [2], 1163 [2] | 96 | 2 | 1996 [2], 2540 [2] | 64 | 1 | 0 |
| 010 | 3317 [3], 3374 [3] | 68 | 0 | 3225 [3], 1996 [3] | 64 | 0 | 2 |

Both paths eventually identify member 7. Only one does so with two finished pieces. Across all eight possible bodies for A 3929, declarations rise from 9 to 12 of 16. Of the 4,608 pairs of physical histories using this B, 48 gain two pieces, 103 gain one, 4,432 tie and 25 lose one. For example, on A 3932 with member 1, both plans finish A. Under 001 the group narrows to member 1 and B finishes in one cut. Under 010 the group still includes 5. B does not finish. **A better decision on the population can still hurt one actual member.** Across this whole panel of A jobs for 12052 the 174 added declarations come from gaining 370 on A and losing 196 on B.

This is a local perturbation of a forecast containing other errors. On the same B keep the original reply and instead correct the predicted high marker 3 to 2 on member 7 after cuts 36 and 84. Now only the count on support 96 changes and the message goes to 000. On the neighboring drawing 12053, no individual erroneous terminal field on a winning Wide or calibrated two-cut path restores the calibrated price.

## A JEPA example with a different cause

On B **249795**, member **3**, the model [111](../../docs/results/marks/learned/answers/111.npz) predicts the 17 first fields correctly after the sweep 50. The high site at (14,2) has depth 1. Then cut 69 is at (16,5), too far to touch it. JEPA forecasts (11,3,3,3). Literal stock gives (1,3,3,3). Even the forecast's own second footprint, regardless of the model's estimate of its gain, rules out that change.

Replace just 11 by 1. The predicted maxima for supports 4, 68 and 196 fall from (1,2,2) to (0,0,1). The message goes from 100 to 010. [Actual declarations](../../docs/results/marks/assessment/2/values.tsv) rise from 3,864 to 4,631. On A **3921** with member **7**, both policies start with 1860 and observe 2. Price 100 selects 2689 next, leaving support 68. Price 010 spends that turn on probe 38, leaving support 96. A fails either way. On B both final surfaces of member 7 pass independent inspection. Only the policy that probed can declare. It identified the body at the first contact on B. In the other branch member 3 is still possible.

On this second B, all 767 extra declarations are on B. Yet the number of pieces passing independent inspection **falls by 760** across the 576 As and eight members. There are 615 fewer passing As and 145 fewer passing Bs. The tool has become better at obtaining enough evidence to declare a finish while producing fewer physically passing surfaces. Count both. An aim such as maximizing the number of pieces that would pass a later independent inspection could lead to different choices.
