# Code review · What happens when evidence expires?

I checked [expiry](../../src/bin/cam-life/expiry.rs), [record writing](../../src/bin/cam-life/records.rs) and [the command line](../../src/bin/cam-life/main.rs) against [the plan](../EXPERIENCE_PLAN.md). One input fault was corrected. No unresolved scoring or dispatch discrepancy appeared in the small run.

## Reconstruct the material

I decoded commands from row-major centers and independently rebuilt the goal bands and swept discs. For each action I advanced the actual surface and a separate surface for each possible body. I checked admission, endpoint or probe reading, surviving mask, stopping on contradiction or certain completion, paid counts, first excess and the final survey. Optional removal also equals total removed minus loss minus fulfilled requirements.

All 7,680 swaps, 16 witness runs, 32,400 individual table runs and 344 first-piece transcripts matched. Across the swaps I checked that a common prior and public history on a given protocol and goal yielded the same next request. I grouped changes using the two body identities only after replay. All 48 expiry rows and 83 nonzero event rows matched.

- The small run has 604 damaged pieces with no contradictory reading and 514 first damaged on the conflicting step. In 432 of the 604 silent cases another action followed the first loss.
- In `swap 901 2 4 3` under Response, the depth-7 calibration reads 4. A ring probe reads 0. Masks narrow from 136 to 8. The next sweep gives 4 against a predicted 3. Mask zero, conflict and first loss all follow the third paid action. W = 0, V = 11, O = 46. The calibration contributed 20 of those optional units.
- There were 260 false declarations with V = 0. Conversely 32 surveys passed after a conflict. For example, `swap 911 0 2 1` under Fixed realizes 4 on the first sweep. The extra depth fits the allowance. The tool has lost its only explanation and cannot declare.

In the recorded swaps, every conflict after the prefix occurred at or after a work-patch cut. The implementation separates prefix conflicts by step count. If later protocols permit extra diagnostics, recheck this correspondence before interpreting the columns as physical contact timing.

## Reconcile the reports

Summing the actual member runs recovered each of 4,320 cell rows and 510 future prices. Repartitioning by properties, fixed questions and adaptive choices recovered all 120 query rows and 846 retention summaries. Add `cal_I` to retention interactions for the current piece. Its `cal_O` is already included in optional removal. Expiry interactions include the current prefix. Both comparisons charge the previous witness separately.

Joining each first tree and actual body to its delivered second-piece prior reproduced all 7,200 paired policy executions and the reported per-goal, family and overall counts. I also recovered mask deliveries and the four-by-four trade tables. Calling `swap` for all 1,920 small input combinations and `trace` for all 800 goal-pair and body combinations matched the serialized records line for line.

## Command-line correction verified

An invalid body argument containing byte 0xff made the initial Unix argument reader panic with exit 101. The revised reader preserves native directory paths and checks textual fields. The same malformed ID now exits 1 with readable usage. All five [CLI tests](../../tests/life_cli.rs) passed. With two workers a fresh small run under a non-UTF-8 directory reproduced all 16 TSVs byte for byte. These checks cover the development set only.
