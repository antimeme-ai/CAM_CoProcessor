# Intervention review · Can the reference justify a finish?

The recursion in [§2](../INTERVENTIONS.md) is sound under exact readings, fixed body and a common action inside each reading group. Lexicographic order survives adding a common tuple. Choosing each group's maximum independently therefore maximizes the sum. I checked the design against the [transition law](../../src/geometry.rs), [observer](../../src/tool.rs) and [existing policy](../../src/policy.rs). The checks below are analytic predictions made before running any scorer.

## How many trials have no achievable declaration?

The original three histories weight a large set of automatic ties. The revised design keeps the unconditional result and separates these cases. Here is an independent oracle for the generator and exhaustive search. Count **all n trials in a state with zero optimal declarations**. A state allowing even one declaration contributes zero to this table, regardless of how many other bodies fail.

| Fold | History 0 | 1 | 2 | Primary total | 3 | 4 | Extra total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Fit | 4,608 | 4,992 | 4,976 | 14,576 / 21,600 | 2,172 | 2,136 | 4,308 / 14,400 |
| Test | 4,032 | 4,296 | 4,288 | 12,616 / 17,280 | 1,836 | 1,808 | 3,644 / 11,520 |

This follows from the geometry. A positive cut cannot bridge patches across protected sites. Every two-patch success needs one productive cut on each fresh patch. For histories 0–2 each response (gain, loss) still has both radii. A productive fresh cut reads the same depth in both. The footprint minimum starts at zero and the endpoint receives the new depth. There is no spare observation to separate the radii.

- Common wide-safe motion on A is confined to row 4, centers 12 through 12 + s. Only families 1, 3 and 7 have all their required sites inside the corresponding narrow sweep. On ordinary B only the center dwell is common and it misses the right tip when narrow. Tight B cannot be worked at all with radius unresolved. Thus with B present only families 1, 3 and 7 combined with either B center case can yield a declaration. Tight B also gives zero physical completions.
- With A alone, the other six families can declare a wide success by finishing with one sweep and probing the ring. Alternatively, buy the radius first if calibration left a ring. Either way a required depth T must be attainable from zero in one cut. To see the necessity for T above the first-cut limit, the wide body must revisit a site unreachable to the narrow common sweep. Its second footprint must lie entirely inside the first to have positive minimum. This nests their center intervals and hence the narrow footprints too. Both endpoints still agree, and the narrow member is incomplete. In families 1, 3 and 7 both radii can instead use two passes on the same dwell.
- After the extra ring measurement, the wide tool can cover any A in one sweep. Tight B is impossible for it. The narrow tool can cover every B, and every A except families 5 and 9, in one sweep per patch. The sweep from 11 to 13 + s covers both A tips for the narrow tool. In families 5 and 9 the upper pole requires center (12,3). The left tip of family 5 requires (11,4), and the right tip of family 9 requires (13+s,4). One axial segment cannot contain both needed centers. With A alone use two perpendicular sweeps through C from offsets −1 to 1 for family 5, or the two named dwells for family 9. Each isolated extreme must still reach T in one visit.

These arguments divide combinations into three columns. Each row crosses every family and B case in the fold. Extra histories also cross the two radii separately.

| Fold and histories | Impossible by geometry or information | Need T in one visit | Can use two visits to T |
| --- | ---: | ---: | ---: |
| Fit 0–2 | 16 | 7 | 2 |
| Test 0–2 | 14 | 5 | 1 |
| Fit 3–4 | 9 | 32 | 9 |
| Test 3–4 | 8 | 25 | 7 |

For each row, sum the following zero-declaration trial counts per combination.

| Case | 0 | 1 | 2 | 3 | 4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Impossible | 288 | 288 | 288 | 144 | 144 |
| One visit | 0 | 48 | 48 | 24 | 24 |
| Two visits | 0 | 24 | 16 | 12 | 8 |

Each combination has 36 settings of T, e and s. A strong response can reach any T. History 0 always includes the full response, and requesting T separates it. A weak response reaches at most 10 from zero, excluding 12, 14 and 15 with one visit. With two visits it reaches 14 at loss zero and 13 at loss one. For T = 12 use requests 16 then 14. For T = 14 use 16 twice. Where both losses survive, one successful response suffices to leave the zero-declaration set. For T through 10 choose the smallest request reaching T with the strongest surviving response. It respects both upper limits and either separates that response or brings the other to T too. These counts give no constraint on the relative performance of rankers.

## Small tests that should fail under the wrong search

