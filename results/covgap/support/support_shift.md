# A1: how the real-scan volumes react to the height of the base (docs/COV_GAP.md section A: A1 and the worker's reading A1.w)

Written by `python -m eval.covgap_support table` from `support_shift.csv` (one row per scan, shift and food) and the run files under `runs/`; nothing is typed in. Scan A = plate (20261017_212836, 292 frames), scan B = paper towel (20261017_213105, 207 frames); all frames, the stored masks, the cell conventions of `results/corrfit_real/real_cells.csv`. Truth = weighed mass over a handbook density (90.5 mL kiwi, 252 mL sweet potato; not a measured volume). Shift = the change of the base height above the fused plane in mm, NEGATIVE = BASE LOWERED; the planner's d = -shift. 'Base above the fused plane' = the recorded dish lift plus the shift. Signed error = 100 (V - V_true) / V_true. Rows marked extension (-9, -10 mm) are outside the planner's grid and are used only for the interpolation; rows marked exact are the towel runs at the interpolated shifts.

## Verdict on the prediction of A1 item 3

H3 is NOT rejected by the prediction of A1 item 3 (base lowering d that equalises the towel-scan plane-closing envelope to the plate-scan envelope, linear interpolation over the 1 mm grid): kiwi: d = 5.89 mm; sweet potato: d = 5.45 mm; both values lie inside 1 to 9 mm and differ by 0.44 mm (less than 3 mm). By A1 item 6 this is consistency with the data, not proof.

## Identity gate (`results/covgap/gates/identity_support.json`)

Status PASS: shift 0 through the wrapper against the all-frame rows of `results/corrfit_real/real_cells.csv`: 16 numbers, max |difference| 8.14e-07 mL (tolerance 1e-6); against stage 1's gap-0 run files: 20 numbers, max |difference| 0.00e+00 (tolerance 1e-9); base heights against `results/realcheck/tables_runs.csv`: 4 values within 0.005 mm. Base heights above the fused plane recorded by these runs (mm):

| scan | food | dish lift now | dish lift committed |
|---|---|---|---|
| plate | kiwi | 6.270 | 6.270 |
| plate | sweet potato | 5.447 | 5.447 |
| towel | sweet potato | 5.000 | 5.000 |
| towel | kiwi | 5.000 | 5.000 |

## (a) Sensitivity tables: volumes and signed errors against the shift

Plane closing = envelope minus underside term (`volume_plane_ml`); forced carve = `volume_ml` of the carve-mode run; BL w=0.75 = log blend of the two (`eval.voldial_r2a.log_blend`).

### plate scan (20261017_212836), kiwi (truth 90.5 mL)

| shift (mm) | kind | base above fused plane (mm) | footprint (cm2) | envelope (mL) | underside (mL) | plane closing (mL) | err % | forced carve (mL) | err % | BL w=0.75 (mL) | err % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -10.000 | extension | -3.73 | 33.04 | 145.39 | 25.60 | 119.79 | +32.4 | 130.30 | +44.0 | 122.33 | +35.2 |
| -9.000 | extension | -2.73 | 33.04 | 142.29 | 24.94 | 117.35 | +29.7 | 126.89 | +40.2 | 119.66 | +32.2 |
| -8.000 | grid | -1.73 | 33.04 | 139.19 | 24.28 | 114.90 | +27.0 | 123.89 | +36.9 | 117.09 | +29.4 |
| -7.000 | grid | -0.73 | 33.04 | 136.08 | 23.62 | 112.46 | +24.3 | 120.51 | +33.2 | 114.42 | +26.4 |
| -6.000 | grid | 0.27 | 33.04 | 132.98 | 22.96 | 110.02 | +21.6 | 117.51 | +29.8 | 111.85 | +23.6 |
| -5.000 | grid | 1.27 | 33.04 | 129.88 | 22.30 | 107.58 | +18.9 | 114.18 | +26.2 | 109.19 | +20.7 |
| -4.000 | grid | 2.27 | 33.04 | 126.78 | 21.64 | 105.14 | +16.2 | 111.18 | +22.8 | 106.62 | +17.8 |
| -3.000 | grid | 3.27 | 33.04 | 123.68 | 20.98 | 102.70 | +13.5 | 107.91 | +19.2 | 103.98 | +14.9 |
| -2.000 | grid | 4.27 | 33.04 | 120.58 | 20.32 | 100.26 | +10.8 | 105.06 | +16.1 | 101.44 | +12.1 |
| -1.000 | grid | 5.27 | 33.04 | 117.48 | 19.66 | 97.82 | +8.1 | 101.81 | +12.5 | 98.80 | +9.2 |
| +0.000 | grid | 6.27 | 33.04 | 114.38 | 19.05 | 95.33 | +5.3 | 98.80 | +9.2 | 96.19 | +6.3 |
| +1.000 | grid | 7.27 | 33.04 | 111.29 | 18.39 | 92.90 | +2.7 | 95.73 | +5.8 | 93.60 | +3.4 |
| +2.000 | grid | 8.27 | 33.04 | 108.19 | 17.73 | 90.47 | -0.0 | 92.98 | +2.7 | 91.09 | +0.7 |

