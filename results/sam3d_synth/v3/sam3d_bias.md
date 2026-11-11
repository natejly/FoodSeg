# Why SAM 3D volume is biased low on nvpilot_v3 (analysis only)

Set: the 111 val+test items of `tables_v3.md` (reproduced exactly: ext-scaled median signed -39.7 %, median APE 47.9, total -35.9 %; max |diff| of per-item ext_ml vs rows_A = 0.00 %).
Code: `pipeline/eval/sam3d_bias_diag.py` (Slurm, 6 CPU shards, private dir `$PROJ/bias_diag`, code tree s3d_repoA), `sam3d_bias_meshvol.py`, tables by `sam3d_bias_report.py`.
Raw per-item/per-view rows: `sam3d_bias.rows.json`, `sam3d_bias_meshvol.json`. No foodscan / mf3d_* file touched, nothing committed.

## Verdict

The bias is **not** an under-coverage scale problem. SAM 3D's pm pose scale is already metric on these scenes (raw mesh vs GT extents: height 1.01, long axis 1.00, short axis 1.09),
so extent matching changes almost nothing (s_ext median 0.96; raw pm -39.8 %, ext -39.7 %). The missing volume is a **shape effect**: at the right extents the SAM 3D mesh fills only ~60 % of the box
the GT fills (box-fill ratio 0.62; 0.59 soft, 0.56 stacked). It is concentrated in **soft (MPM) items (n=73, median -42.6 %)** and **stacked items (n=52, -49.3 %)**; isolated rigid items are close to unbiased.

| H | holds? | key numbers (median signed % unless noted) |
|---|---|---|
| H1 scale from under-covered cloud | **No** (<= ~7 of 40 points) | fused cloud covers 0.90 of GT height-map volume (0.97 unstacked, 0.76 stacked); fused/GT extents: L 0.96, h 0.98; s_ext median 0.96. Re-scaling with GT extents (same formula): -39.7 -> **-32.5** (total -35.9 -> -33.2); 3-axis GT extents (gt3): -38.1. Spearman(error, coverage) +0.21, (error, stacked frac) -0.26: real but weak. |
| H2 shape prior | **Yes, main cause** | with GT hull scale (pm mesh scaled so its convex hull = GT hull) the bias vanishes: all **-0.1** (APE 27.5), soft -1.9, rigid +3.3. Median raw/GT = 0.60 = box ratio 1.07 x box-fill ratio 0.62. Spearman(ext error, box-fill ratio) = **+0.86**, R^2 of log fill ratio on ext error 0.77; fill explains ~62 % and extents ~39 % of Var(log raw/GT). SAM 3D convex hull = 1.06 x GT solid volume while the GT hull is 1.33 x GT solid: the mesh is a smaller envelope (rounder/pointier) at the same bbox, not hollow (solid/hull 0.67 mesh vs 0.75 GT). Worst kinds: pile -63.7, piece -43.5; leaves +152 and small rigid +57 are over-estimates (GT solid tiny / several pieces merged into one blob). |
| H3 registration / pose | **No** | ext_ml is the raw mesh volume x s_ext^3: it is never clipped, so table/container clipping cannot lower it. Fraction of the ext mesh below the support: median 0.01 (rigid 0.00, soft 0.02); ICP onto the fused points: median rotation 12.7 deg (rigid 19.3), 4 % of views fail (dropped, as in the original eval). Spearman(error, clip fraction) +0.09 n.s.; for rigid the sign is opposite to H3. |
| H4 partial 2D mask | **Partly (stacked only)** | visible/amodal mask area: 0.85 median (stacked 0.68, unstacked 0.96). Items with vis/amodal < 0.6 (n=23): ext -54.3, box-fill 0.43; >= 0.9 (n=41): ext -28.1, box-fill 0.67. But within stacked items Spearman(error, vis/amodal) is +0.10 (p=0.50), mask pixel count rho +0.01, and small items are not biased low (<15 mL: ext -3.2, raw +19.5). Unstacked soft items are still -40.3, so masks do not explain the bulk. |
| H5 different pipeline variant | **No for scale; method h does not transfer** | the synth eval is the real sprint's variant (a) pm/ext: same `baseline_row`, s_ext = sqrt(h ratio x L ratio), median over views. Real-sprint variants run on the synth items (signed %, median / APE): pm raw -39.8 / 49.9; a pm/ext -39.7 / 47.9; d SDF fusion -37.8 / 50.3; f hull_f10 x height map **+243.9** / 243.9; h mean(d,f) **+94.2** / 94.2. f fails because the visual hull stays ~4.4x too big in 3-5 item plates (hull_f10 / GT median 4.39; the carve rule leaves pixels of other food uncarved), not because of SAM 3D. |

By group (ext, median signed / median APE; Table 1): all -39.7 / 47.9; rigid -12.6 / 49.7; soft -42.6 / 47.9; stacked -49.3 / 55.7; not stacked -22.9 / 43.8; rigid unstacked +1.4 / 35.6; rigid stacked -45.0 / 62.6 (total -64.6);
soft unstacked -40.3; soft stacked -53.0; size <15 mL -3.2; 15-60 mL -63.7; >=60 mL -39.7 (soft -42.5, rigid -14.6).

