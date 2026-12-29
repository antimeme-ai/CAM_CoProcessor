# Read a pair of trials

Use the [design](EXPERIENCE.md) for what the comparisons mean and the [implementation plan](EXPERIENCE_PLAN.md) for how the search works. The [runner](../src/bin/cam-life/) has no dependencies outside Rust 1.88+ and this repository.

```sh
cargo build --release --bin cam-life
target/release/cam-life demo
target/release/cam-life trace 901 912 2
target/release/cam-life trace 901 1102 2
target/release/cam-life swap 1082 0 1 5
```

Each demo row sums over the same eight possible bodies. The two traces select only body 2 for display. In both, a first request at 3 returns 2, leaving support 102. When the second part is 912, the tool checks the extent of the mark by probing (12,2). That answer distinguishes the radii. When the second part is 1102, it makes another mark at a different depth on a separate witness. That answer distinguishes the responses. In each case the new job starts with nothing removed.

`swap` takes the current goal, its paid history, the previous body and the current body. The previous goal is 1. Under a stationary contract on the example shown, both answers still agree with an estimate that has become wrong. A survey finds loss. The other three contracts show exactly which assertion would have had to expire to avoid the damage. These numbers belong to an abstract simulator.

## Reproduce

Use an unused directory for each run. A failing command can leave partial files there. The small set exercises each family, ten comparison goals and both sides of the reversal. The full run includes 900 fitting goals and 720 comparison goals.

```sh
cargo test --release
CAM_THREADS=6 target/release/cam-life small outputs/experience/small
CAM_LIFE_RESULTS=outputs/experience/small python3 -m unittest tests.test_experience
CAM_THREADS=16 target/release/cam-life study outputs/experience/full
CAM_LIFE_RESULTS=outputs/experience/full python3 -m unittest tests.test_experience
```

The Rust study requires no Python. The last check uses Python's standard library. The [external checks](../tests/test_experience.py) include numerical predictions from the design, single-piece trials and reviews. One check applies only to the full run. Wall times are on standard error. Each worker solves one goal at a time. Output order is independent of worker count.

## Rebuild the offline replay

