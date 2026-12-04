# Real-scan check of the simulated findings (`realcheck`)

Status: 2026-12-03, complete. Steps 1, 2, 3(a)-(g) and 4 are done on the two real scans that exist (3(e), 3(f), the 20261002 tilt and the SfM gate log were finished after the cluster connection was restored; section 8 lists what was done). Everything below was computed by code in `pipeline/eval/realcheck_*.py` from the files under `results/realcheck/`; numbers from other documents are marked "quoted".

**What the real data are.** One meal, two items, scanned twice: a kiwi (weighed 95 g) and a sweet potato (weighed 270 g) on a white plate (scan `20261017_212836`, 292 frames) and on a paper towel (scan `20261017_213105`, 207 frames), iPad14,3 rear LiDAR, ARKit poses. N = 2 scans, 2 items, 4 scan-item pairs. The volume truth in `data/demo_truth.json` (90.5 mL, 252 mL) is the weighed mass divided by a handbook density (1.0, 1.1 g/mL); it is **not** a measured volume (no water displacement was done). Nothing here is a claimable accuracy result; the value of the data is (i) label-free consistency and (ii) a first look at which simulated mechanisms exist on real captures.

## 0. Answer first

| simulated finding | what the real scans show (N stated) | verdict |
|---|---|---|
| Fused frame is about 2 deg off true up after the shipped pose refinement; the 2-deg gravity gate then fires and cuts a horizontal plane through a tilted table (quoted: 1.95 deg median, gate fires on 12 of 25 sim scenes) | Fused table normal vs ARKit +Y: 0.18 deg (plate scan) and 0.28 deg (towel scan) after the shipped refinement, 0.79 / 0.35 deg with the raw ARKit poses (N = 2 scans, ungated fit). The gate fired in 0 of 70 pipeline runs (N = 70 runs: 34 base, 36 variants; the 6 `noup` runs have no gate). Base-run tilts 0.12-0.40 deg (N = 34), raw-pose runs 0.35-0.90 deg (N = 6). Third real scan (20261002, stored fused cloud of raw ARKit poses, N = 1 cloud of 96,609 points): table 0.69-0.74 deg from +Y. | **Not reproduced on real ARKit data.** The 2 deg is a property of the simulator's gravity-free pose drift (consistent with the suspicion). Limit: N = 3 scans, one device, tables assumed level (no spirit-level reading). |
| Support plane height at the dish centre is off by 4.4 mm after refinement (quoted; later corrected in COORDINATION.md to a raw-frame artefact, 0.84 mm in the aligned frame) | Plane chosen by ARKit gravity vs the fitted plane differ at the item centres by <= 1.2 mm with raw poses and <= 0.5 mm with refined poses (N = 4 item centres per pose set). The rim-normal alternative shifts the support by <= 1.7 mm (raw poses, N = 2 item centres with a rim estimate) / <= 0.43 mm (refined, N = 4) across the item radius. | The plane **tilt/height choice is not a first-order error source** on these scans (<= 4 mL on a 99 mL kiwi with raw poses even if the gate had fired). The dominant support effect is something else (next row). |
| Food sits above the fitted table plane and the support surface under it dominates (quoted: 4-11 mm) | Ring support under the items: 8.5 / 10.2 mm (plate scan, kiwi / sweet potato) and 4.4 / 5.3 mm (towel scan) above the fused plane with refined poses (N = 4 item centres). The shipped `dish_surface=flat` lift is 6.3 / 5.4 mm (plate) and 5.0 / 5.0 mm (towel). | **Reproduced** (the quoted 4-11 mm is re-measured here with the same order of magnitude). |
| Learned correction (`stack_sam_v2.pkl`, trained on simulated scenes) helps | On the weighed items it lowers every volume to 21-31 % below truth (N = 4 scan-item pairs; raw pipeline volumes are -1.3 to +9.2 % off). Median absolute volume error 1.8 % raw vs 24.2 % corrected (N = 4). | **Does not transfer**: with the correction ON the real result is much worse. Keep it OFF on real captures until a real validation set exists. |
| Dish-fit arm (`a_p70`, revolution surface) vs the adopted support | Plate scan: the arm declined ("no clean rim circle") and fell back to the stock fit, volumes -0.7 / -0.5 % vs base (N = 1 run each). Towel scan: the arm **fitted a rim to a paper towel** (rim height 17.9 mm, radius 70 mm, MAD 3.0 mm, 8 of 12 sectors) and lowered the volumes by 7.8 / 6.3 % (N = 1 run each; 10.2 / 6.8 % at 48 frames, N = 2). | **Not supported on real data**: no plate was fitted (0 of 1 plate scans), and on the non-dish scan it creates a spurious dish. N = 2 scans. |
| Pose / depth arms (ICP, pose graph, depth denoise, table-ring level) help beyond the shipped refinement | Label-free consistency: the shipped refinement already removes 57-64 % of the leave-one-out ICP translation correction (3.29 -> 1.43 mm, 2.58 -> 0.94 mm; N = 24 frames per scan). The arms move volume by -1.3 to +4.2 % (kiwi) and -0.8 to +1.6 % (sweet potato) vs the shipped refinement (N = 1 subset of 48 frames per scan; run-to-run CV about 1 %). | **No detectable benefit or harm** at this N; the arms are not worth adopting on this evidence. |
| COLMAP SfM refinement | SfM **succeeds** on real food frames: 48 of 48 frames registered in both arms of both scans (N = 4 SfM runs), 928 / 1128 and 1086 / 1128 verified pairs, free-mapper reprojection 1.15 / 0.96 px. Aligned back to ARKit: camera centres 0.9-3.2 mm (median, centre-aligned variants), rotations 0.34-0.76 deg (median, rotation-aligned variants). The metric scale from the camera-centre alignment is 0.0-0.2 % (plate scan) and 1.8-2.0 % (towel scan) off the LiDAR scale; 2 % of scale is about 6 % of volume. | Feasible, but it gives poses ARKit already matches to about 0.5 deg / 2 mm; scale and frame handling can cost volume: in the plate scan the free-mapper `centres` / `ls` poses sit 2.9 deg from +Y, the 2-deg gate fired in both frame subsets (2 of 2) and the volumes rose 9-12 % (the simulated failure mechanism, reproduced with SfM poses, not with ARKit poses). |
| More views help | Spread over the 4 grid phases is 0.1-3.0 % CV at 12 frames, 0.5-1.4 % at 48 and 0.4-1.5 % at 96 (N = 4 phases per cell, 4 scan-item pairs); the mean of a subset sits 4.0 % (12 frames), 2.8 % (24), 0.8 % (48), 1.1 % (96) from the full-frame run (median over N = 4 scan-item pairs). | Gains saturate at about 48 frames; at 12 frames the subset mean sits 2-6 % above the full-frame value (upward in all 4 pairs) in addition to the spread. |
| Bulk table under-predicts whole items (quoted Foodkit median ratio 0.58) | Mass from the envelope volume x the bulk `pieces` density of the table (kiwi 0.761, sweet potato 0.845 g/mL) is 0.77-0.92 of the weighed mass (median 0.86, N = 4); the adopted whole-item rule (material density x volume, kind `single`) gives 0.95-1.05 (N = 4). | Direction reproduced (under-prediction), size smaller than 0.58; the adopted rule is not affected. |
| Name prompts fire on the neighbouring food | Real frames, 48 per scan, 2 scans x 2 items (N = 4 item-scan cells): the `sweet potato` prompt covers 0.00 of the kiwi (both scans, both score thresholds); the `kiwi` prompt covers 0.42 / 0.46 of the sweet potato at score 0.3 and 0.02 / 0.15 at 0.5; the `potato` prompt covers 0.85-0.96 / 0.40-0.62 of the kiwi (a look-alike category prompt). Argmax and optimal one-to-one assignment give the right name for all 4 cells. | Cross-firing exists for `kiwi` -> sweet potato at a low threshold and for `potato` -> kiwi, but the assignment is right on this 2-item plate; N = 4. |
| VLM naming: 23 % exact on renders (quoted: adopted scan-level namer 23.3 %, 69 scenes / 223 items; frozen crop naming TEST 22.8 % open, 35.6 % closed a30, N0 10.9 %, 101 items) | Real photos, Qwen3-VL-8B: adopted scan-level namer names 4 of 4 items (2 runs); run_meal's footprint-crop path 24 of 24 item-answers (12 runs); frozen per-instance crops (4 dim views, 896 px) open name 4 of 4, closed a30 2 of 4 strict (the closed list picks the table synonym `kiwifruit` for the kiwi; the same food, 4 of 4 by meaning). | Real naming is **perfect on these two foods**, far above the render numbers, but N = 4 items of 2 very common, visually distinct foods on a plain plate, so it says only that the renders are a harder naming test than this meal, not that real naming is solved. |

Bottom lines for Nate: (1) the gravity/up-direction finding is a simulation artefact as far as two scans can say; the shipped gate never fired on real data. (2) The real error budget is the support lift (4-11 mm) and the halo, and the shipped default already handles it: all four weighed items are within 1.3 % (3 of 4) and 9.2 % (kiwi on the plate) of the handbook-density truth. (3) The learned correction must stay off for real captures. (4) The dish-fit arm needs a rim check before it is applied (it fabricates dishes on a towel). (5) COLMAP/SfM poses can rotate the frame by about 3 deg and so switch the gravity gate on; ARKit poses do not.

## 1. Inventory of every real scan (step 1)