Measurement note (Table 7): the reported SAM 3D volume (`common.local_volume`, voxel pitch = extent/160) is the tightest measure of the mesh. A fixed 1.5 mm voxel fill (the fusion grid of d/placed meshes) is 22 % larger, 3 mm is 72 % larger, the convex hull 48 % larger (they overshoot by about area x pitch / 2); the trimesh signed volume is useless (inner shells, median 8 components). So the low volume is a property of the mesh, not of the voxel measurement. This also inflates any fixed-pitch estimate of small items (the "placed median" column, +17.7 % on rigid).

## Do the 4 real items resemble synth isolated rigid items?

Mostly yes in kind, and the two results are consistent, with caveats. The real items (kiwi 90.5 mL, sweet potato 252 mL) are single compact rigid solids with no neighbours and 200-300 frames. The matching synth subset (rigid, <10 % stacked, single/piece, GT >= 60 mL; n=9, 3 distinct foods: meatloaf, half-bread-loaf, chicken-sandwich) gives
ext -10.7 % median (APE 14.6), raw -26.6, GT-hull-scaled +1.0 (APE 5.6); coverage 0.95, s_ext 0.92. All rigid unstacked (n=22): ext +1.4, APE 35.6. So SAM 3D is not strongly biased on isolated rigid items (real a: bias -1.1 %, MAPE 6.5; h: +3.9 %, MAPE 3.9), consistent with the synth bias living in soft and stacked items that the four real items do not contain.
Caveats: (i) the sign of the raw pm error differs (real kiwi +60 / +52 %, the extent scaling shrinks it; synth raw is -27 % on the same kind), so the real result validates the ext rule only where pm scale is off, not where shape is off; (ii) the synth look-alike set is noisy (chicken-sandwich -87 %, half-bread-loaf -31..+53 %, meatloaf -40..+5 %), APE 14.6 vs real 6.5 on 4 items; (iii) synth has 12 views from a 24-frame scan and real 12 of 200-300.

## Tables

Cells are `median signed % / median APE % / mean signed %` (volume vs GT solid volume gt_ml), per-item median over its views. Total = sum(est)/sum(GT)-1.

## Table 1. Bias by group and estimator (H1, H2)

