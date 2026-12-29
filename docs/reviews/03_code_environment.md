# Code review 03 · Corpus selection and the finite environment

Reviewed [corpus restoration](../../scripts/corpus.py), [its tests](../../tests/test_corpus.py), [the environment](../../src/geometry.rs) and [the geometry tests](../../tests/geometry.rs) against [plan §§1 and 3](../IMPLEMENTATION.md). Seven restoration tests and six geometry tests passed. I found one selector issue and two gaps in the geometry checks.

## 1. A partial selector requests the entire corpus

The plan requires explicit selection for downloads and extraction. Python's default argument parser accepts `--a` as `--all`. I replaced the two actions with local call counters and exercised the CLI. At review time `fetch --a` scheduled all 461 records, over 51 GB, and `extract --a` scheduled all 87 repositories. Both returned success. The check transferred and extracted nothing.

Set `allow_abbrev=False`. Test with a tiny in-memory ledger and a call counter. Missing and abbreviated selectors should fail before any action. Full `--all` should include every row for fetch and only repository rows for extraction.

## 2. Reachability needs a test where only the response cap matters

The implemented criterion correctly checks both geometry and maximum newly achievable depth. The current all-16 test requires unreachable corners as well as an unreachable depth. The search comparison uses upper bounds of at most three. I compiled an in-memory copy with the depth-cap check removed. **All six geometry tests still passed.**

On a 5 × 5 task set every upper bound to 16. Require 15 at the center only. With gain 2 and loss 1 the response cap is 14. Check failure from a blank, success when only the center already has depth 15, and success from a blank with loss 0. This isolates both the threshold and its exemption for satisfied sites.

## 3. Segment order participates in decisions

Reversing the generated segment vector in a separate in-memory copy also left all six tests green. The catalogue test currently compares sets. Compare the sequence of endpoint pairs with the sorted expected sequence before testing the individual footprints. This catches a change to the prescribed order for ties and first witnesses.

I found no disagreement in the forward law, endpoint observation, local loss accounting or fixed-body feasibility logic. The variant checks used only the project's own Rust sources and left the implementation unchanged.
