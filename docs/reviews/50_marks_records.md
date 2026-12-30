# 50 · Binding forecasts to paid trials

**Accepted after two corrections.** I reviewed [phase 6](../MARKS_PLAN.md#6--forecast-before-scoring), [the records](../../journal/0107_marks_scoring.md) and [the contact checker](../../scripts/marks/physical_check.py) using the five hand drawings, synthetic inputs and original Advance A. Both [records](../../tests/test_marks_records.py) and [physical](../../tests/test_marks_physical_check.py) suites passed, 12 tests in all.

## Two substitutions that passed the initial checks

- **Changed deployment.** A synthetic Direct 611 had zero weights and a unit output bias for price 1. Its answers chose 1 throughout. A second valid frozen deployment moved just that bias to price 2. The old loader still attributed those price-1 answers to it. The revised [publisher](../../scripts/marks/forecast.py) binds numerical roles, configuration, failures, fallback and model bytes in a common digest. [Release validation](../../scripts/marks/records.py) rejected the substitution. Independent regeneration remains the test that those parameters actually produced the answers.
- **Changed physical history.** For drawing 9001, support 1, body 1 and commands 1469 and 3241, changing the second reading from 5 to 16 preserved every group and total. No ceiling exceeded 7. Separately, changing optional removal from 28 to 29 in the track and its total increased B optional removal by 563 at price 0 with identical declarations. Membership checks accepted both. The new `inspect` rejected both. The scoring caller must invoke it on A and B with their original bands before counting.

## Independent checks

- I specified the seven segments directly on two synthetic drawings with nonuniform ceilings, one staggered and one on row four. A scalar stock update, all-site band test and dictionary of survivors by reading matched all 21 columns for cuts and for all actions. On the staggered drawing, 2,181 permitted opening members included 184 certain finishes. Of 105,936 admitted member and action pairs, 97,199 survived mandatory stopping.
- With all ceilings 5, require 4 at site 104 and 2 at 106. In support 17 both bodies report 5 after dwelling at 104 with request 5. Only the wider member finishes. Replay allowed probe 107. Moving the second requirement to 105 let both finish and replay rejected the same extra probe.
- I independently enumerated the 685 segments and replayed all 245 hand B trials on fresh stock. Both readings, permissions, remaining and optional material, survivors and declarations agreed. A literal lookup by drawing, earned support and persistent body matched all 14 totals across 161,280 joins. The distinction between joint declarations and individual passes matters. In 8,607 joins A declared and B passed inspection without declaring.
