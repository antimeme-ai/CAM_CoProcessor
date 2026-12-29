# Local input and output for `cam-advance lab`

One binary request and one binary response over standard streams, also in the browser. Bytes are unsigned. H means two bytes, little-endian. All lengths are in bytes. Use the complete response only after a successful exit. Invalid input or a failed check produces a nonzero exit with a diagnostic on standard error. No command in this document interfaces with equipment.

## Request

`CW01` (four ASCII bytes), operation (one byte), count (H).

- Operation 1. Predict from each of count B requests, 1–1,176. Repeats allowed.
- Operation 2. Run one pair. Count must be 1. A ID (H) followed by one B request.

A is a single-patch job in 3921–5072 or one of 7001–7096. Each B request is its ID in 3921–5072 or 6001–6024 (H), then two slots of site and new upper limit, one byte each. Site = 25 y + x with x in 0–24, y in 0–8. The limits are inclusive from the site's required depth to 16. Include only changes, in increasing site order. Fill unused slots at the end with (255,0).

## Response

Echo the entire request, replacing `CW01` with `CR01`. Follow with one 52-byte forecast per request in the same order. Nothing else follows for operation 1.

| Field | Bytes |
| --- | ---: |
| Student code, projected hybrid code, work component count | 3 |
| Manhattan distance (H), 65535 if exact | 2 |
| Number of fitting examples over the nearest ties (H), 1 if exact | 2 |
| Twelve cost sums (H) in [price order](ADVANCE.md) | 24 |
| Declarations per support, all 255 when predicted by neighbors | 21 |

For operation 2, append A and edited B (225 lower/upper byte pairs each), then 225 original B upper bytes. Append eight A trees in code order 0,1,2,4,5,6,7,8 with 8 reserved here for the privileged comparator. For each of these trees the entering support is 255. Append 21 B trees in order of entering support 1,2,4,6,8,12,16,17,32,34,64,68,96,102,128,136,192,196,204,238,255. This is also the order of the forecast's declaration counts.

### Tree

A code or B entering support (one byte), opening request (H), branch count (one byte, at most four). Each branch gives the first reading, surviving mask and second request (H), in order of increasing reading. Request zero means stop. Follow with one physical trial for each set bit of the entering support, low bit first.

### Trial

Body number (1–8), number of paid actions (0–2), terminal support, declared (0 or 1), remaining work (H), protected loss (H), optional removal (H). Follow with exactly the paid actions. An action gives the request code (H), path start site, end and sampling site, requested depth, actual reading, surviving mask, footprint length, footprint sites and 225 resulting depths. A probe has identical start and end, depth zero and no cutting footprint. A footprint can touch sites without changing their depth. Protected loss invalidates a run. At the end of the last trial require end of stream.

The evaluator joins A to B with the terminal support and the **same body**. During replay only the current prefix of the selected tree is visible to the observer. Until a reply is purchased, use the union of possible bodies, never the selected body's actual footprint or mark. A survey does not filter that union.
