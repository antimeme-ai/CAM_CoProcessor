# 0030 · 2026-12-29 · Reading the intervention experiments

I built the [stream reader](../scripts/interventions/streams.py) from [the exchange plan](../docs/INTERVENTION_PLAN.md) and the [Rust writer](../src/bin/cam-rank/main.rs). The file header fixes mode, fold and observer count. The reader checks the expected goal, history and live mask before joining variable-length records. Masks follow the order of the actual dwell and ring observations. For example, the four masks for history 1 are 136, 68, 34 and 17.

The reader returns the public arrays alone for offers. Teaching adds declaration labels and the successor summaries indexed by branch offsets. Auditing adds per-state stop and challenger counts and the complete outcomes indexed by the same opening offsets. Play and full retain all 25 words of each replay. Malformed files raise `ValueError`. File access errors propagate as `OSError`.

## Independent checks

The [direct tests](../tests/test_intervention_streams.py) first failed to import the missing module. The first nine passed after implementing the reader. Additional failing cases exposed impossible posterior counts despite conserved totals, too few admitted actions to include the listed cuts, a claim of immediate completion without a physical pass, and a winning action tied with stopping on work while paying extra interactions. The reader also accepted empty lists in modes 2 through 5. All roots in this particular generator admit a shallow dwell on untouched patch A, so the stream reader rejects empty catalogues in all five modes. This restriction is specific to these files.

[Independent review](../docs/reviews/06_streams.md) found five more corruptions that passed the initial checks. I reproduced each on a temporary copy of a small Rust stream. Three new tests failed in seven cases before correction. Each original mutation now fails at the relevant check.

| Mode and byte offset | Corruption | Bound |
| --- | --- | --- |
| Teach 5232 | Two guaranteed declarations became zero on opening 4058 | Every reading group with zero remaining work declares immediately. |
| Teach 167304 | Opening 577 gained a declaration with two unfinished components in every body | A single legal cut has connected support and can finish at most one remaining component per body. This bounds labels and audited passes. |
| Audit 3008 | An already complete group paid for another probe | Every group searched must include an unfinished body. |
| Offer 208 | A single unfinished site gained spatial extent | Unfinished spans can only shrink. Zero gain preserves the span. |
| Teach 1180 | Positive work remained on zero unfinished sites | Each unfinished site contributes between one and sixteen units. |

The reader checks recorded counts and necessary relationships. A shared first reading requires one second choice, and a shared terminal observation history requires one declaration decision. Body identities absent from the live mask have zero words. These checks cannot establish whether a particular cut was legal or optimal. The [Rust replay](../src/bin/cam-rank/replay.rs) checks the actual surfaces, observations and declarations. The experiment driver must match public rows and compare the selected records with the audit.

## Development run

All 16 tests passed with `OPENBLAS_NUM_THREADS=1 python3 -B -m unittest -v tests.test_intervention_streams`. For fitting goals 1–12, teach, offer and audit agreed exactly on the five public arrays across 264 states and 15,283 openings. Teaching contained 17,552 observation groups. Every declaration label matched its audit record.

I supplied `cam-rank play small` with a temporary `CAMNET01` student containing 789 zero binary64 values. Each shortlist selected the two lowest codes. I compared stop and the shortlisted outcomes directly by declaration count, physical passes, remaining work, interaction count, optional removal and code. I repeated the comparison over every representative for `full small`. Both runs matched the winning code, all 16 outcome words and the branch and legal-request totals on all 264 states. These checks used only the small development fold.

The reviewer independently repeated all five mutations and confirmed their rejection. The combined stream, learner and metric suites passed all 44 tests with Python warnings promoted to errors.
