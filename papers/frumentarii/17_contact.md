# 17 · What survives the next contact?

**Keep a measured reference alongside the last result.** A previous channel predicted the next width well in one remount sequence. In another experiment an old width beat an old depth on average as a choice of what to remember, yet retaining either was worse than falling back to the measured diameter and target depth. These are offline forecasts. None of the records shows the result of taking an untried action.

## A paid reading between channels

[Attanasio 17001](https://doi.org/10.3390/mi8070221), pp. 11–13, Fig. 9 and Table 4, used one cutter at fixed conditions, removing and rotating its holder between four channels. Edge radius stayed at 4 µm. A microscope gave diameter 802.2 µm. A separate probe averaged four positions per channel, yielding **807.2, 806.2, 806.5, 805.5 µm** in the reported sequence. The last label is 260 in Table 4 and 270 in the text. Table 5's inferred run-out already uses channel width and cannot independently verify it.

Consider a binary forecast before each of channels 2–4. Will its mean width exceed a specified threshold? Integrate unit mistakes over thresholds in µm. Two answers differ exactly between the predicted and observed widths, giving absolute error. This gives equal weight to misses and false alarms. Start with the measured diameter available to everyone. At each gap, either keep the estimate or pay c to replace it with the latest mean. Charge once per four-position scan in equivalent units of total error. Assume a result can arrive before the next commitment. The paper establishes no such turnaround.

| Read after channel(s) | None | 1 | 2 | 3 | 1,2 | 1,3 | 2,3 | 1,2,3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Sum over three forecasts, µm before fees | 11.6 | 3.4 | 5.0 | 9.3 | 2.0 | 2.7 | 5.3 | 2.3 |

Add c per reading. For nonnegative c the retrospective minimum switches from reading after 1 and 2 to reading after 1 alone at **1.4**, then to no reading at **8.2**, with ties at equality. Producing the first channel and checking the initial diameter are common expenses. At a single threshold of 806.3 µm, diameter alone makes one miss, while carrying channel 1 makes two false alarms. The choice depends on the goal. The 0.3 µm penalty for refreshing after channel 3 is just the difference between widths 3 and 2. Perturb each by ±0.1 µm (§4 instrument accuracy) and the penalty spans 0.1–0.5 µm. This sensitivity check ignores registration error. One sequence cannot certify a tolerance or a refresh schedule.

## When the reference changes the winner

[Abeni et al. 13014](https://doi.org/10.3390/mi15030305), v2 §§2.2.2–2.2.3 and Tables 3, 4 and 6, report both width and depth. Use the 14 tabulated test means, despite 15 slots in the text. Each width averages five positions after deburring. Each depth averages three before deburring. Feed varies, and the numbering does not establish execution order. To test sensitivity, take every ordered pair of distinct rows equally, using the first to forecast the second. These 182 pairs reuse 14 observations. They provide no longitudinal replication.

| Quantity | Fixed reference, µm | Mean absolute error at reference, µm | Using first row of pair, µm | Pairs improved |
| --- | ---: | ---: | ---: | ---: |
| Width | 800 nominal | 16.67 | 14.58 | 112 |
| Width | 789 measured | 10.73 | 14.58 | 66 |
| Depth | 250 target | 13.12 | 19.58 | 63 |

With equal additive prices per µm, keeping the other coordinate at its reference, carrying width saves 2.09 against nominal but **costs 3.85** against measured. Carrying depth costs 6.46. Width still loses at both 787 and 791 µm, the ends of the reported diameter range. Dropping test 13, the deepest slot, still leaves a 3.44 µm penalty for depth. Count reference acquisition separately. The study measured tool diameter three times before each test and reports only a summary.

## Other ways a reading can age

- **Four tools.** In [17003](https://doi.org/10.17632/w2k4358g62.1), use diameter means D, G, J, M in `Kyocera_Results_Full_DIB.xlsx`, sheet `Preliminary Trials`, rows 3–9. Use row order. The brass comparison sheet halves the cut counts for the same readings. Rows 10–11 show zeros with absent reductions for tool 2. K6 and L6 differ by 45 µm. For each held tool and each next row, treat the other three complete traces as prior experience. Their median diameter at that row costs **23.60 µm** mean absolute error. Holding the last observation costs **38.75**. Adding the median of the other three tools' individual changes to the last observation costs **20.92**, improving on the prior in 17 of 24 comparisons and in aggregate on each tool. The latter comparison breaks even at 2.69 µm per paid previous checkpoint on this score. The target is tool diameter, with units inferred from the half-millimetre tool in [17002](https://doi.org/10.1016/j.wear.2018.11.018), §2.3 and Fig. 1. Its §§5.2 and 5.4 describe how relocation spoils absolute wear inferred from slot profiles. [17004](https://doi.org/10.1177/0954405420969347), Figs. 15–18 and conclusion iii, reports that removing a tool for measurement can itself change run-out and clamping length.
- **One aging outlet.** [Nedić and Baralić 17005](https://www.tribology.rs/journals/2010/2010-2/5.pdf), pp. 40–41, Tables 1–4, pair five increasing outlet diameters with independent mean surface roughness at three heights in each of three materials. Roughness rises in 23 of 36 successive comparisons and only 4 of 9 on the largest diameter increase. For each material and height, holding initial roughness costs 0.605 µm mean absolute error on later checks versus 0.296 using the immediately preceding roughness. That costs 27 extra height means, each covering five positions. Age and diameter move together. [17006](https://doi.org/10.5545/sv-jme.2017.4424), Figs. 12–13, excludes an asymmetrically worn outlet from its diameter correlation because the resulting jet was much wider.
- **Five consecutive parts.** [Hansen and Fritz 17007](https://doi.org/10.5281/zenodo.23110552), pp. 19–20, Fig. 1, combine a rotating wheel contact measurement with a process offset updated across parts. Shaft diameter errors were +1.3, +0.3, +0.1, +0.4 and −0.7 µm. Four later parts met the reported ±1 µm tolerance. No isolated comparison identifies how much came from either signal.
- **False replication.** In [17008](https://doi.org/10.5281/zenodo.20696006), v1.0, all 24 numbered folders have a tip radius and a finished roughness record. Under `Tool_cutting_performance/Tool_wear`, 16 `MeasuredData.csv` files only report unavailability. The other eight reduce to four traces after whitespace normalization. For example, EDM_PCBN 01 and 02 share both 6.844 µm tip radius and wear sequence but have Ra 0.240 and 0.229 µm. No row links a new finish to each wear time.

## Next comparison

On matched fresh pieces, keep no memory, a measured body reference, a last width, a last depth or a reference plus the last residual. Cross stable mounting, remounting and body replacement with unchanged and changed goals. Include a group where reading the body requires removal. Record the last time a choice can change, actual result availability, intervention expense, and any first piece sacrificed. Judge both pieces with independent registered profiles at several heights. Separate unnecessary deferrals from irreversible excess.

[Monroy Vázquez et al. 17009](https://doi.org/10.3390/ma6041434), §§2.2–2.4, matched one randomized order across three cutters per material, 16 channels each in three materials. Seek the 144 original rows with tool, run order, three-level widths, depth, measurement and remount times. The published aggregates cannot recover the pairings. A section prepared after the series is useful for scoring and too late to steer the next choice.
