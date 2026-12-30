# 90 · Development choices and paid work

[Plan §5](../CAMPAIGN_PLAN.md#5--learn-a-pair-representation) · [Selection](../../scripts/campaign/tune.py) · [Replay](../../scripts/campaign/training.py) · [Issue](../../scripts/campaign/issue.py)

**All 10,368 policy values match exactly.** I priced the delivered choices independently, using only development laws. Hold each slot fixed. For an inspection the immediate half-unit gain is 11 minus 24 times its probability of a low north. Weight by the likelihood of each earlier paid answer, use the actual continuation bit on the last pair and sum over slots and opening counts. Add 66.8 for direct treatment. The common denominator 10¹² allowed exact comparison to every printed net.

Each of 48 settings includes all 216 addresses from two families, twelve tasks per family, three logs per task and three starts per log. The 96 and 384 checkpoints share a trajectory at each rate, giving 5,184 optimizer runs. Exact equal weighting and the published tie rule recover all eight selections.

| Architecture | Updates | Rate | Mean net |
|---|---:|---:|---:|
| JEPA 7 | 96 | .01 | 69.793993 |
| JEPA 2 | 384 | .003 | 69.762852 |
| JEPA 9 | 96 | .01 | 69.793467 |
| Fixed initial code | 96 | .03 | 69.535124 |
| Fixed SVD | 96 | .01 | 69.791846 |
| Categorical | 96 | .01 | 69.797982 |
| Direct | 96 | .003 | 69.771182 |
| Single | 96 | .01 | 69.805416 |

At the JEPA 7 setting the fixed initial code earns 69.518687. Categorical and fixed SVD already use that setting. These are development results.

**Boundaries.** The smoke command previously validated receipts before rejecting the wrong input size. The revised command checks the header first. Eight tests without training passed. I checked the start addresses and common initial weights on the paid logs. In every architecture I separately invalidated the first start's device forecast and second start's CPU weights in each log. At both prices those rows retained direct treatment and all clean third starts kept identical choices. The sweep reports zero failures and zero changed policy bytes. I reviewed those records without rerunning training.

**Timing.** Count setup once per architecture and cumulative fitting time once per rate, using the final checkpoint. Include each CPU reload and planning measurement. The recorded components sum to 101.309 s including 97.236 s fitting. Warm-up, evaluator work and other unmeasured overhead lie outside this sum.
