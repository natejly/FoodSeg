# MetaFood3D end-to-end: real `foodscan.run_meal` on fake ARKit scans

Run 2026-11-09/10. 299 MF3D objects (up to 3 per category in tar order, sheet Volume >= 20 mL; 290 non-bowl + 9 `X(bowl)`),
each rendered twice (`orbit` = 24 views + 2 overhead, `top1` = one overhead view) and run through the unmodified
pipeline in two ways: **A** = oracle category name + GT masks (geometry + density only), **B** = full pipeline
(Qwen3-VL-8B names -> SAM 3 masks -> lift -> volume -> mass). 1196 runs, 1158 ok (38 B failures: SAM 3 found no food).
No file under `pipeline/foodscan/` was changed.

Code: `pipeline/eval/mf3d_to_scan.py` (render + self-check), `mf3d_e2e_run.py` (names / A / B), `mf3d_e2e_report.py`
(metrics), `mf3d_e2e_ab.py`, `mf3d_e2e_maskstats.py`, `mf3d_e2e_diag.py` (diagnostics), `mf3d_e2e_sheet.py`;
sbatch in `scripts/bouchet/mf3d_e2e_*.sbatch`. Scans: `~/project_cpsc4900/cpsc4900_njl36/data/metafood3d/e2e_scans/{orbit,top1}/<cat>__<inst>/` (6.2 GB).
Files here: `per_object.csv`, `tables.md`, `ab.txt`, `maskstats.csv`, `raw/` (one JSON per run), `gt/` (gt.json per object),
`diag/`, `contact_sheet.png`, `bowl_masks.png`, `fused_vs_gt_overlay.png`.

Jobs: render array 32730293 (10 shards), mesh-volume patch 32733125, A array 32731077 (20 shards, CPU: TSDF fuse is CPU),
B array 32731076 (20 shards, H100/H200: vLLM names, then SAM 3), B re-run after the VLM-empty fix 32737588 (+ last shard
32740696, SAM only), diagnostics 32738462. Smoke: 32730038/32730286/32730291.

## Scan simulator

Format copied from a real iPad scan (`meta.json`, `frames.jsonl` with ARKit camera-to-world, `rgb/*.jpg`, `depth/*.f32` 256x192 LE float32 m,
`conf/*.u8`). Mesh on a table (Z up -> ARKit Y up), orbit elevation 30-50 deg, ~35 cm (more for big objects), azimuth/distance/aim jitter,
depth noise sigma 2 mm, RGB from the mesh texture by ray-cast triangle id + barycentric UV on a procedural neutral table, GT masks.
Deviations: RGB is 960x720 (iPad 1920x1440); no LiDAR edge/flying-pixel artefacts; poses are exact (`--pose-noise-mm/deg` exist, off);
`top1` is the overhead frame repeated 8x because `fuse.py` extracts only voxels with weight > 3 and uses every 2nd frame, so a single
frame fuses to an empty cloud (identical frames = the data of one frame, no noise averaging). `--container` was not tried:
there is no bowl template in the repo and the MF3D bowls differ. Self-check (`python -m eval.mf3d_to_scan --selfcheck`): 400 mL box -> 410 mL orbit, 389 mL top1.
Contact sheet: `contact_sheet.png` (cyan = GT mask outline; an earlier version tinted the mask red and looked colour-swapped; the scans were never wrong:
food RGB (208,227,24) in the rendered JPG vs (172,191,41) fused vs (144,165,28) in the source texture).

## Ground truth

Sheet `Volume` equals the watertight mesh volume (126 watertight objects: median |diff| 0.002 %), so volume ground truth is exact for these.
For the rest the sheet volume is used. Sheet weight / sheet volume gives implausible densities (< 0.3 g/mL) for 4 % of objects (e.g. Lasagna_3: 141 g in 1051 mL),
which is irreducible mass noise. Prior README's perfect-volume floor with leave-one-out category density: mass 24 % MAPE, kcal 29 %.

## Results (median / mean APE %, non-bowl unless stated)

`vol_env` = `volume_envelope_ml`, `vol_solid` = `volume_solid_est_ml` (envelope / ENVELOPE_RATIO, what the mass rule uses for single/leaf/solid kinds).