| group | n | raw (pm scale) | ext (a, reported) | ext, GT extents (gt2) | ext3, GT extents (gt3) | pm scaled to GT hull | total bias ext | total bias gt2 |
|---|---|---|---|---|---|---|---|---|
| all | 111 | -39.8 / 49.9 / -16.2 | -39.7 / 47.9 / -14.2 | -32.5 / 46.2 / -5.0 | -38.1 / 47.2 / -21.7 | -0.1 / 27.5 / +11.5 | -35.9 | -33.2 |
| rigid | 38 | -27.4 / 52.7 / +12.7 | -12.6 / 49.7 / +11.5 | -10.5 / 45.6 / +16.7 | -29.8 / 48.2 / -7.6 | +3.3 / 47.2 / +35.7 | -31.2 | -28.4 |
| soft/topping | 73 | -40.8 / 47.3 / -31.3 | -42.6 / 47.9 / -27.6 | -37.0 / 46.2 / -16.3 | -41.3 / 47.2 / -29.1 | -1.9 / 23.1 / -1.1 | -37.6 | -34.9 |
| stacked >=10% | 52 | -45.9 / 54.0 / -29.7 | -49.3 / 55.7 / -40.4 | -37.4 / 48.0 / -28.6 | -44.4 / 52.0 / -34.7 | +5.2 / 39.3 / +13.3 | -47.8 | -43.1 |
| not stacked | 59 | -27.1 / 45.9 / -4.4 | -22.9 / 43.8 / +8.9 | -21.6 / 43.5 / +15.8 | -37.7 / 41.9 / -10.3 | -1.1 / 21.7 / +9.9 | -28.8 | -27.2 |
| rigid, not stacked | 22 | -21.7 / 44.7 / +32.9 | +1.4 / 35.6 / +39.5 | +8.9 / 42.5 / +41.9 | -9.4 / 34.5 / +6.3 | +3.3 / 29.5 / +44.2 | -19.9 | -17.7 |
| rigid, not stacked, kind!=pile | 16 | -11.9 / 44.7 / +59.2 | +6.1 / 35.6 / +60.8 | +8.9 / 45.6 / +62.7 | -8.8 / 34.5 / +23.3 | +4.5 / 29.5 / +73.3 | -20.1 | -17.8 |
| rigid, stacked | 16 | -44.6 / 82.1 / -15.1 | -45.0 / 62.6 / -27.1 | -34.3 / 53.2 / -17.8 | -46.6 / 65.4 / -26.7 | +0.6 / 54.1 / +24.1 | -64.6 | -59.8 |
| soft, not stacked | 37 | -34.6 / 45.9 / -26.6 | -40.3 / 45.3 / -9.3 | -36.9 / 46.7 / +0.3 | -39.5 / 47.2 / -20.2 | -3.6 / 19.2 / -10.5 | -32.9 | -31.6 |
| soft, stacked | 36 | -45.9 / 50.1 / -36.2 | -53.0 / 54.0 / -46.3 | -39.2 / 44.4 / -33.5 | -43.6 / 48.1 / -38.3 | +5.2 / 31.9 / +8.6 | -44.1 | -39.5 |
| size small <15 mL | 21 | +19.5 / 62.9 / +61.5 | -3.2 / 42.6 / +47.5 | +47.7 / 67.2 / +74.8 | +0.0 / 58.2 / +36.4 | +22.7 / 50.8 / +98.8 | +44.0 | +69.1 |
| rigid, size small <15 mL | 12 | +139.5 / 139.5 / +145.6 | +57.4 / 57.4 / +99.0 | +68.9 / 68.9 / +112.0 | +71.5 / 71.5 / +70.9 | +144.2 / 144.2 / +179.2 | +84.7 | +96.1 |
| soft, size small <15 mL | 9 | -62.4 / 62.4 / -50.6 | -34.3 / 38.2 / -21.2 | -21.6 / 58.1 / +25.4 | -29.4 / 47.6 / -9.5 | -46.3 / 47.2 / -8.4 | -20.6 | +26.3 |
| size medium 15-60 | 29 | -65.4 / 65.4 / -51.9 | -63.7 / 70.0 / -15.7 | -40.4 / 53.9 / -6.7 | -45.6 / 51.8 / -28.7 | -18.0 / 43.0 / -14.3 | -9.8 | -2.3 |
| rigid, size medium 15-60 | 15 | -79.2 / 79.2 / -62.9 | -63.7 / 64.7 / -34.4 | -43.5 / 51.9 / -31.7 | -57.1 / 57.1 / -51.4 | -53.6 / 53.6 / -37.5 | -32.9 | -30.7 |
| soft, size medium 15-60 | 14 | -52.4 / 59.6 / -40.2 | -59.1 / 79.7 / +4.2 | -28.6 / 56.7 / +20.0 | -30.6 / 50.2 / -4.5 | +7.9 / 26.0 / +10.5 | +15.0 | +28.2 |
| size large >=60 | 61 | -27.7 / 40.4 / -26.0 | -39.7 / 42.0 / -34.7 | -37.1 / 39.4 / -31.7 | -41.3 / 41.4 / -38.4 | -1.9 / 18.8 / -6.3 | -38.8 | -36.8 |
| rigid, size large >=60 | 11 | -27.7 / 39.5 / -29.2 | -14.6 / 31.4 / -21.5 | -17.5 / 32.5 / -21.1 | -29.9 / 29.9 / -33.4 | +1.0 / 10.8 / -20.9 | -35.0 | -32.4 |
| soft, size large >=60 | 50 | -29.6 / 42.8 / -25.3 | -42.5 / 43.5 / -37.6 | -39.6 / 42.6 / -34.0 | -41.7 / 42.8 / -39.6 | -3.1 / 19.7 / -3.0 | -40.1 | -38.2 |

## Table 2. Real-sprint variants on the synth items (H5)

Variants (fusion.py / combine.py code, GT masks, same views and fused points as the synth eval): pm raw median; (a) pm/ext median (= the synth eval); (placed) per-view ext meshes re-seated on the support; (d) SDF fusion of the ext meshes; (f) hull_f10 x LiDAR height map; (h) mean(d, f).

