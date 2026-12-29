# Code review · Exact search and opening labels

I found **no material discrepancy** in the [catalogue](../../src/search/mod.rs), [summary](../../src/search/summary.rs), [terminal scan](../../src/search/terminal.rs), [exact-history guard](../../src/tool.rs) or [depth bound](../../src/policy.rs#L31-L49). The six original search tests and 15 evidence and policy tests passed. This review covers the solver before the separate certificate comparison. I used synthetic and fitting cases only.

## A regression worth keeping

The [raw grid test](../../tests/search.rs#L318-L349) checks the winning tuple and opening. A training label for another opening could still be wrong. One small case distinguishes equal changes with different partitions from genuine aliases.

On a 7 × 5 grid start at z = U = 6 and L = 0 everywhere except blank sites 15 and 16, where L = U = 2 and 6 respectively. Use prior mask 17 and three interactions. Dwell at site 18, segment 5, depth 6. Both bodies read 6. Now force one of these depth-2 openings. I verified the following values against raw enumeration.

| Code | Center sites on row 2 | First reading and response | Tuple | Admitted seconds |
| --- | --- | --- | --- | ---: |
| 42 | 16 | 2 permits a depth-6 dwell at 17, 6 stops | (2, 2, 0, −3, −396) | 59 |
| 43 | 16 through 17 | 6 requires probing 16 to declare the wide success | (1, 1, −4, −4, −396) | 51 |
| 44 | 16 through 18 | Alias of 43 | Same as 43 | 51 |

All three openings produce identical surfaces for each labeled body. The narrow body leaves site 16 at 2, the wide one at 6. With unresolved radius a depth-6 dwell at 17 could damage site 15. With one decision left instead of two, the three forced declaration counts are 1, 0 and 0. Keep distinct indices for 42 and 43 and the same index for 43 and 44.

## Independent comparison

I ran a temporary in-memory oracle. It enumerated centers directly, formed the union of lattice diamonds at radii one and two, counted attained integer depth increments, and tested each upper bound. It grouped complete successor grids by the equality matrix of the endpoint readings. For every representative it tried every raw second request and stop, counting final declarations by reading group. It reconstructed components by joining orthogonally adjacent permitted cells. It used the library's body descriptors and starting observer interface.

- 1,536 synthetic starts and their admitted calibration branches yielded 3,121 observer states. In 1,152 states the stocks differed and 274 mixed complete and incomplete pieces.
- All 441,621 raw openings at unfinished states agreed on admission and index, including 26,225 aliases that changed stock and 9,682 unchanged informative aliases. All 184,236 representative labels, continuation choices, integer ranks, interaction and probe counts, and 319,355 branch readings and masks agreed exactly. I compared state and action coordinates to within 10⁻¹².
- The oracle counted 60,581,522 admitted second requests. Report this measure as **legal requests**, since the solver counts whole ranges without evaluating each effect separately. For example, [terminal lines 53–60 and 90–93](../../src/search/terminal.rs#L53-L93) count every probe when no piece is complete and charge depth ranges known to leave stock unchanged.
- On fitting goal 103 from blank, codes 3373 and 6168 both removed 0.175 of the initial work. Their exact rank fields were (28,2,24,0) and (28,0,24,0). On fitting goal 588, history 3 with readings (5,0), codes 4051 and 4118 differed only in the last action coordinate. The latter allowed one declaration and the former zero.

### Reconstructing the synthetic starts

For seed i from 0 to 1,535, cycle dimensions (5,5), (5,6), (6,5), (6,6), (7,5), (5,7), (6,7), (7,6). Start r at i + 1. Each draw D(n) updates r to (1664525r + 1013904223) modulo 2³² and returns ⌊r/256⌋ modulo n. In blocks of eight seeds cycle the following (U,z) rules. Draw row-major, upper first.

1. (16, 0)
2. (16, D(4))
3. (D(17), D(U + 1))
4. (6 + D(5), D(U + 1))
5. (16, 12 + D(5))
6. (1 + D(16), D(U + 1))

In rule 1 require 3 at site 2 only. Else after each site's z, set L to D(U + 1) if D(5) gives zero, and zero otherwise. For i modulo 3 equal to 0, 1 or 2 use mask 255, cycle (17,34,68,136,204,85) by ⌊i/3⌋, or draw 1 + D(255) respectively. Use one decision when i is divisible by seven and two otherwise. On each unfinished start also try a fresh depth-4 dwell under rule 1 or depth 1 + D(16) otherwise at (2,2). For each admitted reading compare its updated state with two decisions left.
