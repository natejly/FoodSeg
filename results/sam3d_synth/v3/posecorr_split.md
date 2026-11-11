# pose_correct OFF vs ON on v3 val+test, stacked vs isolated

Verdict: **stacked items do not clearly improve.** ON-OFF median APE on the 74 stacked items is -3.2 pp (shipped auto) with a paired-bootstrap 95 % CI of [-14.3, +3.5]; the paired per-item change is +0.38 pp, 30 items better and 29 worse by more than 2 pp. Every CI in the tables spans 0. The only consistent signal is the overall median (-2.9 pp shipped, -5.7 pp native), which comes mostly from the isolated items and the signed bias (-14.6 -> -12.0 shipped, -13.4 -> -6.8 native). Pose error itself drops clearly (aligned trans 4.97 -> 1.82 mm, 50/50 scenes better) and sigma_hat drops 6.24 -> 3.44 mm, but that does not carry through to a clear volume gain on stacked items.

Nothing in `pipeline/foodscan` or any `mf3d_*` file was edited; nothing committed; sync.sh not run. New files only: `pipeline/eval/posecorr_split_run.py` (run), `pipeline/eval/posecorr_split_report.py` (tables), `scripts/bouchet/posecorr_split.sbatch`.

## Setup
- Code copy `$PROJ/s3d_repoC` = `s3d_repoB2` + rsync `--delete` of local `pipeline/foodscan/` + `data/density/bulk_density.csv` + our `drift_plane_correct.py`, `drift_feature_correct.py` (for the pose comparison only). md5: `volume.py` 154a8077baac971c0fa3ac69c9c82845, `pose_correct.py` cad5c5e0025605a2a1984daf47dd39b9, `run_meal.py` 69e5d37a37304a748eee04783b6bba2f (local tree). Their cluster copy `pipeline_posecorr` has the same volume.py and pose_correct.py but a different run_meal.py (db940ae4f0a25e15a2b0fcb5985e1ea2), read only. CARVE_SHELL_MM = 0.7, carve gate sigma_hat 0.3-12 mm, plane underside correction are all in the tree used.
- How the flag reaches the eval: `sam3d_synth_prep` / `sam3d_synth_eval` never call `run_meal`; `gt_run` builds its own `Scan` and fuses. `--pose-correct` is run_meal's `pose_correct(scan)` before `fuse`, so the equivalent here (`posecorr_split_run.py`, same path as `eval/posecorr_synth.py`) calls `foodscan.pose_correct.pose_correct` on the scan, rewrites `frames.jsonl` with `P @ FLIP`, then runs the unchanged `gt_run(..., carve=True)` (oracle GT-container support, stock lift on GT masks, all 24 views, min_conf 1). It is applied for both the auto and plane estimates (run_meal itself skips it for `--volume plane`; here plane is read off the same scene).
- Per item the run records both the prep-native fields (`auto1.0_ml`, `env_ml`, no shell, no underside correction: what the B2 eval reports) and the SHIPPED estimates as run_meal computes them: `carve_plan('auto')` + `carve_shell_corrected_ml` (0.7 mm) via `item_volume_result` for auto; `item_volume_result` envelope with underside correction for plane. `eval.sam3d_synth_eval --no-sam` rows are in the roots too.
- Slurm: jobs 32817621 (off), 32817622 (on), 5 shards each, eval 32818036 / 32818037. Roots `$PROJ/data/sam3d_synth_v3_C_off`, `_C_on`. 50 scenes, no failures; 50/50 scenes ran `plane+feature` mode.
- Items: gt > 1 mL, on container, stack fraction from `leakage/leakage.json` `stack_frac_any` (>= 0.10 stacked): 142 items (3 more have no leakage row); stacked 74, isolated 68, leaf 13 (source procedural_leaves or infer_kind leaf), isolated non-leaf 60 (matches their n=60). APE = 100 |est/gt - 1|; bootstrap = 20000 item resamples, ON-OFF difference of medians.
- Cross-check against their own harness (`pipeline_posecorr/out/synth_rows_*.json`, same 142 items): D 30.7 / 98.7 / -15.2, PC 28.1 / 92.7 / -12.7 (median / mean APE, median signed) vs mine OFF 30.7 / 99.3 / -14.6, ON 27.8 / 96.6 / -12.0. Same.
- Cross-check against our eval-side feature-correction study (`drift_features.md`, 142 items, auto@12 gate): D 28.5, FC 23.5 vs mine native auto OFF 29.4, ON 23.6. Same. The 28.4 -> 23.4 quoted there was the 8 mm gate vs plane-corrected PC.
- The shipped shell correction hurts on synth: it removes 0.7 mm x area from an already negatively biased carve (all-items signed -6.8 native vs -12.0 shipped with pose_correct ON; OFF -13.4 vs -14.6). That is independent of pose_correct but is why shipped ON looks weaker than native ON.

## Tables (OFF = pose_correct off, ON = on)
items: 142 (gt > 1 mL, on container, stack fraction known; 3 more lack a leakage row); stacked 74, isolated 68, leaf 13, isolated non-leaf 60

### shipped auto k=1

| subset | n | OFF med / mean APE, med signed | ON med / mean APE, med signed | ON-OFF median APE [95 % CI] | paired per-item |APE| change med, better/worse >2 pp |
|---|---|---|---|---|---|
| all | 142 | 30.7 / 99.3, -14.6 | 27.8 / 96.6, -12.0 | -2.9 [-9.3, +2.2] | -1.35, 68/49 |
| stacked (>=10 %) | 74 | 37.2 / 64.7, -35.3 | 34.0 / 56.9, -30.2 | -3.2 [-14.3, +3.5] | +0.38, 30/29 |
| isolated (<10 %) | 68 | 23.0 / 136.9, -5.2 | 21.1 / 139.8, -3.1 | -1.9 [-9.9, +4.9] | -2.84, 38/20 |
| isolated non-leaf | 60 | 16.9 / 45.5, -7.1 | 18.5 / 41.9, -3.7 | +1.6 [-8.3, +5.3] | -2.84, 34/16 |

### shipped plane

| subset | n | OFF med / mean APE, med signed | ON med / mean APE, med signed | ON-OFF median APE [95 % CI] | paired per-item |APE| change med, better/worse >2 pp |
|---|---|---|---|---|---|
| all | 142 | 40.2 / 101.8, -21.7 | 33.8 / 106.0, -16.0 | -6.4 [-12.6, +2.5] | +0.03, 55/43 |
| stacked (>=10 %) | 74 | 51.5 / 72.8, -44.9 | 42.6 / 67.4, -37.1 | -8.8 [-19.3, +1.3] | +0.03, 30/22 |
| isolated (<10 %) | 68 | 20.6 / 133.4, -6.1 | 20.9 / 148.0, -1.1 | +0.3 [-5.2, +8.7] | +0.00, 25/21 |
| isolated non-leaf | 60 | 18.6 / 55.3, -8.7 | 16.8 / 52.8, -5.6 | -1.8 [-5.2, +5.0] | -0.69, 24/14 |

### native auto k=1 (no shell)

| subset | n | OFF med / mean APE, med signed | ON med / mean APE, med signed | ON-OFF median APE [95 % CI] | paired per-item |APE| change med, better/worse >2 pp |
|---|---|---|---|---|---|
| all | 142 | 29.4 / 100.1, -13.4 | 23.6 / 100.0, -6.8 | -5.7 [-11.1, +0.2] | -1.85, 70/41 |
| stacked (>=10 %) | 74 | 35.9 / 65.3, -30.6 | 31.4 / 57.2, -22.5 | -4.5 [-16.3, +3.9] | -1.21, 35/20 |
| isolated (<10 %) | 68 | 23.1 / 138.0, -1.5 | 17.2 / 146.5, +1.7 | -5.9 [-12.0, +3.1] | -2.17, 35/21 |
| isolated non-leaf | 60 | 16.6 / 46.8, -5.7 | 13.2 / 44.6, +0.7 | -3.4 [-11.2, +2.7] | -2.24, 32/16 |

### native plane envelope

