# 0103 · 2026-12-29 · Train on predicted marks

## Plan before implementation

Implement the numerical learner in [phase 5](../docs/MARKS_PLAN.md#5--train-a-memory-that-must-answer-the-second-cut), including the six Direct alternatives from phase 4 and memory interventions from phase 7. Follow [Study 34](../papers/frumentarii/34_forecasting_marks.md) with the anonymous registration boundary in [Marks](../docs/MARKS.md). Use only supplied arrays. The caller generates targets, normalizes Direct supervision, selects rates, projects prices and scores actual work. Keep full scientific runs outside this unit.

1. Write tests on invented bits, records and Direct rows. Run on the missing implementation. Use direct record indexing, hand losses, independent derivative checks and a known alias permutation as oracles.
2. Build categorical encoders, latent and depth predictors, and Direct. Pair CPU initializations and PCG64 batch streams. Keep calibration, simulator data, branch membership and caps out of the mark predictor. Check all three gradient paths, constant scales, coverage and optimizer settings.
3. Return CPU parameters and timed statistics. Keep reload numeric and pickle-free. Test first maxima, partial chunks, interventions, invalid inputs and byte-for-byte recovery of predictions. Compare short synthetic CPU and accelerator updates. No new physical results enter these checks.

## Red tests

Under Python 3.12.15 with NumPy 2.5.5 and PyTorch 2.6.0+cu118 the first invocation of `python -m unittest -v tests.test_marks_neural` stopped at `ImportError` on the absent `scripts.marks.neural`. The tests cover the first Adam update, all three dynamics losses, sampled indices, memory interventions, numeric archives, invalid records, Direct heads, onset of ties and a two-step CUDA comparison.

## Eager result and acceleration plan

The first full eager suite passed seven cases. I had generated a test fraction of 7/6. The learner rejected it correctly. I fixed the fixture and kept an explicit out-of-range test. All eight CPU and CUDA tests then passed in 24.86 s. The system interpreter without Torch skipped them. In a separate warm synthetic check at seed 37 over 24 updates per model, CPU and accelerator decoding differed on one of 100,352 terminal Adaptive records. All other first and terminal records agreed. CPU deployment remains the reference.

Kernel launches dominate the small accelerator updates. I tested alternate execution in memory on one invented matrix. Packing parameters without preserving alignment changed some CUDA weights by up to 1.49 × 10⁻⁶ after 24 updates. With 512-byte alignment the packed Adam step and CUDA capture of forward, backward and gradient zeroing agreed with eager execution at all 48 steps of each synthetic comparison. Capturing gradients on a different stream from their warmup failed. The proposed implementation uses one nondefault stream for both.

Next add a separate optional CUDA graph path to the three fitting calls. Keep the CPU and CUDA eager implementation as default. Reuse fixed gradient buffers, run ordinary Adam outside the graph, include capture in setup and fail an unavailable requested path explicitly. Test all eight objectives against eager execution, including a change of epoch and a one-update fit, before using it on any scientific job.

Both new graph tests failed with `TypeError` on an unsupported `graph` argument before the extension. The mixed-epoch case uses 101 updates on a one-matrix dataset with 98 batches per pass.

## Repeated fits

The ten tests passed with graph replay. I then measured device memory after ten one-update fits. A fresh stream per call left 64 MiB more resident per fit, ending at 640 MiB even after clearing free cache. Plan a repeated-fit resource test and reuse the private training stream on each device. Keep independent graphs, parameters and optimizer state.

The second fit reproduced that increase in a direct failing test, 134,217,728 live bytes versus 67,108,864.

## What executes

The [numerical interface](../scripts/marks/neural.py) accepts NumPy arrays. It trains the [layers](../scripts/marks/networks.py) with float32 Adam and returns CPU parameters and a Stats record. Stream keys are the seed and an integer. NumPy PCG64 uses 0 for shuffled reconstruction, 1 for shuffled dynamics and 2 for weighted Direct draws. For CPU Xavier initialization, NumPy SeedSequence with stream numbers 3, 4 and 5 gives the corresponding Torch generator seeds. The three compact predictors start with identical weights. Adaptive owns its decoder copy. Fitting it leaves the supplied encoder pair untouched.

One flattened terminal row i uses first record floor(i/112) and second question 112 × floor(i/112²) + i mod 112. Each question consists of seven path indicators, 17 geometric bits, the request scaled by 16, 16 request indicators and eight registration indicators. The initial memory is the encoded blank, or 17 zeros for Wide. The encoder fit adds a blank per batch to both record types. Its reported scale calculation uses only supplied records. Fitting a latent predictor differentiates the free continuation through both steps. Wide uses expected depths at its internal boundary, with a separate hard-depth check.

- `predict` defaults to free rollout. Measured-data arguments are rejected in this mode. Teacher supplies T exactly. Reconstruction uses the supplied T and U. Re-encoding, rotating by one opening slot at fixed request, and cycling within each class of identical T at fixed slot alter only the second predictor's memory. A singleton class points to itself. These donor indices are available through `sources`.
- First and terminal inference process 896 and 12,544 rows respectively per call. Direct pads every final block to 256 rows. It emits unprojected floats. Archive version 1 records the numeric kind and variant followed by ordered float32 arrays. Loading requires the expected array names, shapes, dtypes, finite values and positive scales. No training records or optimizer state enter this archive.
- Eager execution is the default. To opt in on CUDA supply `graph=True`. A single stream per device supports one fit at a time. Three preliminary evaluations on row zero initialize kernels without taking an optimizer step. Each real update supplies a fresh batch of indices. The graph clears gradients and runs forward and backward. Adam uses one aligned vector whose slices share parameter and gradient storage, with zero padding to multiples of 128 float32 values. Each trainable tensor takes every step with the same hyperparameters. Capture never encloses the optimizer. Failure to honor this request raises an error. Re-run the numerical comparison on any new hardware or Torch build before using that path.
- Stats reports setup, updates and finishing time separately. Graph time includes its preliminary evaluations and capture, already counted in setup. Encoder finishing includes fitting statistics. Synchronization bounds device timings. The loss tuples store first, last and mean pre-update terms. The two encoder terms sum. The three predictive terms carry equal weight. Direct has one term.

## Scale check

One warm run on a Tesla P100 with an invented one-matrix dataset and 32 optimizer updates per fit gave the following engineering times. These exclude setup, which included 0.110–0.193 s for capture. The two CUDA routes agreed exactly in saved parameters, initial, final and mean losses. This short check precedes the stream reuse change. It cannot predict learned performance or the cost of a complete study.

| Model | Trainable parameters | Ordinary ms/update | Replay ms/update |
| --- | ---: | ---: | ---: |
| Encoder pair | 49,405 | 11.227 | 1.760 |
| JEPA | 18,328 | 11.941 | 1.086 |
| Depth | 18,328 | 13.902 | 2.155 |
| Adaptive | 43,197 | 18.551 | 2.314 |
| Wide | 96,229 | 13.993 | 2.033 |
| Direct fractions | 51,861 | 4.546 | 0.501 |
| Direct scores | 50,055 | 4.326 | 0.502 |
| Direct ranking | 50,055 | 9.164 | 1.331 |

## Verification

With stream reuse the second one-step fit no longer increased allocated workspace. All eleven [synthetic tests](../tests/test_marks_neural.py) passed in 27.877 s, including the independent loss and derivative checks, first Adam update, archive reload, mode checks, duplicate-row predictions and exact CUDA eager versus replay comparison across a permutation boundary. The interpreter without Torch skipped the eleven optional tests. Reproduce in a Torch environment with `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUBLAS_WORKSPACE_CONFIG=:4096:8 python -m unittest -v tests.test_marks_neural`. CUDA-specific checks use device zero when present.

## Independent review

I traced each of the 49 input entries, both index maps from an ordered pair, all three routes through the second predictor, the epoch stream and direct objective. The first state reaches the free second loss without detaching. The categorical depth arm differentiates through the fixed decoder. Adaptive owns its copied decoder. Reusing the captured tensors preserves gradients and ordinary Adam bias correction outside the graph. I reran all eleven numerical tests on a second physical CUDA device. They passed in 26.579 s, including the comparison to eager updates and the check at the first new pass. Performance numbers above describe the synthetic checks only. The canonical prediction for decision-making uses the CPU.
