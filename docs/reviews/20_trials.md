# Advance trial banks · replay and accounting

**One job-identity defect and five test gaps resolved.** I reviewed [bank selection and records](../../src/bin/cam-advance/bank.rs), [execution](../../src/bin/cam-advance/physical.rs) and [the integration checks](../../tests/test_advance_bank.py). I used only development, sample and earlier goals.

## Equal goals on different blanks

The first version used the goal number as the ticket job on both pieces. On 901 → 901 a probe at the same site and step could accept a reply from the previous blank. The synchronous bank did not exchange tickets, but the job numbers violated the [fresh-piece requirement](../../src/tool.rs). The revised planner and replay use 2 × goal on A and 2 × goal + 1 on B. The stale-response regression passed. The five output tables for each of development and sample matched byte for byte at one and four workers before the change and five workers after.

## Test corrections

On B goal 901, support 1, code 1998 already completes the piece. I appended a paid probe at site 0, reading 0, mask 1, updating the command and effort totals. The original checks accepted this illegal continuation. They also accepted four independent edits.

- Delete goal 1102 support 204 and its member rows.
- Delete the witness-5 control and its traces on 1221.
- Set unused second mask to 17 on B goal 901 support 1.
- Give that plan an unused fourth continuation of 55.

The revised checks rejected all five separately. All four integration tests passed.

## Independent accounting

I joined commands to full reading prefixes and final supports. I checked the requested member sets, stop padding, per-partition maximum D across openings, Carry tie order, both witness charges and trace totals. The earlier bank contained 101,700 plans and 620,820 member traces. All 79,380 cold B executions and 12,960 Carry executions matched the original [runs table](../EXPERIENCE_RUN.md#one-diagnostic-and-one-new-piece). The earlier profiles reproduce [study 19](../../papers/frumentarii/19_prices.md#what-two-actions-can-distinguish), with 72 and 63 distinct A declaration profiles and 33 partition-cost profiles in each fold.

On every goal doing both roles, A and B at mask 255 have the same admitted and representative counts. A examines one extra blank-probe class, so A's second-request count equals B's plus the root admitted count. On 901 this gives **24,892 + 235 = 25,127**. Count probe multiplicity 225 only once per opening class when recovering raw commands from `open.tsv`.

Unknown banks, invalid worker counts and an existing destination failed. A forced file-size limit also returned failure and left a partial directory. Require a successful process and complete record sets before consuming a bank.
