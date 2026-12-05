# Three-volume readout: sample_session2_a8

**REHEARSAL: the reference volumes below are density-derived** (weighed mass over the handbook density of the food), **not water-displacement volumes**; `vol_truth_ml` in `three_volumes.csv` is that reference. Errors against it are errors against a quotient of two other numbers, not against a measured volume.

Amendment A3 point 6 (`docs/REAL_SESSION_PREREG.md`): **secondary, descriptive, no claim attached.** Three volumes of the SAME run of the frozen pipeline (FROZEN1 on guided, SEG on free scans) next to the reference volume of the SAMPLE sheets (weighed mass over handbook density, **not** a displacement measurement: the two real scans have no displacement volume): the **shipped gate's** volume (what the chain reported), the **forced space-carving** volume and the **plane-closing** volume with the underside correction (`eval.realsession_threevol`; every row is tied to the chain's own number by an identity check, a failing cell is flagged and left out of the summaries). Signed error = 100 (V - V_truth) / V_truth; item error = mean over the item's valid guided scans (free scans: one scan per item); the intervals resample plates (the registered percentile bootstrap) and are descriptive, not a decision interval. **Any split of these rows by item size made after the session numbers are seen is exploratory; a volume policy counts as a pre-registered secondary arm only if it was frozen and listed in a dated addendum before the first session scan (A3 point 6).** Two policies are such arms, frozen in amendment A7: **P3** (the plane-closing volume if the item's forced-carve volume is below 80 mL, otherwise the shipped gate's volume) and **P5** (the plane-closing volume if the median height of the item's points above the support is below 20 mm, otherwise the shipped gate's volume), applied by `eval.size_policy.apply` with the values the size study fitted (`results/sizepolicy/deployed_params.json`). **Status: not adopted by the development study (`docs/SIZE_POLICY.md` section 3); exploratory candidates; on the session they are descriptive secondary arms: signed and absolute error per item next to the shipped volume, no claim, no band.**

## automatic order (sensitivity order (A3))

| scans | estimator | items | plates | mean signed error, % [95 % CI] | median absolute error, % [95 % CI] |
|---|---|---|---|---|---|
| guided | shipped gate | 2 | 1 | +8.2 | 8.2 |
| guided | forced carving | 2 | 1 | +8.2 | 8.2 |
| guided | plane closing | 2 | 1 | +3.1 | 3.5 |
| guided | P3 size switch, tau = 80 mL (A7) | 2 | 1 | +8.2 | 8.2 |
| guided | P5 height switch, h = 20 mm (A7) | 2 | 1 | +8.2 | 8.2 |
| guided | E3 blend, w = 0.75 (A8) | 2 | 1 | +4.3 | 4.3 |
| guided | E4 blend, w = 0.5 (A8) | 2 | 1 | +5.6 | 5.6 |
| free | shipped gate | 2 | 1 | -12.1 | 12.1 |
| free | forced carving | 2 | 1 | -12.1 | 12.1 |
| free | plane closing | 2 | 1 | -20.3 | 20.3 |
| free | P3 size switch, tau = 80 mL (A7) | 2 | 1 | -15.3 | 15.3 |
| free | P5 height switch, h = 20 mm (A7) | 2 | 1 | -12.1 | 12.1 |
| free | E3 blend, w = 0.75 (A8) | 2 | 1 | -18.3 | 18.3 |
| free | E4 blend, w = 0.5 (A8) | 2 | 1 | -16.3 | 16.3 |

* guided: 2 (scan, item) rows, 2 used; gate chose carving in 2 and plane closing in 0 of the used rows; 0 without a result or item, 0 with the readout missing, skipped or failed, 0 failing the identity check.
* free: 2 (scan, item) rows, 2 used; gate chose carving in 2 and plane closing in 0 of the used rows; 0 without a result or item, 0 with the readout missing, skipped or failed, 0 failing the identity check.

## masks-first order (primary order (A3))

| scans | estimator | items | plates | mean signed error, % [95 % CI] | median absolute error, % [95 % CI] |
|---|---|---|---|---|---|
| guided | shipped gate | 2 | 1 | +7.1 | 7.1 |
| guided | forced carving | 2 | 1 | +7.1 | 7.1 |
| guided | plane closing | 2 | 1 | +2.0 | 3.5 |
| guided | P3 size switch, tau = 80 mL (A7) | 2 | 1 | +7.1 | 7.1 |
| guided | P5 height switch, h = 20 mm (A7) | 2 | 1 | +7.1 | 7.1 |
| guided | E3 blend, w = 0.75 (A8) | 2 | 1 | +3.2 | 3.6 |
| guided | E4 blend, w = 0.5 (A8) | 2 | 1 | +4.5 | 4.5 |
| free | shipped gate | 2 | 1 | -0.7 | 0.7 |
| free | forced carving | 2 | 1 | -0.7 | 0.7 |
| free | plane closing | 2 | 1 | -11.6 | 11.6 |
| free | P3 size switch, tau = 80 mL (A7) | 2 | 1 | -0.7 | 0.7 |
| free | P5 height switch, h = 20 mm (A7) | 2 | 1 | -0.7 | 0.7 |
| free | E3 blend, w = 0.75 (A8) | 2 | 1 | -9.0 | 9.0 |
| free | E4 blend, w = 0.5 (A8) | 2 | 1 | -6.3 | 6.3 |