Open [pairs.html](results/experience/pairs.html) locally to explore the existing result. There are no downloads or computations on a server. Recent browsers with the Decompression Streams API can open it offline. Try `#901.912.2.8.1.0` at the end of the local address. The six fields select A, B, body, policy, stage (0–6) and surface view (0 for Tool, 1 for Actual). See the [policy IDs](#two-goals-with-two-actions-each). The timeline previews the evaluator's trajectory, including cases with an early stop.

The exporter needs NumPy, Python and the release build of `cam-life`. It checks the full run against the original input hashes and replays all traces, including the possibilities reintroduced by forgetting. Use an unused output path. For byte comparison use the same Python and zlib versions. The optional browser check uses Playwright for Python with Chromium at `/usr/bin/chromium`.

```sh
CAM_PAIR_RUN=outputs/experience/full python3 -m unittest tests.test_pairs
python3 -m scripts.pairs outputs/experience/full outputs/two-pieces.html
cmp outputs/two-pieces.html docs/results/experience/pairs.html
python3 tests/browser_pairs.py outputs/two-pieces.html
```

See [the viewer design](PAIR_VIEW.md) and [the packing plan](PAIR_VIEW_PLAN.md) for what is stored.

## File conventions

All files are numeric tab-separated tables. Folds 1 and 2 mean fitting and comparison. Histories 0, 1 and 2 mean blank, depth 5 and depth 7. Body numbers are 1 through 8. Body k has mask 2^(k−1). A set is the sum of its members' masks. The 25 × 9 grid uses coordinates starting at zero. Code 0 is stop or padding. Codes 1 through 225 probe successive sites in row order. For higher codes subtract 226. The quotient on division by 685 is depth minus one. The remainder indexes the [segment enumeration](../src/geometry.rs).

D counts declarations. P counts conforming surveys. C counts pieces that earned both. W is the required depth remaining, V the protected depth lost and O the optional depth removed, all summed over sites. Each execution incurs one survey. In trial rows `n` is **all** interactions, `cal` is the number of these prescribed by the current history. Columns `code1,y1,mask1` give the first action, reading and surviving support, likewise for each subsequent step. Use `n` to distinguish a real reading of zero from padding. `mask` is the final support. `first_loss` and `conflict` give one-based positions, zero if absent. For a conflict the resulting support is zero.

### One diagnostic and one new piece

| File | Meaning |
| --- | --- |
| `witness.tsv` | Paid diagnosis on goal 1 at each of two depths. One actual row is charged to each new trial. |
| `cells.tsv` | Goal, history, unconditioned current support `base`, conditioned `mask`, opening count, shortlist and aggregate outcomes over that mask. The rule columns evaluate Progress and information at width two. |
| `runs.tsv` | A physical realization of each cell on each member. Local policy 1 is Full, 2 the rule. Here `mask_in` identifies the **conditioned** row used for replay. |
| `queries.tsv` | One row per public reading group. Columns `by_goal`, `by_history` and `by_reading` give the three question IDs. The scores are for the question chosen after this reading. |
| `retention.tsv` | By fold, kind, numeric ID and current history, sum the outcomes over physical trials. |
| `future.tsv` | Sum of the blank Full outcomes for each support over `goals` possible next goals. |

In these **aggregate** tables I excludes the current prescribed interactions and O includes the prescribed material. Add `cal_I` to I for all interactions on the current piece. Subtract `cal_O` from O to recover optional removal after calibration. The previous piece's diagnosis is separate. Its earlier witness is discarded when switching to the new blank. A no-diagnosis control begins the current piece with the same prior as forgetting everything.

In `retention.tsv`, kind 1 uses the three property flags 4 radius, 2 gain and 1 loss. Kind 2 uses one of 127 partitions. Kind 3 is the cheaper depth-3 radius witness. Kinds 4, 5 and 6 choose the question by goal, then with the protocol, then with the public reading. Each timing has its own complete comparison. Kinds 7 and 8 give the question selected on the fitting fold and the best fixed one in that row's fold.

To recover an adaptive trial, find the row of `queries.tsv` matching the goal, protocol and unconditioned reading group. Old mask `w` is the singleton obtained by the earlier witness and ring. For question q use support `base & q` if `w & q` is nonzero, otherwise `base & (255 − q)`. Read `runs.tsv` at this support and the same body. The table replays a conditioned subset to recover the stock. For the late query the unconditioned `base` was known **before** asking, and the conditioned mask only afterwards. The policy cannot consult the old transcript to decide which question to ask.

### Two goals with two actions each

Policy IDs in the paired comparison follow the order in [the design](EXPERIENCE.md#3--earn-memory-through-work).

| ID | Policy | Support on B |
| ---: | --- | --- |
| 1 | Reset | 255 |
| 2 | Radius when known | 15 for a subset of 15, 240 for a subset of 240, otherwise 255 |
| 3 | Carry | Final support on A |
| 4 | Witness | Final support on A |
| 5 | Average future | Final support on A |
| 6 | Best blind | Final support on A |
| 7 | Choose a strategy | Final support on A |
| 8 | Plan both | Final support on A |
| 9 | Known | Correct singleton throughout |

For policy j, find `treej` in `pairs.tsv` at (A, B). Use (A, tree, body) to look up `trees.tsv`. A tree is the eight executed traces, shared when identical. The initial prior on A is 255 except for Known. Derive the support on B above. In `runs.tsv` use B, history 0, that support, local policy 1 and **the same body**. Columns `Aj`, `Bj` and `bothj` in the pair table count accepted pieces A, accepted pieces B and trials accepting both, summed across the eight bodies.

`policies.tsv`, `families.tsv` and `first.tsv` aggregate all pairs, family pairs and first goals. Here I counts all interactions on the specified piece. `different_first` counts trials with a different opening on A from Plan both. `different_second` counts a different next action after an identical opening. Counts of either include stopping. `masks.tsv` counts A's observed masks and the support actually delivered to B. `trades.tsv` crosses a policy with Plan both. Each outcome is a two-bit number, 2 for accepting A, 1 for accepting B, 3 for both and 0 for neither.

### Changed body

`swaps.tsv` gives actual current trials for all old and new bodies. Contracts 1 through 4 require stationarity, the same radius, the same response or nothing to persist. The old diagnosis is always the depth-5 row on the old body in `witness.tsv`. `expiry.tsv` sums these current trials. Its I counts all current interactions. Change flags 1 and 2 mark a different response and a different radius. `valid` marks whether the stated contract covers the transition. `false` and `missed` count declarations without conformance and conformance without declaration. `silent` counts damaged pieces with no contradictory reading. `events.tsv` tabulates the first excess and first conflict together, omitting empty cells.
