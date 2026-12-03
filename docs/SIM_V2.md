# SIM_V2: opt-in realism fixes of the synthetic scan generator ("recipe v2")

Written 2026-12-03 (overnight). Everything is OFF unless asked for: with no flag the spec sampler, the renderer, the finalizer and every re-finalizer produce output bit-identical to the code before this work (test: `pipeline/tests/test_simv2_regression.py`, which finalizes a seeded scene with the pre-v2 commit `738607df` and with the working tree and compares every output file). The audit that motivated the fixes used 2 real scans against 3-5 simulated ones, so every "real" number below is indicative, not a distribution.

Code: `pipeline/synth/simv2.py` (flags, constants), hooks in `spec.py` (camera), `spec_hard.py` (clutter, bowl cap), `render.py` / `tex_grade.py` (render-time colour), `finalize.py` (pose noise, confidence, metadata, post-hoc colour), `batch.py` (`--recipe`). Re-finalize variants of existing scenes: `pipeline/eval/simv2_make.py`. Statistics: `pipeline/eval/simv2_stats.py`, `pipeline/eval/posefix_consist.py`. Chain: `pipeline/eval/simv2_plan.py`, `simv2_queue.py`, `docs/NIGHTGEN.md`.

## How a flag is selected

`python -m synth.batch ... --recipe v2` (the bundle), `--recipe v2:fx,traj,rot` (a subset) or env `SYNTH_RECIPE`. The spec records `spec["recipe"] = {"name", "flags"}`, `render.py` and `finalize` read the recipe from the spec, and `gt.json` -> `provenance.recipe` records what was applied. No flag changes the number of draws taken from the scene's main random stream, so a v2 scene differs from its v1 twin (same seed and id) only through the flagged effects. Re-finalize: `finalize(..., recipe=[...])` with the same seed reproduces the original scan except for the flagged effects (checked: `lidar_v1` reproduces the deployed nightgen scans byte for byte except `meta.json`, which `synth.batch` rewrites after finalize with the settle keys).

## The fixes

| flag | what it does | where | in the bundle |
|---|---|---|---|
| A `fx` | nominal fx 1607 px at 1920 px width (v1 1440), the existing +-2 % jitter kept; plate framing distance uses the same fx (plate image fraction kept), image-plane shift uses it too | `spec.py` | yes |
| B `traj` | per-scan elevation centre N(68, 8) clipped to 52-82 deg, linear slope along the arc U(-12, 12) deg, a low-view dip in 35 % of scans (8-18 deg deep), jitter as v1, 8 % near-overhead frames (v1 15 %), ring arc U(200, 370) deg (v1 288-360; real 228 and 370); pose noise rescaled per unit time (steps x sqrt(dt / 1.30 s), jump rate x dt) so the total drift does not depend on the frame count (`--views 48` works) | `spec.py`, `finalize.py` | yes |
| C `rot` | rotation random-walk step x 0.5, translation unchanged. Also a re-finalize variant (`lidar_rot05`) | `finalize.py` | yes |
| D `colour` | post-hoc per-item colour correction on the kept linear frames (before the phone ISP chain); `colour_tex`: the same idea on the texture at render time | `simv2.py`, `finalize.py`, `render.py` | NO (see colour section) |
| E `clutter` | no crumbs (table, mat, dish), table scratches and smudges x 0.25, dish smudges / thumb prints removed, dish wear x 0.6; mesh-only bowl enlargement drawn as before then mapped linearly into U(1.2, 1.3) instead of U(1.2, 1.5) | `simv2.py` (spec post-process), `spec_hard.py` | yes |
| F `conf` | low-confidence logit constant -1.3 (P(low) about x 0.27 at small angle and range); weakly supported by 2 easy real scans | `lidar.py` params via `simv2.tune_lidar` | yes |
| G `meta` | `exposureDuration` 1/60 s, `exposureOffset` a slow AR(1) in +-0.2 EV from its own random stream (real: 1/60 s in every frame, offsets drifting within about +-0.2). Nothing in the repo reads either field (grep over py / swift: only the capture app writes them, test fixtures set 0.01), so the change cannot break a consumer | `finalize.py` | yes |

