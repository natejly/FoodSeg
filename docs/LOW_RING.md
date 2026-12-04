# Low-ring capture study (lowring): does a low-elevation ring of views remove the largest remaining volume error?

Status 2026-12-03. Section 0 (hypotheses, arms with exact parameters, metrics, design, strata, decision rule, fixed procedure) is committed BEFORE any arm is rendered; sections 1+ (results) are
appended after the runs and never edit section 0 (amendments get their own dated entry at the end of section 0). Simulated scans only (BlenderProc renders of MetaFood3D meshes, LiDAR profile
`iphone_v2`); no real scan is involved; TrueDepth is not measured.

Code: `pipeline/synth/lowring.py` (arms, low-frame sampler, clutter rule), `pipeline/synth/lowring_batch.py` (re-render of a settled stock scene), hooks in `synth/spec.py` (`orbit_poses(info=)`),
`synth/spec_hard.py`, `synth/batch.py` (`--lowring ARM --from-settled ROOT`), tests `pipeline/tests/test_lowring.py`; analysis `pipeline/eval/lowring_*.py`; cluster scripts
`scripts/bouchet/lowring_*`; results `results/lowring/`. Nothing in `pipeline/foodscan/` is edited or added (fingerprint untouched).
Raw per-item evidence (oracle ceilings, coverage, GT-pose gate, T0-reproduction check; copies of the scratch files, sha256 manifest): `results/lowring/raw/` (see its README.md).

## 0. Pre-declaration

### 0.1 Question and background (established, not re-derived)
`docs/SURFACE_BIAS.md` + `results/surfbias/dev/budget.md`: on the 40 DEV scenes (GT masks, learned correction off) the carved surface is not inflated; the over-estimate is volume the cameras never see under /
behind rounded items: `hidden` (survivor voxels within 4 mm of the unseen underside, +7 to +9 % of V_true, partly cancelled by the `frac` subtraction, about -6 %) and `far`. `docs/FAR_FIX.md` (branch
fix/far-flying-pixels): `far` is 92 % hidden underside cavity (the blind spot of the visual hull under rounded / undercut items), 72 % of it survives clean depth + GT poses, 10 items hold 65 % of it.
The stock orbit (`synth/spec.py::orbit_poses`) puts about 85 % of the frames on a 35-65 deg elevation ring (median 48 deg on the 40 DEV scenes; minimum 28 deg) plus a near-overhead pass; recipe v2's orbit
(`simv2` flag `traj`) centres at 68 deg. Nobody has tested views below about 40 deg. "More views at the same elevations" gave no gain (earlier study).
**Question: does a low ring (about 20 or 30 deg) shrink hidden + far and the per-item volume error, by how much, at what cost (swap vs add), and does the stock `frac` term still fit.**

### 0.2 Hypotheses (written before data; each can fail)
* H1 (primary) adding 8 low-ring frames at 20 deg to the stock 24 (T2) lowers the median per-item strict APE at rung B (GT masks, correction off) against T0 on the same items.
* H2 (mechanism) hidden + far, as % of V_true at rung NP (clean depth, GT poses: no sensing confound), is lower under T2 than T0. If H1 holds but H2 does not, the gain is not the cavity mechanism.
* H3 the swap (T1: 8 ring frames become low frames, 24 total) helps less than the add (T2): the lost mid-elevation frames cost something (open question; no prior).
* H4 plates gain more than bowls: the rim of a bowl (H up to 0.1 m) blocks a 20 deg ray from the food (rim occlusion); concave / undercut items gain more than convex ones.
* H5 on the steep orbit (T4, centre 68 deg) the hidden + far terms are larger than on T0 and the low ring (T5) recovers more than it does on T0 (real scans are steep).
* H6 (frac) with low views the carve removes cavity voxels, so the stock `frac` subtraction (sized for the high-view blind spot) over-subtracts: signed bias moves negative against T0, and the best scale factor on `frac` is below 1 for T2 / T3 / T5 (and about 1 for T0).
* H7 (secondary, SAM masks) low views do not break mask lifting: paired APE with SAM masks does not get worse by more than 2 points; items occlude each other more at 20 deg, so this can fail.
* Stated expectation before looking: H1 holds with a modest gain (a few points of APE), carried by hidden / far at rung NP; bowls gain little; T1 is between T0 and T2.

### 0.3 Arms (exact parameters; the scene of an arm is the stock scene, only the camera path changes)
Common to all arms: the 40 DEV scenes of `$P/volseg/lists/all.txt` (section 0.5), the SETTLED stock spec of each scene re-rendered (synth.lowring_batch; physics not re-run), 128 spp, 1920 x 1440, `iphone_v2`
noise profile, pose-drift model of the generator, `finalize` seed of the stock scene (901 for s901xxx, 902 for s902xxx), amodal passes off (not used by this study), frame budget below. The camera of an
arm is drawn by the generator code (`orbit_poses` with its normal main-stream draws, then `lowring.apply`: all new draws come from a SIDE stream keyed by crc32(scene id), arm independent, so the low
frames of T1 / T2 / T3 / T5 share their jitter draws and differ through elevation only).

| arm | name | frames | camera path |
|---|---|---|---|
| T0 | control | 24 | stock v1 orbit (ring 35-65 deg + near-overhead pass). Re-rendered from the settled spec; the replayed camera is checked bit for bit against the stock spec |
| T1 | swap | 24 | T0 with 8 ring frames replaced by low frames at EL 20 deg: slots `round(linspace(0, n_ring - 1, 8))` (ring frames only, the overhead pass is kept), timestamps of the slots unchanged |
| T2 | add | 32 | the 24 T0 frames (unchanged, in order) + 8 low frames at EL 20 deg appended (timestamps continue at the stock frame spacing) |
| T3 | add, 30 deg | 32 | as T2 with EL 30 deg (sensitivity) |
| T4 | steep orbit | 24 | recipe-v2 orbit only (`--recipe v2:traj`: elevation centred 68 deg, p5-p95 about 53-82 deg, arc 200-370 deg, 8 % overhead, distance floor 0.28 m; also the v2 drift-per-unit-time scaling of the finalizer); every other v2 flag off |
| T5 | steep + low | 32 | T4 + 8 low frames at EL 20 deg appended (as T2) |

