# Code review · Signed stock changes

Reviewed the [reader, fit, score and bootstrap](../../scripts/machineplan.py) and ran the fourteen original [tests](../../tests/test_machineplan.py). The archived data have already been inspected for split and label issues. This comparison checks scalar prediction conditional on supplied actions.

- The reader starts with the blank and advances through paired reports and meshes. It converts vertices to binary64 before multiplication. The volume is signed and the sign tolerance applies to the flag alone. Mesh closure and consistent winding are assumptions of the integral. The source audit addresses both independently of the scalar fit.
- Tool codes are interned in numeric part order over the archive. They are categorical equality labels only. Reordering the vocabulary would merely permute the dictionary keys. Do not treat these codes as ordinal magnitudes or reuse them across archives without a common vocabulary.
- The seven subtype counts describe the entire part. They are confined to partition and resampling. The fit receives training labels, the prior volume belongs to the preceding state and a changed future label cannot change the current prediction. An unseen pair uses the median of training fractions in the same subtype. The fallback stays in the prediction's units.
- The bootstrap resamples whole group totals together with their row counts. This preserves the operation-weighted estimand. Part-weighted error is shown separately. No finding requires changing this implementation for the pinned archive.

The finite-volume input is a simulator privilege. A smaller scalar error cannot locate a gouge, establish feasibility of the next action or replace measurement.