| subset | n | OFF med / mean APE, med signed | ON med / mean APE, med signed | ON-OFF median APE [95 % CI] | paired per-item |APE| change med, better/worse >2 pp |
|---|---|---|---|---|---|
| all | 142 | 37.2 / 117.9, -5.6 | 30.6 / 125.0, -1.4 | -6.6 [-14.2, +1.1] | +0.21, 50/54 |
| stacked (>=10 %) | 74 | 40.9 / 70.9, -30.3 | 32.0 / 66.7, -22.7 | -8.8 [-22.6, -0.2] | +0.02, 26/27 |
| isolated (<10 %) | 68 | 23.7 / 169.1, +13.1 | 22.1 / 188.4, +15.8 | -1.6 [-11.4, +16.0] | +0.40, 24/27 |
| isolated non-leaf | 60 | 15.6 / 69.8, +7.5 | 17.0 / 70.8, +10.5 | +1.4 [-8.1, +6.6] | -0.17, 23/20 |

carve gate passed (12 mm): OFF 99 % of items, ON 100 %; sigma_hat median per scene OFF 6.24 mm, ON 3.44 mm

### Pose error vs GT per scene (mean over frames; median over scenes)

| cond | aligned trans mm | aligned rot deg | raw trans mm | raw rot deg |
|---|---|---|---|---|
| D exported (n=50) | 4.97 | 1.36 | 9.88 | 0.58 |
| their foodscan.pose_correct (n=50) | 1.82 | 0.38 | 9.55 | 0.59 |
| our eval-side plane + SIFT (drift_feature_correct) (n=50) | 1.72 | 0.37 | 9.75 | 0.61 |

theirs - ours per scene (n=50): aligned trans median -0.00 mm (|diff| median 0.03, max 0.92), rot median -0.000 deg (|diff| median 0.004, max 0.365); corr of per-scene aligned trans 0.989; their correction lowers aligned trans vs D in 50/50 scenes; modes {'plane+feature': 50}

## Does their pose_correct match our eval-side implementation?
Yes. `foodscan/pose_correct.py` is a port of `drift_plane_correct.correct_poses` + `drift_feature_correct.feature_correct` (offsets 1,2,3,4,6,12). On the same 50 scenes and the same exported poses, aligned translation 1.82 mm (theirs) vs 1.72 mm (ours), rotation 0.38 vs 0.37 deg; per-scene difference median 0.03 mm / 0.004 deg, worst scene 0.92 mm / 0.37 deg; per-scene correlation 0.989. The residual differences are consistent with the plane RANSAC nondeterminism noted in `drift_features.md`. Raw (frame-0 anchored) error does not move (9.9 -> 9.6 mm), as before.

## 2×2 shell × pose_correct (v3+v4)

STATUS: PARTIAL (v3 only). The cluster session expired (`Permission denied (keyboard-interactive)`, needs an interactive Duo login), so the v4 pass-1 outputs (`data/sam3d_synth_v4_C2_{off,on}`, 34 scenes done; `data/sam3d_synth_v4_A` with 36 prepared scenes and SAM 3D GPU job 32820823 running or finished) could not be pulled, and v4 pass 2 (render job 32797539 task 104 was still running) has not been run. v4 and pooled sections are absent. SAM 3D rows (S): the v3 `ext_ml` are from `rows_A` (repoA = git HEAD, whose `common.py` predates `fill_voxels`, so they may be hollow-fill values) and are PENDING the corrected values from the fill_voxels re-score; do not quote the S rows as final. v4 SAM 3D must be re-evaluated with the working-tree `improve/common.py` (fill_voxels).

Cells: A shell 0.7 / pose off = current shipped default; B shell 0 / pose off; C shell 0.7 / pose on; D shell 0 / pose on; P0 / P1 = `--volume plane` with underside-v1 as shipped (item_volume_result, repoC volume.py), pose off / on. v3 re-run in `data/sam3d_synth_v3_C2_{off,on}` (jobs 32818425/6; pose-on numbers differ slightly from the first run: plane RANSAC nondeterminism). Soft = source procedural_piece / procedural_topping (= soft_items.json on v3). v3 stacked fraction from leakage.json; `posecorr_split_run.stack_fracs` agrees on 98.6 % of items. Code: `pipeline/eval/posecorr_2x2_report.py`, `posecorr_split_run.py`.

items v3 142, v4 0; scenes v3 50, v4 0; stacked 74, soft 80, leaf 13; items with a SAM 3D ext value: v3 137, v4 0. stack_fracs vs leakage.json on v3: class agrees on 98.6 % of 142 items.

#### v3: shell x pose_correct, plane

| subset | n (scenes) | estimator | median APE | mean APE | median signed |
|---|---|---|---|---|---|
| all | 142 (50) | A shell 0.7 / pose off (shipped auto) | 30.7 | 98.5 | -14.7 |
| all | 142 (50) | B shell 0 / pose off | 30.3 | 99.5 | -14.0 |
| all | 142 (50) | C shell 0.7 / pose on | 27.2 | 93.8 | -11.6 |
| all | 142 (50) | D shell 0 / pose on | 22.8 | 97.3 | -7.4 |
| all | 142 (50) | P0 plane + underside-v1 / pose off (shipped plane) | 40.4 | 101.6 | -21.1 |
| all | 142 (50) | P1 plane + underside-v1 / pose on | 34.5 | 104.8 | -16.0 |
| stacked | 74 (34) | A shell 0.7 / pose off (shipped auto) | 38.1 | 64.3 | -35.5 |
| stacked | 74 (34) | B shell 0 / pose off | 37.9 | 65.0 | -31.7 |
| stacked | 74 (34) | C shell 0.7 / pose on | 34.8 | 56.8 | -30.5 |
| stacked | 74 (34) | D shell 0 / pose on | 31.7 | 57.1 | -22.7 |
| stacked | 74 (34) | P0 plane + underside-v1 / pose off (shipped plane) | 51.6 | 72.6 | -44.9 |
| stacked | 74 (34) | P1 plane + underside-v1 / pose on | 43.4 | 68.2 | -36.4 |
| isolated | 68 (46) | A shell 0.7 / pose off (shipped auto) | 23.0 | 135.7 | -5.1 |
| isolated | 68 (46) | B shell 0 / pose off | 23.1 | 137.0 | -2.6 |
| isolated | 68 (46) | C shell 0.7 / pose on | 19.2 | 134.0 | -2.8 |
| isolated | 68 (46) | D shell 0 / pose on | 16.4 | 141.0 | +2.0 |
| isolated | 68 (46) | P0 plane + underside-v1 / pose off (shipped plane) | 19.5 | 133.2 | -6.1 |
| isolated | 68 (46) | P1 plane + underside-v1 / pose on | 20.8 | 144.6 | -0.2 |
| isolated non-leaf | 60 (43) | A shell 0.7 / pose off (shipped auto) | 17.0 | 45.4 | -7.0 |
| isolated non-leaf | 60 (43) | B shell 0 / pose off | 16.5 | 46.9 | -6.2 |
| isolated non-leaf | 60 (43) | C shell 0.7 / pose on | 16.1 | 40.7 | -4.0 |
| isolated non-leaf | 60 (43) | D shell 0 / pose on | 13.6 | 43.7 | +1.0 |
| isolated non-leaf | 60 (43) | P0 plane + underside-v1 / pose off (shipped plane) | 18.1 | 55.2 | -8.8 |
| isolated non-leaf | 60 (43) | P1 plane + underside-v1 / pose on | 16.6 | 52.6 | -5.9 |
| soft | 80 (43) | A shell 0.7 / pose off (shipped auto) | 30.2 | 50.6 | -20.7 |
| soft | 80 (43) | B shell 0 / pose off | 28.0 | 51.4 | -19.2 |
| soft | 80 (43) | C shell 0.7 / pose on | 24.2 | 46.2 | -12.0 |
| soft | 80 (43) | D shell 0 / pose on | 21.3 | 48.3 | -7.8 |
| soft | 80 (43) | P0 plane + underside-v1 / pose off (shipped plane) | 38.0 | 60.6 | -24.9 |
| soft | 80 (43) | P1 plane + underside-v1 / pose on | 31.6 | 55.5 | -19.3 |
| rigid | 62 (24) | A shell 0.7 / pose off (shipped auto) | 35.9 | 160.4 | -6.7 |
| rigid | 62 (24) | B shell 0 / pose off | 35.9 | 161.5 | -6.7 |
| rigid | 62 (24) | C shell 0.7 / pose on | 30.3 | 155.2 | -11.6 |
| rigid | 62 (24) | D shell 0 / pose on | 23.2 | 160.4 | -5.7 |
| rigid | 62 (24) | P0 plane + underside-v1 / pose off (shipped plane) | 42.7 | 154.6 | -16.4 |
| rigid | 62 (24) | P1 plane + underside-v1 / pose on | 36.4 | 168.4 | -11.4 |

