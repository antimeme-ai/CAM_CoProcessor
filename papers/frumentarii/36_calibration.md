# 36 · Learn a contact response from paid readings

**A table learned from 3,288 paid endpoint replies on 1,646 simulated blanks suffices for every two-action history in the present law.** It needs the geometry of contact and a repeatable body, with no supplied response formula, hidden stock or completion labels. A stronger assumption reduces the experiment to 136 replies on 72 blanks. Both methods recovered all 105 development counts in [Study 34](34_forecasting_marks.md).

## Make the unknown response observable

Assume a stationary body, an exact point sensor and a blank with depth zero. For each cut assume one uniform floor determined by the body's identity, the minimum old depth m under the footprint and the request d. Preserve deeper material marks by taking the larger depth at each touched site. The radius is either one or two. These are substantial assumptions from the [simulator](../../src/geometry.rs).

Write R(m,d) for the new minimum. Repeat a dwell at the same center. Its first reply y is the uniform depth of that disc. The second reply therefore gives **R(y,d) directly**. Even if a proposed floor were smaller than y, the effective minimum after the update would still be y.

For any other first path F the first reading likewise gives y. For any proposed second path G the old minimum is y if G is contained in F, otherwise zero. This statement concerns each body's own footprints. Look up q = R(m,d) and predict the final reading as the larger of q and the previous depth at G's end. At any required site take the larger of its previous depth and q if touched. Keep it unchanged elsewhere. This reconstructs the [first and terminal marks](34_forecasting_marks.md#a-small-menu-with-an-exact-answer) and works for any number of required sites.

A first probe leaves a blank. A second probe reads the old mark. Keep paid zeros. For each survivor compare the predicted minimum with the least ceiling in the footprint. A single failure excludes that choice. Group by predicted reply within each branch, stop on certain completion and maximize declarations with one common choice per group. Only the original observer may admit a real action or update its support from a paid reply. The [geometric reduction](32_contact_signatures.md) still applies. Using a field reading from an arbitrary overlap as q would fail when a deeper endpoint survives.

## An anonymous calibration session

Use the usual 25 × 9 simulated grid with all ceilings 16. Give only (20,4) a positive requirement of one. This untouched site prevents [mandatory early completion](../../src/tool.rs). These blanks earn no declarations. Each permits at most two paid requests. The calibration service returns only the issued request and endpoint reply. No body index, mask, admission score, survey, gain, loss or intermediate surface goes to the learner. All scheduled contacts fit even under the full prior.

Obtain one persistent session for each of the eight possible bodies, changing blanks while retaining the body. On a fresh blank dwell at (4,4) with request 5 and probe (6,4). The observed center takes one of 5, 4, 3 or 2. At the ring, zero identifies narrow and the center reading identifies wide. These are eight distinct signatures. Sort narrow first, then wide, with center replies descending within each radius. This happens to agree with the evaluator's bit order. Save the first reading in R(0,5).

Reject conflicting replies to the same table cell and flag missing or duplicated registration signatures. The linkage across blanks is essential. Randomly drawing a new anonymous body for each two-action episode would break this procedure. The registration pair already spends both actions. A claim of generalization to unseen bodies would require another test. During forecasting enumerate all eight learned hypotheses. The actual session and the active body's signature stay hidden. The original [paid handoff](../../docs/ADVANCE.md) still determines which bodies remain possible.

## Two observation budgets

**Direct table.** After registration visit all fresh requests from 16 down to 1, including 5 again. Each time, begin a new blank and save the first reply. For a positive reply y use the second contact to measure the smallest still unmeasured request in row y by repeating the dwell. For a zero reply use the next unseen fresh request if any, consuming it in this scan. The whole surface is still blank. Fill every remaining positive row entry on a new blank by first reproducing y with a remembered request and then repeating the dwell at the missing request.

| Center signature, each radius | Reachable m including zero | Table cells | Blanks | Paid replies |
|---|---|---:|---:|---:|
| 5 | 0–16 | 272 | 257 | 514 |
| 4 | 0–15 | 256 | 242 | 483 |
| 3 | 0–10 | 176 | 162 | 323 |
| 2 | 0–10 | 176 | 162 | 324 |

Count each row twice. There are 128 fresh and 1,632 positive-minimum cells, plus eight width observations. Reproducing a starting mark costs an action each time. This is a sufficient schedule. It even measures the saturated row at 16.

**Assume vertical translation.** Supply the additional structure

    R(m,d) = m + R(0, max(0,d−m)), with R(0,0) = 0.

Learn only the 16 fresh values per body. Registration supplies one. Pair the remaining 15 in descending order on disjoint discs at (4,4) and (12,4), leaving one final single action. Including registration, each session uses nine blanks and 17 replies. All 1,760 measured entries from the longer schedule satisfy the identity. Discovering this after collecting those data would still cost the longer schedule.

In an independent in-memory replay the two schedules removed 140,922 and 7,488 optional depth units respectively. Sum the final depth times the disc size, five or thirteen sites, once per distinct dwell location on each blank. These are simulated costs. No inspection, remount or setup time is estimated.

## Verify the boundary

After learning, I checked both tables against full surface updates on the five published drawings. Across 529,000 ordered virtual action pairs (5 × 8 × 115²), the terminal required depths, new cut minima and endpoint readings agreed. Exactly 66,568 pairs fit both steps for the specified body alone. The 21 maximum counts summed to 21, 12, 14, 23 and 14 on Near, Far, Base, Plus and Shifted. The five sums reuse overlapping priors. Refused proposals were virtual checks only.

- **One more action.** On body 3, successive requests of 16 on one disc give 10, 14, 15. A response capped at the larger of m and 14 agrees with this body on every two-action history from blank, since the first depth cannot exceed 10 and the second cannot exceed 14. It gives 14 on the third. The direct table has no row for m = 14 on this body. Assuming translation rules out the capped alternative, but a longer rollout must still track the evolving surface to find m.
- **A changed body.** Bodies 3 and 4 both read 10 on the first request above. A second request of 16 gives 14 with body 3 and 13 with body 4. A silent replacement between contacts changes the result without any advance warning from the first reading.

Use these as separate comparators in [Study 34](34_forecasting_marks.md#learn-transitions-and-use-them-twice). Charge calibration, geometric compilation and search. Save the learned tables before exposing scoring records. Check individual permissions and finishes as in [Study 31](31_one_more_stroke.md), even when the best count is unchanged. The learned quantity here is the response of persistent bodies. The uniform update, location of contact and interpretation of the sensor are supplied. A new interpretation of contact needs its own measurements.
