# SPLAT_EXPORT: the splat point sets for CLS (stage D of docs/SPLAT_FUSION.md)

One `.npz` per scene (DEV-40 scenes only; no TEST scene was ever rendered or exported).  Producer: `pipeline/eval/splat_export.py`; the splat it comes from is a production fit (all 24 frames, fixed shipped refined poses, LiDAR-metric depth; `docs/SPLAT_FUSION.md` section 2).

**Where.** Cluster `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/splat/export/<scene>.npz` (scratch is purged after 30 days); local copy `/home/nate/data/foodseg_main/splat/export/<scene>.npz`.

**Contents** (`np.load(path)`; N points; keys in this order):

| key | shape / dtype | meaning |
|---|---|---|
| `xyz` | (N, 3) float32 | metres, pipeline world frame = the ARKit frame of the shipped refined poses (y up).  Same frame as the fused LiDAR cloud of `eval.heat_field` (`<scene>.cloud.npz`, `pts`) up to the pose refinement differences (about 1 mm); NOT the GT frame (register with `eval.dishfit_gt.register` for GT comparisons) |
| `rgb` | (N, 3) uint8 | DC colour of the Gaussian (view independent, denoised by the multi-view fit) |
| `normal` | (N, 3) float32 | unit surfel normal (2D surfels: the third axis), flipped to face the nearest camera of the 24-camera ring |
| `opacity` | (N,) float16 | Gaussian opacity, >= 0.5 by construction |
| `scale` | (N,) float16 | mean of the two surfel axis standard deviations (m): the local sampling scale of the surface (about 1-3 mm) |
| `nviews` | (N,) uint8 | how many of the 24 frames see the point (inside the frame, splat alpha > 0.5, rendered depth within 4 mm of the point's depth); 0-2 = weakly observed |
| `meta` | JSON string | `format` (`splatfuse-export-v1`), scene, source splat, `box_lo` / `box_hi` (the ROI box of the fit, pipeline frame), n_cameras, thresholds |

**What the points are.** Centres of the Gaussians with opacity >= 0.5 inside the ROI box (a 0.48 m square around the dish centre, table - 3 cm to table + 12 cm).  The table region is included (it is part of the box); a "food + dish" subset is `height above the fitted table plane > 3 mm` (the plane is in `<scene>.cloud.npz`).  Points are NOT uniformly sampled on the surface: surfels are denser where the photometric loss asked for detail (food edges); use `scale` if you need a density estimate, or voxel-downsample.

**What is not in it.** No per-point semantic label, no SAM feature, no underside / completed geometry (the splat cannot observe volume no camera saw), no GT.  If CLS wants per-Gaussian SAM masks or instance ids, say so in `COORDINATION.md` and they can be added from the stage-C label transfer (`splat_views.gaussian_labels`).

**Sanity characterisation** (splat cloud vs the existing fused LiDAR cloud, synthetic DEV scenes, against the GT surface): `results/splat/D/D_export_eval.md` (v1 and the v1 / v2 / LiDAR comparison), `results/splat/D_v2/` (v2 alone: `D_export_eval.md|json`, three-way table and the declared criterion in `D_compare.md`): point density, surface error, coverage of the visible GT surface, hidden-underside coverage, colour completeness.

## Recommended export: v2 (denser; use this one unless you need strict one-point-per-Gaussian)

| | v1 (first export) | **v2 (recommended)** |
|---|---|---|
| path (local) | `/home/nate/data/foodseg_main/splat/export/<scene>.npz` | **`/home/nate/data/foodseg_main/splat/export_v2/<scene>.npz`** |
| path (cluster, purged after 30 days) | `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/splat/export/` | `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/splat/export_v2/` |
| Gaussian selection | opacity >= 0.5, one point per Gaussian | opacity >= 0.2, three points per Gaussian |
| size | 96 MB (40 scenes) | 411 MB (40 scenes, median 395 000 points per scene (range 285 000-462 000) and 10.8 MB per scene in the whole ROI box incl. the table, v1 median 92 000; about 134 000 points on food + dish after the evaluation crop) |

The file format is IDENTICAL to v1 (same keys and dtypes, `meta["format"]` is still `splatfuse-export-v1`; v2 is told apart by `meta["opacity_min"] == 0.2` and `meta["oversample"] == 3`; `opacity` is therefore >= 0.2 in v2, not >= 0.5).  Per Gaussian the first point is its centre; the two extra points are random draws on the surfel's tangent plane (normal distribution, sigma 0.6 of the two surfel axis scales, clipped at 1.5 sigma; fixed seed 0) and copy the parent's `rgb`, `normal`, `opacity`, `scale`; `nviews` is recomputed for every point.  The extra points are not independent measurements: they raise the point density, and the lower opacity threshold adds Gaussians the v1 cut dropped.  If you need one point per measured surface element, take `opacity >= 0.5` and every third point, or use v1.

Measured on the 40 synthetic DEV scenes against the GT surface (median over scenes; `results/splat/D_v2/D_compare.md`): density **167.4 vs 72.8 points per cm2** of the LiDAR fused cloud (v1: 39.1), surface error median 1.49 mm (LiDAR 1.62, v1 1.45), 95th percentile 3.7 mm (LiDAR 8.0, v1 3.9), coverage of the visible GT within 2 mm 0.73 (LiDAR 0.72, v1 0.50), colour completeness 100 %.  v2 meets all three parts of the declared "fit for use" criterion (surface error not above the LiDAR cloud's by more than 0.5 mm, colour completeness >= 99 %, density not below the LiDAR cloud's); v1 failed the density part.  Same caveats as v1: synthetic scans only, DEV scenes only, no TEST scene exported, no underside (the hidden-underside coverage in the table is surfel thickness near visible edges, not a measurement of the underside).