| group | n | pm raw | a pm/ext | placed median | d sdf fusion | f hull x hm | h mean(d,f) |
|---|---|---|---|---|---|---|---|
| all | 111 | -39.8 / 49.9 / -16.2 | -39.7 / 47.9 / -14.2 | -11.9 / 36.3 / +30.2 | -37.8 / 50.3 / -19.0 | +243.9 / 243.9 / +711.2 | +94.2 / 94.2 / +349.2 |
| rigid | 38 | -27.4 / 52.7 / +12.7 | -12.6 / 49.7 / +11.5 | +17.7 / 36.2 / +75.4 | -8.6 / 31.9 / -9.8 | +577.7 / 577.7 / +1049.4 | +303.0 / 303.0 / +519.8 |
| soft/topping | 73 | -40.8 / 47.3 / -31.3 | -42.6 / 47.9 / -27.6 | -24.7 / 36.3 / +6.6 | -42.6 / 56.2 / -23.8 | +157.9 / 157.9 / +535.2 | +60.1 / 60.1 / +259.2 |
| stacked >=10% | 52 | -45.9 / 54.0 / -29.7 | -49.3 / 55.7 / -40.4 | -24.1 / 34.6 / -6.1 | -56.9 / 56.9 / -50.0 | +251.9 / 251.9 / +616.2 | +108.3 / 108.3 / +288.9 |
| not stacked | 59 | -27.1 / 45.9 / -4.4 | -22.9 / 43.8 / +8.9 | +6.6 / 39.9 / +62.1 | -14.6 / 41.7 / +7.8 | +185.2 / 185.2 / +795.0 | +78.2 / 78.2 / +401.4 |
| rigid, not stacked | 22 | -21.7 / 44.7 / +32.9 | +1.4 / 35.6 / +39.5 | +48.1 / 55.9 / +108.1 | +12.5 / 23.6 / +13.7 | +561.6 / 561.6 / +1034.8 | +303.0 / 303.0 / +524.3 |
| rigid, not stacked, kind!=pile | 16 | -11.9 / 44.7 / +59.2 | +6.1 / 35.6 / +60.8 | +69.6 / 77.9 / +126.9 | +20.1 / 31.9 / +9.6 | +536.1 / 536.1 / +1109.0 | +299.1 / 299.1 / +559.3 |
| rigid, stacked | 16 | -44.6 / 82.1 / -15.1 | -45.0 / 62.6 / -27.1 | -9.6 / 24.1 / +30.5 | -50.3 / 50.3 / -42.2 | +661.9 / 661.9 / +1069.5 | +293.8 / 293.8 / +513.6 |
| soft, not stacked | 37 | -34.6 / 45.9 / -26.6 | -40.3 / 45.3 / -9.3 | -18.1 / 36.3 / +34.7 | -29.2 / 49.8 / +4.3 | +80.9 / 80.9 / +652.5 | +25.9 / 31.6 / +328.4 |

Total bias (sum/sum - 1, items with the variant): pm raw -24.3%; a pm/ext -35.9%; placed median -16.5%; d sdf fusion -34.2%; f hull x hm +132.1%; h mean(d,f) +51.3%

## Table 3. Correlation of per-item signed error of ext with candidate drivers (Spearman rho, p), all / rigid / soft

| driver | all | rigid | soft/topping |
|---|---|---|---|
| fused coverage of GT height-map volume | +0.21 (p=0.027, n=111) | +0.33 (p=0.043, n=38) | +0.15 (p=0.194, n=73) |
| fused coverage of GT footprint cells | +0.25 (p=0.009, n=111) | +0.32 (p=0.051, n=38) | +0.18 (p=0.118, n=73) |
| stacked cell fraction | -0.26 (p=0.007, n=111) | -0.27 (p=0.101, n=38) | -0.17 (p=0.151, n=73) |
| visible surface fraction | +0.34 (p=0.000, n=111) | +0.34 (p=0.035, n=38) | +0.12 (p=0.302, n=73) |
| s_ext (median) | +0.47 (p=0.000, n=111) | +0.04 (p=0.824, n=38) | +0.65 (p=0.000, n=73) |
| raw/GT volume | +0.50 (p=0.000, n=111) | +0.78 (p=0.000, n=38) | +0.24 (p=0.040, n=73) |
| fused L / GT L | +0.27 (p=0.005, n=111) | +0.38 (p=0.020, n=38) | +0.10 (p=0.382, n=73) |
| fused h / GT h | +0.12 (p=0.221, n=111) | -0.09 (p=0.596, n=38) | +0.25 (p=0.035, n=73) |
| raw mesh h / GT h | -0.44 (p=0.000, n=111) | -0.02 (p=0.902, n=38) | -0.57 (p=0.000, n=73) |
| raw mesh L / GT L | +0.01 (p=0.886, n=111) | +0.27 (p=0.096, n=38) | -0.22 (p=0.061, n=73) |
| mesh solidity / GT solidity | +0.60 (p=0.000, n=111) | +0.83 (p=0.000, n=38) | +0.47 (p=0.000, n=73) |
| mesh box-fill / GT box-fill | +0.86 (p=0.000, n=111) | +0.94 (p=0.000, n=38) | +0.78 (p=0.000, n=73) |
| ext mesh below support (frac) | +0.09 (p=0.358, n=111) | +0.39 (p=0.016, n=38) | +0.04 (p=0.725, n=73) |
| ICP rotation (deg) | -0.01 (p=0.905, n=111) | -0.51 (p=0.001, n=38) | +0.05 (p=0.672, n=73) |
| mask pixels | +0.01 (p=0.941, n=111) | +0.30 (p=0.070, n=38) | -0.02 (p=0.851, n=73) |
| visible / amodal mask area | +0.23 (p=0.016, n=109) | +0.34 (p=0.039, n=38) | +0.05 (p=0.701, n=71) |
| GT volume | -0.23 (p=0.014, n=111) | -0.43 (p=0.007, n=38) | -0.10 (p=0.401, n=73) |

## Table 4. Medians of mechanism quantities by group

