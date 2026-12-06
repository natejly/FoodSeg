# Amendment A9, the support under the food: REHEARSAL: sample session, two weighed real scans

**REHEARSAL: the reference volumes are density-derived** (weighed mass over handbook density), **not water-displacement volumes**.

`docs/REAL_SESSION_PREREG.md` A9 and A9.1 (the planner's text and the worker's reading): **descriptive; no claim, no band, no verdict; nothing here rescues or vetoes a registered claim.** Masks-first order only (the registered primary order): the automatic order is not computed (its cell starts from SAM 3 dumps that exist only on the cluster). Every number is a re-run of the stage's own cell on the saved masks of the automatic run with the base plane shifted (`eval.covgap_support.base_shift`); a cell enters only if its run at shift 0 reproduces the readout rows (identity gate, rel 1e-3). (a) base height = the median height of the fitted dish surface under the item above the fused table plane (mm); (b) flag = the base equals the fit's floor `DISH_MIN_M` = 5 mm (a constant of the model, not a height measured under the food); (c) slope = (V(+1) - V(-1)) / 2 in mL per mm of base height RAISED (negative: a higher base gives a smaller volume); (d) **distance from the orbit centre, the proxy for the plate centre** (the camera's mean aim, no plate outline is fitted; it is as good as the aim, a few cm).

## (a) to (d) per scored item (4 rows, 4 computed)

| scan | plate | mode | item | pipeline item | kind of base | (a) base used, mm | (b) at the fit's floor | band median, mm | floor active | (d) distance from the orbit centre (proxy for the plate centre), mm | slope E1, mL/mm | slope E2, mL/mm | slope E1, % of truth/mm | slope E2, % of truth/mm | note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | P01 | guided | P01a kiwi | mango | flat | 6.26 | no | 12.30 | yes | 39 | -2.46 | -3.18 | -2.72 | -3.51 |  |
| 20261017_212836_scan | P01 | guided | P01b sweet potato | sweet potato | flat | 5.43 | no | 12.30 | yes | 27 | -4.65 | -5.41 | -1.84 | -2.14 |  |
| 20261017_213105_scan | P02 | free | P02a kiwi | mango | flat | 5.00 | yes | 5.43 | yes | 56 | -2.42 | -3.24 | -2.68 | -3.58 |  |
| 20261017_213105_scan | P02 | free | P02b sweet potato | sweet potato | flat | 5.00 | yes | 5.43 | yes | 30 | -5.03 | -6.78 | -1.99 | -2.69 |  |

One millimetre of base height changes E1 plane closing by -2.72 to -1.84 % of the reference volume (median -2.34, 4 items).

One millimetre of base height changes E2 forced carve by -3.58 to -2.14 % of the reference volume (median -3.10, 4 items).

Items at the fit's floor (b): 2 of 4.

## Cells (identity gate: the run at shift 0 against the readout rows)

| scan | arm | plate | mode | scored items | identity | largest relative difference | note |
|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | FROZEN1 | P01 | guided | 2 | ok | 3.71e-09 |  |
| 20261017_213105_scan | SEG | P02 | free | 2 | ok | 5.46e-09 |  |

## (e) the support error, (f) E1s to E4s, (g) Q_E for E1s against E2s (with `plate_floor.csv`)

Measured height of each plate (mm): P02 0. **No line for: P01** (their items get no (e) to (g)).

| scan | plate | item | pipeline item | base used, mm | measured, mm | (e) support error, mm | shift, mm | E1 | E1s | E2 | E2s | E3s | E4s | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | P01 | P01a kiwi | mango | 6.26 | n/a | n/a | n/a | 95.4 (+5.4 %) | n/a (n/a %) | 100.6 (+11.2 %) | n/a (n/a %) | n/a (n/a %) | n/a (n/a %) | not computed: no line for plate P01 in plate_floor.csv |
| 20261017_212836_scan | P01 | P01b sweet potato | sweet potato | 5.43 | n/a | n/a | n/a | 248.3 (-1.5 %) | n/a (n/a %) | 259.5 (+3.0 %) | n/a (n/a %) | n/a (n/a %) | n/a (n/a %) | not computed: no line for plate P01 in plate_floor.csv |
| 20261017_213105_scan | P02 | P02a kiwi | mango | 5.00 | 0.00 | +5.00 | -5.000 | 80.3 (-11.2 %) | 92.8 (+2.5 %) | 90.3 (-0.3 %) | 106.6 (+17.8 %) | 96.0 (+6.1 %) | 99.4 (+9.9 %) | ok |
| 20261017_213105_scan | P02 | P02b sweet potato | sweet potato | 5.00 | 0.00 | +5.00 | -5.000 | 221.7 (-12.0 %) | 246.8 (-2.1 %) | 249.2 (-1.1 %) | 283.0 (+12.3 %) | 255.4 (+1.4 %) | 264.3 (+4.9 %) | ok |

Volumes in mL with the signed error against the reference in brackets; E1 and E2 are the readout's (the base the pipeline used), E1s to E4s the runs with the base at the measured height.

### The A8 tables on the measured-support items, with the measured support (E1s to E4s: the A8 functions applied to the substituted rows, their labels with an s)

#### A8 tables, masks-first order (primary order (A3))

| scans | arm | items | plates | mean signed error, % [95 % CI] | median absolute error, % [95 % CI] | paired difference of absolute errors, arm minus registered arm, points [95 % CI] |
|---|---|---|---|---|---|---|
| guided | registered arm: shipped gate | 0 | 0 | n/a | n/a | reference |
| guided | E1s plane closing | 0 | 0 | n/a | n/a | n/a |
| guided | E2s forced carve | 0 | 0 | n/a | n/a | n/a |
| guided | E3s blend, w = 0.75 | 0 | 0 | n/a | n/a | n/a |
| guided | E4s blend, w = 0.5 | 0 | 0 | n/a | n/a | n/a |
| free | registered arm: shipped gate | 2 | 1 | -0.7 | 0.7 | reference |
| free | E1s plane closing | 2 | 1 | +0.2 | 2.3 | +1.6 |
| free | E2s forced carve | 2 | 1 | +15.0 | 15.0 | +14.3 |
| free | E3s blend, w = 0.75 | 2 | 1 | +3.7 | 3.7 | +3.0 |
| free | E4s blend, w = 0.5 | 2 | 1 | +7.4 | 7.4 | +6.7 |

Used rows without a value for the arm (a missing forced-carve or plane-closing volume: left out of the arms that need it, never filled in): guided: registered 0, E1s 0, E2s 0, E3s 0, E4s 0; free: registered 0, E1s 0, E2s 0, E3s 0, E4s 0.

Estimator question Q_E (plane closing E1s against the forced carve E2s; the mean signed errors are those of the arm table):

| scans | items | plates | mean signed error E1s, % [95 % CI] | mean signed error E2s, % [95 % CI] | mean of abs(E1s) - abs(E2s), points [95 % CI] | outcome |
|---|---|---|---|---|---|---|
| guided (**Q_E read-out**) | 0 | 0 | n/a | n/a | n/a | no scored items |
| free (descriptive) | 2 | 1 | +0.2 | +15.0 | -12.8 | not estimable (fewer than 2 plates) |

Scan-level effect, masks-first order: the mean over each scan's items of the signed error, %

| scan | plate | mode | items | registered arm: shipped gate | E1s plane closing | E2s forced carve | E3s blend, w = 0.75 | E4s blend, w = 0.5 |
|---|---|---|---|---|---|---|---|---|
| 20261017_213105_scan | P02 | free | 2 | -0.7 | +0.2 | +15.0 | +3.7 | +7.4 |

Spread of those means (sample standard deviation, points; n/a below two units):

| spread | units | registered arm: shipped gate | E1s plane closing | E2s forced carve | E3s blend, w = 0.75 | E4s blend, w = 0.5 |
|---|---|---|---|---|---|---|
| between scans, all used scans | 1 | n/a | n/a | n/a | n/a | n/a |
| between scans, guided | 0 | n/a | n/a | n/a | n/a | n/a |
| between scans, free | 1 | n/a | n/a | n/a | n/a | n/a |
| between plates, guided (plate mean of the item errors) | 0 | n/a | n/a | n/a | n/a | n/a |
| between plates, free (plate mean of the item errors) | 1 | n/a | n/a | n/a | n/a | n/a |

### The same items at the base the pipeline used (E1 to E4 of A8)

#### A8 tables, masks-first order (primary order (A3))

| scans | arm | items | plates | mean signed error, % [95 % CI] | median absolute error, % [95 % CI] | paired difference of absolute errors, arm minus registered arm, points [95 % CI] |
|---|---|---|---|---|---|---|
| guided | registered arm: shipped gate | 0 | 0 | n/a | n/a | reference |
| guided | E1 plane closing | 0 | 0 | n/a | n/a | n/a |
| guided | E2 forced carve | 0 | 0 | n/a | n/a | n/a |
| guided | E3 blend, w = 0.75 | 0 | 0 | n/a | n/a | n/a |
| guided | E4 blend, w = 0.5 | 0 | 0 | n/a | n/a | n/a |
| free | registered arm: shipped gate | 2 | 1 | -0.7 | 0.7 | reference |
| free | E1 plane closing | 2 | 1 | -11.6 | 11.6 | +10.9 |
| free | E2 forced carve | 2 | 1 | -0.7 | 0.7 | +0.0 |
| free | E3 blend, w = 0.75 | 2 | 1 | -9.0 | 9.0 | +8.3 |
| free | E4 blend, w = 0.5 | 2 | 1 | -6.3 | 6.3 | +5.6 |

Used rows without a value for the arm (a missing forced-carve or plane-closing volume: left out of the arms that need it, never filled in): guided: registered 0, E1 0, E2 0, E3 0, E4 0; free: registered 0, E1 0, E2 0, E3 0, E4 0.

Estimator question Q_E (plane closing E1 against the forced carve E2; the mean signed errors are those of the arm table):

| scans | items | plates | mean signed error E1, % [95 % CI] | mean signed error E2, % [95 % CI] | mean of abs(E1) - abs(E2), points [95 % CI] | outcome |
|---|---|---|---|---|---|---|
| guided (**Q_E read-out**) | 0 | 0 | n/a | n/a | n/a | no scored items |
| free (descriptive) | 2 | 1 | -11.6 | -0.7 | +10.9 | not estimable (fewer than 2 plates) |

Scan-level effect, masks-first order: the mean over each scan's items of the signed error, %

| scan | plate | mode | items | registered arm: shipped gate | E1 plane closing | E2 forced carve | E3 blend, w = 0.75 | E4 blend, w = 0.5 |
|---|---|---|---|---|---|---|---|---|
| 20261017_213105_scan | P02 | free | 2 | -0.7 | -11.6 | -0.7 | -9.0 | -6.3 |

Spread of those means (sample standard deviation, points; n/a below two units):

| spread | units | registered arm: shipped gate | E1 plane closing | E2 forced carve | E3 blend, w = 0.75 | E4 blend, w = 0.5 |
|---|---|---|---|---|---|---|
| between scans, all used scans | 1 | n/a | n/a | n/a | n/a | n/a |
| between scans, guided | 0 | n/a | n/a | n/a | n/a | n/a |
| between scans, free | 1 | n/a | n/a | n/a | n/a | n/a |
| between plates, guided (plate mean of the item errors) | 0 | n/a | n/a | n/a | n/a | n/a |
| between plates, free (plate mean of the item errors) | 1 | n/a | n/a | n/a | n/a | n/a |

## The expectation of A9 item 4 as numbers (descriptive, no verdict)

| scans | measured-support items | (i) mean signed error of E1s, % [95 % CI] | within +-5 % (point estimate) | (ii) mean signed error of E2s, % [95 % CI] | above 0 (point estimate) | (iii) E1 at the base used, items AT the floor: n, mean % [95 % CI] | below 0 | E1 at the base used, other items: n, mean % [95 % CI] |
|---|---|---|---|---|---|---|---|---|
| guided (read-out) | 0 | n/a | n/a | n/a | n/a | 0, n/a | n/a | 2, +2.0 |
| free (descriptive) | 2 | +0.2 | yes | +15.0 | yes | 2, -11.6 | yes | 0, n/a |

