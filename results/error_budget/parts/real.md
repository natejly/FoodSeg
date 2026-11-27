# Error budget, REAL scans (part `real`)

Scope: volume only, default `foodscan.run_meal` (`--volume auto`, shell 0.7 mm, k = 1, pose correction OFF), nothing in `pipeline/foodscan/` changed.
Everything below is read from files under `results/error_budget/real/`; "MEASURED" = a run of the unchanged pipeline on the real scans, "SENSITIVITY" =
I perturbed one stage and re-ran it (no ground truth for that stage exists on real scans), "ESTIMATE" = simulation, "INFERENCE" = my reading, not a measurement.

## 0. Bottom line

1. The real evidence is **2 scans, 4 item-measurements** (kiwi, sweet potato, scanned twice as one meal). No other real scan has a volume. **The GT volumes are not measured**:
   no displacement or caliper record exists; they are consistent with weighed mass / an assumed density (95 g / 1.05, 270 g / 1.0714). GT uncertainty is therefore plausibly 3-7 %, the same size as the 5 % target.
2. Default (MEASURED, reproduced; 8 replicate runs, sd 0.1 %): kiwi / sweet potato signed error **+0.3 / +10.5 %** (212836) and **-4.2 / -3.4 %** (213105); median APE 3.8 %, mean 4.6 %, median signed -1.6 %.
   n = 4 cannot support or refute "< 5 % median APE" (consistent true median APE: 1 to ~12 %, section 6).
3. The default is a **balance of two large opposite errors, sitting on two cliffs** (SENSITIVITY): carve margin (sigma_hat 4.4-5.5 mm real vs 2.0 mm in the sim) moves volume by about 4-5 % per mm; the shell
   correction switches off at margin > 4.5 mm and 213105 sits at 4.4 mm (a 0.1 mm plane change flips it: +9 % on the kiwi); the auto-carve gate (gap <= 210 deg) is evaluated around the mean of ALL points above the table,
   which on 212836 is 10 cm from the food and gives 198 deg although the cameras surround the food (11 deg): +2 mm on the plane switches carving off (sweet potato -21.7 %).
4. Simulator fidelity (MEASURED): real sigma_hat 4.4 / 5.5 mm vs 2.0 mm in the headline sim (the only sim condition close to real, `ipad`, 6.1 mm). The real depth error is mostly low-frequency (per-scan offset -2.1 / -2.5 mm, view-to-view offset sd 0.8-6.4 mm,
   support not flat) not Gaussian white noise and not flying pixels (real flying-pixel rate about 1e-5 of valid pixels).
5. To tell a true 5 % from a true 8 % median APE with 90 % power I estimate **about 120 independent items (about 40 scans of 3 items; about 60 scans if scene correlation is rho = 0.3)**; to certify < 5 % when the truth is 4.1 %, > 160 items (ESTIMATE, section 7).

## 1. What real volume ground truth exists (n and source)

| source | scans | items with volume GT | GT source |
|---|---|---|---|
| `data/demo_truth.json` (file mtime 2026-10-18 09:50, untracked) | 20261017_212836 (plate), 20261017_213105 (paper towel) | kiwi 90.5 mL / 95 g, sweet potato 252 mL / 270 g, both scans | "user's brief" (`docs/midterm/CHALLENGES.md` C-note); mass 270 g confirmed by Nate 2026-10-18. Volume provenance undocumented |
| `data/calibration.csv`, `data/meals.csv` (local and cluster) | none | header only, 0 rows | the protocol (`docs/collection_protocol.md`: soda can 355 mL, box, measuring cup, 5 scans each) was never executed |
| other scans in `data/scans` (local and cluster `$PROJ/data/scans`, scratch `real_alt/scans`): 20261002_210342 (Cutwater 4-pack box), 20261017_201428 / 201507 / 201530 / 202343 / 202402 (runaway) / 203105 / 203137 | 8 | **0** | pose-refinement test scans (`docs/progress_report_2026-10-17.md` lines 64-87); the box scan has no recorded dimensions |
| `results/sam3d_real*`, `data/sam3d_real*`, `results/real_*`, `results/demo*` | the same 2 scans | same 4 items | all use `demo_truth.json` |

