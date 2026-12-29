# 0044 · 2026-12-29 · Decisions across a fresh blank

## Plan before implementation

Following the [experience plan](../docs/EXPERIENCE_PLAN.md#1--optimize-a-future-with-a-price-on-each-interaction), first run an independent recursion over raw commands on small grids against the absent API. Compare prices, immediate scores, branch choices, raw counts and reachable supports. Include the [weighted one-slot reversal and equal-sized partitions](../docs/reviews/10_search.md).

Share the existing terminal transition calculation. On the first piece retain the best immediate command for each partition of body IDs, including sensing after an unfinished opening. Build this collection once, independent of the observer's lifetime. Price each retained choice against integer future sums and return an ordinary current-piece plan. Check the original one-piece search with zero future prices.

## Red

With the six [new tests](../tests/cross.rs) written and the native search unchanged, `cargo test --release --test cross` failed to compile with seven E0599 errors for missing `Catalogue::frontier`.

## Green

The [terminal enumerator](../src/search/terminal.rs) now serves both searches. The one-piece solver retains its shortcut for a final probe when no member conforms. The [owned frontier](../src/search/cross.rs) considers such probes too. It records each partition in order of the first occurrence of each group among the bodies. Two actions with different readings can give the same partition. Retain the better immediate outcome, then restore canonical command order after any replacements. Selecting against another future reuses this collection without regenerating the stock.

The oracle uses the physical environment and scoring law, applies every raw command to separate surfaces, rejects excess and recurses on actual readings. It shares neither the catalogue's reductions nor the terminal evaluator. Ten asymmetric setups at two horizons with three price tables gave 60 matching complete decisions, including raw second request counts, signed prices and reachable masks. The zero-price cases also matched ordinary one-piece search.

On the one-slot reversal, one tight and one loose future gave the witness and 16 declarations over the weighted cases. Adding a second loose future gave the part stroke and 26. On 901 after the depth-3 opening reads 2, the chosen last request switched from ring probe for 912 to witness cut for 1102. The two partitions have the same sizes and different members.

The original six tests passed in release. Two further checks cover a mixed passing group and a tie in which the winning local cut replaced stop before comparison with the probe. The checks include maximum positive u32 scale and rejection of zero. All 16 tests passed under `cargo test --test cross --test search`. The release run with `--test rank_scene` added passed all 22. `cargo clippy --lib --test cross --test search -- -D warnings` passed. These checks cover the solver and selected examples before the full experiment.
