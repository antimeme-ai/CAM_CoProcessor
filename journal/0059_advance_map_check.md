# 0059 · Independent reconstruction of the grids

The first Python integration test could not find a `cam-advance` binary. The new `bands` command now passes all four cases. A review discovered that deleting (12,2) from the lowered goal 7001 or an optional site (12,3) from 8003 could pass. I reproduced both false passes before switching to complete grid comparison and checking the challenge metadata. Both deletions now fail.

[Independent reconstruction](../docs/reviews/19_advance_bands.md) agreed on 4,815 grids, every field and all 2,166,750 band bytes. No full-grid collisions occurred. Checks of components alone recover the predicted 83 partial matches after the development reservation. A failed write can leave a partial directory. Only consume completed outputs. Keep the two original files at SHA-256 `762aa8170896605958bdfd79c1801e31f36710bf7a8ea91783ddae7f510f4002` for bands and `94bd0d4b05dfdfb9eda140e7974b469ba240ba4703d61cc5c862e641d56d4d95` for order and metadata.