So **n = 2 scans / 4 item-measurements; nothing to add**. `docs/progress_report_2026-10-17.md` line 108 calls the true volumes "my estimates, not measured `[unc]`" (about 255-280 and 90 mL) and the later 90.5 / 252 are the same
estimates made exact. INFERENCE: 95 g / 90.5 mL = 1.0497 g/mL and 270 g / 252 mL = 1.0714 g/mL, i.e. the table densities used in `docs/midterm/RESULTS.md` line 264-267 (kiwi 1.05, sweet potato 1.07): the GT volume is probably mass over a handbook density, not a measurement.
Uncertainty I can state: scale resolution 1 g (about 1 % of the kiwi); handbook density of whole kiwi / sweet potato varies about 1.0-1.1 g/mL between sources (my general knowledge, not from a repo file), so 3-7 % common-mode error is plausible.
Effect on the default errors (MEASURED, GT x f common mode, `tables.md`): median APE 5.8 / 3.6 / 2.3 / 3.8 / 6.6 / 6.6 / 8.0 % for f = 0.93 / 0.95 / 0.97 / 1.00 / 1.03 / 1.05 / 1.07; the "3.8 %" is not distinguishable from 2-8 %.
**Ask Nate**: was a volume ever measured (water displacement) or is it mass / density?

## 2. Default pipeline on every real scan with volume GT (MEASURED)

Harness: `pipeline/eval/errbudget_real_run.py` calls `foodscan.run_meal._run` on a symlinked copy of the scan with the saved SAM 3 label maps (`results/real_meals/<scan>/masks`, per-frame label maps, the same masks the gate cells used),
`volume='auto'`, no container (plane support), `poses=None` (auto -> ARKit, neither scan is a runaway), voxel 1.5 mm, `nutrition=False`. Cluster job 32865030 (array 0-7, 2 CPUs each, `day`), code = `$PROJ/resume_diag/pipeline` (md5 of `run_meal.py`
identical to the worktree; `volume.py` / `fuse.py` there lack the RNG-seed / canonical-order determinism edit another agent made in the worktree; it does not matter here: 8 replicates per scan have sd 0.06-0.11 % of GT). Local worktree-code runs agree
(212836 kiwi 90.6, sweet potato 278.1; gate_validation 90.8 / 278.8).

| scan | item | GT mL | default mL (mean of 8) | sd mL | signed % | carve sigma_hat = margin | carve used |
|---|---|---|---|---|---|---|---|
| 212836 (plate) | kiwi | 90.5 | 90.7 | 0.10 | **+0.3** | 5.5 mm (shell off: margin > 4.5) | yes (gap 200 deg, gate 210) |
| 212836 | sweet potato | 252 | 278.5 | 0.26 | **+10.5** | same | yes |
| 213105 (towel) | kiwi | 90.5 | 86.7 | 0.09 | **-4.2** | 4.4 mm (shell 0.7 applied) | yes (gap 162 deg) |
| 213105 | sweet potato | 252 | 243.4 | 0.16 | **-3.4** | same | yes |

Median APE 3.8 %, mean APE 4.6 %, median signed -1.6 %, n = 4. Headline in the brief (5.4 % / 3.7 % mean abs err per scan) reproduced: 5.4 / 3.8.
Plane closing for comparison (`--volume plane`, SENSITIVITY row `plane_closing`): +4.4 / -10.3 / -7.1 / -12.1 % (the underside correction is applied there). The plane-closed envelope itself is kiwi 116 mL (+28 %), sweet potato 279 mL (+11 %) on 212836.

## 3. SENSITIVITY oracles (full table: `results/error_budget/real/tables.md`, 50 variants x 2 scans)

Signed % error per item-measurement (kiwi 212836 / sweet potato 212836 / kiwi 213105 / sweet potato 213105), then median APE, median signed, and the change of median APE vs default with the scan-clustered paired bootstrap
(10000 resamples of the 2 scans). With 2 clusters only {A,A}, {A,B}, {B,B} exist, so the "CI" is just the range of those three, not a real 95 % CI. n = 4 for every row. `*` = the auto gate fell back to plane closing in that scan.