Searched: local `/home/nate/Thesis/data`, `results/real_meals`, `results/sam3d_real`, `lidarsim_data/real2`, the whole local disk (`find / -name "*_scan"`, `frames.jsonl`, `*scan*.tar|zip`); cluster `$P/geom_real/scans`, `$P/data/scans`, `$P`/`$S` to depth 4 for `*_scan`, tarballs and zips; the sync targets of `scripts/bouchet/sync.sh` (code, scripts, docs, `data/`; it pushes from the Mac, `pull_scans.sh` pulls iPad to `data/scans/` on the Mac, neither exists on this machine).

| location | what | usable |
|---|---|---|
| `$P/geom_real/scans/20261017_212836_scan`, `..._213105_scan` | full scans: rgb, depth, conf, frames.jsonl, meta.json (iPad14,3, iOS 26.6.1), stored SAM 3 masks in `$P/geom_real/masks/<scan>/masks` (586 and 416 files = per-frame label PNG + json + instances / concepts) | **yes, 292 and 207 frames** |
| `/home/nate/Thesis/lidarsim_data/real2/<same two>` | local copy of the same two scans, 250 MB and 170 MB, frame counts equal | yes (duplicate) |
| `$P/data/scans/20261017_212836_scan` | rgb 200 of 292 files (depth, conf 292) | partial duplicate |
| `$P/data/scans/20261017_213105_scan` and the 7 scans `20261017_201428, 201507, 201530, 202343, 202402, 203105, 203137` | **all zero files** (N = 8 directories; the brief said "5 of 7 older scans", it is 7 of 7 empty, plus 213105) | no |
| `$P/data/scans/20261002_210342_scan` | `frames.jsonl` (162 poses), 5 old `frames_refined_*.jsonl`, `fused.ply` (7.3 MB); rgb / depth / conf / smooth_depth folders empty | **poses only** (trajectory statistics; the fused cloud could give a tilt, section 8) |
| `/tmp/box_scan` | synthetic 12-frame box (`"app": "synthetic"`) | no (not real) |
| `data/demo_truth.json` | weights and handbook-density volumes of kiwi and sweet potato (270 g confirmed by Nate 2026-10-18; the 280 g of the Oct 17 report was an error) | the only ground truth |
| `data/meals.csv`, `data/calibration.csv` | **header only, no rows**; no calibration scans, no empty-plate scans, no container templates (`data/containers/` does not exist) | none |

Backups: no tarball, zip, rsync leftover or second copy of the 7 empty scans was found on the cluster (project and scratch, depth 4) or locally. If the 8 older captures still exist they are on the iPad (FoodScan app Documents) or the Mac `~/Desktop/Thesis/data/scans`; I could not look there.

Trajectory statistics (`eval.realcheck_inventory`, from `frames.jsonl` only; elevation = camera above the horizontal plane through the least-squares look-at point, ARKit +Y up):

### T1. Inventory and trajectory statistics (N = 3 scans with poses; 2 with images)

| scan | frames | rgb / depth files | dist to look-at m (min/med/max) | elevation deg (min/med/max) | azimuth arc deg | largest az gap deg | median step deg | linear speed m/s (med/p100) | duration s |
|---|---|---|---|---|---|---|---|---|---|
| 20261017_212836 | 292 | 292 / 292 | 0.209 / 0.264 / 0.300 | 51 / 62 / 86 | 376 | 5 | 0.88 | 0.06 / 0.17 | 19 |
| 20261017_213105 | 207 | 207 / 207 | 0.361 / 0.404 / 0.434 | 64 / 77 / 82 | 213 | 147 | 0.43 | 0.05 / 0.39 | 14 |
| 20261002_210342 | 162 | 0 / 0 | 0.361 / 0.436 / 0.558 | 35 / 45 / 74 | 167 | 193 | 1.52 | nan / nan | 11 |

Reading the trajectories (N = 3 scans): the plate scan is one full orbit (376 deg, no gap above 5 deg) at 21-30 cm and 51-86 deg elevation; the towel scan covers only 213 deg with a 147 deg azimuth hole, at 36-43 cm (further than the 25-35 cm of `docs/collection_protocol.md`) and 64-82 deg elevation (almost overhead; the protocol asks for a circle at about 45 deg plus a top-down pass); neither scan reached 45 deg elevation. The 20261002 scan has the lowest elevation (35-74 deg) and the largest steps (1.5 deg median). Median speed 0.05-0.06 m/s, peak 0.17 (plate) and 0.39 m/s (towel; the runaway rule of `arkit_runaway` is 0.6 m/s). All frames of all three scans (N = 661) have ARKit tracking state `normal`.

## 2. Adopted pipeline on the usable scans (step 2)

Setup (`eval.realcheck_run`, 34 base runs, N = 2 scans): `run_meal` with the shipped defaults (carve stack, pose refinement ON with `use_masks`, support-local ON, `dish_surface=flat`, merge by name), the stored SAM 3 masks of the original real run with oracle names (kiwi, sweet potato; ids mapped from the stored results and checked on `viz/summary.png`), no VLM, learned correction run in the same call (checkpoint `stack_sam_v2.pkl`; `volume_pipeline_ml` = OFF, `volume_ml` = ON). Subsets: n = 12, 24, 48, 96 evenly spaced frames, 4 grid phases each (phase p shifts the grid by p/4 of a step), and all frames (1 run). The shipped pose refinement was accepted by its own self-check in all 34 runs. Nothing in `pipeline/foodscan` was edited; the learned correction applied in every run, which requires the run_meal fingerprint to match the checkpoint.

### 2.1 Weighed items, all frames (T2)

### T2. Weighed items, adopted pipeline, all frames (N = 1 run per scan x item; 4 scan-item pairs; truth volume = mass / handbook density, truth mass weighed)

| scan | item | frames | volume raw mL | err % | volume corrected mL | err % | mass raw g | err % | mass corrected g | err % | truth mL / g |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 212836 | kiwi | 292 | 98.8 | +9.2 | 66.9 | -26.1 | 98.8 | +4.0 | 66.9 | -29.6 | 90.5 / 95 |
| 212836 | sweet potato | 292 | 258.0 | +2.4 | 175.0 | -30.6 | 283.8 | +5.1 | 192.5 | -28.7 | 252 / 270 |
| 213105 | kiwi | 207 | 90.0 | -0.5 | 70.2 | -22.4 | 90.0 | -5.2 | 70.2 | -26.1 | 90.5 / 95 |
| 213105 | sweet potato | 207 | 248.7 | -1.3 | 199.5 | -20.8 | 273.6 | +1.3 | 219.5 | -18.7 | 252 / 270 |

Median absolute volume error over these N = 4 scan-item pairs: raw 1.8 %, corrected 24.2 % (mean 3.3 / 25.0 %).

Reading (N = 4 scan-item pairs, one run each): the adopted pipeline with the learned correction OFF is within 1.3 % of the handbook-density volume for three of four items and +9.2 % for the kiwi on the plate; median absolute error 1.8 % (mean 3.3 %). With the correction ON all four volumes are 21-31 % low. Mass with the adopted whole-item rule (kind `single`, material density 1.0 / 1.1 g/mL times the volume) is within +5.1 % / -5.2 % of the weighed mass (raw). This is consistent with the earlier real-scan result (2.1-3.5 % median over 4 items, REAL_AND_DEFAULTS.md, quoted) and says nothing new about accuracy: the truth volume is a handbook-density quotient and N = 4.

### 2.2 Frame subsets: precision of a single volume (T3)

### T3. Frame count: spread over evenly spaced subsets (base; per scan x item, N = 4 grid phases per n, N = 1 for all frames)

| scan | item | n frames | N runs | raw mean mL | raw SD mL | raw CV % | range mL | dev of mean from full-frame run % | corrected mean mL | corrected SD mL |
|---|---|---|---|---|---|---|---|---|---|---|
| 212836 | kiwi | 12 | 4 | 103.8 | 3.1 | 3.0 | 99.1 - 105.7 | +5.1 | 86.5 | 6.5 |
| 212836 | kiwi | 24 | 4 | 102.7 | 1.9 | 1.9 | 100.5 - 104.8 | +3.9 | 79.8 | 4.5 |
| 212836 | kiwi | 48 | 4 | 100.2 | 1.4 | 1.4 | 98.1 - 101.1 | +1.4 | 74.3 | 5.1 |
| 212836 | kiwi | 96 | 4 | 100.7 | 1.4 | 1.4 | 98.7 - 101.9 | +1.9 | 75.9 | 5.8 |
| 212836 | kiwi | all | 1 | 98.8 | 0.0 | 0.0 | 98.8 - 98.8 | +0.0 | 66.9 | 0.0 |
| 212836 | sweet potato | 12 | 4 | 273.2 | 3.8 | 1.4 | 269.3 - 277.5 | +5.9 | 218.3 | 5.9 |
| 212836 | sweet potato | 24 | 4 | 269.3 | 1.6 | 0.6 | 267.7 - 270.9 | +4.4 | 186.1 | 3.6 |
| 212836 | sweet potato | 48 | 4 | 260.7 | 1.2 | 0.5 | 259.0 - 261.7 | +1.1 | 170.6 | 1.8 |
| 212836 | sweet potato | 96 | 4 | 262.9 | 3.9 | 1.5 | 259.1 - 268.2 | +1.9 | 174.8 | 1.4 |
| 212836 | sweet potato | all | 1 | 258.0 | 0.0 | 0.0 | 258.0 - 258.0 | +0.0 | 175.0 | 0.0 |
| 213105 | kiwi | 12 | 4 | 92.7 | 1.1 | 1.2 | 91.4 - 94.0 | +2.9 | 81.3 | 3.3 |
| 213105 | kiwi | 24 | 4 | 91.5 | 1.4 | 1.6 | 90.6 - 93.7 | +1.7 | 71.9 | 3.0 |
| 213105 | kiwi | 48 | 4 | 90.5 | 1.1 | 1.2 | 88.9 - 91.4 | +0.5 | 67.3 | 1.7 |
| 213105 | kiwi | 96 | 4 | 89.7 | 0.7 | 0.8 | 89.1 - 90.6 | -0.3 | 68.8 | 0.9 |
| 213105 | kiwi | all | 1 | 90.0 | 0.0 | 0.0 | 90.0 - 90.0 | +0.0 | 70.2 | 0.0 |
| 213105 | sweet potato | 12 | 4 | 253.2 | 0.4 | 0.1 | 252.7 - 253.4 | +1.8 | 216.1 | 5.2 |
| 213105 | sweet potato | 24 | 4 | 251.6 | 1.4 | 0.5 | 250.0 - 252.9 | +1.1 | 188.7 | 3.9 |
| 213105 | sweet potato | 48 | 4 | 248.8 | 1.5 | 0.6 | 246.8 - 250.0 | +0.0 | 182.9 | 1.4 |
| 213105 | sweet potato | 96 | 4 | 248.0 | 1.0 | 0.4 | 246.7 - 249.1 | -0.3 | 192.0 | 3.0 |
| 213105 | sweet potato | all | 1 | 248.7 | 0.0 | 0.0 | 248.7 - 248.7 | +0.0 | 199.5 | 0.0 |

