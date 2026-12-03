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

**Sanity characterisation** (splat cloud vs the existing fused LiDAR cloud, synthetic DEV scenes, against the GT surface): `results/splat/D_export_eval.md` (point density, surface error, coverage of the visible GT surface, hidden-underside coverage, colour completeness).
