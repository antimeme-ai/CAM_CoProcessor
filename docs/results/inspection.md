# What can we connect to an inspection?

**The archive supports no verified trace-to-part join in this audit.** In [record 9101](../../papers/manifests/09_measurement.tsv), the first Box first-article result refers to serial 13. Trace numbers start at 1. Pairing by position would silently attach different identifiers to the same part. Even equal numerals need an independent crosswalk.

The [reader](../../scripts/inspection.py) found 20 distinct MTConnect trace numbers per component and six QIF 2.1 documents. It counted 4,229 characteristic readings in 118 measurement results. PASS and FAIL below count literal characteristic statuses. They cannot establish how many parts passed inspection.

| Part | Stage | Results | Actual components | Serials | PASS | FAIL | Unmatched trace numbers |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Box | First article | 19 | 19 | 19 | 852 | 3 | 1 |
| Box | Incoming | 19 | 19 | 18 | 892 | 1 | 1, 20 |
| Cover | First article | 20 | 20 | 20 | 559 | 1 | None |
| Cover | Incoming | 20 | 20 | 19 | 541 | 0 | 20 |
| Plate | First article | 20 | 21 | 20 | 662 | 98 | None |
| Plate | Incoming | 20 | 20 | 19 | 569 | 51 | 20 |

The last column compares trace ordinals against candidate numbers from serials in each document. First-article serials are decimal strings, beginning 13, 7, 4 and 9 for Box. Incoming labels embed digits after an A between underscores. An unmatched number can reflect missing evidence or a different numbering scheme. A repeated candidate or one within a multi-component result is marked ambiguous. No candidate becomes a connection.

## Three checks on identity

- **Plate first article.** My [plan review](../reviews/02_plan_body.md) originally classified component 157 as unreferenced. The archive test failed. I had read only the first reference per result. Lines 1188–1191 of the Plate first-article QIF list 156 and 157 together for result 117. Component 156 carries serial 1 and 157 lacks a serial. Keep both references and flag 1 as ambiguous. Count the result's readings once. All 21 components have references.
- **Box incoming.** Result 219 refers to component 4. Its 47 readings cover 15 item IDs, with eight readings each for items 62 and 68. Keying readings by item would discard 32 observations. The other incoming documents also define component 4. All IDs have document scope. Box result 1605 refers to component 1529 even though that component has no serial.
- **Cover incoming.** Result 612 references component 558. Characteristic actual 572 says PASS. Its item 571 declares one feature ID and supplies none. The observed feature path goes through feature actual 565 to feature item 19. Keep the missing intended association unresolved. This was the sole count mismatch on the three inspected reference lists. The [schema study](../../papers/frumentarii/09_measurement.md) records the separate validation failure.

The incoming files name millimeters and degrees under FileUnits. The first-article files omit that element. I found no explicit uncertainty element in these six documents. This audit reads identities, reference lists and statuses only. It makes no dimensional or uncertainty estimates and performs no full schema validation.

## Reproduce

Run the [synthetic tests](../../tests/test_inspection.py) without any archive. For the last two commands restore 9101 separately. The reader verifies the ledger size and SHA-256, streams the archive and reads only QIF payloads and member names. These checks are deterministic and require no seed.

```sh
python3 -m unittest -v tests.test_inspection
CHECK_9101=1 python3 -m unittest -v tests.test_inspection
python3 -m scripts.inspection
```
