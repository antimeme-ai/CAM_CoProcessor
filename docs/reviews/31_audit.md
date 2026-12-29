# Advance replay and diagnostics · independent checks

**The retained numbers agree.** I checked the [replay](../../scripts/advance/replay.py) and [diagnostic summaries](../../scripts/advance/diagnostics.py) against the [selection rules](../../journal/0080_advance_native_check.md), physical banks and original fitting records. Eight tests passed, including the comparison-file corruption checks.

## Replaying the same decisions

I independently selected the first occurrences of each extreme, strict recovery and miss using actual B leaf counts and the complete opening relations. The [56 selections](../results/advance/replay/cases.tsv) include repetitions. They yield 28 distinct goal pairs, each run on eight bodies. The [448 individual pieces](../results/advance/replay/trials.tsv) matched the bank rows on goal, physical body and earned handoff. I rebuilt each footprint, propagated candidate stocks through the paid readings, and checked finish over the surviving members before surveying the actual stock.

- 882 requests included 122 probes. In 96 of the 224 trials B started with more than one possible body.
- 232 surveys passed. Only 224 pieces earned a declaration. Unfinished work totaled 1,835 and optional removal 33,882, with zero protected loss.
- The [native counters](../results/advance/replay/native.tsv) include 4,359 comparison and challenge inputs across five inference batches plus nine development inputs. The 678 A jobs each used seven active prices, yielding 4,746 plans. The native timings come from a repeat. Within each run, native wall time overlaps the Python wait.

## What the diagnostics measure

I rebuilt the four profile classes from earlier, fitting and tuning menus, checked every method's declaration array against its selected A rows and B leaves, and independently summed all 1,936 profile rows, 249 message rows and 864 parent comparisons. The 112 price-error rows agreed with sums grouped by exact rational denominator. Projected error measures the price row selected by the code. A good decision need not recover each numerical price. In the message table the common and separate ceilings use the fitted eight-slot dictionary even for methods 7, 9 and 10, which use their own rows.

The 245 spectrum rows and 90 penalty rows agree with the selected runs. For all 85 mixed-question rows I reconstructed variation over possible readings from the saved weights and 4,596 fitting draws per model. For each draw I summed squared distances between unordered reading pairs, weighted by the product of their probabilities, then averaged over dimensions and draws. Joint's five-seed mean was 0.000294 for the four predicted coordinates and 0.038878 for the target. With the reading withheld, prediction variation was zero. This measures a training-only predictor under hypothetical readings. The deployed student receives only B limits. The [decision comparison](30_learning.md) tests whether that training helped.

## Corrections verified

In the matched ordinary population, deleting the strict arrays originally cut 13 selections to five. Substituting lowered-witness blind and hybrid results added a spurious win at 3925 → 4113. Diagnostics accepted a missing Direct fit and an exchange of the complete 111 and 311 files, mislabeling 14 messages each. The revised checks rejected all four cases. The unmodified selections still match on all five populations and all six diagnostic tables reproduced byte for byte.