Median-APE difference first minus second, scene-clustered bootstrap 95 % CI:

| subset | contrast | diff pp [CI] |
|---|---|---|
| all | B vs A | -0.4 [-4.8, +0.2] |
| all | C vs A | -3.5 [-12.1, +1.9] |
| all | D vs A | -7.9 [-14.7, -1.7] |
| all | D vs C | -4.3 [-7.2, +0.0] |
| all | P0 vs A | +9.7 [-0.8, +18.9] |
| all | P1 vs P0 | -5.9 [-15.1, +3.8] |
| stacked | B vs A | -0.2 [-5.1, +0.0] |
| stacked | C vs A | -3.3 [-14.1, +5.0] |
| stacked | D vs A | -6.4 [-18.0, +4.6] |
| stacked | D vs C | -3.1 [-9.6, +1.4] |
| stacked | P0 vs A | +13.5 [+4.7, +20.8] |
| stacked | P1 vs P0 | -8.2 [-20.8, +2.3] |
| isolated | B vs A | +0.1 [-4.9, +4.0] |
| isolated | C vs A | -3.8 [-11.3, +3.9] |
| isolated | D vs A | -6.6 [-14.5, +3.2] |
| isolated | D vs C | -2.8 [-6.5, +2.5] |
| isolated | P0 vs A | -3.5 [-11.8, +8.5] |
| isolated | P1 vs P0 | +1.3 [-5.8, +6.2] |
| isolated non-leaf | B vs A | -0.4 [-2.9, +4.2] |
| isolated non-leaf | C vs A | -0.9 [-9.7, +3.2] |
| isolated non-leaf | D vs A | -3.3 [-13.3, +2.9] |
| isolated non-leaf | D vs C | -2.5 [-6.8, +3.8] |
| isolated non-leaf | P0 vs A | +1.2 [-9.9, +6.7] |
| isolated non-leaf | P1 vs P0 | -1.5 [-5.1, +4.6] |
| soft | B vs A | -2.2 [-5.1, +0.0] |
| soft | C vs A | -5.9 [-15.1, +1.7] |
| soft | D vs A | -8.9 [-16.6, +0.6] |
| soft | D vs C | -2.9 [-6.1, +3.0] |
| soft | P0 vs A | +7.9 [-2.0, +17.8] |
| soft | P1 vs P0 | -6.4 [-16.4, +0.9] |
| rigid | B vs A | +0.0 [-3.9, +1.5] |
| rigid | C vs A | -5.6 [-11.1, +6.6] |
| rigid | D vs A | -12.7 [-14.9, +4.4] |
| rigid | D vs C | -7.1 [-9.7, +0.0] |
| rigid | P0 vs A | +6.8 [-8.7, +27.9] |
| rigid | P1 vs P0 | -6.4 [-16.9, +10.5] |

#### v3: SAM 3D ext vs shipped auto / plane, only the 137 items with SAM 3D output

| subset | n (scenes) | estimator | median APE | mean APE | median signed |
|---|---|---|---|---|---|
| all | 137 (49) | A shell 0.7 / pose off (shipped auto) | 29.7 | 89.4 | -14.1 |
| all | 137 (49) | P0 plane + underside-v1 / pose off (shipped plane) | 36.6 | 92.8 | -20.6 |
| all | 137 (49) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 49.5 | 59.4 | -37.1 |
| stacked | 72 (33) | A shell 0.7 / pose off (shipped auto) | 36.6 | 63.9 | -33.8 |
| stacked | 72 (33) | P0 plane + underside-v1 / pose off (shipped plane) | 51.2 | 72.3 | -44.1 |
| stacked | 72 (33) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 54.0 | 55.3 | -42.9 |
| isolated | 65 (44) | A shell 0.7 / pose off (shipped auto) | 19.0 | 117.6 | -4.7 |
| isolated | 65 (44) | P0 plane + underside-v1 / pose off (shipped plane) | 19.2 | 115.6 | -6.4 |
| isolated | 65 (44) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 43.3 | 64.0 | -17.0 |
| isolated non-leaf | 59 (43) | A shell 0.7 / pose off (shipped auto) | 16.7 | 44.7 | -6.4 |
| isolated non-leaf | 59 (43) | P0 plane + underside-v1 / pose off (shipped plane) | 17.9 | 54.4 | -8.7 |
| isolated non-leaf | 59 (43) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 40.3 | 49.8 | -28.1 |
| soft | 78 (42) | A shell 0.7 / pose off (shipped auto) | 29.2 | 49.9 | -19.2 |
| soft | 78 (42) | P0 plane + underside-v1 / pose off (shipped plane) | 36.3 | 59.9 | -22.9 |
| soft | 78 (42) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 46.2 | 55.0 | -40.3 |
| rigid | 59 (22) | A shell 0.7 / pose off (shipped auto) | 31.0 | 141.7 | -6.4 |
| rigid | 59 (22) | P0 plane + underside-v1 / pose off (shipped plane) | 37.7 | 136.3 | -17.4 |
| rigid | 59 (22) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 53.3 | 65.2 | -14.6 |

Median-APE difference first minus second, scene-clustered bootstrap 95 % CI:

| subset | contrast | diff pp [CI] |
|---|---|---|
| all | S vs A | +19.8 [+9.4, +29.7] |
| all | P0 vs A | +6.9 [-1.3, +19.6] |
| all | S vs P0 | +12.9 [-0.9, +24.3] |
| stacked | S vs A | +17.4 [+2.3, +29.8] |
| stacked | P0 vs A | +14.7 [+4.8, +21.1] |
| stacked | S vs P0 | +2.8 [-9.8, +17.7] |
| isolated | S vs A | +24.3 [+10.3, +35.5] |
| isolated | P0 vs A | +0.3 [-11.4, +7.7] |
| isolated | S vs P0 | +24.1 [+15.0, +35.7] |
| isolated non-leaf | S vs A | +23.6 [+9.0, +33.0] |
| isolated non-leaf | P0 vs A | +1.2 [-9.1, +6.9] |
| isolated non-leaf | S vs P0 | +22.4 [+12.2, +31.7] |
| soft | S vs A | +17.0 [+6.3, +29.4] |
| soft | P0 vs A | +7.1 [-2.3, +17.4] |
| soft | S vs P0 | +9.9 [-3.6, +24.9] |
| rigid | S vs A | +22.3 [+6.9, +45.3] |
| rigid | P0 vs A | +6.7 [-9.5, +29.1] |
| rigid | S vs P0 | +15.6 [-7.8, +42.6] |

#### pooled v3+v4: shell x pose_correct, plane

