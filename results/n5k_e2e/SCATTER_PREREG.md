# N5k single-view mass scatter: pre-registration

2026-12-01, branch nov-checkpoint. Written and committed before any APE of an arm below is computed. Code `pipeline/eval/n5k_scatter.py` (diagnostics in `diag`, arms in `arms`). Parents: `PREREG.md`, `MASS_PREREG.md`, `RESULTS.md`, `MASS_RESULTS.md` (B0 TEST: median dish kcal APE 46.9 %, 20.8 % with true mass, 35.0 % with true kcal/g).

Goal behind the goal: find out where the dish-to-dish scatter of single-frame mass (SD of log pred/true 0.57, correlation of log pred and log true 0.81) comes from, and whether a zero-shot geometry fix removes a measurable part of it.

## Rules
- Zero-shot. No scale, offset, density or threshold is fitted on N5k in an adoptable arm. Diagnostics may use ground truth freely and are labelled so.
- TUNE (the 100 dishes of `PREREG.md`) for diagnosis and development. TEST is a reused held-out (B0 was scored once on it): it is scored ONCE at the end, for the single pick below plus S0, and the write-up says so.
- CPU only; stored SAM 3 label maps (arm B0, Qwen3-VL-8B names, C1 config) and stored depth; no GPU, no OpenAI.
- Cluster access: the Bouchet session was denied (Duo) partway through this work, after TUNE seg + depth and 163 of the 507 TEST depth frames were copied. TEST seg maps (`runs/test/seg`) were not copied. If cluster access does not come back the TEST scoring cannot run and the write-up says so; nothing else is substituted for it.

## Exploration already done on TUNE before this file (disclosed, diagnostic, uses GT)
Per-dish geometry and coverage rows (`scatter/tune_diag.json`), and a comparison of support-surface variants by the spread of log(V_union x table density of the TRUE ingredient mix / GT mass) on TUNE (the "true-composition density" is a diagnostic: it uses GT ingredient names). Variants tried: ring plane (B0), wider rings (5-40, 5-60, 15-45 px), global quadric surfaces through ring pixels, a height deadband, a percentile floor from inside the mask, and a piecewise-linear interpolated floor through the ring pixels. Only the interpolated floor reduced the spread (robust SD of the log error 0.44 to 0.28-0.32 for three different ring widths); wider rings and global quadrics were worse. So the arm below is the single direction the diagnosis supports; its constants are fixed a priori (the B0 ring and band), not chosen from that grid.

## Arms (all from the stored label maps and depth)
- **S0** = B0 = M0 (recomputed in the new code; asserted equal to the stored `mass/tune_mass_raw.json` M0 mass within 1 %).
- **S1, local floor under the food**. Support surface: instead of the plane through the ring, the floor f(x, y) (height above the B0 ring plane, per image pixel) is the piecewise-linear (Delaunay) interpolation of the ring pixels' height over the union of all food masks, with nearest-ring-pixel fallback outside the ring hull. Ring = pixels 5-25 px outside the union (as B0), with valid depth, whose height above the B0 ring plane lies within +-20 mm (the band of `fit_support_plane_info`; ring pixels on other items, rims and dropouts are excluded). Up to 6000 ring pixels, seeded subsample. Item thickness t(x, y) = clip(h - f, 0, 150 mm); item volume = sum of t x pixel area over its 3x3-eroded mask pixels with valid depth, invalid pixels in the item take the item's mean t (B0 rule); footprint as B0; height for the thin-layer rule = 98th percentile of t. Pricing, density kinds, L1 kcal/g, the 150 px item filter and everything else exactly as B0. Dishes with fewer than 50 valid ring pixels use B0's plane (floor 0).
- **S2** is not defined here. Allowed: at most one further arm, defined by an amendment appended to this file after S1 has been scored on TUNE and its residual diagnosed, and before S2 is scored. Whatever is added, it must be zero-shot and geometric or rule-based (no fitted scale).

## Endpoints (per arm; GT dish mass and kcal from the metadata)
Dish mass APE and dish kcal APE (median, mean, % within 10 %), MAE/mean-GT, mass bias, O-mass and O-kcalg oracles, items per dish. Paired dish bootstrap (2000, seed 0) of arm minus S0 for kcal APE mean and median and mass APE. Report code: `eval.n5k_mass_report.arm_stats` and `paired`.

## Selection and decision
- TUNE pick: the arm among S1 (and S2 if registered) with the lowest TUNE median dish kcal APE; adopt only if the gain over S0 is at least 2 points (as MASS_PREREG) AND the paired mean-APE CI does not include a worsening (upper end of the mean difference below 0 or the median difference at least 2 points better).
- TEST, once: the pick vs S0 (paired). "Clearly better" = paired CI of the mean kcal APE difference excludes 0 and the median difference is negative. Otherwise "not better" and reported as such. No other arm is scored on TEST.
- Report the distance to < 10 % and the oracle floors (true mass: 20.8 %, true kcal/g: 35.0 % on TEST for B0).
- `foodscan` defaults are not changed; a mapping onto the orbit pipeline's plated path is described, not applied.

## Amendment 1 (2026-12-01, after S1 was scored on TUNE for the first time, before anything else)
Added a control arm **S1n** = the S1 code path (per-pixel thickness sum, invalid pixels take the item's mean thickness) with the floor set to the B0 ring plane (floor = 0). It is not a candidate; it isolates how much of the S0 -> S1 change comes from the floor and how much from the per-pixel volume code (B0 uses `height_map_volume`, a 2 mm grid that does not count invalid pixels except by interior hole fill). First S1 TUNE look: median kcal APE 52.5 -> 42.3, mass median APE 31.9 -> 21.0, mean kcal APE 73.3 -> 77.0 (the mean is dominated by one glossy juice-cup dish, mass APE 882 % under S1; no depth on about half its pixels).
