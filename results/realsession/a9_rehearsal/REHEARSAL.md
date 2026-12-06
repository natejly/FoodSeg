# Rehearsal of amendment A9 on the two weighed real scans (the support under the food)

**REHEARSAL, development data, not session scans.** The two scans (`20261017_212836_scan`, kiwi and sweet potato on a plate; `20261017_213105_scan`, the same two foods on a paper towel) are the development data of `docs/REAL_CHECK.md`; their reference volumes are weighed mass over handbook density, **not water displacement**. The rehearsal is the masks-first cells of rehearsal 2 of the frozen chain (`results/realsession/a3_tv_rehearsal/`: FROZEN1 on the plate scan as the guided scan, SEG on the towel scan as the free scan) re-run locally on the saved masks and prompt names of the chain's automatic run (copied read-only from the cluster to `/home/nate/data/foodseg_main/realsession/a9_rehearsal_inputs/`), with `eval.realsession_support run`; the sheets are a copy of `data/real_session/sample2` in which the towel scan is its own plate P02 (`session/`), because `plate_floor.csv` is keyed by plate. **`session/plate_floor.csv` has ONE line, `P02,0`: a paper towel lying on the table, its thickness is neglected; the plate scan (P01) has no line.** One plate per scan mode, two items each: no interval exists anywhere in this rehearsal (a plate-clustered interval needs two plates).

Commands (from the repo root, `PYTHONPATH=pipeline:.`, python of `/home/nate/venvs/foodseg-cls`):

```
python -m eval.realsession_support run --fetch results/realsession/a3_tv_rehearsal/fetch --items results/realsession/a9_rehearsal/session/items.csv --scans results/realsession/a9_rehearsal/session/scans.csv \
    --scans-root /home/nate/Thesis/lidarsim_data/real2 --masks-root /home/nate/data/foodseg_main/realsession/a9_rehearsal_inputs/root --out results/realsession/a9_rehearsal --workers 2
python -m eval.realsession_support table --fetch results/realsession/a3_tv_rehearsal/fetch --items results/realsession/a9_rehearsal/session/items.csv --scans results/realsession/a9_rehearsal/session/scans.csv \
    --scans-root /home/nate/Thesis/lidarsim_data/real2 --out results/realsession/a9_rehearsal --reference density --label 'REHEARSAL: sample session, two weighed real scans'
python -m tools.realsession_a9_check
```

Files: `SUPPORT.md` (the tool's tables), `support_items.csv`, `support.json`, `identity.csv`, `a9_measured_arms_items.csv`, `a9_measured_arms_scans.csv`, `runs/` (one JSON per run), `session/` (the sheets and `plate_floor.csv`), `agreement.csv` and this file (written by `python -m tools.realsession_a9_check`).

## 0. The identity gate (the run at shift 0 against the readout rows of `a8_rehearsal`)

| scan | arm | plate | scored items | identity | largest relative difference |
|---|---|---|---|---|---|
| 20261017_212836_scan | FROZEN1 | P01 | 2 | ok | 3.71e-09 |
| 20261017_213105_scan | SEG | P02 | 2 | ok | 5.46e-09 |

The local run on this machine reproduces the cluster stage's rows (E1, E2 and the envelope) to the relative difference printed (the gate is 1e-3). The same check made once more WITHOUT the module's own gate code (`identity_independent.csv`: the run files at shift 0 read directly against the 4 committed rows of `results/realsession/a8_rehearsal/three_volumes.csv`, matched by the item id and name, and the band median of each cell's dish fit against the cluster's masks-first result file in `results/realsession/a3_tv_rehearsal/fetch/root_m/`): 14 of 14 comparisons within the tolerance, largest relative difference 5.46e-09. (The band medians of the masks-first cells, 12.30 and 5.43 mm, differ from the 12.19 and 5.01 mm of the automatic-order cells that the reading of A9 quoted; A9 reads the masks-first cells.)

## 1. (a) and (b): the base heights and the minimum flag, against A1.w of `docs/COV_GAP.md`

The chain's own saved masks (rehearsal) give the heights in the column 'base used'; A1.w quotes the heights of the stored REAL_CHECK masks with oracle names (6.27 / 5.45 mm plate scan, 5.00 / 5.00 mm towel scan at the minimum), read here from `results/realcheck/tables_runs.csv` (the coverage study's own shift-0 runs on the stored masks give the same values, column 'stored-mask run').

| scan | food | pipeline item | (a) base used (chain masks), mm | (b) at the floor | band median, mm | floor active | committed lift (stored masks), mm | stored-mask run, mm | A1.w as printed, mm | difference to committed, mm |
|---|---|---|---|---|---|---|---|---|---|---|
| plate | kiwi | mango | 6.261 | False | 12.30 | True | 6.270 | 6.270 | 6.27 | -0.009 |
| plate | sweet potato | sweet potato | 5.431 | False | 12.30 | True | 5.447 | 5.447 | 5.45 | -0.017 |
| towel | kiwi | mango | 5.000 | True | 5.43 | True | 5.000 | 5.000 | 5.00 | +0.000 |
| towel | sweet potato | sweet potato | 5.000 | True | 5.43 | True | 5.000 | 5.000 | 5.00 | +0.000 |

## 2. (c): the slope per millimetre of base height, against `results/covgap/support/support_shift.md`

Slope = (V(+1) - V(-1)) / 2, mL per mm of base height RAISED (negative: a higher base gives a smaller volume). `support_shift.md` gives the 'secant at 0' = (V(-1) - V(+1)) / 2 per mm of base LOWERING: the same quantity with the sign flipped (column 'md secant'). 'Stored' = the module's `slope_per_mm` applied to the committed stored-mask run rows (the code check: it must equal minus the md secant to the md's 2 decimals); 'rehearsal' = the chain's own saved masks. The two differ because the masks differ, not because of the code.