| subset | n (scenes) | estimator | median APE | mean APE | median signed |
|---|---|---|---|---|---|
| all | 142 (50) | A shell 0.7 / pose off (shipped auto) | 30.7 | 98.5 | -14.7 |
| all | 142 (50) | B shell 0 / pose off | 30.3 | 99.5 | -14.0 |
| all | 142 (50) | C shell 0.7 / pose on | 27.2 | 93.8 | -11.6 |
| all | 142 (50) | D shell 0 / pose on | 22.8 | 97.3 | -7.4 |
| all | 142 (50) | P0 plane + underside-v1 / pose off (shipped plane) | 40.4 | 101.6 | -21.1 |
| all | 142 (50) | P1 plane + underside-v1 / pose on | 34.5 | 104.8 | -16.0 |
| stacked | 74 (34) | A shell 0.7 / pose off (shipped auto) | 38.1 | 64.3 | -35.5 |
| stacked | 74 (34) | B shell 0 / pose off | 37.9 | 65.0 | -31.7 |
| stacked | 74 (34) | C shell 0.7 / pose on | 34.8 | 56.8 | -30.5 |
| stacked | 74 (34) | D shell 0 / pose on | 31.7 | 57.1 | -22.7 |
| stacked | 74 (34) | P0 plane + underside-v1 / pose off (shipped plane) | 51.6 | 72.6 | -44.9 |
| stacked | 74 (34) | P1 plane + underside-v1 / pose on | 43.4 | 68.2 | -36.4 |
| isolated | 68 (46) | A shell 0.7 / pose off (shipped auto) | 23.0 | 135.7 | -5.1 |
| isolated | 68 (46) | B shell 0 / pose off | 23.1 | 137.0 | -2.6 |
| isolated | 68 (46) | C shell 0.7 / pose on | 19.2 | 134.0 | -2.8 |
| isolated | 68 (46) | D shell 0 / pose on | 16.4 | 141.0 | +2.0 |
| isolated | 68 (46) | P0 plane + underside-v1 / pose off (shipped plane) | 19.5 | 133.2 | -6.1 |
| isolated | 68 (46) | P1 plane + underside-v1 / pose on | 20.8 | 144.6 | -0.2 |
| isolated non-leaf | 60 (43) | A shell 0.7 / pose off (shipped auto) | 17.0 | 45.4 | -7.0 |
| isolated non-leaf | 60 (43) | B shell 0 / pose off | 16.5 | 46.9 | -6.2 |
| isolated non-leaf | 60 (43) | C shell 0.7 / pose on | 16.1 | 40.7 | -4.0 |
| isolated non-leaf | 60 (43) | D shell 0 / pose on | 13.6 | 43.7 | +1.0 |
| isolated non-leaf | 60 (43) | P0 plane + underside-v1 / pose off (shipped plane) | 18.1 | 55.2 | -8.8 |
| isolated non-leaf | 60 (43) | P1 plane + underside-v1 / pose on | 16.6 | 52.6 | -5.9 |
| soft | 80 (43) | A shell 0.7 / pose off (shipped auto) | 30.2 | 50.6 | -20.7 |
| soft | 80 (43) | B shell 0 / pose off | 28.0 | 51.4 | -19.2 |
| soft | 80 (43) | C shell 0.7 / pose on | 24.2 | 46.2 | -12.0 |
| soft | 80 (43) | D shell 0 / pose on | 21.3 | 48.3 | -7.8 |
| soft | 80 (43) | P0 plane + underside-v1 / pose off (shipped plane) | 38.0 | 60.6 | -24.9 |
| soft | 80 (43) | P1 plane + underside-v1 / pose on | 31.6 | 55.5 | -19.3 |
| rigid | 62 (24) | A shell 0.7 / pose off (shipped auto) | 35.9 | 160.4 | -6.7 |
| rigid | 62 (24) | B shell 0 / pose off | 35.9 | 161.5 | -6.7 |
| rigid | 62 (24) | C shell 0.7 / pose on | 30.3 | 155.2 | -11.6 |
| rigid | 62 (24) | D shell 0 / pose on | 23.2 | 160.4 | -5.7 |
| rigid | 62 (24) | P0 plane + underside-v1 / pose off (shipped plane) | 42.7 | 154.6 | -16.4 |
| rigid | 62 (24) | P1 plane + underside-v1 / pose on | 36.4 | 168.4 | -11.4 |

Median-APE difference first minus second, scene-clustered bootstrap 95 % CI:

| subset | contrast | diff pp [CI] |
|---|---|---|
| all | B vs A | -0.4 [-4.9, +0.2] |
| all | C vs A | -3.5 [-11.4, +1.7] |
| all | D vs A | -7.9 [-14.5, -2.1] |
| all | D vs C | -4.3 [-7.5, +0.0] |
| all | P0 vs A | +9.7 [-1.0, +18.9] |
| all | P1 vs P0 | -5.9 [-14.8, +3.9] |
| stacked | B vs A | -0.2 [-5.0, +0.0] |
| stacked | C vs A | -3.3 [-14.1, +5.6] |
| stacked | D vs A | -6.4 [-18.0, +4.6] |
| stacked | D vs C | -3.1 [-9.4, +1.3] |
| stacked | P0 vs A | +13.5 [+4.8, +21.1] |
| stacked | P1 vs P0 | -8.2 [-20.7, +2.8] |
| isolated | B vs A | +0.1 [-4.9, +4.0] |
| isolated | C vs A | -3.8 [-11.3, +3.7] |
| isolated | D vs A | -6.6 [-14.6, +3.2] |
| isolated | D vs C | -2.8 [-6.5, +2.3] |
| isolated | P0 vs A | -3.5 [-11.8, +8.2] |
| isolated | P1 vs P0 | +1.3 [-5.6, +6.3] |
| isolated non-leaf | B vs A | -0.4 [-2.9, +4.4] |
| isolated non-leaf | C vs A | -0.9 [-9.2, +3.1] |
| isolated non-leaf | D vs A | -3.3 [-12.8, +2.7] |
| isolated non-leaf | D vs C | -2.5 [-6.6, +3.6] |
| isolated non-leaf | P0 vs A | +1.2 [-9.8, +6.9] |
| isolated non-leaf | P1 vs P0 | -1.5 [-5.1, +4.5] |
| soft | B vs A | -2.2 [-4.9, +0.0] |
| soft | C vs A | -5.9 [-15.2, +1.9] |
| soft | D vs A | -8.9 [-16.7, +0.9] |
| soft | D vs C | -2.9 [-6.5, +3.1] |
| soft | P0 vs A | +7.9 [-2.0, +18.0] |
| soft | P1 vs P0 | -6.4 [-16.1, +1.0] |
| rigid | B vs A | +0.0 [-4.1, +1.6] |
| rigid | C vs A | -5.6 [-11.8, +6.8] |
| rigid | D vs A | -12.7 [-15.2, +4.4] |
| rigid | D vs C | -7.1 [-10.0, +0.0] |
| rigid | P0 vs A | +6.8 [-8.7, +27.9] |
| rigid | P1 vs P0 | -6.4 [-17.9, +10.6] |

#### pooled v3+v4: SAM 3D ext vs shipped auto / plane, only the 137 items with SAM 3D output

| subset | n (scenes) | estimator | median APE | mean APE | median signed |
|---|---|---|---|---|---|
| all | 137 (49) | A shell 0.7 / pose off (shipped auto) | 29.7 | 89.4 | -14.1 |
| all | 137 (49) | P0 plane + underside-v1 / pose off (shipped plane) | 36.6 | 92.8 | -20.6 |
| all | 137 (49) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 49.5 | 59.4 | -37.1 |
| stacked | 72 (33) | A shell 0.7 / pose off (shipped auto) | 36.6 | 63.9 | -33.8 |
| stacked | 72 (33) | P0 plane + underside-v1 / pose off (shipped plane) | 51.2 | 72.3 | -44.1 |
| stacked | 72 (33) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 54.0 | 55.3 | -42.9 |
| isolated | 65 (44) | A shell 0.7 / pose off (shipped auto) | 19.0 | 117.6 | -4.7 |
| isolated | 65 (44) | P0 plane + underside-v1 / pose off (shipped plane) | 19.2 | 115.6 | -6.4 |
| isolated | 65 (44) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 43.3 | 64.0 | -17.0 |
| isolated non-leaf | 59 (43) | A shell 0.7 / pose off (shipped auto) | 16.7 | 44.7 | -6.4 |
| isolated non-leaf | 59 (43) | P0 plane + underside-v1 / pose off (shipped plane) | 17.9 | 54.4 | -8.7 |
| isolated non-leaf | 59 (43) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 40.3 | 49.8 | -28.1 |
| soft | 78 (42) | A shell 0.7 / pose off (shipped auto) | 29.2 | 49.9 | -19.2 |
| soft | 78 (42) | P0 plane + underside-v1 / pose off (shipped plane) | 36.3 | 59.9 | -22.9 |
| soft | 78 (42) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 46.2 | 55.0 | -40.3 |
| rigid | 59 (22) | A shell 0.7 / pose off (shipped auto) | 31.0 | 141.7 | -6.4 |
| rigid | 59 (22) | P0 plane + underside-v1 / pose off (shipped plane) | 37.7 | 136.3 | -17.4 |
| rigid | 59 (22) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 53.3 | 65.2 | -14.6 |

Median-APE difference first minus second, scene-clustered bootstrap 95 % CI:

| subset | contrast | diff pp [CI] |
|---|---|---|
| all | S vs A | +19.8 [+9.7, +29.9] |
| all | P0 vs A | +6.9 [-1.3, +18.9] |
| all | S vs P0 | +12.9 [-1.2, +24.5] |
| stacked | S vs A | +17.4 [+1.8, +29.4] |
| stacked | P0 vs A | +14.7 [+4.6, +21.2] |
| stacked | S vs P0 | +2.8 [-10.6, +17.7] |
| isolated | S vs A | +24.3 [+9.9, +35.4] |
| isolated | P0 vs A | +0.3 [-11.4, +7.7] |
| isolated | S vs P0 | +24.1 [+14.0, +35.4] |
| isolated non-leaf | S vs A | +23.6 [+9.1, +33.4] |
| isolated non-leaf | P0 vs A | +1.2 [-9.3, +6.8] |
| isolated non-leaf | S vs P0 | +22.4 [+12.8, +32.8] |
| soft | S vs A | +17.0 [+6.2, +29.3] |
| soft | P0 vs A | +7.1 [-1.8, +17.3] |
| soft | S vs P0 | +9.9 [-4.5, +24.5] |
| rigid | S vs A | +22.3 [+6.2, +44.1] |
| rigid | P0 vs A | +6.7 [-9.5, +29.9] |
| rigid | S vs P0 | +15.6 [-8.4, +42.6] |


