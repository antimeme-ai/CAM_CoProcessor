# 82 · Returning to the waiting piece

[Plan §§1 and 2](../CAMPAIGN_PLAN.md) · [Execution](../../src/campaign/execution.rs) · [Policy and collection](../../src/campaign/strategy.rs) · [Tests](../../tests/campaign_control.rs)

**No settlement or charging error found in `Engine::run`.** Six tests passed. I independently checked all 25⁴ ordered profile tuples on six schedules at both prices, 4,687,500 campaigns and 51,032,608 steps. Starting from the two flank depths I selected inspection positions, inserted T immediately after each low and settled uninspected highs in piece order. Tickets, intents, surviving masks, retirements, charges, purchase order and final surveys agreed.

For [sparse collection](../../papers/frumentarii/53_one_extra_point.md#four-particular-triggers-suffice) the singleton was inspected on 2,880 tuples with majority west 2 and 720 with majority west 3 at each price. The majority north multiplicities are respectively (4,4,2) and (2,2,1). The four ordered triggers contribute 144 or 18 possible triples. Multiply by four positions and 5 or 10 possible singleton profiles. These counts test orientation and order. The generator assigns different probabilities to those tuples.

**Commitment held.** Of 285 valid policy entries only 119 can receive a fresh choice. The remaining 166 encode one pending piece after a purchase, already governed by the preceding commitment. I exercised all 1,067 legal row and code combinations on reachable entries in 28,020 constructed cases. I checked every north reply after a two-piece choice and the issued action after any mandatory T.

**The sensor contract is local to one call.** I altered the piece, serial, port or depth at each of 16 purchases. All 64 impossible cases stopped before emission of the bad step. As now documented, `Engine::operate` trusts the supplied reader for freshness. For full collection, the first north ticket on profiles (14,0,0,0) recurs on (12,0,0,0). Replaying the former receipt on the latter call logs 3 despite an actual 2. The audited `run` path reads synchronously from fresh private stock on each call.
