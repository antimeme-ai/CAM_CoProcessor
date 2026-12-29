# Paired viewer · What changed before a reading?

I compared the offline [viewer](../../scripts/pairs.html) in Chromium with the original [study tables](../EXPERIENCE_RUN.md#two-goals-with-two-actions-each). Two corrections matter to the interpretation.

**A split is useful only to the extent it survives the handoff.** The original `splits` used full memory for every policy. On 901 → 912, body 2, Reset showed zero B acceptances over eight yet credited a ring probe with four over four. The revised version widens the planning prior and counts only the original members. I checked both counterfactuals against `runs.tsv` after reading 2 on A. The four physical bodies are 2, 3, 6 and 7.

| Next goal | Memory | Probe on A, B accepted | Witness dwell on A, B accepted |
| --- | --- | ---: | ---: |
| 912 | Reset | 0 | 0 |
| 912 | Radius when known | 2 | 0 |
| 912 | Full | 4 | 0 |
| 1102 | Reset | 0 | 0 |
| 1102 | Radius when known | 0 | 0 |
| 1102 | Full | 2 | 4 |

**Distinguish a changed continuation from the branch actually taken.** At Start on 951 → 1081, the original `describeEffect` identified a change on body 3 and none on body 2 before either reading. The corrected line says four of eight continuations change. I checked identical Start text across bodies on all 2,764 Plan both toggles changing only the continuation. After the first reading it identifies which of those changes affect this body. The timeline previews the evaluator's trajectory. For example, on 1221 → 901 it omits A's second slot on body 1 and B's second on body 3. That preview belongs to navigation.

**Counts and interpretation.** The browser's tree choice and both piece totals matched all 4,665,600 policy entries in `pairs.tsv`. Choose used Witness on 350,766 pairs and Carry on 167,634. The presets tie on accepted count on 109,362 pairs. Across the 259,200 tight-to-loose comparisons Plan both changed 17,013 openings and 2,764 continuations. Of those 19,777 changes, 18,598 left total acceptances equal. The help now explains the [tie order](../EXPERIENCE.md#1--what-belongs-to-a-piece). A change in the plan alone establishes no acceptance benefit.

I also checked the rendered commands, readings, priors, surviving sets, action counts, declaration and survey timing and trial totals against `trees.tsv` and `runs.tsv` on all 4,243 available stages of nine goal pairs across all policies and bodies. The pairs were 901 → {902, 912, 1102}, 951 → 1081, 1007 → 1465, 1077 → 1465, 1221 → {901, 1130} and 1610 → 1620. I found no remaining decision or counting discrepancy.