Pooled over the 4 scan-item pairs (N = 4 CVs per n; each CV from N = 4 phases):

| n frames | median CV % | max CV % | median abs deviation of the subset mean from the full-frame run % |
|---|---|---|---|
| 12 | 1.3 | 3.0 | 4.0 |
| 24 | 1.1 | 1.9 | 2.8 |
| 48 | 0.9 | 1.4 | 0.8 |
| 96 | 1.1 | 1.5 | 1.1 |

Reading: the spread over frame-grid phases (a label-free measure of how much a volume depends on which frames are used) is about 1 % CV (0.1-3.0 %, N = 4 phases per cell, 4 scan-item pairs), largest at 12 frames. The subset mean approaches the full-frame run from above: median absolute deviation 4.0 / 2.8 / 0.8 / 1.1 % at 12 / 24 / 48 / 96 frames (N = 4 pairs). So volume precision from frames is **about 1 % at 48 frames and does not improve at 96**; 12-24 frames cost a 3-4 % upward bias. The learned-correction output depends strongly on the frame count (kiwi, plate scan: 86.5 mL at 12 frames, 66.9 mL at all frames), another sign that it is not a stable function of the real geometry.

### 2.3 Repeat scans (T4)

### T4. Repeat scans of the same items (plate scan 212836 vs paper-towel scan 213105; N = 2 scans, label-free precision between scans; scans differ in support, camera height and orbit)

| item | n frames | volume scan 212836 mL | volume scan 213105 mL | difference % of mean | corrected: difference % |
|---|---|---|---|---|---|
| kiwi | 12 | 103.8 | 92.7 | +11.3 | +6.1 |
| kiwi | 24 | 102.7 | 91.5 | +11.5 | +10.4 |
| kiwi | 48 | 100.2 | 90.5 | +10.1 | +9.8 |
| kiwi | 96 | 100.7 | 89.7 | +11.5 | +9.7 |
| kiwi | all | 98.8 | 90.0 | +9.3 | -4.9 |
| sweet potato | 12 | 273.2 | 253.2 | +7.6 | +1.0 |
| sweet potato | 24 | 269.3 | 251.6 | +6.8 | -1.4 |
| sweet potato | 48 | 260.7 | 248.8 | +4.7 | -7.0 |
| sweet potato | 96 | 262.9 | 248.0 | +5.9 | -9.4 |
| sweet potato | all | 258.0 | 248.7 | +3.7 | -13.1 |

Reading (N = 2 scans): the same item volume differs between the two scans by 9.3 % (kiwi) and 3.7 % (sweet potato) at all frames (10-12 % and 5-8 % at fewer frames). The frame-subset noise (about 1 %) cannot explain this; the scans differ in support (plate 5-6 mm vs towel 5.0 mm dish lift, ring 8.5-10.2 vs 4.4-5.3 mm), camera distance (0.26 vs 0.40 m median), elevation (62 vs 77 deg) and azimuth coverage (376 vs 213 deg, 147 deg hole). Between-scan SD estimate (|difference| / sqrt 2, RMS over the two items) = 5.0 % (N = 2 differences, so itself very uncertain): this, not the 1 % phase CV, is the run-to-run precision a validation must be sized from (section 6).

## 3. The simulated findings on the real scans (step 3)

### 3(a) Gravity / up direction

