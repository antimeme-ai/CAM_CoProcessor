# Code review 03 · Decisions, evidence and realized outcomes

Reviewed [the tool](../../src/tool.rs), [policy](../../src/policy.rs), [episode runner](../../src/episode.rs) and their [evidence](../../tests/evidence.rs), [policy](../../tests/policy.rs) and [episode](../../tests/episodes.rs) tests against [design §§1–2](../DESIGN_SPEC.md). I found a proposal freshness problem. After the fix I found no remaining material disagreement. All 20 tests across those three suites passed in the reviewed revision.

## A delayed action used to spend a new decision

On the Twin problem with three interactions and all eight bodies live, the dual policy first requests a dwell at (4,4) at depth 6. With reading 6 it next chooses the probe at (4,2). Before the fix I submitted the original cut again. Commitment admitted it as step two. Its material effect was legal, but the delayed proposal displaced the informative observation.

I repeated this check after the fix. Presenting the original ticket returns `OutOfSequence`. A genuinely new request can still repeat a legal action. The episode runner makes a fresh proposal and commits it synchronously. Deferred callers must keep the original ticket and assign distinct job numbers to different pieces.

## Independent checks

- **Choice.** I enumerated all legal segment and depth combinations, formed every candidate successor and evaluated the resulting work and upper bounds. For strict-rate probes I grouped by the current reading and recomputed each group's best action without caching. I compared 1,191 decisions in 384 small runs with passive, strict-rate and withheld feedback. This included 507 decisions with differing live stocks. All agreed. For each policy I used seeds 1 through 128, grids of 6 × 5, 5 × 6 and 6 × 6 and five interactions. The comparisons exercised bounded samples of starts and goals. They do not establish global optimality.
- **Outcome.** I independently replayed all nine cases, eight bodies, seven policies and four budgets. I built footprints by union of lattice discs along each segment and counted attainable unit depth thresholds. I checked the upper limits of all 26,725 predicted transitions **before** filtering, the retained body set and exact lower and upper stock envelopes after each reading, the realized stock and terminal work. Across 3,895 repeated nonprivileged histories, identical released readings led to the same action and purpose. I withheld all reading values from that history comparison in withheld mode.
- **Results.** The 2,016 episodes took 7,691 interactions including 136 probes. The full surveys found 856 conforming outcomes. The tool requested finish on 765, all conforming. The 91 other conforming outcomes illustrate why the survey must remain outside the acting policy. These totals combine deliberately different tasks and policies and support no ranking by themselves.
- **Scope.** The review harness used the library's catalogue, body labels and goal bands. It recomputed transitions and policy comparisons in ignored scratch space. Separate [geometry tests](../../tests/geometry.rs) check the catalogue. The episode runner gives the policy no realized surface or survey. In withheld mode the archive still records the physical sensor value for evaluation. Keep it visibly separate from what the policy used.

To reconstruct the sampled starts, use the grid list in the order above indexed by seed modulo 3, starting at index zero. Initialize x to the seed. For each draw with modulus n set x to (1,664,525x + 1,013,904,223) modulo 2³² and return ⌊x/256⌋ modulo n. In row-major order use z = 0 without a draw for the first grid size and draw(5) otherwise. Then take U = z + draw(17 − z) and L = draw(U + 1). The actual body index is seed modulo 8. Use all bodies for seeds divisible by four. Otherwise take draw(255) as a bit mask and include the actual body.

## Focused regression cases

I checked three useful boundaries against the implementation. They complement the existing rate tie and plateau tests.

1. Add a tight radius-one target at (8,4) to Twin, with both bounds 6 there and throughout its radius-one disc. After the first dwell returns 6, common progress is 6. A ring probe permits 30 for the narrow cutter and 6 for the wide one. Even the strict policy buys the probe because 36 exceeds 12.
2. On unmodified Twin the withheld policy retains mask 255 and selects the same second dwell at (4,4) at depth 6 after readings 6 or 3. Checking only the mask could miss an unintended effect on the action.
3. On a 5 × 5 blank allow depth 6 everywhere except site 7, limited to 4. Require depth 6 only at site 12. Use the sole body (radius 1, gain 2, loss 0). Repeat feedback initially requests 6 and observes 4. Repeating 6 would now reach 5 and violate site 7. The guard blocks it. The nominal ranker chooses 5 for work, observes 4 and may then repeat 5.