#### Per-scene sigma_hat, margin, pose error, SIFT matches, fallback (v3 only; v4 blocked, see status)

Effective margin = max(1 mm, 1.0 x sigma_hat), so it equals sigma_hat whenever sigma_hat > 1 mm. OFF/ON columns are the same scene without/with pose_correct. No scene fell back to plane-only; ON signed bias below is shell 0 (shell effect removed).

| scene | sigma OFF/ON mm | margin OFF/ON mm | aligned trans OFF/ON mm | aligned rot OFF/ON deg | SIFT matches | mode |
|---|---|---|---|---|---|---|
| s000240 | 10.72 / 5.14 | 10.72 / 5.14 | 10.92 / 4.04 | 3.01 / 0.74 | 10334 | plane+feature |
| s000241 | 12.89 / 2.30 | 12.89 / 2.30 | 6.09 / 1.52 | 2.86 / 0.67 | 10871 | plane+feature |
| s000242 | 5.63 / 2.83 | 5.63 / 2.83 | 6.80 / 1.12 | 0.65 / 0.35 | 27755 | plane+feature |
| s000243 | 7.11 / 3.94 | 7.11 / 3.94 | 7.97 / 6.69 | 2.94 / 1.50 | 1426 | plane+feature |
| s000244 | 4.11 / 2.57 | 4.11 / 2.57 | 4.03 / 1.93 | 0.69 / 0.36 | 2254 | plane+feature |
| s000245 | 3.35 / 2.27 | 3.35 / 2.27 | 4.27 / 1.86 | 0.70 / 0.51 | 1103 | plane+feature |
| s000246 | 3.23 / 2.87 | 3.23 / 2.87 | 2.34 / 1.35 | 0.42 / 0.33 | 1692 | plane+feature |
| s000247 | 6.76 / 4.28 | 6.76 / 4.28 | 3.16 / 2.66 | 0.63 / 0.28 | 22699 | plane+feature |
| s000248 | 8.02 / 2.81 | 8.02 / 2.81 | 18.32 / 3.46 | 0.71 / 0.38 | 6939 | plane+feature |
| s000249 | 3.29 / 2.15 | 3.29 / 2.15 | 8.91 / 1.10 | 2.05 / 0.25 | 24047 | plane+feature |
| s000250 | 8.16 / 4.24 | 8.16 / 4.24 | 4.77 / 2.34 | 1.19 / 0.43 | 1825 | plane+feature |
| s000251 | 11.07 / 3.93 | 11.07 / 3.93 | 6.50 / 2.74 | 2.09 / 0.51 | 2254 | plane+feature |
| s000252 | 4.59 / 2.89 | 4.59 / 2.89 | 2.17 / 0.80 | 1.43 / 0.27 | 27708 | plane+feature |
| s000253 | 5.79 / 3.04 | 5.79 / 3.04 | 9.87 / 0.50 | 1.74 / 0.15 | 24684 | plane+feature |
| s000254 | 5.65 / 3.82 | 5.65 / 3.82 | 2.24 / 1.58 | 0.97 / 0.28 | 29151 | plane+feature |
| s000255 | 6.04 / 3.53 | 6.04 / 3.53 | 3.85 / 1.05 | 0.60 / 0.11 | 13465 | plane+feature |
| s000256 | 4.46 / 1.85 | 4.46 / 1.85 | 5.71 / 0.33 | 2.31 / 0.17 | 20575 | plane+feature |
| s000257 | 8.24 / 3.35 | 8.24 / 3.35 | 9.81 / 9.60 | 1.60 / 0.93 | 2172 | plane+feature |
| s000258 | 6.34 / 2.05 | 6.34 / 2.05 | 4.22 / 0.52 | 1.63 / 0.30 | 19763 | plane+feature |
| s000259 | 4.72 / 3.55 | 4.72 / 3.55 | 2.12 / 2.07 | 0.54 / 0.42 | 5362 | plane+feature |
| s000260 | 4.90 / 3.62 | 4.90 / 3.62 | 5.64 / 4.84 | 1.34 / 0.99 | 3036 | plane+feature |
| s000261 | 3.79 / 2.83 | 3.79 / 2.83 | 2.73 / 0.53 | 0.68 / 0.27 | 17097 | plane+feature |
| s000262 | 7.19 / 3.30 | 7.19 / 3.30 | 2.86 / 1.25 | 1.66 / 0.33 | 5135 | plane+feature |
| s000263 | 6.55 / 4.67 | 6.55 / 4.67 | 6.62 / 5.62 | 1.23 / 1.03 | 2274 | plane+feature |
| s000264 | 9.40 / 6.19 | 9.40 / 6.19 | 8.86 / 5.53 | 1.87 / 0.79 | 6220 | plane+feature |
| s000265 | 6.82 / 3.07 | 6.82 / 3.07 | 5.66 / 1.96 | 2.11 / 0.37 | 5277 | plane+feature |
| s000266 | 3.33 / 2.87 | 3.33 / 2.87 | 2.07 / 0.93 | 0.88 / 0.27 | 1630 | plane+feature |
| s000267 | 8.76 / 5.68 | 8.76 / 5.68 | 5.33 / 2.57 | 2.51 / 0.84 | 2743 | plane+feature |
| s000268 | 10.51 / 8.35 | 10.51 / 8.35 | 6.84 / 2.77 | 2.68 / 0.53 | 7921 | plane+feature |
| s000269 | 7.90 / 5.07 | 7.90 / 5.07 | 6.58 / 4.69 | 1.03 / 0.79 | 745 | plane+feature |
| s000270 | 7.33 / 3.52 | 7.33 / 3.52 | 8.04 / 3.97 | 1.18 / 0.48 | 10599 | plane+feature |
| s000271 | 11.61 / 6.06 | 11.61 / 6.06 | 7.63 / 1.56 | 4.34 / 0.53 | 4834 | plane+feature |
| s000272 | 4.81 / 2.77 | 4.81 / 2.77 | 3.34 / 0.83 | 0.52 / 0.20 | 9516 | plane+feature |
| s000273 | 6.12 / 2.42 | 6.12 / 2.42 | 7.31 / 1.00 | 1.73 / 0.35 | 8539 | plane+feature |
| s000274 | 4.73 / 1.92 | 4.73 / 1.92 | 4.64 / 2.39 | 2.76 / 1.01 | 4521 | plane+feature |
| s000275 | 6.00 / 2.59 | 6.00 / 2.59 | 4.18 / 1.71 | 2.35 / 0.28 | 14294 | plane+feature |
| s000276 | 5.18 / 4.30 | 5.18 / 4.30 | 3.63 / 1.30 | 0.59 / 0.40 | 5389 | plane+feature |
| s000277 | 5.69 / 2.69 | 5.69 / 2.69 | 3.63 / 0.90 | 1.87 / 0.41 | 10620 | plane+feature |
| s000278 | 2.36 / 1.40 | 2.36 / 1.40 | 2.88 / 0.80 | 0.37 / 0.14 | 7354 | plane+feature |
| s000279 | 4.93 / 2.14 | 4.93 / 2.14 | 3.75 / 0.62 | 0.83 / 0.25 | 4864 | plane+feature |
| s000280 | 10.85 / 6.39 | 10.85 / 6.39 | 7.24 / 5.12 | 2.85 / 1.43 | 12818 | plane+feature |
| s000281 | 8.39 / 7.76 | 8.39 / 7.76 | 5.18 / 5.28 | 0.99 / 1.17 | 3105 | plane+feature |
| s000282 | 8.24 / 4.63 | 8.24 / 4.63 | 4.53 / 1.42 | 0.92 / 0.32 | 8559 | plane+feature |
| s000283 | 10.83 / 6.15 | 10.83 / 6.15 | 5.57 / 2.08 | 2.70 / 0.47 | 17656 | plane+feature |
| s000284 | 3.99 / 3.60 | 3.99 / 3.60 | 2.07 / 0.86 | 0.51 / 0.30 | 1918 | plane+feature |
| s000285 | 2.72 / 2.12 | 2.72 / 2.12 | 3.31 / 0.98 | 0.61 / 0.22 | 6097 | plane+feature |
| s000286 | 8.92 / 2.60 | 8.92 / 2.60 | 7.18 / 2.87 | 2.49 / 0.38 | 6527 | plane+feature |
| s000287 | 11.54 / 6.30 | 11.54 / 6.30 | 9.00 / 3.83 | 2.91 / 0.87 | 11105 | plane+feature |
| s000288 | 3.84 / 3.55 | 3.84 / 3.55 | 3.20 / 1.05 | 1.33 / 0.25 | 16772 | plane+feature |
| s000289 | 9.10 / 3.84 | 9.10 / 3.84 | 4.56 / 1.72 | 1.38 / 0.29 | 4156 | plane+feature |