| group | n | coverage vol | stacked frac | s_ext | raw/GT | L fused/GT | h fused/GT | mesh h/GT h (raw) | mesh L/GT L (raw) | solidity mesh/GT | box-fill mesh/GT | clip frac | ICP rot deg | mask px | vis/amodal |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 111 | 0.90 | 0.09 | 0.96 | 0.60 | 0.96 | 0.98 | 1.01 | 1.00 | 1.00 | 0.62 | 0.01 | 12.68 | 29341.00 | 0.85 |
| rigid | 38 | 0.90 | 0.04 | 1.05 | 0.73 | 0.98 | 0.98 | 0.91 | 1.02 | 1.03 | 0.70 | 0.00 | 19.33 | 18683.75 | 0.88 |
| soft/topping | 73 | 0.88 | 0.10 | 0.94 | 0.59 | 0.96 | 0.97 | 1.13 | 0.98 | 0.98 | 0.59 | 0.02 | 10.72 | 35028.00 | 0.82 |
| stacked >=10% | 52 | 0.76 | 0.33 | 0.96 | 0.54 | 0.96 | 0.96 | 1.08 | 0.94 | 1.05 | 0.56 | 0.01 | 15.54 | 20516.75 | 0.68 |
| not stacked | 59 | 0.97 | 0.01 | 0.99 | 0.73 | 0.96 | 0.98 | 0.98 | 1.04 | 0.99 | 0.62 | 0.01 | 11.18 | 51206.50 | 0.96 |
| rigid, not stacked | 22 | 0.96 | 0.00 | 1.05 | 0.78 | 0.99 | 0.99 | 0.92 | 1.05 | 1.03 | 0.91 | 0.00 | 14.87 | 22171.25 | 0.99 |
| rigid, not stacked, kind!=pile | 16 | 0.95 | 0.00 | 1.01 | 0.88 | 0.98 | 1.00 | 0.92 | 1.06 | 1.05 | 0.91 | 0.00 | 14.62 | 34283.50 | 1.00 |
| size small <15 mL | 21 | 0.91 | 0.06 | 0.95 | 1.19 | 0.97 | 0.93 | 1.02 | 1.01 | 1.23 | 1.00 | 0.00 | 12.68 | 7155.00 | 0.82 |
| size medium 15-60 | 29 | 0.85 | 0.15 | 1.12 | 0.35 | 0.93 | 0.95 | 0.85 | 0.92 | 0.82 | 0.54 | 0.01 | 20.50 | 13244.50 | 0.77 |
| size large >=60 | 61 | 0.93 | 0.04 | 0.93 | 0.72 | 0.97 | 0.99 | 1.09 | 1.03 | 0.98 | 0.59 | 0.01 | 10.68 | 56645.50 | 0.90 |

## Table 5. By GT shape kind (rigid + soft)

| kind | n | raw (pm scale) | ext (a, reported) | ext, GT extents (gt2) | ext3, GT extents (gt3) | pm scaled to GT hull | gt hm env / gt solid (median) |
|---|---|---|---|---|---|---|---|
| leaves | 7 | +176.5 / 176.5 / +237.5 | +152.1 / 152.1 / +179.2 | +167.9 / 167.9 / +190.3 | +118.9 / 118.9 / +132.5 | +278.3 / 278.3 / +299.9 | 10.93 |
| piece | 66 | -38.9 / 45.9 / -27.7 | -43.5 / 51.2 / -29.5 | -38.7 / 46.5 / -23.5 | -41.5 / 46.4 / -32.4 | -0.9 / 21.0 / +1.3 | 0.95 |
| pile | 15 | -79.2 / 79.2 / -49.6 | -63.7 / 63.7 / -43.5 | -40.4 / 41.5 / -35.8 | -57.1 / 57.1 / -53.3 | -51.3 / 51.3 / -36.0 | 1.65 |
| single | 16 | -31.2 / 37.1 / -27.3 | -12.6 / 33.1 / -10.3 | -10.5 / 36.6 / -9.9 | -26.4 / 26.4 / -25.9 | +3.3 / 12.1 / -12.6 | 1.39 |
| topping | 7 | -62.9 / 62.9 / -65.3 | -4.1 / 34.3 / -9.1 | +25.1 / 40.9 / +51.4 | -29.4 / 47.6 / +1.7 | -47.2 / 50.8 / -24.0 | 4.27 |

## Table 6. Where the volume goes: raw pm volume / GT = (mesh box / GT box) x (mesh box-fill / GT box-fill)

Box = h x L1 x L2 along the GT principal axes (2-98 pct / 0.96 for GT, ptp for the mesh). raw pm scale, per-item median over views.

| group | n | raw/GT | box ratio (extents) | fill ratio (shape) | mesh solid / own hull | GT solid / GT hull |
|---|---|---|---|---|---|---|
| all | 111 | 0.60 | 1.07 | 0.62 | 0.67 | 0.75 |
| rigid | 38 | 0.73 | 1.16 | 0.70 | 0.42 | 0.84 |
| soft/topping | 73 | 0.59 | 1.05 | 0.59 | 0.70 | 0.75 |
| stacked >=10% | 52 | 0.54 | 1.04 | 0.56 | 0.64 | 0.74 |
| not stacked | 59 | 0.73 | 1.23 | 0.62 | 0.68 | 0.82 |
| rigid, not stacked | 22 | 0.78 | 1.21 | 0.91 | 0.54 | 0.85 |
| rigid, not stacked, kind!=pile | 16 | 0.88 | 1.19 | 0.91 | 0.67 | 0.87 |
| rigid, stacked | 16 | 0.55 | 0.96 | 0.53 | 0.32 | 0.72 |
| soft, not stacked | 37 | 0.65 | 1.27 | 0.61 | 0.70 | 0.75 |

