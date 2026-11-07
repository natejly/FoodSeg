# Making SAM 3D volumes consistent with SAM 3 masks and LiDAR (kiwi + sweet potato, two real iPad scans)

Code: `pipeline/eval/sam3d_refine.py` (run `PYTHONPATH=. pipeline/.venv/bin/python -m pipeline.eval.sam3d_refine` for everything, `... test` for the synthetic-sphere assert, `... depth`, `... zsens`, `... figs`, `... report` for the extra passes). Raw numbers: `results/underside/refine/results*.json`; every table: `results/underside/refine/tables.md`; figures: `results/underside/refine/*.png`.

**Truth.** Kiwi 95 g at 1.05 g/mL = 90 mL. Sweet potato 270 g at 1.07 g/mL = 252 mL (mid of 245-260 mL, density 1.04-1.10). The density uncertainty alone is about 3 %, so differences of 2-3 % between methods are not resolvable. Errors are signed % vs these values; MAE is the mean absolute error over the 4 items, over the 2 towel-scan items (213105), and over the 2 plate-scan items (212836).

## Short answer
1. Mask carving does what it should for the SAM 3D meshes: it removes the pointmap-scale oversize, raises mask IoU from 0.75-0.82 to 0.81-0.91 (held-out views the same as the carve views), and halves the MAE of the raw meshes (24.6 % to 13.5 %; kiwi +45 % to +16 % / 0 %). It cannot add volume, so it does not fix the sweet potato mesh, which is already 10 % too small and too flat (-10 % to -22 %).
2. No SAM 3D variant (carved, fitted, fused or combined) beats the LiDAR-only baselines once those get a correct support surface. The best SAM-based row is the anisotropic silhouette+LiDAR fit at 8.9 % MAE (towel 6.6 %), against 4.3 % for the tuned `ellipsoid_clip-0.75` and 2.2-2.3 % (towel scan) for the plain LiDAR envelope with a local support.
3. The dominant error is the support surface, not the shape. Both scans measure from a surface that is below the item's true support: towel 4.5-5 mm, plate 9-16 mm. Fixing that alone takes the plain envelope from 17.3 % to 5.4-7.5 % MAE (towel scan 10.3 % to 2.2-2.4 %), with no SAM 3D and no tuned parameter. The plate scan is not resolved (see below).

## Methods
All geometry lives in the support-plane frame of `underside_eval.load_real` (z = height above the global fitted table plane). Meshes are the 12k-face `*__aligned_pm.ply` files (pointmap scale, ICP-aligned to LiDAR). Camera poses are ARKit; masks are the SAM 3 `results/real_meals/<scan>/masks/*.png` (half resolution, intrinsics scaled by 0.5, label 3 merged into 2 as in the run). 96 evenly spaced frames per scan are loaded; a frame is used for an item only if its LiDAR points project mostly into its mask (89-96 frames pass).

- **Voxelisation.** A mesh with inner shells (SAM 3D) is voxelised by exact signed classification: far voxels by flood fill from the border, near-surface voxels by the side of the closest triangle. Sphere test: 65.37 mL vs 65.45 mL at 1 mm. This is about 5 % lower than the earlier shell-fill volumes (kiwi f0 raw 135 mL here vs 142.7 mL in `sam3d.md`: shell-fill at 0.5 mm reproduces 142.8, so the old number includes about half a shell thickness). The earlier "SAM 3D extent-scaled 7.4 %" is therefore not directly comparable: here `sam_ext` is 7.5 % but kiwi 213105 moves from -7 % to -18 % and sweet potato 213105 from +5 % to -1 %.
- **1 Mask carving (visual hull).** Voxels (1 mm) of the aligned mesh are projected into 48 evenly spaced valid frames. A voxel is carved when it lands outside the item's SAM 3 mask in at least k views (k1, k2) or in more than 10 % of the views that see it (f10). A voxel outside the image, or on a pixel of the other food item, gives no vote. Mask tolerance is automatic: the smallest dilation (2-4 px, 1-2 mm) for which 95 % of the item's own LiDAR points fall inside the dilated mask; this absorbs ARKit drift, TSDF fattening and mask boundary error and does not look at volumes. `hull` is the same carve applied to every voxel above the support (pure visual hull). `D` adds LiDAR free-space carving (voxel more than 3 mm in front of the observed depth in at least 2 views; 3x3 minimum depth, low-confidence depth ignored).
- **2 Silhouette fit.** Nelder-Mead over scale, translation (x, y), yaw (the mesh always rests on the support) on the mean mask IoU of 24 views, two starts (0.85, 1.0). `silfit+L` adds 0.02 x mean LiDAR-to-surface distance in mm. `silfitA` also frees the height/footprint scale ratio.
- **3 Fusion.** Intersection, majority (more than half) and mean >= 0.5 of the 2-3 aligned meshes of an item on a common 1 mm grid (with 2 meshes, majority = intersection and mean >= 0.5 = union). Optionally followed by carving.
- **4 Support surface.** Non-food lift points on near-horizontal surface (normal within 20 deg of vertical) 10-30 mm outside the item's footprint, at least 12 mm from the other item, are fitted by a robust (soft-L1) constant, plane or quadratic height field; all heights, resting and the half-space are then relative to it. `const`, `plane` and `quad` are all reported, not just the best.
- **5 Combinations.** fused SAM 3D, then carving, then local support; the fitted ellipsoid (`ell_clip` unshrunk, `ell_clip-0.75`) occupancy then carving.

## Headline results
(Full table with every combination: `tables.md`, and the appendix below for the global support.) `sam_pm` = raw pointmap scale, `sam_ext` = scaled to LiDAR height and length, `+k1/k2/f10` = carved, `fuse_pm_maj` = fused, `hull` = visual hull, `+D` = LiDAR free-space carving.

### Global table plane (as in the current pipeline)

| method | 213105 sweet potato | 213105 kiwi | 212836 kiwi | 212836 sweet potato | MAE all | MAE 213105 (towel) | MAE 212836 (plate) |
|---|---|---|---|---|---|---|---|
| envelope | 271 (+8%) | 102 (+13%) | 121 (+34%) | 288 (+14%) | 17.3 | 10.3 | 24.3 |
| env/1.28 | 212 (-16%) | 79 (-12%) | 94 (+5%) | 225 (-11%) | 10.8 | 13.8 | 7.7 |
| ellipsoid_clip | 239 (-5%) | 95 (+6%) | 101 (+12%) | 271 (+8%) | 7.7 | 5.6 | 9.9 |
| ellipsoid_clip-0.75 | 226 (-10%) | 89 (-1%) | 93 (+4%) | 256 (+2%) | 4.3 | 5.9 | 2.7 |
| sam_pm | 228 (-10%) | 130 (+45%) | 123 (+36%) | 271 (+8%) | 24.6 | 27.1 | 22.0 |
| sam_ext | 250 (-1%) | 73 (-18%) | 95 (+6%) | 240 (-5%) | 7.5 | 9.6 | 5.4 |
| sam_pm+k1 | 197 (-22%) | 104 (+16%) | 90 (+0%) | 211 (-16%) | 13.5 | 18.8 | 8.3 |
| sam_pm+k2 | 199 (-21%) | 106 (+17%) | 93 (+3%) | 217 (-14%) | 14.0 | 19.2 | 8.7 |
| sam_pm+f10 | 203 (-19%) | 110 (+23%) | 101 (+12%) | 226 (-10%) | 16.2 | 21.0 | 11.3 |
| sam_ext+k2 | 210 (-17%) | 72 (-20%) | 79 (-13%) | 195 (-22%) | 18.0 | 18.5 | 17.6 |
| fuse_pm_maj | 188 (-25%) | 106 (+18%) | 124 (+37%) | 266 (+5%) | 21.5 | 21.5 | 21.4 |
| fuse_pm_maj+k1 | 170 (-33%) | 93 (+3%) | 90 (+0%) | 207 (-18%) | 13.5 | 18.0 | 9.1 |
| fuse_pm_maj+k2 | 172 (-32%) | 94 (+5%) | 93 (+3%) | 212 (-16%) | 13.9 | 18.3 | 9.5 |
| hull+k2 | 396 (+57%) | 148 (+64%) | 188 (+109%) | 399 (+58%) | 72.0 | 60.7 | 83.4 |
| hull+k2+D | 281 (+11%) | 92 (+2%) | 122 (+35%) | 286 (+14%) | 15.6 | 6.9 | 24.4 |
| ell_clip+k2 | 234 (-7%) | 92 (+2%) | 85 (-6%) | 233 (-8%) | 5.6 | 4.4 | 6.8 |
| ell_clip+f10 | 236 (-6%) | 94 (+4%) | 91 (+1%) | 241 (-4%) | 3.9 | 5.2 | 2.5 |
| silfit | 189 (-25%) | 92 (+2%) | 108 (+20%) | 237 (-6%) | 13.2 | 13.5 | 12.9 |
| silfit+L | 206 (-18%) | 90 (-0%) | 111 (+24%) | 263 (+4%) | 11.7 | 9.3 | 14.0 |
| silfit+k2 | 178 (-29%) | 88 (-2%) | 87 (-3%) | 195 (-22%) | 14.2 | 15.7 | 12.8 |
| silfit+L+k2 | 188 (-25%) | 87 (-4%) | 87 (-3%) | 209 (-17%) | 12.3 | 14.5 | 10.1 |
| silfitA+L | 224 (-11%) | 88 (-2%) | 109 (+22%) | 254 (+1%) | 8.9 | 6.6 | 11.1 |
| silfitA+L+k2 | 217 (-14%) | 84 (-6%) | 97 (+8%) | 231 (-8%) | 9.2 | 10.1 | 8.2 |
| fuse_silfit+L_maj+k2 | 172 (-32%) | 76 (-15%) | 87 (-3%) | 209 (-17%) | 16.9 | 23.5 | 10.3 |

