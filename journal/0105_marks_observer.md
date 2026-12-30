# 0105 · Evaluate an original drawing through the physical observer

## Subplan

After forecasts are recorded, [phase 6](../docs/MARKS_PLAN.md) needs actual declarations and independent inspections on the original work. The native evaluation service accepts only numeric IDs and original bands. The existing [Advance solver and observer](../src/bin/cam-advance/physical.rs) own the literal actions, tie order, tickets, sensor replies, budgets and declarations. The evaluator takes no forecasts, calibration tables or learned parameters.

1. Write tests before implementation. Compare the five table files against the B side of the existing development bank. Check the five published hand drawings against independent replay of their stocks, replies, surviving groups and declarations. Use synthetic cases to attack ID lookup, truncation, reversed or repeated IDs, ranges, output reuse and malformed late records. Use no other Marks drawings.
2. Add a native-only `cam-advance drawn NEW_DIRECTORY` entry. Each record is one positive little-endian 32-bit goal ID followed by 225 row-major pairs of lower and upper bytes. Require strict numeric order, valid bands with at least one demand and between one and 20,000 drawings per invocation. Bound memory before materializing any per-drawing solver. Validate all records and the worker count before creating a directory.
3. Share the existing ordered bank writer and B calculation. Compute all 21 priors and replay all 49 member trials per drawing. Preserve the A and opening headers, the B plans, per-member tracks and effort format. Keep the WASI path intact.
4. Provide a Python adapter that checks numeric ranges before conversion, packs the native records and invokes the executable. Verify the service with one and multiple workers, run targeted regressions and report the scope of the checks.

## First run

Before any service changes, `python3 -B -m unittest tests.test_marks_observer` gave three import errors for the missing adapter and one failing invocation of `drawn`. The rejection test initially passed because the executable rejected any unknown command. I required the specific validation reason and an untouched parent directory. The old executable then failed all twelve rejection cases in addition to the four errors.

## Physical interface

Build with `cargo build --release --bin cam-advance`. After releasing forecasts, call [`scripts.marks.observer.solve(ids, grid, output, threads=1)`](../scripts/marks/observer.py) with positive integer IDs in increasing order and a uint8 array of shape (n, 225, 2). The native equivalent is `target/release/cam-advance drawn NEW_DIRECTORY < drawings.bin` with `CAM_THREADS` from 1 to 256. There is no file header. Each 454-byte record starts with the four ID bytes and continues with the original L,U pairs, including ceilings that exceed effective contact. IDs may use the entire positive u32 range. The 20,000-record batch limit bounds input storage.

The [bank writer](../src/bin/cam-advance/bank.rs) writes `b.tsv` and `effort.tsv` in drawing and then prior order. In `tracks.tsv` the 49 kind-4 rows per drawing are in prior and then member order. The A and opening tables contain only headers. Every trial starts on a new blank under its own prior. Use a new directory and consume the tables only after a successful exit. A write failure can leave partial files.

## Development checks

```sh
cargo test --bin cam-advance
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B -m unittest tests.test_marks_observer tests.test_advance_bank tests.test_advance_native
```

The native stale-ticket test and all 16 Python tests passed. The nine development drawings reproduced the B portion of the existing bank byte for byte with one and three workers. The [five hand drawings](../papers/frumentarii/34_forecasting_marks.md) reproduced the 105 expected declaration counts. A pointwise replay checked 245 trials, including readings and removed material. A synthetic unreachable corner with ID 901 and again with ID 4,294,967,295 retained its unmet demand with no intervention. This checks that the service reads the supplied bands even for a known ID. No fitting, tuning or comparison drawings from Marks were evaluated.

## Independent review

I checked the new parser, distinct ID handling and reuse of the legacy cold observer and replay on original bands. The 16 tests passed again with the original development and comparison banks available. Rebuilding the prior workbench produced the identical 496,632-byte WASM in a byte-identical 738,270-byte HTML file. The native entry adds no forecast dependency to physical replay.
