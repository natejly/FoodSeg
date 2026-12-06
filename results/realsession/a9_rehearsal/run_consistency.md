# Consistency and reproducibility of the seven rehearsal run files

Made by `consistency.py` (kept with the scratch session folder) on `runs/`.

## 1. Each file

| file | complete | no error | guard (planes built = shiftable items) | claimed shift = file name | items |
|---|---|---|---|---|---|
| 20261017_212836_scan__FROZEN1/s+0.000.json | yes | yes | yes (2 of 2) | yes | 2 |
| 20261017_212836_scan__FROZEN1/s+1.000.json | yes | yes | yes (2 of 2) | yes | 2 |
| 20261017_212836_scan__FROZEN1/s-1.000.json | yes | yes | yes (2 of 2) | yes | 2 |
| 20261017_213105_scan__SEG/s+0.000.json | yes | yes | yes (2 of 2) | yes | 2 |
| 20261017_213105_scan__SEG/s+1.000.json | yes | yes | yes (2 of 2) | yes | 2 |
| 20261017_213105_scan__SEG/s-1.000.json | yes | yes | yes (2 of 2) | yes | 2 |
| 20261017_213105_scan__SEG/s-5.000.json | yes | yes | yes (2 of 2) | yes | 2 |

## 2. Across the runs of a cell: what must be identical

| cell | runs | dish_dz_mm / ring_dz_mm of every item | dish_surface | orbit_centre | plane_normal | item ids and names |
|---|---|---|---|---|---|---|
| 20261017_212836_scan__FROZEN1 | 3 | identical | identical | identical | identical | identical |
| 20261017_213105_scan__SEG | 4 | identical | identical | identical | identical | identical |

## 3. The volumes move with the shift in the physical direction

| cell | item | shifts (mm) | E1 plane closing (mL) | E2 forced carve (mL) | envelope (mL) | decreasing with the shift |
|---|---|---|---|---|---|---|
| 20261017_212836_scan__FROZEN1 | 1 mango | -1, +0, +1 | 97.91, 95.42, 92.98 | 103.92, 100.63, 97.56 | 117.54, 114.43, 111.33 | yes |
| 20261017_212836_scan__FROZEN1 | 2 sweet potato | -1, +0, +1 | 252.85, 248.27, 243.55 | 264.83, 259.47, 254.02 | 299.63, 293.65, 287.67 | yes |
| 20261017_213105_scan__SEG | 1 sweet potato | -5, -1, +0, +1 | 246.83, 226.73, 221.70, 216.68 | 282.97, 255.87, 249.17, 242.30 | 290.76, 265.24, 258.86, 252.48 | yes |
| 20261017_213105_scan__SEG | 2 mango | -5, -1, +0, +1 | 92.76, 82.72, 80.34, 77.88 | 106.60, 93.26, 90.26, 86.77 | 111.47, 98.75, 95.60, 92.48 | yes |

## 4a. Against the stage-1 runs of 2026-12-05 (made by the first worker before the review, same inputs)

Every number of the record except `seconds` (the extra keys listed are fields added after the review: `ring_status`, `n_points`).

| file | numbers compared | largest absolute difference (where) | keys in one file only |
|---|---|---|---|
| 20261017_212836_scan__FROZEN1/s+0.000.json | 38 | 0.00e+00 (.shift_mm) | 2 (.items[0].n_points, .items[1].n_points) |
| 20261017_212836_scan__FROZEN1/s+1.000.json | 38 | 0.00e+00 (.shift_mm) | 2 (.items[0].n_points, .items[1].n_points) |
| 20261017_212836_scan__FROZEN1/s-1.000.json | 38 | 0.00e+00 (.shift_mm) | 2 (.items[0].n_points, .items[1].n_points) |
| 20261017_213105_scan__SEG/s+0.000.json | 38 | 0.00e+00 (.shift_mm) | 2 (.items[0].n_points, .items[1].n_points) |
| 20261017_213105_scan__SEG/s+1.000.json | 38 | 0.00e+00 (.shift_mm) | 2 (.items[0].n_points, .items[1].n_points) |
| 20261017_213105_scan__SEG/s-1.000.json | 38 | 0.00e+00 (.shift_mm) | 2 (.items[0].n_points, .items[1].n_points) |
| 20261017_213105_scan__SEG/s-5.000.json | 38 | 0.00e+00 (.shift_mm) | 2 (.items[0].n_points, .items[1].n_points) |

Largest absolute difference over 266 numbers: 0.00e+00 (20261017_213105_scan__SEG/s-5.000.json .shift_mm).

## 4b. Against the scratch session-day chain (the commands of the run sheet, another folder, run once more)

Every number of the record except `seconds` (the extra keys listed are fields added after the review: `ring_status`, `n_points`).

| file | numbers compared | largest absolute difference (where) | keys in one file only |
|---|---|---|---|
| 20261017_212836_scan__FROZEN1/s+0.000.json | 40 | 0.00e+00 (.shift_mm) | 0 () |
| 20261017_212836_scan__FROZEN1/s+1.000.json | 40 | 0.00e+00 (.shift_mm) | 0 () |
| 20261017_212836_scan__FROZEN1/s-1.000.json | 40 | 0.00e+00 (.shift_mm) | 0 () |
| 20261017_213105_scan__SEG/s+0.000.json | 40 | 0.00e+00 (.shift_mm) | 0 () |
| 20261017_213105_scan__SEG/s+1.000.json | 40 | 0.00e+00 (.shift_mm) | 0 () |
| 20261017_213105_scan__SEG/s-1.000.json | 40 | 0.00e+00 (.shift_mm) | 0 () |
| 20261017_213105_scan__SEG/s-5.000.json | 40 | 0.00e+00 (.shift_mm) | 0 () |

Largest absolute difference over 280 numbers: 0.00e+00 (20261017_213105_scan__SEG/s-5.000.json .shift_mm).

**All checks passed.**