* guided: 2 (scan, item) rows, 2 used; gate chose carving in 2 and plane closing in 0 of the used rows; 0 without a result or item, 0 with the readout missing, skipped or failed, 0 failing the identity check.
* free: 2 (scan, item) rows, 2 used; gate chose carving in 2 and plane closing in 0 of the used rows; 0 without a result or item, 0 with the readout missing, skipped or failed, 0 failing the identity check.

## Amendment A8: descriptive secondary arms E1 to E4 and the estimator question Q_E

`docs/REAL_SESSION_PREREG.md` A8 (the planner's text and the worker's reading): **secondary and descriptive; no claim, no band, no verdict; nothing here rescues or vetoes a registered claim.** Four arms are computed from the volumes of the same row (same scan, same matched item, same identity check) next to the registered primary arm, the shipped gate: **E1** plane closing (`plane_ml`), **E2** the forced carve (`carve_ml`), **E3** the blend log V = 0.75 log F(V_plane) + 0.25 log F(V_carve) and **E4** the blend with weight 0.5 (the geometric mean), F(v) = max(v, 1 mL). **E5 and E6 (blends with the silhouette-vote carve) are not computed** (worker's reading, point 7). Item error = mean over the item's valid guided scans (free scans: one scan per item); the intervals resample plates (the registered percentile bootstrap: a companion interval, not the t interval that decides the claims). Paired difference = abs(item error of the arm) - abs(item error of the registered arm) over the items that have both: **negative = the arm is closer to the measured volume than the registered arm**. Q_E: mean of abs(E1) - abs(E2) over the items: interval above 0 = "the carve is closer", below 0 = "plane closing is closer", else "not separable in this session"; a row is the **Q_E read-out** only for the guided scans in the primary order (A3), every other row is descriptive.

### A8, automatic order (sensitivity order (A3))

| scans | arm | items | plates | mean signed error, % [95 % CI] | median absolute error, % [95 % CI] | paired difference of absolute errors, arm minus registered arm, points [95 % CI] |
|---|---|---|---|---|---|---|
| guided | registered arm: shipped gate | 2 | 1 | +8.2 | 8.2 | reference |
| guided | E1 plane closing | 2 | 1 | +3.1 | 3.5 | -4.7 |
| guided | E2 forced carve | 2 | 1 | +8.2 | 8.2 | +0.0 |
| guided | E3 blend, w = 0.75 | 2 | 1 | +4.3 | 4.3 | -3.9 |
| guided | E4 blend, w = 0.5 | 2 | 1 | +5.6 | 5.6 | -2.6 |
| free | registered arm: shipped gate | 2 | 1 | -12.1 | 12.1 | reference |
| free | E1 plane closing | 2 | 1 | -20.3 | 20.3 | +8.2 |
| free | E2 forced carve | 2 | 1 | -12.1 | 12.1 | +0.0 |
| free | E3 blend, w = 0.75 | 2 | 1 | -18.3 | 18.3 | +6.2 |
| free | E4 blend, w = 0.5 | 2 | 1 | -16.3 | 16.3 | +4.2 |

Used rows without a value for the arm (a missing forced-carve or plane-closing volume: left out of the arms that need it, never filled in): guided: registered 0, E1 0, E2 0, E3 0, E4 0; free: registered 0, E1 0, E2 0, E3 0, E4 0.

Estimator question Q_E (plane closing E1 against the forced carve E2; the mean signed errors are those of the arm table):

| scans | items | plates | mean signed error E1, % [95 % CI] | mean signed error E2, % [95 % CI] | mean of abs(E1) - abs(E2), points [95 % CI] | outcome |
|---|---|---|---|---|---|---|
| guided (descriptive) | 2 | 1 | +3.1 | +8.2 | -4.7 | not estimable (fewer than 2 plates) |
| free (descriptive) | 2 | 1 | -20.3 | -12.1 | +8.2 | not estimable (fewer than 2 plates) |

Scan-level effect, automatic order: the mean over each scan's items of the signed error, %

| scan | plate | mode | items | registered arm: shipped gate | E1 plane closing | E2 forced carve | E3 blend, w = 0.75 | E4 blend, w = 0.5 |
|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | P01 | guided | 2 | +8.2 | +3.1 | +8.2 | +4.3 | +5.6 |
| 20261017_213105_scan | P01 | free | 2 | -12.1 | -20.3 | -12.1 | -18.3 | -16.3 |

Spread of those means (sample standard deviation, points; n/a below two units):

| spread | units | registered arm: shipped gate | E1 plane closing | E2 forced carve | E3 blend, w = 0.75 | E4 blend, w = 0.5 |
|---|---|---|---|---|---|---|
| between scans, all used scans | 2 | 14.3 | 16.5 | 14.3 | 16.0 | 15.5 |
| between scans, guided | 1 | n/a | n/a | n/a | n/a | n/a |
| between scans, free | 1 | n/a | n/a | n/a | n/a | n/a |
| between plates, guided (plate mean of the item errors) | 1 | n/a | n/a | n/a | n/a | n/a |
| between plates, free (plate mean of the item errors) | 1 | n/a | n/a | n/a | n/a | n/a |

### A8, masks-first order (primary order (A3))

| scans | arm | items | plates | mean signed error, % [95 % CI] | median absolute error, % [95 % CI] | paired difference of absolute errors, arm minus registered arm, points [95 % CI] |
|---|---|---|---|---|---|---|
| guided | registered arm: shipped gate | 2 | 1 | +7.1 | 7.1 | reference |
| guided | E1 plane closing | 2 | 1 | +2.0 | 3.5 | -3.6 |
| guided | E2 forced carve | 2 | 1 | +7.1 | 7.1 | +0.0 |
| guided | E3 blend, w = 0.75 | 2 | 1 | +3.2 | 3.6 | -3.5 |
| guided | E4 blend, w = 0.5 | 2 | 1 | +4.5 | 4.5 | -2.6 |
| free | registered arm: shipped gate | 2 | 1 | -0.7 | 0.7 | reference |
| free | E1 plane closing | 2 | 1 | -11.6 | 11.6 | +10.9 |
| free | E2 forced carve | 2 | 1 | -0.7 | 0.7 | +0.0 |
| free | E3 blend, w = 0.75 | 2 | 1 | -9.0 | 9.0 | +8.3 |
| free | E4 blend, w = 0.5 | 2 | 1 | -6.3 | 6.3 | +5.6 |

Used rows without a value for the arm (a missing forced-carve or plane-closing volume: left out of the arms that need it, never filled in): guided: registered 0, E1 0, E2 0, E3 0, E4 0; free: registered 0, E1 0, E2 0, E3 0, E4 0.

Estimator question Q_E (plane closing E1 against the forced carve E2; the mean signed errors are those of the arm table):

| scans | items | plates | mean signed error E1, % [95 % CI] | mean signed error E2, % [95 % CI] | mean of abs(E1) - abs(E2), points [95 % CI] | outcome |
|---|---|---|---|---|---|---|
| guided (**Q_E read-out**) | 2 | 1 | +2.0 | +7.1 | -3.6 | not estimable (fewer than 2 plates) |
| free (descriptive) | 2 | 1 | -11.6 | -0.7 | +10.9 | not estimable (fewer than 2 plates) |

Scan-level effect, masks-first order: the mean over each scan's items of the signed error, %

| scan | plate | mode | items | registered arm: shipped gate | E1 plane closing | E2 forced carve | E3 blend, w = 0.75 | E4 blend, w = 0.5 |
|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | P01 | guided | 2 | +7.1 | +2.0 | +7.1 | +3.2 | +4.5 |
| 20261017_213105_scan | P01 | free | 2 | -0.7 | -11.6 | -0.7 | -9.0 | -6.3 |

Spread of those means (sample standard deviation, points; n/a below two units):

| spread | units | registered arm: shipped gate | E1 plane closing | E2 forced carve | E3 blend, w = 0.75 | E4 blend, w = 0.5 |
|---|---|---|---|---|---|---|
| between scans, all used scans | 2 | 5.5 | 9.6 | 5.5 | 8.7 | 7.6 |
| between scans, guided | 1 | n/a | n/a | n/a | n/a | n/a |
| between scans, free | 1 | n/a | n/a | n/a | n/a | n/a |
| between plates, guided (plate mean of the item errors) | 1 | n/a | n/a | n/a | n/a | n/a |
| between plates, free (plate mean of the item errors) | 1 | n/a | n/a | n/a | n/a | n/a |

Per-item values (item error of the registered arm and of E1 to E4): `a8_arms_items.csv`; per-scan means: `a8_arms_scans.csv`; per-row values (the arms' volumes and signed errors of every scan and item): the columns `e1_ml` to `abs_err_e4_pct` of `three_volumes.csv`.

Per-row values (the three volumes, the three signed errors, the gate's decision and depth-noise estimate, the captured item quantities): `three_volumes.csv`; every row that is not `ok` says why in its `status`.
