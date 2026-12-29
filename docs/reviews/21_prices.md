# Which prices change a choice?

I checked [the price calculation](../../scripts/advance/data.py) and [the dictionary](../../scripts/advance/prices.py) on development, earlier, fitting and tuning banks only. I took the body groups and declarations directly from the member traces. To evaluate an assignment, sum the chosen A declaration count and the B declarations available on each resulting group. This avoids using the implementation's compressed price coordinates in the reference calculation.

## Row and arithmetic corrections

- The seven-row fit ended with row 3 inactive. Extending it originally seeded **both 3 and 7**, changing the identity of the new code. The revised nested start leaves 3 inactive and adds only 7. The 52 moved assignments go to 7, preserving earlier assignments on ties. The independent eight-row start now gives the same final sums and counts. The nested start wins the objective tie as specified.
- With 256 equidistant neighbors each carrying an unsigned byte cost of one, the old matrix product returned zero. Widening before multiplication gives the correct numerator 256. The actual bank already supplied signed 64-bit costs. The five numerical tests passed after these changes.

## Check against actual choices

For every A in those four banks I compared selected partitions under the published prices, the pooled mean and 64 synthetic integer price vectors with denominators up to one million. I ranked the plans directly by total declarations, A passes, work left, actions, optional removal and the five commands. Selections, inactive rows and projections agreed. Maximizing directly over the member totals also gave the same unrestricted primary value on every pair. The old fitting fold reproduced every published [integer sum](../../papers/frumentarii/19_prices.md#a-seven-message-encoder).

Using exact group means and the member totals gave the same initialization, assignments, updates and tie counts for all three fits.

| Fitting run | Goals assigned by numeric code | Objective excluding the singleton constant |
| --- | --- | ---: |
| Seven | 224, 93, 864, 0, 96, 192, 63 | 1,664,613 |
| Either eight-row start | 224, 93, 812, 0, 96, 192, 63, 52 | 1,665,237 |

The seven active codes in the larger table recover **9,234,645 declarations** on fitting, equal to the sum of all individual pair maxima. Removing just row 7 costs 624 declarations, twelve on each of 52 goals. This is sensitivity to the fitted table. It gives no minimum code count for another table. Of the 1,532 fitting Bs, 1,220 have one best code and 312 have two. Judging an emitted code by equality to a single training label can mark a valid decision wrong.

Both nearest-neighbor projections matched direct averaging of tied candidates on all tuning goals. Full arrays had unique neighbors. The footprint representation tied on 312 tuning goals, with up to 17 neighbors.

## File boundary

Changing D from 1 to 0 at B 2193 mask 6 originally raised the joint cost from 2 to 3 without a loader error. The revised loader rejects that change, a first command of 999999, and either missing member or opening tables.

Counts of openings and global maximum D per partition alone cannot verify the opening relation. Deleting the last development row, goal 8002, opening 4687, partition 14337160, preserves both. Removing opening 3317's fully identifying option on 901 leaves the maximum available through 4002 but drops a canonical choice. Both omissions could pass the first consistency check. The revised loader requires each goal's opening option count from the exporter and locates every canonical choice under its own opening. It rejected both deletions, a third deletion on opening 2003, and an impossible first reading of 16 on 901 under support 1. Removing the 3317 option still failed when I changed the count to match the shortened file.

I independently checked all 133,623 opening classes and 1,670,800 rows in the four original banks. Each canonical choice occurs under its own opening. Every terminal block refines the first reading. The choices form a full Cartesian product across first readings, and changing one local choice changes D independently of choices elsewhere. All 1,053,033 first readings, including zero padding, match the fresh-stock law. The regenerated banks preserve the original A, B, opening and member tables byte for byte. All prior effort fields agree and every new option count matches the corresponding rows. The loader checks relations between records. Full physical validation, including mandatory finish, still belongs to the [export and replay checks](20_trials.md).