scenes 50; fallbacks (mode != plane+feature): 0; pose worse than OFF (aligned trans ON > OFF): 1; SIFT matches min/median/max 745/6733/29151; margin OFF/ON median 6.23/3.44 mm; sigma OFF/ON median 6.23/3.44 mm

ON items, carve used, shell-0 signed bias vs effective margin: n=142, Spearman -0.02 (p=0.811), Pearson +0.11; vs scene aligned trans error ON: Spearman -0.18 (p=0.033). Median signed bias by margin tercile: [1.40,3.07] mm -1.1 % (n=48), [3.07,4.28] mm -12.7 % (n=51), [4.28,8.35] mm -7.8 % (n=48)

paired OFF->ON items with carve used in both (n=140): change in shell-0 signed bias (pp of GT) median +2.5; change in margin median -2.83 mm; Spearman(d margin, d signed bias) -0.23 (p=0.00538); margin drops in 140/140

Interpretation (v3): pose_correct cuts sigma_hat (median 6.23 -> 3.44 mm) and so the margin, which is why the carve over-cuts less and signed bias moves toward 0. Within the ON rows margin and signed bias are essentially uncorrelated across items (Spearman -0.02), so v3 shows the margin effect and no sign of pose harm (aligned trans worse than OFF in 1 of 50 scenes, fewest SIFT matches 745). For the NV-3D over-cut (-7.9 -> -25.9 %) the same table for those scans is needed: if ON sigma_hat/margin rises or SIFT matches are low and aligned error is not reduced, it is pose harm; if margin shrinks and bias goes more negative, the carve is not margin-limited there. v4 per-scene table not produced: bouchet ssh needs an interactive re-login.

#### Pose-correction gate (mf3d variant 1), v3 only

Apply pose correction only if feature mode ran with >= N SIFT matches, else keep the exported poses (never plane-only). Computed per scene by choosing the OFF or ON result of `data/sam3d_synth_v3_C2_{off,on}`; no cluster needed. G{N}a = shell 0.7, G{N}b = shell 0, G{N}p = plane + underside-v1. Contrasts G..a vs A/C, G..b vs B/D, G..p vs P0/P1. v4 pending (needs ssh re-login; the v4 ON rows have n_matches in `pose_correct`, so the same script will give it).

Gate N=1000: pose correction kept in 49 of 50 scenes (flipped to uncorrected: 1).
Gate N=500: pose correction kept in 50 of 50 scenes (flipped to uncorrected: 0).

| subset | n (scenes) | estimator | median APE | mean APE | median signed |
|---|---|---|---|---|---|
| all | 142 (50) | G1000a pose gate N=1000, shell 0.7 | 27.2 | 95.6 | -11.6 |
| all | 142 (50) | G1000b pose gate N=1000, shell 0 | 22.8 | 99.1 | -7.4 |
| all | 142 (50) | G1000p pose gate N=1000, plane | 34.5 | 104.5 | -16.0 |
| all | 142 (50) | G500a pose gate N=500, shell 0.7 | 27.2 | 93.8 | -11.6 |
| all | 142 (50) | G500b pose gate N=500, shell 0 | 22.8 | 97.3 | -7.4 |
| all | 142 (50) | G500p pose gate N=500, plane | 34.5 | 104.8 | -16.0 |
| stacked | 74 (34) | G1000a pose gate N=1000, shell 0.7 | 34.8 | 60.4 | -30.5 |
| stacked | 74 (34) | G1000b pose gate N=1000, shell 0 | 31.7 | 60.7 | -22.7 |
| stacked | 74 (34) | G1000p pose gate N=1000, plane | 43.4 | 67.7 | -36.4 |
| stacked | 74 (34) | G500a pose gate N=500, shell 0.7 | 34.8 | 56.8 | -30.5 |
| stacked | 74 (34) | G500b pose gate N=500, shell 0 | 31.7 | 57.1 | -22.7 |
| stacked | 74 (34) | G500p pose gate N=500, plane | 43.4 | 68.2 | -36.4 |
| isolated | 68 (46) | G1000a pose gate N=1000, shell 0.7 | 19.2 | 134.0 | -2.8 |
| isolated | 68 (46) | G1000b pose gate N=1000, shell 0 | 16.4 | 141.0 | +2.0 |
| isolated | 68 (46) | G1000p pose gate N=1000, plane | 20.8 | 144.6 | -0.2 |
| isolated | 68 (46) | G500a pose gate N=500, shell 0.7 | 19.2 | 134.0 | -2.8 |
| isolated | 68 (46) | G500b pose gate N=500, shell 0 | 16.4 | 141.0 | +2.0 |
| isolated | 68 (46) | G500p pose gate N=500, plane | 20.8 | 144.6 | -0.2 |
| isolated non-leaf | 60 (43) | G1000a pose gate N=1000, shell 0.7 | 16.1 | 40.7 | -4.0 |
| isolated non-leaf | 60 (43) | G1000b pose gate N=1000, shell 0 | 13.6 | 43.7 | +1.0 |
| isolated non-leaf | 60 (43) | G1000p pose gate N=1000, plane | 16.6 | 52.6 | -5.9 |
| isolated non-leaf | 60 (43) | G500a pose gate N=500, shell 0.7 | 16.1 | 40.7 | -4.0 |
| isolated non-leaf | 60 (43) | G500b pose gate N=500, shell 0 | 13.6 | 43.7 | +1.0 |
| isolated non-leaf | 60 (43) | G500p pose gate N=500, plane | 16.6 | 52.6 | -5.9 |
| soft | 80 (43) | G1000a pose gate N=1000, shell 0.7 | 24.2 | 46.2 | -12.0 |
| soft | 80 (43) | G1000b pose gate N=1000, shell 0 | 21.3 | 48.3 | -7.8 |
| soft | 80 (43) | G1000p pose gate N=1000, plane | 31.6 | 55.5 | -19.3 |
| soft | 80 (43) | G500a pose gate N=500, shell 0.7 | 24.2 | 46.2 | -12.0 |
| soft | 80 (43) | G500b pose gate N=500, shell 0 | 21.3 | 48.3 | -7.8 |
| soft | 80 (43) | G500p pose gate N=500, plane | 31.6 | 55.5 | -19.3 |
| rigid | 62 (24) | G1000a pose gate N=1000, shell 0.7 | 30.3 | 159.5 | -11.6 |
| rigid | 62 (24) | G1000b pose gate N=1000, shell 0 | 23.2 | 164.7 | -5.7 |
| rigid | 62 (24) | G1000p pose gate N=1000, plane | 36.4 | 167.8 | -11.4 |
| rigid | 62 (24) | G500a pose gate N=500, shell 0.7 | 30.3 | 155.2 | -11.6 |
| rigid | 62 (24) | G500b pose gate N=500, shell 0 | 23.2 | 160.4 | -5.7 |
| rigid | 62 (24) | G500p pose gate N=500, plane | 36.4 | 168.4 | -11.4 |
| all | 142 (50) | G1000a pose gate N=1000, shell 0.7 | 27.2 | 95.6 | -11.6 |
| all | 142 (50) | G1000b pose gate N=1000, shell 0 | 22.8 | 99.1 | -7.4 |
| all | 142 (50) | G1000p pose gate N=1000, plane | 34.5 | 104.5 | -16.0 |
| all | 142 (50) | G500a pose gate N=500, shell 0.7 | 27.2 | 93.8 | -11.6 |
| all | 142 (50) | G500b pose gate N=500, shell 0 | 22.8 | 97.3 | -7.4 |
| all | 142 (50) | G500p pose gate N=500, plane | 34.5 | 104.8 | -16.0 |
| stacked | 74 (34) | G1000a pose gate N=1000, shell 0.7 | 34.8 | 60.4 | -30.5 |
| stacked | 74 (34) | G1000b pose gate N=1000, shell 0 | 31.7 | 60.7 | -22.7 |
| stacked | 74 (34) | G1000p pose gate N=1000, plane | 43.4 | 67.7 | -36.4 |
| stacked | 74 (34) | G500a pose gate N=500, shell 0.7 | 34.8 | 56.8 | -30.5 |
| stacked | 74 (34) | G500b pose gate N=500, shell 0 | 31.7 | 57.1 | -22.7 |
| stacked | 74 (34) | G500p pose gate N=500, plane | 43.4 | 68.2 | -36.4 |
| isolated | 68 (46) | G1000a pose gate N=1000, shell 0.7 | 19.2 | 134.0 | -2.8 |
| isolated | 68 (46) | G1000b pose gate N=1000, shell 0 | 16.4 | 141.0 | +2.0 |
| isolated | 68 (46) | G1000p pose gate N=1000, plane | 20.8 | 144.6 | -0.2 |
| isolated | 68 (46) | G500a pose gate N=500, shell 0.7 | 19.2 | 134.0 | -2.8 |
| isolated | 68 (46) | G500b pose gate N=500, shell 0 | 16.4 | 141.0 | +2.0 |
| isolated | 68 (46) | G500p pose gate N=500, plane | 20.8 | 144.6 | -0.2 |
| isolated non-leaf | 60 (43) | G1000a pose gate N=1000, shell 0.7 | 16.1 | 40.7 | -4.0 |
| isolated non-leaf | 60 (43) | G1000b pose gate N=1000, shell 0 | 13.6 | 43.7 | +1.0 |
| isolated non-leaf | 60 (43) | G1000p pose gate N=1000, plane | 16.6 | 52.6 | -5.9 |
| isolated non-leaf | 60 (43) | G500a pose gate N=500, shell 0.7 | 16.1 | 40.7 | -4.0 |
| isolated non-leaf | 60 (43) | G500b pose gate N=500, shell 0 | 13.6 | 43.7 | +1.0 |
| isolated non-leaf | 60 (43) | G500p pose gate N=500, plane | 16.6 | 52.6 | -5.9 |
| soft | 80 (43) | G1000a pose gate N=1000, shell 0.7 | 24.2 | 46.2 | -12.0 |
| soft | 80 (43) | G1000b pose gate N=1000, shell 0 | 21.3 | 48.3 | -7.8 |
| soft | 80 (43) | G1000p pose gate N=1000, plane | 31.6 | 55.5 | -19.3 |
| soft | 80 (43) | G500a pose gate N=500, shell 0.7 | 24.2 | 46.2 | -12.0 |
| soft | 80 (43) | G500b pose gate N=500, shell 0 | 21.3 | 48.3 | -7.8 |
| soft | 80 (43) | G500p pose gate N=500, plane | 31.6 | 55.5 | -19.3 |
| rigid | 62 (24) | G1000a pose gate N=1000, shell 0.7 | 30.3 | 159.5 | -11.6 |
| rigid | 62 (24) | G1000b pose gate N=1000, shell 0 | 23.2 | 164.7 | -5.7 |
| rigid | 62 (24) | G1000p pose gate N=1000, plane | 36.4 | 167.8 | -11.4 |
| rigid | 62 (24) | G500a pose gate N=500, shell 0.7 | 30.3 | 155.2 | -11.6 |
| rigid | 62 (24) | G500b pose gate N=500, shell 0 | 23.2 | 160.4 | -5.7 |
| rigid | 62 (24) | G500p pose gate N=500, plane | 36.4 | 168.4 | -11.4 |

