# Dish-subtract: explicit dish model as the volume floor (2026-11-30, branch nov-checkpoint)

Verdict: **not adopted; stays opt-in** (`run_meal(dish_subtract=True)` / `--dish-subtract`). On TEST the paired change in median strict per-item APE is -1.0 pp, CI [-2.7, +1.4], which includes 0. More important for the plated target: **the dish is no longer a lever.** Giving `run_meal` the GT dish moves TEST by +0.5 pp [-3.1, +3.7], dev v3 by +1.1 and v4 by -1.0 (all CIs include 0). The 62 % -> 26 % bowl gain from the GT dish seen in `results/error_budget/PLATED_RUNMEAL.md` was already taken by the surface-of-revolution bowl model and the 5 mm dish floor; what remains of the 27-28 % median strict APE comes from other terms (hidden volume, partition, depth noise; see `results/plated_volume/LADDER.md`).

Pre-registration: `results/dish/DISH_PREREG.md` (committed before any subtract arm ran). Frozen code: commit c0a545c3 (model code unchanged afterwards; later commits touch only eval scripts). Reports: `tune_report.md`, `test_report.md`, `dev_report.md`. Driver `pipeline/eval/dish_study.py`, scorer `dish_study_report.py`, variant `pipeline/foodscan/dish_subtract.py` (+ `revolution_surface` parameters in `dish_surface.py`), test `pipeline/tests/test_dish_subtract.py`, deploy/run scripts `scripts/dish/`.

