# 67 · At which instant could the tool know?

The [plan](../DRIFT_PLAN.md) can price **access to recorded results**. The replay holds all motion fixed. At the second visit only the first tracker timestamp can reach the policy. Its decision is treated as instantaneous. Neither stopping that motion nor speeding up verification is being tested. I used the [pilot](../../papers/frumentarii/37_witness_age.md), the [earlier timing checks](57_drift_time.md) and constructed clocks only.

## One future event can change a missing bit

At a second trigger of 10:14:10 a plate whose last sample was at 10:12:10 has just cleared 120 s processing. Append a scan with minute stem 10:14:00 but first sample 10:14:50. Selecting the newest stem immediately hides the released scan. Two histories identical through the trigger now give different availability. Hiding the pending scan's duration and quality does not repair this.

State that the service **announces a scan at the shifted minute stem** if retaining that join. A filename does not establish such an announcement. Count selections whose shifted row 0 is still future, separately per setting. If present, replay the decision under announcement at row 0 before claiming the advantage is available in real time. Under either convention never backtrack once an announced scan fails or remains pending. Similarly the current tracker's scheduling label must be known by the actual trigger for the filename-based run boundary to be usable.

## Keep the stamp, measurement and delivery clocks distinct

* Select by announced identity. For temporal ordering use the second plate's **shifted row 0**. If the preceding laser prefix clears processing at 10:03:13, a scan stamped 10:03 with row 0 at 10:03:40 is in sequence. Comparing the stem would reverse that finding. Specify whether equality qualifies. The [design](../DRIFT.md) says “before” and the plan accepts equality. Check the boundary on either side by one nanosecond.
* Test release on the shifted final sample **plus processing**, freshness on the shifted final sample **without** processing. At 5,400 s old the latter passes. One nanosecond older fails despite a younger delivery age. Shift every plate timestamp before selecting, including at a change of date. Repeat the June 736 s check with joint offers 2, 6 and 8.
* Gate the anchor by its time prefix first. If tracker row 10 plus processing misses the second trigger, do not disclose the eventual numerical prefix, late time, quality or sequence information to acting code. Force verification, decline a fresh plate and retain any first-plate charge already incurred. Mutating the still-hidden anchor into an invalid one must preserve those bits. A valid late anchor may change the subsequent regret denominator. It cannot retroactively enable a forecast.

## Exercise the access boundary across policies

Keep one pair where 12 buys and 14 declines. Corrupt only the second plate's coordinates. Method 12 keeps its fee and falls back on failure. Method 14 and all controls that declined must retain both actions. Repeat where 14 buys. Methods 15–17 still use their flagged rules even on failure. Run in both method orders and include a reused scan under another clock setting. A cached value grants no permission to see it. Isolate method 20's future-dependent rotation in a separate retrospective pass over issued flags. Only that diagnostic can borrow a later pair's indication.
