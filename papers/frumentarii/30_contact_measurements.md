# 30 · Does an earlier force reading tell us which piece will finish better?

**Choosing the setting with the lowest earlier roughness beat choosing the lowest force on any one axis.** In this turning experiment the margin over the best force rule was 0.116 µm of average surface roughness. It depended on one later measurement. In a separate milling experiment, carrying the longest-lived choice across speed groups cost 46.9 minutes of reported tool life.

These are retrospective choices among published observations. Page numbers count PDF pages including repository covers in the [six archived papers](../manifests/30_contact_measurements.tsv). None of these copies identified a downloadable series with synchronized signals, tool identity and finished outcomes.

## Replay the run order

[Duc, Long and Chien 30001](https://doi.org/10.3390/lubricants7050040), §§2.1, 2.1.3 and 3.1, pp. 4 and 7–8, Table 3, give three force components and a separate surface roughness measurement Ra for each run. The design specifies four repeats of eight settings. Grouping by printed fluid, particle, concentration and speed yields nine groups. Standard orders 2, 10 and 18 list soybean oil while 26 lists emulsion at otherwise identical levels. Exclude all four, corresponding to **run orders 2, 10, 19 and 21**.

Split after run 16. The remaining 14 earlier and 14 later records cover seven common settings. For each signal, rank settings by increasing earlier mean. Compare every unordered pair against the order of later mean Ra. Select the setting with the lowest earlier mean. Its excess roughness is its later mean Ra minus the lowest later mean across settings. Use the printed decimals before rounding. Uniform choice weights each setting equally.

| Earlier measurement | Correct pairs of 21 | Later Ra of choice, µm | Excess Ra, µm |
|---|---:|---:|---:|
| Ra | 18 | 0.684 | 0 |
| Fx | 10 | 1.0225 | 0.3385 |
| Fy | 15 | 0.800 | 0.116 |
| Fz | 12 | 0.800 | 0.116 |
| Uniform random ranking, expectation | 10.5 | 0.98514 | 0.30114 |

The lowest earlier mean Ra came from runs 1, 5 and 7. Its **only** later observation was run 17. The Fy choice came from run 9 with repeats 18, 29 and 32. Move the split after run 17 and keep only shared settings. The winner disappears. Ra, Fy and Fz tie for best choice among six alternatives.

If force is already available, buying 14 earlier Ra readings for one decision breaks even against Fy at 0.116/14 ≈ **0.0083 µm of equivalent loss per reading**. Buying just the first Ra per setting gives the same choice with seven readings. This calculation assumes timely results and common piece costs. The 21 pairs reuse seven settings. Lower force is a simple proxy. Run order establishes neither tool continuity nor when the measurements became available. [Study 21](21_measured_value.md) examines a larger set of repeat observations without known order.

## Where transfer breaks

- **Speed changes the winner.** [Proud et al. 30002](https://doi.org/10.1016/j.wear.2023.204798), §§2.2, 3.2 and 3.4, pp. 4, 7–8 and 11. In Fig. 3 the middle hybrid flow lasts 215.1 minutes against 62.4 for emulsion in the slower group. In the faster group it lasts 15.0 against 61.9. The authors report abrupt failure without substantial prior flank wear. They inspected after each initial pass and later every two minutes. They sampled intact wall material before the failure location for post-process roughness. Three spatial readings offer no demonstrated warning time.
- **Similar power changes hide different wear.** [Salur et al. 30003](https://doi.org/10.3390/met11111674), §§2.1–2.3 and Table 4, pp. 4–6. Subtract lubricated from dry at matched conditions. Rows 1 and 5 differ by 1.50 W and 19 µm flank wear. Rows 3 and 7 differ by 1.48 W and 203 µm. Lower power selects greater wear in 7 of 28 unordered row pairs. The tests used fresh tools and workpieces. Eight setting summaries with retrospective peaks cannot establish a single tool's history.
- **Life depends on the endpoint.** [Taylor et al. 30004](https://doi.org/10.1016/j.promfg.2020.02.187), §§2.4 and 3.2, pp. 6–8, Fig. 3, average 24 locations every 10–25 passes. The two wear curves overlap early and reach 0.25 mm mean wear after 73 and 120 minutes according to §3.2. The last photo in Fig. 4 says 121 minutes. [Tapoglou et al. 30005](https://doi.org/10.1016/j.procir.2020.06.008), §§2–3, pp. 3–4, Figs. 2 and 4, use a single insert and a flank wear endpoint. Life spans 18.5–150 minutes despite final Ra bars around 0.2–0.3 µm. The graph labels µm and adjacent prose says mm.
- **Contact history and duration vary together.** [Priest et al. 30006](https://doi.org/10.1016/j.procir.2022.03.024), §§2–3, pp. 3–5 and 7, Table 2 and Figs. 1–3. Fresh and retraced tracks share just two speed and indentation combinations. One protocol fixes steady engagement time, the other counts revolutions. Pin thermocouples sampled at 75 Hz behind the interface. Their temperatures never settled. This drilling analogue leaves instantaneous contact temperature unknown.

## Next comparison

On one target machine the [NIST replay](../../docs/results/force.md) found zero mean choice regret with a same-speed correction and 26.04 N with global transfer. Its retrospective force label cannot score finish. Record piece, tool and [remount](17_contact.md) identities, inspection release times, failures and independent finish. Freeze the choice before each later piece. Compare no update, force alone and a paid finish reading. Hold out entire tools and speed groups separately. Count failed pieces even when only intact surfaces were measured.
