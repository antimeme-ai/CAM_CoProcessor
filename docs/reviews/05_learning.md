# Intervention plan review · Training and inference

## 1 · Outcome totals cannot identify a tree

[Plan §§3 and 6](../INTERVENTION_PLAN.md) require exact continuation agreement. The initial audit fields only established totals. Revised §7 closes the gap with a winning code and packed per-body records on the evaluator side. Compare every word, including second readings. Require a common second code for all bodies sharing a first reading. Keep this information out of offers.

**Test.** Use fitting family 1 with T = 6, e = s = 0, B center at 1 and history 3 readings (3,0). The known body has radius 1, gain 2 and zero loss. Force a depth-2 dwell at (20,4), which finishes B. Final depth-9 dwells at (12,3) and (11,4) both finish A, read 6 and spend 24 optional units on A. The first wins the row-major tie. Substituting the other changes stock and must fail the tree check despite equal aggregate scores.

## 2 · Keep samples and gradients comparable

- Revised §7 separates state, uniform representative, strict pair and permutation draws. Compare the entire state sequence across arms and representative sequence across all scalar arms. An all-tied state between two strict states must leave later shared draws unchanged.
- For declaration counts (0,0,1,2), the strict level pairs (0,1), (0,2), (1,2) have masses 2/5, 2/5 and 1/5. For a strict pair with identical feature rows require loss log 2 and zero net parameter gradient. A tied label pair contributes zero loss. A batch with one strict pair and 127 all-tied draws divides by 128. Check finite softplus and gradients for score gaps ±1000.
- Give one candidate three branches of sizes 4,2,2. With zero predictions and only the first target coordinate of the largest branch equal to one, auxiliary loss before batch reduction is 1/24. The first output bias derivative is −1/12. Split that branch into two identical halves and require unchanged loss and gradient. This catches averaging rows and squaring a mean target.
- Hold teacher outputs fixed through finite differences. After one Adam step require the new teacher to equal 0.99 times its initial copy plus 0.01 times the updated encoder, including biases. Frozen must stay byte-identical. Count both unchanged permutation indices and unchanged bundle contents. A swapped pair of equal bundles breaks no association.

## 3 · Test the exported decision

The four scorer layers contain 156 + 528 + 100 + 5 = **789** binary64 values, 6,312 payload bytes or 6,320 bytes including the header. Exclude the 300 auxiliary parameters and teacher. Mutate labels and branch arrays after fitting. Rescoring a fixed public offer must produce identical orders.

Revised §7 specifies ties-to-even on score × 100,000,000. Compare these keys directly. Bias-only scores ±1/512 and ±3/512 must produce keys ±195312 and ±585938. Test adjacent representable scores, repeated candidates at batch tails and reversed rows. Quantization alone cannot guarantee agreement near a boundary. Check the actual shortlist. A late nonfinite prediction must trigger progress fallback for the entire affected model, including its earlier trials.