### Local support, constant (ring median)

| method | 213105 sweet potato | 213105 kiwi | 212836 kiwi | 212836 sweet potato | MAE all | MAE 213105 (towel) | MAE 212836 (plate) |
|---|---|---|---|---|---|---|---|
| envelope | 243 (-4%) | 89 (-1%) | 97 (+8%) | 208 (-18%) | 7.5 | 2.2 | 12.9 |
| env/1.28 | 190 (-25%) | 70 (-22%) | 76 (-16%) | 162 (-36%) | 24.6 | 23.6 | 25.6 |
| ellipsoid_clip | 228 (-9%) | 88 (-2%) | 92 (+3%) | 218 (-14%) | 7.0 | 5.9 | 8.1 |
| ellipsoid_clip-0.75 | 216 (-14%) | 82 (-9%) | 86 (-4%) | 207 (-18%) | 11.4 | 11.6 | 11.2 |
| sam_pm | 228 (-10%) | 130 (+45%) | 123 (+36%) | 271 (+8%) | 24.6 | 27.1 | 22.0 |
| sam_ext | 218 (-14%) | 63 (-31%) | 73 (-19%) | 159 (-37%) | 25.2 | 22.1 | 28.3 |
| sam_pm+k1 | 197 (-22%) | 100 (+11%) | 94 (+5%) | 211 (-16%) | 13.6 | 16.6 | 10.6 |
| sam_pm+k2 | 199 (-21%) | 102 (+13%) | 97 (+8%) | 219 (-13%) | 13.8 | 17.1 | 10.6 |
| sam_pm+f10 | 204 (-19%) | 107 (+19%) | 104 (+15%) | 228 (-10%) | 15.8 | 19.1 | 12.5 |
| sam_ext+k2 | 194 (-23%) | 62 (-31%) | 68 (-24%) | 156 (-38%) | 29.1 | 27.0 | 31.2 |
| fuse_pm_maj | 188 (-25%) | 106 (+18%) | 124 (+37%) | 266 (+5%) | 21.5 | 21.5 | 21.5 |
| fuse_pm_maj+k1 | 171 (-32%) | 89 (-1%) | 94 (+5%) | 207 (-18%) | 13.9 | 16.3 | 11.5 |
| fuse_pm_maj+k2 | 173 (-31%) | 91 (+1%) | 97 (+8%) | 214 (-15%) | 13.9 | 16.2 | 11.5 |
| hull+k2 | 369 (+46%) | 138 (+53%) | 173 (+92%) | 334 (+33%) | 56.0 | 49.6 | 62.3 |
| hull+k2+D | 254 (+1%) | 82 (-9%) | 107 (+18%) | 222 (-12%) | 10.0 | 4.8 | 15.1 |
| ell_clip+k2 | 223 (-11%) | 83 (-8%) | 78 (-14%) | 188 (-26%) | 14.6 | 9.5 | 19.6 |
| ell_clip+f10 | 225 (-11%) | 85 (-5%) | 83 (-8%) | 193 (-23%) | 11.8 | 8.0 | 15.6 |
| silfit | 179 (-29%) | 88 (-3%) | 97 (+8%) | 193 (-23%) | 15.7 | 15.9 | 15.5 |
| silfit+L | 189 (-25%) | 84 (-7%) | 91 (+1%) | 185 (-27%) | 14.9 | 16.0 | 13.9 |
| silfit+k2 | 172 (-32%) | 84 (-6%) | 87 (-3%) | 182 (-28%) | 17.3 | 19.1 | 15.5 |
| silfit+L+k2 | 178 (-29%) | 82 (-9%) | 83 (-7%) | 177 (-30%) | 18.9 | 19.3 | 18.6 |
| silfitA+L | 200 (-21%) | 78 (-14%) | 88 (-2%) | 182 (-28%) | 16.1 | 17.1 | 15.1 |
| silfitA+L+k2 | 194 (-23%) | 75 (-17%) | 80 (-11%) | 171 (-32%) | 20.7 | 19.9 | 21.6 |
| fuse_silfit+L_maj+k2 | 162 (-36%) | 71 (-21%) | 83 (-7%) | 179 (-29%) | 23.3 | 28.4 | 18.3 |

### Local support, plane

| method | 213105 sweet potato | 213105 kiwi | 212836 kiwi | 212836 sweet potato | MAE all | MAE 213105 (towel) | MAE 212836 (plate) |
|---|---|---|---|---|---|---|---|
| envelope | 242 (-4%) | 89 (-1%) | 95 (+5%) | 222 (-12%) | 5.4 | 2.3 | 8.5 |
| env/1.28 | 189 (-25%) | 70 (-22%) | 74 (-18%) | 173 (-31%) | 24.1 | 23.7 | 24.5 |
| ellipsoid_clip | 231 (-8%) | 88 (-3%) | 100 (+11%) | 230 (-9%) | 7.5 | 5.4 | 9.7 |
| ellipsoid_clip-0.75 | 219 (-13%) | 82 (-9%) | 93 (+4%) | 219 (-13%) | 9.8 | 11.1 | 8.5 |
| sam_pm | 227 (-10%) | 130 (+45%) | 123 (+36%) | 271 (+8%) | 24.6 | 27.1 | 22.0 |
| sam_ext | 215 (-15%) | 62 (-31%) | 68 (-24%) | 174 (-31%) | 25.1 | 22.6 | 27.6 |
| sam_pm+k1 | 197 (-22%) | 100 (+11%) | 93 (+4%) | 215 (-15%) | 12.9 | 16.6 | 9.2 |
| sam_pm+k2 | 199 (-21%) | 102 (+13%) | 96 (+7%) | 223 (-12%) | 13.1 | 17.1 | 9.2 |
| sam_pm+f10 | 203 (-19%) | 107 (+19%) | 102 (+14%) | 232 (-8%) | 15.1 | 19.2 | 11.0 |
| sam_ext+k2 | 193 (-23%) | 62 (-31%) | 66 (-27%) | 168 (-33%) | 28.8 | 27.3 | 30.3 |
| fuse_pm_maj | 188 (-25%) | 106 (+18%) | 124 (+37%) | 266 (+6%) | 21.5 | 21.6 | 21.5 |
| fuse_pm_maj+k1 | 171 (-32%) | 89 (-1%) | 93 (+4%) | 211 (-16%) | 13.2 | 16.3 | 10.0 |
| fuse_pm_maj+k2 | 173 (-32%) | 91 (+1%) | 96 (+7%) | 219 (-13%) | 13.1 | 16.2 | 10.0 |
| hull+k2 | 368 (+46%) | 138 (+54%) | 174 (+93%) | 354 (+41%) | 58.5 | 49.9 | 67.0 |
| ell_clip+k2 | 225 (-11%) | 84 (-7%) | 75 (-16%) | 198 (-21%) | 13.8 | 8.7 | 18.9 |
| ell_clip+f10 | 228 (-10%) | 86 (-5%) | 81 (-10%) | 205 (-19%) | 10.9 | 7.2 | 14.5 |
| silfit | 177 (-30%) | 87 (-3%) | 94 (+4%) | 198 (-21%) | 14.5 | 16.4 | 12.6 |
| silfit+L | 188 (-26%) | 83 (-8%) | 88 (-2%) | 194 (-23%) | 14.5 | 16.6 | 12.3 |
| silfit+k2 | 171 (-32%) | 84 (-7%) | 86 (-5%) | 186 (-26%) | 17.5 | 19.5 | 15.5 |
| silfit+L+k2 | 178 (-29%) | 81 (-10%) | 83 (-8%) | 184 (-27%) | 18.6 | 19.7 | 17.6 |
| fuse_silfit+L_maj+k2 | 161 (-36%) | 70 (-22%) | 83 (-8%) | 185 (-27%) | 23.2 | 29.0 | 17.4 |

