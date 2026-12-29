# Native forecast review

**No material discrepancy in [operation 1](../WORKBENCH_WIRE.md).** All five [forecast tests](../../tests/test_lab_forecasts.py) passed using the release executable, frozen grids and fitting deployment.

I checked both archives against the [deployment record](../results/advance/ordinary/deployment.txt). Packing the four student arrays and integer table independently reproduced all 233,228 bytes of [311](../results/advance/311.bin). The 1,532 distinct fitting grids matched exactly. Recomputing their descriptors and grouping by tuple reproduced all 71,644 bytes of the [reference](../results/advance/geometry.bin), including a group of 17. Both predictors see only the edited bands and fixed resources.

For the 1,176 original jobs and 1,176 edits I independently accumulated binary64 products in order, added biases last, applied scalar tanh and rounded to even at 2⁻³². All student choices agreed. Pooling individual fitting ties or converting exact declarations to costs and scoring with signed Python integers reproduced every hybrid choice. In 738 cases the maximum tied and the smallest active code won. In 1,327 at least one active score was negative.

The maximum request occupied 7,063 bytes. Its **68,215-byte response** crosses a WebAssembly page. Reversing the batch and repeating jobs preserved records. Truncation, an invalid final slot and a trailing byte each failed without output. For browser parity retain the [B4517 precision test](32_lab.md#run-the-actual-release). I reproduced the margin for 000 over 001 moving from +6,364 to −2,048 under single precision. This review covers native forecasts only.