## Table 7. How the SAM 3D mesh volume is measured (same pm meshes, scale applied; per-item median over views)

1654 meshes. Watertight after merge: 95 %; connected components median 8 (SAM 3D meshes carry inner shells). A fixed-pitch voxel fill counts every boundary voxel, so it grows with pitch (about +A*pitch/2): it is an upper bound on the mesh volume, loc is the tightest.

| measure | median ratio to loc | raw signed % vs GT (median / APE) all | rigid | soft/topping |
|---|---|---|---|---|
| loc (pitch ext/160, the reported volume) | 1.000 | -39.8 / 50.1 | -27.4 / 52.7 | -41.3 / 48.5 |
| fill @ 1 mm | 1.091 | -21.4 / 36.5 | -14.8 / 42.4 | -23.9 / 31.1 |
| fill @ 1.5 mm (fusion grid) | 1.220 | -11.2 / 30.6 | -2.4 / 38.8 | -12.8 / 30.1 |
| fill @ 3 mm | 1.721 | +12.2 / 33.0 | +13.9 / 37.5 | +11.1 / 31.3 |
| loc after closing | 1.004 | -26.2 / 46.9 | -19.1 / 49.3 | -30.5 / 46.9 |
| convex hull | 1.477 | +5.8 / 31.7 | +0.9 / 37.8 | +8.3 / 31.6 |
| trimesh signed volume | 0.359 | -83.7 / 83.7 | -90.2 / 90.7 | -80.1 / 80.1 |

Real-scan meshes (data/sam3d_real_more, 12 views each), same measures, vs measured volume (kiwi 90.5 mL, sweet potato 252 mL):

| item-scan | truth | loc | fill@1mm | fill@1.5mm | fill@3mm | convex hull | components |
|---|---|---|---|---|---|---|---|
| 20261017_212836 kiwi | 90.5 | 137 (+52%) | 142 (+57%) | 147 (+62%) | 162 (+79%) | 133 (+47%) | 30 |
| 20261017_212836 sweet_potato | 252.0 | 311 (+23%) | 312 (+24%) | 320 (+27%) | 348 (+38%) | 302 (+20%) | 86 |
| 20261017_213105 kiwi | 90.5 | 145 (+60%) | 149 (+65%) | 155 (+71%) | 171 (+88%) | 140 (+55%) | 10 |
| 20261017_213105 sweet_potato | 252.0 | 222 (-12%) | 224 (-11%) | 244 (-3%) | 268 (+7%) | 227 (-10%) | 68 |

GT convex hull / GT solid volume (median): 1.33; SAM 3D convex hull / GT solid volume (median over items): 1.06

## Table 8. Do the 4 real items resemble synth isolated rigid items?

Real: kiwi 90.5 mL and sweet potato 252 mL, single compact solids, clear of other food, 200-300 LiDAR frames. combine_more signed % per item-scan (kiwi213105, sweet potato 213105, kiwi 212836, sweet potato 212836): a pm/ext median -11.2 / +2.2 / +8.6 / -4.0 (MAPE 6.5, bias -1.1); d SDF fusion -2.6 / +0.1 / +13.5 / +0.1; f hull x hm +7.9 / +6.0 / +4.7 / +1.6; h +2.7 / +3.0 / +9.1 / +0.8 (MAPE 3.9); pm raw +59.7 / -12.0 / +51.8 / +23.3.

| synth subset | n | raw | a pm/ext | gt2 (GT extents) | pm @ GT hull | d sdf | f hull x hm | h | median coverage | median s_ext |
|---|---|---|---|---|---|---|---|---|---|---|
| rigid, not stacked | 22 | -21.7 / 44.7 / +32.9 | +1.4 / 35.6 / +39.5 | +8.9 / 42.5 / +41.9 | +3.3 / 29.5 / +44.2 | +12.5 / 23.6 / +13.7 | +561.6 / 561.6 / +1034.8 | +303.0 / 303.0 / +524.3 | 0.96 | 1.05 |
| rigid, not stacked, kind single/piece | 12 | -27.2 / 31.7 / -21.6 | -6.2 / 22.1 / -3.5 | -3.5 / 38.2 / -3.7 | +2.1 / 10.5 / -15.1 | +20.1 / 27.9 / +19.3 | +293.0 / 293.0 / +311.4 | +170.6 / 170.6 / +165.3 | 0.94 | 1.10 |
| rigid, not stacked, GT >= 60 mL | 9 | -26.6 / 28.7 / -21.2 | -10.7 / 14.6 / -13.3 | -3.6 / 17.5 / -13.3 | +1.0 / 5.6 / -17.9 | +7.3 / 24.1 / +15.2 | +71.4 / 71.4 / +202.1 | +39.4 / 39.4 / +108.6 | 0.95 | 0.92 |
| rigid, not stacked, kind single/piece, GT >= 60 mL | 9 | -26.6 / 28.7 / -21.2 | -10.7 / 14.6 / -13.3 | -3.6 / 17.5 / -13.3 | +1.0 / 5.6 / -17.9 | +7.3 / 24.1 / +15.2 | +71.4 / 71.4 / +202.1 | +39.4 / 39.4 / +108.6 | 0.95 | 0.92 |
| rigid, not stacked, GT 60-300 mL, coverage vol >= 0.9 | 3 | -27.7 / 27.7 / -35.6 | +7.6 / 7.6 / +21.9 | +8.0 / 8.0 / +17.6 | -0.1 / 10.8 / -8.3 | +41.4 / 41.4 / +45.9 | +453.8 / 453.8 / +384.1 | +264.8 / 264.8 / +215.0 | 1.00 | 1.27 |

