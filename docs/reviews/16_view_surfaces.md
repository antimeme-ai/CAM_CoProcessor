# Pair replay review · stock and readings

**One display defect resolved.** In the first preview, [paintGrid](../../scripts/pairs.html) drew the historical reading over the current depth, then drew the next sweep across those digits. On 970 → 912, body 1, Carry, A tree 0, the dwell at (12,4) reads 5. The sweep to (14,4) raises both sites to 7 for both survivors, bodies 1 and 5. The site inspector correctly said 7 while the earlier badge contained 5 and the line obscured it. A scan found 112 A records and 76 B member records where a different second endpoint left the old reading site deeper. These are stored records, before weighting by pair frequency.

I checked the repair in offline Chromium. Both circles show 7, the path clears the digits and the log retains 5 then 7. On 901 → 936, body 3, Carry, B starts at mask 102 and the same check gives current depth 5 at (12,4) after readings 4 then 5.

## Regressions worth keeping

- **Stop unfinished.** On 905 → 912, body 1, Carry, code 2003 reads 3 and leaves mask 17. In `trees.tsv`, goal 905 tree 0, bodies 1 and 5 have (work left, optional) of (21,14) and (15,32). I could not reproduce a range failure. Both previews show **15–21** and **14–32** in Tool estimate. Actual gives **21** and **14** on body 1. No second charge.
- **Restoring a possibility.** On 901 → 912, body 1, inspect B (12,2) after the first B action. Radius when known starts with 15, reads 4 on 2603 and leaves 1. Site depth is 0. Reset starts with 255, reads 4 on 2688 and leaves 17. The possible depths are exactly **0 or 4**, even though A had excluded body 5. Switching to Actual shows 0. Returning to Tool estimate restores both. I checked this by touch at 320 pixels, together with the enlarged grids and keyboard selection at both edges.
- **Paid zero.** On 901 → 912, body 2, Plan both, A (12,2) has depths 0 or 2 after the first cut. The probe reads 0 and narrows 102 to 6. B begins at 6 with zero stock. Its grid showed just the goal before the handoff.

## Independent checks

I read the [three original tables](../EXPERIENCE_RUN.md#two-goals-with-two-actions-each) and compared them to decoded data in Chromium. I enumerated endpoints and bands independently, recomputed each footprint by squared distance to the segment, and filtered whole surfaces by observed depth after each action. All 685 endpoint pairs, 720 goal bands, 4,665,600 policy tree selections, 34,680 A records and 34,560 B member records agreed. The check included 120,206 A and 107,782 B references to surviving surfaces after actions, including bodies reintroduced by forgetting.

Rendering was sampled separately. Across 324 stage and mode combinations covering all nine policies, 145,800 site labels agreed with the independently derived bounds and discrete depth sets. I also compared displayed digits, uncertainty marks, endpoint positions, action logs, masks, ranges, declarations and survey timing. No remaining discrepancy in the reviewed surfaces.
