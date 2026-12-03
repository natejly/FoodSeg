# Bayesian multi-view fusion and information gain (bayesfuse)

Status 2026-12-03. Section 0 (model forms, fits, metrics, paired design, strata, decision rules) is committed BEFORE any DEV item is scored with the belief; sections 1+ (results) are appended after the runs and
never edit section 0 (amendments get their own dated entry at the end of section 0). Simulated scans only unless stated (MetaFood3D plated scenes rendered by the thesis generator, 24 views, LiDAR profile `iphone_v2`;
tdsim dense scenes; `lidar_v3b`); the two real scans are an anecdote (4 weighed items).

Code: `pipeline/eval/bayes_belief.py` (belief, noise model, correlation deflation, priors, Monte Carlo), `bayes_capture.py` (capture of the stock carve grids, views and exact per-voxel truth through the surfbias
harness), `bayes_fit.py` (fits on TRAIN), `bayes_run.py` (belief per item), `bayes_ig.py` (information gain, greedy selection, next-best-view), `bayes_score.py` (statistics), tests
`pipeline/tests/test_bayes_belief.py`, cluster scripts `scripts/bouchet/bayes_*.sbatch`. Nothing in `pipeline/foodscan/` is edited or added (fingerprint untouched). Local outputs `/home/nate/data/foodseg_main/bayes`,
cluster `$S/bayes` (job prefix `bayes_`), STATUS in both.

## 0. Pre-declaration

### 0.0 Question, and what to expect (written before data)
The owner's question: because we have multiple views, could a Kalman-filter-like sequential fusion into a 3D belief with uncertainty, and information gain, help (which views matter, which view next, when is a scan good
enough)? TSDF fusion is already a per-voxel running weighted average (a static-state Kalman filter with heuristic weights), and two earlier results say that less noise does not help the volume (a fused / rendered
depth with lower error made the volume about 2 points worse, `docs/GS_RECON.md`; learned depth upgrades did not help). So the value is not expected to be "less noise". The established budget
(`docs/SURFACE_BIAS.md` sections 2, 5b) says the error is volume no camera saw (`hidden` + `far`); an occupancy belief with uncertainty is the object that represents exactly that.
**Stated expectations.** (A) the expected volume of the belief will probably NOT beat the stock estimators in median APE (the unseen volume needs a prior either way, the stock `frac` already is one, and every earlier
single-term fix was a compensation); the deliverable of A is the predictive interval and its calibration, and the honest unseen / observed split. (B) and (C) have the best odds: the only inference-time quantities that
predicted the unseen volume are view geometry (lowest camera elevation, carve margin, hull exposure), and a belief-based gain is a view-geometry quantity computed from what is actually unobserved. Nulls will be reported as nulls.

### 0.1 Data, splits, what is fitted where
* DEV = the 40 scenes of `/home/nate/data/foodseg/lists/local_all.txt` (the shipped DEV-40 of `docs/DISH_SURFACE.md`, `docs/SURFACE_BIAS.md`; 121-122 scored items), GT instance masks, oracle names, learned correction OFF,
  rungs B (shipped poses + noisy depth, shipped refinement), P (GT poses), NP (GT poses + clean depth): `eval.volseg_run` rungs through `eval.surfbias_run`, unchanged. Items owned by more than one GT item are skipped (as stock).
* TRAIN = the 35 local nightgen train scenes (`/home/nate/data/foodseg_main/surfbias/ng_train.txt`), same harness, rungs B, P, NP pooled. **Everything fitted is fitted on TRAIN only** (ISM constants, prior table, the
  predictive-interval constants, the rescan-flag threshold); DEV is never used for a fit. TEST (scene number N % 4 in 2, 3; the dense scenes s903922, 926, 927, 930) is not touched.
* Dense pool (C1): the smooth-path dense tdsim scenes with N % 4 in {0, 1}: s903921, 924, 925, 928, 929, 932, 933 (7 scenes; the other 4 of the 11 dense scenes are TEST by the project rule and are not used), 96 frames,
  `$S/tdsim/views96s/lidar_n96_resc` (drift rescaled so the total drift over the orbit equals the 24-frame scan: the physically consistent arm of `docs/TRUEDEPTH_SIM.md`).