| run | n ok | vol_env vs sheet | vol_solid vs sheet | vol_env vs mesh (watertight) | mass (pipeline density) | mass (true density x vol_env) | kcal, oracle name | kcal, predicted name |
|---|---|---|---|---|---|---|---|---|
| A orbit | 290 | 26.2 / 43.5 | 16.0 / 31.7 | 23.7 / 32.1 | 32.5 / 60.8 | 26.2 / 43.5 | 34.0 / 67.8 | = oracle |
| A top1  | 290 | 30.7 / 50.6 | 18.2 / 38.0 | 26.8 / 39.0 | 35.7 / 68.0 | 30.7 / 50.6 | 39.6 / 75.5 | = oracle |
| B orbit | 284/290 | 24.1 / 37.8 | 14.6 / 26.3 | 23.5 / 31.8 | 31.1 / 49.7 | 24.1 / 37.8 | 29.6 / 54.4 | 34.6 / 81.5 |
| B top1  | 258/290 | 24.7 / 39.4 | 12.9 / 25.7 | 21.9 / 30.5 | 29.6 / 48.8 | 24.7 / 39.4 | 30.8 / 53.0 | 33.5 / 80.7 |
| bowl A orbit (9) | 9 | 88.3 / 74.9 | 59.6 / 48.2 | 25.7 | 81.3 / 86.5 | | 81.3 | |
| bowl B orbit (9) | 9 | 10.8 / 12.5 | 8.7 / 8.4 | 3.0 | 24.9 / 22.7 | | 25.6 | 25.6 |