### Local support, quadratic

| method | 213105 sweet potato | 213105 kiwi | 212836 kiwi | 212836 sweet potato | MAE all | MAE 213105 (towel) | MAE 212836 (plate) |
|---|---|---|---|---|---|---|---|
| envelope | 245 (-3%) | 92 (+2%) | 105 (+17%) | 243 (-4%) | 6.3 | 2.4 | 10.2 |
| env/1.28 | 191 (-24%) | 72 (-20%) | 82 (-9%) | 190 (-25%) | 19.5 | 22.3 | 16.7 |
| ellipsoid_clip | 233 (-8%) | 90 (-0%) | 107 (+19%) | 259 (+3%) | 7.5 | 3.9 | 11.1 |
| ellipsoid_clip-0.75 | 220 (-13%) | 84 (-7%) | 100 (+12%) | 247 (-2%) | 8.3 | 9.7 | 6.8 |
| sam_pm | 228 (-10%) | 130 (+45%) | 123 (+36%) | 271 (+8%) | 24.6 | 27.1 | 22.0 |
| sam_ext | 218 (-14%) | 65 (-28%) | 79 (-12%) | 196 (-22%) | 18.9 | 20.8 | 17.0 |
| sam_pm+k1 | 197 (-22%) | 101 (+12%) | 94 (+5%) | 219 (-13%) | 13.0 | 17.1 | 8.9 |
| sam_pm+k2 | 199 (-21%) | 103 (+14%) | 97 (+8%) | 226 (-10%) | 13.4 | 17.6 | 9.1 |
| sam_pm+f10 | 204 (-19%) | 108 (+20%) | 104 (+16%) | 235 (-7%) | 15.5 | 19.6 | 11.3 |
| sam_ext+k2 | 195 (-23%) | 64 (-29%) | 72 (-20%) | 181 (-28%) | 24.9 | 25.8 | 23.9 |
| fuse_pm_maj | 188 (-25%) | 106 (+18%) | 123 (+37%) | 264 (+5%) | 21.2 | 21.6 | 20.9 |
| fuse_pm_maj+k1 | 171 (-32%) | 90 (+1%) | 94 (+5%) | 214 (-15%) | 13.1 | 16.3 | 9.9 |
| fuse_pm_maj+k2 | 173 (-32%) | 92 (+2%) | 97 (+8%) | 221 (-12%) | 13.4 | 16.7 | 10.1 |
| hull+k2 | 368 (+46%) | 140 (+56%) | 179 (+99%) | 372 (+47%) | 61.9 | 50.7 | 73.0 |
| ell_clip+k2 | 226 (-10%) | 86 (-5%) | 81 (-10%) | 214 (-15%) | 10.2 | 7.6 | 12.7 |
| ell_clip+f10 | 228 (-9%) | 88 (-3%) | 88 (-3%) | 221 (-12%) | 6.7 | 6.0 | 7.5 |
| silfit | 179 (-29%) | 88 (-2%) | 100 (+11%) | 213 (-15%) | 14.3 | 15.4 | 13.2 |
| silfit+L | 189 (-25%) | 85 (-6%) | 94 (+5%) | 214 (-15%) | 12.7 | 15.5 | 10.0 |
| silfit+k2 | 172 (-32%) | 85 (-5%) | 87 (-3%) | 194 (-23%) | 15.8 | 18.6 | 13.0 |
| silfit+L+k2 | 179 (-29%) | 83 (-8%) | 84 (-7%) | 194 (-23%) | 16.8 | 18.7 | 14.8 |
| fuse_silfit+L_maj+k2 | 162 (-36%) | 72 (-20%) | 84 (-7%) | 194 (-23%) | 21.4 | 27.8 | 15.0 |

## What each method did

### 1 Mask carving
- Pointmap-scale meshes (`sam_pm`, global support): MAE 24.6 % to 13.5 % (k1), 14.0 % (k2), 16.2 % (f10). Kiwi towel +45 % to +16 %, kiwi plate +36 % to 0 %; sweet potato -10 % to -22 % (towel) and +8 % to -16 % (plate). The carve keeps 73-88 % of the mesh volume (k2).
- Per-view IoU against the SAM 3 masks, mean over views (k2), before to after, in the carve views / in held-out views: sweet potato towel 0.82 to 0.91 / 0.82 to 0.91; kiwi towel 0.76 to 0.90 / 0.76 to 0.91; kiwi plate 0.75 to 0.81 / 0.75 to 0.81; sweet potato plate 0.78 to 0.83 / 0.78 to 0.83. Held-out equals in-sample, so the carve is not over-fitting to the views it uses. IoU stops near 0.9 because ARKit poses drift by a few mm (the LiDAR points of the kiwi project up to 5-6 px past the mask edge in some frames; `carve_*.png`). Plate IoU is lower because the SAM 3D kiwi there is about 1 cm too tall (cross-section figure): masks from a 16-26 cm camera arc barely constrain height.
- Carving only removes. On the extent-scaled meshes it never helps (`sam_ext` 7.5 % to `sam_ext+k2` 18.0 %), since those are already shrunk below the mask silhouette.
- The pure mask visual hull is +50 % to +109 % too large (MAE 65-83 %): the scan arc is short (camera path extent 16-29 cm), so the hull is a loose cone. It is very sensitive to the number of views (6 views: 133 %, 96 views: 67 %). With LiDAR free-space carving added (`hull+k2+D`) it becomes usable without any SAM 3D: towel 6.9 %, plate 24.4 % (global support), towel 4.8 % and overall 10.0 % with the constant local support.
- LiDAR free-space carving of the SAM meshes (`+D`) removes everything above the observed surface; it reduces `sam_pm` to 12.6 % MAE with global support but over-carves (-15 % to -47 %) in most other combinations, because the aligned meshes were ICP-placed vertically only to about +-10 mm (`rest_shift_mm` in `results/sam3d_real/*/rows.json` ranges from -14 to +14 mm), so re-resting them on the support leaves their tops above the LiDAR top.

### 2 Silhouette fit
- Pure IoU fit (`silfit`): fitted scale 0.88-1.03 of the pointmap scale, mean IoU 0.73-0.90, MAE 13.2 %. Adding the LiDAR chamfer term (`silfit+L`) gives 11.7 %; freeing the height/footprint ratio as well (`silfitA+L`) gives 8.9 % (towel 6.6 %). Silhouettes alone do not constrain height well, so the LiDAR term and the anisotropic scale matter.
- The frame-to-frame spread of the 2-3 meshes of an item (max-min over median, mean of the 4 items): `sam_pm` 20 %, `sam_pm+k2` 20 %, `sam_ext` 9 %, `silfit` 14 %, `silfit+L` 6 %, `silfitA+L` 4 %. Carving alone does not reduce spread (a carve cannot repair a mesh in the wrong place); fitting with the LiDAR term does.
- It fails on the towel-scan sweet potato (-11 % to -25 %; the plate-scan one is -6 % to +4 %): the SAM 3D mesh of that item is flatter than the LiDAR surface (mesh 4.65-5.4 cm vs LiDAR 5.8 cm tall in 213105), and a silhouette fit has no way to add height.

### 3 Multi-frame fusion
- With only 2-3 aligned meshes per item, fusion collapses to intersection. `fuse_pm_maj+k1/k2`: MAE 13.5 / 13.9 %, indistinguishable from the single-frame carve (13.5 / 14.0 %) in accuracy, but it yields one number instead of a 20 % spread. Intersection shrinks sweet potato further (-25 % raw, -32 % carved) because the meshes are not mutually registered (yaw/translation differ), which is where `silfit` before fusing would be expected to help; it did not (`fuse_silfit+L_maj+k2` 16.9 %), again because the sweet-potato mesh height is wrong.
- More aligned frames would make majority voting meaningful (6+). I did not submit a GPU job: the existing `sam3d_real_more` pipeline needs a separate align step on its outputs and a `sam3d_more30` job from another session was already running on Bouchet when I looked; its aligned meshes can be dropped into the same code (`results/sam3d_real/<scan>/*__aligned_pm.ply`) and re-run.