Method (`eval.realcheck_gravity`, cluster job, all frames, N = 292 and 207 per-frame fits): for the raw ARKit poses and for the shipped refinement (`pose_refine` with run_meal's default kwargs and the stored food masks): fused cloud as run_meal fuses it, ungated table-plane fit (`gate_mode="fit"`), the shipped hard-gated plane (2 deg) and the forced gravity-horizontal plane through the lowest band (what the fallback uses); per frame the dominant plane of the frame's own depth points; support height under each item at its centre for the gravity plane, the gate-selected plane, the local ring estimate and the dish-rim up estimate (`posefix_arm_level` g2, tilt shift across the item radius).

### T6. Up direction and table (N = 2 scans, 292 and 207 frames; per-frame fits on every frame)

| scan | poses | fused table normal vs +Y deg | gate fires (2 deg) | per-frame table normal vs +Y deg: median / p90 | trend deg per 100 frames | table height at item centre across frames: SD / range mm | g1 ring up vs +Y deg | g2 rim up vs +Y deg |
|---|---|---|---|---|---|---|---|---|
| 212836 (N frames 292) | raw | 0.79 | False | 0.81 / 1.09 | -0.23 | 6.92 / 22.5 | 1.57 | 1.19 |
| 212836 (N frames 292) | refined | 0.18 | False | 0.32 / 0.52 | +0.05 | 0.58 / 3.7 | 0.18 | 0.16 |
| 213105 (N frames 207) | raw | 0.35 | False | 0.81 / 1.46 | +0.12 | 0.82 / 3.8 | 0.37 | n/a |
| 213105 (N frames 207) | refined | 0.28 | False | 1.13 / 1.70 | +0.14 | 0.80 / 3.8 | 0.27 | 0.60 |

Support height under each item at its centre, mm above the fused ungated table plane (N = 1 item centre each):

| scan | poses | item | gravity-horizontal plane | gate-selected plane | local ring (const) | ring status | rim-normal tilt shift across the item radius | fit-vs-gravity shift across the radius |
|---|---|---|---|---|---|---|---|---|
| 212836 | raw | kiwi | -1.21 | -0.00 | 9.7 | fallback:ring spread 8.7 mm | 1.03 | 0.42 |
| 212836 | raw | sweet potato | -0.93 | -0.00 | 15.3 | fallback:ring spread 8.2 mm | 1.69 | 0.69 |
| 212836 | refined | kiwi | -0.13 | -0.00 | 8.5 | fallback:views disagree 2.2 mm | 0.13 | 0.10 |
| 212836 | refined | sweet potato | +0.07 | -0.00 | 10.2 | fallback:ring spread 4.7 mm | 0.22 | 0.16 |
| 213105 | raw | sweet potato | +0.01 | -0.00 | 4.7 | ok | n/a | 0.31 |
| 213105 | raw | kiwi | +0.52 | -0.00 | 4.0 | ok | n/a | 0.19 |
| 213105 | refined | sweet potato | +0.08 | -0.00 | 5.3 | ok | 0.43 | 0.25 |
| 213105 | refined | kiwi | +0.48 | -0.00 | 4.4 | ok | 0.26 | 0.15 |

Reading (N = 2 scans, 4 item centres):
* **Up error.** The fused table normal is 0.79 / 0.35 deg from ARKit +Y with the raw poses and 0.18 / 0.28 deg after refinement. With no ground truth for "true up" this is an upper bound on the frame's up error if the table is level, so ARKit's gravity frame is within about 0.8 deg here, against about 2 deg (quoted) in the simulator. The shipped refinement does not worsen it (it uses +Y only inside a 2 deg gate that never fired).
* **Gate.** The 2-deg gravity fallback fired in 0 of 70 pipeline runs (34 base: tilt 0.12-0.40 deg; 6 each of `nosl`, `maskev`, `dish_a_p70`, `dish_s`: 0.14-0.37 deg; 6 `norefine`: 0.35-0.90 deg; 6 `noup` have no gate). The mechanism "refined frame rotated by about 2 deg, correct fit looks tilted, a horizontal plane is cut through a tilted table" is therefore **not active** on these real captures. With `up_hint=None` (no gravity at all, tag `noup`) the volumes are identical to base to 0.1 mL at all frames and within 1.1 % at 48 frames (T5, N = 12 matched runs: mean delta -0.13 %, SD 0.70 %).
* **Per-frame consistency.** Table height at the item centre across frames: with raw poses SD 6.9 mm and range 22.5 mm in the plate scan (the ARKit translation drift that REAL_AND_DEFAULTS.md quoted), 0.8 mm in the towel scan; after refinement 0.58 / 0.80 mm. Table-normal trend along the scan is -0.23 to +0.14 deg per 100 frames (no systematic rotation drift). Per-frame normals scatter (median 0.3-1.1 deg after refinement, p90 up to 1.7 deg) because a single frame sees a small patch; the fused value is the better estimate.
* **Support under the food for the three surfaces** (mm above the fused fitted plane, item centres): the gravity-horizontal plane is -1.2 to +0.5 mm, the gate-selected plane is the fit itself (0 by definition, the gate did not fire); the rim-normal plane shifts the support across the item radius by <= 1.7 mm (raw poses, N = 2 item centres with a rim estimate) and <= 0.43 mm (refined, N = 4); the plane-fit-versus-gravity shift across the radius is <= 0.7 mm. Even if the gate had fired, the volume effect of the 1.2 mm gravity-plane offset is about 1.2 mm x footprint (33 cm2) = 4 mL on the kiwi (4 %), less with refined poses. The dish-centre height error of the simulation is therefore not seen at a size that matters; what changes the support by millimetres is the **lift** (local ring 8.5-10.2 mm on the plate, 4.4-5.3 mm on the towel), which the adopted `dish_surface=flat` step already estimates (6.3 / 5.4 mm; 5.0 / 5.0 mm).
* **Ring support-local on the plate scan falls back** (status `fallback: ring spread 8.7 / 8.2 mm` raw, `views disagree 2.2 mm` / `ring spread 4.7 mm` refined; towel scan: `ok`). In the adopted configuration `support_local` and `dish_surface=flat` coexist and base equals `nosl` bit for bit at all frames (T5: delta +0.0 mL in all four pairs), i.e. the ring support has **no effect** in the shipped default on these scans; the effective lift correction is the flat dish step.
* **Caveats.** (i) Two scans, one device, one session; the table was assumed level (no spirit level), so 0.18-0.79 deg also contains the table's own tilt and plane-fit error. (ii) The third real scan (20261002) has no images; its stored fused cloud (96,609 points, fused from the raw ARKit poses of that session) gives a table normal 0.74 deg (coarse RANSAC, 25,105 inliers) and 0.69 deg (lowest 2 cm band, 25,292 inliers) from +Y, in line with the raw-pose values of the two imaged scans (0.79 / 0.35 deg; `results/realcheck/plytilt.json`, N = 1 cloud). (iii) Whether real ARKit rotation drift could reach 2 deg in a long handheld scan is not excluded by 19 s and 14 s scans.

### 3(b) Frozen dish-fit arm vs the adopted support surface

Run: `eval.realcheck_run --dish-arm a_p70` (the arm pre-declared as `a_pXX`, percentile 70, handed to run_meal through `dish_fn`) and `--dish-arm s` (the stock fit through the same hook, control); frames n = 48 (2 phases) and all; rows in T5 (tags `dish_a_p70`, `dish_s`).

* The hook control `dish_s` reproduces base to within 1.1 % in every cell (N = 12 matched runs: mean delta -0.54 %, SD 0.75 %; plate scan at all frames -0.7 / -0.5 %, because the hook always uses the curved form of the stock fit, towel scan +0.0 / -0.1 %).
* **Plate scan (white dish, N = 1 plate):** the arm found no clean rim circle (log: `axis: no clean rim circle (R 68 mm, mad 11.0 mm, arc 12/12)`), fell back to the stock surface, and the volumes equal the hook control (both 98.1 / 256.8 mL at all frames) and the base ones within 1.0 % (kiwi 98.8, sweet potato 258.0 mL). So on the only real plate the arm cannot be compared: it did not produce a different surface (0 of 1 plate scans fitted).
* **Paper-towel scan (not a dish):** the arm fitted a surface of revolution with a rim at 17.9 mm height, radius 70.3 mm, rim MAD 3.0 mm, 8 of 12 sectors, 25 radial bins, isotonic profile. The support under the food is raised by about 2.1 mm (kiwi: 7.0 mL / 32.8 cm2 = 2.1 mm) and 2.3 mm (sweet potato: 15.7 mL / 67.6 cm2 = 2.3 mm), the volumes fall 7.8 % and 6.3 % (kiwi 83.0 vs 90.0 mL, sweet potato 233.0 vs 248.7 mL, all frames, N = 1) and end at -8.3 % / -7.5 % from the handbook-density truth, against -0.5 % / -1.3 % for the adopted surface. The towel has creases and a slightly raised border; the arm's rim detector accepts them. (The difference is larger than the 1 % run-to-run CV but the truth is a handbook quotient: this is evidence that the arm *changes* the result on a non-dish, not that the adopted value is right.)
* Surface difference under the food: stock-vs-arm 0.0 mm (plate; same surface), 2.1-2.3 mm (towel); stock flat step 6.3 / 5.4 mm (plate), 5.0 / 5.0 mm (towel; identical values for both items suggest a lower bound in the flat model, not checked).
* Verdict: the real-scan evidence does not support adopting the arm and shows a failure mode (non-dish surface read as a dish). N = 2 scans; the simulated gain cannot be confirmed or refuted on a plate until a real plate is fitted.

### 3(c) Pose / depth arms and COLMAP SfM

Setup (`eval.realcheck_posearms`, N = 2 scans, one 48-frame subset each, phase 0): R0 = the shipped in-run refinement run explicitly (accepted in both scans); arms of the posefix harness registry run from R0 (a_icp, e_dn, b_pg; the arm modules `posefix_arm_{dn,pg,col,bias}.py` are uncommitted work of another agent, the exact files are listed by md5 in `results/realcheck/posefix_md5.txt`) and g1 (table-ring level, `posefix_arm_level` without the GT-only g3). `E` = exported ARKit poses, in-run refinement OFF. Label-free consistency by `posefix_consist.consistency` on 24 of the frames, volume by `run_meal(poses="refined", pose_refine=False)`. `c_col` and `e_bias` were not run (not importable in the deployed tree or not needed for the question).

### T7. Pose / depth arms on the real scans (N = 1 frame subset of 48 per scan, phase 0; label-free consistency of 24 of them; volume = run_meal with those poses, raw mL)

| scan | arm | ICP translation correction median mm | ICP rotation median deg | table-normal RMS deg | table-height SD mm | kiwi mL | sweet potato mL | kiwi delta vs R0 % | sweet potato delta vs R0 % |
|---|---|---|---|---|---|---|---|---|---|
| 212836 | E | 3.29 | 0.302 | 0.81 | 7.36 | 89.9 | 223.6 | -8.4 | -14.6 |
| 212836 | R0 | 1.43 | 0.105 | 0.37 | 0.42 | 98.1 | 261.7 | +0.0 | +0.0 |
| 212836 | a_icp | 1.50 | 0.078 | 0.38 | 0.53 | 96.8 | 263.1 | -1.3 | +0.6 |
| 212836 | e_dn | 0.69 | 0.058 | 0.37 | 0.44 | 100.5 | 266.0 | +2.4 | +1.6 |
| 212836 | b_pg | 0.88 | 0.122 | 0.34 | 0.38 | 102.3 | 264.2 | +4.2 | +1.0 |
| 212836 | g1 | 1.48 | 0.116 | 0.40 | 0.57 | 97.3 | 259.6 | -0.8 | -0.8 |
| 213105 | E | 2.58 | 0.155 | 0.82 | 1.07 | 79.9 | 226.9 | -12.6 | -9.2 |
| 213105 | R0 | 0.94 | 0.072 | 0.84 | 0.79 | 91.4 | 249.9 | +0.0 | +0.0 |
| 213105 | a_icp | 1.18 | 0.040 | 0.86 | 0.60 | 90.7 | 251.4 | -0.8 | +0.6 |
| 213105 | e_dn | 0.43 | 0.025 | 0.76 | 0.67 | 92.2 | 250.5 | +0.8 | +0.2 |
| 213105 | b_pg | 0.81 | 0.057 | 0.88 | 0.76 | 93.0 | 253.7 | +1.8 | +1.5 |
| 213105 | g1 | 1.05 | 0.075 | 0.83 | 0.52 | 91.3 | 250.3 | -0.1 | +0.1 |

Reading (N = 24 frames per consistency record, 1 subset per scan, 4 scan-item volumes per arm): (1) the shipped refinement is what matters: E -> R0 reduces the leave-one-out ICP translation correction from 3.29 to 1.43 mm (plate) and 2.58 to 0.94 mm (towel), the table-height SD from 7.36 to 0.42 mm (plate) and 1.07 to 0.79 mm (towel), and moves volume by +9.1 / +17.0 % (plate scan: kiwi 89.9 -> 98.1, sweet potato 223.6 -> 261.7 mL) and +14.4 / +10.1 % (towel scan). (2) Arms on top of R0 change the leave-one-out ICP translation by -0.74 to +0.24 mm (`e_dn` -0.74 / -0.51 mm and `b_pg` -0.55 / -0.13 mm lower; `e_dn`'s lower residual is a smoothing artefact by construction; `a_icp` +0.07 / +0.24 and `g1` +0.05 / +0.11 mm higher) and move volume by -1.3 to +4.2 % (kiwi) and -0.8 to +1.6 % (sweet potato), within about 3x the 1 % phase CV: no detectable benefit or harm (N = 4 volumes per arm). (3) The table-normal RMS (0.34-0.88 deg) improves by at most 0.03 deg (plate scan, `b_pg`) and 0.08 deg (towel scan, `e_dn`) over R0.

COLMAP SfM (`eval.realcheck_sfm`, `mvsgeo_sfm.process`, CPU SIFT, exhaustive matching, 48 frames per scan, 2 frame subsets (phases 0 and 1) per scan, N = 4 SfM runs x 2 arms; the volume runs log the gravity gate):

### T8. COLMAP SfM on real food frames (N = 48 frames per scan, 1 subset per scan; CPU SIFT, exhaustive matching)

| scan / phase | arm | registered | pairs verified / possible | mean reprojection px | variant | centre residual to ARKit mm: median / p90 | rotation diff to ARKit deg: median / p90 | kiwi mL | sweet potato mL | gravity gate fired |
|---|---|---|---|---|---|---|---|---|---|---|
| 212836 / p0 | free | 48 | 928 / 1128 | 1.15 | centres | 3.2 / 7.4 | 3.21 / 3.78 | 107.3 | 292.1 | True |
| 212836 / p0 | free | 48 | 928 / 1128 | 1.15 | ls | 3.2 / 7.3 | 3.21 / 3.78 | 107.7 | 294.0 | True |
| 212836 / p0 | free | 48 | 928 / 1128 | 1.15 | lsl | 16.9 / 19.4 | 0.80 / 1.14 | 95.7 | 257.0 | False |
| 212836 / p0 | free | 48 | 928 / 1128 | 1.15 | rotations | 5.1 / 11.0 | 0.75 / 1.15 | 96.1 | 249.9 | False |
| 212836 / p0 | prior | 48 | 928 / 1128 | 0.83 | centres | 2.2 / 5.5 | 2.30 / 2.72 | 100.8 | 262.2 | False |
| 212836 / p0 | prior | 48 | 928 / 1128 | 0.83 | ls | 2.2 / 5.5 | 2.30 / 2.72 | 101.0 | 262.3 | False |
| 212836 / p0 | prior | 48 | 928 / 1128 | 0.83 | lsl | 11.3 / 12.8 | 1.01 / 1.36 | 99.8 | 267.4 | False |
| 212836 / p0 | prior | 48 | 928 / 1128 | 0.83 | rotations | 3.5 / 7.4 | 0.65 / 1.04 | 99.0 | 266.0 | False |
| 212836 / p1 | free | 48 | 939 / 1128 | 1.15 | centres | 3.3 / 7.1 | 3.21 / 3.83 | 109.0 | 291.5 | True |
| 212836 / p1 | free | 48 | 939 / 1128 | 1.15 | ls | 3.4 / 7.2 | 3.21 / 3.83 | 110.2 | 295.0 | True |
| 212836 / p1 | free | 48 | 939 / 1128 | 1.15 | lsl | 16.9 / 19.1 | 0.84 / 1.15 | 97.7 | 261.6 | False |
| 212836 / p1 | free | 48 | 939 / 1128 | 1.15 | rotations | 5.1 / 11.0 | 0.77 / 1.17 | 96.6 | 255.2 | False |
| 212836 / p1 | prior | 48 | 939 / 1128 | 0.87 | centres | 2.3 / 5.3 | 2.20 / 2.60 | 99.9 | 266.1 | False |
| 212836 / p1 | prior | 48 | 939 / 1128 | 0.87 | ls | 2.3 / 5.2 | 2.20 / 2.60 | 100.1 | 264.1 | False |
| 212836 / p1 | prior | 48 | 939 / 1128 | 0.87 | lsl | 9.5 / 11.1 | 1.19 / 1.61 | 100.0 | 266.6 | False |
| 212836 / p1 | prior | 48 | 939 / 1128 | 0.87 | rotations | 3.1 / 8.3 | 0.63 / 1.02 | 101.7 | 263.3 | False |
| 213105 / p0 | free | 48 | 1086 / 1128 | 0.96 | centres | 1.5 / 2.3 | 0.66 / 0.87 | 86.4 | 242.3 | False |
| 213105 / p0 | free | 48 | 1086 / 1128 | 0.96 | ls | 2.3 / 3.6 | 0.66 / 0.87 | 92.2 | 252.8 | False |
| 213105 / p0 | free | 48 | 1086 / 1128 | 0.96 | lsl | 3.7 / 5.0 | 0.42 / 1.11 | 91.9 | 252.6 | False |
| 213105 / p0 | free | 48 | 1086 / 1128 | 0.96 | rotations | 1.5 / 2.5 | 0.40 / 0.93 | 86.5 | 242.5 | False |
| 213105 / p0 | prior | 48 | 1086 / 1128 | degenerate | centres | 0.9 / 2.2 | 0.65 / 1.36 | 86.6 | 241.8 | False |
| 213105 / p0 | prior | 48 | 1086 / 1128 | degenerate | ls | 1.6 / 3.7 | 0.65 / 1.36 | 92.5 | 249.0 | False |
| 213105 / p0 | prior | 48 | 1086 / 1128 | degenerate | lsl | 13.0 / 14.9 | 1.63 / 1.90 | 92.2 | 246.7 | False |
| 213105 / p0 | prior | 48 | 1086 / 1128 | degenerate | rotations | 0.9 / 2.0 | 0.34 / 0.67 | 86.4 | 236.3 | False |
| 213105 / p1 | free | 48 | 1108 / 1128 | 0.97 | centres | 1.4 / 2.3 | 0.55 / 0.78 | 86.7 | 237.7 | False |
| 213105 / p1 | free | 48 | 1108 / 1128 | 0.97 | ls | 2.5 / 3.3 | 0.55 / 0.78 | 92.0 | 247.0 | False |
| 213105 / p1 | free | 48 | 1108 / 1128 | 0.97 | lsl | 3.0 / 3.7 | 0.43 / 0.91 | 92.2 | 250.6 | False |
| 213105 / p1 | free | 48 | 1108 / 1128 | 0.97 | rotations | 1.5 / 2.4 | 0.40 / 0.72 | 86.8 | 239.5 | False |
| 213105 / p1 | prior | 48 | 1108 / 1128 | 0.74 | centres | 1.0 / 1.6 | 0.35 / 0.88 | 87.8 | 240.5 | False |
| 213105 / p1 | prior | 48 | 1108 / 1128 | 0.74 | ls | 1.5 / 3.1 | 0.35 / 0.88 | 91.6 | 248.2 | False |
| 213105 / p1 | prior | 48 | 1108 / 1128 | 0.74 | lsl | 6.4 / 8.0 | 0.87 / 1.08 | 91.7 | 246.8 | False |
| 213105 / p1 | prior | 48 | 1108 / 1128 | 0.74 | rotations | 1.0 / 1.7 | 0.33 / 0.59 | 87.7 | 239.3 | False |

Reading (N = 4 SfM runs, 2 scans x 2 phases): SfM **works on real food texture** here: 48 of 48 frames registered for the prior-triangulation arm and for the free mapper in all four runs, 82-83 % (plate) and 96-98 % (towel) of pairs geometrically verified, median 62-67 inlier matches, free-mapper mean reprojection 0.96-1.15 px (the prior arm's mean reprojection for towel phase 0 is a numerically degenerate 6e149 and is not used). Poses agree with ARKit to 0.9-3.4 mm (centre-aligned) and 0.33-0.77 deg (rotation-aligned) in the median; the larger "rotation difference to ARKit" of the centre-aligned plate-scan variants (2.2-3.2 deg) is a gauge effect of aligning a single orbit by camera centres only, not a pose error. Three things matter for volume: (i) the centre-alignment scale is 0.0-0.2 % (plate) and 1.8-2.0 % (towel, phase 0) off the LiDAR scale, about 6 % of volume (towel scan, phase 0: `centres` 86.4 / 242.3 mL vs `ls` 92.2 / 252.8 mL); (ii) **the simulated gate mechanism reproduces with SfM poses**: in the plate scan the free-mapper `centres` and `ls` poses put the table 2.87 deg from +Y (above the 2 deg gate); the gate fired in both phases (2 of 2 frame subsets, tilt 2.87 deg at phase 0) and the volumes are 107.3 / 292.1 and 109.0 / 291.5 mL (`centres`) against 98.1 / 261.7 mL for R0 at phase 0 (+9 / +12 %); the levelled variant (`lsl`, table made horizontal) and the rotation-aligned variant do not fire the gate (tilt 0.11-0.26 deg) and give 95.7-97.7 / 249.9-261.6 mL. No other SfM variant fired the gate (0 of 28 other variant runs); (iii) apart from that, SfM-pose volumes lie between -5.5 % and +3 % of R0 at phase 0 (N = 24 non-gate variant volumes; the towel-scan variants are 3-6 % low because of the scale), so SfM refinement of ARKit poses is feasible but gives no gain over R0 on these scans, and its frame must be levelled before the volume stage.

### 3(d) More views

See T3 (section 2.2): CV about 1 % at 48 and 96 frames, subset mean within 0.8-1.1 % of the full-frame run, 4.0 % at 12 frames. The two real scans have 292 and 207 frames at about 15 frames per second (median step 0.88 and 0.43 deg); 48 evenly spaced frames reproduce the full-frame volume within 1 %. N = 2 scans, 4 scan-item pairs; this says nothing about orbits with a hole or about occluded items (the towel scan has a 147 deg azimuth hole and shows the same precision).

### 3(e) SAM 3 name prompts and heatmap-style name assignment

Run (`eval.realcheck_gpu sam`, GPU job 35545140, then `eval.realcheck_gpu heat` on CPU): SAM 3 (stock, min score 0.05, image side 1008) with the prompts food, kiwi, sweet potato, kiwi fruit, potato, fruit, vegetable, plate, bowl on 48 evenly spaced frames of each scan; the two items are the stored instances of the original real run (ids mapped to kiwi / sweet potato and checked on `viz/summary.png`). This is a simplified, 2D version of the heatmap name assignment (`heat_*` needs a GT-mask manifest and the nightgen layout): evidence of name k for item i = share of the item's pixels covered by the prompt-k detections above score t, averaged over the frames; assignment by argmax and by the optimal one-to-one assignment. Not the `heat_name` code and not a fused-cloud heat field.

### T9. Name prompts on the real frames (48 evenly spaced frames per scan, N = 2 scans x 2 items; coverage = share of the item's pixels inside the union of the prompt's detections with score >= t, mean over frames)

| scan | t | item | covered by 'kiwi' | covered by 'sweet potato' | covered by 'potato' | covered by 'kiwi fruit' | frames 'kiwi' / 'sweet potato' / 'potato' prompt fired (of 48) | argmax name | optimal assignment |
|---|---|---|---|---|---|---|---|---|---|
| 212836 | 0.3 | kiwi | 0.75 | 0.00 | 0.85 | 0.29 | 36 / 45 / 46 | kiwi | kiwi |
| 212836 | 0.3 | sweet potato | 0.42 | 0.94 | 0.96 | 0.12 | 36 / 45 / 46 | sweet potato | sweet potato |
| 212836 | 0.5 | kiwi | 0.58 | 0.00 | 0.40 | 0.19 | 28 / 34 / 39 | kiwi | kiwi |
| 212836 | 0.5 | sweet potato | 0.02 | 0.71 | 0.81 | 0.02 | 28 / 34 / 39 | sweet potato | sweet potato |
| 213105 | 0.3 | kiwi | 0.83 | 0.00 | 0.96 | 0.37 | 40 / 42 / 47 | kiwi | kiwi |
| 213105 | 0.3 | sweet potato | 0.46 | 0.87 | 0.98 | 0.25 | 40 / 42 / 47 | sweet potato | sweet potato |
| 213105 | 0.5 | kiwi | 0.60 | 0.00 | 0.62 | 0.27 | 29 / 37 / 45 | kiwi | kiwi |
| 213105 | 0.5 | sweet potato | 0.15 | 0.77 | 0.94 | 0.12 | 29 / 37 / 45 | sweet potato | sweet potato |

Reading (N = 4 item-scan cells, 48 frames each): (i) the `sweet potato` prompt never covers the kiwi (0.00 in both scans at both thresholds) and covers its own item 0.71-0.94; the `kiwi` prompt covers the kiwi 0.58-0.83 and the sweet potato **0.42 / 0.46 at score 0.3 but 0.02 / 0.15 at 0.5**: a name prompt does fire on the neighbouring food at a permissive threshold, mostly on the part of the neighbour that looks like it; (ii) the `potato` prompt covers the sweet potato 0.81-0.98 and also the kiwi 0.85-0.96 / 0.40-0.62: a category-level prompt does not separate the two, so name prompts must be specific; (iii) with the specific names the argmax and the optimal assignment are right in all 4 cells, i.e. on a two-item plate with two different foods the name assignment works, and the cross-fire (up to 0.46) never exceeds the item's own coverage (0.71-0.94). Not tested: touching items of similar appearance, more than two items, the full heat field. Mask quality: the `food` prompt covers 0.999 of both items in all frames.

### 3(f) VLM naming of the two real foods

Run: Qwen3-VL-8B-Instruct served by vLLM, temperature 0 (`eval.realcheck_gpu name`, GPU job 35545140: adopted scan-level namer N0, run_meal's footprint-crop path RM with 6 frame-set repeats, an ad-hoc per-instance arm INST; and `eval.realcheck_bundle` + `eval.cropname_run`, GPU job 35588549: the frozen crop-naming configuration of `docs/CROP_NAMING.md`, 4 views per instance chosen by area x sharpness with 40 deg azimuth separation, dimmed rendering at 896 px, open name O-dim-j / O-dim-sc, then closed choice C-dim-a30 from 30 table labels shortlisted by bge-large retrieval from the open names, vocabulary file of the study; plain rendering as a control). Instances are the stored real SAM 3 masks (kiwi, sweet potato per scan). Scored by strict exact name (lower-case, singularised).

### T10. VLM naming of the two real foods (Qwen3-VL-8B, temperature 0; items scored = kiwi and sweet potato in each of 2 scans, N = 4 unless stated)

| arm | what | N scored | right (strict exact) | accuracy % |
|---|---|---|---|---|
| N0 | adopted scan-level namer, 2 full frames, list of names (item right if its name is in the list); 2 runs | 4 | 4 | 100 |
| RM | run_meal path: crops of the 3D footprint, 3 frames, majority vote, 6 frame-set repeats x 2 scans = 12 runs | 24 | 24 | 100 |
| crops_dim:O-dim-j | per-instance crops, 4 views, 896 px | 4 | 4 | 100 |
| crops_dim:O-dim-sc | per-instance crops, 4 views, 896 px | 4 | 4 | 100 |
| crops_dim:C-dim-a10 | per-instance crops, 4 views, 896 px | 4 | 2 | 50 |
| crops_dim:C-dim-a30 | per-instance crops, 4 views, 896 px | 4 | 2 | 50 |
| crops_dim:C-dim-b | per-instance crops, 4 views, 896 px | 4 | 4 | 100 |
| crops_plain:O-plain-j | per-instance crops, 4 views, 896 px | 4 | 4 | 100 |
| crops_plain:C-plain-a30 | per-instance crops, 4 views, 896 px | 4 | 2 | 50 |

Per-item answers (`results/realcheck/naming_summary.json`): N0 and RM return both names in both scans (12 RM repeats, always right, no extra wrong name); O-dim-j, O-dim-sc and the scene-list closed arm (C-dim-b) name all four items exactly; C-dim-a30 / a10 / c name the sweet potato `sweet potato` and the kiwi `kiwifruit` in both scans (the closed list held `kiwi` too, the shortlist contained the true name in 4 of 4 cases, and the model preferred the table synonym). The INST arm of job 35545140 used the multi-item scan-level prompt on single-item crops and therefore also appended the neighbouring food as a second name for the sweet potato crops (`sweet potato, kiwi`); it is not the frozen configuration and is not scored.

Real photos against the render numbers (quoted from `docs/CROP_NAMING.md` / `docs/KCAL_E2E_BASELINE.md`, Qwen3-VL-8B; render items are 3-5 per plate over 52 categories with look-alikes):

| | items N | adopted scan-level namer, exact | frozen crops, open (O-dim-j), exact | frozen crops, closed a30, exact |
|---|---|---|---|---|
| renders, 69 scenes (KCAL_E2E_BASELINE) | 223 | 23.3 % | - | - |
| renders, TEST 29 scenes (quoted) | 101 | 10.9 % [5.7, 16.8] | 22.8 % [13.0, 32.7] | 35.6 % [25.0, 46.7] |
| renders, DEV 40 scenes (quoted) | 122 | 35.2 % [24.8, 46.6] | 41.8 % [31.7, 52.1] | 41.0 % [30.5, 51.7] |
| **real photos, 2 scans** | **4** | **100 % (4 of 4; item counted when its name is in the answer list)** | **100 % (4 of 4)** | **50 % strict (2 of 4), 100 % by meaning (kiwi = kiwifruit)** |

The real result is much higher than any render number, but (i) N = 4 items (a 4 of 4 result has a 95 % lower confidence bound of about 40 % by the exact binomial), (ii) two common, visually distinct whole foods on a white plate or a towel, no look-alikes, so the renders are the harder test; (iii) the scan-level answer is a list of names and is scored as set recall (the render protocol scores names on instances), so N0 is not scored the same way as the render numbers; (iv) the closed-list arm lost points only to a label synonym. The render figure of 23 % therefore does not transfer as a real-photo estimate in either direction; a real validation needs 24+ items of 8+ foods (section 6).

### 3(g) Density and calories of the two foods

From the base runs, all frames (N = 4 scan-item pairs; `results/realcheck/tables_runs.csv`):
* The adopted rule classifies both names as `single` (kind source `name`) and uses material densities 1.0 (kiwi) and 1.1 g/mL (sweet potato) times the carved volume: mass ratio to weighed 1.04 / 1.05 (plate) and 0.95 / 1.01 (towel). Calories from the local table (`nutrition_local.csv`: kiwi 61 kcal/100 g, sweet potato (raw) 86 kcal/100 g): from the raw volumes the two-item total is 304.4 kcal (plate scan; kiwi 60.3, sweet potato 244.1) and 290.2 kcal (towel scan; 54.9 + 235.3) against 290.2 kcal (58.0 + 232.2) from the same table at the weighed masses, i.e. +4.9 % and 0.0 % (N = 2 scan totals); with the learned correction ON the totals are 206.3 and 231.6 kcal (-28.9 % and -20.2 %). The reference is the table applied to the weighed mass, not a measured kcal, and the table row (raw sweet potato) may not be the cooked food on the plate.
* If the same items were priced by the bulk `pieces` table instead (kiwi 0.761, sweet potato 0.845 g/mL times the envelope volume) the mass would be 0.92 / 0.92 (plate) and 0.77 / 0.81 (towel) of the weighed mass (median 0.86, N = 4): the Foodkit direction (under-prediction by the bulk table, quoted median 0.58) is reproduced but weaker, because these are whole items with a material density available. The old stored run priced the sweet potato as `pile` with 0.613 g/mL (176 g vs 270 g weighed, -35 %, N = 1, quoted from `results/real_meals/20261017_212836_scan/result.json`); that mis-kinding came from the fuzzy name table and is not present in the adopted runs.
* Generator's table: the simulator's per-item density table was not re-read for this check (not compared; no claim).

## 4. What each result can and cannot support

* Supports: the absence of the gravity-gate mechanism on three real ARKit scans (two with a full pipeline run, one cloud); that the gate mechanism does appear when the poses come from COLMAP (plate scan, 2 of 2 phases); the size of the real support lift; that the shipped pipeline is within a few percent of the handbook-density volumes on this one meal; that frame count beyond about 48 does not reduce the frame-subset spread; that SfM runs on real food frames; that the learned correction is harmful on these items.
* Does not support: any accuracy claim (N = 2 scans, 4 scan-item pairs, handbook-density truth, volume not measured); any claim about other foods, plates, bowls, lighting, phones; any claim about a gain of an arm smaller than about 4 % (the run-to-run CV is about 1 % but the between-scan SD is about 5 %).

## 5. Cannot conclude (explicit list)

1. Whether the simulated pose-drift model is quantitatively right: the real up-direction check bounds the frame error from above only if the tables were level (not measured).
2. Whether the gate would fire on longer, handheld, lower-elevation or less textured scans (N = 2, 14-19 s, 51-86 deg elevation, one device).
3. Whether the dish-fit arm helps on a real plate (it did not fit the only plate; 0 of 1).
4. Whether any pose or depth arm helps on real data: effects of -1.3 to +4.2 % at N = 4 volumes are inside the noise.
5. Real accuracy of the pipeline, including the +9.2 % kiwi on the plate (the truth volume is mass over a handbook density; kiwi density can be 0.95-1.05 g/mL, i.e. +-5 % of truth by itself).
6. Whether the learned correction is wrong in general or only for whole single items (it applied to both scans because each has two items; the real scans have no case where it should help).
7. Real-photo naming accuracy in general: N = 4 items of 2 distinct foods; the 100 % says nothing about look-alikes, mixed dishes or uncommon foods, and the scan-level and per-instance protocols are scored differently from the render protocol.
8. Anything about the 8 older captures: they are not on disk.
9. Whether the 5-8 % between-scan difference of the same items comes from support, geometry coverage or noise: the two scans differ in many ways at once.

## 6. Minimal real validation capture protocol (step 4)

Sizing inputs (`eval.realcheck_sizing`, `results/realcheck/sizing.json`; every s is an estimate from at most 12 numbers, the table also gives the answer for s x 1.5): signed volume error SD 4.8 % (N = 4 scan-item pairs; the mean +2.4 %); between-scan SD of the same item 5.0 % (N = 2 differences); frame-subset CV about 1 %; paired SD of variant-minus-base deltas 2.8 % (mean of the `maskev` and `dish_a_p70` SDs, 12 matched runs each).

| goal | statistic | needed N (items) at s / s x 1.5 |
|---|---|---|
| mean signed bias with 95 % CI half-width 5 % / 3 % / 2 % / 1 % | 4.8 % SD | 6 / 13 / 25 / 90 items; with s x 1.5: 11 / 25 / 52 / 199 |
| paired difference between two pipeline variants, power 80 %, alpha 0.05, effect 5 % / 3 % / 2 % / 1 % | paired SD 2.8 % | 5 / 9 / 18 / 64 items; with s x 1.5: 8 / 18 / 37 / 142 |
| precision of one item's volume between independent scans, half-width 3 % / 2 % / 1 % of the between-scan SD | 5.0 % | 14 / 27 / 98 scan pairs (not recommended: repeat each item only 3 times and use the frame CV) |

Recommended capture (one session, about 3 hours, 24 items on 12 plates, 3 repeats each = 36 scans; 36 more for the up-direction block):

1. **Items and plates.** 12 plates: 4 flat white dinner plates, 4 bowls (one dark, one glossy), 2 paper towels or trays, 2 empty-plate controls. 24 items, at least 8 different foods (include a thin item, a pile, a leafy item, a bright and a dark item), 2 items per plate touching or 1 cm apart. Rationale: 24 items give a mean-bias CI half-width of about 2-3 % and detect a paired 3 % effect (9 items needed, the rest covers strata); the CI must be computed with scene-clustered bootstrap over plates.
2. **What to weigh.** Kitchen scale 0.1 g: weigh every item separately (incremental weighing as in `docs/collection_protocol.md`, tare the plate first), re-weigh at the end (evaporation) and record both. Record plate type, diameter, rim height (ruler), and the surface (table, towel).
3. **Volume by water displacement** (the truth the real data lack): 500-1000 mL graduated cylinder with 1 mL resolution (or a scale-on-water Archimedes method with a 0.1 g scale: a submerged item raises the scale by its volume x 1 g/mL), water at room temperature, items in a thin zip bag with the air pressed out or coated with cling film for absorbent food; 3 readings per item, report the SD. A reading of +-1 mL is 1.1 % of a 90 mL kiwi and 0.4 % of a 252 mL sweet potato, i.e. at or below the 1 % frame CV; for items under 60 mL use the Archimedes balance (0.1 g).
4. **How to scan (rear LiDAR).** Distance 25-35 cm (the towel scan at 36-43 cm and the plate scan at 21-30 cm both worked; below 20 cm the LiDAR bias grows, `collection_protocol.md`), one full 360 deg orbit with no azimuth gap above 30 deg (the towel scan had a 147 deg hole), elevation 45-70 deg with a second pass at 25-40 deg to see side walls (no scan so far went below 51 deg), 20-40 s, at least 96 frames (48 evenly spaced frames already give the full-frame volume within 1 %; 96 leaves margin), tracking `normal` before pressing record. 3 repeat scans of each plate, re-lifting the phone between repeats (not the same orbit replayed), different start azimuth each time.
5. **Front TrueDepth mode** (`docs/TRUEDEPTH_CAPTURE.md`, never compiled or run so far): capture the same 12 plates once each in the new AVFoundation mode (no poses; poses come from offline depth odometry). Before relying on it, scan the empty-plate control and one calibration object (soda can, 355 mL) in both modes and compare the table-plane noise and the can volume. This also needs the app to build in Xcode first.
6. **Up-direction block (the most informative single block).** Put a digital level (0.1 deg) or a spirit-level-checked table surface under the plate; record the table tilt. 6 empty-plate scans on the level table, 6 with a wedge that tilts the table by 2 deg and 6 by 4 deg (the wedge sets the true up), orbit as above. Detect a 1 deg bias in the table-normal vs +Y angle with SD 0.3 deg: 3 scans per condition suffice; use 6. If the tilted scans do not trigger the 2 deg gate with the correct plane, the gate is never needed; if they do, the question of the gate in real use is answered, not argued.
7. **Repeats and analysis.** Use `eval.realcheck_run` (frame subsets) and `eval.realcheck_report` unchanged on the new scans: each hypothesis below gets a pre-registered effect size and the paired design above.

Hypotheses and what would confirm / refute (all on the 36-scan set unless stated):
* H1 gravity gate never fires on real ARKit data: refute if > 5 % of the scans (> 2 of 36) fire or if the fused table normal is more than 1 deg from the level reading.
* H2 the shipped pipeline has a real mean bias below 3 %: confirm if the clustered 95 % CI of the signed error lies within +-3 % (needs about 13-25 items).
* H3 the learned correction hurts on real items: paired difference of absolute error with the correction ON vs OFF (the effect here was 22 points, needs 5 items).
* H4 the dish-fit arm helps on plates and hurts on towels: stratified paired comparison, 4 plates + 4 bowls vs 2 towels; effect 3 % needs 9 items, so pool all dishes.
* H5 pose arms (ICP, pose graph, denoise, level) give no gain: needs a paired SD of 2.8 % to exclude a 3 % gain at 9 items.
* H6 frames: 48 frames match the full volume within 1 % (use the same grid of phases).

## 7. Rerun commands

Code: `pipeline/eval/realcheck_{inventory,run,agg,gravity,posearms,sfm,gpu,plytilt,report,sizing}.py`, cluster scripts `scripts/bouchet/realcheck_{sync.sh,job.sbatch,gpu.sbatch}`. Cluster: `P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36`, `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`. All jobs `realcheck_*`, partition `day` (CPU) except `realcheck_gpu`.

```
# local: inventory (numpy only, from frames.jsonl)
cd pipeline && python3 -m eval.realcheck_inventory /home/nate/Thesis/lidarsim_data/real2/20261017_212836_scan /home/nate/Thesis/lidarsim_data/real2/20261017_213105_scan <dir with 20261002 frames.jsonl + meta.json> --out ../results/realcheck/inventory.json
# deploy (prints the code dir; uses the working tree's realcheck_* and posefix_arm_* files)
bash scripts/bouchet/realcheck_sync.sh
# on the login node (no python): export CODE=<printed dir>; then, e.g. the 34 base runs
export CMD="python -u -m eval.realcheck_run run --scans $P/geom_real/scans/20261017_212836_scan $P/geom_real/scans/20261017_213105_scan --masks-from $P/geom_real/masks --out $S/realcheck/out --work $S/realcheck/work --ckpt $P/volseg/frozen/stack_sam_v2.pkl --shard \$SLURM_ARRAY_TASK_ID --nshards 6 --tag base --n 12,24,48,96,all --phases 4"
sbatch --export=ALL --array=0-5 --job-name=realcheck_base $CODE/scripts/bouchet/realcheck_job.sbatch
#   ablations: same command with --tag T --variant {norefine|nosl|noup|maskev} --n 48,all --phases 2 --nshards 3 (array 0-2); dish arms: --tag dish_a_p70 --dish-arm a_p70 (and --dish-arm s)
# gravity (all frames): python -u -m eval.realcheck_gravity <the two scans> --masks-from $P/geom_real/masks --out $S/realcheck/gravity/gravity.json
# pose arms:  python -u -m eval.realcheck_posearms --scans <two scans> --masks-from $P/geom_real/masks --out $S/realcheck/posearms --n 48 --arms a_icp,e_dn,b_pg,g1 --ckpt $P/volseg/frozen/stack_sam_v2.pkl
# SfM:        MVSGEO_CPU=1 MVSGEO_COLMAP="apptainer exec --bind $S:$S $S/mvsgeo/containers/colmap.sif colmap" python -u -m eval.realcheck_sfm --scans <two scans> --masks-from $P/geom_real/masks --out $S/realcheck/sfm48 --n 48 --phase 0 --volume --ckpt $P/volseg/frozen/stack_sam_v2.pkl
# GPU (SAM 3 dump + VLM naming): CODE=<dir> sbatch --export=ALL $CODE/scripts/bouchet/realcheck_gpu.sbatch
# local tables (after rsync of $S/realcheck/{out,gravity,posearms,sfm48} to /tmp/rc):
cd pipeline && python3 -m eval.realcheck_report --runs /tmp/rc/out --gravity ../results/realcheck/gravity.json --posearms ../results/realcheck/posearms --sfm ../results/realcheck/sfm48 --inventory ../results/realcheck/inventory.json --truth /home/nate/Thesis/data/demo_truth.json --out ../results/realcheck/tables
python3 -m eval.realcheck_sizing --tables ../results/realcheck/tables.json --runs-csv ../results/realcheck/tables_runs.csv --truth /home/nate/Thesis/data/demo_truth.json --out ../results/realcheck/sizing.json
```

## 8. Completion log (the pieces that were pending when this file was first committed)

Done after the cluster connection was restored (2026-12-03): GPU job 35545140 fetched (SAM 3 dump and scan-level naming); `eval.realcheck_gpu heat` run locally (`results/realcheck/heat.json`); `fused.ply` of 20261002_210342 fetched and processed by `eval.realcheck_plytilt` (`results/realcheck/plytilt.json`); the SfM job rerun with the gravity gate logged, phases 0 and 1 (`results/realcheck/sfm48/`); the frozen crop-naming configuration run on the real scans as GPU job 35588549 (the first attempt, job 35585879, failed because the `cropname_*` modules are not in `git archive HEAD`, the second, job 35586634, because the FNDDS data folder is not deployed; the deploy script now overlays `cropname_*.py` and the bundle script takes the study's own `vocab.json`). Outputs: `results/realcheck/{naming_summary.json,naming_scan_level.json,crops/}`. Both GPU jobs ran alone on the GPU at `--nice=300`.

## Appendix: ablation table

(The other tables above are generated copies of `results/realcheck/tables.md`; T5 is shown only here.)

### T5. Ablations and arms on the weighed items (N = 2 runs at n = 48 phases 0-1; N = 1 run at all frames; delta vs base at the same frames, same phases)

| tag | scan | item | frames | N | raw mean mL | delta vs base mL | delta vs base % | err vs truth % |
|---|---|---|---|---|---|---|---|---|
| dish_a_p70 | 212836 | kiwi | 48 | 2 | 98.6 | -0.9 | -0.9 | +9.0 |
| dish_a_p70 | 212836 | kiwi | all | 1 | 98.1 | -0.7 | -0.7 | +8.4 |
| dish_a_p70 | 212836 | sweet potato | 48 | 2 | 258.9 | -2.6 | -1.0 | +2.7 |
| dish_a_p70 | 212836 | sweet potato | all | 1 | 256.8 | -1.2 | -0.5 | +1.9 |
| dish_a_p70 | 213105 | kiwi | 48 | 2 | 81.9 | -9.3 | -10.2 | -9.6 |
| dish_a_p70 | 213105 | kiwi | all | 1 | 83.0 | -7.0 | -7.8 | -8.3 |
| dish_a_p70 | 213105 | sweet potato | 48 | 2 | 231.4 | -17.0 | -6.8 | -8.2 |
| dish_a_p70 | 213105 | sweet potato | all | 1 | 233.0 | -15.7 | -6.3 | -7.5 |
| dish_s | 212836 | kiwi | 48 | 2 | 98.6 | -0.9 | -0.9 | +9.0 |
| dish_s | 212836 | kiwi | all | 1 | 98.1 | -0.7 | -0.7 | +8.4 |
| dish_s | 212836 | sweet potato | 48 | 2 | 258.9 | -2.6 | -1.0 | +2.7 |
| dish_s | 212836 | sweet potato | all | 1 | 256.8 | -1.2 | -0.5 | +1.9 |
| dish_s | 213105 | kiwi | 48 | 2 | 90.2 | -1.0 | -1.1 | -0.3 |
| dish_s | 213105 | kiwi | all | 1 | 90.1 | +0.0 | +0.0 | -0.5 |
| dish_s | 213105 | sweet potato | 48 | 2 | 249.1 | +0.8 | +0.3 | -1.1 |
| dish_s | 213105 | sweet potato | all | 1 | 248.5 | -0.3 | -0.1 | -1.4 |
| maskev | 212836 | kiwi | 48 | 2 | 94.6 | -4.8 | -4.9 | +4.6 |
| maskev | 212836 | kiwi | all | 1 | 93.6 | -5.2 | -5.2 | +3.5 |
| maskev | 212836 | sweet potato | 48 | 2 | 255.2 | -6.3 | -2.4 | +1.3 |
| maskev | 212836 | sweet potato | all | 1 | 258.0 | +0.0 | +0.0 | +2.4 |
| maskev | 213105 | kiwi | 48 | 2 | 87.3 | -3.9 | -4.2 | -3.5 |
| maskev | 213105 | kiwi | all | 1 | 86.9 | -3.1 | -3.5 | -4.0 |
| maskev | 213105 | sweet potato | 48 | 2 | 241.4 | -7.0 | -2.8 | -4.2 |
| maskev | 213105 | sweet potato | all | 1 | 237.2 | -11.6 | -4.6 | -5.9 |
| norefine | 212836 | kiwi | 48 | 2 | 89.2 | -10.3 | -10.4 | -1.5 |
| norefine | 212836 | kiwi | all | 1 | 84.0 | -14.8 | -15.0 | -7.2 |
| norefine | 212836 | sweet potato | 48 | 2 | 231.3 | -30.2 | -11.6 | -8.2 |
| norefine | 212836 | sweet potato | all | 1 | 230.7 | -27.3 | -10.6 | -8.5 |
| norefine | 213105 | kiwi | 48 | 2 | 80.1 | -11.1 | -12.2 | -11.5 |
| norefine | 213105 | kiwi | all | 1 | 78.6 | -11.5 | -12.8 | -13.2 |
| norefine | 213105 | sweet potato | 48 | 2 | 226.9 | -21.5 | -8.7 | -10.0 |
| norefine | 213105 | sweet potato | all | 1 | 224.3 | -24.5 | -9.8 | -11.0 |
| nosl | 212836 | kiwi | 48 | 2 | 99.6 | +0.2 | +0.2 | +10.1 |
| nosl | 212836 | kiwi | all | 1 | 98.8 | +0.0 | +0.0 | +9.2 |
| nosl | 212836 | sweet potato | 48 | 2 | 261.3 | -0.2 | -0.1 | +3.7 |
| nosl | 212836 | sweet potato | all | 1 | 258.0 | +0.0 | +0.0 | +2.4 |
| nosl | 213105 | kiwi | 48 | 2 | 90.1 | -1.0 | -1.1 | -0.4 |
| nosl | 213105 | kiwi | all | 1 | 90.0 | +0.0 | +0.0 | -0.5 |
| nosl | 213105 | sweet potato | 48 | 2 | 249.1 | +0.7 | +0.3 | -1.1 |
| nosl | 213105 | sweet potato | all | 1 | 248.7 | +0.0 | +0.0 | -1.3 |
| noup | 212836 | kiwi | 48 | 2 | 99.6 | +0.2 | +0.2 | +10.1 |
| noup | 212836 | kiwi | all | 1 | 98.8 | +0.0 | +0.0 | +9.2 |
| noup | 212836 | sweet potato | 48 | 2 | 261.3 | -0.2 | -0.1 | +3.7 |
| noup | 212836 | sweet potato | all | 1 | 258.0 | +0.0 | +0.0 | +2.4 |
| noup | 213105 | kiwi | 48 | 2 | 90.1 | -1.0 | -1.1 | -0.4 |
| noup | 213105 | kiwi | all | 1 | 90.0 | +0.0 | +0.0 | -0.5 |
| noup | 213105 | sweet potato | 48 | 2 | 249.1 | +0.7 | +0.3 | -1.1 |
| noup | 213105 | sweet potato | all | 1 | 248.7 | +0.0 | +0.0 | -1.3 |

Raw run files of the real-scan check (rim parameters of the dish arm, frame indices of the variants, tables and small inputs; copies of the volatile `/tmp/rc`, small files only, sha256 manifest): `results/realcheck/raw/` (see its README.md).