### plate scan (20261017_212836), sweet potato (truth 252.0 mL)

| shift (mm) | kind | base above fused plane (mm) | footprint (cm2) | envelope (mL) | underside (mL) | plane closing (mL) | err % | forced carve (mL) | err % | BL w=0.75 (mL) | err % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -10.000 | extension | -4.55 | 66.96 | 352.87 | 58.95 | 293.92 | +16.6 | 311.52 | +23.6 | 298.23 | +18.3 |
| -9.000 | extension | -3.55 | 66.96 | 346.91 | 57.61 | 289.30 | +14.8 | 305.73 | +21.3 | 293.33 | +16.4 |
| -8.000 | grid | -2.55 | 66.96 | 340.96 | 56.27 | 284.69 | +13.0 | 300.98 | +19.4 | 288.68 | +14.6 |
| -7.000 | grid | -1.55 | 66.96 | 335.00 | 54.93 | 280.07 | +11.1 | 295.18 | +17.1 | 283.77 | +12.6 |
| -6.000 | grid | -0.55 | 66.96 | 329.04 | 53.59 | 275.45 | +9.3 | 290.32 | +15.2 | 279.10 | +10.8 |
| -5.000 | grid | 0.45 | 66.96 | 323.09 | 52.25 | 270.84 | +7.5 | 284.54 | +12.9 | 274.20 | +8.8 |
| -4.000 | grid | 1.45 | 66.96 | 317.13 | 50.91 | 266.22 | +5.6 | 279.69 | +11.0 | 269.53 | +7.0 |
| -3.000 | grid | 2.45 | 66.96 | 311.18 | 49.57 | 261.60 | +3.8 | 273.84 | +8.7 | 264.61 | +5.0 |
| -2.000 | grid | 3.45 | 66.96 | 305.22 | 48.23 | 256.99 | +2.0 | 268.92 | +6.7 | 259.92 | +3.1 |
| -1.000 | grid | 4.45 | 66.96 | 299.26 | 46.89 | 252.37 | +0.1 | 263.06 | +4.4 | 255.00 | +1.2 |
| +0.000 | grid | 5.45 | 66.96 | 293.31 | 45.64 | 247.66 | -1.7 | 258.00 | +2.4 | 250.21 | -0.7 |
| +1.000 | grid | 6.45 | 66.96 | 287.35 | 44.31 | 243.05 | -3.6 | 252.71 | +0.3 | 245.43 | -2.6 |
| +2.000 | grid | 7.45 | 66.84 | 281.40 | 42.96 | 238.44 | -5.4 | 247.98 | -1.6 | 240.79 | -4.4 |

### towel scan (20261017_213105), kiwi (truth 90.5 mL)

