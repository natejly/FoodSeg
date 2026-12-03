# Low-ring capture study (lowring): does a low-elevation ring of views remove the largest remaining volume error?

Status 2026-12-03. Section 0 (hypotheses, arms with exact parameters, metrics, design, strata, decision rule, fixed procedure) is committed BEFORE any arm is rendered; sections 1+ (results) are
appended after the runs and never edit section 0 (amendments get their own dated entry at the end of section 0). Simulated scans only (BlenderProc renders of MetaFood3D meshes, LiDAR profile
`iphone_v2`); no real scan is involved; TrueDepth is not measured.

Code: `pipeline/synth/lowring.py` (arms, low-frame sampler, clutter rule), `pipeline/synth/lowring_batch.py` (re-render of a settled stock scene), hooks in `synth/spec.py` (`orbit_poses(info=)`),
`synth/spec_hard.py`, `synth/batch.py` (`--lowring ARM --from-settled ROOT`), tests `pipeline/tests/test_lowring.py`; analysis `pipeline/eval/lowring_*.py`; cluster scripts
`scripts/bouchet/lowring_*`; results `results/lowring/`. Nothing in `pipeline/foodscan/` is edited or added (fingerprint untouched).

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