## 1. Where the stock dish handling stands (map)
- Dish source: geometry only. `dish_surface.dish_surface` takes "non-food fused points 2-60 mm above the table within 3-6 cm of the food" (no SAM mask is used; the lift's 254 plate/bowl label is zeroed in `run_meal`).
- Models: plates = low-order height field (const/plane/quad, one-sided robust fit, 5 mm floor) used as a FLAT plane at its median under each item; bowls (rim >= 30 mm, clean rim circle, >= 100 visible wall points) = surface of revolution z = f + (H - f)(r/R)^q used as the curved floor (prism, footprint, carve floor); else per-item ring support; else the table plane. The container-template ICP route (METHODS 5) is separate and needs a pre-scanned template.
- Failure: a bowl filled to the rim shows no wall, the band fit then returns the rim height or the "dish share" gate rejects it (food dominates the band).

## 2. Diagnosis (TUNE, 82 v3-train scenes; default vs GT dish; GT masks, oracle names, merge=none)
| | default | GT dish | change |
|---|---|---|---|
| strict median APE, all | 27.2 | 23.9 | -3.3 [-6.5, +1.6] |
| bowls / plates | 30.6 / 24.4 | 29.3 / 21.8 | -1.3 / -2.6 (n.s.) |
Dish-support error under the food vs the GT envelope: plates 2.6 mm mean abs (r<0.4R 2.1, >0.7R 5.3), bowls 6.2 mm (5.2 / 5.9 / 7.6). By stock fit path (TUNE scenes): bowl revolution 26 scenes, 5.0 mm; bowl band (revolution declined) 4 scenes, 13.7 mm; bowl dish-share fallback 5 scenes, no dish model at all (scene-mean median APE 92 % vs 50 % with GT dish); plates band 46 scenes, 2.6 mm. So the dish error is concentrated in ~9 of 35 bowl scenes (food covers the dish, no wall). Plate support is already 2-3 mm. Using the stock model as a curved floor for plates too (`surface` arm) changes nothing (+0.1).

## 3. Variant
`fit_dish(pts, labels, plane, dish_pts, hint)`: (a) dish points = SAM plate/bowl points of the mask lift (label 254; here the GT container mask); (b) bowl (rim >= 30 mm or hinted) = revolution profile with the rim circle from the full rim ring, profile from the visible wall when present, otherwise prior q = 3, floor 6 mm, and the floor capped at the lowest observed food point; plate = stock band fit on the dish points only; (c) the model is always used as the curved floor (prism, footprint, carve floor); points within 1 mm of it stay excluded from the food; (d) no dish points -> the stock result, unchanged. `hint` {kind, diameter_m} selects the branch and bounds the rim radius to +-15 %. Tried and dropped on TUNE: the food-edge contact height as extra profile evidence (bowl support 5.27 -> 5.22/5.60 mm: no gain).
Offline against the GT envelope (TUNE dumps): bowls 6.15 -> 5.27 mm (the five declined and four band-fit scenes become 3-12 mm), plates 2.62 -> 2.50.

## 4. Arms table (strict median APE %, change vs default [95 % scene-bootstrap CI], paired)
| set | n scenes / items | default | subtract | informed | GT dish |
|---|---|---|---|---|---|
| TUNE (v3 train, design) | 82 / 270 | 27.2 | 25.0 (-2.2 [-5.3, +1.0]) | 25.0 (identical) | 23.9 (-3.3 [-6.5, +1.6]) |
| **TEST (v3 train, frozen, once)** | 158 / 546 | 28.1 | **27.1 (-1.0 [-2.7, +1.4])** | 27.1 (identical) | 28.7 (+0.5 [-3.1, +3.7]) |
| TEST bowls | 179 items | 26.5 | 25.3 (-1.3 [-6.7, +3.9]) | same | 31.4 (+4.9) |
| TEST plates | 367 items | 28.5 | 27.3 (-1.2 [-2.5, +1.4]) | same | 27.5 (-1.1) |
| TEST dish-total APE (median over scenes) | 158 | 19.5 | 19.2 (-0.3 [-2.4, +1.2]) | same | 19.6 |
| dev v3 val+test (secondary, default tuned here) | 50 / 147 | 26.4 | 25.7 (-0.7 [-3.4, +1.7]) | | 27.5 (+1.1) |
| v4 test (secondary, not pristine) | 50 / 185 | 36.8 | 36.8 (0.0 [-6.9, +3.8]) | | 35.8 (-1.0) |
TEST dish-support error: plates 2.8 -> 2.6 mm, bowls 3.9 -> 4.0 mm. `informed` (plate/bowl and diameter from GT) is identical to `subtract` in every scene: the dish was already detected, so the hint adds nothing here; it would matter only when detection fails (not simulated). Fit path on TEST: plates band 91, bowls revolution 67 (0 stock fallbacks).

Adoption rule: (1) FAILS (upper CI bound +1.4 > 0); (2) plates and bowls not significantly worse: pass; (3) single-item guard: pass (below); (4) dish total not worse: pass. Not adopted.

## 5. Single-item regression check (NV-3D / MF3D, existing `mf3d_e2e_run`, mode A, orbit, volume auto)
With and without `--dish-subtract`: 299 MF3D scans and 105 NV-3D scans, **0 scans differ in any item volume** (0 errors); median change 0.0 points (limit 0.3). By construction: these scans carry no plate/bowl mask, so `fit_dish` returns the stock result. This is a no-regression guard only; it says nothing about a gain, and a real SAM 3 plate/bowl mask on MF3D/NV-3D was not run (GPU dumps not used).

## 6. Failure cases (TEST, subtract)
- Deep bowls with a steep wall, H >= 70 mm: support error 7-11 mm even with the wall visible (s000082 10.9 mm, s000131 8.2, s000185 7.5, s000124 7.3): the (r/R)^q extrapolation under the food floor.
- Prior-profile bowls (no wall visible; q 3, floor 6 vs truth q 1.9-2.9): s000085 9.8 mm, s000001 7.6 mm. The bowl no-wall unit test shows the same bias (12 % volume error for q 2.5 vs 3).
- Textile tables and low-wall plates were not separable from these runs (no per-table-type dish error was measured).

## 7. What this does NOT show
- Synthetic only; no real plates or bowls. The synthetic bowl is exactly the family the model fits (z = f + (H - f)(r/R)^q): a real-bowl gain or loss is not measured.
- The dish mask is the GT container mask (oracle), not SAM 3 output; mask leakage onto food, shadows and merged plate/bowl/cup prompts are not tested. No real SAM masks on MF3D/NV-3D were used, so the single-item check cannot exercise the new path.
- GT instance masks, oracle names, merge=none: segmentation, naming and merging errors are excluded on purpose. The headline plated error with SAM 3 is larger.
- v3 train is "clean for dish geometry" but not a fresh generator draw (same generator and asset families as the dev sets). Final claim belongs to the sealed v7, not run here.
- The ceiling statement ("the dish is not the lever") holds for strict median APE on these sets; dish-total error of bowls is still 16-18 %.
