# 99 · Reconstructing the campaign ledger

[Tables](../../scripts/campaign/tables.py) · [Comparisons](../../scripts/campaign/compare.py) · [Report](../../scripts/campaign/report.py) · [Method key](../results/campaign/methods.tsv)

**Resolved missing point counts.** The first task export preserved exact net. It lacked the task point counts needed to reproduce the signs and intervals for adaptation to a new fee. The revised `tasks.tsv.gz` includes `points_num` and `points_den`. Both agree with physical billing on all 26,400 development rows. All eight table and report tests passed.

**A reader's check.** Match family, budget, deployment law, method and task across fees 13 and 14. Let D be `cash` at 14 minus `cash` at 13. Since `den` is twice `points_den`, add the old `points_num` to D for adaptation at 7 or the new one for adaptation at 6.5. Divide either by `den`. On balanced development task 3, 512 campaigns per log, shared slots and method 3010, the first calculation gives (−26,690,938,186,112 + 26,637,264,713,600) / 9,000,000,000,000 = **−.005963719168**. This pools all three logs and all three optimizer starts.

Against productive work on that task, the initial difference was −11,885/6. At 6.5 the future premium was .07000504 per campaign and recovery took 28,296 campaigns. At 7 the premium turned negative. The initial bill stayed the same. For an alternate reference subtract both its initial and subsequent amounts before computing recovery.

**Independent checks.** I joined the numerical records by method and start, summed the integer bills, and checked all task signs, recovery times, erosion, pooled shares and variation. I reconstructed 24,164 signed contrasts, drawing 10,000 explicit lists of 12 tasks per family and summing directly in signed 128-bit integers. All 48,328 percentile endpoints matched to the last printed digit. The counts and masses on 1,312 changed-policy rows and 1,100 price rows agreed. All 2,016 trigger rows agreed, including missing orientations and unpurchased singletons. Triple zero is an aggregate.

The sign in `net.tsv` is primary minus method for `vs_method` and ceiling minus method for regret. In `changes.tsv` it is variant minus reference. A positive loss change means more loss. All 1,344 task records for matched SVD and categorical variants duplicated their respective original entries apart from method ID. Count them once as evidence. These checks used development only.