| scan | food | estimator | rehearsal (chain masks), mL/mm | rehearsal, % of reference/mm | stored masks, mL/mm | stored masks, % of reference/mm | md secant (per mm lowered) | rehearsal minus stored, mL/mm |
|---|---|---|---|---|---|---|---|---|
| plate | kiwi | E1 | -2.46 | -2.72 | -2.46 | -2.72 | +2.46 | -0.00 |
| plate | kiwi | E2 | -3.18 | -3.51 | -3.04 | -3.36 | +3.04 | -0.14 |
| plate | sweet potato | E1 | -4.65 | -1.84 | -4.66 | -1.85 | +4.66 | +0.01 |
| plate | sweet potato | E2 | -5.41 | -2.14 | -5.17 | -2.05 | +5.17 | -0.23 |
| towel | kiwi | E1 | -2.42 | -2.68 | -2.43 | -2.69 | +2.43 | +0.01 |
| towel | kiwi | E2 | -3.24 | -3.58 | -3.21 | -3.54 | +3.21 | -0.04 |
| towel | sweet potato | E1 | -5.03 | -1.99 | -5.02 | -1.99 | +5.02 | -0.01 |
| towel | sweet potato | E2 | -6.78 | -2.69 | -6.79 | -2.70 | +6.79 | +0.01 |

Code check: 8 of 8 slopes recomputed from the committed stored-mask runs equal minus the md secant to within 0.006 mL/mm (all agree).

## 3. (e) to (g) on the towel scan, with the base at 0 mm (a paper towel on the table, thickness neglected)

Plate P02 = the towel scan (SEG arm, free scan); the shift is measured - base used = 0 - 5.000 = -5.000 mm for both items (both bases sit at the 5 mm floor). E1 to E4 = the arms at the base the pipeline used (readout rows); E1s to E4s = the same arms with the base at 0 mm. The last four columns are the coverage study's towel runs (stored masks) at the shipped base (0) and at -5 mm, which is the same base height as the measured 0 mm.

| food | pipeline item | reference mL | E1 mL (err %) | E1s mL (err %) | E2 mL (err %) | E2s mL (err %) | E3 (err %) | E3s (err %) | E4 (err %) | E4s (err %) | stored masks: E1 at 0 / at -5 mm, mL | stored masks: E2 at 0 / at -5 mm, mL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| kiwi | mango | 90.5 | 80.3 (-11.2) | 92.8 (+2.5) | 90.3 (-0.3) | 106.6 (+17.8) | 82.7 (-8.6) | 96.0 (+6.1) | 85.2 (-5.9) | 99.4 (+9.9) | 80.2 / 92.8 (+2.5 %) | 90.0 / 106.3 (+17.5 %) |
| sweet potato | sweet potato | 252.0 | 221.7 (-12.0) | 246.8 (-2.1) | 249.2 (-1.1) | 283.0 (+12.3) | 228.3 (-9.4) | 255.4 (+1.4) | 235.0 (-6.7) | 264.3 (+4.9) | 221.3 / 246.3 (-2.2 %) | 248.7 / 282.5 (+12.1 %) |

The coverage study's own towel runs at its **equalising shift** d (`support_shift.md` section (d): the base lowering that gives the towel scan the plate scan's envelope; its base lies 0.89 mm (kiwi) and 0.45 mm (sweet potato) BELOW the fused plane, i.e. below the measured 0 mm of this rehearsal; stored masks, plane closing E1 and forced carve E2, signed errors against the reference in brackets):

| food | d, mm | stored masks E1 at d, mL (err %) | stored masks E2 at d, mL (err %) | rehearsal E1s at 0 mm, mL (err %) | rehearsal E2s at 0 mm, mL (err %) |
|---|---|---|---|---|---|
| kiwi | -5.894 | 95.1 (+5.0) | 109.3 (+20.8) | 92.8 (+2.5) | 106.6 (+17.8) |
| sweet potato | -5.452 | 248.6 (-1.3) | 285.6 (+13.3) | 246.8 (-2.1) | 283.0 (+12.3) |

**How far apart the two sets of numbers are** (chain masks of the rehearsal against the stored masks of the coverage study; they differ because the masks differ, equality is not expected): base heights differ by at most 0.017 mm; slopes by at most 0.23 mL per mm (4.7 % of the stored slope, largest for plate kiwi E2; E1 at most 0.3 %, E2 at most 4.7 %); the towel scan's E1s and E2s at 0 mm against the stored towel runs at -5 mm (the same base height) by at most 0.49 mL and 0.50 mL.


Q_E for E1s against E2s on this one plate: 2 items, 1 plate, mean of |E1s| - |E2s| = -12.8 points, outcome: **not estimable (fewer than 2 plates)** (no interval exists with one plate; the tool prints the same line for the guided cell, which has no measured-support item: the plate scan has no line).

## 4. What was found and what it does not show

* Numbers of this file are in `agreement.csv`; every typed-in sentence names the file it rests on. **Nothing here is a finding about real plates:** two scans, two foods, density-derived references, one plate per mode.
* The paper towel is not a dish: its measured height is entered as 0 mm by assumption (its thickness is neglected), so E1s and E2s say what the two estimators give for a base AT the table on these two scans, not for a measured surface.
* (d) is the distance from the orbit centre, the proxy for the plate centre (reading point 6 of A9): printed in `SUPPORT.md` and `support_items.csv` (column `dist_orbit_mm`); here 27 to 56 mm for the four items, which says little with two foods per scan.
