# 0068 · A differentiable claim

The initial tests failed on the missing network. Once implemented, independent finite differences through the trained maps passed. A pairwise gradient-sum assertion required literal zero. Its error was 4.34 × 10⁻¹⁹, so use an absolute tolerance of 10⁻¹⁶ for this floating sum. All-tie outputs and gradients, masks and integer comparisons retain exact equality.

A [separate review](../docs/reviews/23_network.md) found an unsigned orientation bit could multiply a label by 255. Reproduced on the original code. Convert flags to signed values before arithmetic. Sampling already used signed integers. Ten tests passed after the change. The review found agreement on 58 objectives, 1,224 numerical derivatives, 144 alternate orientation arrays and 70 constant cases. A spread penalty can have zero gradient under complete collapse. Preserve spectra and null-case outputs.

The fitting tests then failed on the unimplemented rounds. Five cases now cover setting selection over complete groups, CPU step count, Adam continuation, the scoring boundary, injected nonfinite weights, price labels and conditional diagnostic variance. Keep the saved scoring and tuning paths separate before initiating any real trajectory.
