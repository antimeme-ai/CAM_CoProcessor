# 85 · Which smoothing strength earns the most?

[Development selection](../../scripts/campaign/development.py) · [Results](../results/campaign/strength.tsv) · [Tests](../../tests/test_campaign_development.py)

**128 wins on development.** Equal averaging over two families, twelve tasks each and three logs per task gives these expected nets at 6.5 per point.

| Equivalent campaigns | Balanced | Independent | Combined |
| --- | ---: | ---: | ---: |
| 2 | 69.679580082 | 69.821561660 | 69.750570871 |
| 16 | 69.688006145 | 69.822607543 | 69.755306844 |
| 128 | 69.715334316 | 69.841765798 | 69.778550057 |

I used the first 512 campaigns of each full paid log on split 0. For every high piece I selected each subset of **other** highs as history, keeping assignments on distinct pieces even when receipts matched. For lengths zero through three the totals were 117,843, 282,560, 225,891 and 60,200. They come from 36,864 campaigns on 24 tasks.

I enumerated the 7⁴ ordered prior cases with rational weights, integrating each type's Dirichlet row once per campaign, then counted the same assignments. Rational recursion with the published tie tolerance reproduced all 61,560 policy bytes. To score, I held each supplied table fixed while branching over purchases, used the committed final decision, then averaged over west counts and the eight tables. The return denominator divides 2 × 8 × 500⁴ = 10¹². All 216 values agree exactly with the printed decimals.

Within tasks the 216 policies reduce to 185 distinct byte sequences. Evaluation restored each occurrence. Averaging the three logs first, 128 beat 16 on all twelve balanced tasks and nine independent tasks, losing on three. These are selection results.

**Boundary corrected.** Previously the shape guard ran after validating the entire receipt bank. The revised reader checks the requested split in the mapped header before validating any receipt. All four tests passed, using existing development laws in place of the test generator. No comparison data entered this review.
