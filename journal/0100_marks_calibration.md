# 0100 · What two paid contacts can identify

## Subplan

Build [phase 2](../docs/MARKS_PLAN.md) as the sole physical input for later B label calculations. [Study 36](../papers/frumentarii/36_calibration.md) specifies the experiments. The [observer review](../docs/reviews/44_marks_observer.md) distinguishes a complete transcript from a faithful one.

1. Write tests first. Reconstruct the entire target table from an independent oracle in the tests. Check costs, exact schedules, arrival order, relabeling, missing and contradictory readings, the wrong ring site, lost or duplicated tickets and a plausible single-cell substitution. Check the shorter learner in isolation. Keep all runs on calibration blanks.
2. Provide an offline Rust sensor with eight opaque persistent sessions per budget. Every new blank gets a fresh job, two tickets, zero stock, prior 255 and an untouched demand. Commit the issued action, apply it to the actual surface once and observe its exact matched endpoint. Expose only request and reply data during acquisition.
3. Use a single Python procedure to issue requests or consume a recorded session. Register by measured width and center depth. Build the direct table with an explicit missing value. Independently extrapolate the short table from disjoint contacts using translation. Require all measured entries to agree. Reject incomplete sessions before returning a table.
4. After learning, replay both transcripts against the Rust service. Verify registration against the actual order and account for paid contacts and material. Write the two transcripts and a numerical report into a new directory. Exercise the longer-history and changed-body limits separately in the simulator. Record commands, run results and review.

## First run

Before implementation, `python3 -m unittest tests.test_marks_calibration` failed with a missing `scripts.marks.calibration` module. The two native tests in `cargo test --bin cam-calibrate` failed to compile with E0425 and E0433, including the missing calibration problem, dwell constructor and blank.

The first implementation passed two native and seven Python tests. To keep internal exchange binary, replace the service's numeric lines with fixed-length little-endian words. Retain the public tabular transcripts. Exercise a partial next request and check for exactly the one paid response to the complete ticket.

The revised request test first failed in all seven cases against the line service. It received no complete binary echo of the first ticket.

## Run and read

```sh
cargo test --bin cam-calibrate
cargo build --release --bin cam-calibrate
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 -m unittest tests.test_marks_calibration
python3 -m scripts.marks.calibration outputs/marks/calibration
```

Choose a new directory for the final command. The [learner](../scripts/marks/calibration.py) collects short first, before any direct observations. Each run of the [service](../src/bin/cam-calibrate.rs) offers a separate set of stable opaque session numbers. The mapping is reproducible and stays on the simulator side during acquisition. This simulates anonymous experimental sessions. It gives no protection against inspecting the service source.

- `direct.tsv` and `short.tsv` record session, blank, slot, kind (1 dwell, 2 probe), site, request and reply. Blank and slot start at one in each session. Sites start at zero. Request zero marks a probe. Every field, including a zero reading, belongs to one paid ticket. The service uses six little-endian unsigned 32-bit words for a request and echoes them with a seventh for the reply.
- `load(root, short=False)` restores the direct table from that transcript alone. Index the eight registrations from zero in increasing width and then decreasing first reply. The other axes are the old minimum from 0 to 16 and the request minus one. Unobserved cells contain 255. With `short=True`, vertical translation fills all minima from the 128 measured fresh responses. The long table itself never assumes translation.
- `verify(root, short=False)` runs a separate service replay on the original handles, sending the measured registration rank with each record. Successful replay checks the body order, every reply, remaining demand of one and zero protected loss on every blank. The CLI writes `summary.tsv` with budget flag, one-based verified rank, center and ring readings, blanks, paid interactions, optional removal and distinct measured response cells. Rows count each blank's final surface once. Repeating the simulation for this check adds no observations to training.

## Results

| Schedule | Blanks | Paid replies | Optional removal | Response cells |
| --- | ---: | ---: | ---: | ---: |
| Direct | 1,646 | 3,288 | 140,922 | 1,760 |
| Translation | 72 | 136 | 7,488 | 128 |

Two native and seven Python tests passed on binary exchange. A second in-memory acquisition reproduced each transcript. Interleaving the sessions by blank and slot gave identical learned tables and verified costs. I checked the descending scan and ascending missing requests independently of the parser. The two tables agree at all 1,760 measured entries. A substituted 13 for 14 on body 3 at m = 10, d = 16 passed transcript consistency and failed service replay as intended.

The development test on body 3 gives 10, 14 and 15 on successive requests of 16. The third contact starts outside this body's measured rows. Body 4 has the same first surface and gives 13 on the second request. That first observation cannot reveal a silent replacement. These tests use the simulator alone and add no measurements to either schedule.

## Review and public run

I traced each proposal through the original admission, commit and observation calls. The service uses a fresh job and observer per blank and never returns its actual surfaces to the learner. I checked the direct fill and disjoint contacts, rank verification, rejection of stale evidence and the boundary of the translation assumption. The public [direct](../docs/results/marks/calibration/direct.tsv) and [short](../docs/results/marks/calibration/short.tsv) runs produced the [registered costs](../docs/results/marks/calibration/summary.tsv) above. I found no remaining issue with this measurement interface for the stated experiment.
