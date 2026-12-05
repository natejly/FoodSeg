# Rehearsal of amendment A8 on the two weighed real scans

**REHEARSAL, development data, not session scans.** The two scans (`20261017_212836_scan`, kiwi and sweet potato on a plate; `20261017_213105_scan`, the same two foods on a towel) were the development data of `docs/REAL_CHECK.md`; their reference volumes are weighed mass over handbook density, **not water displacement**. The SAMPLE sheets (`data/real_session/sample2`) put both scans on ONE plate (P01), the plate scan as the guided scan and the towel scan as the free scan (neither used the guide), so that the frozen pipeline's two arms (FROZEN1, SEG) apply: no cell has two plates, so no plate-clustered interval exists and every Q_E outcome below is 'not estimable (fewer than 2 plates)'. Nothing here is a result of the session and no claim follows from it.

Files in this folder: `THREE_VOLUMES.md` (the wrapper's tables, with the section 'Amendment A8'), `three_volumes.csv` (per scan and item, columns `e1_ml` to `abs_err_e4_pct` appended), `three_volumes.json`, `a8_arms_items.csv`, `a8_arms_scans.csv` (written by `python -m eval.realsession_threevol table`, command in `tools/realsession_a8_check.py`), `g3_check.csv` and this file (written by `python -m tools.realsession_a8_check` from them and from `results/corrfit_real/real_cells.csv` and `results/voldial/round2a/tables/g3.csv`).

## 1. The arms per item (signed error in % of the reference volume; the readout of the frozen chain's own masks)

| stage order | scan | food (reference mL) | pipeline item name | registered arm (shipped gate) | E1 plane closing | E2 forced carve | E3 blend w = 0.75 | E4 blend w = 0.5 |
|---|---|---|---|---|---|---|---|---|
| automatic | 20261017_212836_scan | kiwi (90.5) | mango | +12.3 | +6.6 | +12.3 | +8.0 | +9.4 |
| automatic | 20261017_212836_scan | sweet potato (252.0) | sweet potato | +4.0 | -0.4 | +4.0 | +0.7 | +1.8 |
| automatic | 20261017_213105_scan | kiwi (90.5) | mango | -13.2 | -19.6 | -13.2 | -18.0 | -16.4 |
| automatic | 20261017_213105_scan | sweet potato (252.0) | sweet potato | -11.0 | -21.0 | -11.0 | -18.6 | -16.1 |
| masks-first | 20261017_212836_scan | kiwi (90.5) | mango | +11.2 | +5.4 | +11.2 | +6.8 | +8.3 |
| masks-first | 20261017_212836_scan | sweet potato (252.0) | sweet potato | +3.0 | -1.5 | +3.0 | -0.4 | +0.7 |
| masks-first | 20261017_213105_scan | kiwi (90.5) | mango | -0.3 | -11.2 | -0.3 | -8.6 | -5.9 |
| masks-first | 20261017_213105_scan | sweet potato (252.0) | sweet potato | -1.1 | -12.0 | -1.1 | -9.4 | -6.7 |

The kiwi is named 'mango' by the chain's own naming stage in all four cells (the pairing with the food is by the registered matcher: name, then the volume assignment of the leftover pair).

## 2. Per scan: the mean signed error over the scan's two items, and the spread between the two scans

| stage order | scan | mode | registered arm | E1 | E2 | E3 | E4 |
|---|---|---|---|---|---|---|---|
| automatic | 20261017_212836_scan | guided | +8.2 | +3.1 | +8.2 | +4.3 | +5.6 |
| automatic | 20261017_213105_scan | free | -12.1 | -20.3 | -12.1 | -18.3 | -16.3 |
| masks-first | 20261017_212836_scan | guided | +7.1 | +2.0 | +7.1 | +3.2 | +4.5 |
| masks-first | 20261017_213105_scan | free | -0.7 | -11.6 | -0.7 | -9.0 | -6.3 |

Sample standard deviation (n - 1) of the two scan means, points (A8 item 5; here two scans on one plate, so the between-plate spread itself is not defined):

| stage order | registered arm | E1 | E2 | E3 | E4 |
|---|---|---|---|---|---|
| automatic | 14.3 | 16.5 | 14.3 | 16.0 | 15.5 |
| masks-first | 5.5 | 9.6 | 5.5 | 8.7 | 7.6 |

## 3. The estimator question Q_E on these rows (A8 item 4)

| stage order | scans | items | plates | mean of abs(E1) - abs(E2), points | outcome |
|---|---|---|---|---|---|
| automatic | guided | 2 | 1 | -4.7 | not estimable (fewer than 2 plates) |
| automatic | free | 2 | 1 | +8.2 | not estimable (fewer than 2 plates) |
| masks-first | guided | 2 | 1 | -3.6 | not estimable (fewer than 2 plates) |
| masks-first | free | 2 | 1 | +10.9 | not estimable (fewer than 2 plates) |

## 4. Do E1 to E4 reproduce the four cells of `g3.csv`?

**Yes where the inputs are the same, no where they are not; both are shown.**

**(a) Same scans, same items, same masks.** The four cells of `g3.csv` (A7 item 3 of `docs/VOL_DIAL.md`) are the all-frame rows of `results/corrfit_real/real_cells.csv`: the stored SAM 3 masks of REAL_CHECK with oracle names, the current `run_meal` defaults, ARKit poses, all frames (the same description as in `a3_tv_rehearsal/compare_f3.md`). The wrapper's own functions applied to those four cells' volumes give the absolute errors below (`g3_check.csv`, section `formula`); the largest absolute difference to the `g3.csv` row over the 4 cells x 5 arms is **2.66e-13 points**. E2 is compared with the `stock|stock` row because the gate carved in all four cells (carve volume = shipped volume).

| cell | R0 shipped gate g3 / wrapper | E1 plane closing g3 / wrapper | E2 forced carve (g3 = R0) / wrapper | E3 blend w = 0.75 (C1) g3 / wrapper | E4 blend w = 0.5 (C3) g3 / wrapper |
|---|---|---|---|---|---|
| 20261017_212836 kiwi | 9.172 / 9.172 | 5.340 / 5.340 | 9.172 / 9.172 | 6.285 / 6.285 | 7.239 / 7.239 |
| 20261017_212836 sweet potato | 2.380 / 2.380 | 1.721 / 1.721 | 2.380 / 2.380 | 0.711 / 0.711 | 0.309 / 0.309 |
| 20261017_213105 sweet potato | 1.293 / 1.293 | 12.198 / 12.198 | 1.293 / 1.293 | 9.590 / 9.590 | 6.905 / 6.905 |
| 20261017_213105 kiwi | 0.500 / 0.500 | 11.328 / 11.328 | 0.500 / 0.500 | 8.737 / 8.737 | 6.070 / 6.070 |

**(b) The rehearsal's own rows are not those cells.** The readout above was produced by the frozen chain (FROZEN1 on the plate scan, SEG on the towel scan) on the same two scans with **all frames** (the same frame set as the F.3 cells: `real_cells.csv` rows n = all), but with the chain's **own SAM 3 masks and its own naming stage** instead of the stored REAL_CHECK masks with oracle names, in two stage orders (automatic; masks first, the order in which the F.3 cells were run: the stored masks are given up front, A3 reason (b)). `a3_tv_rehearsal/compare_f3.md` (committed) gives the volume differences to the F.3 cells: the shipped gate's volume differs from the F.3 cell by at most 1.85 % in the masks-first order and 12.75 % in the automatic order. Absolute errors in %, rehearsal (g3 value of the same cell and arm in brackets), difference in points = rehearsal - g3; the last column gives the closer of E1 and E2 (the sign of abs(E1) - abs(E2)) in the rehearsal and, in brackets, in g3:

| stage order | cell | registered arm vs R0 | E1 | E2 | E3 | E4 | largest abs difference, points | closer of E1 / E2: rehearsal (g3) |
|---|---|---|---|---|---|---|---|---|
| automatic | 20261017_212836 kiwi | 12.3 (9.2) | 6.6 (5.3) | 12.3 (9.2) | 8.0 (6.3) | 9.4 (7.2) | 3.2 | E1 plane closing (E1 plane closing) |
| automatic | 20261017_212836 sweet potato | 4.0 (2.4) | 0.4 (1.7) | 4.0 (2.4) | 0.7 (0.7) | 1.8 (0.3) | 1.6 | E1 plane closing (E1 plane closing) |
| automatic | 20261017_213105 sweet potato | 11.0 (1.3) | 21.0 (12.2) | 11.0 (1.3) | 18.6 (9.6) | 16.1 (6.9) | 9.7 | E2 forced carve (E2 forced carve) |
| automatic | 20261017_213105 kiwi | 13.2 (0.5) | 19.6 (11.3) | 13.2 (0.5) | 18.0 (8.7) | 16.4 (6.1) | 12.7 | E2 forced carve (E2 forced carve) |
| masks-first | 20261017_212836 kiwi | 11.2 (9.2) | 5.4 (5.3) | 11.2 (9.2) | 6.8 (6.3) | 8.3 (7.2) | 2.0 | E1 plane closing (E1 plane closing) |
| masks-first | 20261017_212836 sweet potato | 3.0 (2.4) | 1.5 (1.7) | 3.0 (2.4) | 0.4 (0.7) | 0.7 (0.3) | 0.6 | E1 plane closing (E1 plane closing) |
| masks-first | 20261017_213105 sweet potato | 1.1 (1.3) | 12.0 (12.2) | 1.1 (1.3) | 9.4 (9.6) | 6.7 (6.9) | 0.2 | E2 forced carve (E2 forced carve) |
| masks-first | 20261017_213105 kiwi | 0.3 (0.5) | 11.2 (11.3) | 0.3 (0.5) | 8.6 (8.7) | 5.9 (6.1) | 0.2 | E2 forced carve (E2 forced carve) |

Largest absolute difference to `g3.csv` over the 4 cells x 5 arms: **2.0 points in the masks-first order, 12.7 points in the automatic order**; the closer of E1 and E2 is the same as in g3 in 4 of 4 cells (masks first) and 4 of 4 cells (automatic). So the arms are reproduced to the digit by the wrapper's formulas on the g3 cells, and by the rehearsal rows only to within the differences stated above: their item masks are the chain's own and, in the automatic order, their poses are fused and refined before any mask exists (A3 point 2). Neither rehearsal order is the g3 cell.

## 5. E5 and E6

Not computed (worker's reading, point 7, in `docs/REAL_SESSION_PREREG.md` A8): the F7 hull volumes exist only inside a run of the volume stage on a cell's inputs, and the one real-scan entry point is a cluster wrapper (`pipeline/tools/voldial_real_f7.py`) that is not a stage of the session's chain and has no test.
