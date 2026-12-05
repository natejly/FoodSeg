# Three-volume readout: sample_session2

**REHEARSAL: the reference volumes below are density-derived** (weighed mass over the handbook density of the food), **not water-displacement volumes**; `vol_truth_ml` in `three_volumes.csv` is that reference. Errors against it are errors against a quotient of two other numbers, not against a measured volume.

Amendment A3 point 6 (`docs/REAL_SESSION_PREREG.md`): **secondary, descriptive, no claim attached.** Three volumes of the SAME run of the frozen pipeline (FROZEN1 on guided, SEG on free scans) next to the reference volume of the SAMPLE sheets (weighed mass over handbook density, **not** a displacement measurement: the two real scans have no displacement volume): the **shipped gate's** volume (what the chain reported), the **forced space-carving** volume and the **plane-closing** volume with the underside correction (`eval.realsession_threevol`; every row is tied to the chain's own number by an identity check, a failing cell is flagged and left out of the summaries). Signed error = 100 (V - V_truth) / V_truth; item error = mean over the item's valid guided scans (free scans: one scan per item); the intervals resample plates (the registered percentile bootstrap) and are descriptive, not a decision interval. **Any split of these rows by item size made after the session numbers are seen is exploratory; a volume policy counts as a pre-registered secondary arm only if it was frozen and listed in a dated addendum before the first session scan (A3 point 6).**

## automatic order (sensitivity order (A3))

| scans | estimator | items | plates | mean signed error, % [95 % CI] | median absolute error, % [95 % CI] |
|---|---|---|---|---|---|
| guided | shipped gate | 2 | 1 | +8.2 | 8.2 |
| guided | forced carving | 2 | 1 | +8.2 | 8.2 |
| guided | plane closing | 2 | 1 | +3.1 | 3.5 |
| free | shipped gate | 2 | 1 | -12.1 | 12.1 |
| free | forced carving | 2 | 1 | -12.1 | 12.1 |
| free | plane closing | 2 | 1 | -20.3 | 20.3 |

* guided: 2 (scan, item) rows, 2 used; gate chose carving in 2 and plane closing in 0 of the used rows; 0 without a result or item, 0 with the readout missing, skipped or failed, 0 failing the identity check.
* free: 2 (scan, item) rows, 2 used; gate chose carving in 2 and plane closing in 0 of the used rows; 0 without a result or item, 0 with the readout missing, skipped or failed, 0 failing the identity check.

## masks-first order (primary order (A3))

| scans | estimator | items | plates | mean signed error, % [95 % CI] | median absolute error, % [95 % CI] |
|---|---|---|---|---|---|
| guided | shipped gate | 2 | 1 | +7.1 | 7.1 |
| guided | forced carving | 2 | 1 | +7.1 | 7.1 |
| guided | plane closing | 2 | 1 | +2.0 | 3.5 |
| free | shipped gate | 2 | 1 | -0.7 | 0.7 |
| free | forced carving | 2 | 1 | -0.7 | 0.7 |
| free | plane closing | 2 | 1 | -11.6 | 11.6 |

* guided: 2 (scan, item) rows, 2 used; gate chose carving in 2 and plane closing in 0 of the used rows; 0 without a result or item, 0 with the readout missing, skipped or failed, 0 failing the identity check.
* free: 2 (scan, item) rows, 2 used; gate chose carving in 2 and plane closing in 0 of the used rows; 0 without a result or item, 0 with the readout missing, skipped or failed, 0 failing the identity check.

Per-row values (the three volumes, the three signed errors, the gate's decision and depth-noise estimate, the captured item quantities): `three_volumes.csv`; every row that is not `ok` says why in its `status`.