Items in the strict look-alike set (GT >= 60 mL, single/piece, rigid, unstacked): meatloaf 423 mL (-40%), meatloaf 212 mL (+5%), meatloaf 423 mL (-2%), half-bread-loaf 64 mL (+53%), meatloaf 423 mL (-11%), chicken-sandwich 434 mL (-87%), half-bread-loaf 64 mL (+8%), half-bread-loaf 64 mL (-31%), meatloaf 423 mL (-15%)

## Table 9. Extra checks

- Views with SAM 3D output that survived the eval (ICP onto the fused points did not fail): 1250 of 1307 (96 %). A failed ICP drops the view in the original eval too (same code path, reproduced exactly).

Raw pm mesh / GT extent along each GT box axis (median over items): h, L1 (long), L2 (short)

| group | n | h | L1 | L2 |
|---|---|---|---|---|
| all | 111 | 1.01 | 1.00 | 1.09 |
| rigid | 38 | 0.91 | 1.02 | 1.18 |
| soft/topping | 73 | 1.13 | 0.98 | 1.05 |
| stacked >=10% | 52 | 1.08 | 0.94 | 1.05 |
| not stacked | 59 | 0.98 | 1.04 | 1.12 |
| rigid, not stacked | 22 | 0.92 | 1.05 | 1.21 |

H4 mask visibility: items with visible/amodal < 0.6: n=23, ext -54.3 / 62.5 / -39.6, raw -62.9 / 62.9 / -47.5, gt2 -49.7 / 54.4 / -21.9, box-fill ratio 0.43; >= 0.9: n=41, ext -28.1 / 45.3 / +10.3, raw -15.4 / 34.7 / +17.2, gt2 -21.7 / 47.0 / +13.7, box-fill ratio 0.67.
Within stacked items, Spearman(error, visible/amodal) = +0.10 (p=0.498, n=50).
- Fusion variants: visual hull_f10 / GT median 4.39 (real scans use 207-292 frames, synth 24 frames / 12 views per item, hull stays loose); plain LiDAR height map / GT median 1.07; valid frames per item median 24.

Reproduction check vs rows_A ext_ml: 111 items, median |diff| 0.00%, max 0.00%.

---

## CORRECTION 2026-11-10 (evening): the volume measurement above used a fill that is hollow on about a quarter of the meshes

Everything above (Tables 1-9 and the verdict "shape prior is the main cause") measured the SAM 3D mesh with `common.local_volume` = trimesh `.voxelized(extent/160).fill()`.
That fill leaves leaky meshes hollow (the same bug as on MF3D, see `results/sam3d_real/improvements/FILL_FIX.md`). The meshes were re-measured with the corrected `fill_voxels` + `voxel_volume`
on the same 1654 val+test pm meshes (`pipeline/eval/sam3d_bias_meshvol_newfill.py`, Slurm job 32871553, CPU; per-mesh outputs `bias_diag_newfill/mv_*.json`; re-score script and full tables `bias_diag_newfill/rescore.{py,txt}`).
Each view's estimate is re-scored as old estimate x (new mesh volume / old mesh volume) with the SAME scale (ext_scale, GT scale, ...), so only the fill changes. The reported -39.7 % / 47.9 % is reproduced exactly by the old variant (n = 111).
Environment: laptop `pipeline/.venv` python for the re-score; mesh volumes computed on the cluster (envs/thesis).

**What the new fill finds.**
- Hollow meshes (old/new < 0.5): 421 of 1654 meshes (25.5 %); among the 1250 views that survive the eval (ICP ok) 315 (25.2 %): soft 167/802, rigid 148/448.
- On non-hollow meshes the new volume is 0.948 x the old one (the old raw count is dilated; the dilation-corrected plain div-160 fill is 0.912 x old) and equals the dilation-corrected plain fill to 1.0017 (median new / ref).
- Real-scan meshes in the same job (`sam3d_real_more`, 48 pm views): 2 hollow, median new/old 0.968, consistent with the FILL_FIX.md validation.