Low frame j = 0..7 (u = j / 7): azimuth `a0 + sweep * u + N(0, 2 deg)` (the scan's own ring arc), elevation `EL + clip(N(0, 2 deg), +-4)` about the dish centre `(0, 0, H / 2)`, distance
`dist0 * (1 + N(0, 0.05))` of the scan's own orbit (stock distance floor 0.235 m, v2 0.26 m), then raised in 5 mm steps (cap 0.50 m) until the nearest dish rim is at least 0.20 m from the camera
(the stock orbit's own rim clearance is about 0.19 m; iphone_v2 `min_range` 0.12 m), aimed at the dish centre with the stock hand-held jitter (target N(0, 12 mm), roll N(0, 4 deg), the scan's framing shift
plus U(-0.04, 0.04) W). Camera height above the table at least 0.04 m (checked). Clutter (`spec["distractors"]`) is bounded by cylinders from its mesh; a frame whose eye (horizontal margin 0.04 m) or
sight line to the centre (margin 0.02 m) meets one is moved along the arc in 4 deg steps alternating sides up to 40 deg; no clear azimuth: the frame is dropped (T2 / T3 / T5) or the stock frame is kept
(T1). The number of dropped / moved / raised frames is reported per arm. Nothing else is tuned.

**What `iphone_v2` does with a grazing view (read from `synth/lidar.py`, not assumed).** The plate / table plane at EL 20 deg has incidence 70 deg (angle between ray and normal; 40 deg at EL 50 deg). Axial
smooth error amplitude `lo_sigma_m` (1.8 mm median) is multiplied by `sqrt(1 + ((inc - 45)+ / 15.7)^2)`: x1.9 at 70 deg (3.4 mm), x1 below 45 deg; the probability of a low-confidence pixel (confidence 1 or 0, 3.1 x more
smooth error) is `expit(0.594 (inc - 45)+/10 + ... - 3.92)`: 8 % at 70 deg against 2 % at 40 deg. Dropout at grazing angles is off in the iphone profiles (`p_drop_grazing` = 0, only error growth and lower confidence);
pixels closer than 0.12 m drop to confidence 0. So low views are deliberately noisier on horizontal surfaces; the pipeline's fusion keeps only high-confidence returns by default (min_conf 2).

### 0.4 Metrics, truth and rungs
* Harness (existing, used as is): `eval.surfbias_run` (volume + exact component budget per item) through the thin adapter `eval/lowring_run.py` (replaces the pose source of the P / NP rungs by the spec-based GT, `eval.gsr_common.gt_poses`, after checking it
  against the generator spec). GT instance masks, oracle names, learned correction OFF, merge none, shipped geometry stack. Rungs: **B** shipped poses (ARKit-like with drift) + noisy depth; **P** GT poses (pose refinement off);
  **NP** GT poses + clean depth (carve forced). Per-item truth, components and the `frac` / `shell` terms as in `docs/SURFACE_BIAS.md` section 0.2. Items owned by more than one GT item are skipped (as stock).
* **Primary metric:** median per-item strict APE = median over items of `100 |V_final - V_gt| / V_gt`, GT masks, rung B, arm vs T0 on the matched items (same scene, same item id).
  **Primary statistic:** `Delta = median_i APE_arm(i) - median_i APE_T0(i)` over the matched items (percentage points; negative = better); CI by the scene-clustered bootstrap (2000 resamples, seed 0, resample scenes, both arms resampled jointly,
  percentile 2.5 / 97.5). Reported next to it, always: the signed bias (median of `100 (V_final - V_gt) / V_gt`, same bootstrap, paired delta), the median of the paired item differences and the share of items improved.
* **Mechanism metric:** `m_i = 100 (hidden_i + far_i) / V_gt_i` (budget components in mL at rung NP), statistic and CI as above, arm vs T0; robustness variant including `bottom_vis` (an underside that becomes visible moves volume from `hidden` to
  `bottom_vis` in the budget: the variant and the total signed error show whether the effect is more than relabelling). Also reported: the full budget per arm (hidden, far, hidden_model = -frac, shell, top, side, support, bottom_vis, neighbour, deep) at B, P, NP.
* Secondary: APE and signed bias at P and NP; the far cavity attribution of `docs/FAR_FIX.md` if cheap (own file, idea copied, no cross-worktree import); the stock `frac` interaction (section 0.7); the SAM replay (section 0.8); frame-level QA (section 0.6).
* Complete case: a scene missing in any arm at any rung is excluded from every comparison (the number is reported). Items are matched on (scene, item id); an item skipped in some arm at some rung (multi-GT) is dropped from that rung's comparison.
* Path: at rung B the `auto` gate sends some items to plane closing (no carve; 38 of 121 in stock) and the gate can flip with the frame set. Primary analysis keeps every item (the pipeline as shipped); the same table is repeated by T0's path (carve / plane) and the rate of path changes is reported.

### 0.5 Data and the scene set
DEV = the 40 scenes of `$P/volseg/lists/all.txt` (`/home/nate/data/foodseg/lists/all.txt` locally: 12 pilot scenes s901000..s901011 + 28 segbench scenes s902xxx with N % 4 in {0, 1}; 21 plates, 19 bowls). Note on the brief's "N % 4 in {0,1}": six
of the 12 MetaFood3D pilot scenes (s901002, 003, 006, 007, 010, 011) have N % 4 in {2, 3}, but they are part of the shipped DEV-40 list that every earlier DEV document used (docs/DISH_SURFACE.md, SURFACE_BIAS.md) and are not in `test_single.txt`
(the 29 TEST scenes s9020xx with N % 4 in {2, 3}); the set is therefore the 40 of `all.txt` and a guard in the scripts refuses any id outside it. TEST scenes are never rendered, read or scored. Nothing is tuned on anything but DEV; the only fitted quantity
(section 0.7) has a pre-declared held-out half.
Strata (fixed now): plate / bowl (`kind`); convex / concave (convexity = V_true / hull volume >= / < the median over the T0 items); size tertiles of V_true (T0 items); the 10 heaviest-far items (largest `far` mL at rung B in T0, the FAR_FIX definition;
the selection is made on T0 and therefore flatters any arm through regression to the mean: reported with that label); carve / plane path (by T0's path at B).

### 0.6 Procedure and QA gates (fixed now)
1. Pilot = 6 scenes (3 plates, 3 bowls: s902000, s902004, s902008 plates; s902001, s902005, s902009 bowls), arms T0 and T2 only. Pilot output is QA, not a result: frame contact sheet, frame elevations / distances, frames per item visible, hidden / contact surface fractions
   (`gt.json` items `visible_surface_frac`), dropped / moved / raised low frames, render time, the check of GT poses (section below) and T0 reproduction. No volume run on pilot scenes before the full run is launched, and no pilot-driven change of any parameter above except a
   camera-placement bug (an amendment below, dated).
2. T0 reproduction gate: replayed camera equals the stock camera bit for bit (enforced by `lowring_batch.compose`); the re-rendered T0 scan's `gt/depth_clean` and `gt/masks` are compared with the stock scan. If depth_clean differs by more than 1e-4 m anywhere or the masks differ, ALL T0 numbers come from
   the re-render (consistent re-render of every arm); otherwise the stock scan is identical in everything the volume stage reads, and T0 is still re-scored by the same harness code at the same commit as the other arms (the stock surfbias numbers are only a cross-check).
3. GT-pose gate before any P / NP rung: for every new scan, `eval.gsr_common.spec_gt_poses` (generator spec) is compared with the harness reconstruction used by volseg_run (`sam3d_synth_drift.gt_poses`); max translation / rotation error is reported and must be ~0 (< 1e-6 m, 1e-6 deg). The P / NP rungs use the spec-based GT.
4. Cluster: render array (GPU, `gpu_rtx6000,gpu_h100`, `--nice=300`, cap %6, job prefix `lowring_`); volume harness as CPU jobs; the simulated pose-drift random walk, including the ~2 deg frame tilt of the simulator (no gravity anchor in `perturb_poses`), is identical in every arm and is left alone.

### 0.7 `frac` interaction (post-hoc variants on the same rows, `surfbias_hfix`-style; nothing re-run)
For carve-path items, with `f` = the stock frac term in mL (`-hidden_model`): `V'(k) = V_final + (1 - k) f`, plane-closing items unchanged. Variants per arm and rung: (a) stock k = 1; (b) frac off k = 0; (c) k fitted per arm and rung on a TUNING half by grid k in [0, 2] step 0.05
minimising the median strict APE of the tuning items, then evaluated on the held-out half. Split (pre-declared by scene id): half A = scenes with `(N // 4) % 2 == 0`, half B = odd (N the numeric scene id; every N // 4 block holds one plate and one bowl scene); both directions are run (fit on A -> check on B and fit on B -> check on A);
a fitted number is never shown without its held-out half; the held-out APE / signed bias of (a), (b), (c) are reported with scene-clustered CIs and the paired change of (b) and (c) against (a). The same k fitted on T0 is also applied to the other arms (a transfer check).

### 0.8 SAM-mask replay (secondary; only after the GT-mask result is written)
One SAM 3 dump GPU job (existing dump scripts under `scripts/bouchet/`) on T0 and T2 (and T5 / T4 if the GT-mask result makes them relevant), then `eval.volseg_run --masks sam` (rung B, correction off) and the paired per-item strict APE vs the same arm with GT masks and vs T0 with SAM masks;
items found / lost; the mask-to-GT match (`gt_match`) per item. H7 is judged on paired APE(T2) - APE(T0) with SAM masks and the item-recall change.

### 0.9 Decision rule (fixed now)
Applied per arm against T0 with the criteria of `docs/SURFACE_BIAS.md` section 0.4: the paired change in median APE has a scene-clustered CI that excludes 0 on the improving side at least at two of the rungs B, P, NP and is not significantly worse at the third.
* **ADOPT** (as a capture-protocol change): the rule above holds at the shipped stack (stock frac), Delta at rung B <= -2.0 points (point estimate), the mechanism metric moves the right way (CI excludes 0 downward at NP), and the signed bias does not move away from 0 by more than 3 points.
* **ADOPT WITH FRAC REFIT:** the rule fails at the shipped stack only because the signed bias has gone negative, but the held-out half of the fitted-k variant (c) satisfies the same rule against the stock T0 (variant a). The protocol then states the refit as part of the recommendation.
* **NULL:** no rung has a CI excluding 0, or |Delta at B| < 1 point: more or lower views do not change the volume error measurably on DEV.
* **HARMFUL:** Delta at B is positive with a CI above 0, or the signed bias worsens by more than 3 points with a CI above 0, or the rule fails in the other direction at two rungs.
* Cost: T2 / T3 / T5 add 8 frames (+33 % capture time); an arm that wins only by adding frames is recommended as an add, and swap (T1, same frame budget) is preferred when it passes the same rule. Five arms are compared with T0; only T2 is the primary comparison; the other arms'
  CIs are unadjusted and labelled secondary (the two-rung rule is the guard against a single lucky rung); no p-value is quoted without its CI.

### 0.10 Not claimed
Simulated LiDAR only (no TrueDepth, no real scan); the simulated drift model, the ~2 deg simulator tilt and the stock scenes are held fixed; one dish set, 40 scenes (121 items) on a single generator; TEST not run; the number of low frames and the
elevation grid are the declared arms (no search); the SAM replay uses one prompt arm.

*Amendments to section 0 (dated, appended only):*
* 2026-12-03, before any arm was rendered or scored (found when testing the analysis code on synthetic rows): the label ADOPT WITH FRAC REFIT additionally requires that the arm's out-of-fold fitted variant (c) beats T0's OWN out-of-fold fitted variant (c, same procedure) at rung B with the CI
  excluding 0 on the improving side; otherwise a gain that the refit alone gives to T0 as well would be credited to the low views. HARMFUL's bias clause is read as: |median signed bias| of the arm exceeds T0's by more than 3 points AND the paired change of the signed bias has a CI excluding 0.

* 2026-12-03, after the pilot QA of s902000 and s902004 (plates, T0 + T2; `results/lowring/pilot/`) and the CPU camera dry run, before any volume number exists:
  (i) **T0 of the analysis is the RE-RENDER of every scene** (same render job family as the other arms). The gate of 0.6.2 is met on both pilot scenes (re-render vs stock scan: clean depth max |diff| 8.0e-5 / 5.0e-5 m with median 0, masks identical, exported poses and item volumes identical) and the re-render
  even reproduces the stock noisy depth and confidence maps (diff 0 up to 1e-4 m at one pixel), so it is the stock scan; T0 is still scored by the same harness code at the same commit as the other arms, and the stock `results/surfbias/dev` budget is the cross-check.
  (ii) **Noise realisation of the shared frames.** The generator's single finalizer noise stream (`synth/finalize.py`: phone chain + LiDAR sim share one `rng`) is data dependent (the exposure key is metered over every 4th frame, the sensor chain draws Poisson noise whose number of random values depends on the image), so adding or swapping frames
  changes the exposure key slightly and the per-frame noise draws of the SAME 24 frames differ between arms from about frame 4 on (T0 vs T2 on s902000: noisy depth differs by up to 4.5 cm at dropout-filled pixels, confidence differs on about 5 % of the pixels). Identical across arms: scene, GT poses, exported (drifting) poses, the per-scan sensor parameters, the persistent sensor / world bias fields, the phone-camera model. Not
  identical: the per-frame fresh noise and dropout draws. This is not a bias, it makes the paired comparison noisier than a shared-noise design; it is NOT fixed (finalize is shared code and its default output must not move). The CIs include it.
  (iii) **Camera facts from the dry run (40 scenes, no render).** At EL 20 deg the 0.20 m nearest-rim clearance raised the distance of 284 of 320 low frames (median low-frame distance 0.33 m against 0.27 m for the stock frames: elevation and distance co-vary by design, physically a low camera must stand further back from a plate rim); 2 low frames were moved along the arc for clutter, none dropped.
  Low frames see about 25-30 % of their pixels without LiDAR return (the HDRI room above the table has no geometry, like a real phone aimed at the horizon sees far walls only partly): confidence-2 share 0.68 against 0.97 for the stock frames (s902000).
* 2026-12-03 15:25, after the T0 volume rows (stock scans, harness reproduces the stock surfbias run to 1e-6 mL) were produced and before any other arm exists: (i) **T0 of the analysis = the stock scans** (superseding amendment (i) above): the T0 re-render reproduces the stock scan (noisy depth, confidence, masks, exported poses, item volumes) on s902000, s902004 and the bowl s902001 (`results/lowring/pilot/qa_T0_*.json`), and GPU time is scarce (a render takes 8-11 min; one task at a time got a GPU in the first hour), so the other 37 T0 scenes are not re-rendered unless a later verification re-render fails the 0.6.2 gate.
  The render waves are ordered by value (W1 = T2 for all scenes, W2 = T5 + T4, then T0 verification re-renders, then T1 + T3) instead of scene by scene; the cameras of every arm are already fixed by the dry run. (ii) The frac grid of 0.7 (k in [0, 2]) is truncated for T0 at rung B (the fitted k sits on the bound 2.0 in both halves: the stock stack's +12 % signed bias at B wants more subtraction than that). The declared grid stays the primary analysis and the decision rule uses it; an extended grid [0, 4] is reported next to it, labelled as an extension decided after seeing T0 rows only.
  (iii) Pilot bowl (s902001, T2): as H4 anticipated, the 20 deg frames see the food only just above the bowl rim (min frames in which an item is visible 29 of 32; contact sheet `results/lowring/pilot/sheet_T2_s902001.jpg`).

* **2026-12-03 evening, project-owner direction (relayed by the coordinator), written before any T6 / T6x scan was rendered or scored.** The intended capture protocol is "scan until coverage is complete" and user effort (frame count, scan duration) is not a cost. The question becomes: how accurate is the volume when every surface that can be seen has been seen, and what is left that no viewpoint can see. Consequences, fixed now:
  (a) **New arms.** T6 "complete coverage": 64 frames on rings at EL 15, 30, 50 and 70 deg plus a near-overhead pass, full 360 deg azimuth, frames per ring 14 / 14 / 14 / 12 / 10 (overhead last), the stock frames NOT included. Each ring sweeps the full circle, rings run from low to high, sweep direction alternates (the first ring starts at the scan's own start azimuth, each next ring one step after where the previous ended), elevation = ring + clip(N(0, 2 deg), +-4) (overhead: U(76, 88) deg, distance x 0.95), azimuth jitter N(0, 2 deg), distance `dist0 (1 + N(0, 0.05))` of the scan's own orbit with the stock floor and the 0.20 m nearest-rim clearance of the low ring, aimed at the dish centre with the stock hand-held jitter (target N(0, 12 mm), roll N(0, 4 deg), framing shift of the scan + U(-0.04, 0.04) W), camera above the table (checked), clutter handled as for the low ring (moved along the ring in 4 deg steps up to 40 deg, dropped when no clear azimuth; the number is reported), timestamps at the stock frame spacing, side-stream draws only (key 20261205, `lowring.sample_hemisphere_frames`), scene bit-identical (test). **T6x**: the same rings with 96 frames (21 / 21 / 20 / 18 / 16), rendered independently of T6. **T6s**: the 48-frame subset of every T6 scan with the fixed rule `index % 4 != 3` (no new render; `eval.lowring_subset`: a symlink scan with `gt_frame_map`, the exported poses and the noisy depth of those frames unchanged). T6s / T6 / T6x (48 / 64 / 96) are the saturation curve.
  (b) **Priority** (GPUs are scarce): T2 (done, 40 / 40) -> T6 on all 40 DEV scenes -> T5 (steep v2 orbit + low ring) and T4 (its control) -> T6x -> T1 and T3 only if GPU time remains (they are dropped from the primary analysis if not rendered, and the report says so; T1, the same-frame-budget swap, is lowest priority because effort is free).
  (c) **Comparisons.** Paired against T0 as before (same scenes, same items, scene-clustered bootstrap, 2000, seed 0, rungs B, P and NP always together, signed bias next to every APE), plus the contrasts T6 vs T2, T6s vs T6, T6x vs T6 and T5 vs T4. The recommendation is the arm with the best volume accuracy at completion, judged by the decision rule of 0.9 applied to its own paired change (the cost clause of 0.9 is void). Pose-drift confound: the simulator's pose random walk is per frame, so a 64 / 96-frame scan drifts further than a 24-frame one; the exported-pose error (translation mm, rotation deg, from the GT-pose gate) is reported per arm and the rung B -> P gap is read together with it; rung P / NP remove it. Runtime of the volume stage per scan is reported per arm (a measured technical cost).
  (d) **Oracle references, no rendering** (`eval/lowring_oracle.py`, truth machinery of `eval.surfbias_truth` used read-only): per scored item, the GT frame (y up, table plane exact), occupancy of every GT item (`ItemTruth` solids) + the true inner dish height field (envelope of the label-254 samples) on a 1.4 mm grid. A voxel of the item's candidate prism (columns of the item's plan footprint closed by 2 mm, between the true dish surface and the per-column top of the item) is CARVED by a direction when it is empty and a ray from it along that direction leaves the scene without meeting any solid (a camera on that ray with clean depth and exact pose would see past it). **O_env** = the true solid plus the prism voxels no direction of the upper hemisphere (elevation >= 0 deg, 256 Fibonacci directions) carves; **O_env15** the same with elevations >= 15 deg only (what a phone can reach; about 190 of the directions). The unseeable residual = (O_env - V_true) / V_true per item (also O_env15), reported by plate / bowl, isolated / touching / stacked (touching = another GT item within 4 mm; stacked = the item's lowest point more than 6 mm above the true dish surface under it; isolated = neither), and for the 10 heaviest-far items; a surface sample is SEEABLE when a ray from 1 mm outside it along an upper-hemisphere direction with n . d > 0.05 escapes. The directions are a finite set (about 7 deg spacing): pockets whose opening is narrower than that are counted as unseeable (an upper bound of the residual); the carve of T6x on clean depth (rung NP) is the empirical check of the ceiling.
  (e) **Estimator under complete coverage.** frac variants of 0.7 (stock k = 1, off k = 0, fitted k with the even / odd scene discipline, pre-declared grid plus the labelled extension) are run for T6 / T6s / T6x like for every arm; the report states which is right at completion (the one with the smallest held-out APE and a signed bias near 0), always with the signed bias.
  (f) **Coverage metric** (`eval/lowring_oracle.py`, per scan and per item, clean 256 x 192 depth and GT poses, the carve's own visibility test): a surface sample is OBSERVED in a frame when it projects inside the image and the clean depth there is within 3 mm of its depth; coverage_i = observed share of the item's SEEABLE samples (O_env15 and O_env seeability, 8000 fixed random samples per item), for T0, T2, T6s, T6, T6x (and T4 / T5). It is related to the remaining unseen volume (hidden + far at NP) and to the error (item-level Spearman and binned curves) so that it can serve as a stop rule; the live belief / information-gain version belongs to MAIN/bayesfuse, which reads these scans (layout `$S/lowring/arms/<arm>/{specs,scans}/<scene>` stays stable; T6 is announced in COORDINATION.md when its scans exist).
  (g) Looking-order disclosure: the T0 vs T2 volume comparison (Delta APE B -2.1 [-7.4, 5.6], P +0.6 [-4.7, 5.3], NP -0.8 [-3.4, 1.1]; hidden + far at NP 10.3 -> 5.0 %, Delta -5.3 [-6.5, -2.2]; signed bias NP 3.0 -> -1.7 %; label NULL under 0.9) was computed BEFORE this amendment; everything in (a)-(f) is pre-declared against T6 / T6x / T6s data that did not exist yet.
* **2026-12-03 evening (second amendment), after an interim look at the first 14 T6 scenes (40 items; not part of any result below) and before the variants were run.** The interim T6 / T6s numbers at rung NP are not better than T2 (hidden + far 5.6 / 5.2 vs 4.4 % on those scenes) and at rung B they are worse (APE 21.8 / 25.5 vs 15.8 %). Looking at one bowl scene (s902001) shows two estimator interactions that have nothing to do with coverage, so they are measured as declared, labelled variants (the shipped stack stays the primary analysis of every arm):
  (i) **Support fit vs low views.** The stock dish-surface fit takes a low percentile of the heights of the non-food points per radial bin inside the rim; with views at 15-30 deg the fused cloud also holds the OUTER wall / foot of a bowl (below the inner surface at the same radius), and the support floor ends up 11 mm below the true dish (s902001 T6 NP: support component +20.6 mL on a 23.6 mL item; T0 / T2: -1.5 / -1.3 mm). The component budget already splits it out (`support`, `support_err_mm`) and is reported per arm and for plates vs bowls. As a labelled variant family `<arm>_so` every arm is re-run with the true dish SHAPE vertically matched to the cloud's own dish (`oracle_s` of docs/DISH_SURFACE.md, through `--arm oracle_s`: the established control of that study; the literally true dish is known to expose the carve's positive bias), so that the coverage effect is read without the support-fit error: arms T0, T2, T6s, T6, T6x, T4, T5 (those that exist), same items, paired against T0_so.
  (ii) **Carve vote threshold vs frame count.** The shipped carve removes a voxel after `max(2, ceil(0.05 x n_views))` votes: 2 for 24 / 32 frames, 3 for 48, 4 for 64, 5 for 96. A pocket that only a few directions look into survives a high threshold: complete coverage with many frames is penalised by the estimator. Labelled variant family `<arm>_v2` (and `<arm>_so_v2`): `foodscan.volume.CARVE_VOTE_FRAC` overridden at run time to 0 (min_votes = 2 for every scan length; no file edited, fingerprint unchanged) for T6s, T6, T6x (identical to the shipped setting for 24 / 32 frames).
  Both variant families use the same rungs, the same paired bootstrap against T0 (the shipped stack, and against T0_so for `_so`), the same frac variants; they are exploratory (no decision label is issued from them, only the shipped stack is judged by 0.9), and the report says so. Neither changes T0's number.
* **2026-12-03 late, project-owner scope change (relayed by the coordinator; not a choice made after seeing results): bowls are out of scope, PLATES are the result.** Every table below is on the 21 plate scenes (66 scored items) first and the recommendation is made from plates only; the all-dish numbers (plates + bowls, computed before the scope change) sit in one labelled aside table (section 1.8) and in `results/lowring/aside_all_dishes*`; nothing else is spent on bowls (no bowl strata, rim occlusion or bowl dish-fit analysis). The pre-declared tuning split (0.7: half A = `(N // 4) % 2 == 0`, half B = odd, N the numeric scene id) is kept unchanged inside the plate scenes: it assigns whole scenes, so restricting to plates only removes the bowl scenes from each half (plates: half A = 12 scenes, half B = 9; s901000/002/008/010 and every second s902 plate in A), and the split is not recomputed. Remaining renders (T5 / T4 / T6x) are plate scenes only (`$S/lowring/lists/plates21.txt`).


## 1. Results (written 2026-12-03 at the first milestone; plates only, DEV, GT masks, correction off)

Set: the 21 plate scenes of the DEV-40 list (s901000/002/004/006/008/010 + s902000/004/008/012/016/020/024/028/032/036/040/044/048/052/056), 66 scored items (rung B 66, P 66, NP 66; T6s at B 65). Arms rendered and scored: **T0** (the stock scans), **T2** (32 frames: stock + 8 at 20 deg), **T6s** (48 frames), **T6** (64 frames, complete coverage); T6x, T4 / T5 (10 scenes each rendered, not scored), T1 (1 scene), T3 were not completed (section 1.9). Every number below comes from `results/lowring/dev/summary.{md,json}` and `items.csv` (`python -m eval.lowring_agg --dish plate`, paired against T0 on the same items, scene-clustered bootstrap, 2000 resamples, seed 0) except where another file is named. All cameras are simulated; `iphone_v2` LiDAR; TrueDepth not measured.

### 1.1 Volume error, arm x rung (strict per-item APE, median; signed bias; paired change vs T0; negative = better)
| arm | rung | n | APE arm (T0 on the same items) | Delta APE [CI] | signed bias arm (T0) | Delta signed [CI] |
|---|---|---|---|---|---|---|
| T2 | B | 66 | 11.3 (13.6) | **-2.3 [-9.9, 2.5]** | 2.0 (10.6) | -8.5 [-16.4, -2.2] |
| T2 | P | 66 | 7.7 (10.3) | **-2.6 [-6.2, -0.6]** | 3.5 (9.3) | -5.8 [-9.7, -3.1] |
| T2 | NP | 66 | 4.4 (5.6) | **-1.2 [-4.4, 1.2]** | -2.8 (2.3) | -5.1 [-7.6, -2.5] |
| T6s | B | 65 | 19.2 (13.6) | **5.6 [-2.9, 18.8]** | -11.7 (10.0) | -21.8 [-40.7, -14.8] |
| T6s | P | 66 | 7.2 (10.3) | **-3.0 [-8.2, -0.4]** | 1.0 (9.3) | -8.3 [-12.1, -4.6] |
| T6s | NP | 66 | 4.3 (5.6) | **-1.2 [-4.4, 1.2]** | -3.5 (2.3) | -5.8 [-8.8, -2.8] |
| T6 | B | 66 | 19.7 (13.6) | **6.1 [-3.9, 17.8]** | -13.1 (10.6) | -23.7 [-42.7, -10.8] |
| T6 | P | 66 | 7.3 (10.3) | **-2.9 [-7.4, -0.4]** | 1.5 (9.3) | -7.7 [-11.7, -4.0] |
| T6 | NP | 66 | 4.2 (5.6) | **-1.4 [-4.7, 0.8]** | -3.2 (2.3) | -5.6 [-7.8, -2.4] |

Reading. With GT poses (P) and with GT poses + clean depth (NP) the added views help a little and equally for T2, T6s and T6 (P: T2 -2.6, T6s -3.0, T6 -2.9 points, CIs excluding 0 at P only; NP -1.2 .. -1.4, CIs include 0); T6 vs T2 is -0.3 [-2.2, 1.2] at P and -0.2 [-1.0, 0.4] at NP: more frames than T2 buy nothing measurable. At the shipped sensing (B) T2 is -2.3 [-9.9, 2.5] (not significant) and the long scans T6s / T6 are WORSE (+5.6 / +6.1, CI includes 0; T6 vs T2 +8.4 [0.7, 19.4]) with a strongly negative signed bias (-12 / -13 %): see 1.4 (simulated drift, carve / plane path flips). The signed bias of every added-view arm moves down against T0 (NP: +2.3 -> -2.8 .. -3.5 %, Delta -5.1 .. -5.8 with CIs excluding 0): the stock `frac` subtraction now over-subtracts (1.5).

### 1.2 Mechanism: the cavity is removed, to within about one point of the oracle ceiling
| arm | hidden + far at NP, % of V_true (T0) | Delta [CI] | with bottom_vis: Delta [CI] | support component at B / NP (median % of V_true) |
|---|---|---|---|---|
| T2 | 4.7 (9.6) | **-4.9 [-7.4, -2.5]** | -4.9 [-7.7, -2.7] | -0.3 / 0.1 (T0 -0.0 / 0.1) |
| T6s | 3.9 (9.6) | **-5.7 [-8.3, -2.4]** | -5.4 [-8.1, -2.3] | 0.1 / 0.1 (T0 -0.0 / 0.1) |
| T6 | 4.0 (9.6) | **-5.6 [-8.1, -2.3]** | -5.0 [-7.5, -2.0] | 0.3 / 0.1 (T0 -0.0 / 0.1) |

Concave plates carry the gain (T2 / T6s / T6 at NP: APE -5.0 [-8.0, -0.2] / -5.4 [-8.4, -0.7] / -5.6 [-8.5, -1.2]; hidden + far -7.8 .. -8.9 points) while convex plates do not move (APE +1.4 .. +1.8, CI includes 0; `results/lowring/dev/summary.md`, strata). The 10 heaviest-far items (selected on T0, regression to the mean favours any arm): hidden + far Delta -2.5 [-23.5, -0.0] (T2), -3.4 [-22.2, 1.4] (T6s), -2.9 [-21.8, 1.7] (T6); most of that tail is not removable (next table).

**Oracle ceilings (no render; the amendment (d) algorithm: O_env of the true solid + dish + neighbours, 256 directions; the unseeable residual is an upper bound, insensitive to the number of directions: s902036 item 2 gives 55.0 / 54.2 / 54.1 % with 256 / 1024 / 2048)**

## Oracle ceiling: unseeable residual = (O_env - V_true) / V_true, per item (66 items; scene-clustered CI)

| stratum | n | median el>=0 | median el>=15 | pooled el>=0 | pooled el>=15 | seeable surface share el>=15 / el>=0 |
|---|---|---|---|---|---|---|
| all | 66 | 2.1 [1.3, 2.5] | 3.1 [1.8, 3.8] | 12.1 [6.5, 18.3] | 12.7 [7.2, 18.9] | 0.76 / 0.79 |
| plate | 66 | 2.1 [1.3, 2.5] | 3.1 [1.8, 3.8] | 12.1 [6.5, 18.3] | 12.7 [7.2, 18.9] | 0.76 / 0.79 |
| isolated | 33 | 1.9 [0.9, 2.5] | 2.3 [1.7, 3.6] | 8.7 [4.0, 12.9] | 9.2 [4.5, 13.4] | 0.77 / 0.81 |
| touching | 33 | 2.2 [1.3, 2.9] | 3.4 [1.8, 5.4] | 15.8 [5.1, 25.8] | 16.5 [6.1, 26.4] | 0.74 / 0.78 |
| 10 heaviest far (T0, B) | 10 | 54.8 [27.7, 55.8] | 55.5 [27.9, 56.2] | 44.5 [27.9, 55.6] | 44.9 [28.2, 55.9] | 0.39 / 0.42 |

Gap of every arm to the ceiling at rung NP (median % of V_true; hidden + far of the arm, the item's residual at el >= 15 / >= 0, and their per-item difference)

| arm | n | hidden + far | ceiling el>=15 | ceiling el>=0 | excess over el>=15 |
|---|---|---|---|---|---|
| T0 | 66 | 9.6 [5.9, 12.8] | 3.1 [1.8, 3.8] | 2.1 [1.3, 2.5] | 3.5 [1.7, 5.5] |
| T2 | 66 | 4.7 [3.0, 6.0] | 3.1 [1.8, 3.8] | 2.1 [1.3, 2.5] | 0.9 [0.2, 2.0] |
| T6s | 66 | 3.9 [3.2, 6.2] | 3.1 [1.8, 3.8] | 2.1 [1.3, 2.5] | 0.8 [0.1, 1.3] |
| T6 | 66 | 4.0 [3.1, 6.8] | 3.1 [1.8, 3.8] | 2.1 [1.3, 2.5] | 0.9 [0.3, 1.6] |

Plates: no item is stacked (the class is empty on DEV). The unseeable residual is small for the typical plate item (median 3.1 % of V_true at elevations >= 15 deg, 2.1 % at >= 0) and a heavy tail for a few piles / rolls / wings (the 10 heaviest-far items: about 55 %, pooled 12.7 %): those cavities are enclosed pockets that no camera of the upper hemisphere sees, so no number of views removes them; they need a shape prior or a hidden-volume model. T2 reaches the ceiling to within 0.9 [0.2, 2.0] points (median per-item excess of hidden + far at NP over the el >= 15 residual), T6s 0.8 [0.1, 1.3], T6 0.9 [0.3, 1.6]; the stock T0 is 3.5 [1.7, 5.5] above it.

**Coverage (observed share of the seeable surface; clean depth, GT poses, 3 mm; stop-rule material for MAIN/bayesfuse)**

## Coverage (observed share of the seeable surface samples; clean depth, GT poses, 3 mm)

| arm | items | scans | item median cov (el>=15) | item median cov (el>=0) | scan pooled cov15 / cov0 (median) | Spearman cov15 vs hidden+far NP | vs APE NP | vs APE B |
|---|---|---|---|---|---|---|---|---|
| T0 | 66 | 21 | 0.928 [0.907, 0.960] | 0.905 [0.881, 0.932] | 0.925 / 0.895 | -0.08 | -0.21 | -0.28 |
| T2 | 66 | 21 | 0.990 [0.983, 0.996] | 0.978 [0.967, 0.984] | 0.986 / 0.970 | 0.17 | 0.04 | -0.21 |
| T6s | 66 | 21 | 0.998 [0.995, 0.999] | 0.989 [0.982, 0.995] | 0.994 / 0.986 | 0.22 | 0.10 | -0.01 |
| T6 | 66 | 21 | 0.999 [0.996, 1.000] | 0.991 [0.986, 0.996] | 0.996 / 0.987 | 0.13 | 0.16 | -0.17 |

Pooled over arms: item coverage (el>=15) bin -> unseen volume and error

| cov15 bin | n | median hidden+far NP % | median APE NP % | median APE B % |
|---|---|---|---|---|
| [0.70, 0.80) | 3 | 29.8 | 36.9 | 48.8 |
| [0.80, 0.90) | 17 | 11.1 | 8.7 | 18.8 |
| [0.90, 0.95) | 19 | 5.9 | 2.8 | 12.7 |
| [0.95, 0.98) | 31 | 5.2 | 4.9 | 18.9 |
| [0.98, 1.00) | 194 | 4.2 | 4.5 | 14.0 |

Item coverage saturates at the second rung of the protocol: 0.928 (T0) -> 0.990 (T2) -> 0.998 (T6s) -> 0.999 (T6). Items with coverage below 0.90 hold the large unseen volume (hidden + far 11 % at 0.80-0.90, 30 % below 0.80) and the large errors; above 0.95 the unseen volume is flat at 4-5 % (the ceiling): coverage >= 0.95 of the seeable surface is a usable stop criterion on these scans. The item-level Spearman correlations of coverage with the remaining unseen volume or the error are weak inside one arm (|rho| <= 0.28): the information is in the between-arm / low-coverage range, not in the 0.98-1.0 range.

### 1.3 Contrasts between the arms
## Extra contrasts (a vs b, paired, points; negative = a better)

| contrast | rung | n | APE a | APE b | Delta APE [CI] | Delta signed [CI] | Delta (hidden+far)@NP [CI] |
|---|---|---|---|---|---|---|---|
| T6_vs_T2 | B | 66 | 19.7 [11.5, 31.7] | 11.3 [6.8, 16.2] | **8.4 [0.7, 19.4]** | -15.1 [-34.7, -3.2] |  |
| T6_vs_T2 | P | 66 | 7.3 [5.4, 9.8] | 7.7 [5.9, 10.1] | **-0.3 [-2.2, 1.2]** | -1.9 [-4.4, 1.0] |  |
| T6_vs_T2 | NP | 66 | 4.2 [2.7, 5.5] | 4.4 [3.3, 5.8] | **-0.2 [-1.0, 0.4]** | -0.5 [-1.7, 0.7] | -0.6 [-1.3, 0.9] |
| T6s_vs_T6 | B | 65 | 19.2 [11.7, 31.6] | 19.6 [11.5, 29.3] | **-0.3 [-6.3, 7.0]** | 0.7 [-9.4, 9.7] |  |
| T6s_vs_T6 | P | 66 | 7.2 [5.0, 10.2] | 7.3 [5.4, 9.8] | **-0.1 [-1.8, 1.4]** | -0.6 [-2.3, 0.7] |  |
| T6s_vs_T6 | NP | 66 | 4.3 [3.2, 5.9] | 4.2 [2.7, 5.5] | **0.1 [-0.1, 0.8]** | -0.2 [-1.2, 0.1] | -0.1 [-0.9, 0.2] |

### 1.4 Pose drift and runtime (technical costs of long scans; effort itself is free)
The simulated pose random walk is per frame, so a longer scan drifts further (it is held identical in structure between arms; real ARKit drift accrues per unit time and is gravity-anchored: do not read the B-rung penalty of long scans as a property of real phones).
| arm | scans | frames | trans mm (median of scan medians / of scan maxima / max) | rot deg (median of medians / of maxima / max) | gate ok |
|---|---|---|---|---|---|
| T0 | 40 | [24] | 14.1 / 29.1 / 69.7 | 3.26 / 5.25 / 14.22 | True |
| T2 | 40 | [32] | 17.2 / 44.6 / 97.8 | 3.83 / 5.93 / 14.58 | True |
| T6s | 40 | [48] | 28.8 / 57.2 / 149.4 | 5.10 / 8.11 / 26.49 | True |
| T6 | 40 | [64] | 29.1 / 58.4 / 152.5 | 5.14 / 8.39 / 26.49 | True |

The cost shows at rung B only: B - P of the APE is 3.3 (T0), 3.6 (T2), 12.0 (T6s), 12.4 (T6) points, the signed bias at B goes to -12 / -13 % (surface erosion by misregistration, as docs/SURFACE_BIAS.md section 3 found for pose jitter), and the auto gate flips carve <-> plane-closing for 11 of 66 items (T2), 31 (T6s), 34 (T6): more frames make the carve gate decide differently on half of the items. Volume-stage runtime per scan (this machine class, median seconds):
| arm | B | P | NP |
|---|---|---|---|
| T0 | 86 (n=21) | 8 (n=21) | 8 (n=21) |
| T2 | 81 (n=21) | 8 (n=21) | 8 (n=21) |
| T6s | 86 (n=21) | 13 (n=21) | 14 (n=21) |
| T6 | 143 (n=21) | 18 (n=21) | 19 (n=21) |

### 1.5 `frac` under complete coverage (signed bias next to every APE; the pre-declared even / odd scene split, every item checked with the k fitted on the other half; pre-declared grid k in [0, 2])
frac variants, pooled out-of-fold (every item checked with the k fitted on the other scene half; pre-declared grid 0..2): APE / signed bias [APE CI]

Which is right when coverage is complete? Under realistic sensing (rung P: GT poses, noisy depth) the STOCK `frac` is: T6 7.3 / +1.5 against off 9.1 / +7.9 and fitted 9.1 / +4.5 (T6s 7.2 / +1.0, 8.6 / +7.5, 8.4 / +3.5; T2 7.7 / +3.5, 10.5 / +9.9, 10.9 / +1.7); the out-of-fold fitted k is unstable between halves (1.70 / 0.40 for T6) and no refit beats the stock at P. With clean depth (NP) the blind spot is observed and the stock term over-subtracts (signed -2.8 .. -3.5 %, fitted k 0.2 - 0.9) but the APE of stock, off and fitted are the same within 0.3 points (T6 4.2 / 4.4 / 4.5), i.e. the choice does not matter for the median error there. At rung B the drift term dominates every variant. Conclusion: keep the stock `frac` for plates under the shipped sensing even with complete coverage; it is the right size for the residual cavity that noisy depth plus a vote threshold leave, and nothing in the data supports scaling it. The extended grid (0..4) and the cross-arm transfer (T0's k applied to the other arms) are in `results/lowring/dev/summary.md`.

### 1.6 Decision rule of 0.9 (shipped stack; plates)
| arm | label | two-of-three rule | rung verdicts (B, P, NP; - better, + worse, 0 n.s.) | Delta B [CI] | mechanism CI < 0 | bias move (pts) |
|---|---|---|---|---|---|---|
| T2 | **INCONCLUSIVE** | False | B:0, P:-, NP:0 | -2.3 [-9.9, 2.5] | True | -8.5 |
| T6s | **INCONCLUSIVE** | False | B:0, P:-, NP:0 | 5.6 [-2.9, 18.8] | True | 1.7 |
| T6 | **INCONCLUSIVE** | False | B:0, P:-, NP:0 | 6.1 [-3.9, 17.8] | True | 2.5 |

All three added-view arms are INCONCLUSIVE under the declared rule: the mechanism CI is below 0 for each, but only rung P has a CI below 0 for the APE (the B-rung CI is ±8 points wide: plate APE at B carries two independent sensing noise realisations, the drift walk and the carve / plane gate), so the shipped-stack gain is not demonstrated at 21 scenes. The label ADOPT WITH FRAC REFIT is not reached either (the held-out fitted variants are not better than T0's own refit).

### 1.7 Exploratory variant families (plates; no decision label; declared in the second amendment)
Support oracle `<arm>_so` (true dish shape vertically matched to the cloud, `--arm oracle_s`) and carve vote threshold `<arm>_v2` (min_votes 2 for every scan length; shipped 3 / 4 for 48 / 64 frames):
| arm (plates) | rung B: APE / signed | rung P | rung NP | hidden + far at NP | Delta vs T0 at P [CI] | Delta vs the same scans with the shipped setting at P / NP [CI] |
|---|---|---|---|---|---|---|
| T0_so | 12.7 / 9.0 | 10.5 / 10.1 | 6.5 / 4.3 | 13.0 | 0.2 [-2.8, 1.8] | 0.2 [-2.8, 1.8] / 0.9 [-2.3, 2.5] |
| T2_so | 9.5 / 4.0 | 7.7 / 5.6 | 5.0 / 0.4 | 6.4 | -2.6 [-6.7, -0.9] | 0.0 [-2.3, 1.3] / 0.6 [-0.8, 1.8] |
| T6s_so | 14.8 / -11.7 | 6.4 / 2.4 | 4.4 / -0.6 | 5.8 | -3.9 [-7.8, -0.8] | -0.8 [-2.5, 1.2] / 0.1 [-1.6, 1.6] |
| T6_so | 19.5 / -18.2 | 7.2 / 2.8 | 4.5 / -0.3 | 6.0 | -3.0 [-7.3, -0.5] | -0.1 [-1.6, 1.6] / 0.3 [-1.1, 2.0] |
| T6s_v2 | 19.6 / -12.2 | 7.6 / 1.4 | 5.5 / -4.2 | 3.0 | -2.7 [-7.4, 0.1] | 0.3 [-0.3, 1.8] / 1.2 [0.1, 1.8] |
| T6_v2 | 24.4 / -13.1 | 8.9 / 3.1 | 5.8 / -4.1 | 2.9 | -1.4 [-5.8, 1.5] | 1.5 [0.5, 3.5] / 1.6 [0.5, 2.4] |

On plates the support fit is not the problem (`_so` changes nothing beyond 0.9 points; the +20 mL support error found on the interim bowl scene is a bowl effect, out of scope). The vote threshold matters for the cavity but not for the error: min_votes 2 lowers hidden + far at NP to 2.9 - 3.0 % (below the el >= 15 ceiling median 3.1 %, i.e. it also carves voxels the ceiling keeps), and the APE gets WORSE by +1.5 [0.5, 3.5] (P) / +1.6 [0.5, 2.4] (NP) for T6 and +1.2 [0.1, 1.8] at NP for T6s, because with the tighter hull the stock `frac` over-subtracts more (signed -4.1 / -4.2 % at NP). So the shipped vote fraction 0.05 is not what limits complete coverage.

### 1.8 Aside: all dishes (plates + bowls, 40 scenes), computed before the scope change, shown once
| arm (all 40 scenes, 121-122 items; plates + bowls) | B: APE (T0) Delta [CI] / signed | P | NP | hidden + far at NP (T0) |
|---|---|---|---|---|
| T2 | 14.5 (16.6) -2.1 [-7.4, 5.6] / 5.8 | 11.5 (10.9) 0.6 [-4.7, 5.3] / 9.7 | 6.3 (7.1) -0.8 [-3.4, 1.1] / -1.7 | 5.0 (10.3) -5.3 [-6.5, -2.2] |
| T6s | 25.3 (16.3) 8.9 [-1.1, 18.3] / -7.3 | 11.4 (10.9) 0.4 [-5.4, 4.9] / 8.5 | 6.3 (7.1) -0.8 [-3.7, 1.6] / -1.6 | 5.7 (10.3) -4.6 [-6.2, -1.6] |
| T6 | 24.7 (16.5) 8.2 [-2.3, 18.5] / -8.3 | 10.6 (10.9) -0.3 [-6.6, 3.2] / 7.2 | 6.1 (7.1) -1.0 [-4.1, 1.3] / -0.8 | 6.1 (10.3) -4.2 [-5.9, -1.2] |
(`results/lowring/aside_all_dishes/summary.md`: the bowl scenes add the support-fit failure under low views and the rim occlusion; both out of scope.)

### 1.9 Recommendation (plates only), what failed, what was not run
**Capture protocol (plates, simulated iphone_v2 LiDAR).** Scan the usual steep ring and add a LOW ring: about 8 frames at about 20 deg elevation over the full azimuth (the T2 geometry, camera 0.30-0.38 m from the dish centre so that the nearest rim stays >= 0.20 m away) is enough to observe the blind spot: coverage of the seeable surface 0.928 -> 0.990, hidden + far at NP 9.6 -> 4.7 % of V_true against an oracle ceiling of 3.1 % (median, plates), and the gain concentrates on concave items. Going to complete coverage (rings at 15 / 30 / 50 / 70 deg + overhead, 48 or 64 frames) adds 0.008 coverage, -0.6 [-1.3, 0.9] points of hidden + far and -0.3 [-2.2, 1.2] points of APE over T2: effort beyond T2 is wasted on plates (user effort is free, but accuracy does not improve and, in the simulator, the longer walk of pose drift costs 8 points at the shipped sensing). Keep the stock `frac` and the stock carve vote fraction. Expect small APE gains from the views alone (P -2.6 [-6.2, -0.6], NP -1.2 [-4.4, 1.2], B not significant): what the views remove (about 5 points of cavity, median) is partly handed back by the hidden-volume subtraction that was sized for the blind spot. The remaining error after complete coverage is the unseeable residual (median 3 %, heavy tail up to about 55 % on piles / rolls / wings), which is a shape-prior problem, not a coverage problem.
**What failed / limits.** Nothing crashed (0 error rows; renders 40 / 40 for T2 and T6); the T6 / T6s B-rung degradation is the simulator's per-frame drift plus carve / plane flips (not a coverage effect); the pose-drift confound cannot be separated at B without a drift-per-time model (not built); n = 21 scenes gives B-rung CIs of about +-8 points; plate APE at B is dominated by sensing noise; the `iphone_v2` grazing-view model is deliberately noisier on horizontal surfaces (1.9x amplitude at 70 deg incidence) and low frames see about 28 % of their pixels without LiDAR return (no geometry behind the HDRI); direction-based oracle (orthographic rays, finite set) is an upper bound of the unseeable residual; the shared frames of an arm carry independent per-frame noise draws (finalize noise stream is data dependent; amendment (ii)); T0 reproduction of the stock scans verified on 3 scenes by re-render and on all 40 by the shared frames of T2 (masks differ by <= 4 pixels in 20 scenes, clean depth up to 0.064 m at one edge pixel).
**Not run / handed off (see `$S/lowring/STATUS.md`, `/home/nate/data/foodseg_main/lowring/STATUS.md`).** T5 + T4 (steep v2 orbit, with and without the low ring; 10 of 40 scenes rendered, plates only needed), T6x (96 frames), T1 swap (1 scene) and T3 (30 deg add) dropped by the priority order; the SAM-mask replay (T0 replay done: `$S/lowring/vol_sam/sam_T0`; T2 / T6 dumps and replays not run: H7 untested); the far-cavity voxel attribution of docs/FAR_FIX.md (not cheap: needs a copy of the budget's far enumeration; the oracle residual covers the question at item level); TEST untouched; TrueDepth and real scans untested.

Raw per-scene run files of the arms (`out/`, 1,200 files, 13.7 MB; copies from scratch, sha256 manifest): `results/lowring/raw/out/` (see its README.md).
