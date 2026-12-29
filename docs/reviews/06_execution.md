# Code review · Does the executed tree match the search?

I found one verification defect and reproduced its correction. No further material discrepancy appeared in the [runner](../../src/bin/cam-rank/main.rs), [student](../../src/bin/cam-rank/student.rs), [replay](../../src/bin/cam-rank/replay.rs) or [challenger](../../src/search/mod.rs) checks. I used fitting cases and synthetic students only.

## A contradictory extra instruction went undetected

On fitting goal 181, history 1, mask 17, the best opening probes site 54. On reading 0 the narrow body needs a depth-3 dwell at site 113. I appended a second branch for reading 0 directing the tool to stop. The verifier originally found the first matching branch for each trial, accepted both successful trials and emitted a branch count of **three** for the two readings 0 and 5.

The revised verifier reconstructs the ordered list of first readings and masks from realized trials and compares it with the complete plan. I reran the duplicate, reversed the two branches and attached a branch to free stop. All three failed with diagnostic context. The valid plan still yielded body words 18938689 and 18938470. The [binary tests](../../src/bin/cam-rank/tests.rs) now include the duplicate case.

## Independent execution checks

After the fix all 25 tests passed with `cargo test --release --bin cam-rank --test rank_cli --test search --test policy`. I separately decoded all five modes of the release binary on the 12 small fitting goals. Each stream was byte-identical with one and five workers.

- The public records agreed across offer, teach and audit. For 264 starting states I checked all 15,283 candidate trees over 21,204 body trials. I built the sweeps from unions of lattice diamonds, replayed calibration and the encoded requests, checked upper limits, regrouped actual readings, and recomputed surveys, declarations and costs. The independent count of admitted second requests was 18,525,062. Completed groups cost zero further scans.
- I ran play with zero weights and a dense student whose flattened weight i from zero is (((37i + 9) modulo 113) − 56) / 91. The dense student's ordered pair differed on 242 states. Both sets of rounded shortlists, selected trees, all-candidate work totals within each shortlist and the unrestricted full records matched the independent calculation.
- Across all 19,800 fitting states I recomputed immediate progress over depths 1–16 and the two radius groups whenever the ring split them. Both promoted codes and [progress scan counts](../../src/policy.rs) agreed. Dual used 32,400 scans. The certificate used 62,700 including repeated work on fallback. Its 420 certifications all promoted probes already preferred by Dual in fitting.

The runner keeps the environment surface separate and declares before surveying. Its observer and body share the simulated law. The student uses x and u with canonical code ties. Replay and challenger work remain separate from that prediction. Report worker times and wall time separately. The wall clock includes dispatch and output, while cumulative worker times overlap across parallel goals.