**Re-scored bias, n = 111 items, median signed % / median APE % / total bias %.** The "first fill_voxels" column is the superseded high-biased fill (divs 100/64/40, raw count), shown only because an earlier draft of this analysis used it; do not cite it.
"hollow-only" = new volume only where old/new < 0.5, old volume elsewhere (isolates the hollow effect from the dilation correction). "dilation-corrected only" = plain div-160 fill passed through `voxel_volume` (hollow stays hollow).

| estimator | old fill (reported) | first fill_voxels (superseded, +5-8 % high) | **new fill_voxels** | hollow-only | dilation-corrected only |
|---|---|---|---|---|---|
| ext (a), all | -39.7 / 47.9 / -35.9 | -10.0 / 35.4 / -6.5 | **-25.6 / 43.2 / -21.2** | -22.9 / 42.0 / -19.4 | -45.8 / 53.5 / -43.8 |
| ext, rigid (38) | -12.6 / 49.7 / -31.2 | +6.5 / 35.0 / +13.7 | -4.1 / 36.8 / +1.6 | -2.7 / 40.5 / +3.3 | -15.8 / 47.2 / -38.2 |
| ext, soft (73) | -42.6 / 47.9 / -37.6 | -17.5 / 38.6 / -13.8 | -35.3 / 44.6 / -29.4 | -31.6 / 42.5 / -27.6 | -53.2 / 54.5 / -45.8 |
| ext, stacked >=10 % (52) | -49.3 / 55.7 / -47.8 | -29.4 / 33.6 / -20.3 | -40.1 / 43.0 / -34.0 | -38.2 / 42.2 / -32.5 | -55.7 / 57.6 / -56.0 |
| ext, not stacked (59) | -22.9 / 43.8 / -28.8 | +3.2 / 40.3 / +1.7 | -10.5 / 43.2 / -13.5 | -5.1 / 40.4 / -11.6 | -37.4 / 51.8 / -36.5 |
| raw pm scale, all | -39.8 / 49.9 / -24.3 | -2.9 / 34.7 / +8.9 | -20.5 / 38.4 / -8.9 | -16.4 / 37.4 / -7.6 | -46.9 / 55.5 / -33.8 |
| ext with GT extents (gt2), all | -32.5 / 46.2 / -33.2 | not computed | -17.6 / 37.5 / -17.6 | not computed | not computed |
| pm scaled to GT hull, all | -0.1 / 27.5 / -12.0 | +23.3 / 24.8 / +24.2 | +4.5 / 11.9 / +2.7 | +10.0 / 13.9 / +5.4 | -7.6 / 37.0 / -22.9 |

Shape numbers recomputed with the new fill: mesh solid / own convex hull per view 0.696 -> 0.795 (GT solid / GT hull is 0.75); box-fill ratio mesh / GT 0.619 -> 0.749.

**What the data now supports.**
1. A large part of the reported -40 % is a measurement artefact of the hollow fill. Fixing only the fill moves the median from -39.7 % to -25.6 % (hollow-only -22.9 %; the remaining difference is the dilation correction), rigid from -12.6 % to -4.1 %. (The earlier closing-only test, raw -39.8 -> -26.2, already pointed this way.)
2. The verdict "H2, shape prior is the main cause; the mesh fills only 62 % of the GT box" is **withdrawn**. The 0.62 fill ratio and the solid/hull 0.67 came from the hollow volumes; with corrected volumes they are 0.75 and 0.795, i.e. about as solid as the GT (0.75). The result "GT-hull scaling makes the bias vanish (-0.1 %)" was an artefact of the same hollow volumes: with the corrected fill it is +4.5 % (APE 11.9).
3. What remains after the fix is a median bias of -25.6 %, concentrated in soft (-35.3 %) and stacked (-40.1 %) items; rigid items are about unbiased (-4.1 %) and not-stacked items are at -10.5 %. With GT extents (gt2) the all-item median is -17.6 %, so correct extents explain at most about 8 points.
   Causes that this re-score does NOT separate and that remain untested with the corrected fill: (a) under-covered fused cloud / s_ext in stacked scenes (H1; Table 3 correlations used the old volumes); (b) partial 2D masks for stacked items (H4); (c) pm meshes that are genuinely too small or merge items in soft/stacked scenes; (d) the 4 % of views dropped by failed ICP. The size estimates given for H1 and H4 above are no longer supported as stated; H3 (clipping) is unaffected because ext_ml is never clipped.
4. "Isolated rigid items are close to unbiased" and the consistency with the real-scan result hold at least as well after the fix (synth rigid -4.1 %; real-scan row a with the corrected fill: bias -4.3 % on combine_more, FILL_FIX.md).
5. Not recomputed: Tables 3-6 and 8 (Spearman correlations, group medians of mechanism quantities, per-kind and look-alike subsets) and the d / h / f variants of Table 2. They still use the old volumes and are superseded. Redoing them needs `sam3d_bias_diag.py` re-run with `common.fill_voxels` in `local_volume` (a CPU job the size of 32826288); not done.