### 4 Support surface
- The global plane is fitted to the largest horizontal surface of the scene (lowest 2 cm band), i.e. the bare table. In 213105 the paper towel sits 4.5-5.1 mm above it (ring MAD 0.8 mm: a clean constant, `support_rings.png`). On the plate the surface under and around each item is a bowl: ring heights 5-20 mm, MAD 2.7-2.9 mm for a constant; the support under the footprint estimated as 8.8 / 10.1 / 5.2 mm (kiwi, const / plane / quad) and 15.7 / 12.8 / 7.3 mm (sweet potato). The kiwi LiDAR top is 5.3 cm above the global plane on the plate vs 4.45 cm on the towel (8 mm apart); the support offsets (8.8 / 10.1 mm vs 4.5 mm, const / plane) explain 4-6 mm of that, leaving about 4 mm (4.4 cm vs 4.0 cm above its own support), which is within the quad-fit and kiwi-pose uncertainty. With a quadratic support (5.2 mm) the plate kiwi is 4.8 cm, i.e. the support model is the main unknown.
- Effect, plain LiDAR envelope: global plane 17.3 % MAE (towel 10.3 %, plate 24.3 %); constant 7.5 % (2.2 % / 12.9 %); plane 5.4 % (2.3 % / 8.5 %); quadratic 6.3 % (2.4 % / 10.2 %). Towel scan: kiwi -1 %, sweet potato -4 % with no tuned ratio. Plate kiwi +34 % to +5-8 % (const/plane), +17 % (quad); plate sweet potato +14 % to -18 % (const), -12 % (plane), -4 % (quad): the sign and size depend on the support model by +-10 %, so the plate scan is not resolved. A 1 mm change in support height moves the envelope by 4-5 % (kiwi 2.7 mL/mm, sweet potato 5.7 mL/mm).
- The tuned corrections were compensating the support bias: with a local support `env/1.28` falls to 19.5-24.6 % MAE and `ellipsoid_clip-0.75` to 8-11 %, while untuned `ellipsoid_clip` (no shrink) stays at 7.0-7.5 %. The 1.28 envelope ratio and the 0.75 mm shrink should be re-derived if the support is fixed.
- `container_fit_ok` is null on both scans by construction: `run_meal` only sets it when a `--container` template is passed (`reg_info = {"container": "plane"}` otherwise), and there is no empty-plate template. It is not a failed registration. A ring-fitted local support is a template-free alternative; a registered plate (`ContainerTemplate`) would be better for the bowl-shaped plate.
- SAM 3D shapes do not depend on the support height (a mesh simply rests on whatever support it is given), so raw SAM volume has 0 %/mm sensitivity to the +-2 mm offset (envelope 4-5 %/mm, `sam_ext` 5-7 %/mm because its scale uses the LiDAR height above the support, carved SAM 0-2 %/mm, ellipsoid 0-3 %/mm).

### 5 Combinations
- fused SAM 3D, then carving, then local support (`fuse_pm_maj+k1` with const/plane/quad): MAE 13.9 / 13.2 / 13.1 %; kiwi towel -1 % to +1 %, kiwi plate +4 % to +8 %, but sweet potato -15 % to -32 %. Support alone does not change the SAM volume (shape-defined); it only changes what the carve and the extent scale see.
- ellipsoid fit then carving (global support): `ell_clip+f10` 3.9 %, `+k2` 5.6 %, `+k1` 6.5 % vs tuned `ellipsoid_clip-0.75` 4.3 % and untuned `ellipsoid_clip` 7.7 %. So carving replaces the tuned 0.75 mm shrink with a data-driven one on the global plane (the fraction rule slightly better than the count rules). With a corrected support it worsens (const: 11.8 %), again because the masks then cut a shape that no longer overshoots. These differences are within noise for 4 items.

## Sensitivity (global support, MAE % over the 4 items; towel-only in `tables.md`)
- Carve rule on `sam_pm`: k1 13.5, k2 14.0, k3 14.7, k5 16.3; fraction 5 % 14.6, 10 % 16.2, 20 % 17.2.
- Voxel size 1 / 2 / 3 mm: 14.0 / 14.1 / 14.3 (k2).
- Number of views 6 / 12 / 24 / 48 / 96: 17.8 / 17.0 / 15.2 / 14.0 / 13.8 (k2). Carving is stable from about 24 views.
- Mask tolerance 0 / 1 / 2 / auto (2-4) / 4 / 6 px: 15.5 / 14.5 / 13.6 / 14.0 / 13.5 / 15.1 (k2).
- Support model: see the four headline tables.

## Interpretation
Mask carving makes the SAM 3D mesh geometrically consistent with the SAM 3 masks (IoU 0.76-0.82 to 0.90-0.91 on the towel scan, held out too) and removes most of the pointmap-scale overshoot, but a consistent silhouette does not make the volume right: volume needs the height, and the masks from a short arc, plus SAM 3D shapes that are 20 % off in height in either direction (kiwi too tall, sweet potato too flat), do not provide it. LiDAR does provide it, if the reference surface is right. The mesh therefore adds little here once the support is fixed, and the volume error of every method is dominated by (a) the support surface (4-15 mm, 4-5 % per mm), (b) SAM 3D shape/height errors (10-25 %), and only then (c) the footprint overshoot that carving fixes.

## Recommendation
1. Replace the global-plane height by a local support (constant or plane fit to flat non-food points 10-30 mm around each item). On these two scans this alone gives 2.2-2.3 % MAE on the towel scan for the plain envelope, versus 10.3 %. Flag it as unreliable when the ring MAD exceeds about 2 mm (the plate scan: 2.7-2.9 mm) and report the volume range over const/plane/quad.
2. Re-derive `ENVELOPE_RATIO` (1.28) and the ellipsoid shrink after that change; they currently hide a 5 mm support offset.
3. If SAM 3D is kept, use it only through mask carving (k=1 or 2, automatic tolerance, 24+ views), fused over frames, and do not expect it to beat the LiDAR envelope or the ellipsoid fit; fix its height with a LiDAR-constrained anisotropic scale (`silfitA+L`, 8.9 %) rather than isotropic scaling.
4. For the plate, register an empty-plate template (`--container`) or measure the plate floor; the ring estimate is ambiguous by 5 mm (+-15 mL for the kiwi).

## Caveats
- Four items in two scans; MAE differences below about 3 % are not significant, and truth is itself +-3 % (density).
- The rule defaults (k=2 for the headline, 1 mm voxels, 48 views, tolerance from LiDAR) were fixed before looking at the volumes; the support model (const/plane/quad), the best silhouette variant and the ellipsoid combination were picked from results shown here, so their rank is optimistic. `ellipsoid_clip-0.75` was tuned on these same items before this work.
- Only 2-3 SAM 3D meshes per item; majority fusion is untested at n >= 5.
- ARKit pose drift and a mask-vs-pose offset limit the IoU to about 0.9, so the carve tolerance partly absorbs registration error rather than mask error. Masks include some shadowed side wall.
- The SAM 3D meshes were decimated to 12k faces; my voxeliser gives about 5 % lower volume than shell-filling and therefore the old `sam3d.md` numbers are not exactly reproducible.
- The silhouette rasteriser (splat, close, fill) has a small bias; IoU values compare methods but are not absolute.
- Plate scan: the "local support" is not a measurement of the plate; treat all 212836 rows with local support as sensitivity, not as results.
- Test: `pytest pipeline/eval/sam3d_refine.py` (`demo()`): a 30 mm sphere carved against the silhouettes of a 25 mm sphere from 48 synthetic cameras recovers 64.6 mL (k1) / 66.8 mL (f10) vs truth 65.45 mL (within 2.1 %), also with 3 views whose mask is empty.

## Figures
`carve_<scan>_<item>.png` (SAM 3D before in blue, after carving in green, mask in red, 3 frames, single mesh and fused), `section_<scan>_<item>_{global,const}.png` (long/short-axis cross-sections with LiDAR points and the support), `support_rings.png`, `summary_errors.png` (MAE by method, global vs local support).

## Appendix: all methods, global support


