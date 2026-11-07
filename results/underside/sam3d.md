# SAM 3D Objects vs fill-down (RQ3), real iPad scans

Truth: kiwi 95 g, about 90 mL; sweet potato 270 g, about 252 mL (mid of 245-260). Errors are relative to those.
Volumes are the median over 2-3 oblique frames per item (SAM 3 masks from the real_meal run, SAM 3D run with the LiDAR pointmap).
Envelope = current pipeline (TSDF surface filled straight down to the table).

| scan | item | envelope mL (err) | SAM 3D, LiDAR-extent-scaled mL (err) [frame spread] | SAM 3D, raw pointmap scale mL (err) [spread] |
|---|---|---|---|---|
| 213105 | kiwi | 104 (+15%) | **84 (-7%)** [80-89, 11%] | 138 (+52%) [133-143, 7%] |
| 213105 | sweet potato | 271 (+8%) | **266 (+5%)** [256-276, 8%] | 243 (-3%) [216-271, 22%] |
| 212836 | kiwi | 121 (+34%) | **101 (+11%)** [101-106, 5%] | 130 (+43%) [124-134, 8%] |
| 212836 | sweet potato | 287 (+14%) | **265 (+5%)** [241-286, 17%] | 289 (+15%) [209-328, 41%] |

Per-frame volumes (mL), extent-scaled / raw:
- 213105 kiwi f0 79.8 / 142.7, f19 88.8 / 132.6; sweet potato f9 275.7 / 216.0, f20 255.8 / 270.6
- 212836 kiwi f184 105.9 / 124.0, f213 100.8 / 129.6, f246 100.9 / 133.9; sweet potato f22 286.0 / 209.1, f210 241.2 / 289.2, f252 264.8 / 328.4

## How scale was set
- SAM 3D accepts a pointmap, so it was run with the ARKit LiDAR depth back-projected to a metric pointmap ("pm"). Its predicted layout scale then gives a metric mesh ("raw pointmap scale").
  Raw kiwi meshes are about 15-20% too long and too tall, so kiwi volume is overcounted by 40-50%, comparable to fill-down. Raw sweet potato spread is large.
- "LiDAR-extent-scaled": the pointmap-scaled mesh is rescaled by sqrt(height ratio * long-axis ratio) so its height above the table and its long horizontal axis match the item's fused LiDAR points (p99 height, 2-98 pct length). The scale does not come from ICP. Rigid-only ICP (scale fixed, trimmed, data->model plus model->upper-half->data so the unobserved underside does not pull the fit) places the mesh; it then rests on the table plane. Median residual 0.1-0.3 cm.
- Free-scale ICP against the visible-only surface collapses (scale 0.85-0.9, volumes 5-14 mL); it was rejected.
- Mesh volume: SAM 3D meshes are closed but contain inner shells (signed trimesh volume is only about 5% of the true one), so the solid volume is the filled voxelisation at extent/160.
- Mono (SAM 3D's own MoGe depth, no LiDAR) has an arbitrary scale (raw 8,000-34,000 mL). With the same extent matching it gives kiwi 87 / 105 mL and sweet potato 275 / 239 mL, but with larger spread (24-38% kiwi, 8-29% sweet potato). See results/sam3d_real/<scan>/volumes.json.

## Caveats
- Only 2 usable oblique frames per item in 213105 (3 in 212836); frame spread is thin evidence.
- The extent scale uses the LiDAR height/length of the same item, so it is not an independent measurement of size; the gain is the completed underside shape (no flat fill-down), which cuts the kiwi overcount from +15/+34% to -7/+11%.
- Figure titles on the right panels show the raw pointmap-scale volume; the aligned mesh drawn is the raw-scale mesh.

Files: results/sam3d_real/<scan>/{volumes.json,rows.json,fig_kiwi.png,fig_sweet_potato.png,*aligned_pm.ply}. Code: pipeline/eval/sam3d_real/, scripts/bouchet/sam3d_real*.sbatch.
