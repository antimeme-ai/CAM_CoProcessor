# 0028 · 2026-12-29 · Which proposed action wins?

I implemented the [per-state comparison](../scripts/interventions/metrics.py) in [plan §§5 and 7](../docs/INTERVENTION_PLAN.md#5--spend-the-search-budget). The eight explicit rankings use public integer statistics and the supplied Dual and certificate codes. Learned choices use scores rounded to even after scaling by 100,000,000. Code zero pads unused slots, and an empty learned row falls back to progress. A separate integer ordering compares exact continuation outcomes with free stop.

Physical totals belong to the winning tree. Search counts include every examined opening. The uniform comparison uses integer subset multiplicities for the winner and an inclusion probability of k/m for search effort. The [manual example](../docs/reviews/05_metrics.md) gives 11/3 expected declarations and 1,150 legal second requests examined at width two.

## Checks

I ran `OPENBLAS_NUM_THREADS=1 python3 -m unittest -v tests.test_intervention_metrics` before implementation. It failed on the missing metrics module. The first implementation passed 12 of 13 [tests](../tests/test_intervention_metrics.py). In the large combination test I had copied references to one list, so editing one candidate made all 1,000 optimal. Giving each row its own list restored the expected 4/1,000 coverage. The tests enumerate every subset at widths 1, 2 and 4 for synthetic pools of one through ten choices.

A new test rejected neither sign of a scaled score of magnitude 2⁵³ on the original reader. I restricted rounded keys to magnitude at most 2⁵³−1 for Rust interoperability. The revised module passed all 14 tests. Separately, scalar ordering and direct sums using random seed 139 agreed on all 59,904 winning codes and outcome vectors across 1,536 synthetic states.

Two synthetic timing passes over 16,000 states with 19–146 proposals and 35 precomputed learned rankings took 0.61–0.66 ms per state to assess on the development host. Constructing 35 shortlists from supplied scores separately took around 2.2 ms per state over 1,600 states. These timings exclude fitting, inference, simulator work and data transfer. I used no held records.