| method | 213105 sweet potato | 213105 kiwi | 212836 kiwi | 212836 sweet potato | MAE all | MAE 213105 (towel) | MAE 212836 (plate) |
|---|---|---|---|---|---|---|---|
| envelope | 271 (+8%) | 102 (+13%) | 121 (+34%) | 288 (+14%) | 17.3 | 10.3 | 24.3 |
| env/1.28 | 212 (-16%) | 79 (-12%) | 94 (+5%) | 225 (-11%) | 10.8 | 13.8 | 7.7 |
| ellipsoid_clip | 239 (-5%) | 95 (+6%) | 101 (+12%) | 271 (+8%) | 7.7 | 5.6 | 9.9 |
| ellipsoid_clip-0.75 | 226 (-10%) | 89 (-1%) | 93 (+4%) | 256 (+2%) | 4.3 | 5.9 | 2.7 |
| sam_pm | 228 (-10%) | 130 (+45%) | 123 (+36%) | 271 (+8%) | 24.6 | 27.1 | 22.0 |
| sam_pm+k1 | 197 (-22%) | 104 (+16%) | 90 (+0%) | 211 (-16%) | 13.5 | 18.8 | 8.3 |
| sam_pm+k2 | 199 (-21%) | 106 (+17%) | 93 (+3%) | 217 (-14%) | 14.0 | 19.2 | 8.7 |
| sam_pm+f10 | 203 (-19%) | 110 (+23%) | 101 (+12%) | 226 (-10%) | 16.2 | 21.0 | 11.3 |
| sam_ext | 250 (-1%) | 73 (-18%) | 95 (+6%) | 240 (-5%) | 7.5 | 9.6 | 5.4 |
| sam_ext+k1 | 207 (-18%) | 71 (-21%) | 77 (-15%) | 191 (-24%) | 19.4 | 19.2 | 19.5 |
| sam_ext+k2 | 210 (-17%) | 72 (-20%) | 79 (-13%) | 195 (-22%) | 18.0 | 18.5 | 17.6 |
| sam_ext+f10 | 215 (-15%) | 72 (-20%) | 84 (-6%) | 205 (-19%) | 14.9 | 17.2 | 12.6 |
| fuse_pm_inter | 188 (-25%) | 106 (+18%) | 102 (+13%) | 189 (-25%) | 20.3 | 21.5 | 19.1 |
| fuse_pm_inter+k1 | 170 (-33%) | 93 (+3%) | 74 (-18%) | 159 (-37%) | 22.7 | 18.0 | 27.4 |
| fuse_pm_inter+k2 | 172 (-32%) | 94 (+5%) | 76 (-15%) | 162 (-36%) | 21.9 | 18.3 | 25.5 |
| fuse_pm_inter+f10 | 174 (-31%) | 98 (+8%) | 83 (-7%) | 168 (-33%) | 20.0 | 19.6 | 20.3 |
| fuse_pm_maj | 188 (-25%) | 106 (+18%) | 124 (+37%) | 266 (+5%) | 21.5 | 21.5 | 21.4 |
| fuse_pm_maj+k1 | 170 (-33%) | 93 (+3%) | 90 (+0%) | 207 (-18%) | 13.5 | 18.0 | 9.1 |
| fuse_pm_maj+k2 | 172 (-32%) | 94 (+5%) | 93 (+3%) | 212 (-16%) | 13.9 | 18.3 | 9.5 |
| fuse_pm_maj+f10 | 174 (-31%) | 98 (+8%) | 101 (+12%) | 222 (-12%) | 15.9 | 19.6 | 12.2 |
| fuse_pm_mean50 | 267 (+6%) | 154 (+71%) | 124 (+37%) | 266 (+5%) | 30.1 | 38.7 | 21.4 |
| fuse_pm_mean50+k1 | 223 (-11%) | 115 (+28%) | 90 (+0%) | 207 (-18%) | 14.3 | 19.6 | 9.1 |
| fuse_pm_mean50+k2 | 227 (-10%) | 117 (+30%) | 93 (+3%) | 212 (-16%) | 14.8 | 20.1 | 9.5 |
| fuse_pm_mean50+f10 | 232 (-8%) | 123 (+37%) | 101 (+12%) | 222 (-12%) | 17.3 | 22.4 | 12.2 |
| fuse_ext_inter | 222 (-12%) | 59 (-34%) | 83 (-8%) | 206 (-18%) | 18.0 | 22.9 | 13.0 |
| fuse_ext_inter+k1 | 197 (-22%) | 59 (-34%) | 66 (-27%) | 176 (-30%) | 28.1 | 27.9 | 28.4 |
| fuse_ext_inter+k2 | 200 (-21%) | 59 (-34%) | 68 (-25%) | 180 (-29%) | 27.1 | 27.4 | 26.7 |
| fuse_ext_inter+f10 | 204 (-19%) | 59 (-34%) | 73 (-19%) | 187 (-26%) | 24.5 | 26.7 | 22.4 |
| fuse_ext_maj | 222 (-12%) | 59 (-34%) | 96 (+6%) | 239 (-5%) | 14.3 | 22.9 | 5.7 |
| fuse_ext_maj+k1 | 197 (-22%) | 59 (-34%) | 76 (-15%) | 190 (-25%) | 23.9 | 27.9 | 19.9 |
| fuse_ext_maj+k2 | 200 (-21%) | 59 (-34%) | 78 (-13%) | 195 (-23%) | 22.7 | 27.4 | 17.9 |
| fuse_ext_maj+f10 | 204 (-19%) | 59 (-34%) | 84 (-6%) | 203 (-19%) | 19.8 | 26.7 | 13.0 |
| fuse_ext_mean50 | 277 (+10%) | 88 (-3%) | 96 (+6%) | 239 (-5%) | 6.0 | 6.3 | 5.7 |
| fuse_ext_mean50+k1 | 217 (-14%) | 83 (-7%) | 76 (-15%) | 190 (-25%) | 15.2 | 10.6 | 19.9 |
| fuse_ext_mean50+k2 | 221 (-12%) | 84 (-7%) | 78 (-13%) | 195 (-23%) | 13.8 | 9.6 | 17.9 |
| fuse_ext_mean50+f10 | 226 (-10%) | 85 (-5%) | 84 (-6%) | 203 (-19%) | 10.4 | 7.8 | 13.0 |
| hull+k1 | 378 (+50%) | 143 (+59%) | 179 (+99%) | 379 (+50%) | 64.6 | 54.5 | 74.8 |
| hull+k2 | 396 (+57%) | 148 (+64%) | 188 (+109%) | 399 (+58%) | 72.0 | 60.7 | 83.4 |
| hull+f10 | 411 (+63%) | 163 (+81%) | 201 (+123%) | 416 (+65%) | 83.1 | 71.9 | 94.2 |
| ell_clip | 239 (-5%) | 95 (+6%) | 101 (+12%) | 271 (+8%) | 7.7 | 5.6 | 9.9 |
| ell_clip+k1 | 232 (-8%) | 90 (+1%) | 83 (-8%) | 228 (-10%) | 6.5 | 4.2 | 8.8 |
| ell_clip+k2 | 234 (-7%) | 92 (+2%) | 85 (-6%) | 233 (-8%) | 5.6 | 4.4 | 6.8 |
| ell_clip+f10 | 236 (-6%) | 94 (+4%) | 91 (+1%) | 241 (-4%) | 3.9 | 5.2 | 2.5 |
| ell_clip-0.75 | 226 (-10%) | 89 (-1%) | 93 (+4%) | 256 (+2%) | 4.3 | 5.9 | 2.7 |
| ell_clip-0.75+k1 | 222 (-12%) | 86 (-4%) | 78 (-13%) | 220 (-13%) | 10.4 | 8.1 | 12.7 |
| ell_clip-0.75+k2 | 223 (-12%) | 87 (-3%) | 80 (-11%) | 224 (-11%) | 9.2 | 7.4 | 11.0 |
| ell_clip-0.75+f10 | 224 (-11%) | 88 (-2%) | 85 (-5%) | 232 (-8%) | 6.5 | 6.5 | 6.5 |
| silfit | 189 (-25%) | 92 (+2%) | 108 (+20%) | 237 (-6%) | 13.2 | 13.5 | 12.9 |
| silfit+k1 | 177 (-30%) | 87 (-3%) | 85 (-6%) | 191 (-24%) | 15.7 | 16.4 | 15.0 |
| silfit+k2 | 178 (-29%) | 88 (-2%) | 87 (-3%) | 195 (-22%) | 14.2 | 15.7 | 12.8 |
| silfit+f10 | 181 (-28%) | 90 (+0%) | 94 (+4%) | 204 (-19%) | 12.9 | 14.1 | 11.7 |
| fuse_silfit_inter | 167 (-34%) | 78 (-13%) | 85 (-5%) | 198 (-21%) | 18.4 | 23.5 | 13.3 |
| fuse_silfit_inter+k1 | 159 (-37%) | 77 (-15%) | 66 (-27%) | 166 (-34%) | 28.2 | 25.9 | 30.5 |
| fuse_silfit_inter+k2 | 160 (-37%) | 77 (-14%) | 68 (-25%) | 169 (-33%) | 27.2 | 25.4 | 28.9 |
| fuse_silfit_inter+f10 | 162 (-36%) | 78 (-14%) | 73 (-18%) | 176 (-30%) | 24.5 | 24.6 | 24.3 |
| fuse_silfit_maj | 167 (-34%) | 78 (-13%) | 109 (+21%) | 237 (-6%) | 18.6 | 23.5 | 13.6 |
| fuse_silfit_maj+k1 | 159 (-37%) | 77 (-15%) | 84 (-6%) | 191 (-24%) | 20.6 | 25.9 | 15.2 |
| fuse_silfit_maj+k2 | 160 (-37%) | 77 (-14%) | 87 (-4%) | 195 (-22%) | 19.2 | 25.4 | 13.1 |
| fuse_silfit_maj+f10 | 162 (-36%) | 78 (-14%) | 94 (+4%) | 204 (-19%) | 18.1 | 24.6 | 11.6 |
| silfit+L | 206 (-18%) | 90 (-0%) | 111 (+24%) | 263 (+4%) | 11.7 | 9.3 | 14.0 |
| silfit+L+k1 | 186 (-26%) | 86 (-5%) | 85 (-6%) | 204 (-19%) | 13.8 | 15.3 | 12.4 |
| silfit+L+k2 | 188 (-25%) | 87 (-4%) | 87 (-3%) | 209 (-17%) | 12.3 | 14.5 | 10.1 |
| silfit+L+f10 | 192 (-24%) | 88 (-2%) | 94 (+5%) | 218 (-13%) | 10.9 | 12.9 | 9.0 |
| fuse_silfit+L_inter | 182 (-28%) | 77 (-14%) | 94 (+5%) | 227 (-10%) | 14.1 | 21.0 | 7.3 |
| fuse_silfit+L_inter+k1 | 170 (-33%) | 76 (-15%) | 72 (-19%) | 185 (-26%) | 23.5 | 24.0 | 23.0 |
| fuse_silfit+L_inter+k2 | 172 (-32%) | 76 (-15%) | 75 (-17%) | 190 (-25%) | 22.2 | 23.5 | 20.9 |
| fuse_silfit+L_inter+f10 | 174 (-31%) | 77 (-14%) | 81 (-10%) | 198 (-22%) | 19.2 | 22.6 | 15.7 |
| fuse_silfit+L_maj | 182 (-28%) | 77 (-14%) | 110 (+23%) | 264 (+5%) | 17.3 | 21.0 | 13.6 |
| fuse_silfit+L_maj+k1 | 170 (-33%) | 76 (-15%) | 85 (-6%) | 203 (-19%) | 18.3 | 24.0 | 12.7 |
| fuse_silfit+L_maj+k2 | 172 (-32%) | 76 (-15%) | 87 (-3%) | 209 (-17%) | 16.9 | 23.5 | 10.3 |
| fuse_silfit+L_maj+f10 | 174 (-31%) | 77 (-14%) | 94 (+5%) | 218 (-14%) | 15.8 | 22.6 | 9.0 |
| sam_pm+D | 193 (-23%) | 76 (-15%) | 89 (-1%) | 226 (-10%) | 12.6 | 19.5 | 5.8 |
| sam_pm+k2+D | 190 (-25%) | 75 (-17%) | 77 (-14%) | 209 (-17%) | 18.2 | 20.8 | 15.7 |
| fuse_pm_maj+D | 170 (-33%) | 70 (-23%) | 90 (-0%) | 222 (-12%) | 16.8 | 27.7 | 5.9 |
| fuse_pm_maj+k2+D | 167 (-34%) | 69 (-23%) | 78 (-14%) | 207 (-18%) | 22.1 | 28.3 | 15.9 |
| sam_ext+D | 203 (-19%) | 67 (-25%) | 84 (-6%) | 209 (-17%) | 17.0 | 22.3 | 11.7 |
| sam_ext+k2+D | 199 (-21%) | 67 (-26%) | 74 (-18%) | 192 (-24%) | 22.1 | 23.3 | 20.8 |
| fuse_ext_maj+D | 193 (-23%) | 57 (-36%) | 85 (-6%) | 208 (-17%) | 20.9 | 29.9 | 11.8 |
| fuse_ext_maj+k2+D | 190 (-25%) | 57 (-36%) | 74 (-18%) | 192 (-24%) | 25.7 | 30.5 | 20.9 |
| hull+D | 380 (+51%) | 140 (+56%) | 208 (+131%) | 487 (+93%) | 82.7 | 53.1 | 112.2 |
| hull+k2+D | 281 (+11%) | 92 (+2%) | 122 (+35%) | 286 (+14%) | 15.6 | 6.9 | 24.4 |
| ell_clip-0.75+D | 215 (-15%) | 83 (-7%) | 83 (-7%) | 233 (-8%) | 9.2 | 10.9 | 7.5 |
| ell_clip-0.75+k2+D | 215 (-15%) | 83 (-8%) | 75 (-17%) | 218 (-14%) | 13.4 | 11.5 | 15.4 |
| silfitA | 225 (-11%) | 98 (+8%) | 127 (+41%) | 264 (+5%) | 16.3 | 9.5 | 23.0 |
| silfitA+k2 | 218 (-14%) | 94 (+4%) | 114 (+27%) | 244 (-3%) | 11.9 | 8.9 | 14.9 |
| silfitA+D | 198 (-21%) | 70 (-22%) | 78 (-14%) | 210 (-16%) | 18.3 | 21.6 | 15.1 |
| silfitA+k2+D | 198 (-22%) | 70 (-22%) | 74 (-18%) | 204 (-19%) | 20.2 | 21.8 | 18.6 |
| fuse_silfitA_maj | 205 (-18%) | 85 (-5%) | 127 (+42%) | 267 (+6%) | 17.7 | 11.8 | 23.7 |
| fuse_silfitA_maj+k2 | 202 (-20%) | 84 (-6%) | 114 (+27%) | 248 (-2%) | 13.6 | 13.0 | 14.2 |
| fuse_silfitA_maj+k2+D | 187 (-26%) | 65 (-27%) | 74 (-18%) | 205 (-19%) | 22.3 | 26.5 | 18.1 |
| silfitA+L | 224 (-11%) | 88 (-2%) | 109 (+22%) | 254 (+1%) | 8.9 | 6.6 | 11.1 |
| silfitA+L+k2 | 217 (-14%) | 84 (-6%) | 97 (+8%) | 231 (-8%) | 9.2 | 10.1 | 8.2 |
| silfitA+L+D | 199 (-21%) | 74 (-17%) | 83 (-8%) | 217 (-14%) | 15.1 | 19.3 | 11.0 |
| silfitA+L+k2+D | 198 (-21%) | 74 (-18%) | 75 (-17%) | 209 (-17%) | 18.3 | 19.7 | 16.9 |
| fuse_silfitA+L_maj | 207 (-18%) | 78 (-13%) | 110 (+22%) | 254 (+1%) | 13.4 | 15.6 | 11.2 |
| fuse_silfitA+L_maj+k2 | 203 (-19%) | 77 (-15%) | 97 (+8%) | 233 (-8%) | 12.5 | 17.2 | 7.7 |
| fuse_silfitA+L_maj+k2+D | 189 (-25%) | 69 (-23%) | 75 (-16%) | 209 (-17%) | 20.4 | 24.1 | 16.7 |

