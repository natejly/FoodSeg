# N5k dish-mass lever: pre-registration

2026-12-01, branch nov-checkpoint. Written and committed before any TUNE scoring of the new arms (no APE of M1-M5 has been computed). Code: `pipeline/eval/n5k_mass.py`. Parent: `PREREG.md`, `RESULTS.md` (B0 TEST: median dish kcal APE 46.9 %; with true mass 20.8 %; with true kcal/g 35.0 %).

Goal behind the goal: find out whether the 26-point mass lever is recoverable from the stored single-frame SAM 3 output with geometry-only changes, zero-shot, and say honestly how far < 10 % dish kcal stays.

## Rules
- Zero-shot. Nothing is fit on N5k in any adoptable arm: no learned or global scale. The only tuned things are the M2 thresholds below, chosen on TUNE (100 dishes) from a stated grid; they are geometric thresholds (pixels, boundary fractions), not scales. Any variant with a scale calibrated on N5k would be labelled "non-zero-shot diagnostic" and is not part of the selection.
- Develop on TUNE (the same 100 dishes as `PREREG.md`). TEST (506 scored dishes) was already looked at once for B0 and is a reused held-out: it is scored ONCE, for the single pick below plus M0, after selection. No other arm is scored on TEST.
- CPU only, stored SAM 3 outputs (`runs/{tune,test}/seg/*.npz`, arm B0 = Qwen3-VL-8B names, C1 config) and the stored depth. No GPU, no OpenAI.

## What the stored data can and cannot test
The stored SAM output is the label map after `foodscan.segment.refine_frame` (one label per pixel), not the raw overlapping instance masks. Overlapping or nested masks therefore cannot double count in B0 by construction: per-item volumes are summed over disjoint pixel sets under one ring plane. The hypothesis is tested in the form that is testable: (a) the diagnostic ratio V_union / sum of item volumes (B0 per-item eroded, per-item grid), which isolates what is lost or gained by computing the union once; (b) pixel-disjointness is verified (assert) on every dish. Raw-mask NMS/containment dedupe would need new SAM inference (GPU) and is not run; the containment idea is implemented on label maps as "nested fragment merge" (below). This limitation is reported in the results.

## Arms (all from the same label maps and depth; ring plane as in B0 unless M4 changes the mask)
- **M0** = B0 (stored per-item geometry, V1, recomputed in the new code and asserted equal to the stored numbers).
- **M1, union volume**: V_union = `height_map_volume` of the backprojected union of all item masks (3x3 erosion of the union, 0 < h < 0.15 m, ring plane), computed once. Item ownership = pixel-wise: each item's share is the sum over its pixels of (height above plane clipped to [0, 0.15 m]) x pixel area (no-depth pixels take the item's mean valid height); item volume v_i = share_i x V_union, so the items sum exactly to V_union. Each item is priced as B0 does (`estimate_mass` kind rules, bulk table, L1 kcal/g) from v_i, its footprint and its 98th-percentile height. Dish mass = sum of item masses (equals V_union x ownership-weighted mean effective density; differs only for the thin-layer rule).
- **M2, mask cleanup** on the label map, before geometry (per-item volumes as M0):
  1. drop items under T px (T in {150 (= B0, off), 300, 600}) and items with zero volume (no pixel above the plane);
  2. nested-fragment merge ("containment dedupe" on disjoint maps): item A is merged into item B when at least X of A's boundary pixels (4-neighbourhood, 1-px) touch B, B is larger than A, and area(A) < 0.25 area(B); X in {off, 0.6, 0.8};
  3. unnamed-fragment merge: an unnamed "food" item is merged into the named item with which it shares the longest boundary, provided the shared boundary is at least 10 px; U in {off, on}.
  Grid: 3 x 3 x 2 = 18 configs; selection = lowest TUNE median dish kcal APE; the lexicographic tie-break is fewer changes (closest to B0).
- **M3** = M1 geometry on the M2 (selected config) label map.
- **M4, plate/container check**: where `eval.nutrition5k.dish_volume` finds a dish on the scale (`dish_rim_mm` >= 50 mm; not the off-scale fallback), mask pixels that are container, not food, are removed from the food mask before the ring-plane fit and volume: (i) pixels within 8 mm of the dish rim height above the counter (rim ridge), and (ii) pixels whose food thickness above the fitted dish surface is under 2 mm. Fixed thresholds, no grid, no off-scale effect (those dishes unchanged).
- **M5** = M3 + M4 (extra, pre-registered here so it is not a post-hoc arm).

## Endpoints (per arm, per dish: GT mass and GT kcal from the N5k metadata)
Dish mass APE and dish kcal APE (median, mean, % within 10 %), MAE / mean GT (mass and kcal), items per dish, zero-volume items, share of predicted mass in unnamed items, mass bias. Oracle isolation: arm mass x true dish kcal/g (O-kcalg) and true mass x the arm's own mass-weighted kcal/g (O-mass). Paired dish bootstrap (2000 resamples, seed 0) of each arm minus M0 for kcal APE (mean and median), mass APE.

## Selection and decision
- TUNE: pick the arm (M1-M5, M2 at its selected config) with the lowest TUNE median dish kcal APE. If the pick improves TUNE median kcal APE by less than 2 points over M0, the pick is "no arm" and TEST scores M0 only, reported as "no adoptable change".
- TEST, once: pick vs M0. "Clearly better" = paired bootstrap CI of (pick minus M0) mean kcal APE excludes 0 and the median difference is negative. Otherwise "not better".
- Report how far the pick gets toward < 10 % and what remains (oracle floors: true mass gives 20.8 %, true kcal/g gives 35.0 % for B0).
- If clearly better: describe how it maps onto the orbit pipeline's plated path (union volume vs per-item carve). `foodscan` defaults are not changed.

## Amendment 1 (2026-12-01, before any APE was computed)
A 5-dish TUNE smoke run (masses only, no ground truth compared; M0 reproduced the stored B0 geometry exactly) showed M4 criterion (i), "within 8 mm of the dish rim height", removes about 90 % of the food: `dish_volume`'s rim height is the 97th percentile of all dish pixels including heaped food, so food tops sit within 8 mm of it. Criterion (i) is dropped. M4 = criterion (ii) only: mask pixels whose food thickness above the fitted dish surface is under 2 mm (rim, wall and bare plate lie on that surface by construction). Everything else unchanged. Also: BLAS threads pinned to 1 (local runs hang otherwise); no effect on results.