* Low-ring pool (C1, C2): `$S/lowring/arms/{T0,T2,T5,...}/scans/<scene>` of the 40 DEV scenes as they complete (`docs/LOW_RING.md`); T0 = the stock scans.
* Sensor shift (A3): tdsim DEV scenes (29, 93 items) re-finalized with `lidar_v3b` nominal, `$S/lidarsim/var/v3b_nom/<scene>` (and the iphone_v2 scans of the same scenes), GT masks.
* GT poses of every frame subset come from the generator spec (`eval.gsr_common.gt_poses`, installed into `volseg_run.setup` by `bayes_capture --spec-gt`; the `gt_poses` of `sam3d_synth_drift` is wrong for subsets); verified once on a subset before use (the script prints the max deviation from the spec-based poses and the harness reconstruction).
* Statistics: scene-clustered bootstrap, 2000 resamples, seed 0, scenes resampled, percentile 95 % CI; paired on (scene, item id); APE_i = 100 |V - V_gt| / V_gt, signed_i = 100 (V - V_gt) / V_gt (V_gt = the mesh volume of `gt.json`); a signed bias is
  reported next to every APE; headline statistic = delta of medians over the matched items, with the mean of the paired item differences and the share of items improved next to it.
* Strata (fixed now): plate / bowl; convex / concave (convexity = V_gt / hull volume, split at the median of the DEV items); the 10 items with the largest `far` at each rung (the FAR_FIX definition; selected on the stock row, so
  flattering to any arm by regression to the mean: labelled); carve / plane path of the stock gate (B only).

### 0.2 The belief (all forms fixed here)
**Grid.** The candidate voxels of the stock carve of the item (`foodscan.volume.carve_item_volume`: 2 mm voxels in the plan basis, columns under the plan footprint of the item's fused points closed by one cell and hole-filled,
up to the per-cell maximum height of the points, from the support surface the pipeline used), rebuilt from the surfbias capture; the stock owner filter (nearest food point of the fused cloud belongs to another item) sets p = 0
for that voxel. For items the stock gate sends to plane closing (31 % of the B items) the grid is the cap prism of `surfbias_run._plane_capture`, with the views of the scan (the belief is path-free).
**Evidence of one view for one voxel** (centre at camera depth z, projected to the nearest depth pixel, measured depth d > 0, per-pixel sigma s, half voxel delta0 = 1 mm; nothing outside the frustum / without a return / on pixels
rejected by the stock confidence gate):

    c = P(true surface behind the voxel by more than delta0) = Phi((d - z - delta0) / s)             (free-space evidence, voxels in front of the measured surface)
    b = P(|true surface - z| <= delta0) = Phi((d - z + delta0) / s) - Phi((d - z - delta0) / s)       (occupied evidence in a band at the surface; set to 0 on pixels whose measured point is within max(3 mm, 2 sigma0) of the support surface: a hit on the dish is not food)
    behind the surface (z > d + delta0): c and b are the Gaussian tails only, i.e. NO evidence.