kcal here = pipeline mass x leave-one-out category kcal/g from the sheet (a stand-in for FNDDS: compute nodes are offline and `data/nutrition_local.csv`
has 21 foods, so the pipeline's own kcal is null for most MF3D foods). Predicted names map to a sheet category by token overlap. kcal_floor (true weight x category kcal/g) is 0 / 8 %.
Full table incl. all groups: `tables.md`.

Naming (B, orbit non-bowl): top item matches category or Food_Type tokens for **39 %** (31 % top1), exact 26 %; the VLM returned an
empty list for 88/284 (31 % of orbit scans, 120/258 top1) and those run as "food". Among non-empty answers the match is 57 %; many misses are synonyms
(Burger/hamburger, Doughnut/donut, Frankfurter_Sandwich/hot dog), so this is a lower bound; real errors e.g. Tuna_salad -> scrambled eggs, Biscuits -> sushi.
Mask IoU (foreground, per frame): 0.85 orbit / 0.91 top1 non-bowl; bowls 0.54.
Versus prior baselines (README of `results/metafood3d`): 1-overhead plane closing volume median APE 40 -> pipeline top1 27 (vs mesh); 16-view space carving 9 -> pipeline orbit 24;
mass MAPE 24-25 floor -> pipeline mean 49-61 (median 30-35): the mean is dominated by a heavy tail (density/ratio misses on piles, sheet noise), the median is near the floor + 6-10 pts.

## Anomaly 1: B beats A (it should not)

It is compensating errors plus survivorship and bowls, not B being better.

- (a) Survivorship: first B table counted only 233/299 orbit objects (151 scans had no names). After the re-run the paired comparison below uses only objects ok in both (284 non-bowl). B is still a bit better, so survivorship is not the whole story.
- (c) Masks: on non-bowl objects SAM 3 and GT masks are nearly identical (pooled pixels GT/SAM median 1.02, SAM precision 0.99, GT recall 0.97), and A/B volume ratio median is 1.000.
  Split by B's mask IoU (`ab.txt`): IoU >= 0.9 (203 orbit objects): signed volume bias A +26.4 %, B +26.5 %, APE 26.4 vs 26.5. IoU < 0.9 (81): A +26.4 %, B +10.3 %.
  The pipeline's volume is biased high by +24..27 % (plane closing, below); every time SAM misses part of the object (under-segmentation, in top1 also whole-object misses)
  the volume shrinks and the error shrinks with it. Worst examples: Apple_2 B = 1 mL vs A 264 (sheet 234; SAM labelled "food", IoU 0.22),
  Yogurt_1 A 202 / B 61 / sheet 165 (IoU 0.11), Banana3 and Carrot_2 B volume < 0 (mask misses the top, only undersides lift). Where B is lower, B is "better".
  GT masks are not looser in any harmful way: they are pixel-exact silhouettes (no table, shadow or underside pixels exist in the render).
- (b) Bowls: the 9 `X(bowl)` GT masks cover the whole mesh including the bowl and its contents; A volume = 1.5-1.65x B and +88 % vs sheet. SAM 3 labels the bowl **rim** as food and the contents as background (`bowl_masks.png`: GT 13 % of pixels, SAM 6 %, IoU 0.47),
  so B's 11 % error on bowls is an accident of the rim lift (recall 0.55). Treat the bowl rows as unreliable for both A and B; the sheet volume of a bowl object is smaller than the mesh envelope that includes the bowl (Blueberry_1 mesh = sheet = 221 mL watertight, A 278 mL).
- (d) Names/density: A uses the oracle category string as name (`almond`, `chicken breast`), B the VLM string. A hits the density table exactly or by synonym for 262/299, fuzzy 26, kind-median 11.
  kcal_oraclename <= kcal_predname holds (B orbit median 29.6 vs 34.6, mean 54 vs 82). For objects whose predicted name misses, B density / true density is 0.84 (orbit) / 0.79 (top1) and mass APE is unchanged or lower (30.9 vs 31.3),
  i.e. a wrong name does not make mass worse at the median because density errors for the right name are as large (density APE median 22.8 %). Mass error is dominated by density + sheet noise, not naming.

## Anomaly 2: top1 about equals orbit

Geometry diagnostics on the 126 watertight objects (`mf3d_e2e_diag.py`, `diag/`): median signed bias vs the exact mesh volume.

| rule | bias | median APE |
|---|---|---|
| plane closing of the GT mesh itself (ideal height map, no TSDF, no noise) | +31.6 % | 31.6 |
| pipeline `vol_env`, orbit | +23.9 % | 23.9 |
| pipeline `vol_env`, top1 | +27.2 % | 27.2 |
| pipeline `vol_solid` (envelope / ratio), orbit / top1 | +11.3 / +14.2 % | 14.5 / 15.8 |
| space carving from the saved orbit depth frames (2 mm voxels, 4 mm margin) | **+5.7 %** | 5.7 |
| space carving from the single top1 frame | +93.6 % | 93.6 (carving needs side views) |

- `volume.mesh_prism_volume` (volume.py:210) integrates upward-facing triangles minus downward-facing ones over the fused mesh. With an orbit at 30-50 deg
  elevation the TSDF mesh never contains the lower half of a round object or the inside of a bowl-shaped one (`fused_vs_gt_overlay.png`: fused = the visible top shell only; avocado half: GT 83 mL, closed 142 mL), so there are no downward faces to subtract
  and the rule is plane closing regardless of the number of views. The orbit buys only 7 % (pipeline 0.93x the ideal height map). That is the 40 % -> 24 % plane-closing story of the prior README and why more views barely help.
- Not TSDF resolution: pipeline env / GT height-map volume = 0.93, bias +23..26 % at every size (20-60 mL: +23.5 %, 60-150: +26.4 %, >150: +22.4 %). Truncation 8 voxels = 12 mm only matters for items thinner than ~2.5 cm (bacon).
- Support plane is ~0.87 mm too low in every scan (fitted plane vs true table, max 1.07 mm; `plane_off_mm`), adding ~0.087 cm x footprint (~4 mL for 50 cm2, 7 % on a 30 mL item); removing it takes the median bias from +23.9 to +19.1 %.
- Geometry vs GT noise: sheet volume = mesh volume, so GT noise is 0 for volume; the whole 24-27 % vol_env error is geometry (rule bias + 0.9 mm plane). Mass/kcal GT noise comes from weight/volume inconsistency (4 % of objects < 0.3 g/mL) and category density spread.
- Mass effect of perfect geometry (scale pipeline mass by mesh/envelope, same density): median APE 29.1 -> 26.2, mean 56 -> 36. Geometry matters for the tail more than the median.

## The "no VLM names" failures (B, first pass)

Cause: `naming.name_scan` got `{"items": []}` from Qwen3-VL-8B for 151 of 598 scans (25 %; orbit 64, top1 87): the prompt (`PROMPT_SPECIFIC`, naming.py:53) asks for items "on the plate or in the bowl" and
the MF3D renders have no plate, and `name_scan` (naming.py:207-217) retries only for generic words, never for an empty list. My runner then raised "no VLM names".
Fix (glue, `mf3d_e2e_run.py`): an empty list is passed through as `names=[]`, exactly what `run_meal --vlm-names` does (prompt SAM 3 with "food" only); those runs are tagged `vlm_empty` and the 151 failed B files were re-run (job 32737588, 32740696). They now appear as pred_name "food" and count as naming misses.
Remaining 38 B failures ("no items"): SAM 3 found no food (many of them with the "food"-only prompt after an empty VLM answer, some with a wrong name such as yogurt for cottage cheese).

## Ranked fixes (diagnosis only, nothing applied; estimates from the saved data)

1. **Replace plane closing by carving / hull in the volume step** (pipeline: `foodscan/volume.py:210` `mesh_prism_volume`, called from `run_meal.py:item_volume`; reuse the saved depth frames like `eval/mf3d_views.carve_volume` or `diag.carve`).
   Root cause: no downward faces below the visible shell. Offline estimate: volume bias +23.9 % -> +5.7 %, median APE 24 -> 6 on 126 watertight objects. The ENVELOPE_RATIO divisor must then go to 1 for carved volumes (double-correction otherwise). Mass gain is smaller (perfect geometry: median 29 -> 26, mean 56 -> 36) because density dominates.
2. **Support plane offset** (pipeline: `volume.py:68 fit_support_plane_info`, 2 mm RANSAC threshold; the plane sits 0.87 mm below the table): refit to the top of the inlier slab (median of inlier heights above the plane, or tighter threshold + refit). Estimate: vol bias -4.8 pts median (23.9 -> 19.1), larger on small items.
3. **SAM 3 under-segmentation and negative volumes** (pipeline: `segment.py` thresholds / `run_meal.py:item_volume`): volume goes to <= 0 when the mask misses the top (Banana3, Carrot_2, Apple_2; 5 of 284 orbit objects < 5 mL) and 38 B runs find no food; 81/284 orbit objects have IoU < 0.9. Fix: fall back to the generic "food" prompt when the named prompt finds nothing, and flag volume <= 0 as failure instead of reporting 0 mass.
4. **Empty/wrong VLM names** (pipeline: `naming.py:207-217`): retry on `items == []` with a prompt that says "on the table", and add a fallback when still empty. 31 % of scans got no name here. Estimate: naming accuracy 39 % -> ~57 % (the rate among non-empty answers); kcal-by-predicted-name APE mean falls toward the oracle-name 54 % from 82 %.
5. **Density / mass rule** (pipeline: `density_table.py` bulk values, `estimate_mass`): density APE median 22.8 %, 'solid' kind mass APE 65 %, 'pile' 34 %, 'pieces' 32 %, 'single' 13 %. Biggest misses: Lasagna, Fried_rice, Edamame, Peanuts (pile density 0.7 vs sheet 0.2-0.35, partly sheet noise). Calibrate bulk densities per kind on MF3D piles; ceiling is the sheet's own 24 % floor.
6. **Nutrition offline** (pipeline: `nutrition.py:local_per100g`, 21 foods): kcal is null for most foods on compute nodes. Bundle an FNDDS/FDC per-100 g table (or cache `fdc_cache.json` for the sheet's 108 categories); this report used a sheet-derived stand-in.
7. **Bowl objects** (glue + pipeline): GT masks include the bowl, SAM labels the rim; needs a container template (`--container`) before bowls can be scored. Not a pipeline-wide error; excluded from headline numbers.

Housekeeping: `scripts/bouchet/sync.sh code` (rsync --delete of `pipeline/` and `scripts/`) was run 6 times while another session's jobs were present; the dry run before the first sync showed zero deletions, later runs were not re-checked. After the lead's note only my own `mf3d_*` files were copied.
