# Advance review · Which effect can the learner see?

**Keep the new blank questions.** The original [mixed prediction](../../papers/frumentarii/23_representation.md#a-prediction-with-two-independent-controls) misses an entire class of useful decisions. The amended [design](../ADVANCE.md#what-would-prediction-add) can test both effects. A benefit from predicting the opportunity on a blank alone would still leave the value of conditioning on a reading open. I used the reserved [development quartet](../../papers/frumentarii/22_unseen.md#a-four-way-intervention-to-check-by-hand) and algebra only.

## Where the interaction vanishes

On disconnected patches, fix a second path. If both alternative openings can still finish using that path, both must have worked the other patch. No member is complete. For a common first reading the surviving group is identical. Every second footprint is fresh, so both admission and useful gain agree across openings within each sibling. **The mixed target is zero.** A nonzero target here requires at least one path assignment incapable of finishing. This can still teach geometry. It cannot by itself demonstrate prediction of the difference between two viable ways to finish.

There is another exact null. For gain numerator 3 the [law](../../src/geometry.rs) leaves each covered site at the greater of its old depth and request minus loss. The old surface already respects the limits. In strong-only groups such as 17 and 34, admission at a fixed second path therefore ignores which opening occurred, unless a group already completed. Test zero mixed admission in this case. Useful gains can differ.

## A direct test of the reading

Compare (tail, center) minus (center, center) on support 6. Use vertical sweeps through rows 3 to 5 at x = 12 and 20, respectively. Total required work is 12. On the blank, request 5 would reach 4 or 3. It exceeds the common minimum limit 3, so the original first-depth sampler can never ask it. Yet at x = 12 moving the cap removes that opportunity. Its admission and normalized gain differences are (1, 1/2). At x = 20 they are (0, 0). A goal-only answer cannot fit both. Use the two distinct openings for this check, even on draws where the later path repeats the first.

Now open at 4 and ask about depth 5 at x = 12. Subtract the x = 20 opening's sibling difference from the x = 12 opening's. Keep both readings with mass 1/2 each.

| Reading | Body | Repeat depth | Fresh depth | Mixed admission | Mixed gain |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 3 | 4 | 3 | 1 | 1/6 |
| 3 | 2 | 4 | 4 | 0 | −1/2 |

At 2, the repeat can gain two units on the loose patch. The fresh contact gains six on either sibling. At 3, the repeat adds nothing useful. The fresh contact gains six only on the loose patch. A forecast blind to the reading has minimum **summed** mean squared error 1/4 + 1/9 = 13/36 on these two raw coordinates before normalization. Test the identical supervised examples with only the predictor's reading input blanked. Supply the original support 6 in both branches. A posterior, branch index or mass must never change this prediction. A learned target can discard the distinction, so report both target and predictor variation across readings at fixed question. Require a gain over this control and blank-only Joint before crediting conditional prediction.

## Shortcuts and training balance

- Every single-cap edge changes only one of **three fixed pairs** of upper-band inputs. Even the first layer can encode the edit as one of three vector directions with sign and scale. Sorting the bands destroys all three. Keep the amended control that retains values at sites varying within fitting siblings and sorts the remaining bands. It needs no sibling at inference. Only the fully sorted control must have identical sibling scores.
- For one fixed opening, path, group and depth, the raw gain difference is the admission difference multiplied by the useful gain if allowed. The siblings share the same lower map and surface. The teacher can ignore gain entirely. Retain the admission-only control. A sign shuffle preserves all event magnitudes while making alignment inconsistent. Its expected squared loss is the sum of both squared norms in mean-square units. With zero means and decorrelated coordinates the stated spread penalty then favors standard deviation near 0.5. Perfect alignment admits unit spread. Beating the shuffle alone cannot identify the mechanism.
- Give each blank question weight 1/4 and the mixed readings together 1/2. Compute spread and fitting scales separately by type. The odd target encoder maps zero to zero. If nonzero mass is π, unit spread needs conditional RMS at least 1/√π. Report weighted nonzero mass, null residuals and dispersion for each type and topology. Retain all draws. Reuse first surfaces across questions. The bound is 4,596 draws × 2 stages × 2 paths × 2 siblings × 8 bodies × 16 depths = 4,706,304 member tests.
- Pair starts, draw order, optimizer steps and tuning allowances across objectives. Fix the primary mixture before comparison. Charge all additional simulation and report equal-CPU Direct separately. Never let a label, support, path, reading, sibling ordering or batch statistic enter the exported single-goal call.

## A positive swap can be free

Take two hypothetical goals with code scores (9, 8) and (8, 8), each summed over the same A population. Choosing 1 then 2 beats swapping by 1/2 per goal. Code 1 alone ties both optima. In addition to strict tree and opening edges, subtract the **best common code's sum** from the separate best sums on the edge. Repeat with the emitted codes in place of the separate best. The first difference measures where the dictionary rewards a change. The second measures whether the student earned it. Keep the messages fixed over A, include negative differences and separate an empty opportunity set from failure to exploit one.