Bowl enlargement rule (E): a mesh-only bowl is `R, H x k` with `k` in [1.2, 1.3] (v1 [1.2, 1.5]); the cap keeps a 5 cm item from sitting in a 20 cm-radius bowl. The dish is still sized after the placement rules, and planned scenes that no longer fit are resampled by the existing machinery (`plan_unplaced`).

## Validation (2026-12-03)

Real reference: the 2 scans in `$P/geom_real/scans/` (207 and 292 frames at 15 fps). v1: the 24 nightgen val / held-out LiDAR scans s920000-11, s930000-11. v2 smoke: 6 scenes s940000-5 rendered with `--recipe v2` at an earlier commit (`c5fc6570`, before the distance floor and the exposure walk below were added). v2 chain: the first 15 accepted v2 scenes of the overnight chain at the final commit `ad51fb16`. Statistics: `eval/simv2_stats.py` (same code for real and simulated scans); n = 2 real scans, so every comparison is indicative only.

| statistic | real (n=2) | v1_nightgen (n=24) | v2_smoke (n=6) | v2_chain (n=15) |
|---|---|---|---|---|
| fx (px) | 1607 [1.61e+03, 1.61e+03] | 1438 [1.37e+03, 1.49e+03] | 1616 [1.57e+03, 1.67e+03] | 1600 [1.55e+03, 1.64e+03] |
| fx / W | 0.8369 [0.836, 0.837] | 0.7487 [0.715, 0.776] | 0.8415 [0.817, 0.868] | 0.8335 [0.809, 0.854] |
| frames | 249.5 [207, 292] | 24 [24, 24] | 24 [24, 24] | 24 [24, 24] |
| elevation median (deg) | 69.62 [62.3, 76.9] | 47.76 [37.9, 60.8] | 67.27 [58.1, 74.1] | 67.59 [54.3, 78.8] |
| elevation p5 | 60.95 [57.2, 64.7] | 41.1 [30.4, 55.6] | 58.3 [49.1, 68.5] | 60.53 [46.1, 73.9] |
| elevation p95 | 77.98 [72.9, 83] | 81.9 [76.8, 86.8] | 79.45 [74.2, 84] | 80.31 [75.5, 85.4] |
| orbit arc (deg) | 298.8 [228, 370] | 430.6 [313, 612] | 363.3 [270, 465] | 336.4 [200, 516] |
| distance median (m) | 0.308 [0.29, 0.326] | 0.2636 [0.215, 0.331] | 0.2638 [0.228, 0.356] | 0.2916 [0.248, 0.338] |
| distance p5 | 0.2829 [0.268, 0.298] | 0.2351 [0.161, 0.312] | 0.2397 [0.202, 0.325] | 0.2599 [0.218, 0.316] |
| distance p95 | 0.3374 [0.318, 0.357] | 0.2906 [0.241, 0.373] | 0.2916 [0.257, 0.391] | 0.3181 [0.276, 0.377] |
| conf 0 share | 0.002108 [0.000571, 0.00365] | 0.009849 [0.00591, 0.0267] | 0.006118 [0.0015, 0.0196] | 0.00197 [0.00147, 0.00552] |
| conf 1 share | 0.007755 [0.00422, 0.0113] | 0.02942 [0.0229, 0.036] | 0.006543 [0.00571, 0.00812] | 0.00641 [0.0058, 0.00756] |
| conf 2 share | 0.9901 [0.985, 0.995] | 0.9607 [0.937, 0.971] | 0.9873 [0.974, 0.993] | 0.9916 [0.988, 0.993] |
| exposureDuration (s) | 0.01667 [0.0167, 0.0167] | 0.01 [0.01, 0.01] | 0.01667 [0.0167, 0.0167] | 0.01667 [0.0167, 0.0167] |
| exposureOffset sd (EV) | 0.07853 [0.0763, 0.0808] | 0 [0, 0] | 0.01676 [0.0136, 0.0206] | 0.05478 [0.0254, 0.102] |
| centre-image chroma p95 | 48.56 [47.6, 49.5] | 52.25 [26.4, 83.4] | 59.27 [50.8, 66.2] | 53.71 [36.8, 67.1] |
| centre-image chroma p99 | 56.3 [55.1, 57.5] | 64.19 [35.9, 88.6] | 65.97 [58.1, 74.7] | 63.31 [47.8, 81.4] |
| food chroma median | n/a | 36.65 [19.2, 65.6] | 48.9 [39.3, 54] | 38.83 [11, 58.9] |
| food chroma p95 | n/a | 63.89 [36.9, 87.6] | 65.24 [58.8, 70.9] | 62.72 [47.3, 84.3] |
| food chroma p99 | n/a | 68.66 [42.2, 90.7] | 71.54 [63.1, 79.3] | 66.79 [51.2, 91.8] |
| food px share chroma > 60 | n/a | 0.151 [0, 0.568] | 0.1889 [0.0304, 0.34] | 0.1637 [0, 0.458] |