| shift (mm) | kind | base above fused plane (mm) | footprint (cm2) | envelope (mL) | underside (mL) | plane closing (mL) | err % | forced carve (mL) | err % | BL w=0.75 (mL) | err % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -10.000 | extension | -5.00 | 33.20 | 127.54 | 22.05 | 105.48 | +16.6 | 123.17 | +36.1 | 109.65 | +21.2 |
| -9.000 | extension | -4.00 | 33.20 | 124.33 | 21.39 | 102.94 | +13.7 | 119.60 | +32.2 | 106.87 | +18.1 |
| -8.000 | grid | -3.00 | 33.20 | 121.13 | 20.73 | 100.40 | +10.9 | 116.53 | +28.8 | 104.21 | +15.2 |
| -7.000 | grid | -2.00 | 33.20 | 117.92 | 20.06 | 97.86 | +8.1 | 112.96 | +24.8 | 101.44 | +12.1 |
| -6.000 | grid | -1.00 | 33.20 | 114.72 | 19.40 | 95.32 | +5.3 | 109.89 | +21.4 | 98.77 | +9.1 |
| -5.894 | exact | -0.89 | 33.20 | 114.38 | 19.33 | 95.05 | +5.0 | 109.35 | +20.8 | 98.44 | +8.8 |
| -5.452 | exact | -0.45 | 33.20 | 112.96 | 19.03 | 93.93 | +3.8 | 107.72 | +19.0 | 97.20 | +7.4 |
| -5.000 | grid | 0.00 | 33.20 | 111.52 | 18.73 | 92.78 | +2.5 | 106.32 | +17.5 | 96.00 | +6.1 |
| -4.000 | grid | 1.00 | 33.20 | 108.31 | 18.07 | 90.24 | -0.3 | 103.25 | +14.1 | 93.33 | +3.1 |
| -3.000 | grid | 2.00 | 33.20 | 105.11 | 17.41 | 87.70 | -3.1 | 99.68 | +10.1 | 90.55 | +0.1 |
| -2.000 | grid | 3.00 | 33.12 | 101.91 | 16.74 | 85.18 | -5.9 | 96.63 | +6.8 | 87.91 | -2.9 |
| -1.000 | grid | 4.00 | 33.12 | 98.73 | 16.07 | 82.65 | -8.7 | 93.02 | +2.8 | 85.13 | -5.9 |
| +0.000 | grid | 5.00 | 32.80 | 95.56 | 15.31 | 80.25 | -11.3 | 90.05 | -0.5 | 82.59 | -8.7 |
| +1.000 | grid | 6.00 | 32.76 | 92.42 | 14.63 | 77.79 | -14.0 | 86.61 | -4.3 | 79.91 | -11.7 |
| +2.000 | grid | 7.00 | 32.72 | 89.34 | 13.96 | 75.37 | -16.7 | 83.64 | -7.6 | 77.36 | -14.5 |

### towel scan (20261017_213105), sweet potato (truth 252.0 mL)

| shift (mm) | kind | base above fused plane (mm) | footprint (cm2) | envelope (mL) | underside (mL) | plane closing (mL) | err % | forced carve (mL) | err % | BL w=0.75 (mL) | err % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -10.000 | extension | -5.00 | 67.60 | 322.27 | 50.85 | 271.42 | +7.7 | 316.29 | +25.5 | 282.00 | +11.9 |
| -9.000 | extension | -4.00 | 67.60 | 315.90 | 49.50 | 266.40 | +5.7 | 309.51 | +22.8 | 276.58 | +9.8 |
| -8.000 | grid | -3.00 | 67.60 | 309.53 | 48.15 | 261.38 | +3.7 | 302.77 | +20.1 | 271.17 | +7.6 |
| -7.000 | grid | -2.00 | 67.60 | 303.16 | 46.80 | 256.37 | +1.7 | 295.99 | +17.5 | 265.75 | +5.5 |
| -6.000 | grid | -1.00 | 67.60 | 296.80 | 45.44 | 251.35 | -0.3 | 289.25 | +14.8 | 260.33 | +3.3 |
| -5.894 | exact | -0.89 | 67.60 | 296.12 | 45.30 | 250.82 | -0.5 | 288.49 | +14.5 | 259.75 | +3.1 |
| -5.452 | exact | -0.45 | 67.60 | 293.31 | 44.70 | 248.61 | -1.3 | 285.60 | +13.3 | 257.38 | +2.1 |
| -5.000 | grid | 0.00 | 67.60 | 290.43 | 44.09 | 246.34 | -2.2 | 282.47 | +12.1 | 254.91 | +1.2 |
| -4.000 | grid | 1.00 | 67.60 | 284.06 | 42.74 | 241.32 | -4.2 | 275.73 | +9.4 | 249.50 | -1.0 |
| -3.000 | grid | 2.00 | 67.60 | 277.69 | 41.39 | 236.31 | -6.2 | 268.95 | +6.7 | 244.08 | -3.1 |
| -2.000 | grid | 3.00 | 67.60 | 271.33 | 40.04 | 231.29 | -8.2 | 262.22 | +4.1 | 238.66 | -5.3 |
| -1.000 | grid | 4.00 | 67.60 | 264.96 | 38.68 | 226.28 | -10.2 | 255.44 | +1.4 | 233.24 | -7.4 |
| +0.000 | grid | 5.00 | 67.60 | 258.59 | 37.33 | 221.26 | -12.2 | 248.74 | -1.3 | 227.83 | -9.6 |
| +1.000 | grid | 6.00 | 67.60 | 252.22 | 35.98 | 216.25 | -14.2 | 241.85 | -4.0 | 222.38 | -11.8 |
| +2.000 | grid | 7.00 | 67.60 | 245.86 | 34.63 | 211.23 | -16.2 | 235.07 | -6.7 | 216.95 | -13.9 |