### Carving diagnostics

| method | item | kept | IoU before in / held | IoU after in / held |
|---|---|---|---|---|
| sam_pm+k1 | 213105 sweet potato | 0.87 | 0.820 / 0.821 | 0.908 / 0.909 |
| sam_pm+k1 | 213105 kiwi | 0.80 | 0.761 / 0.762 | 0.902 / 0.908 |
| sam_pm+k1 | 212836 kiwi | 0.70 | 0.746 / 0.753 | 0.807 / 0.810 |
| sam_pm+k1 | 212836 sweet potato | 0.77 | 0.780 / 0.780 | 0.824 / 0.823 |
| sam_pm+k2 | 213105 sweet potato | 0.88 | 0.820 / 0.821 | 0.911 / 0.913 |
| sam_pm+k2 | 213105 kiwi | 0.81 | 0.761 / 0.762 | 0.903 / 0.909 |
| sam_pm+k2 | 212836 kiwi | 0.73 | 0.746 / 0.753 | 0.810 / 0.814 |
| sam_pm+k2 | 212836 sweet potato | 0.79 | 0.780 / 0.780 | 0.834 / 0.834 |
| sam_pm+f10 | 213105 sweet potato | 0.89 | 0.820 / 0.821 | 0.911 / 0.913 |
| sam_pm+f10 | 213105 kiwi | 0.85 | 0.761 / 0.762 | 0.902 / 0.907 |
| sam_pm+f10 | 212836 kiwi | 0.79 | 0.746 / 0.753 | 0.808 / 0.813 |
| sam_pm+f10 | 212836 sweet potato | 0.82 | 0.780 / 0.780 | 0.841 / 0.842 |
| sam_ext+k1 | 213105 sweet potato | 0.83 | 0.792 / 0.792 | 0.922 / 0.923 |
| sam_ext+k1 | 213105 kiwi | 0.97 | 0.812 / 0.815 | 0.810 / 0.814 |
| sam_ext+k1 | 212836 kiwi | 0.77 | 0.750 / 0.757 | 0.763 / 0.766 |
| sam_ext+k1 | 212836 sweet potato | 0.79 | 0.790 / 0.790 | 0.814 / 0.814 |
| sam_ext+k2 | 213105 sweet potato | 0.85 | 0.792 / 0.792 | 0.925 / 0.926 |
| sam_ext+k2 | 213105 kiwi | 0.97 | 0.812 / 0.815 | 0.811 / 0.816 |
| sam_ext+k2 | 212836 kiwi | 0.79 | 0.750 / 0.757 | 0.767 / 0.771 |
| sam_ext+k2 | 212836 sweet potato | 0.81 | 0.790 / 0.790 | 0.826 / 0.825 |
| sam_ext+f10 | 213105 sweet potato | 0.86 | 0.792 / 0.792 | 0.924 / 0.926 |
| sam_ext+f10 | 213105 kiwi | 0.98 | 0.812 / 0.815 | 0.814 / 0.818 |
| sam_ext+f10 | 212836 kiwi | 0.85 | 0.750 / 0.757 | 0.768 / 0.773 |
| sam_ext+f10 | 212836 sweet potato | 0.84 | 0.790 / 0.790 | 0.833 / 0.833 |
| fuse_pm_maj+k1 | 213105 sweet potato | 0.90 | 0.845 / 0.847 | 0.890 / 0.891 |
| fuse_pm_maj+k1 | 213105 kiwi | 0.88 | 0.820 / 0.825 | 0.899 / 0.907 |
| fuse_pm_maj+k1 | 212836 kiwi | 0.73 | 0.763 / 0.771 | 0.816 / 0.819 |
| fuse_pm_maj+k1 | 212836 sweet potato | 0.78 | 0.809 / 0.807 | 0.840 / 0.839 |
| fuse_pm_maj+k2 | 213105 sweet potato | 0.91 | 0.845 / 0.847 | 0.893 / 0.895 |
| fuse_pm_maj+k2 | 213105 kiwi | 0.89 | 0.820 / 0.825 | 0.901 / 0.909 |
| fuse_pm_maj+k2 | 212836 kiwi | 0.75 | 0.763 / 0.771 | 0.819 / 0.823 |
| fuse_pm_maj+k2 | 212836 sweet potato | 0.80 | 0.809 / 0.807 | 0.853 / 0.852 |
| fuse_pm_maj+f10 | 213105 sweet potato | 0.93 | 0.845 / 0.847 | 0.894 / 0.897 |
| fuse_pm_maj+f10 | 213105 kiwi | 0.92 | 0.820 / 0.825 | 0.901 / 0.908 |
| fuse_pm_maj+f10 | 212836 kiwi | 0.82 | 0.763 / 0.771 | 0.815 / 0.820 |
| fuse_pm_maj+f10 | 212836 sweet potato | 0.83 | 0.809 / 0.807 | 0.859 / 0.859 |
| silfit+k1 | 213105 sweet potato | 0.93 | 0.868 / 0.869 | 0.887 / 0.888 |
| silfit+k1 | 213105 kiwi | 0.95 | 0.884 / 0.889 | 0.885 / 0.891 |
| silfit+k1 | 212836 kiwi | 0.75 | 0.758 / 0.766 | 0.780 / 0.783 |
| silfit+k1 | 212836 sweet potato | 0.80 | 0.813 / 0.810 | 0.820 / 0.819 |
| silfit+k2 | 213105 sweet potato | 0.94 | 0.868 / 0.869 | 0.890 / 0.891 |
| silfit+k2 | 213105 kiwi | 0.96 | 0.884 / 0.889 | 0.888 / 0.894 |
| silfit+k2 | 212836 kiwi | 0.77 | 0.758 / 0.766 | 0.785 / 0.789 |
| silfit+k2 | 212836 sweet potato | 0.82 | 0.813 / 0.810 | 0.831 / 0.830 |
| silfit+f10 | 213105 sweet potato | 0.96 | 0.868 / 0.869 | 0.892 / 0.894 |
| silfit+f10 | 213105 kiwi | 0.98 | 0.884 / 0.889 | 0.891 / 0.897 |
| silfit+f10 | 212836 kiwi | 0.84 | 0.758 / 0.766 | 0.785 / 0.791 |
| silfit+f10 | 212836 sweet potato | 0.85 | 0.813 / 0.810 | 0.838 / 0.838 |
| ell_clip-0.75+k1 | 213105 sweet potato | 0.98 | 0.886 / 0.889 | 0.889 / 0.890 |
| ell_clip-0.75+k1 | 213105 kiwi | 0.97 | 0.836 / 0.838 | 0.840 / 0.842 |
| ell_clip-0.75+k1 | 212836 kiwi | 0.84 | 0.761 / 0.768 | 0.757 / 0.760 |
| ell_clip-0.75+k1 | 212836 sweet potato | 0.86 | 0.817 / 0.817 | 0.819 / 0.820 |
| ell_clip-0.75+k2 | 213105 sweet potato | 0.99 | 0.886 / 0.889 | 0.890 / 0.892 |
| ell_clip-0.75+k2 | 213105 kiwi | 0.98 | 0.836 / 0.838 | 0.841 / 0.842 |
| ell_clip-0.75+k2 | 212836 kiwi | 0.86 | 0.761 / 0.768 | 0.759 / 0.763 |
| ell_clip-0.75+k2 | 212836 sweet potato | 0.88 | 0.817 / 0.817 | 0.827 / 0.828 |
| ell_clip-0.75+f10 | 213105 sweet potato | 0.99 | 0.886 / 0.889 | 0.890 / 0.892 |
| ell_clip-0.75+f10 | 213105 kiwi | 0.99 | 0.836 / 0.838 | 0.839 / 0.841 |
| ell_clip-0.75+f10 | 212836 kiwi | 0.91 | 0.761 / 0.768 | 0.760 / 0.765 |
| ell_clip-0.75+f10 | 212836 sweet potato | 0.90 | 0.817 / 0.817 | 0.831 / 0.832 |