**Sequential Bayes.** L_i = L_prior(zone_i) + w ( - lam_f nF_i + lam_o nB_i ),  nF = sum over views of c, nB = sum over views of b,  p_i = expit(L_i). Because log-odds increments add, the sequential recursive-Bayes update
equals the batch sum for any view order (a unit test), and the belief after any subset of views is the same object (used by C).
**Noise model, per pixel.** s = sigma0 x g_inc x g_edge x g_conf x g_range, floor 0.5 mm: g_inc = sqrt(1 + ((inc - 45 deg)+ / 15.7 deg)^2) (the iphone_v2 simulator's incidence law, `docs/LOW_RING.md` 0.3; inc from the Gaussian-smoothed
depth map normal); g_edge = 1 + (G_e - 1) exp(-e / 1.5 px), e = distance to a 4-neighbour depth jump > 1 cm, G_e = 3.4 (iphone_v2 error maps edge band 6.70 / flat 1.98 mm, `docs/LIDAR_SIM_V3.md` 4b), 5.3 (v3b: the v3p
numbers 6.01 / 1.13), 8.3 (real ARKit room scale 111 / 13.3 mm); g_conf = 3.1 / 4.4 / 4.4 for confidence < 2 pixels (iphone_v2 / v3b / real; relevant only when the view policy admits confidence-1 pixels); g_range = sqrt(z / median z).
sigma0 options: **`scan` (primary): the scan's own estimate `foodscan.volume.depth_noise_sigma`** (the same per-ray noise the stock margin is built from, inference time; floored at 0.5 mm), `doc_v2` 1.8 mm (iphone_v2 documented axial amplitude), `doc_v3b` 2.68 mm
(lidar_v3b P8 multi-view residual; real target 1.88 mm), `doc_real` 1.88 mm.
**Correlated error between frames: declared forms, compared.** The evidence of N correlated views is deflated by w = n_eff / N, n_eff = N^2 / sum_ij rho_ij (variance of the equally weighted mean of N unit errors with correlation
matrix rho), applied to the whole evidence sum (tempering). Variants: `indep` w = 1; `doc` rho(dt) = the documented real ARKit temporal correlation 0.55 / 0.47 / 0.39 / 0.30 / 0.22 at 0.1 / 0.2 / 0.3 / 0.6 / 0.9 s (1 at 0, linear
interpolation), beyond 0.9 s exponential decay with tau 1.0 s to a declared floor 0.10 (an assumption standing for the persistent low-frequency bias: the data stop at 0.9 s), time from `frames.jsonl` timestamps; `sim` rho = 0.45
constant (the simulated scans' own lag-1..3 correlation, iphone_v2 0.47 / 0.40 / 0.36, v3b nominal 0.60 / 0.53 / 0.49, `docs/LIDAR_SIM_V3.md` section 9). The bias of the sensor is not a separate state: it is inside sigma0 (`scan`
measures the residual about zero, so a per-view offset counts as noise, as in the stock margin) and inside the deflation (the floor). **Primary: `doc`.** Because lam_f, lam_o are fitted at N = 24 where w is nearly constant, the
test that separates the variants is the extrapolation to other frame counts (0.6 and C1).
**Zones and priors.** Rim height h_rim = 10th percentile of the heights of the observed-surface voxels (nB >= 1 view-equivalent) within 6 mm of the footprint outline (fallback: the item's maximum height); u = max(h_rim - h, 0) in mm,
e = distance to the footprint outline in mm. Zone A = u = 0 (interior behind / above what a camera saw): logit prior theta_A (fitted scalar). Zone B = u > 0 (the unseen underside), 25 bins u in [0,2,4,8,16,inf) x e in [0,2,4,8,16,inf).
Prior options for zone B: `fit` (primary) = the fitted table theta_B (mean true occupancy as a function of height below the visible rim and distance to the outline, fitted on TRAIN); `half` = 0.5; `frac` = the stock `frac`
expressed as a prior: pi_B chosen per item so that the expected removed volume in zone B equals phi x footprint area, phi = 1.19 mm (the stock hidden model). The zone structure (rim percentile, 6 mm outline band, bin edges) was
set before any fit and checked on analytic shapes (a mushroom and a cylinder; `test_bayes_belief.py`) and one TRAIN scene (smoke test); nothing was tuned on DEV.
**Observed.** A voxel is directly observed when nF + nB >= 1 view-equivalent (soft counts, untempered).
**Outputs per item** (mL, voxel volume 8 mm^3): expected volume V_E = sum p vox^3; V_obs = sum over observed voxels, V_unobs = the rest; zone-B expected volume; **unseen empty volume** U_hat = sum over unobserved zone-B hull
voxels of (1 - p) (the expected overcount of the hull in the blind region; the quantity compared with the truth `hidden + far`); unseen share = V_zoneB / V_E; unobserved share = V_unobs / V_E; belief entropy (bits) and per mL; the fraction of hull voxels observed.
**Predictive interval: Monte Carlo with spatially correlated draws.** Gaussian copula: g = unit-variance Gaussian random field (white noise smoothed by a Gaussian of length ell), voxel occupied iff g_i < Phi^-1(p_i(kappa)),
p_i(kappa) = expit(L_i + kappa [unobserved]), kappa ~ N(0, tau^2) drawn once per draw for the whole item (the uncertainty of the prior itself: how hollow this item's underside is). 300 draws; the interval at level q is the
(1 - q)/2, 1 - (1 - q)/2 quantile pair of the draw volumes. Independent voxels (ell -> 0, tau = 0) give intervals that are too narrow by construction and are reported as a control. (ell, tau) are the only two interval constants: chosen on TRAIN
by the smallest mean |empirical - nominal| coverage over the 50 / 80 / 95 % intervals on the grid ell in {4, 8, 16} mm x tau in {0, 0.5, 1, 2} (pooled B / P / NP; ties to the smaller values).

### 0.3 Fits on TRAIN (procedure)
For every captured item a random sample of at most 3000 candidate voxels (owner-ok) with (zone, nF, nB, f), f = the true occupancy fraction of the voxel from the exact truth solid (`eval.surfbias_truth`, sub-sampled 3 x 3 x 3, the
registration of the budget). Minimise the soft-label cross-entropy of expit(theta_zone - w lam_f nF + w lam_o nB) against f over lam_f, lam_o >= 0 (log-parametrised), theta_A and (prior fit) the 25 theta_B, ridge 1e-3, L-BFGS-B; one fit per
(corr variant x prior option), noise = `scan`. Frozen parameter files are committed (`results/bayes/params_<corr>_<prior>.json`) with the TRAIN loss, mean predicted vs mean true occupancy by zone, BEFORE any DEV score is computed
(amendment 1 below).

### 0.4 Tests of part A (belief as a volume estimator), on DEV-40, GT masks
1. **Expected volume vs the stock estimators.** Per-item APE and signed bias of V_E (primary config: noise `scan`, corr `doc`, prior `fit`) against the shipped stock volume of the same item (`v_final_ml` of the budget row: carve path
   = carve - shell - frac, plane-closing path = the plane estimator) at B, P, NP, paired on (scene, item), scene-clustered CI of delta of medians (belief - stock); strata of 0.1. Secondary arms (same table): corr `indep` / `sim`, prior `half` / `frac`.
   **Decision (the SURFACE_BIAS 0.4 rule):** "the belief beats stock" iff the paired CI of delta median APE excludes 0 on the improving side at >= 2 of the 3 rungs and is not significantly worse at the third; "ties" iff all CIs include 0 and
   |delta| < 3 points at the point estimate; "worse" if the CI excludes 0 on the worsening side at >= 2 rungs; otherwise "mixed". An arm that helps at B only is a compensation.
2. **Calibration of the interval.** Empirical coverage of V_gt by the 50 / 80 / 95 % intervals at B, P, NP, with a scene-clustered bootstrap CI of the coverage, and the median relative width (width / V_gt) at 80 %. **"Calibrated"** at a rung iff the nominal
   level lies inside the CI of the empirical coverage at all three levels; "overconfident" if the CI upper end is below nominal at >= 2 levels; "too wide" if the CI lower end is above nominal at >= 2 levels. Controls: independent voxels (ell = 0, tau = 0)
   and the trivial interval stock x (1 +- k), k fitted on TRAIN for 80 % coverage of the stock volume; compared by the mean interval score (Winkler, alpha 0.2).
3. **Sensor sensitivity (lidar_v3b nominal, tdsim DEV, 29 scenes / 93 items, rungs B and P, GT masks).** Same tables with the TRAIN-fitted constants unchanged and noise models `scan`, `doc_v3b` (set from that sensor's documented statistics), `doc_v2` (the
   wrong sensor), against stock on the same items; the iphone_v2 scans of the same scenes as the in-recipe reference. Decision: the model is "robust to the assumed sensor" iff the coverage CIs and delta-APE CIs of `scan`, `doc_v3b` and `doc_v2` overlap
   pairwise at every level (all three arms called calibrated / not by the rule of test 2 identically).
4. **Correlation handling.** Independent vs deflated: per-voxel log-loss and Brier score against f of the belief (corr `indep` / `doc` / `sim`) on the dense DEV scenes at 12, 24, 48 and 96 frames (the fits are at N = 24), plus the coverage
   of test 2. "Deflation is supported" iff at k = 96 the paired (per item) log-loss difference indep - doc has a scene-clustered CI above 0 and at k = 12 it is not significantly below 0.
5. **Real scans (anecdote).** The 2 real scans of `docs/REAL_CHECK.md` (kiwi 95 g, sweet potato 270 g on a plate and on a paper towel; truth volume = mass / handbook density 1.0 and 1.1 g/mL): expected volume and the 50 / 80 / 95 % intervals with noise
   `scan` and `doc_real`, 4 numbers, no statistics.

### 0.5 Part B: the belief's uncertainty as an error predictor (DEV-40, rungs B, P, NP, GT masks)
Scores per item (all inference-time): s1 = U_hat / V_E (expected unseen empty share), s2 = unseen share (zone-B volume fraction), s3 = belief entropy per mL, s4 = unobserved share. Baselines: the frozen view-geometry model of the surfbias joint analysis
(`results/surfbias/joint/joint_cv.json`, model `view`: footprint, lowest camera elevation, carve margin; its predicted unseen volume / V_E) and the lowest camera elevation alone. Targets: (T1) the stock APE of the item, (T2) the true unseen volume
U = `hidden` + `far` of the budget row (mL and % of V_gt). Statistics: Spearman rho with scene-clustered CI; AUROC and precision / recall for flagging the worst 20 % of items by APE (per rung) at a TRAIN-fitted threshold (the 80th percentile of
the score over the TRAIN items of the same rung: the flag does not use DEV labels) and at the DEV 80th percentile (top-20 % rule); precision is compared with the base rate (0.20 by construction of the target). Incremental value: AUROC of the logistic
combination (score + view features, 5-fold cross-fit grouped by scene) vs the view features alone. **"Predicts error"** iff rho(T1) has a CI excluding 0 and AUROC > 0.5 with the CI excluding 0.5 at >= 2 of 3 rungs; "predicts the unseen volume" iff the same
holds for T2; "adds to view geometry" iff the combined AUROC exceeds the view-only AUROC with a CI of the paired difference excluding 0 at >= 2 rungs.

### 0.6 Part C: information gain and view selection
**Gain (declared approximation, `bayes_ig.py` docstring).** IG(v) = sum_j T_j(v) g(p_j) over belief voxels, T_j the probability that voxel j is the first surface on its pixel ray (product of 1 - p along the ray through belief voxels and the fused
dish / clutter voxels, opaque; space outside the hull is free), g(p) = H_b(p) - [ (1 - p) H_b(expit(L - w lam_f)) + p H_b(expit(L + w lam_o)) ] (the entropy lost if the view observed the voxel once with the fitted evidence strength), voxels outside the frustum or outside
0.15-0.80 m get 0; view quality (incidence, range) is not in the gain. Normalised per item by the hull volume (bits per mL) and averaged over the items of the scene (equal weights).
**C1 offline selection.** Pools: the 7 dense DEV scenes (96 frames) and the low-ring T2 / T5 scans (32 frames); k in {8, 12, 16, 24}. Arms: greedy IG (the belief after each pick is updated with the picked frame's recorded evidence, sequential Bayes; candidate frames are
scored from their pose only; planning grid = the item grid of the full pool at rung P, fused from all frames: an information advantage of IG over the other arms that is stated), uniform in time (`subset_indices`: evenly spaced, one deterministic subset), random (20 draws without replacement,
fixed seeds). Outcomes per item: (i) remaining unobserved volume of the pool-grid belief with the chosen frames (unseen empty U_hat and unobserved hull volume), (ii) the stock volume stage re-run on the chosen frames (GT masks; rungs P and B; per-item APE and signed
bias; truth `hidden + far` from the budget). Paired by (scene, item): IG - uniform, IG - the item's mean over the 20 random draws, scene-clustered CI. **"IG beats uniform"** at a k iff the paired CI of delta median APE excludes 0 below 0 at both P and B, and "IG matches the
24-frame stock accuracy with fewer frames" iff there is k < 24 whose IG median APE minus the uniform-24 median APE has a CI upper end <= +2 points at both P and B. "IG picks low views": the mean elevation of the chosen frames and the share of the 8 low frames chosen in T2 / T5
(k = 8, 12, 16) against the random draws (permutation p).
**C2 next-best-view.** After the stock frames (24 at rung B), for every item the gain of cameras on a hemisphere (24 azimuths x elevations 10, 20, ..., 80 deg, stock distance = the median camera distance to the item centre, aimed at the item centre), from the belief only (no
GT, no rung beyond the stock capture); aggregated by elevation, plate vs bowl, convex vs concave, the 10 heaviest-far items. **Validation against the low ring:** per item the predicted gain of the 8 ACTUAL low-frame poses of arm T2 (belief from the T0 frames) against the actual
change T0 -> T2 of (a) the unseen volume (hidden + far at NP, mL and % of V_gt) and (b) the strict APE at B and P: Spearman rho with a scene-clustered CI; "the predicted gain tracks the actual gain" iff rho > 0 with the CI excluding 0 for (a).
**Compute.** CPU time per frame of the belief update and of the gain of one candidate / a 192-camera map is MEASURED on this machine (single thread, `time.process_time`, no GPU) and reported as is; nothing is said about a phone beyond the ratio of the measured work to the numbers of voxels
and pixels.

### 0.7 Not in scope
Naming (the sibling track gets the sequential-Bayes naming arm); pose filtering (ARKit already runs a visual-inertial filter, two tracks covered pose refinement); replacing the depth fed to the stock volume stage by a smoothed depth (shown to hurt). TEST is not run. The belief is never used to change the shipped volume.

*Amendments to section 0 (dated, appended only):*

* **Amendment 1, 2026-12-03 (clock 16:00 EST), after the TRAIN capture and BEFORE any DEV item was scored with the belief (code 89a397ab).** Model-form refinements made on TRAIN only (a first fit on the 15 TRAIN scenes then captured, soft-label cross-entropy
  0.497, showed a mis-calibrated outline band and a different value of the evidence in zone B): (i) the zone-A prior is a logit per outline-distance bin (e in [0, 3, 5, 8, 16, inf) mm, 5 values) instead of one scalar; (ii) the evidence strengths are per zone
  (lam_f^A, lam_f^B, lam_o^A, lam_o^B) instead of two scalars. Everything else of 0.2 / 0.3 stands (zone-B table 5 x 5, rim rule, noise model, deflation forms, observed threshold). Fits on ALL 35 TRAIN scenes, rungs B / P / NP pooled (captured on the cluster, reproducing the local captures to 1e-7 mL),
  993,848 sampled voxels, soft-label cross-entropy (const-occupancy baseline 0.632): primary (corr `doc`, prior `fit`) **0.4734**, `half` 0.5109, `frac` 0.5614; the corr variants have the same loss at N = 24 (0.4734 / 0.4736 / 0.4736 for `doc` / `indep` / `sim`; the refit absorbs
  w, e.g. lam_f^A 0.839 (w = 0.283) vs 0.237 (w = 1) vs 2.69 (w = 0.088): 0.839 x 0.283 = 0.237), so the variants are separated only by their behaviour at other frame counts (test 4), as declared. Primary constants: lam_f^A 0.839, lam_f^B 0.113, lam_o^A 0.022, lam_o^B 3.54, theta_A =
  [0.86, 1.78, 2.25, 2.65, 2.73]; mean predicted vs mean true occupancy on TRAIN: zone A 0.789 / 0.790, zone B 0.524 / 0.524. Frozen files: `results/bayes/params_<corr>_<prior>.json` (9 files, each with its TRAIN loss and zone calibration). The interval constants (ell, tau) follow in Amendment 2 (TRAIN grid search running).

* **Amendment 2, 2026-12-03 (clock ~16:40 EST), BEFORE any DEV volume error, interval coverage or error-predictor number was computed (code of the next commit).** What I looked at first, stated plainly: after Amendment 1 I inspected BELIEF-ONLY quantities (no stock volume, no APE) of
  subsets of the 96-frame pool of ONE DEV dense scene (s903921: observed share, per-voxel log-loss against the exact occupancy, entropy) to debug the selection code. Three defects showed up, all fixed here, each justified on TRAIN:
  (1) **Rim rule made scale free.** The declared rule (outline voxels with nB >= 1 view-equivalent) finds no rim for noisy scans (the dense pool's own sigma_hat is 11 mm: nB per view is about 0.07) or for fewer than about 24 frames, and then zone B was 99 % of the hull. New rule: outline voxels
  (within 6 mm of the footprint outline) count as observed surface when nB >= 0.25 x the 90th percentile of nB over the outline, and a rim is found only if that percentile is >= 0.2; the rim is the 10th percentile of their heights, fallback unchanged. TRAIN loss 0.4734 -> 0.4638.
  (2) **Free-space margin kappa.** c = Phi((d - z - delta0 - kappa s) / s) with kappa chosen on the TRAIN cross-entropy over {0, 0.5, 1.0, 1.5}: 0.4638, 0.4512, 0.4398, 0.4368; **kappa = 1.0** (rule: smallest loss, ties within 0.003 go to the smaller kappa; it equals the stock carve's margin of one sigma_hat). Reason, measured on TRAIN: with kappa = 0 a voxel AT the surface collects c about 0.45 per view, the
  sum over views saturates and cannot separate "at the surface" from "in front of it"; at rung B the zone-B occupancy did not fall with nF (f = 0.45 at nF >= 8) while it fell to 0.07 at NP, so the pooled fit set lam_f^B to 0.008 (carve evidence ignored in the blind zone). With kappa = 1 the mean predicted vs true occupancy per rung is B 0.640 / 0.657, P 0.683 / 0.683, NP 0.693 / 0.679 and nF >= 8 voxels are empty (f <= 0.02) in every rung.
  (3) **Information gain v2.** The selection of C1 is run in two versions on the same pool: v1 = as declared in 0.6 (the candidate's evidence strength is the current deflation w) and v2 = the deflation of the set INCLUDING the candidate (a frame adjacent in time to chosen ones adds less; v1 picked consecutive frames and was not better than uniform on the belief metrics of that one scene). Both are reported (`ig` = v1, `ig2` = v2); the decision rules of 0.6 apply to each, v2 is labelled "amended after seeing v1".
  **Refit** of all 9 variants with the new noise model `scan` (kappa 1): soft-label cross-entropy (constant baseline 0.632) `doc`/`fit` 0.4398, `half` 0.4602, `frac` 0.4933; `indep`/`fit` 0.4400, `sim`/`fit` 0.4400 (identical at N = 24 as before). Primary constants: lam_f^A 2.343, lam_f^B 1.068, lam_o^A 0.006, lam_o^B 0.322, theta_A = [1.17, 1.77, 2.13, 2.41, 2.52].
  Frozen files `results/bayes/params_<corr>_<prior>.json` overwritten (the Amendment 1 versions are in git at b6d68dec). The documented-sigma noise models (`doc_v2`, `doc_v3b`, `doc_real`) use kappa = 1 as well. The interval constants (ell, tau) follow in Amendment 3 (TRAIN grid search re-running with these parameters).

* **Amendment 3, 2026-12-03 (clock ~17:10 EST), after the DEV A1 and B tables and the DEV next-best-view maps (all-voxel gain) had been read, BEFORE any C1 stock-volume result, any lowring comparison and any interval coverage was read.** Disclosure: the part-B and A1 scoring of 0.4 / 0.5 ran with the Amendment-2 constants (results in section 1 as they come);
  the DEV next-best-view maps of the declared all-voxel gain (hemisphere of 24 azimuths x 10..80 deg, stock distance) show the HIGHEST mean gain at 50-80 deg (about 1.25 bits per mL) and the LOWEST at 10 deg (0.87), i.e. the all-voxel entropy gain is dominated by the uncertain surface voxels (position uncertainty of the visible surface at a noise level of 3-8 mm) and not by the blind underside. I therefore add,
  as a post hoc variant labelled as such, **gain restricted to unobserved voxels** (`only_unobs`: the sum of T_j g(p_j) runs over voxels with nF + nB < 1 view-equivalent only; the ray still passes through every belief voxel). C1 gets a third selection arm `ig3` (v2 deflation + this restriction); C2 reports both maps (`map`, `map_unseen`) and the predicted gain of the low ring both ways. The declared all-voxel arms (`ig` = v1, `ig2` = v2) stay and are reported; no arm is dropped or hidden.

* **Amendment 4, 2026-12-03 (clock ~17:25 EST), BEFORE any DEV interval coverage was computed.** The interval constants, from the declared TRAIN grid search (`results/bayes/mcfit.json`: primary parameters, every second TRAIN item, 100 draws, rungs B / P / NP pooled, 192 item-rungs): **ell = 8 mm, tau = 1.0** (TRAIN coverage of the 50 / 80 / 95 % intervals 0.536 / 0.766 / 0.844,
  mean absolute coverage error 0.059; neighbours: tau 0.5 0.066, tau 0 (no shared offset) 0.073, ell 4 mm 0.118-0.377, ell 16 mm 0.139-0.144 over-covers at 0.93 for the 80 % interval). TRAIN coverage at 95 % is already only 0.844 with the best pair: the interval constants cannot make the TRAIN coverage nominal, so a "calibrated" verdict on DEV is not expected at 95 %. 300 draws are used for the DEV intervals, seed = item id.