## (c) Footprint, slab per millimetre and the change per millimetre of base lowering

Footprint = `footprint_cm2` at the shipped base (shift 0); slab per mm = footprint x 0.1 mL; slope = least-squares slope over the planner's 11 shifts (-8 to +2 mm), per millimetre of base LOWERING (positive = the volume grows when the base is lowered); secant = (V(-1) - V(+1)) / 2; 'within 15 %' = the slope is within 15 % of the slab per mm (A1.w6; meaningful for the envelope and the carve, whose exact response is the slab).

| scan | food | footprint (cm2) | slab per mm (mL) | estimator | slope (mL per mm) | slope (% of truth per mm) | slope / slab | secant at 0 (mL per mm) | within 15 % |
|---|---|---|---|---|---|---|---|---|---|
| plate | kiwi | 33.04 | 3.30 | plane-closing envelope | +3.10 | +3.43 | 0.94 | +3.09 | yes |
| plate | kiwi | 33.04 | 3.30 | underside term | +0.66 | +0.72 | 0.20 | +0.64 | no |
| plate | kiwi | 33.04 | 3.30 | plane closing | +2.44 | +2.70 | 0.74 | +2.46 | no |
| plate | kiwi | 33.04 | 3.30 | forced carve | +3.10 | +3.42 | 0.94 | +3.04 | yes |
| plate | kiwi | 33.04 | 3.30 | shipped gate | +3.10 | +3.42 | 0.94 | +3.04 | yes |
| plate | kiwi | 33.04 | 3.30 | BL w=0.75 | +2.60 | +2.88 | 0.79 | +2.60 | no |
| plate | sweet potato | 66.96 | 6.70 | plane-closing envelope | +5.96 | +2.36 | 0.89 | +5.96 | yes |
| plate | sweet potato | 66.96 | 6.70 | underside term | +1.33 | +0.53 | 0.20 | +1.29 | no |
| plate | sweet potato | 66.96 | 6.70 | plane closing | +4.63 | +1.84 | 0.69 | +4.66 | no |
| plate | sweet potato | 66.96 | 6.70 | forced carve | +5.32 | +2.11 | 0.79 | +5.17 | no |
| plate | sweet potato | 66.96 | 6.70 | shipped gate | +5.32 | +2.11 | 0.79 | +5.17 | no |
| plate | sweet potato | 66.96 | 6.70 | BL w=0.75 | +4.80 | +1.90 | 0.72 | +4.79 | no |
| towel | kiwi | 32.80 | 3.28 | plane-closing envelope | +3.19 | +3.52 | 0.97 | +3.15 | yes |
| towel | kiwi | 32.80 | 3.28 | underside term | +0.68 | +0.75 | 0.21 | +0.72 | no |
| towel | kiwi | 32.80 | 3.28 | plane closing | +2.51 | +2.77 | 0.76 | +2.43 | no |
| towel | kiwi | 32.80 | 3.28 | forced carve | +3.30 | +3.64 | 1.01 | +3.21 | yes |
| towel | kiwi | 32.80 | 3.28 | shipped gate | +3.30 | +3.64 | 1.01 | +3.21 | yes |
| towel | kiwi | 32.80 | 3.28 | BL w=0.75 | +2.69 | +2.97 | 0.82 | +2.61 | no |
| towel | sweet potato | 67.60 | 6.76 | plane-closing envelope | +6.37 | +2.53 | 0.94 | +6.37 | yes |
| towel | sweet potato | 67.60 | 6.76 | underside term | +1.35 | +0.54 | 0.20 | +1.35 | no |
| towel | sweet potato | 67.60 | 6.76 | plane closing | +5.02 | +1.99 | 0.74 | +5.02 | no |
| towel | sweet potato | 67.60 | 6.76 | forced carve | +6.77 | +2.68 | 1.00 | +6.79 | yes |
| towel | sweet potato | 67.60 | 6.76 | shipped gate | +6.77 | +2.68 | 1.00 | +6.79 | yes |
| towel | sweet potato | 67.60 | 6.76 | BL w=0.75 | +5.42 | +2.15 | 0.80 | +5.43 | no |