### Frame-to-frame spread

| method | 213105 sweet potato | 213105 kiwi | 212836 kiwi | 212836 sweet potato | mean |
|---|---|---|---|---|---|
| sam_pm | 23 | 8 | 8 | 42 | 20 |
| sam_pm+k1 | 20 | 13 | 18 | 28 | 20 |
| sam_pm+k2 | 20 | 13 | 18 | 29 | 20 |
| sam_ext | 15 | 1 | 5 | 15 | 9 |
| sam_ext+k2 | 3 | 6 | 9 | 3 | 5 |
| silfit | 8 | 14 | 14 | 18 | 14 |
| silfit+k2 | 11 | 15 | 21 | 19 | 17 |
| silfit+L | 4 | 8 | 4 | 8 | 6 |
| silfitA+L | 1 | 4 | 3 | 8 | 4 |

### Support moved by -2 / +2 mm

| method | 213105 sweet potato | 213105 kiwi | 212836 kiwi | 212836 sweet potato |
|---|---|---|---|---|
| envelope | +11.3 / -11.3 (4%/mm) | +5.4 / -5.4 (5%/mm) | +5.3 / -5.3 (4%/mm) | +10.3 / -10.3 (4%/mm) |
| ellipsoid_clip | +2.4 / -3.7 (1%/mm) | +2.3 / -3.0 (3%/mm) | +0.1 / -0.7 (0%/mm) | +2.9 / -4.0 (1%/mm) |
| sam_pm | -0.0 / +0.0 (-0%/mm) | -0.0 / -0.0 (-0%/mm) | -0.0 / -0.0 (-0%/mm) | -0.1 / +0.0 (-0%/mm) |
| sam_pm+k2 | -1.0 / +0.5 (-0%/mm) | +0.8 / -1.3 (1%/mm) | -2.4 / +2.0 (-2%/mm) | -4.1 / +3.6 (-2%/mm) |
| sam_ext | +13.2 / -13.0 (5%/mm) | +5.0 / -4.9 (7%/mm) | +5.4 / -5.5 (6%/mm) | +11.1 / -11.0 (5%/mm) |
| fuse_pm_maj | -0.1 / +0.0 (-0%/mm) | +0.0 / +0.0 (0%/mm) | -0.0 / -0.0 (-0%/mm) | -0.1 / +0.0 (-0%/mm) |
| fuse_pm_maj+k2 | -1.0 / +0.6 (-0%/mm) | +0.7 / -1.2 (1%/mm) | -2.4 / +2.0 (-2%/mm) | -4.0 / +3.5 (-2%/mm) |
| hull+k2 | +10.1 / -10.5 (3%/mm) | +3.8 / -4.0 (3%/mm) | +2.6 / -2.9 (1%/mm) | +6.1 / -6.5 (2%/mm) |

