# SAM 3D real-scan volume: improvements sprint (2026-10-18)

Scans 20261017_213105_scan and 20261017_212836_scan; items kiwi (truth 90.5 mL / 95 g) and sweet potato (252 mL / 270 g).
Code: `pipeline/eval/sam3d_real/improve/` (harness `common.py`, `baseline.py`, `scale_methods.py`, `frame_select.py`,
`fusion.py`, `plane_clip.py`, `combine.py`; truth in `scans.json`). Raw outputs: `results/sam3d_real_improve/*`.
Literature: `lit_review.md` (this folder).

![Figure 1. SAM 3 item masks (kiwi green, sweet potato orange) on RGB frames of both Oct 17 scans; these masks drive SAM 3D and the LiDAR item points.](figures/sam3d/fig1_scan_masks.png)
*Figure 1. SAM 3 item masks (kiwi green, sweet potato orange) on RGB frames of both Oct 17 scans; these masks drive SAM 3D and the LiDAR item points.*


Note on the baseline: ICP in `analyze_real.py` is rigid, so pm/aligned == pm/raw (SAM 3D's own scale) and
mono/aligned == mono/extent_matched. The +43/+52% kiwi numbers are the unscaled pm path.

![Figure 2. Baseline for the kiwi (scan 213105): input + SAM 3 mask, SAM 3D mesh, and the mesh aligned to LiDAR (blue), 143 mL / 133 mL per frame vs truth 90.5 mL.](figures/sam3d/fig5_baseline_213105_kiwi.png)
*Figure 2. Baseline for the kiwi (scan 213105): input + SAM 3 mask, SAM 3D mesh, and the mesh aligned to LiDAR (blue), 143 mL / 133 mL per frame vs truth 90.5 mL.*


![Figure 3. Same baseline view for the sweet potato (scan 213105); the 212836 scan versions are in figures/sam3d/fig5_baseline_212836_*.png.](figures/sam3d/fig5_baseline_213105_sweet_potato.png)
*Figure 3. Same baseline view for the sweet potato (scan 213105); the 212836 scan versions are in figures/sam3d/fig5_baseline_212836_*.png.*


## Main table

Signed % error, order kiwi 213105 / sweet potato 213105 / kiwi 212836 / sweet potato 212836.
Spread = (max-min)/median of per-frame volumes, mean over items ("-" = single whole-item estimate). MAPE / median APE in %.
Row f uses all scan masks, so it does not depend on the SAM 3D frame count.

| Method | base (2-3 fr) | MAPE / medAPE | more (12 fr) | spread | MAPE / medAPE | more30 (30 fr) | spread | MAPE / medAPE |
|---|---|---|---|---|---|---|---|---|
| baseline pm/raw (= pm aligned) | +52/-3/+43/+15 | 28.4 / 29.0 | +60/-12/+52/+23 | 74 | 36.7 / 37.5 | +62/-10/+43/+7 | 103 | 30.3 / 26.3 |
| a pm/ext median | -7/+6/+11/+5 | 7.2 / 6.2 | -11/+2/+9/-4 | 69 | 6.5 / 6.3 | -8/0/+12/+1 | 88 | 5.2 / 4.5 |
| b pm/ext trim20 | -7/+6/+13/+5 | 7.6 / 6.2 | -10/-1/+8/-3 | 69 | 5.3 / 5.3 | -8/-3/+12/0 | 88 | 5.8 / 5.4 |
| c mono/ext MAD | -4/+9/+17/-4 | 8.4 / 6.6 | -11/-6/+3/-2 | 76 | 5.5 / 4.5 | -9/-5/+13/-9 | 85 | 8.8 / 8.9 |
| d pm/ext SDF fusion | -2/+6/+21/+6 | 8.8 / 6.3 | -3/0/+14/0 | - | 4.1 / 1.3 | -1/0/+20/+2 | - | 5.7 / 1.6 |
| e mono/ext re-seated | +5/+13/+26/-1 | 11.3 / 9.0 | -3/-2/+12/+1 | 45 | 4.5 / 2.6 | -1/-5/+22/-5 | 64 | 8.1 / 4.7 |
| f hull(f10) x LiDAR heightmap | +8/+6/+5/+2 | 5.0 / 5.3 | same | - | 5.0 / 5.3 | same | - | 5.1 / 5.4 |
| g pm/ext3 median | 0/-4/+11/0 | 4.0 / 2.3 | -2/-10/+8/-3 | 56 | 5.6 / 5.5 | -1/-8/+9/-5 | 77 | 5.6 / 6.5 |
| **h mean(d, f)** | +3/+6/+13/+4 | 6.5 / 5.1 | +3/+3/+9/+1 | - | **3.9 / 2.8** | +4/+3/+12/+2 | - | **5.2 / 3.3** |
| mono/ext3 median | -10/-2/-2/0 | 3.4 / 2.0 | -9/-11/+1/-5 | 55 | 6.4 / 6.7 | -5/-11/+4/-10 | 61 | 7.2 / 7.3 |

Bootstrap 95% CI of MAPE over the 4 item-scans (base / more / more30): a 5-10 / 3-10 / 1-10; d 3-17 / 0-10 / 1-15;
f 3-7 everywhere; h 4-11 / 1-8 / 2-10. The CIs overlap heavily, so the ranking among a-h is mostly noise.
Per-frame spread of 45-100% comes from a few bad frames (sweet potato, top-down views); median, MAD and fusion are much tighter.

![Figure 4. Volume per method vs truth (dashed), 12 frames per item, with signed % error; baseline own-scale and ICP aligned are the same number (rigid ICP). Methods are those of rows baseline, a, f, h in the table; values from combine_more.](figures/sam3d/fig3_volume_by_method_12fr.png)
*Figure 4. Volume per method vs truth (dashed), 12 frames per item, with signed % error; baseline own-scale and ICP aligned are the same number (rigid ICP). Methods are those of rows baseline, a, f, h in the table; values from combine_more.*


![Figure 5. Same comparison with all 30 frames per item (combine_more30).](figures/sam3d/fig3b_volume_by_method_30fr.png)
*Figure 5. Same comparison with all 30 frames per item (combine_more30).*


## Per idea

1. **Robust metric scale** (`scale_methods.py`): similarity ICP (trimmed, one-sided), RANSAC-Umeyama, render-depth
   consistency (z-buffer vs masked depth, log-scale grid, bottom on plane), extent variants vs fused LiDAR.
   ICP / RANSAC / render are all worse than extent matching (more: pm/render 15.9, pm/ransac 17.6, pm/icp 18.7,
   mono/render 17.1 MAPE; render underestimates, sweet potato -20 to -27%). Render cost does not flag bad frames
   (Spearman +0.19, wrong sign). Best is ext3 (adds a height term): pm 4.0 base / 5.6 more, which is within noise of
   the current extent_matched. Partial single-view depth can't constrain scale as well as the full-scan LiDAR extent.

![Figure 6. Kiwi, scan 213105 frame 000000: SAM 3D mesh before (own scale, 143 mL) and after extent scaling (x0.82, 80 mL), projected into the camera frame over the SAM 3 mask (white dashed) and LiDAR points (blue); lower row the same meshes vs LiDAR in an oblique view. Single-frame illustration, scaled about the mesh centroid and seated on the table plane.](figures/sam3d/fig2a_kiwi_scale_before_after.png)
*Figure 6. Kiwi, scan 213105 frame 000000: SAM 3D mesh before (own scale, 143 mL) and after extent scaling (x0.82, 80 mL), projected into the camera frame over the SAM 3 mask (white dashed) and LiDAR points (blue); lower row the same meshes vs LiDAR in an oblique view. Single-frame illustration, scaled about the mesh centroid and seated on the table plane.*


![Figure 7. Sweet potato, scan 213105 frame 000009: before (216 mL) and after extent scaling (x1.08, 276 mL). A single frame can overshoot (truth 252 mL); the per-item median over frames is what the report uses.](figures/sam3d/fig2b_sweet_potato_scale_before_after.png)
*Figure 7. Sweet potato, scan 213105 frame 000009: before (216 mL) and after extent scaling (x1.08, 276 mL). A single frame can overshoot (truth 252 mL); the per-item median over frames is what the report uses.*

2. **More frames + selection** (`frame_select.py`): pm/ext mean |err| vs N = 14.4 (1), 10.9 (2), 8.7 (3), 7.8 (5),
   6.9 (8), 6.5 (12); std 18% -> 3%. Plateaus at 8-12 frames, and 30 frames gives no further gain. A-priori quality
   filtering hurts (pm/ext 6.5 -> 10.0), and a quality-weighted median gives 8.7. Only mesh-silhouette IoU correlates,
   weakly (rho -0.2 to -0.4). Sharpness, area, elevation and distance don't. trim20 / MAD are within noise of the median.

![Figure 8. Left: mean |error| vs frames per item (bootstrap, 12-frame pool; stars are the full 30-frame MAPE). Middle: resampling std of the estimate. Right: per-frame range (max-min)/median for the full sets of 2-3, 12 and 30 frames (30 frames has no bootstrap curve in the saved results).](figures/sam3d/fig4_frames_error_spread.png)
*Figure 8. Left: mean |error| vs frames per item (bootstrap, 12-frame pool; stars are the full 30-frame MAPE). Middle: resampling std of the estimate. Right: per-frame range (max-min)/median for the full sets of 2-3, 12 and 30 frames (30 frames has no bootstrap curve in the saved results).*

3. **Multi-view fusion** (`fusion.py`, 1.5 mm world grid, ARKit poses): SDF fusion of extent-scaled pm meshes 4.1% (12 fr).
   Plain visual hull is +21%, because the views are all 51-82 deg elevation and nothing carves the top. LiDAR heightmap
   alone is 30%. Carving SAM 3D meshes with the hull over-trims (14-19%). Fusing raw-scale meshes keeps the kiwi bias
   (+56-69%), because fusion can't fix a shared scale error. Pose drift is small (mask reprojection 0.90-0.94 in-mask).
4. **Support-plane clipping** (`plane_clip.py`): clipping or rest-contact at the global plane has no effect
   (pm/ext 6.5 -> 7.0 / 6.7). A local RANSAC ring plane is biased (~3 deg, ~6 mm) and worse. Penetration and gap are not
   a quality signal. Drop it.
5. **Extra from literature, hull x heightmap**: the hull trims the footprint and the heightmap caps the top. 5.0-5.1% on
   every dataset, max |err| 7.9%, always slightly positive. Needs no SAM 3D.

## Recommendation

1. Use SAM 3D pm with extent matching, never the raw pose scale (+26-31% bias, kiwi +43-62%).
2. Use 8-12 well-spread frames per item, median aggregation (trim20 / MAD equivalent), no quality weighting, no ICP/render scale.
3. Report h = mean(SDF-fused pm/ext, hull(f10) x LiDAR heightmap): 3.9% MAPE (12 fr), 5.2% (30 fr), max |err| ~12%.
4. Use the disagreement between d and f as an uncertainty flag (kiwi 212836: d +14-20%, f +5%).
5. Drop plane clipping and hull carving of meshes. Treat ~4-5% MAPE as unverified until the protocol below is run.

## Caveats

n = 4 item-scans of 2 roughly convex foods. Differences of 1-2 MAPE points are noise. Kiwi 212836 (+9 to +26% for SAM 3D
methods) drives most of the error. Nothing was fit to truth, but design choices (ext3, f10, dilation 2) were made while
looking at these scans, so the numbers are optimistic. A held-out set is required.

## Evaluation protocol for confident conclusions

- **Foods (8-10, varied shapes):** round (kiwi, orange, egg), elongated (sweet potato, banana, cucumber), flat (pancake,
  bread slice, cookie), irregular (potato, broccoli), pile (rice in a bowl, nuts), concave (halved avocado, bell pepper).
  Include one item < 50 mL and one > 400 mL. Two placements each, giving 16-20 item-scans. Vary the capture elevation,
  with some lower 30-50 deg views, so the hull can carve the top.
- **Truth:** water displacement (cling-film for porous foods, +/-3-5 mL) and weight.
- **Report:** MAPE, median APE, signed bias, max |err|, bootstrap 95% CI over item-scans (`combine.summ`), breakdown by
  shape class, error vs frame count. Baselines are pm/raw, pm/ext, and hull x heightmap alone. Freeze settings on 3-4
  items and test on the rest.
- **Adding a scan:**
  1. Capture, then lift / segment on the cluster as usual (`real_alt/scans/<scan>` with `lift.npz`, `frames.jsonl`, `masks/`).
  2. Add `"<scan>": {"<item>": {"truth_ml": X, "truth_g": Y}}` to `pipeline/eval/sam3d_real/improve/scans.json`.
  3. Build views and run SAM 3D: `build_views.py ... --n 30 --even --elev 15 80` (see the improve README; check the
     argument order with `--help`), then `sbatch --exclude=a1127u05n01 scripts/bouchet/sam3d_real_more30.sbatch`.
  4. Rsync `views/`, `sam3d_out/`, and the scan's `lift.npz`, `frames.jsonl` and `masks/` into the local `data/` mirror.
  5. `cd pipeline/eval/sam3d_real/improve && ~/.venvs/s3d/bin/python combine.py more30`
     (a new `data/sam3d_real_<name>` dir runs as `combine.py <name>`).
