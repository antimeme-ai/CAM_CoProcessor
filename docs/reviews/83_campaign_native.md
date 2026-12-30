# 83 · Did the billed purchases follow the issued policy?

[Bridge](../../scripts/campaign/bridge.py) · [Paid logs](../../scripts/campaign/logs.py) · [Tests](../../tests/test_campaign_paid.py)

**Two accepted corruptions are fixed.** At price 6.5 take case 392, profiles (10,10,0,0), under the test's two-table example.

- A settle-only policy returns (6,4,2,2,50,0). Increasing points from 4 to 5 invents a north 1 on piece zero. The packed order is still zero, T was required either way and the survey still agrees. The original scorer accepted a reduction of 0.01685632 in expected campaign net.
- Set policy entry 4 to 2. Now the fifth point is earned. Changing the order byte from 0 to 1 selects the later identical piece and violates the tie order. No count or surface total changes.

The revised scorer reconstructs **both count and order** from the issued policy including its two-piece commitment. It rejected each mutation. I constructed 1,067 policies reaching every legal choice on the [119 reachable entries](82_campaign_control.md) and checked all 2,561,867 resulting native records. All passed, as did the seven tests.

**Receipt boundary.** I tried all 12⁴ candidate eight-byte logs with west 1–3 and north 0–3 under each schedule at both prices. Acceptance and order matched the distinct logs and inspection orders from the native runner. A fitting log alone cannot distinguish a plausible substituted grade. Acquisition checks paid grades against supplied profiles while they are available. Keep the six audit bytes out of fitting.

**Units.** On two handmade laws, five policies, both prices and both dependence settings, Python integer sums and rational division matched all six returned quantities within 8 × 10⁻¹⁵. This includes 8.99 units removed per failed piece in expectation. Even the loose material bound of 4 × 22 × 100 × 4000⁴ fits signed 64-bit arithmetic per deployment. No comparison campaigns were used.