## (b) The base lowering d that equalises the towel-scan envelope to the plate-scan envelope

Target = the plate-scan envelope at its shipped base; curve = the towel-scan envelope against the shift (grid -10 to +2 mm), linear interpolation between the two bracketing points; first-order d = (plate envelope - towel envelope at shift 0) / (towel footprint x 0.1 mL per mm), which is what d would be if the envelope changed by exactly footprint x shift (known from committed numbers before the runs, A1.w5).

| food | plate envelope at 0 (mL) | towel envelope at 0 (mL) | bracket (shifts, mm) | d by interpolation (mm) | first-order d (mm) | towel base at d, above the fused plane (mm) |
|---|---|---|---|---|---|---|
| kiwi | 114.38 | 95.56 | -6 to -5 | 5.89 | 5.74 | -0.89 |
| sweet potato | 293.31 | 258.59 | -6 to -5 | 5.45 | 5.14 | -0.45 |

## (d) Errors on the towel scan at the shift d of (b)

One extra towel run per food at the interpolated shift (rounded to 0.001 mm; the food's own item is read); 'residual' = the envelope of that run minus the plate-scan target (the check of the interpolation, not iterated). Errors in % of the weighed truth, at the shipped base (shift 0) and at d.

| food | d (mm) | run shift (mm) | envelope at d (mL) | target (mL) | residual (mL) | residual (%) | plane closing at 0 | at d | forced carve at 0 | at d | BL w=0.75 at 0 | at d | shipped gate at 0 | at d |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| kiwi | 5.89 | -5.894 | 114.38 | 114.38 | -0.00 | -0.00 | -11.3 | +5.0 | -0.5 | +20.8 | -8.7 | +8.8 | -0.5 | +20.8 |
| sweet potato | 5.45 | -5.452 | 293.31 | 293.31 | -0.00 | -0.00 | -12.2 | -1.3 | -1.3 | +13.3 | -9.6 | +2.1 | -1.3 | +13.3 |

## (e) The disagreement between the forced carve and plane closing (added after the tables were read; descriptive)

Signed error of the forced carve minus that of plane closing, in points, at the shipped base on both scans and at d on the towel scan. A support offset common to both estimators would leave it about unchanged.

| scan | food | where | shift (mm) | plane closing err % | forced carve err % | carve minus plane closing (points) |
|---|---|---|---|---|---|---|
| plate | kiwi | shipped base | +0.000 | +5.3 | +9.2 | +3.8 |
| plate | sweet potato | shipped base | +0.000 | -1.7 | +2.4 | +4.1 |
| towel | kiwi | shipped base | +0.000 | -11.3 | -0.5 | +10.8 |
| towel | sweet potato | shipped base | +0.000 | -12.2 | -1.3 | +10.9 |
| towel | kiwi | at d | -5.894 | +5.0 | +20.8 | +15.8 |
| towel | sweet potato | at d | -5.452 | -1.3 | +13.3 | +14.7 |

## Extras (A1.w4 (9))

* Gate strings per scan over all shifts: {'20261017_212836': 1, '20261017_213105': 1} distinct string(s) (1 = the shift never changed the gate's decision input).
* Shipped gate against forced carve over all 56 rows: max |difference| 0 mL (the gate stayed on the carve at every shift: True).
* Plane closing and envelope of the auto-mode and carve-mode runs: max |difference| 0 mL.