| variant | signed % (4 items) | median APE | median signed | d median APE vs default [bootstrap over scans] |
|---|---|---|---|---|
| **default** | +0.3 / +10.5 / -4.2 / -3.4 | 3.8 | -1.6 | - |
| (i) plane lowered 1 mm | +2.4 / +12.9 / +9.7 / +6.5 | 8.1 | +8.1 | +4.29 [+2.29, +4.29] |
| plane raised 1 mm | +0.2 / +9.5 / -9.0 / -7.1 | 8.1 | -3.5 | +4.29 [-0.54, +4.29] |
| plane raised 2 mm | -0.3* / -13.4* / -12.8 / -9.8 | 11.3 | -11.3 | +7.51 [+1.45, +7.51] |
| plane lowered 2 mm | +7.4 / +17.1 / +16.0 / +10.9 | 13.5 | +13.5 | +9.66 [+6.85, +9.66] |
| plane lowered 3 mm | +14.2 / +22.2 / +22.2 / +15.1 | 18.7 | +18.7 | +14.85 [+12.78, +14.87] |
| plane refits (thr 1 / 3 mm, band 10 / 40 mm, seeds, non-robust; d shift -0.8 .. +0.55 mm) | 12 refit rows | median |dV| 0.2 % (max 9.1 % = the shell cliff, 213105 thr 1 mm: margin 4.4 -> 4.6 mm) | | |
| (ii) mask eroded 1 / 3 px | +5.8 / +7.5 / -4.1 / -3.4 ; +12.2 / +5.4 / -4.7 / -3.9 | 5.0 ; 5.0 | +1.2 ; +0.7 | +1.16 [-0.05, +1.26] ; +1.24 [+0.50, +3.39] |
| mask dilated 1 / 3 px | +0.6 / +11.8 / -4.1 / -3.3 ; +4.2 / +7.3 / -3.8 / -2.8 | 3.7 ; 4.0 | -1.3 ; +0.7 | -0.13 [-0.13, +0.84] ; +0.19 [-0.49, +0.34] |
| (iv) shell 0 (shipped 0.7) | +0.1 / +10.4 / +3.4 / +2.0 | 2.7 | +2.7 | -1.08 [-1.08, -0.14] |
| shell 1.4 | +0.2 / +10.5 / -12.0 / -8.9 | 9.7 | -4.4 | +5.88 [-0.07, +6.65] |
| margin k 0.75 / 1.5 (shell shipped) | -12.6 / +1.4 / -6.9 / -5.4 ; +8.2 / +15.4 / +8.8 / +5.4 | 6.2 ; 8.5 | -6.2 ; +8.5 | +2.37 ; +4.71 [+3.30, +6.41] |
| margin k 0.75 + shell 0 | -5.2 / +7.0 / +0.5 / -0.1 | 2.9 | +0.2 | -0.94 [-3.46, +0.72] |
| margin fixed 3 mm / 6 mm | -16.7 / -1.5 / -7.9 / -6.2 ; +2.2 / +11.8 / +7.6 / +4.7 | 7.0 ; 6.1 | -7.0 ; +6.1 | +3.22 ; +2.34 |
| (iii) pose correction ON, shell 0.7 (sigma_hat 1.6 / 3.9 mm) | +11.0 / +4.8 / +3.1 / +1.3 | 4.0 | +4.0 | +0.20 [-1.57, +2.52] |
| pose correction ON, shell 0 (the gate's shipped pairing) | +19.8 / +9.3 / +11.7 / +7.2 | 10.5 | +10.5 | +6.70 [+5.66, +9.17] |

Reading (all SENSITIVITY, none is a measurement of a stage's own error):
- **Plane.** The fit itself is stable (refits move the plane by <= 0.8 mm, median |dV| 0.2 %), but volume responds 3 % (median) to 14.5 % (max) per 1 mm of plane shift, because the shift moves the support AND the table-residual sigma_hat (margin; 5.4 -> 6.1 mm for +1 mm).
  Lowering the plane (more food above it) is always +; raising it is -. The signed responses are asymmetric and jumpy: 212836 sweet potato -0.9 % at +1 mm but -21.7 % at +2 mm, because carving is switched off (section 3a).
  A real plane error of 1 mm (a plausible size: the fused table sits 2.1-2.5 mm below the depth-predicted plane, section 4) is therefore worth 3-14 % of volume.
- **Mask.** Per-item boundary length / area = 1.7-2.5 % area per 1 mask px (0.37 mm at 0.3 m; median areas 17.5k-42.8k px). 213105 is insensitive (|dV| <= 0.6 % up to 3 px, 1.8 % at 6 px). 212836 is erratic and one-sided: eroding the kiwi mask by 1 / 3 / 6 px raises its volume +5.5 / +11.9 / +17.8 %
  (the carved/envelope ratio rises 0.78 -> 0.94, as border columns, where carving removes most, leave the footprint) and dilating by 6 px raises it +14.5 % (footprint +14 %). The default kiwi error of +0.3 % is the minimum of that bowl: INFERENCE, a lucky cancellation, not evidence of a good mask.
  I did NOT measure mask accuracy (no GT masks on real scans); this only brackets sensitivity. Mask boundary quality cannot be scored here.
- **Margin / shell (carve bias).** About +4-5 % per +1 mm margin on every item (fixed 4 -> 6 mm: kiwi 212836 -13.2 -> +2.2). The shell correction (0.7 mm of surface, fitted on MF3D dev) is a +7.6 / +5.4 % step on 213105 and a no-op on 212836 (margin 5.5 > 4.5 mm). With shell 0 and k = 0.75 the four errors are -5 / +7 / +0.5 / -0.1; I mention it only as a sensitivity: it must NOT be adopted from 2 scans (it is exactly the "tune on real" that the brief forbids).
- **Pose.** The pose-correct run reports sigma_hat 1.6 mm (212836) vs 5.5 mm and 3.9 vs 4.4 mm (213105); its own inter-view rms falls 4.9 -> 3.5 and 4.4 -> 3.9 mm (`pose` field in `runs/*.json`). INFERENCE with a caveat: most of 212836's sigma_hat looks like inter-view pose error, but the corrector includes a table-plane term, so the drop is partly by construction.
  With correction the volumes go UP (+11 / +5 / +3 / +1 with shell 0.7; +20 / +9 / +12 / +7 with the shipped shell 0), i.e. a ~1.6 mm margin keeps what a 5.5 mm margin was eroding: the uncarvable underside / hidden volume shows (section 5).

### 3a. Two discontinuities found (MEASURED)
- `auto_carve` gap gate. `run_meal` passes `above.mean(0)`, the mean of every fused point > 3 mm above the support (226 k of 392 k points on 212836: plate, table clutter, room) as the centre. `pipeline/eval/errbudget_real_gate.py` (`gate_centre.json`):
  212836: gap **198 deg** with that centre (10.0 cm from the food, 17 mm above the plane) vs **11 deg** around the food-labelled points and 10 deg around the orbit look-at point; 213105: 162 / 152 / 149 deg (centre 1.4 cm off). The gate limit is 210 deg, so on 212836 a plane change of 1-2 mm moves the gap to 209 / 218 / 228 deg
  and carving turns off (plane closing: kiwi unchanged, sweet potato -21.7 %). Sim scans contain only the object, so this cannot occur there (INFERENCE from the sim code: the MF3D scans have no clutter).
- Shell gate at margin 4.5 mm. 213105 sigma_hat = 4.42 mm; a plane refit that moves it to 4.6 mm removes the shell and adds +9.1 % / +6.4 % (`plane_fit_thr1mm`).

## 4. Simulator fidelity: real vs rendered depth (MEASURED; `fidelity.md`, `realdiag.json`, `sim/simdiag_*.json`)

Script `pipeline/eval/errbudget_real_depthdiag.py`, same plane fit / sigma_hat code as run_meal, ARKit poses. Sim: 19 scans of the headline sim (`e2e_scans/orbit`), the same 19 under sigma 2 mm (`adaptive_scans/s2`), 15 under the `ipad` artefact condition (every 6th of the 125 gate scans; some keys absent in adaptive_scans). Cluster job 32864818. Medians (p10-p90).

| metric | real 212836 (plate) | real 213105 (towel) | sim headline (2 mm) | sim `ipad` condition |
|---|---|---|---|---|
| sigma_hat (pipeline) mm | 5.45 | 4.41 | 2.01 (2.00-2.06) | 6.14 (4.96-6.82) |
| table-residual median (offset) mm | -2.14 | -2.49 | +0.03 | -0.63 |
| offset sd across views mm | 6.38 | 0.84 | 0.02 | 4.85 |
| within-view residual sd mm | 5.40 | 3.41 | 2.11 | 4.30 |
| views with conf = 2 / valid | 99.5 % / 99.5 % | 98.4 % / 98.4 % | 100 % / 94.5 % | 100 % / 94.5 % |
| flying pixels (> 2 cm from all 4 neighbours) per valid pixel | 1.1e-5 | 8.5e-6 | 0 | 2.5e-4 |
| plane tilt vs gravity deg | 0.79 | 0.35 | 0.001 | 0.18 |
| views used | 146 | 104 | 13 | 13 |

- The claim "2 mm Gaussian" holds in the sim (sigma_hat 2.01) but real sigma_hat is **2.2-2.7x** that. Real error is not white: a per-scan offset of -2.1 / -2.5 mm (depth reads short against the fitted plane; sim 0), view-to-view offset sd up to 6.4 mm on the plate scan
  (per-view sigma p10-p90 = 2.1-22 mm there: plate rim and non-flat support inside the +-2 cm band, plus pose error), and a sigma that depends on geometry (212836: 8.4 mm at < 30 deg incidence, 2.2 mm at 45-60 deg; 7.5 mm at 0.2-0.3 m, 3.0 mm at 0.4-0.6 m).
- "No LiDAR edge artefacts" is true of the headline sim and nearly true of the real data **after the conf >= 2 filter**: real flying-pixel rate is about 1e-5 (the `ipad` sim condition has 25x more), and low-confidence pixels are only 0.5-1.6 %. So the sim's edge/flying-pixel model overstates edge damage; what the sim lacks is the
  low-frequency offset / pose / support terms (the `ipad` condition has some via its 3 mm / 0.5 deg pose jitter and gives the closest sigma_hat). The edge-band fractions (real 1.0-1.3 % vs sim 5.5 %) are not comparable (the sim object fills the frame).
- Excess kurtosis and the 3-sigma tail are not comparable either (object pixels inside the 2 cm band in the sim); they are in `fidelity.md` for completeness. Confidence histogram real (0/1/2): 0.05 / 0.45 / 99.5 % and 0.4 / 1.1 / 98.4 %; sim 0 / 0 / 100 %.
- Frame count: real 104-146 views vs 13 in the sim (the margin vote floor 5 % of views = 6-8 votes vs 2 in the sim).

## 5. Hidden volume and the shape-prior comparison

- Carving cannot remove what no camera sees: both real orbits are about 45-80 deg elevation plus overhead, so the kiwi's rounded underside stays inside the plane-closed column. The plane-closed envelope overcounts the kiwi by 28 % (212836: 116 vs 90.5 mL); the default carved value is +0.3 % there only because
  a 5.5 mm margin erodes about as much (a margin of 1-3 mm gives -17 .. -25 % on the 212836 kiwi: the carve is then over-eroded, and with pose-corrected 1.6 mm margin it is +11 %). This is the cancellation in section 0 item 3.
- SAM 3 D shape prior (read-only, `results/sam3d_real/improvements/REPORT.md`, `FILL_FIX.md`; 12-frame set, signed % in the order kiwi 213105 / sweet potato 213105 / kiwi 212836 / sweet potato 212836):

| method | signed % | median APE | MAPE | note |
|---|---|---|---|---|
| default pipeline (this report) | -4.2 / -3.4 / +0.3 / +10.5 | 3.8 | 4.6 | no volume parameter was fitted on these scans, but they were examined (section 6) |
| d SAM 3D pm/ext SDF fusion | -3 / 0 / +14 / 0 | 1.5 (REPORT: 1.3) | 4.1 | rows d, f, h unchanged by the fill-voxels bug |
| f hull(f10) x LiDAR heightmap (no SAM 3D) | +8 / +6 / +5 / +2 | 5.5 (5.3) | 5.0 | always positive: a hidden-volume signature |
| h mean(d, f) | +3 / +3 / +9 / +1 | 3.0 (2.8) | 3.9 | "optimistic: design choices (ext3, f10, dilation 2) were made while looking at these scans" (REPORT) |

  So an ideal shape prior does about as well as the default on 4 items (all within each other's noise); the largest residuals are the same item in both families, 212836 (kiwi +9..+14 % for the priors, sweet potato +10.5 % for the default), which is the plate scan with the 9-16 mm support problem noted in `docs/midterm/RESULTS.md` l.276.
  On the kiwi 213105 the priors give -3 / +8 / +3 (d / f / h) against the default -4.2; the default's negative bias there is the margin/shell trade (section 3), not hidden volume. The folder `results/sam3d_real_improve` was read only for its table; I did not rerun anything there.

## 6. Per-item errors, what n = 4 can prove, and tuning provenance

Item-measurements: kiwi 212836 +0.3 %, sweet potato 212836 +10.5 %, kiwi 213105 -4.2 %, sweet potato 213105 -3.4 % (APE 0.3 / 10.5 / 4.2 / 3.4, median 3.8, mean 4.6).
- Bootstrap over the 4 items: median APE 95 % CI [0.3, 10.5] (the whole range); over the 2 scans: [3.8, 5.4]. t-interval of the mean APE [-2.3, 11.4].
- Exact binomial: 3 of 4 items under 5 % APE. Median APE < 5 % means P(item APE < 5 %) > 0.5; under p = 0.5, P(>= 3 of 4) = 0.3125, so H0 "true median APE >= 5 %" is NOT rejected (p = 0.31); Clopper-Pearson 95 % interval for that probability [0.19, 0.99].
- ESTIMATE using the MF3D per-item error SHAPE (125 scans, median APE 4.07, mean 9.37, sd of signed error 18.3 %, 20 % of items above 10 %, p90 APE 26.5 %; `pipeline/eval/errbudget_real_power.py`, `power.json`): a sample median of 3.7 % from 4 items is reached with probability 0.31 / 0.43 / 0.14 if the true median
  APE is 5 / 4.1 / 8 %, and the 90 % test-inversion range of true median APE consistent with it is **1 to 12 %** (lower end = grid floor). n = 4 can neither show < 5 % nor exclude 8 % at conventional power.
- Both item pairs are the same meal scanned twice (the two scans' errors share GT, items, masks' source and operator), so the effective n is below 4.
- GT: section 1; a common-mode GT error of -5 .. +5 % moves the default median APE between 3.6 and 6.6 %.

Was anything tuned on these scans? (read from `git log` messages and the results READMEs; no change was made by me)
- Not tuned: shell 0.7 mm and `CARVE_SHELL_MAX_MARGIN_MM` 4.5 were fitted on MF3D dev categories and the iPad-artefact SIM condition (`results/metafood3d/e2e/runs/carve_residual_v1/README.md`: "Fitted on dev only ... the iPad-artifact condition (margin ~6 mm) is already unbiased"); the carve margin law (k, floor, votes) from `geom_adaptive` (sim s1-s4 + ipad).
  The real scans were run alongside as checks (`geom_adaptive/real.json`, `runs/real/{old,new,new_wide}.json`: margin sweeps 2-12 mm; `carve_residual_v1`: "real evidence is 4 items and cannot confirm or reject"; `integrated_v1`) and reported as not supporting the shell ("synth and real show no gain").
- Contaminated for tuning: the envelope ratio 1.28 (calibrated on synth shapes, but explicitly examined and "slightly over-corrects the sweet potatoes" on these scans, `docs/progress_report_2026-10-17.md`), the density / naming fixes (these scans were the motivation: "kiwi", "single" kind), and every SAM 3 D real-scan choice (ext3, f10, dilation 2; `REPORT.md` caveats). None of those affect the default volume, but the scans have been looked at in each decision, so they are not held-out in the strict sense; the commit history shows no volume-parameter commit whose message cites them as the fit target.
- The real scans are therefore a weak, mildly contaminated sanity check, not a held-out test.

## 7. What real data would be needed (ESTIMATE; `power.json`)

Model: MF3D per-item error shape rescaled so that its median APE equals the assumed truth; pass rule = sample median APE below c, c = the 5th percentile of the sample median under the failing truth (type I 5 %); items iid, or n divided by the design effect 1 + (k - 1) rho with k = 3 items per scan.

| true median APE (pass) vs (fail) | items for 90 % power, rho = 0 | scans of 3 items | with rho = 0.3 (items / scans) | pass if sample median below |
|---|---|---|---|---|
| 5 % vs 8 % | 118 | 40 | 179 / 60 | 5.6 % |
| 3 % vs 5 % | 109 | 37 | 152 / 51 | 3.4 % |
| 4.1 % vs 5 % | > 800 | > 270 | > 800 | not reachable |
| 4.5 % vs 6 % | > 800 | > 270 | > 800 | not reachable |

Certifying "median APE < 5 %" by a one-sided 95 % bootstrap upper bound (probability of success): true 3 %: n = 4 / 20 / 40 / 80 / 160 -> 0.28 / 0.53 / 0.74 / 0.95 / 1.00; true 4.1 %: 0.19 / 0.20 / 0.24 / 0.42 / 0.65; true 4.5 %: 0.12 / 0.13 / 0.20 / 0.33 / 0.49. So at the MF3D-like truth of about 4 %, even 160 items does not reliably certify < 5 %: the heavy tail (p90 APE 26 %) and the closeness to the threshold dominate.
Recommendation: about 40 scans x 3 items (120 items) with water-displacement GT (+-3-5 mL, or +-2 % with a graduated cylinder for the larger items), 4 foods x 10 scans each spanning round / elongated / flat / piled shapes, scan protocol varied (plate, towel, bowl; orbit at 30-50 deg elevation), freeze all settings first, report median APE, signed bias, per-item with CI clustered by scan, and report GT uncertainty alongside. Before that, the calibration session in `docs/collection_protocol.md` (soda can 355 mL, box, measuring cup) gives GT-quality volumes at no measurement risk and would separate the sensor / pose / plane stages from food-specific hidden volume.

## 8. Files, jobs, not measured

Files (worktree): `pipeline/eval/errbudget_real_run.py` (sensitivity harness), `errbudget_real_report.py` (tables), `errbudget_real_depthdiag.py`, `errbudget_real_fidelity.py`, `errbudget_real_gate.py`, `errbudget_real_power.py`;
outputs `results/error_budget/real/{tables.md,tables.json,fidelity.md,realdiag.json,gate_centre.json,power.json,runs/,sim/,logs/,real_sens.sbatch,real_sim_diag.sbatch,sim_keys.txt}`.
Reproduce: `OMP_NUM_THREADS=1 pipeline/.venv/bin/python pipeline/eval/errbudget_real_run.py <scan> out.json [--shard i/n]` (cluster: `sbatch real/real_sens.sbatch` from `$PROJ/resume_diag`, scans from `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/real_alt/scans`, masks `resume_diag/real/masks`);
depth diagnostics `errbudget_real_depthdiag.py SCAN_DIR... --out x.json` (local for real, `real_sim_diag.sbatch` for sim).
Jobs: 32865030 (sensitivity array, the one used; earlier 32864833 failed: `$PROJ/data/scans` has only 200 of 292 RGB frames), 32864818 (sim depth diagnostics; 32864661 / 32864817 discarded: used `poses=auto`, which resolves to depth odometry on sim scans because their timestamps imply speeds above the runaway test).

Not measured / limits:
- Any stage's own error on real data (plane, mask, pose, GT depth): no GT exists; all rows are perturbations.
- Mask accuracy, hidden volume as a number (no GT shape), the GT volume uncertainty itself (derived, not measured).
- sigma_hat is a mix of sensor noise, support non-flatness and inter-view pose error; I cannot separate them on real data (the pose-corrected sigma_hat is not independent of the plane).
- Variant runs used the cluster code copy (no RNG-seed edit); a rerun on the worktree code should reproduce within 0.1 % but I did not rerun all 100 variants there.
- The power numbers assume the MF3D error shape transfers to real scans, iid items and a single scale factor: ESTIMATES.
- The sim comparison covers 15-19 of the 125 gate scans, not all.