1. **Last measurement and aliases.** Family 2, T = 3, s = e = 0, B absent, history 1 reading 5. Force a depth-3 dwell at (12,4). Both bodies read 3. Only the wide one reaches the right tip. Stopping now scores (0,1,−3,0,−141). Probes at (4,2) and (12,2) split the same bodies but read 5 and 3 respectively when wide. Store one representative and identify its branch by the member set. A probe declares one success even with no improvement in W. Including the opening, the best forced tuple is (1,1,−3,−4,−141). Probing first permits depth-3 dwells at 13 when narrow and 12 when wide, giving (2,2,0,−4,−138). The witness contributes 5 × (5 + 13) = 90 optional units once. Dropping the finished wide member would falsely permit the narrow dwell at 13 for both.
2. **Depth, cost and early finish.** On the [5 × 5 cross](../../papers/frumentarii/12_contingent.md) at T = 7, openings 5 and 6 give (8,8,0,−16,−224). Opening 7 gives (6,6,−10,−14,−216). Stop on reading 7, request 8 after 6 and 9 after 4. The greedy depth reduction in the existing policy cannot stand in for the catalogue. At the same horizon, opening 4 and reading 2 retains the same four weak bodies as opening 7 and reading 4. Request 10 is safe in the former and overcuts in the latter.
3. **Horizon.** Family 7, T = 12, s = e = 0, B absent. After calibration 5 reads 3 and (4,2) reads zero, the narrow zero-loss weak body is known. In history 1 this leaves one decision and a ceiling of 10. History 3 starts with identical stocks and two decisions, enough to finish. Include goal, remaining interactions and ordered body–surface pairs in every value key. Replaying a calibration through the ticket protocol preserves differing stocks. Constructing a fresh `Tool` from one stock and a mask broadcasts that stock to every body.
4. **Reduction and counting.** The 25 × 9 grid has 685 segments, 10,960 nominal cuts and 225 probes before admission. Compare the reduced value with raw enumeration on small grids, including the winning representative and actual branch readings. An unchanged, uninformative action can be skipped because the next decision could be taken immediately. This proof applies to exhaustive choice. At limited k a wasted action could buy access to an unrestricted second search. Define every shortlist on the same already-reduced catalogue and report its size.

Keep signed integer tuples through maximization. Each branch contributes its count once. For the primary fraction sum declarations over observer states and divide by 24 per goal. Multiplying the counts by n again would overweight broad groups. For uniform sampling sort m representatives best first by the full tuple and tie order. With 1 ≤ k ≤ m, representative i is the best sampled with probability C(m−i,k−1) / C(m,k), counting from one. Compare this winner with free stop. If stop already ties the best declaration count, coverage is one even for an empty catalogue. Verify the formula by small subset enumeration.

## Is there room to beat progress and information?

I predict **3,412 possible declarations in 17,280 primary test trials**, all recoverable by the revised progress and information shortlist at k = 2. This is a falsifiable prediction about the first coordinate alone. Check it before training. If it holds, the strict promotion gate cannot pass. A competing method can still lose fewer pieces than another learner or spend less computation. The explicit rule used knowledge of the geometry.

| Test cases, summed over T, e, s and all bodies | 0 | 1 | 2 |
| --- | ---: | ---: | ---: |
| Family 6, A only | 54 | 240 | 228 |
| Family 8, A only | 54 | 240 | 228 |
| Family 9, A only | 54 | 120 | 114 |
| Family 7, A only | 260 | 264 | 264 |
| Family 7, B center at T | 108 | 240 | 228 |
| Family 7, B center at 1 | 236 | 240 | 240 |
| All other test cases | 0 | 0 | 0 |
| **Total** | **766** | **1,344** | **1,302** |

- **Families 6, 8 and 9.** On a blank the maximum-progress sweep permits 1 + e wide successes followed by a ring probe. No blank probe reveals radius. Two productive strokes on A have equal minima across the radii on the second stroke, either the prior depth for nested intervals or zero otherwise. To reveal radius by its endpoint while finishing a wide-only site, the second stroke would need an existing endpoint difference surviving the new depth. If the first stroke stayed below T and the second reaches T, that difference disappears. Only the strong responses can reach T on the opening. After calibration, probing first permits both widths to finish in families 6 and 8, only the wide one in family 9, subject to the depth limit. History 2 retains both weak losses together. At T of 3, 5 or 7 with e = 0 only the zero-loss weak body can finish in a shared single visit. A witness cut cannot also separate both radius and loss. A centered cut preserves radius ambiguity and an off-center cut touching protected material must leave the witness unchanged.
- **Family 7, A alone.** On a blank both widths can reach T in two visits for all responses through T = 12. At T = 14 only the strong responses finish unless e = 1 permits opening 15, after which the zero-loss weak response can also finish. At 15 only the strong responses finish. The maximum-progress opening T + e followed by optimal feedback reaches these counts except at T = 7 with e = 0. The separating alternative at 6 resolves that case. Calibrated states allow the strongest safe first cut for their group, reaching the two-visit limits above.
- **Family 7 with B.** At B target T the common maximum-progress cut must reach T on its first patch. Repeating the same depth on the other patch attains the upper bound. With B target 1, use B for information. On a blank, depth 5 separates all four responses and meets the unit requirement when permitted. For T = 3 and e = 1, depth 3 groups readings of 2 but a final request of 5 works for both responses in that group. With e = 0, depth 3 still leaves six successes. The shared reading of 2 prevents finishing both responses on A, and smaller B requests leave at least one response below 1. After calibration a separating weak-body cut at B can use depth 3. In each case the second shortlist slot favors finishing B for the most bodies and then splitting the responses.
