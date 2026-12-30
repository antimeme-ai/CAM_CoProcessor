# Inspect a piece or finish it?

Run the [four-piece tool](CAMPAIGN.md) locally with Rust 1.88 or later. No outside code, files, equipment or network connection are needed for the native example.

```sh
cargo build --release --bin cam-campaign
target/release/cam-campaign show 13 4 22 12 14 10
target/release/cam-campaign show 13 4 22 14 12 10
```

Both campaigns have four pieces and the same set of hidden profiles. The command gives the simulated **environment** these profiles. The controller has to pay for each reading. Number the pieces 0…3. The trace prints a chargeable event at each interaction. A C mark or T treatment costs 12. The two point checks, west and north, each cost 6.5. The price argument 13 means 13 half units. A certified finish earns 56 once. All quantities are simulated.

In the first run the tool buys west on every piece. Piece 0 shows 3 and the others show 2. The collection rule puts piece 0 aside, then buys north on pieces 1, 2 and 3. Their replies are **2, 3, 1**. The first two prove the marks sufficient. Piece 3 needs treatment. After that treatment the rule returns to 0 and buys the extra measurement. Its 2 saves a stroke. Net is 112.

In the second run it sees **3, 2, 1** instead. This order does not trigger a fourth question. The tool treats piece 0, even though its actual C mark had already been sufficient. Its earned evidence left other possibilities. Net is 106.5. On a piece needing treatment either way, the extra question would lose 6.5. To see it, change 22 to 20 in both commands. The [reason for buying after just one order](../papers/frumentarii/54_four_triggers.md) is to learn a relationship while keeping down the cost.

### What the trace shows

- The operation and response are followed by its purpose, the number of profiles still possible on that piece and whether the tool can now certify it. The column of possible profiles comes from the independently advanced observer. Knowing a simulated distribution does not permit ruling out any physically possible reply.
- The `paid` line lists (west, north) in original piece order. A zero north is **unmeasured**. The survey below this line belongs to the evaluator alone. It records total depth removed, missing depth and protected loss in grid units. No survey value informs another act.
- Profile number 5a+b gives west class a, north class b. Classes 0, 1, 2, 3, 4 have responses at levels one and two of (0,1), (1,1), (1,2), (2,2), (2,3). C and T both use level two. Two different classes can give the same reading.

### Native interface

Use `--help` for the argument order. The price is 13 or 14 half units. Rule IDs are 0 direct treatment, 1 buy every high-west answer, 2 productive, 3 add a point after three high replies, 4 add a point on 221, 231, 331 or 223, and 5 add one on 221, 331, 223 or 233. See [the schedules](../papers/frumentarii/53_one_extra_point.md). The last two rules use literal ordered triples, which an order-free deployment table cannot in general reproduce.

| Operation | Input | Output |
|---|---|---|
| `show` | Price, collection rule and four profiles | A trace with the actual final survey |
| `trace` | Price, file containing one [285-byte policy](CAMPAIGN_PLAN.md#a-deployable-policy) and four profiles | A deployment trace with the actual final survey |
| `log` | Price, collection rule, new audit path and four profile bytes per row on standard input | Eight paid bytes per row on standard output and separate audit file |
| `audit` | Price and a sequence of 285-byte policies on standard input | 2,401 six-byte audit records per policy on standard output |

The native runner gives each campaign a fresh synchronous sensor over its own four pieces. Tickets identify the piece, operation and interaction within that call. A custom sensor passed to `Engine::operate` must supply fresh replies. A matching ticket alone cannot distinguish a plausible old value.

A policy contains **already priced decisions**. Of the 285 entries, 119 can receive a new decision in live execution. A singleton after a purchase is governed by the preceding commitment. The other 166 entries are reserved for uncommitted singleton choices and validated even when unreachable. Changing the price argument alone changes the bill. Compile decisions from the retained forecast at the new price to change a learned policy. Input is raw bytes without headers. Use new paths and require exit status zero and the exact expected length before consuming a batch.

Each audit record contains strokes, points, declarations, physically passing pieces, total depth removed, then the order of north purchases packed in two-bit piece IDs, earliest in the low bits. The order has length points−4. The `audit` cases use four digits in base seven, last piece fastest. Digit 0 represents failed west with north 1. Digits 1 through 6 are (2,1), (2,2), (2,3), (3,1), (3,2), (3,3). [Population accounting](CAMPAIGN_PLAN.md#7--evaluate-the-work) adds .99 per failed piece to restore the mean removed under the experiment's failure row. A supplied actual profile in `log`, `show` or `trace` always uses its own survey instead.