| subset | contrast | diff pp [CI] |
|---|---|---|
| all | G1000a vs A | -3.5 [-12.1, +1.9] |
| all | G1000a vs C | +0.0 [+0.0, +0.0] |
| all | G1000b vs B | -7.5 [-14.1, -1.4] |
| all | G1000b vs D | +0.0 [+0.0, +0.0] |
| all | G1000p vs P0 | -5.9 [-15.1, +3.8] |
| all | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| all | G500a vs A | -3.5 [-12.1, +1.9] |
| all | G500a vs C | +0.0 [+0.0, +0.0] |
| all | G500b vs B | -7.5 [-14.1, -1.4] |
| all | G500b vs D | +0.0 [+0.0, +0.0] |
| all | G500p vs P0 | -5.9 [-15.1, +3.8] |
| all | G500p vs P1 | +0.0 [+0.0, +0.0] |
| stacked | G1000a vs A | -3.3 [-14.1, +5.0] |
| stacked | G1000a vs C | +0.0 [+0.0, +0.0] |
| stacked | G1000b vs B | -6.2 [-17.4, +4.6] |
| stacked | G1000b vs D | +0.0 [+0.0, +0.0] |
| stacked | G1000p vs P0 | -8.2 [-20.8, +2.3] |
| stacked | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| stacked | G500a vs A | -3.3 [-14.1, +5.0] |
| stacked | G500a vs C | +0.0 [+0.0, +0.0] |
| stacked | G500b vs B | -6.2 [-17.4, +4.6] |
| stacked | G500b vs D | +0.0 [+0.0, +0.0] |
| stacked | G500p vs P0 | -8.2 [-20.8, +2.3] |
| stacked | G500p vs P1 | +0.0 [+0.0, +0.0] |
| isolated | G1000a vs A | -3.8 [-11.3, +3.9] |
| isolated | G1000a vs C | +0.0 [+0.0, +0.0] |
| isolated | G1000b vs B | -6.7 [-13.1, +3.2] |
| isolated | G1000b vs D | +0.0 [+0.0, +0.0] |
| isolated | G1000p vs P0 | +1.3 [-5.8, +6.2] |
| isolated | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| isolated | G500a vs A | -3.8 [-11.3, +3.9] |
| isolated | G500a vs C | +0.0 [+0.0, +0.0] |
| isolated | G500b vs B | -6.7 [-13.1, +3.2] |
| isolated | G500b vs D | +0.0 [+0.0, +0.0] |
| isolated | G500p vs P0 | +1.3 [-5.8, +6.2] |
| isolated | G500p vs P1 | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G1000a vs A | -0.9 [-9.7, +3.2] |
| isolated non-leaf | G1000a vs C | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G1000b vs B | -2.9 [-12.1, +3.3] |
| isolated non-leaf | G1000b vs D | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G1000p vs P0 | -1.5 [-5.1, +4.6] |
| isolated non-leaf | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500a vs A | -0.9 [-9.7, +3.2] |
| isolated non-leaf | G500a vs C | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500b vs B | -2.9 [-12.1, +3.3] |
| isolated non-leaf | G500b vs D | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500p vs P0 | -1.5 [-5.1, +4.6] |
| isolated non-leaf | G500p vs P1 | +0.0 [+0.0, +0.0] |
| soft | G1000a vs A | -5.9 [-15.1, +1.7] |
| soft | G1000a vs C | +0.0 [+0.0, +0.0] |
| soft | G1000b vs B | -6.7 [-15.2, +2.5] |
| soft | G1000b vs D | +0.0 [+0.0, +0.0] |
| soft | G1000p vs P0 | -6.4 [-16.4, +0.9] |
| soft | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| soft | G500a vs A | -5.9 [-15.1, +1.7] |
| soft | G500a vs C | +0.0 [+0.0, +0.0] |
| soft | G500b vs B | -6.7 [-15.2, +2.5] |
| soft | G500b vs D | +0.0 [+0.0, +0.0] |
| soft | G500p vs P0 | -6.4 [-16.4, +0.9] |
| soft | G500p vs P1 | +0.0 [+0.0, +0.0] |
| rigid | G1000a vs A | -5.6 [-11.1, +6.6] |
| rigid | G1000a vs C | +0.0 [+0.0, +0.0] |
| rigid | G1000b vs B | -12.7 [-14.8, +2.8] |
| rigid | G1000b vs D | +0.0 [+0.0, +0.0] |
| rigid | G1000p vs P0 | -6.4 [-16.9, +10.5] |
| rigid | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| rigid | G500a vs A | -5.6 [-11.1, +6.6] |
| rigid | G500a vs C | +0.0 [+0.0, +0.0] |
| rigid | G500b vs B | -12.7 [-14.8, +2.8] |
| rigid | G500b vs D | +0.0 [+0.0, +0.0] |
| rigid | G500p vs P0 | -6.4 [-16.9, +10.5] |
| rigid | G500p vs P1 | +0.0 [+0.0, +0.0] |
| all | G1000a vs A | -3.5 [-11.4, +1.7] |
| all | G1000a vs C | +0.0 [+0.0, +0.0] |
| all | G1000b vs B | -7.5 [-14.1, -1.4] |
| all | G1000b vs D | +0.0 [+0.0, +0.0] |
| all | G1000p vs P0 | -5.9 [-14.8, +3.9] |
| all | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| all | G500a vs A | -3.5 [-11.4, +1.7] |
| all | G500a vs C | +0.0 [+0.0, +0.0] |
| all | G500b vs B | -7.5 [-14.1, -1.4] |
| all | G500b vs D | +0.0 [+0.0, +0.0] |
| all | G500p vs P0 | -5.9 [-14.8, +3.9] |
| all | G500p vs P1 | +0.0 [+0.0, +0.0] |
| stacked | G1000a vs A | -3.3 [-14.1, +5.6] |
| stacked | G1000a vs C | +0.0 [+0.0, +0.0] |
| stacked | G1000b vs B | -6.2 [-17.5, +4.7] |
| stacked | G1000b vs D | +0.0 [+0.0, +0.0] |
| stacked | G1000p vs P0 | -8.2 [-20.7, +2.8] |
| stacked | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| stacked | G500a vs A | -3.3 [-14.1, +5.6] |
| stacked | G500a vs C | +0.0 [+0.0, +0.0] |
| stacked | G500b vs B | -6.2 [-17.5, +4.7] |
| stacked | G500b vs D | +0.0 [+0.0, +0.0] |
| stacked | G500p vs P0 | -8.2 [-20.7, +2.8] |
| stacked | G500p vs P1 | +0.0 [+0.0, +0.0] |
| isolated | G1000a vs A | -3.8 [-11.3, +3.7] |
| isolated | G1000a vs C | +0.0 [+0.0, +0.0] |
| isolated | G1000b vs B | -6.7 [-13.0, +2.6] |
| isolated | G1000b vs D | +0.0 [+0.0, +0.0] |
| isolated | G1000p vs P0 | +1.3 [-5.6, +6.3] |
| isolated | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| isolated | G500a vs A | -3.8 [-11.3, +3.7] |
| isolated | G500a vs C | +0.0 [+0.0, +0.0] |
| isolated | G500b vs B | -6.7 [-13.0, +2.6] |
| isolated | G500b vs D | +0.0 [+0.0, +0.0] |
| isolated | G500p vs P0 | +1.3 [-5.6, +6.3] |
| isolated | G500p vs P1 | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G1000a vs A | -0.9 [-9.2, +3.1] |
| isolated non-leaf | G1000a vs C | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G1000b vs B | -2.9 [-11.7, +3.2] |
| isolated non-leaf | G1000b vs D | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G1000p vs P0 | -1.5 [-5.1, +4.5] |
| isolated non-leaf | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500a vs A | -0.9 [-9.2, +3.1] |
| isolated non-leaf | G500a vs C | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500b vs B | -2.9 [-11.7, +3.2] |
| isolated non-leaf | G500b vs D | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500p vs P0 | -1.5 [-5.1, +4.5] |
| isolated non-leaf | G500p vs P1 | +0.0 [+0.0, +0.0] |
| soft | G1000a vs A | -5.9 [-15.2, +1.9] |
| soft | G1000a vs C | +0.0 [+0.0, +0.0] |
| soft | G1000b vs B | -6.7 [-15.6, +2.2] |
| soft | G1000b vs D | +0.0 [+0.0, +0.0] |
| soft | G1000p vs P0 | -6.4 [-16.1, +1.0] |
| soft | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| soft | G500a vs A | -5.9 [-15.2, +1.9] |
| soft | G500a vs C | +0.0 [+0.0, +0.0] |
| soft | G500b vs B | -6.7 [-15.6, +2.2] |
| soft | G500b vs D | +0.0 [+0.0, +0.0] |
| soft | G500p vs P0 | -6.4 [-16.1, +1.0] |
| soft | G500p vs P1 | +0.0 [+0.0, +0.0] |
| rigid | G1000a vs A | -5.6 [-11.8, +6.8] |
| rigid | G1000a vs C | +0.0 [+0.0, +0.0] |
| rigid | G1000b vs B | -12.7 [-14.8, +4.0] |
| rigid | G1000b vs D | +0.0 [+0.0, +0.0] |
| rigid | G1000p vs P0 | -6.4 [-17.9, +10.6] |
| rigid | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| rigid | G500a vs A | -5.6 [-11.8, +6.8] |
| rigid | G500a vs C | +0.0 [+0.0, +0.0] |
| rigid | G500b vs B | -12.7 [-14.8, +4.0] |
| rigid | G500b vs D | +0.0 [+0.0, +0.0] |
| rigid | G500p vs P0 | -6.4 [-17.9, +10.6] |
| rigid | G500p vs P1 | +0.0 [+0.0, +0.0] |

