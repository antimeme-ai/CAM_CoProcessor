# Plan review · Exact search, replay and priorities

[Plan §7](../INTERVENTION_PLAN.md#7--exact-file-and-replay-contracts-after-review) resolves the two material gaps I found. Keep the integer priorities and body-indexed records. Aggregate outcomes alone can hide a different measurement. The checks below are hand calculations on fitting goals. Check the [held predictions](04_search.md) against computed outcomes only after scoring is frozen.

## 1 · Floating point can reverse a priority

Family 1, T = 10, e = s = 0, B tip, history 0. In body order, the depth-5 A center dwell gains (5,4,3,2,5,4,3,2). The depth-9 B center dwell gains (0,0,0,0,9,8,6,5). Each sums to 28. A wins by minimum gain 2 versus 0. Dividing each gain by W = 20 before summing left to right and averaging in binary64 gives 0.175 versus 0.17500000000000002. Require the exact A-before-B ordering even when the displayed means disagree. At these roots the equal initial W also allows computing the mean from one integer total.

## 2 · Exact record for a mixed final branch

Goal 181 is family 2 with T = 3, e = s = 0 and B absent. History 1 with reading 5 gives mask 17. Force code 2003, the depth-3 dwell at (12,4).

- The root x is (1/4, 1/2, 0, 0, 1/2, 1/32, 3/512, 3/16, 0, 0, 1, 26/225). The opening u is (0, 3/16, 0, 1/2, 0, 1/2, 0, 0, 1). The single first reading is 3. In the successor x halve the component, unfinished count, W, maximum and tight-site fields. Empty members contribute zeros.
- Both bodies must take the same second action. There are 235 admitted raw seconds including the 225 probes, seven witness dwells and three A dwells. The preferred final probe has code 55 at (4,2) and reads 0 or 5. The first eight outcome integers are (1,1,3,4,141,2,1,235). The body words at indices 0 and 4 are 526052 and 19924708. All others are zero.
- Substituting probe 63 at (12,2) reads 0 or 3. It preserves all eight aggregate fields. An exact record comparison must detect the substitution. Also reject different second codes for bodies sharing the first reading, a missing active word, a nonzero absent word and any reserved high bit. In replay rebuild membership from equal observed prefixes and compare the entire mask and per-body surfaces before declaring. A compatibility check on just the actual body could discard its wide counterpart.

## 3 · Assembly and cost boundaries

- In every goal the masks in reading order must be (255), (136,68,34,17), (204,34,17), (8,128,4,64,2,32,1,16) and (12,192,2,32,1,16) for histories 0–4 respectively. Each history covers the eight bodies exactly once. Check disjointness on complete **paired** lower and upper grids. Upper maps alone repeat across families.
- Charge a depth-5 witness dwell, accept interval [5,6], then take an exact ring reading 0. With budget four this leaves the same singleton and remaining time as an exact history 3. The non-point history must still reject catalogue creation.
- On an unfinished singleton with gain 2 and loss 1, requests 1 and 2 leave stock unchanged for all 685 segments. A full terminal scan must count at least 1,595 admitted requests including probes. Root reduction can omit them. Check counters separately for completed branches, which scan zero, and retain 64-bit totals across the audit.
