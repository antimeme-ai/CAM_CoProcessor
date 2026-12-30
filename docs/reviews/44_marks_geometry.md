# 44 · Drawing identity and geometric controls

**Accept the [revised plan](../MARKS_PLAN.md).** I checked the indices, permissions and neighbors from the drawings alone. No new replies or labels entered these tests.

## Protect the identities

- The 12,481 IDs are distinct. Ordinary shapes span 140508–262979 with gaps. Truncating to 16 bits causes 756 collisions, including 10408 with 141480. Controls 30000 and 34319 refer to base drawings 141696 and 262871 respectively. Sort the 1,080 held base drawings before assigning controls.
- Give the two-radius matrices one ordering shared by every stage. A convenient numbering is 0–75 by representative index, then 76–78 for Plus, Near and Far. Link [shape](../../papers/frumentarii/33_stencils.md) clusters by their minimum retained stencil. Recover paths from actual bands. The [rotation witness](43_marks_geometry.md) is 10140 versus 12381. The cap-limited example is 10195.
- Preserve the original drawing beside its reduced version. Compute the 98 entries and appended bit from the reduced one. The two-dwell bit searches **all** legal centers, including those absent from the seven-path menu. Test a squared separation of two or four and the two wide cap and marker tests together.

## Distinguish lookup from nearest neighbors

Use signed integers for differences and 64-bit weighted sums. The upper bound for fitting sums is 2 × 89,856 × 768 × 16 = 2,208,301,056, exceeding signed 32 bits. With fitting groups of one through four matrices, per-drawing weights are 156, 78, 52 and 39. Shape groups of one or two stencils get 32 and 16.

- Use 16 times the Hamming count plus the absolute demand and cap differences in depth units. For 11128 the minimum is 32. Two relation drawings 11480 and 11481 tie with 28 shape drawings. Their combined mass is 2 × 156 + 21 × 32 + 7 × 16 = 1,096. Give only row 11480 a unit score. Its mean must be 156/1,096. Weight each matching fitting row once even when many rows share a key. At 141696 those same 28 shapes tie at zero distance.
- K, 98 and 98 plus the bit have 1,430, 324 and 412 distinct fitting keys. Their exact coverage of held relation drawings is 0, 388 and 344 out of 448. All three cover every held shape drawing. Require all-tie handling for K on 126 held relation drawings with multiple equally near distinct keys. Fourteen span both panels.
- All [three unseen patterns](../../papers/frumentarii/35_unseen_relations.md) tie at distance one. Narrow 001110, 110010 and 110011 have 5, 5 and 4 candidates. Most-significant-first ordering chooses 000110, 010010 and 010011. No wide miss occurs.

## Score the choices on the inputs available

Keep the 88 equal-K tips among 448 relation edges and the 36 equal-K orientations among 2,700 shape edges. In particular 143964 and 143976 share K, while entries 8, 11 and 14 of the 98-vector are (0,0,0) and (3,4,5). Across held shapes, 54 keys covering 324 drawings mix 98-vectors and 162 keys covering 972 drawings span groups. Optimize one code per K across the panel for the stated weighting. Keep that assignment in subgroup reports. Its ceiling applies only to methods using K alone.