## Shell x pose-gate 2x2 on v3 and the fresh v4 test scenes (2026-11-10)
Held-out check of the v3 result "shell 0 + pose on beats shipped (shell 0.7 + pose off)". `eval.posecorr_2x2_report` on the v3 val+test rows (`sam3d_synth_v3_C2_{off,on}`, 50 scenes, 142 items, earlier code, gate cells computed post hoc from the recorded SIFT match counts) and on v4 (`nvpilot_v4_test/test`, 50 scenes, 175 items) rerun with the 1000-match gated code (`$PROJ/resume_gate_synth` = `s3d_repoC` + current `foodscan/`; jobs 32862495 off, 32862496 on; output `data/gate_synth_v4_{off,on}`). The earlier v4 run `sam3d_synth_v4_C2_*` had only 34 of 50 scenes and was not used. Items: gt > 1 mL, on the container. Gate keeps the correction in 96 of 100 scenes (v4: 47 feature, 3 none). Full report: `results/nv3d/e2e/gate_validation/synth_posecorr_2x2_report.md`. SAM 3D and the hidden-volume model were not run.

Median APE % (median signed %), scene-clustered bootstrap CI of the difference vs A, pp:

| set | A: shell 0.7, pose off | B: shell 0, pose off | gated + shell 0.7 | gated + shell 0 |
|---|---|---|---|---|
| v3 all (142 items, 50 scenes) | 30.7 (-14.7) | 30.3 (-14.0), -0.4 [-4.8, +0.2] | 27.2 (-11.6), -3.5 [-12.1, +1.9] | 22.8 (-7.4), -7.9 [-14.7, -1.7] (D) |
| v4 all (175 items, 50 scenes) | 32.5 (-18.5) | 32.2 (-17.3), -0.3 [-4.5, +0.0] | 30.5 (-15.5), -2.0 [-8.2, +2.9] | 29.9 (-10.3), -2.5 [-9.0, +3.1] (D) |
| pooled (317 items, 100 scenes) | 32.1 (-17.2) | - | 29.2 (-14.0), -2.9 [-7.5, +1.1] | 27.4 (-9.2); D -5.0 [-9.6, -1.0] |
| v3 isolated (68) | 23.0 | 23.1 | 19.2 | 16.4 |
| v4 isolated (77) | 20.9 | 18.3 | 15.5 | 15.3 |
| v3 stacked (74) | 38.1 | 37.9 | 34.8 | 31.7 |
| v4 stacked (98) | 42.4 | 39.1 | 44.8 | 39.2 |

Reading: the v3 gain of shell 0 + pose on is in the same direction on the fresh v4 scenes but about a third as large (-2.5 vs -7.9) and its CI includes 0; pooled it is -5.0 [-9.6, -1.0]. The pose correction with shell 0.7 is smaller still and never significant on synth. The 1000-match gate changes almost nothing on synth (G1000b vs D +0.0 / +0.3 pp) because synth scans have plentiful matches. Together with the NV-3D / MF3D 2x2 in `results/nv3d/e2e/README.md`: shell 0 helps only on drifted data and costs +3 to +4 pp on clean data.
