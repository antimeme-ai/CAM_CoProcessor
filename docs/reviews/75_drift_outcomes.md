# 75 · Which decisions survive a missing result?

**No material discrepancy found** in [capture, joining and selection](../../scripts/drift/outcomes.py) against the [scoring plan](../DRIFT_PLAN.md#5--score-after-issuance). I used generated records only. All five [tests](../../tests/test_drift_outcomes.py) passed, including refusal to open the scoring source after a failed decision replay.

I constructed 16 pairs in eight runs across four months, each run ending with an unpaired trigger. The pairs covered all 16 combinations of valid and missing anchor and target at the two elevations. Two test runs tied at three scheduled pairs. The earlier run won even with a missing target. Across nine price combinations, both elevations, monthly and combined windows, individual runs and single-run deletions, all 39,312 method coverage checks matched.

A missing target keeps the action and fee but yields no scored outcome. A valid target with missing anchor still permits scoring an actual verification. The lower decisions then all verify. Upper verification may vary by method, so the common upper comparison requires both readings. Regret and forecast errors require a defined change even where verification itself can be scored.

I selected donors directly among surviving valid purchases before filtering on tracker availability. All 420 donor forecasts agreed, including 160 whose donor lacked a lower change. Run contributions kept the original monthly rotation. Deleting a run changed the mismatch verification bit in 16 selected rows. Use `Record.choices` for the effective actions and `Record.action` for the original purchase flags. The latter still holds the pre-deletion donor choice.