Reading the table: fx, elevation (median 47.8 -> 67.6 deg; real 62 and 77), confidence shares (conf 2: 96.1 % -> 99.2 %; real 99.0 %), exposure metadata and, after the distance floor of the final commit, the camera distance (0.264 -> 0.292 m; real 0.29 and 0.33) move to the real scans. Orbit arc 431 -> 336 deg (real 228 and 370; the simulated arc includes the near-overhead pass). exposureOffset sd 0.055 vs 0.079 real (the smoke scenes had 0.017: the walk was too slow, fixed). Frames are 24 in all simulated scans (cost); `--views 48` is available and the pose noise is per unit time. Food chroma is unchanged by the bundle (colour is not in it): p95 63 and p99 67 against v1 64 and 69; there is no real food reference to compare with (the "centre-image" rows include dish and table).

QA gate (the chain's `synth.qa_gate`) on the 6 smoke scenes: 6 pass, 0 fail, 1 scene with warnings (`$S/simv2/qa_v2/summary.md`). In the chain the v2 family went through generation, QA, finalize (3 variants) and manifest like v1 (docs/NIGHTGEN.md); at 01:42 EST the manifest had 19 v2 rows, 17 accepted and 2 rejected (10 %), against 14 rejected of 183 v1 rows (8 %); the first v2 reject was a `B1_item_item_depth` of a crowded bowl, a reject type v1 has too (too few rows to say the rates differ).

### Pose inconsistency (fix C and the pose side of B)

Multi-view consistency with `eval/posefix_consist.py` (condition D: exported poses, noisy depth, 24 views; real = condition R), same 6 scenes s930000-5 re-finalized with the rotation scaling only (`lidar_rot05`, same render, same views) and the 6 smoke v2 scenes (all flags, different views):

| statistic | real | v1 (6 scenes) | v1 + rot x 0.5 (`lidar_rot05`) | v2 smoke, all flags | v2 smoke without rot (`lidar_v2_norot`) |
|---|---|---|---|---|---|
| ICP rotation correction (deg) | 0.224 | 0.498 | 0.337 | 0.0057 | 0.0047 |
| ICP translation correction (mm) | 3.41 | 2.34 | 2.03 | 2.58 | 2.69 |
| table-normal spread RMS (deg) | 0.784 | 1.36 | 0.682 | 1.77 | 2.27 |
| correction along table normal (mm) | 0.546 | 0.86 | 0.79 | 0.98 | 1.14 |
| residual after ICP (mm) | 0.468 | 0.67 | 0.63 | 0.56 | 0.58 |
| first-vs-last gap, t (mm) / r (deg) | 4.91 / 0.85 | 4.42 / 0.78 | 3.73 / 0.51 | 9.34 / 0.009 | 8.11 / 0.008 |

(results in `$S/simv2/consist/agg_*.md`; 6 scenes, per-scene spread is large: table-normal spread 0.5-3.3 deg inside the v2 set.)

* Rotation scaling alone (fix C) moves the rotation statistics toward the real scans on the same views: ICP rotation 0.50 -> 0.34 (real 0.22), table-normal spread 1.36 -> 0.68 (real 0.78). Two statistics moved the wrong way: ICP translation correction (2.34 -> 2.03, real 3.41) and the first-vs-last rotation gap (0.78 -> 0.51, real 0.85). On the v2 views, removing the rotation scaling makes the normal spread worse (2.27 vs 1.77), so `rot` stays in the bundle.
* The v2 orbit (fix B) is closer to the real scans in elevation, but the pose-consistency numbers computed on its views are NOT closer to real: normal spread 1.77 (v1 views 1.36, real 0.78) and ICP rotation about 0.005 (a hypothesis, not tested: the statistic may be unconstrained for near-overhead views of a plate on a plain table; the real scans at 62-77 deg still give 0.22), translation gap 9.3 mm (real 4.9). Part of this is geometry dependence of the statistic and n = 6 vs n = 2; it cannot be separated further tonight. `traj` is kept because its target (elevation / distance / arc) clearly improves, and this is the open item: with the real-like geometry the simulated pose noise is probably still too large (a rotation scale below 0.5, e.g. 0.3, is the first thing to try, with 48 frames at the same time).

### Confidence map (F), weakly supported

Real conf 0 / 1 / 2 = 0.21 / 0.78 / 99.01 % (2 easy scans). v1 on the 24 scenes: 0.98 / 2.94 / 96.07 %. The re-finalize variant `lidar_conf` on s930000-5: 0.66 / 0.90 / 98.45 % (v1 on the same scenes 1.21 / 3.09 / 95.71 %); chain v2 scenes 0.20 / 0.64 / 99.16 %. The shift (-1.3 on the logit constant) was chosen to remove most of the 4x excess, not fitted; conf-0 dropouts (dark, specular, range) are untouched.

### Colour (D): left out of the bundle

`lidar_col` (post-hoc, on s930000-5, same render): food-pixel chroma p95 70.3 -> 59.2, p99 73.2 -> 62.9, share of food pixels with Lab chroma > 60: 23.4 % -> 11.7 %, centre-image chroma p95 59.5 -> 47.0 (real 48.6; but real has no food mask and a different content). Constants: only items whose own median texture chroma exceeds 62 x 0.58 (the rendered / texture chroma ratio measured in `tex_grade`) are scaled, by at most 0.75; chroma above 1.3 x the item's median is compressed to slope 0.35; hue offsets under 60 deg from the item's own median hue are pulled back by 25 %; lightness untouched; items under 300 sampled pixels untouched. These constants are conservative guesses, NOT fitted to real food colours (no real food reference set exists). The 12-item contact sheet `docs/sim_v2/sheet_col_posthoc.jpg` (left = before, right = after, chroma median / p95 printed) was looked at: the correction takes the edge off the worst items (nuggets 75 -> 63, quickbread 53 -> 39 median chroma; the neon yellow-green quickbread and nugget become olive-yellow), but the bright yellow nuggets of s930003-5 still look like saturated yellow plastic (74 -> 71 for one), a few items just become duller and muddier (s930005 nugget, s930002 quickbread), and items that were already plausible (gyoza, tender, avocado) are nearly untouched. It is a smaller change than the problem, and not clearly more natural, so it is not in the bundle. Available as `--recipe colour` / `lidar_col` for anyone who wants it, and as `colour_tex` (render-time, on the texture before the material is built; unit-tested on a synthetic texture only, never rendered).

### Clutter and bowls (E), frame metadata (G)

Crumbs are gone and table scratches / smudges weakened in the v2 frames (`docs/sim_v2/v2_frames.jpg`: s940002 plate and s940003 bowl, three frames each; no white speckle or streaks). The bowl cap is only partly effective: in `v2_frames.jpg` the bowl (R x 1.2-1.3) still dwarfs three small items; a smaller cap or a bowl sized by the items (not by the draw) is the real fix. Frame metadata: exposureDuration 1/60 s and offsets with the real spread (table above); nothing downstream reads them.

## Re-finalize variants for existing scenes (post-hoc path)

`python -m eval.simv2_make --gen GEN --scenes LIST --out VAR --variants lidar_rot05,lidar_conf,lidar_col,lidar_v2post` (`--list-variants`); written under `VAR/<variant>/<scene>`, never over the original. Run on s930000-5 of the overnight set into `$S/simv2/var/` (`--check-identity` output in `$S/simv2/logs/simv2_cpu-3553343[345].out`):

| variant | differs from the original scan in | measured on 6 scenes |
|---|---|---|
| `lidar_v1` | nothing (identity) | every file byte-identical except `meta.json` (which `synth.batch` rewrites after finalize); `eval.simv2_make --check-identity` |
| `lidar_rot05` | `frames.jsonl` poses only | depth, conf, RGB, gt identical; rotation statistics above |
| `lidar_conf` | `conf/*`, and the depth / smooth_depth of low-confidence pixels | conf shares above |
| `lidar_col` | `rgb/*.jpg` only (the LiDAR depth is simulated from the uncorrected image) | colour section |
| `lidar_meta` | `frames.jsonl` exposure fields only | |
| `lidar_v2post` | rot + conf + colour + meta | the union; colour included, so it is NOT the bundle |
| `lidar_v2_norot` | traj drift scaling + conf + meta, no rot | used for attribution only |

The matching TrueDepth scans (`eval/tdsim_make.py`) keep reading the original LiDAR scan's RGB and exported poses; the variants above are LiDAR-format scans.

## The bundle

`--recipe v2` = `fx, traj, rot, clutter, conf, meta`. Dropped: `colour`, `colour_tex` (not clearly more natural). Kept with caveats: `traj` (pose-consistency statistics on its views are not closer to real), `clutter` (bowl cap only partly effective), `conf` (2 scans). Unvalidated parts of the bundle: the 48-frame option was exercised only through the unit test of the per-time drift scaling (no 48-frame scene was rendered), and no model was trained on v1 vs v2 data.

## Backlog (not done tonight, effort estimates)

* RGB-guided LiDAR upsampler emulation (ARKit fuses RGB into the 256x192 depth; today's model blurs edges with a fixed ramp): about 3-5 days (needs paired real RGB / depth edge statistics, then a learned or hand-built guided filter, then a re-fit of the edge model).
* Untidy plating (tilt, lean, stack, overlap, items touching the rim): about 2-3 days in `mesh_place.py` + MPM (the placement rules assume flat, separated footprints; stacking needs a drop-in-sequence physics path and new QA thresholds).
* Deformables and sauces (soft bodies, liquids, sauce films): 1-2 weeks (MPM materials with rendering of translucent / glossy sauce, volume ground truth for non-rigid items).
* Meal co-occurrence priors (which foods appear together, portion sizes): 2-3 days with Nutrition5k dishes (`composition.py` exists for the old generator; the mesh-only planner would need a co-occurrence sampler over the 51 meshes).
* Fitting the sensor model on ARKitScenes (real LiDAR + RGB at scale, replacing the 2-scan audit): 1 week (download, per-scene depth-vs-mesh residual and confidence statistics, re-fit `LidarParams` / `PoseNoiseParams` including the open items above: pose noise level at real-like geometry, confidence logit, edge model).

## Rerun commands

```
# tests (local): flags off bit-identical to the pre-v2 commit, flags change only what they claim
cd pipeline && python -m pytest tests/test_simv2_regression.py -q
# render scenes with the bundle (GPU): scripts/bouchet/simv2_gen.sbatch  (export LIST ROOT RECIPE=v2 PLAN)
# re-finalize variants of existing scenes (CPU): python -m eval.simv2_make --gen GEN --scenes LIST --out VAR --variants lidar_rot05,lidar_conf
# statistics: python -m eval.simv2_stats SCAN... --out stats.json ; python -m eval.simv2_stats --table --groups real=a.json v2=b.json
# pose consistency: python -m eval.posefix_consist run SCAN... --cond D --out DIR --nsub 24 ; ... agg --real DIR_R --synth DIR_D
# contact sheet: python -m eval.simv2_sheet --before ROOT_A --after ROOT_B --scenes LIST --out sheet.png
# scripts/bouchet/simv2_post.sh <stats_v1|stats_var|sheet|consist|qa_v2|stats_v2|consist_v2> via simv2_cpu.sbatch (CMD="bash simv2_post.sh <step>")
```

Not verified: the render-time `colour_tex` path in a real render; 48-frame scenes; any effect on downstream volume estimation; the pose-noise level at the real-like geometry (above); the 2-scan "real" numbers are not distributions. The `test_iphone_v2_lidar_bit_identical` golden in `tests/test_synth_truedepth.py` fails on the cluster env (numpy / scipy versions) at the pre-v2 commit as well; it is unrelated to this work.

