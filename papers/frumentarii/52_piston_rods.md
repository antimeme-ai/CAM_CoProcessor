# 52 · Which piston rod should the tool inspect next?

**A real four-piece production cycle gives us a way to test an inspection decision after machining.** In a pilot of 49 candidate cycles, either fixed choice between the last two rods found six coaxiality readings above the limit. Even knowing both answers in advance could find only ten with one inspection per pair. The price of learning from the first two rods matters.

[Study 47](47_four_jobs.md) found two simulated histories where predictions for each remaining piece agreed but the best next action changed. Here we can replay the purchase of measured values. The archive leaves open whether the same distinction will pay on real parts.

## How to identify four pieces

[Jourdan, Biegel, Bretones Cassoli and Metternich](https://doi.org/10.1016/j.procir.2024.08.390) describe the CiP-DMD production experiment. In [52001, pp. 3–4, §§3.1–3.2 and Figs. 3–5](https://zenodo.org/records/8420132), one 436 s turning cycle yields four stainless piston rods from one 750 mm bar. Staff attach and scan QR labels sequentially after processing. Fig. 5 shows three separate instruments for coaxiality, diameter and length.

Use the [PTW release](https://cipdmd.ptw-darmstadt.de/) and [InterQ files at revision 53cebcb](https://github.com/HannesJoern/interq_data_acquisition_public/tree/53cebcb638cb48b93d1f11c45f851a539994e71d). InterQ's README (52204) identifies the same experiment. The [source ledger](../manifests/52_piston_rods.tsv) gives the exact files and hashes. The PTW README asks researchers to cite the paper. I found no explicit redistribution license for the separate measurement files.

1. Read PTW's piston `quality_data.csv` (52202) with semicolon delimiters and decimal points. All 673 six-digit IDs are unique and have three values. Group by the first four digits and require suffixes 01, 02, 03 and 04 exactly once. Of 195 prefixes, 139 have four rows, 23 have three, 15 have two and 18 have one. File order does not define a batch.
2. Join by exact ID to [52210, scan times](https://github.com/HannesJoern/interq_data_acquisition_public/blob/53cebcb638cb48b93d1f11c45f851a539994e71d/process/turning/data/all_scan_timestamps.csv). The header has two fields and the rows have three. Read the ID first, then the day-month-year date and time together, then a constant zero. The time zone is unspecified. The 950 scans increase in ID and time across prefixes 2001–2238, missing 206003 and 222302. There are 236 complete quartets, 235 with all scans on one date. The median same-day gap between adjacent suffixes is 96 s against 203 s from 04 to the next 01.
3. Check the inference against [52212, turning log](https://github.com/HannesJoern/interq_data_acquisition_public/blob/53cebcb638cb48b93d1f11c45f851a539994e71d/process/turning/data/Fertigungslog_Drehmaschine%20neu.xlsx), sheet `Tabelle1`. Row 4 calls four scrap parts a batch. Rows 9–12 record an insert change at 202604, a day count of 108 and the next start at 202801. Rows 19–27 record runs 206101–209404 and 209501–211604. Row 56 documents discarding 224801–03 after an error on 224804 and replacing them with a new batch. The records support the grouping but give no separate bar ID for verification.

**The scans do not date the release of a measurement.** Log row 44 records a missed scan and later correction. Rod 219903 was scanned on October 11, rod 219904 on October 17. Even among the 128 complete joined groups, six span longer than 436 s between scans 01 and 04. Neither suffix nor scan time establishes machining order within the cycle. Use the suffixes as labels in a hypothetical inspection queue after production.

## Which records survive?

**128 disjoint candidate quartets** have three measured features on every rod and four scans on a common date. They span seven dates. The joined rod count includes partial groups. The last column also excludes any listed rework.

| 2022 scan date | Four same-day scans | Joined rods | All four measured | No listed rework |
|---|---:|---:|---:|---:|
| Sep 6 | 27 | 105 | 25 | 25 |
| Sep 9 | 32 | 120 | 24 | 24 |
| Sep 12 | 34 | 126 | 26 | 23 |
| Sep 27 | 22 | 88 | 22 | 2 |
| Oct 7 | 30 | 0 | 0 | 0 |
| Oct 10 | 36 | 74 | 9 | 9 |
| Oct 11 | 16 | 11 | 0 | 0 |
| Oct 17 | 27 | 58 | 11 | 11 |
| Nov 4 | 11 | 44 | 11 | 11 |
| Total | 235 | 626 | 128 | 105 |

* **Release differences.** The paper describes 847 products. PTW's updated README (52203) lists 928 rods, 847 bottoms and 802 assemblies. Piston metadata (52201) contains 898 IDs, exactly the scan set less 52 rework IDs (52206). All 876 process entries have empty data paths and lack the example's start and end fields. Only 489 IDs carry quality measurements in the JSON, all agreeing with 52202. That CSV contains no measurement timestamps. Of its 47 IDs without scans, 46 are in the December production range and one is 222302.
* **Matching.** All 583 rows in InterQ's turning quality table (52208) agree with 52202 on all three values. PTW adds 90 rows, including 74 on Oct 10. InterQ's other quality table (52205) differs on length at 224803 and 224804. The unformatted export (52209), line 155, pairs 224803 with length ID 224901. Those December groups stay out. Intersecting the complete panel with both InterQ quality and PTW JSON leaves 96 groups.
* **Units.** The PTW README and InterQ limits (52207) give closed bands [0,50], [−0.018,0.018] and [163.45,163.75] respectively. Export 52209, lines 3–8, identifies diameter after the thread with nominal zero and length with nominal 163.6000. The instruments and limits suggest µm for coaxiality and mm for the other two. The inspected files leave the units implicit. Use file units and treat the diameter reading as a signed deviation.
* **Selection.** The rework list intersects 47 PTW quality rows. Removing any affected group drops 23 quartets, 20 on one date. The English log (52211) ends in September. The German log records later adjustments and breakage. Groups share a lathe, tooling histories and days. The panel conditions on all four inspections being recorded. Eligibility, rework, row order and file membership could reveal outcomes. Exclude them from the policy inputs.

## How much can better targeting buy?

I used September 6 and 9 for the pilot, all 49 complete groups. The 196 measurement triples are distinct. There are 26 high coaxiality readings, one out-of-band diameter and no length misses. On suffixes 03 and 04, 39 groups have neither coaxiality miss, two have both, four have just 03 and four have just 04. Group 2007 is an example of a miss on 03 alone.

| Buy one later coaxiality reading | Exceedances found |
|---|---:|
| Always 03 | 6 |
| Always 04 | 6 |
| Choose 03 if 01 exceeds 02, otherwise 04 | 5 |
| Reverse that choice | 7 |
| Hindsight best for each pair | 10 |

The two slot rules use the earlier coaxiality readings and have no established physical basis. If the sole benefit of buying both earlier checks is finding more later exceedances, even perfect targeting adds at most 4/49 units per quartet over a fixed choice, or **2/49 per extra check**. Direct detections on the earlier rods belong in a separate account.

## When does the joint prediction matter?

Give one unit for detecting a recorded coaxiality exceedance above 50 and charge p per reading. After earlier evidence, allow stop, inspect C = 03 or D = 04, then optionally inspect the other. The fees and queue are hypothetical. For exactly one purchase it suffices to choose the higher marginal risk.

**With binary replies the same ordering still works.** Let a and b be the conditional exceedance probabilities on C and D and m the probability both exceed. Write [x]₊ = max(0,x). Inspect C first, then buy D only if the expected detection exceeds its fee.

    Q(C) = a − p + [m − pa]₊ + [b − m − p(1−a)]₊.

Exchange a and b for Q(D). If a ≥ b and 0 ≤ p ≤ 1, the first positive part in Q(C) loses at most p(a−b) relative to Q(D). The second loses at most (1−p)(a−b). Together they cannot outweigh the immediate advantage a−b. Dependence can change whether to start. It cannot make the lower-risk piece strictly better to inspect first.

**Keep the graded reading.** Split the within-limit readings into two bins and keep exceedances in a third. For each reply bin j the continuation term becomes

    [P(C in j, D exceeds) − p P(C in j)]₊.

Add these terms to a − p. Swap roles for D first. As a synthetic check, take these counts over 16, C rows and D columns.

    0  0  4
    2  2  0
    2  2  4

Both marginal counts are (4,4,8). At p = 1/2, checking C first earns 1/8 by also checking D only after C's first bin. Checking D first earns zero. Transposition flips the decision with both marginals unchanged. This tests the calculation. The rods may show no such advantage.

## A paired replay

Give all methods the same initial readings, for example four signed diameter deviations, and account for their cost. Compare zero, one and two earlier paid coaxiality checks on 01 and 02. Reveal only purchased values. Use the [paired observations](48_paid_prefixes.md) from complete fitting groups to estimate both possible orders. Freeze the interior bin, prices, tie rule and scheduling policies before comparison.

To isolate the first choice, score both possible starts on each later pair with the same rule for deciding on a second check. Also score the complete policy including its option to stop before buying either. Compare the best fixed order chosen on development groups, higher marginal risk, independent marginals, smoothed joint counts, slot alone and earlier evidence shuffled between groups within date. Include stop and inspect-all. Report how often the first choice changes, its paired gain, numbers checked, earlier and later detections, later utility at equal earlier cost and total net after all fees. Keep each quartet together and report by date. Permuting roles creates no additional independent groups.

**Prior exposure.** The audit covered all IDs, clocks, missingness and cross-source equality. Source previews also exposed scattered later values. Beyond the pilot exclude complete prefixes 2108–2113, 2165, 2213, 2214 and 2238 from a numerical reserve. This leaves 69 groups across September 12 and 27, October 10 and 17 and November 4, respectively 26, 16, 8, 9 and 10. Removing listed rework leaves 52. This is a small comparison on later dates, with the selection already examined.

Reordering the checks assumes that the same readings would result. Gauge repeatability, turnaround, actual inspection fees, true scrap losses and the effect of skipping a measurement remain unknown. For a different test with recorded production and measurement clocks, [Study 21](21_measured_value.md#when-the-clock-is-recorded) has only three tool phases. Neither collection establishes the effect of changing the next cut.