### Sensitivity (all runs)

| variant | method | MAE all | MAE towel |
|---|---|---|---|
| rule k1 (1 mm, 48 views, auto tol) | sam_pm+k1 | 13.5 | 18.8 |
| rule k2 (1 mm, 48 views, auto tol) | sam_pm+k2 | 14.0 | 19.2 |
| rule k3 (1 mm, 48 views, auto tol) | sam_pm+k3 | 14.7 | 19.6 |
| rule k5 (1 mm, 48 views, auto tol) | sam_pm+k5 | 16.3 | 21.0 |
| rule f05 (1 mm, 48 views, auto tol) | sam_pm+f05 | 14.6 | 19.6 |
| rule f10 (1 mm, 48 views, auto tol) | sam_pm+f10 | 16.2 | 21.0 |
| rule f20 (1 mm, 48 views, auto tol) | sam_pm+f20 | 17.2 | 22.2 |
| rule k1 (1 mm, 48 views, auto tol) | fuse_pm_maj+k1 | 13.5 | 18.0 |
| rule k2 (1 mm, 48 views, auto tol) | fuse_pm_maj+k2 | 13.9 | 18.3 |
| rule k3 (1 mm, 48 views, auto tol) | fuse_pm_maj+k3 | 14.7 | 18.6 |
| rule k5 (1 mm, 48 views, auto tol) | fuse_pm_maj+k5 | 16.0 | 19.6 |
| rule f05 (1 mm, 48 views, auto tol) | fuse_pm_maj+f05 | 14.6 | 18.6 |
| rule f10 (1 mm, 48 views, auto tol) | fuse_pm_maj+f10 | 15.9 | 19.6 |
| rule f20 (1 mm, 48 views, auto tol) | fuse_pm_maj+f20 | 16.8 | 20.2 |
| rule k1 (1 mm, 48 views, auto tol) | hull+k1 | 64.6 | 54.5 |
| rule k2 (1 mm, 48 views, auto tol) | hull+k2 | 72.0 | 60.7 |
| rule k3 (1 mm, 48 views, auto tol) | hull+k3 | 77.8 | 65.1 |
| rule k5 (1 mm, 48 views, auto tol) | hull+k5 | 89.3 | 74.9 |
| rule f05 (1 mm, 48 views, auto tol) | hull+f05 | 74.2 | 63.3 |
| rule f10 (1 mm, 48 views, auto tol) | hull+f10 | 83.1 | 71.9 |
| rule f20 (1 mm, 48 views, auto tol) | hull+f20 | 105.5 | 87.5 |
| pitch_2mm | sam_pm+k2 | 14.1 | 19.4 |
| pitch_2mm | fuse_pm_maj+k2 | 14.0 | 18.5 |
| pitch_2mm | hull+k2 | 72.9 | 61.1 |
| pitch_2mm | sam_pm+f10 | 16.3 | 21.1 |
| pitch_2mm | fuse_pm_maj+f10 | 16.0 | 19.8 |
| pitch_3mm | sam_pm+k2 | 14.3 | 19.6 |
| pitch_3mm | fuse_pm_maj+k2 | 14.3 | 18.8 |
| pitch_3mm | hull+k2 | 75.6 | 62.3 |
| pitch_3mm | sam_pm+f10 | 16.5 | 21.5 |
| pitch_3mm | fuse_pm_maj+f10 | 16.3 | 20.1 |
| views_6 | sam_pm+k2 | 17.8 | 21.8 |
| views_6 | fuse_pm_maj+k2 | 17.5 | 19.9 |
| views_6 | hull+k2 | 133.4 | 97.0 |
| views_6 | sam_pm+f10 | 15.2 | 19.1 |
| views_6 | fuse_pm_maj+f10 | 15.3 | 18.2 |
| views_12 | sam_pm+k2 | 17.0 | 21.4 |
| views_12 | fuse_pm_maj+k2 | 16.8 | 19.9 |
| views_12 | hull+k2 | 97.4 | 77.7 |
| views_12 | sam_pm+f10 | 16.9 | 21.4 |
| views_12 | fuse_pm_maj+f10 | 16.6 | 19.9 |
| views_24 | sam_pm+k2 | 15.2 | 19.6 |
| views_24 | fuse_pm_maj+k2 | 15.1 | 18.6 |
| views_24 | hull+k2 | 79.6 | 65.7 |
| views_24 | sam_pm+f10 | 16.5 | 21.1 |
| views_24 | fuse_pm_maj+f10 | 16.3 | 19.7 |
| views_96 | sam_pm+k2 | 13.8 | 18.9 |
| views_96 | fuse_pm_maj+k2 | 13.8 | 18.1 |
| views_96 | hull+k2 | 66.7 | 56.2 |
| views_96 | sam_pm+f10 | 16.5 | 21.2 |
| views_96 | fuse_pm_maj+f10 | 16.2 | 19.7 |
| dil_0 | sam_pm+k2 | 15.5 | 16.4 |
| dil_0 | fuse_pm_maj+k2 | 17.2 | 19.0 |
| dil_0 | hull+k2 | 55.1 | 44.7 |
| dil_0 | sam_pm+f10 | 13.3 | 18.3 |
| dil_0 | fuse_pm_maj+f10 | 13.4 | 17.6 |
| dil_1 | sam_pm+k2 | 14.5 | 17.4 |
| dil_1 | fuse_pm_maj+k2 | 14.8 | 17.1 |
| dil_1 | hull+k2 | 60.5 | 50.0 |
| dil_1 | sam_pm+f10 | 13.0 | 19.3 |
| dil_1 | fuse_pm_maj+f10 | 13.0 | 18.3 |
| dil_2 | sam_pm+k2 | 13.6 | 18.3 |
| dil_2 | fuse_pm_maj+k2 | 13.6 | 17.6 |
| dil_2 | hull+k2 | 66.0 | 55.3 |
| dil_2 | sam_pm+f10 | 14.0 | 20.2 |
| dil_2 | fuse_pm_maj+f10 | 13.8 | 19.0 |
| dil_4 | sam_pm+k2 | 13.5 | 20.0 |
| dil_4 | fuse_pm_maj+k2 | 13.4 | 18.9 |
| dil_4 | hull+k2 | 76.9 | 66.0 |
| dil_4 | sam_pm+f10 | 15.6 | 21.7 |
| dil_4 | fuse_pm_maj+f10 | 15.3 | 20.1 |
| dil_6 | sam_pm+k2 | 15.1 | 21.5 |
| dil_6 | fuse_pm_maj+k2 | 14.7 | 19.9 |
| dil_6 | hull+k2 | 88.4 | 77.0 |
| dil_6 | sam_pm+f10 | 17.0 | 23.1 |
| dil_6 | fuse_pm_maj+f10 | 16.3 | 20.7 |
