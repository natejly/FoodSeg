# Coverage gap: how the volume estimators react when part of the circle around the food is not scanned (track MAIN/covgap)

## 0. Declared before any run of this track (planner, 2026-12-05)

**0.1 The observation that prompts it.** The two weighed real scans disagree about plane closing (`results/corrfit_real/real_cells.csv`, all-frame rows; kiwi / sweet potato, signed error against the weighed, density-derived truth). Scan A (20261017_212836: 292 frames, largest azimuth gap 6 degrees, noise estimate 2.3 mm): plane closing +5.3 % / -1.7 %, the carve +9.2 % / +2.4 %. Scan B (20261017_213105: 207 frames, largest azimuth gap 147 degrees, noise estimate 4.5 mm): plane closing -11.3 % / -12.2 %, the carve -0.5 % / -1.3 %. The plane-closing envelope of the same two objects is 12 to 16 % smaller in scan B (96 against 114 mL, 259 against 293 mL). Two candidate causes are confounded in these two scans: the coverage gap and the noise.

**0.2 Hypotheses (each can fail).** H1 (coverage): plane closing loses volume when a sector of azimuth is not scanned, because the height field on the unseen side gets no or low heights; the carve does not lose it (unseen space stays occupied). H2 (noise): the loss follows the noise estimate, not the gap. Prediction of H1 for the real ablation: scan A restricted to an arc that leaves a 150 degree gap gives a plane-closing volume about 10 points lower than the full scan for both foods, while the carve moves by less than 3 points and the noise estimate stays near 2.3 mm. If plane closing moves by less than 3 points under that restriction, H1 is rejected for these scans.

**0.3 Experiments.**
*E-real.* Scan A with its frames restricted to arcs: gaps G in {0 (all frames), 60, 90, 120, 150, 180} degrees; for each gap above 0, six placements of the missing sector (every 60 degrees); all frames inside the kept arc are used. Both items, the stored masks and the cell conventions of `results/corrfit_real/real_cells.csv`. Estimators: the shipped gate, the forced carve, plane closing, BL|w0.75 and BL|w0.5. Per cell: the volumes, the envelope, the underside term, the noise estimate, the number of frames, and the azimuth gap the pipeline itself reports. Scan B as it is, as the reference rows.
*E-sim.* The 46 DEV scenes of EASY-single at the standard capture T0 (24 frames), GT masks, both sensor models, rung B (rung NP as a read-out): the same gaps (frames inside the missing sector dropped; four placements, every 90 degrees), the same estimators. DEV scenes only.

**0.4 Read-outs.** Per gap and estimator: for E-sim the median signed error and the median APE per sensor, the worse-sensor score with category-clustered intervals (B = 10 000), and the change against gap 0 paired on the same item and placement; for E-real the signed error per item, its mean, minimum and maximum over the placements, and the change against the full scan. Also the pipeline's own reported azimuth gap against the nominal gap: it is the run-time quantity a rule would use.

**0.5 A guard, defined before the data.** Rule family: "use BL|w0.75 when the scan's reported largest azimuth gap is at most G*, otherwise the forced carve". G* is chosen on E-sim ONLY: the largest gap of the grid at which BL|w0.75 is not worse than the forced carve by the leave-one-category-out score (the rule of 0.7 of `docs/VOL_DIAL.md`; ties go to the smaller gap). If BL|w0.75 is not worse than the carve at any gap of the grid, G* = none (no guard is needed in simulation) and the real ablation is reported alone. The guard is then EVALUATED on E-real (the arcs of scan A and the cells of scan B), which choose nothing: the mean absolute error of the guarded arm next to the unguarded blend, plane closing and the shipped gate over all real cells of the ablation.

**0.6 What it is for.** If H1 holds and a G* exists, the planner registers the guarded blend as a descriptive arm of the weighed session by a dated amendment before the first scan, and records in `docs/VOL_DIAL.md` that the guard is inactive on the simulated standard capture (the worker verifies the reported gaps of the T0 scans), so the TEST scoring of amendment A7 is not affected. Nothing of the TEST categories is opened by this track.

**0.7 Limits, stated now.** Two real scans of two foods; the truth of the real cells is density-derived; removing frames from a scan that was taken as a full circle is not the same as a scan taken from one side (the pose tracking differs); the pose noise of E-sim is the simulator's.

### 0.8 Worker's reading (not part of the planner's text; committed before any cell of this track ran)

Written on 2026-12-05 by the stage-1 worker, before any cell of this track ran (no volume of any arc or subset had been computed when this text was committed; the only things looked at beforehand were the code paths, the committed tables named in section 0, and the poses of two real scans and two simulated scans, to see how the frames are spread in azimuth). Where the planner's text is silent, the reading below is what the code does. The planner can overrule any of it by a dated amendment; the E-sim batch is submitted only after the two identity gates of 0.8.9 passed, so a change before then costs nothing.

**0.8.1 The azimuth: about the item the cameras look at, not the plate centre.** The azimuth of a frame is the direction of its camera centre about the vertical axis through the orbit centre `o`. For every scan, real and simulated alike, `o` is the least-squares point closest to the optical axes of ALL frames with tracking state normal of the full scan (all frames of the scans of this track are normal; the formula of `foodscan.run_meal.look_at`, which `run_meal` calls the orbit centre; minimise the sum over frames of |(I - d d^T)(x - c)|^2, c = camera centre, d = optical axis). It is computed once from the full frame list and kept fixed for every subset of that scan, so that the azimuth of a frame never depends on which frames are kept. Vertical is the ARKit up axis +Y (the `up_hint` the pipeline hands to its plane fit; the exported poses of the simulated scans are in the same ARKit frame, +Y up, cameras looking down). With `rel = c - o`, the azimuth is `atan2(rel . v0, rel . u0)` in degrees reduced to [0, 360), `u0 = +X`, `v0 = up x u0 = -Z` (increasing azimuth = counter-clockwise seen from above). This is the construction of `foodscan.volume.auto_carve` (`arctan2(rel @ v, rel @ u)` on the camera centres) with the horizontal world basis instead of the fitted plane's basis and with `o` instead of the mean of the labelled food points. It is neither the plate centre nor the exact food centroid: it is where the cameras aim, which for a scan taken around a plated food is the food. Why not the gate's own centre: the subset has to be defined BEFORE the run, and the deployed harness does not record the gate's centre for the simulated scans. The difference between this nominal gap and the gap the gate then reports is itself a read-out of 0.4. Frames whose tracking state is not `normal` are dropped by the pipeline (`Scan.good_frames`); the layer counts them per scan and the dry check lists any scan that has one. Near-overhead frames (camera almost above `o`) have an ill-conditioned azimuth; they are treated like every other frame (dropped when their azimuth falls in the sector), and the note stays in the limits.

**0.8.2 How the missing sector is placed.** For a gap G and a placement j the missing sector is the arc `[s_j, s_j + G)` in azimuth (increasing direction) with `s_j = a_0 + j x step`, where `a_0` is the azimuth of the scan's first frame (row 0 of `frames.jsonl`) and `step` = 60 degrees for E-real (j = 0 to 5) and 90 degrees for E-sim (j = 0 to 3): the sectors of one gap are rotations of each other about `o` by multiples of the step. Every frame whose azimuth lies in the sector is dropped; every other frame is kept (all frames inside the kept arc `[s_j + G, s_j + 360)` are used, none is thinned). G = 0 keeps every frame and has no placement (one cell: the full scan). At G = 180 the placements j and j + 3 (E-real), j and j + 2 (E-sim) are complementary and together partition the frames.

**0.8.3 The boundary.** The sector is half-open: a frame is dropped if and only if `(az - s_j) mod 360 < G`, evaluated in floating point on the computed azimuth; a frame exactly at `s_j` is dropped, exactly at `s_j + G` it is kept, and no tolerance is added. The record of every subset keeps the angular distance of the frame closest to either edge (`edge_margin_deg`), so that near ties are visible.

**0.8.4 Three gaps, kept apart.** Nominal gap = G. The gap the subset really has = the largest circular difference between consecutive kept azimuths about the same `o` (the formula of `auto_carve` on the kept frames): at least G, larger by up to the spacing of the frames at the two edges. "The pipeline's own azimuth gap" = the integer the shipped gate prints in the `why` of the STOCK run (volume = auto): `<n> views, azimuth gap <X> deg, sigma <s> mm`, or `largest azimuth gap <X> deg > 210` when it falls back to plane closing; it is centred on the labelled food points of the run (`carve_gate_centre = 'food'`) in the fitted plane's basis and rounded to whole degrees. The forced-carve run says `forced` and carries no gap. When the stock string carries no gap (`<n> views < 8`, or `depth noise estimate ... outside ...`) the pipeline reported none: the tables print "none" and, where a number is needed (the guard of 0.5), use the subset's actual gap, labelled as the fallback.

**0.8.5 How the subset is given to the harness.**
*Real scans* (this machine's CPU; the scans are at `/home/nate/Thesis/lidarsim_data/real2/<scan>` and their stored SAM 3 masks at `/home/nate/data/foodseg_main/tmp_keep/rc/masks_root/<scan>`; frames.jsonl and meta.json of both scans have the md5 of the copies under `$P/geom_real/scans`): the layer returns the positions of the kept rows of `frames.jsonl`, and the existing `eval.realcheck_run.make_work(scan, masks, work, positions)` builds the symlink work copy (the frames keep their original `index`, the stored masks are looked up by index, the oracle names kiwi / sweet potato from `eval.realcheck_run.NAMES`). The run is the call of `eval.corrfit_dual_real.run_one` / `eval.szp_real.run_one`: `run_meal.run(work, masks_dir=work/masks, nutrition=False, poses='arkit', merge='name', volume=<auto|carve>)`, learned correction off, the plane-closing and height captures of `eval.szp_run.captures` (pure additions, no volume changes). Both modes are run for every cell (auto = the stock gate, carve = forced), one process per cell, one BLAS thread.
*Simulated scans:* a subset scan directory of links per (sensor, scene, gap, placement), in the layout of `eval.lowring_subset` / `eval.tdsim_views.make_subset`: the per-frame directories (`rgb`, `depth`, `conf`, `smooth_depth`, `gt`) linked whole, `frames.jsonl` = the kept rows unchanged (original `index` kept), `meta.json` copied (`savedFrames` set to the number of kept frames), `gt.json` = the parent's with `gt_frame_map` (position of each kept frame in the generator's spec) and `views_subset` added, so that the spec-based GT poses of rungs P / NP (`eval.lowring_run.install_spec_gt`) are exact for the subset. The cells file points `scan_dir` at that directory (its name is the scene id); the run path is the deployed tree `$S/voldial/code_387daffa` of round 2b, unmodified (`python -m eval.voldial_run cells`, knob set `stock`, GT masks, T0), so there is no option and no new run code; the budget flag of the cells is 0 (the component budget is not part of this track; identity gate (b) shows that the volumes do not depend on it). The kept-frame lists are computed on this machine from the `frames.jsonl` and `gt.json` of the 92 T0 scans (read-only copies) and committed; the cluster prep job only creates the directories from that list and refuses a scan whose `frames.jsonl` hash differs from the recorded one.

**0.8.6 The estimators.** Gate = `v_stock` (volume = auto, the shipped gate); carve = `v_carve` (forced carve; the stock volume on gate-on scans); plane = `v_plane` (plane closing with the underside correction); the blend BL|w: log V = w log F(V_plane) + (1 - w) log F(V_carve), F(v) = max(v, 1 mL), w in {0.75, 0.5} (`docs/VOL_DIAL.md` A5 item 3, `eval.voldial_r2a.log_blend`). Real cells: the columns `stock_ml`, `carve_ml`, `plane_ml`, `envelope_ml`, `plane_underside_ml` (= envelope - plane) and `sigma_mm` of `results/corrfit_real/real_cells.csv`, truth as in that file (weighed mass over a handbook density, not a measured volume). Signed error = 100 (V - V_true) / V_true; the change against the full scan is the difference of signed errors in percentage points.

**0.8.7 Counts of cells.** E-real: scan A = gap 0 (1) + 5 gaps x 6 placements (30) = 31 arcs; scan B = 1 cell as it is; 32 cells, each run in two modes (64 `run_meal` calls), 2 items per cell = 64 item rows. E-sim: 46 DEV scenes x 2 sensors x (1 + 5 x 4 = 21) = 1932 cells at rung B (GT masks, T0, stock knob set), plus rung NP at gap 0 and at 150 degrees: 46 x 2 x (1 + 4) = 460 cells; 2392 cells in all. The gap-0 rung-B cells are the cells that must reproduce round 1.

**0.8.8 The verdict of 0.2, as a mechanical rule (so the sentence is not chosen after the numbers).** E-real, G = 150, per food: the change of an estimator in a placement = its signed error in that placement minus its signed error in the full scan of the same food, in percentage points; the mean over the six placements (with min and max). "H1 holds for these scans" if, for BOTH foods, the mean change of plane closing is at most -7 points, the mean absolute change of the forced carve is below 3 points, and the placement mean of the noise estimate (`sigma_mm` of the stock run) is within 0.5 mm of the full scan's. "H1 is rejected for these scans" if, for BOTH foods, the mean absolute change of plane closing is below 3 points. Anything else: "neither holds nor is rejected (partial)", with the numbers. The planner's "about 10 points" is read as at least 7, the same 3 points below it.

**0.8.9 Gates before anything else runs** (json under `results/covgap/gates/`): (a) gap 0 on the two real scans, both modes, through the covgap runner reproduces the all-frame rows of `results/corrfit_real/real_cells.csv` (stock, carve, plane) to 1e-6 mL; (b) gap 0 through a subset scan directory on 4 DEV scenes at T0 (GT masks, both sensors; rung B and, as a check of the `gt.json` additions, rung NP) reproduces `v_stock`, `v_carve`, `v_plane` of `results/voldial/round1/r1_items.csv` to 1e-6 mL, through the unmodified tree `$S/voldial/code_387daffa`. The arcs of E-real run after (a), the E-sim batch is submitted after (b).

**0.8.10 What stage 1 leaves to the next agent.** The analysis of E-sim (0.4, G* of 0.5 by leave-one-category-out, the check of 0.6 on the reported gaps of the T0 scans of all 46 DEV scenes) and the evaluation of the guard on the real cells; stage 1 delivers E-real complete (table, verdict by 0.8.8) and the submitted E-sim batch.

**0.8.11 Amendments and additions by the worker (written 2026-12-05 08:59 CST, after the gap-0 identity run of E-real and the first look at the E-sim subset manifest, before any arc of E-real had finished and before any E-sim cell ran; none of them changes a cell of E-real).**
1. *Simulated scans: the azimuth is measured about the ground-truth item, not about the look-at point.* 0.8.1 said look-at for every scan. Before any E-sim cell ran, the pose-only gap of the full T0 scan was compared with the gap the shipped gate printed in round 1 (the 92 T0 scans of the 46 DEV scenes, rung B, GT masks, stock knob set; `results/voldial/round1/r1_items.csv`, column `gate_why`; per-scan values in `results/covgap/sim/inputs/t0_reported_gaps.csv`, summary `t0_reported_gaps_summary.json`): about the look-at point the median absolute difference is 7.0 degrees, the 90th percentile 35.4 and the maximum 136.1 (the T0 cameras do not always aim at the item; lemon s998046: 241 / 236 printed); about the centre of the ground-truth item's bounding box (the union of the boxes `items[*].bbox_arkit` of `gt.json`; one item per scene in EASY-single, the item the planner's "about the plate centre or the item" asks for) they are 3.5, 14.1 and 24.0. The simulated scans therefore use the item centre (`eval.covgap_subset.item_centre_from_gt`); everything else of 0.8.1 to 0.8.4 is unchanged (vertical axis, basis, first-frame origin, step 90 degrees). Real scans keep the look-at point (no ground truth exists; the nominal gap of the full scan against the printed one: scan A 5.1 against 6, scan B 147.2 against 147, `results/covgap/gates/identity_real.json`, key `nominal_vs_reported_gap`).
2. *Numerical exactness of the boundary.* The rule of 0.8.3 is evaluated on the azimuth relative to the first frame (`rel = (az - a_0) mod 360`, sector start 60 j or 90 j exactly), so that the frame at `a_0` is decided exactly when a sector edge coincides with it (G a multiple of the step); the rule itself is unchanged.
3. *What the simulated subsets look like (poses only, no volume; `results/covgap/sim/inputs/dry_check.json`, `t0_reported_gaps_summary.json`).* The T0 orbit has 24 frames spread unevenly in azimuth about the item; the gap the gate reports at gap 0 is 26 to 241 degrees (median 68; 48 of the 92 scans above 60, 34 above 90, 22 above 120, 12 above 150, 3 above 180). A missing sector can therefore fall into an existing hole and drop nothing (per sensor, 12 of 184 subsets at G = 60 and 6 at G = 90 keep all 24 frames), and the gap the kept frames really have is often far above G (`per_gap` of the dry check). At G = 180, 5 of the 184 subsets per sensor keep 1 to 3 frames and 12 keep 4 to 7 (the `<n> views < 8` branch of the gate; at G = 150: 1 and 7). Cells with 1 to 3 frames may be error cells: they are listed with their reason, never imputed, and are reported apart from the 2 % rule of `docs/VOL_DIAL.md` 0.2, which is meant for unexplained holes. The nominal gap is the manipulated variable; the gap the pipeline reports (and the actual gap of the kept frames) is what a rule can use.
4. *Cells.* The totals of 0.8.7 stand (E-sim 1932 + 460 = 2392 cells; E-real 32 cells, 64 runs). The gate batch of 0.8.9 also carries 20 smoke cells (`results/covgap/sim/inputs/cells_smoke.tsv`: for each of the four gate scenes the gap-150 subset that keeps the fewest frames at rungs B and NP, both sensors, so that `eval.lowring_run.check_scan` is exercised on a non-trivial `gt_frame_map`; and the two gap-180 subsets with the fewest kept frames at rung B, both sensors); the batch file is `cells_gate_batch.tsv` (16 identity cells + 20 smoke cells).
5. *Local environment of E-real.* The runs of E-real are made on this machine in `/home/nate/venvs/foodseg-cls` (python 3.10.12, numpy 1.26.4, scipy 1.14.1, open3d 0.20.0, one BLAS thread), not on the cluster. Gate (a): max |difference| 8.1e-07 mL over the 16 compared numbers (stock and carve volumes; plane closing and envelope agree to 3e-13 mL), inside the 1e-6 mL tolerance of 0.8.9 (`results/covgap/gates/identity_real.json`, with the environment and the sha256 of the code).
6. *Correction of a statement of 0.8.5 (added after the independent review, 2026-12-05 09:27 CST; no definition changes).* E-real's jobs ran in a pool of spawn worker processes that are reused from job to job (4 workers for the gap-0 jobs of gate (a), 10 for the arcs), not "one process per cell": each job builds its own work copy and `eval.szp_run.captures` restores the wrapped function in a `finally`; the reviewer found no leakage, and gate (a) was produced by the same pool.

## 1. E-real result (written by the stage-1 worker, 2026-12-05 09:15 CST; every number is in `results/covgap/real/real_arcs.csv` / `real_arcs.md` (rendered by `python -m eval.covgap_real table`, nothing typed in), the run files are `results/covgap/real/runs/`, `verdict.json` holds the numbers of the rule of 0.8.8)

**Verdict on the prediction of 0.2: H1 is rejected for these scans** (rule of 0.8.8, scan A, gap 150 degrees, six placements, change against the full scan): plane closing does not lose volume, it gains a little: kiwi +2.3 points (min +0.4, max +5.2), sweet potato +2.7 points (min +1.7, max +3.6); the forced carve moves by 1.8 points (kiwi) and 3.5 points (sweet potato) on average in absolute value, the noise estimate is 2.18 mm against 2.30 mm for the full scan. The predicted pattern (plane closing about 10 points lower, carve within 3 points) is absent, and the direction is the opposite one at every gap from 120 degrees up.

Signed error (%) of plane closing, mean over the six placements of each gap, scan A (gap 0 = the full scan, identical to the all-frame rows of `results/corrfit_real/real_cells.csv`, gate (a)):

| food | G = 0 | 60 | 90 | 120 | 150 | 180 |
|---|---|---|---|---|---|---|
| kiwi | +5.3 | +5.7 | +5.7 | +7.1 | +7.7 | +9.6 |
| sweet potato | -1.7 | -0.9 | -0.5 | +0.1 | +1.0 | +1.3 |

The shipped gate stayed on the carve in all 31 cells of scan A (it equals the forced carve): kiwi +9.2, +10.9, +8.9, +10.6, +10.9, +13.6; sweet potato +2.4, +4.0, +4.0, +5.0, +5.7, +5.9 (same gaps, mean over placements). BL w=0.75 and w=0.5 lie between the carve and plane closing at every gap (tables in `real_arcs.md`). Change of plane closing against the full scan at gap 180: +4.3 (kiwi) and +3.1 (sweet potato) points; per placement and gap the range is in `real_arcs.md`.

The quantities that carry the run-time rule: the largest gap the pipeline itself reports follows the nominal gap closely on scan A (nominal 60 / 90 / 120 / 150 / 180: reported mean 60.5 / 90.8 / 122.0 / 151.5 / 181.2 degrees, actual gap of the kept frames 62.1 / 92.1 / 122.1 / 152.1 / 182.1; at gap 150 the reported value ranges over 138 to 158 across the placements); the noise estimate of the arcs stays at 2.0 to 2.6 mm (2.28 / 2.22 / 2.22 / 2.18 / 2.18 mm mean at the five gaps against 2.30 mm); frames kept 243 / 220 / 195 / 172 / 146 on average of 292.

Reading, with the limits of 0.7 (two foods on one scan; density-derived truth; arcs made by deleting frames from a full circle; the six placements of a gap share frames and are not independent): on scan A a missing sector of up to 180 degrees does not reproduce the plane-closing deficit of scan B (-11.3 % kiwi, -12.2 % sweet potato at a reported gap of 147 degrees and a noise estimate of 4.49 mm, `real_arcs.md` reference rows). The plane-closing envelope of scan A does not shrink as the sector grows either (kiwi 114.4 mL at gap 0, 118.3 mL at gap 180; sweet potato 293.3 and 302.2 mL, means over the placements; table in `real_arcs.md`), whereas scan B's envelope is 95.6 and 258.6 mL. The coverage gap alone is therefore not the cause of the difference between the two real scans; the noise estimate (H2) and the one-sided capture (the pose tracking of scan B) are still open candidates and E-real cannot separate them (the arcs keep the noise at 2.2 to 2.3 mm). Whether the simulated standard capture shows a coverage effect is E-sim's question (stage 2).

## 2. The identity gates and the smoke cells (stage 1; files under `results/covgap/gates/`)

* **Gate (a)**, `identity_real.json`: PASS. Gap 0 on the two real scans, both modes, through the covgap runner against the all-frame rows of `results/corrfit_real/real_cells.csv`: 16 numbers (stock, carve, plane, envelope of the four real cells), max |difference| 8.1e-07 mL (the stock and carve volumes; plane closing and envelope agree to 3e-13 mL), inside the 1e-6 mL tolerance; the environment (python 3.10.12, numpy 1.26.4, scipy 1.14.1, open3d 0.20.0, one thread) and the sha256 of the code are in the file. The nominal gap of the full scans against the printed one: scan A 5.1 against 6, scan B 147.2 against 147 degrees.
* **Gate (b)**, `identity_sim.json`: PASS. Batch `cvg_gate` (36 cells, jobs 35826265 / 35826266 / 35826267 on the cluster): the 16 gap-0 cells (rungs B and NP, both sensors, DEV scenes s998000, s998015, s998046, s998055) run through subset scan directories on the unmodified round-2b tree reproduce `v_stock`, `v_carve`, `v_plane` of `results/voldial/round1/r1_items.csv` with max |difference| 0.0 mL, the same gate strings and frame counts; the 942 `.py` files of the run tree `$S/voldial/code_387daffa` were identical before and after the batch (and equal to commit 387daffa).
* **Smoke cells** (same file, key `smoke`): 16 cells with frames really dropped ran (gap 150, rungs B and NP, both sensors, 4 to 13 kept frames): the NP cells passed `eval.lowring_run.check_scan` on a non-trivial `gt_frame_map`; below 8 kept frames the stock gate falls back to plane closing (`<n> views < 8`), and it also falls back where the gap exceeds 210 degrees (`largest azimuth gap 271 deg > 210` at 9 frames). Four cells (gap 180, the subsets of s998046 and s998047 that keep 1 and 2 frames, both sensors) are error cells with `ValueError('high <= 0')`: too few frames for the pipeline, expected and listed, not imputed.
* An independent second implementation of the sector rule (plain loops, no helper of `eval.covgap_subset`) re-derived all 30 arcs of E-real and all 1932 kept lists of the E-sim manifest with 0 differences; `pipeline/tests/test_covgap_subset.py` (independent tests written from 0.8), `test_covgap_real.py` and `test_covgap_cells.py` pass.
* An independent read-only review of the covgap code (a fresh agent that was given the code and the text of 0.8, not my conclusions) re-derived all 1932 manifest rows and the 30 E-real arcs with different code (0 differences), checked the `gt.json` fields against every reader of them in the run path (`spec_gt_poses`, `check_scan`; nothing else reads them, nothing reads `savedFrames`), compared `covgap_real.run_cell` with `eval.szp_real.run_one` (same `run_meal` arguments and order), recomputed the E-real verdict from the run files (+2.34 / +2.69 points, carve 1.77 / 3.48, sigma shift -0.117 mm: the same numbers), and found NO defect that changes a volume of E-real or of the running E-sim batch. Hardening it asked for, done after the batch was submitted and touching no cell: gate (b)'s comparison also requires equal `true_vol_ml`, `touch`, `gt_id`, `scored`, `n_gt` (re-run on the gate batch: still PASS; it must be part of the full-batch re-check); the E-real verdict reports 'incomplete' (not 'partial') when a food or a placement of gap 150 is missing and `table` exits non-zero when cells are missing; `run --stage arcs` refuses to start unless gate (a) says PASS; the prep job refuses sealed scenes and destinations outside `--sub-root`; `cvg_submit.sh` kills the array if the prep job fails (`--kill-on-invalid-dep`); `cvg_deploy.sh` refuses to overwrite a deployed tree; `results/covgap/real/provenance.json` records the environment and the sha256 of the code that rendered the tables. The deployed prep job (tree `code_8f655acc`) is the version before these guards; its result (1912 directories built, 0 errors, 20 already there) is in the Slurm log of job 35826611.

## 3. E-sim: the gates of the batch and the declared reading of its analysis (stage-2 worker, written 2026-12-05 09:49 CST, BEFORE any score of E-sim was computed or read)

What was looked at before this text: the completion record of the batch, the counts of the collector's report (cells, rows, error cells), the gap-0 identity gate, the hash list of the run tree and the list of error cells against the kept-frame counts of the manifest. No volume, error or score of any E-sim row, and no gap reported by the pipeline in this batch, had been looked at.

**3.1 Gates of the batch (none of them involves a score).** `DONE_cvg_sim` present (no `INCOMPLETE_cvg_sim`); 2392 cells = 2378 item rows + 14 error cells, no missing cell (`cvg_sim_report.json`, copied to `results/covgap/sim/inputs/cvg_sim_report.json`); gap 0 identical to round 1 on all 46 scenes: PASS, 184 rows (46 scenes x 2 sensors x rungs B and NP), max |difference| 0.0 mL, same gate strings, same truth columns (`results/covgap/gates/identity_sim_full.json`); run tree `$S/voldial/code_387daffa`: the sha256 list of its 942 `.py` files after the batch equals the list taken before the gate batch (`results/covgap/gates/run_tree_check_sim.json`). The 14 error cells are all `ValueError('high <= 0')` and all are subsets with at most 3 kept frames: per sensor, at rung B one at gap 150 (placement 2, s998047, 3 kept frames) and five at gap 180 (placement 0: s998040, 3 frames; placement 2: s998045, s998046, s998047, s998055, with 3, 1, 2 and 3 frames), and at rung NP the gap-150 cell of the same subset as at rung B (s998047, placement 2); conversely every rung-B subset with at most 3 kept frames (12 of the 1840 subsets of gaps above 0, six per sensor) is an error cell (`results/covgap/sim/inputs/subsets.tsv`).

**3.2 The rule for cells that cannot be scanned (written before any score was read).** A cell is NOT SCANNABLE when its run ended in an error and its subset keeps at most 3 frames (the pipeline needs more than 3; the error is raised before a volume exists). Not-scannable cells are counted and listed (rung, sensor, gap, placement, scene, kept frames) in `results/covgap/sim/sim_not_scannable.csv`, their number per nominal gap is printed in every table, and they are never imputed and never dropped silently: (i) a per-gap score is computed on the scannable cells only; its row prints n (the rows scored) and the number of not-scannable cells of that gap, rung and sensor (a gap above 0 has 46 scenes x 4 placements = 184 cells per sensor, gap 0 has 46); (ii) every change against gap 0 is paired on (scene, sensor, placement), so a missing gap-G cell removes its gap-0 partner from the paired reference and the paired reference's own score is printed next to the gap-G score; (iii) as a bounding read-out for the gaps that have not-scannable cells (150 and 180) the score is also given with every not-scannable cell counted as a row of infinite error (the worst case for every estimator alike); (iv) STOP rule: an error cell of another kind (more than 3 kept frames, another exception) or a missing cell without an error file stops the analysis and is reported (none was found). For the shipped gate, cells with 4 to 7 kept frames (the `<n> views < 8` branch: the gate falls back to plane closing) are scannable, stay in every arm and are counted per gap (`gate_used`); the forced-carve volume exists in them.

**3.3 Rows, estimators, categories and statistics.** Rows: `eval.voldial_score.prepare(items, "DEV")` (scored single-owner rows with a finite stock volume), rung B, GT masks, capture T0, knob set `stock`; one row = one (scene, sensor, nominal gap, placement). The cluster of every interval is the category of the SCENE in the committed split file `results/voldial/easy_split_v2.tsv` (only the rows of DEV scenes are kept after reading it; `eval.voldial_test.check_scene_categories` raises if a row's category differs; the row's name is never used). Estimators: gate = `v_stock`; carve = `v_carve`; plane = `v_plane`; BL|w0.75 and BL|w0.5 = `eval.voldial_r2a.log_blend(v_plane, v_carve, w)`; a row with a non-finite volume is left out of the arms that need it and counted (the collector reports none). Truth = `true_vol_ml`; APE = 100 |V - truth| / truth and signed error = 100 (V - truth) / truth (`eval.voldial_stats`). For every nominal gap G in {0, 60, 90, 120, 150, 180}, estimator and sensor: n, median signed error and median APE with the 95 % category-clustered interval (`Boot(cats, B = 10 000, seed = SEED)`, `median_ci`; the same draws for every estimator, sensor and gap; the four placements of a gap are pooled as rows). The WORSE-SENSOR SCORE is the larger of the two sensors' median APE; its interval is the 2.5 and 97.5 percentiles of the replicate-wise maximum of the two sensors' medians. The change against gap 0 is the score at gap G minus the score of the gap-0 rows of the same (scene, sensor, placement) pairs (each gap-0 row repeated once per placement of its scene present at gap G): per sensor by `diff_median_ci`, for the worse-sensor score by the replicate-wise maximum of each sensor's median over the same draws, and for the signed median per sensor. Two more axes, as description: the same table with the rows of all gaps and placements pooled and binned by (a) the gap the pipeline REPORTED (`gate_why`, `eval.covgap_subset.parse_reported_gap`; where none is printed (`<n> views < 8`) the actual gap of the kept frames, labelled fallback) and (b) the actual gap of the kept frames (`subsets.tsv`); bin edges (0, 60], (60, 90], (90, 120], (120, 150], (150, 180], (180, 210], (210, 360] degrees (210 is the carve gate's limit).

**3.4 G* (reported, not used: A1 item 1) and the guard on E-real.** My reading of 0.5: the two arms of the rule family are fixed (the forced carve has no constant; BL|w0.75 has w = 0.75 fixed in advance), so there is nothing to fit, and the leave-one-category-out score of the rule of 0.7 of an arm without a fitted constant is its pooled held-out score (each held-out prediction is the arm's own). The comparison at gap G is therefore that of the two arms' worse-sensor scores S_BL(G) and S_carve(G) on the same rows (all scannable cells of nominal gap G, both sensors, placements pooled). BL|w0.75 is NOT WORSE than the carve at G iff S_BL(G) <= S_carve(G) (unrounded point estimates). G* = the largest grid gap such that the blend is not worse than the carve at every gap of the grid from 0 up to it (the end of the initial run of not-worse gaps). Labels: if the run covers the whole grid (not worse even at 180) G* = none (no guard needed in simulation, as 0.5 says); if the blend is worse than the carve already at gap 0, G* = below the grid (the guard would always choose the carve). The clause "ties go to the smaller gap" has no case under this definition (the end of an initial run is unique); a difference below 0.05 points is printed as a tie. Reported next to it as labelled sensitivities, not as G*: (i) the same rule with the 0.3-point band of 0.7 (not worse iff S_BL <= S_carve + 0.3); (ii) the pooled leave-one-category-out score of the PROCEDURE "the rule of 0.7 applied to the pair {carve, BL|w0.75}" at each gap (the winner on the other categories is the arm with the lower worse-sensor median APE; within 0.3 points the forced carve, which changes fewer constants); (iii) the comparison S_BL against S_carve on the reported-gap bins of 3.3. The guard is then evaluated on E-real as 0.5 declares (guarded arm = BL|w0.75 when the reported gap, the actual gap where none is printed, is at most G*, otherwise the forced carve; mean absolute signed error over the 64 item rows of the real ablation in `results/covgap/real/real_arcs.csv`, 31 arcs of scan A and scan B with two foods, next to the unguarded blend, plane closing, the forced carve and the shipped gate); if G* is none or below the grid only the mean absolute errors of the estimators are given.

**3.5 The reported gaps of the T0 scans, and the check of 0.6.** From the gap-0 rung-B rows of the batch (46 scenes x 2 sensors; they are round 1's rows, gate (b)): the distribution of the reported gap (minimum, quartiles, median, maximum, per sensor and pooled; counts above 60, 90, 120, 150, 180 and 210 degrees) and the errors of plane closing, the forced carve, BL|w0.75 and the shipped gate split at the median reported gap (the pooled median over both sensors' rows; rows at or below it against rows above it; median signed error, median APE and worse-sensor score with intervals): description only. This is also the check of 0.6: for every G of the grid, the share of T0 scans whose reported gap exceeds G (the share on which a guard with that G* would choose the carve).

**3.6 Rung NP read-out.** Rung NP (clean depth, ground-truth poses) was run at gap 0 and at gap 150: the same tables (estimators, sensors, worse-sensor score, the change of gap 150 against gap 0 paired as above) next to rung B at the same two gaps; the `ip` and `v3b` NP cells of a subset are equal by construction (clean depth), which the table states.

**3.7 Files.** Code `pipeline/eval/covgap_sim_stats.py`, tests `pipeline/tests/test_covgap_sim_stats.py` (synthetic rows); tables in `results/covgap/sim/` as written: `sim_gap_scores.csv`, `sim_gap_changes.csv`, `sim_worst_case.csv`, `sim_gate_paths.csv`, `sim_few_frames.csv`, `sim_axes.csv`, `sim_gstar.json`, `sim_t0_gaps.json`, `sim_t0_split.csv`, `sim_np.csv`, `sim_not_scannable.csv`, `sim_round1_check.json`, `sim_tables.md` and `results/covgap/sim/provenance.json` (the planned `sim_t0_gaps.csv` became the json and the split csv, and the worst-case, gate-path, few-frames and round-1 tables were added; file list corrected on 2026-12-05 10:08 CST after the tables were written, no rule of this section changed).

## 4. E-sim result (stage-2 worker, written 2026-12-05 10:01 CST; every number is in `results/covgap/sim/` and was written by `python -m eval.covgap_sim_stats tables` from the slim copy of the collected items, nothing is typed in; the tables of this section are copied verbatim from `results/covgap/sim/sim_tables.md`; the rules of section 3 were committed before any score was computed and nothing was chosen after a score was seen; the gate-branch and few-frame tables of 4.4 and the noise-estimate table of 4.3 (d) were added after the first tables were read, they are descriptive and choose nothing)

Sources: results/covgap/sim/sim_tables.md

**4.1 Checks, and the cells that could not be scanned.** The gap-0 rung-B rows of the batch reproduce the committed round-1 baseline table `results/voldial/round1/tables/round1_baseline.csv` (median APE, signed median and both interval ends of the stock gate, the forced carve and plane closing, both sensors; same draws and same category clusters): the largest difference is 1.4e-14 (`results/covgap/sim/sim_round1_check.json`). 14 of the 2392 cells could not be scanned (`results/covgap/sim/sim_not_scannable.csv`): at rung B one cell per sensor at gap 150 and five per sensor at gap 180, at rung NP one per sensor at gap 150, each a subset with 1 to 3 kept frames; no other cell failed and none is missing.

Table, not-scannable cells per gap (`results/covgap/sim/sim_tables.md`):

| rung | gap G | sensor | not scannable | of cells |
|---|---|---|---|---|
| B | 0 | ip | 0 | 46 |
| B | 0 | v3b | 0 | 46 |
| B | 60 | ip | 0 | 184 |
| B | 60 | v3b | 0 | 184 |
| B | 90 | ip | 0 | 184 |
| B | 90 | v3b | 0 | 184 |
| B | 120 | ip | 0 | 184 |
| B | 120 | v3b | 0 | 184 |
| B | 150 | ip | 1 | 184 |
| B | 150 | v3b | 1 | 184 |
| B | 180 | ip | 5 | 184 |
| B | 180 | v3b | 5 | 184 |
| NP | 0 | ip | 0 | 46 |
| NP | 0 | v3b | 0 | 46 |
| NP | 150 | ip | 1 | 184 |
| NP | 150 | v3b | 1 | 184 |

Table, the list of the not-scannable cells (`results/covgap/sim/sim_tables.md`):

| rung | sensor | gap G | placement | scene | kept frames |
|---|---|---|---|---|---|
| B | ip | 150 | 2 | s998047 | 3 |
| B | ip | 180 | 0 | s998040 | 3 |
| B | ip | 180 | 2 | s998045 | 3 |
| B | ip | 180 | 2 | s998046 | 1 |
| B | ip | 180 | 2 | s998047 | 2 |
| B | ip | 180 | 2 | s998055 | 3 |
| B | v3b | 150 | 2 | s998047 | 3 |
| B | v3b | 180 | 0 | s998040 | 3 |
| B | v3b | 180 | 2 | s998045 | 3 |
| B | v3b | 180 | 2 | s998046 | 1 |
| B | v3b | 180 | 2 | s998047 | 2 |
| B | v3b | 180 | 2 | s998055 | 3 |
| NP | ip | 150 | 2 | s998047 | 3 |
| NP | v3b | 150 | 2 | s998047 | 3 |

**4.2 The per-gap tables** (rung B, GT masks, capture T0, 46 DEV scenes in 21 categories, both sensor models; the four placements of a gap pooled as rows; worse-sensor score = the larger of the two sensors' median APE; change = the paired change of that score against gap 0 on the same (scene, sensor, placement) pairs, in points; cells show value [95 % category-clustered interval]). One table per estimator, copied from `results/covgap/sim/sim_tables.md`:

Table, shipped gate (rung B) (`results/covgap/sim/sim_tables.md`):

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +12.7 [+10.1, +19.1] | +10.5 [+5.9, +13.4] | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | 16.1 [10.9, 22.7] | - | - |
| 60 | 184 / 184 | 0 / 0 | +14.1 [+10.2, +19.6] | +10.4 [+5.9, +14.1] | 15.6 [11.5, 23.1] | 13.2 [9.7, 16.2] | 15.6 [11.8, 23.1] | -0.5 [-1.5, +3.0] | 16.1 |
| 90 | 184 / 184 | 0 / 0 | +13.9 [+9.9, +20.1] | +10.2 [+5.9, +13.9] | 16.2 [11.6, 23.3] | 13.3 [10.6, 16.9] | 16.2 [11.9, 23.3] | +0.1 [-1.3, +3.4] | 16.1 |
| 120 | 184 / 184 | 0 / 0 | +13.1 [+9.0, +18.6] | +6.6 [+0.2, +11.6] | 15.8 [11.4, 21.9] | 12.5 [9.0, 15.5] | 15.8 [11.4, 21.9] | -0.3 [-2.4, +3.0] | 16.1 |
| 150 | 183 / 183 | 1 / 1 | +12.3 [+7.2, +18.5] | +2.9 [-2.0, +8.1] | 16.2 [11.6, 21.5] | 13.4 [10.1, 17.4] | 16.2 [11.8, 21.5] | +0.4 [-2.7, +4.3] | 15.9 |
| 180 | 179 / 179 | 5 / 5 | +11.6 [+6.6, +16.4] | -0.5 [-5.7, +4.0] | 14.4 [10.5, 19.0] | 12.4 [9.9, 16.2] | 14.4 [10.9, 19.0] | -1.5 [-4.9, +2.6] | 15.9 |

Table, forced carve (rung B) (`results/covgap/sim/sim_tables.md`):

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +12.9 [+10.2, +19.8] | +10.7 [+6.2, +14.8] | 16.5 [10.9, 23.5] | 12.8 [10.5, 16.3] | 16.5 [10.9, 23.5] | - | - |
| 60 | 184 / 184 | 0 / 0 | +14.7 [+11.2, +20.7] | +11.1 [+6.3, +14.7] | 17.0 [12.2, 23.4] | 13.8 [10.4, 16.4] | 17.0 [12.4, 23.4] | +0.5 [-1.1, +3.1] | 16.5 |
| 90 | 184 / 184 | 0 / 0 | +15.2 [+11.2, +20.7] | +10.9 [+6.1, +14.3] | 17.1 [12.3, 23.7] | 13.8 [11.0, 17.0] | 17.1 [12.4, 23.7] | +0.6 [-1.1, +3.2] | 16.5 |
| 120 | 184 / 184 | 0 / 0 | +15.8 [+11.4, +21.2] | +9.4 [+5.7, +13.3] | 17.8 [13.2, 23.7] | 13.3 [10.7, 16.4] | 17.8 [13.2, 23.7] | +1.3 [-0.7, +4.1] | 16.5 |
| 150 | 183 / 183 | 1 / 1 | +16.1 [+11.6, +21.8] | +6.9 [+3.3, +11.6] | 18.2 [13.8, 23.9] | 12.8 [10.1, 17.4] | 18.2 [13.8, 23.9] | +1.9 [-0.9, +5.1] | 16.3 |
| 180 | 179 / 179 | 5 / 5 | +17.0 [+12.8, +22.5] | +5.8 [-0.4, +9.6] | 18.2 [14.4, 24.2] | 12.2 [9.7, 16.2] | 18.2 [14.4, 24.2] | +1.9 [-1.2, +5.5] | 16.3 |

Table, plane closing (rung B) (`results/covgap/sim/sim_tables.md`):

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +0.7 [-2.8, +8.0] | -0.1 [-3.0, +3.4] | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 7.7 [4.1, 12.1] | - | - |
| 60 | 184 / 184 | 0 / 0 | +0.4 [-2.8, +7.9] | -0.6 [-3.1, +3.5] | 7.1 [3.3, 12.4] | 6.2 [3.9, 8.9] | 7.1 [4.3, 12.4] | -0.6 [-1.6, +0.9] | 7.7 |
| 90 | 184 / 184 | 0 / 0 | +0.7 [-2.4, +7.9] | -1.2 [-3.7, +3.2] | 7.9 [4.3, 12.6] | 7.1 [4.8, 9.5] | 7.9 [5.0, 12.6] | +0.3 [-1.2, +1.9] | 7.7 |
| 120 | 184 / 184 | 0 / 0 | +0.6 [-2.5, +7.8] | -2.6 [-4.8, +1.2] | 8.1 [4.7, 13.2] | 8.0 [5.7, 11.0] | 8.1 [5.7, 13.2] | +0.4 [-1.0, +3.0] | 7.7 |
| 150 | 183 / 183 | 1 / 1 | +0.1 [-3.3, +7.6] | -4.3 [-8.3, -0.1] | 8.7 [5.4, 13.7] | 10.2 [6.8, 15.8] | 10.2 [6.9, 15.8] | +2.2 [-0.3, +7.2] | 8.0 |
| 180 | 179 / 179 | 5 / 5 | +0.2 [-4.2, +7.6] | -6.0 [-13.4, -2.7] | 9.4 [6.9, 12.9] | 11.5 [8.1, 16.2] | 11.5 [8.3, 16.5] | +3.5 [-0.2, +9.2] | 8.0 |

Table, BL w=0.75 (rung B) (`results/covgap/sim/sim_tables.md`):

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +3.6 [-0.1, +9.7] | +2.3 [-2.1, +5.0] | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | 7.0 [4.9, 14.8] | - | - |
| 60 | 184 / 184 | 0 / 0 | +4.2 [+1.1, +10.6] | +2.0 [-1.7, +5.1] | 6.6 [5.2, 13.1] | 5.8 [4.2, 8.0] | 6.6 [5.2, 13.1] | -0.4 [-2.5, +1.0] | 7.0 |
| 90 | 184 / 184 | 0 / 0 | +4.1 [+0.4, +10.4] | +1.1 [-1.7, +4.7] | 7.0 [5.1, 13.5] | 6.4 [4.3, 9.6] | 7.0 [5.2, 13.5] | +0.1 [-2.1, +1.7] | 7.0 |
| 120 | 184 / 184 | 0 / 0 | +5.1 [+1.1, +10.2] | -0.4 [-2.2, +3.3] | 7.6 [5.3, 14.3] | 7.1 [4.7, 9.9] | 7.6 [5.4, 14.3] | +0.7 [-1.7, +2.2] | 7.0 |
| 150 | 183 / 183 | 1 / 1 | +4.7 [+0.6, +10.4] | -1.4 [-5.5, +2.5] | 8.3 [5.4, 15.7] | 8.6 [6.9, 13.1] | 8.6 [6.9, 15.7] | +1.4 [-1.9, +4.8] | 7.2 |
| 180 | 179 / 179 | 5 / 5 | +3.4 [+0.3, +10.5] | -4.4 [-9.7, -0.3] | 8.1 [5.5, 13.1] | 10.1 [8.1, 14.7] | 10.1 [8.1, 15.2] | +3.4 [-2.0, +7.8] | 6.8 |

Table, BL w=0.5 (rung B) (`results/covgap/sim/sim_tables.md`):

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +7.1 [+2.5, +13.3] | +5.4 [+0.5, +8.6] | 9.4 [5.2, 18.1] | 8.4 [5.1, 9.9] | 9.4 [5.7, 18.1] | - | - |
| 60 | 184 / 184 | 0 / 0 | +7.5 [+4.0, +13.4] | +4.7 [+0.8, +8.3] | 9.6 [5.4, 16.9] | 8.0 [4.9, 9.9] | 9.6 [5.6, 16.9] | +0.2 [-2.3, +1.8] | 9.4 |
| 90 | 184 / 184 | 0 / 0 | +7.7 [+3.3, +13.5] | +4.4 [+1.0, +8.1] | 10.0 [5.5, 17.1] | 8.4 [5.2, 10.6] | 10.0 [5.7, 17.1] | +0.6 [-2.1, +2.4] | 9.4 |
| 120 | 184 / 184 | 0 / 0 | +7.9 [+3.6, +13.5] | +3.1 [-0.5, +6.3] | 10.3 [6.7, 17.5] | 8.2 [5.7, 11.0] | 10.3 [6.8, 17.5] | +0.9 [-1.7, +2.4] | 9.4 |
| 150 | 183 / 183 | 1 / 1 | +8.8 [+4.0, +13.2] | +0.7 [-2.4, +4.8] | 10.7 [6.9, 18.3] | 8.8 [5.9, 12.7] | 10.7 [7.3, 18.3] | +1.4 [-2.1, +3.2] | 9.2 |
| 180 | 179 / 179 | 5 / 5 | +8.3 [+3.5, +13.8] | -1.7 [-7.4, +2.0] | 10.4 [6.6, 15.8] | 10.8 [7.6, 13.4] | 10.8 [8.0, 15.9] | +1.6 [-2.5, +4.6] | 9.2 |

**4.3 Reading of the per-gap tables, with the limits of 0.7** (one simulated capture of 24 frames, 46 DEV scenes, the four placements of a gap share their scene, the gap is made by deleting frames from an uneven orbit, the intervals are clustered by category). (a) *Worse-sensor score* (`results/covgap/sim/sim_gap_scores.csv`, `results/covgap/sim/sim_gap_changes.csv`): the shipped gate moves from 16.1 [10.9, 22.7] at gap 0 to 14.4 [10.9, 19.0] at gap 180 (paired change -1.5 [-4.9, +2.6]); the forced carve from 16.5 [10.9, 23.5] to 18.2 [14.4, 24.2] (change +1.9 [-1.2, +5.5]); plane closing from 7.7 [4.1, 12.1] to 10.2 [6.9, 15.8] at gap 150 (change +2.2 [-0.3, +7.2]) and 11.5 [8.3, 16.5] at gap 180 (change +3.5 [-0.2, +9.2]); BL w=0.75 from 7.0 [4.9, 14.8] to 10.1 [8.1, 15.2] at gap 180 (change +3.4 [-2.0, +7.8]). None of the 25 paired changes of the worse-sensor score (five gaps, five estimators) has an interval that excludes 0.

(b) *Per sensor* (`results/covgap/sim/sim_gap_changes.csv`; paired change of the median signed error, points): for sensor v3b plane closing loses volume under a gap, -4.6 [-8.0, -0.9] at gap 150 and -5.4 [-12.6, -2.3] at gap 180 (its median APE changes by +4.2 [+1.5, +9.0] and +5.6 [+2.0, +10.5]; the v3b median signed error is -0.1 at gap 0, -4.3 at gap 150 and -6.0 at gap 180), while for sensor ip it does not: -0.6 [-2.2, +2.7] and -0.5 [-2.4, +2.4]. The forced carve loses volume under v3b too (-3.6 [-6.3, -0.2] at gap 150, -4.7 [-9.6, -1.8] at gap 180) and gains under ip at gap 180 (+4.2 [+0.4, +6.3]), the only per-sensor change in that direction; the shipped gate under v3b falls by -7.6 [-11.9, -2.8] at gap 150 and -11.0 [-16.0, -6.6] at gap 180 (it also switches to plane closing in part of the cells, see 4.4). Of the 50 per-sensor combinations of estimator and gap (five estimators, five gaps, two sensors) 12 have a paired change of the APE or of the signed median whose interval excludes 0; 11 of them are sensor v3b and 1 is sensor ip (the carve at gap 180); the file has none for the worse-sensor score.

(c) *Clean depth* (rung NP, clean depth and ground-truth poses, gaps 0 and 150, `results/covgap/sim/sim_np.csv`; the two sensors' NP cells are equal): plane closing does not lose volume under a 150 degree gap, its APE changes by -0.3 [-1.2, +1.7] and its signed median by +0.0 [-2.3, +1.4], while the forced carve (and with it the shipped gate, which is forced in NP) gains +3.1 [+0.2, +4.4] in APE and +3.4 [+0.8, +4.7] in signed median: unseen space stays occupied. So in this simulation the plane-closing loss under a gap needs the noisy rung B (v3b); rung B differs from NP in the depth noise and in the poses (the pipeline's refined poses against the ground truth), and E-sim did not vary them separately, so it cannot say which of the two it is.

(d) *The noise estimate* (post hoc: not declared in section 3, added after the tables were read, descriptive; `results/covgap/sim/sim_sigma.csv`, median of the depth-noise estimate the stock run makes from the views that remain, mm): for sensor v3b it rises with the gap, 2.83 [2.31, 3.60] at gap 0, 3.94 [3.24, 4.49] at gap 150 and 4.41 [3.84, 4.97] at gap 180, and for sensor ip it does not, 3.12 [2.74, 3.58], 3.22 [2.80, 3.55] and 3.21 [2.84, 3.57]; in the clean-depth rung NP it is 0.23 [0.12, 0.34] and 0.22 [0.15, 0.36] mm at gaps 0 and 150. Frames are only removed, so the depth noise of each remaining frame is the same by construction and what moves with the gap is the noise the pipeline measures; for v3b the loss of plane closing and the rise of the estimate appear together, and E-sim did not vary them separately, so H1 and H2 are confounded in the simulation as they are in the two real scans.

Table, the noise estimate by gap (`results/covgap/sim/sim_tables.md`):

| rung | gap G | n ip / v3b | noise estimate ip (mm) | noise estimate v3b (mm) |
|---|---|---|---|---|
| B | 0 | 46 / 46 | 3.12 [2.74, 3.58] | 2.83 [2.31, 3.60] |
| B | 60 | 184 / 184 | 3.16 [2.75, 3.42] | 2.95 [2.42, 3.72] |
| B | 90 | 184 / 184 | 3.17 [2.76, 3.50] | 3.08 [2.58, 3.91] |
| B | 120 | 184 / 184 | 3.15 [2.75, 3.42] | 3.39 [2.91, 4.11] |
| B | 150 | 183 / 183 | 3.22 [2.80, 3.55] | 3.94 [3.24, 4.49] |
| B | 180 | 179 / 179 | 3.21 [2.84, 3.57] | 4.41 [3.84, 4.97] |
| NP | 0 | 46 / 46 | 0.23 [0.12, 0.34] | 0.23 [0.12, 0.34] |
| NP | 150 | 183 / 183 | 0.22 [0.15, 0.36] | 0.22 [0.15, 0.36] |

Table, rung B, the worst case for the gaps that have not-scannable cells (every such cell counted as a row of infinite error; `results/covgap/sim/sim_tables.md`):

| gap G | estimator | scored ip / v3b | not scannable ip / v3b | worst-case median APE ip | worst-case median APE v3b | worst-case worse-sensor score | scannable-only median APE ip / v3b |
|---|---|---|---|---|---|---|---|
| 150 | shipped gate | 183 / 183 | 1 / 1 | 16.3 [11.7, 21.6] | 13.4 [10.1, 17.5] | 16.3 [11.9, 21.6] | 16.2 / 13.4 |
| 150 | forced carve | 183 / 183 | 1 / 1 | 18.3 [14.1, 24.1] | 12.8 [10.1, 17.6] | 18.3 [14.1, 24.1] | 18.2 / 12.8 |
| 150 | plane closing | 183 / 183 | 1 / 1 | 8.8 [5.4, 13.9] | 10.5 [6.9, 15.8] | 10.5 [6.9, 15.8] | 8.7 / 10.2 |
| 150 | BL w=0.75 | 183 / 183 | 1 / 1 | 8.5 [5.4, 15.7] | 8.7 [6.9, 13.2] | 8.7 [6.9, 15.7] | 8.3 / 8.6 |
| 150 | BL w=0.5 | 183 / 183 | 1 / 1 | 10.7 [6.9, 18.3] | 8.9 [6.1, 12.7] | 10.7 [7.3, 18.3] | 10.7 / 8.8 |
| 180 | shipped gate | 179 / 179 | 5 / 5 | 15.4 [11.0, 19.6] | 12.8 [10.2, 16.3] | 15.4 [11.3, 19.7] | 14.4 / 12.4 |
| 180 | forced carve | 179 / 179 | 5 / 5 | 18.5 [15.1, 24.5] | 12.6 [10.0, 16.4] | 18.5 [15.1, 24.5] | 18.2 / 12.2 |
| 180 | plane closing | 179 / 179 | 5 / 5 | 9.9 [7.3, 13.4] | 12.8 [8.2, 17.3] | 12.8 [8.5, 17.3] | 9.4 / 11.5 |
| 180 | BL w=0.75 | 179 / 179 | 5 / 5 | 8.4 [5.6, 14.4] | 10.6 [8.3, 15.3] | 10.6 [8.3, 15.9] | 8.1 / 10.1 |
| 180 | BL w=0.5 | 179 / 179 | 5 / 5 | 10.7 [6.9, 16.9] | 11.0 [7.8, 14.1] | 11.0 [8.6, 16.9] | 10.4 / 10.8 |

The not-scannable cells change nothing of the reading: with each counted as an infinite error the worse-sensor score of plane closing is 12.8 [8.5, 17.3] at gap 150 and 10.5 [6.9, 15.8] at gap 180 (`results/covgap/sim/sim_worst_case.csv`), against 10.2 [6.9, 15.8] and 11.5 [8.3, 16.5] on the scannable cells (`results/covgap/sim/sim_gap_scores.csv`).

**4.4 What the shipped gate did, and the cells with 4 to 7 kept frames.** Table, the branch each stock run of rung B took (`results/covgap/sim/sim_tables.md`):

| gap G | sensor | rows | on the carve | plane: fewer than 8 views | plane: gap above 210 | plane: noise estimate outside its range |
|---|---|---|---|---|---|---|
| 0 | ip | 46 | 45 | 0 | 1 | 0 |
| 0 | v3b | 46 | 45 | 0 | 1 | 0 |
| 60 | ip | 184 | 176 | 0 | 7 | 1 |
| 60 | v3b | 184 | 176 | 0 | 7 | 1 |
| 90 | ip | 184 | 173 | 2 | 7 | 2 |
| 90 | v3b | 184 | 174 | 2 | 7 | 1 |
| 120 | ip | 184 | 156 | 2 | 24 | 2 |
| 120 | v3b | 184 | 155 | 2 | 25 | 2 |
| 150 | ip | 183 | 140 | 7 | 33 | 3 |
| 150 | v3b | 183 | 142 | 7 | 33 | 1 |
| 180 | ip | 179 | 117 | 12 | 48 | 2 |
| 180 | v3b | 179 | 108 | 12 | 58 | 1 |

(`results/covgap/sim/sim_gate_paths.csv`, `results/covgap/sim/sim_few_frames.csv`) At gap 180, of 179 scannable rows per sensor, 117 (ip) and 108 (v3b) stay on the carve; the others take plane closing: 48 and 58 because the largest azimuth gap the pipeline measured exceeds 210 degrees, 12 and 12 because fewer than 8 views remain, 2 and 1 because the noise estimate is outside its range. In the cells with 4 to 7 kept frames the gate is plane closing and plane closing under-estimates: median signed error -30.2 [-49.3, -0.7] at gap 150 (14 rows of 6 scenes, both sensors pooled) and -22.5 [-38.2, -7.1] at gap 180 (24 rows of 12 scenes), median APE 30.7 [10.0, 49.7] and 22.5 [12.9, 38.2]; the forced carve in the same cells has median APE 12.0 [4.6, 36.9] and 13.0 [9.6, 27.5] and signed median +2.9 [-19.9, +23.1] and +9.6 [-1.7, +27.5] (descriptive: few scenes, wide intervals).

Table, the cells with 4 to 7 kept frames (`results/covgap/sim/sim_tables.md`):

| gap G | estimator | rows | kept frames min / max | median APE | median signed error |
|---|---|---|---|---|---|
| 90 | shipped gate | 4 | 5 / 6 | 33.2 [21.1, 40.5] | -33.2 [-40.5, -21.1] |
| 90 | forced carve | 4 | 5 / 6 | 9.0 [9.0, 11.1] | +4.5 [-0.8, +11.1] |
| 90 | plane closing | 4 | 5 / 6 | 33.2 [21.1, 40.5] | -33.2 [-40.5, -21.1] |
| 90 | BL w=0.75 | 4 | 5 / 6 | 25.3 [14.1, 32.4] | -25.3 [-32.4, -14.1] |
| 120 | shipped gate | 4 | 4 / 5 | 43.4 [31.1, 61.8] | -43.4 [-61.8, -31.1] |
| 120 | forced carve | 4 | 4 / 5 | 10.6 [10.6, 11.8] | -4.6 [-11.8, +5.8] |
| 120 | plane closing | 4 | 4 / 5 | 43.4 [31.1, 61.8] | -43.4 [-61.8, -31.1] |
| 120 | BL w=0.75 | 4 | 4 / 5 | 36.8 [23.3, 53.6] | -36.8 [-53.6, -23.3] |
| 150 | shipped gate | 14 | 4 / 7 | 30.7 [10.0, 49.7] | -30.2 [-49.3, -0.7] |
| 150 | forced carve | 14 | 4 / 7 | 12.0 [4.6, 36.9] | +2.9 [-19.9, +23.1] |
| 150 | plane closing | 14 | 4 / 7 | 30.7 [10.0, 49.7] | -30.2 [-49.3, -0.7] |
| 150 | BL w=0.75 | 14 | 4 / 7 | 23.8 [5.5, 46.7] | -23.5 [-45.3, +5.0] |
| 180 | shipped gate | 24 | 4 / 7 | 22.5 [12.9, 38.2] | -22.5 [-38.2, -7.1] |
| 180 | forced carve | 24 | 4 / 7 | 13.0 [9.6, 27.5] | +9.6 [-1.7, +27.5] |
| 180 | plane closing | 24 | 4 / 7 | 22.5 [12.9, 38.2] | -22.5 [-38.2, -7.1] |
| 180 | BL w=0.75 | 24 | 4 / 7 | 19.0 [12.6, 30.9] | -14.9 [-30.9, +1.6] |

**4.5 The reported gap as the axis** (rows of all gaps and placements of rung B pooled and binned by the gap the pipeline reported, the actual gap of the kept frames where none is printed; `results/covgap/sim/sim_axes.csv`). In the bin above 210 degrees the shipped gate has fallen back to plane closing and equals it, 8.3 [5.8, 15.5], against 20.9 [16.0, 25.7] for the forced carve, which is the carve's worst bin; over the seven bins the worse-sensor score of plane closing ranges from 6.3 to 10.9 and that of the forced carve from 13.6 to 20.9. 

Table, by the gap the pipeline reported (`results/covgap/sim/sim_tables.md`):

| bin (degrees) | n ip / v3b (fallback) | shipped gate, worse-sensor score | forced carve, worse-sensor score | plane closing, worse-sensor score | BL w=0.75, worse-sensor score | BL w=0.5, worse-sensor score |
|---|---|---|---|---|---|---|
| 0-60 | 26 / 28 (0 / 0) | 16.8 [10.5, 23.8] | 16.8 [10.5, 23.8] | 6.3 [3.2, 14.7] | 6.5 [5.1, 17.8] | 9.5 [4.5, 19.9] |
| 61-90 | 106 / 101 (1 / 0) | 13.6 [9.3, 25.4] | 13.6 [9.3, 25.4] | 8.5 [4.9, 13.8] | 6.7 [4.8, 17.5] | 7.5 [4.7, 20.2] |
| 91-120 | 155 / 160 (1 / 1) | 15.6 [11.5, 24.1] | 15.6 [11.5, 24.1] | 8.6 [5.3, 15.4] | 7.5 [4.9, 17.1] | 9.5 [5.5, 20.4] |
| 121-150 | 164 / 163 (3 / 2) | 15.9 [11.9, 19.2] | 16.4 [12.4, 19.6] | 6.7 [4.2, 9.8] | 6.5 [4.4, 11.4] | 9.2 [5.6, 13.4] |
| 151-180 | 202 / 195 (7 / 6) | 19.3 [14.4, 25.2] | 19.3 [15.0, 25.2] | 10.9 [6.2, 17.5] | 9.7 [6.9, 17.9] | 11.4 [8.5, 20.0] |
| 181-210 | 173 / 173 (7 / 7) | 18.2 [12.0, 24.1] | 19.3 [12.0, 25.2] | 10.8 [7.4, 17.1] | 10.5 [6.9, 17.6] | 9.9 [7.0, 21.1] |
| 211-360 | 134 / 140 (14 / 13) | 8.3 [5.8, 15.5] | 20.9 [16.0, 25.7] | 8.3 [5.8, 15.5] | 7.9 [5.6, 15.5] | 12.0 [7.6, 15.4] |

Table, by the actual gap of the kept frames (`results/covgap/sim/sim_tables.md`):

| bin (degrees) | n ip / v3b (fallback) | shipped gate, worse-sensor score | forced carve, worse-sensor score | plane closing, worse-sensor score | BL w=0.75, worse-sensor score | BL w=0.5, worse-sensor score |
|---|---|---|---|---|---|---|
| 0-60 | 21 / 21 | 15.9 [10.4, 25.4] | 15.9 [10.4, 25.4] | 8.3 [4.4, 14.9] | 6.5 [5.1, 17.9] | 9.2 [4.7, 22.0] |
| 61-90 | 92 / 92 | 14.4 [10.2, 25.6] | 14.4 [10.2, 25.6] | 8.2 [5.1, 13.8] | 6.8 [4.9, 17.5] | 8.6 [4.5, 20.4] |
| 91-120 | 154 / 154 | 17.1 [11.3, 24.4] | 17.1 [11.3, 24.4] | 9.4 [6.0, 16.0] | 8.3 [5.4, 18.3] | 10.3 [5.5, 20.8] |
| 121-150 | 156 / 156 | 16.3 [12.5, 19.6] | 16.6 [12.8, 19.6] | 6.2 [3.7, 10.3] | 6.7 [4.9, 11.5] | 9.4 [6.4, 14.0] |
| 151-180 | 179 / 179 | 17.1 [13.7, 22.9] | 17.2 [13.8, 22.8] | 8.7 [5.9, 14.6] | 7.9 [5.5, 14.8] | 9.9 [8.0, 18.2] |
| 181-210 | 214 / 214 | 18.2 [13.5, 25.3] | 19.3 [13.9, 25.3] | 12.7 [7.4, 17.1] | 10.5 [7.0, 16.8] | 10.3 [7.3, 19.8] |
| 211-360 | 144 / 144 | 8.9 [5.8, 15.5] | 19.6 [14.9, 25.7] | 8.9 [5.8, 16.1] | 7.5 [5.7, 14.6] | 11.5 [7.1, 14.9] |

**4.6 G* (reported, not used: A1 item 1).** By the rule of 3.4 G* = none: BL w=0.75 is not worse than the forced carve at any gap of the grid (`results/covgap/sim/sim_gstar.json`): the difference of the worse-sensor scores, blend minus carve, is -9.48 at gap 0 and -10.40 to -8.05 over the six gaps (6.97 against 16.45 at gap 0, 10.15 against 18.20 at gap 180); with the 0.3-point band (sensitivity i) it is none as well; the pooled leave-one-category-out score of the procedure 'the rule of 0.7 on the pair' equals the blend's own score at every gap (the blend wins all 21 folds at every gap, sensitivity ii); on the reported-gap bins the blend is better than the carve in all 7 bins, by 6.90 to 13.04 points (sensitivity iii). No guard is needed in simulation, and none is registered (A1 item 1). The guard of 0.5 is therefore not defined on E-real; the mean absolute signed error over the 64 item rows of the real ablation is 7.65 % for the shipped gate, 7.65 % for the forced carve, 4.30 % for plane closing, 4.92 % for BL w=0.75 and 5.75 % for BL w=0.5 (`results/covgap/sim/sim_gstar.json`, from `results/covgap/real/real_arcs.csv`).

Table, G* (`results/covgap/sim/sim_tables.md`):

| gap G | forced carve | BL w=0.75 | BL minus carve | not worse (rule) | not worse (0.3 band) | LOCO procedure score | folds won by carve / BL (of categories) |
|---|---|---|---|---|---|---|---|
| 0 | 16.45 | 6.97 | -9.48 | yes | yes | 6.97 | 0 / 21 (of 21) |
| 60 | 16.99 | 6.59 | -10.40 | yes | yes | 6.59 | 0 / 21 (of 21) |
| 90 | 17.10 | 7.03 | -10.07 | yes | yes | 7.03 | 0 / 21 (of 21) |
| 120 | 17.78 | 7.64 | -10.14 | yes | yes | 7.64 | 0 / 21 (of 21) |
| 150 | 18.20 | 8.62 | -9.58 | yes | yes | 8.62 | 0 / 21 (of 21) |
| 180 | 18.20 | 10.15 | -8.05 | yes | yes | 10.15 | 0 / 21 (of 21) |

Sensitivity iii, the same comparison on the reported-gap bins (`results/covgap/sim/sim_tables.md`):

| reported gap bin | forced carve | BL w=0.75 | BL minus carve |
|---|---|---|---|
| 0-60 | 16.85 | 6.52 | -10.33 |
| 61-90 | 13.57 | 6.68 | -6.90 |
| 91-120 | 15.60 | 7.46 | -8.15 |
| 121-150 | 16.43 | 6.52 | -9.91 |
| 151-180 | 19.29 | 9.74 | -9.54 |
| 181-210 | 19.35 | 10.45 | -8.90 |
| 211-360 | 20.92 | 7.88 | -13.04 |

The guard on E-real (`results/covgap/sim/sim_tables.md`):

| arm | mean absolute error (%) |
|---|---|
| shipped gate | 7.65 |
| forced carve | 7.65 |
| plane closing | 4.30 |
| BL w=0.75 | 4.92 |
| BL w=0.5 | 5.75 |
| guarded arm | not defined: G* = none |

**4.7 The reported gaps of the T0 scans, and the check of 0.6** (gap-0 rung-B rows, 46 scenes x 2 sensors = 92 rows, all with a printed gap; `results/covgap/sim/sim_t0_gaps.json`, `results/covgap/sim/sim_t0_split.csv`). The gap the pipeline reports at gap 0 runs from 26 to 241 degrees with median 68.0; 48 of the 92 rows are above 60 degrees, 34 above 90, 22 above 120, 12 above 150, 3 above 180 and 2 above 210 (the gate's limit). Split at the median (68.0 degrees) the round-1 errors read, worse-sensor score at or below / above the median: shipped gate 12.7 [10.1, 22.9] / 17.8 [12.8, 27.6], forced carve 12.7 [10.1, 22.9] / 19.0 [14.8, 27.6], plane closing 7.3 [4.4, 12.7] / 8.6 [3.0, 17.5], BL w=0.75 5.9 [4.3, 16.1] / 8.0 [4.9, 17.8]: the carve (and the gate that sits on it) is worse by about 6.3 points on the scans with the larger reported gap, plane closing by 1.3 (a description of round 1, not a paired change: the two halves hold different scenes). No guard is registered, so no T0 scan is affected by one; for the record, any G* below 180 would have chosen the carve on a share of the T0 scans equal to the share above G* in this distribution.

Table, the distribution of the reported gap at gap 0 (`results/covgap/sim/sim_tables.md`):

| rows | rows without a printed gap | min | p25 | median | p75 | max | above 60 | above 90 | above 120 | above 150 | above 180 | above 210 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pooled | 92 (0 none) | 26 | 36.0 | 68.0 | 114.0 | 241 | 48 (52 %) | 34 (37 %) | 22 (24 %) | 12 (13 %) | 3 (3 %) | 2 (2 %) |
| ip | 46 (0 none) | 26 | 36.8 | 68.0 | 113.0 | 241 | 24 (52 %) | 17 (37 %) | 11 (24 %) | 6 (13 %) | 1 (2 %) | 1 (2 %) |
| v3b | 46 (0 none) | 27 | 35.2 | 68.5 | 113.8 | 236 | 24 (52 %) | 17 (37 %) | 11 (24 %) | 6 (13 %) | 2 (4 %) | 1 (2 %) |

Table, the round-1 errors split at the median reported gap (`results/covgap/sim/sim_tables.md`):

| half | estimator | n ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score |
|---|---|---|---|---|---|---|---|
| at or below the median | shipped gate | 24 / 23 | +11.1 [+7.3, +19.7] | +8.2 [+3.2, +11.3] | 12.7 [10.1, 22.9] | 10.5 [8.0, 13.4] | 12.7 [10.1, 22.9] |
| at or below the median | forced carve | 24 / 23 | +11.1 [+7.3, +19.7] | +8.2 [+3.2, +11.3] | 12.7 [10.1, 22.9] | 10.5 [8.0, 13.4] | 12.7 [10.1, 22.9] |
| at or below the median | plane closing | 24 / 23 | -0.3 [-5.3, +8.3] | -1.9 [-4.7, +3.5] | 7.3 [3.1, 12.7] | 6.1 [4.1, 8.5] | 7.3 [4.4, 12.7] |
| at or below the median | BL w=0.75 | 24 / 23 | +2.0 [-1.5, +10.0] | -0.0 [-5.1, +3.5] | 5.8 [2.9, 16.1] | 5.9 [2.8, 9.9] | 5.9 [4.3, 16.1] |
| at or below the median | BL w=0.5 | 24 / 23 | +4.4 [+2.1, +12.9] | +2.0 [-1.5, +5.7] | 8.0 [2.4, 18.1] | 5.7 [4.1, 9.7] | 8.0 [4.1, 18.1] |
| above the median | shipped gate | 22 / 23 | +16.5 [+7.3, +27.6] | +15.7 [+6.0, +18.1] | 17.8 [10.5, 27.6] | 16.3 [10.9, 21.6] | 17.8 [12.8, 27.6] |
| above the median | forced carve | 22 / 23 | +17.8 [+10.5, +27.6] | +16.3 [+10.5, +21.6] | 19.0 [10.9, 27.6] | 16.3 [12.8, 22.6] | 19.0 [14.8, 27.6] |
| above the median | plane closing | 22 / 23 | +1.5 [-2.7, +13.7] | +0.8 [-3.0, +10.4] | 8.6 [2.7, 17.5] | 5.7 [1.5, 15.2] | 8.6 [3.0, 17.5] |
| above the median | BL w=0.75 | 22 / 23 | +5.3 [+0.7, +17.0] | +4.6 [-0.5, +10.8] | 8.0 [4.9, 17.8] | 6.4 [4.4, 14.4] | 8.0 [4.9, 17.8] |
| above the median | BL w=0.5 | 22 / 23 | +9.4 [+4.0, +20.5] | +8.5 [+5.1, +12.7] | 12.4 [5.2, 20.6] | 8.9 [7.9, 16.7] | 12.4 [8.3, 20.6] |

**4.8 Rung NP** (clean depth, ground-truth poses; gaps 0 and 150; the sensors' NP cells are equal; `results/covgap/sim/sim_tables.md`). Tables for the shipped gate, the forced carve, plane closing and BL w=0.75:

Table, shipped gate (rung NP) (`results/covgap/sim/sim_tables.md`):

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +9.2 [+6.6, +17.4] | +9.2 [+6.6, +17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | - | - |
| 150 | 183 / 183 | 1 / 1 | +12.5 [+8.9, +17.7] | +12.5 [+8.9, +17.7] | 12.5 [9.1, 17.7] | 12.5 [9.1, 17.7] | 12.5 [9.1, 17.7] | +3.1 [+0.2, +4.4] | 9.4 |

Table, forced carve (rung NP) (`results/covgap/sim/sim_tables.md`):

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +9.2 [+6.6, +17.4] | +9.2 [+6.6, +17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | - | - |
| 150 | 183 / 183 | 1 / 1 | +12.5 [+8.9, +17.7] | +12.5 [+8.9, +17.7] | 12.5 [9.1, 17.7] | 12.5 [9.1, 17.7] | 12.5 [9.1, 17.7] | +3.1 [+0.2, +4.4] | 9.4 |

Table, plane closing (rung NP) (`results/covgap/sim/sim_tables.md`):

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +0.4 [-2.3, +7.2] | +0.4 [-2.3, +7.2] | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | 5.7 [3.3, 8.8] | - | - |
| 150 | 183 / 183 | 1 / 1 | +0.6 [-2.2, +6.4] | +0.6 [-2.2, +6.4] | 5.9 [3.4, 8.9] | 5.9 [3.4, 8.9] | 5.9 [3.4, 8.9] | -0.3 [-1.2, +1.7] | 6.2 |

Table, BL w=0.75 (rung NP) (`results/covgap/sim/sim_tables.md`):

| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 46 / 46 | 0 / 0 | +2.7 [+0.2, +5.5] | +2.7 [+0.2, +5.5] | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | 4.7 [2.9, 9.5] | - | - |
| 150 | 183 / 183 | 1 / 1 | +3.0 [+0.5, +7.9] | +3.0 [+0.5, +7.9] | 4.6 [3.4, 9.6] | 4.6 [3.4, 9.6] | 4.6 [3.4, 9.6] | -0.1 [-0.9, +1.6] | 4.8 |

## 5. A1 result: the support surface (stage-2 worker, written 2026-12-05 10:16 CST; every number is in `results/covgap/support/` and `results/covgap/gates/identity_support.json`, written by `python -m eval.covgap_support` from the run files in `results/covgap/support/runs/`; the tables of this section are copied verbatim from `results/covgap/support/support_shift.md`; the conventions of A1.w4 and the tolerance of A1.w6 were committed before the first cell ran)

Sources: results/covgap/support/support_shift.md

**5.1 Identity gate and runs** (`results/covgap/gates/identity_support.json`). Status PASS: the shift-0 runs of both scans and both modes through the wrapper reproduce the 16 numbers of gate (a) against the all-frame rows of `results/corrfit_real/real_cells.csv` with a largest difference of 8.1e-07 mL (tolerance 1e-6), stage 1's own gap-0 run files (20 numbers: stock, carve, plane closing, envelope and footprint of the four cells) with a largest difference of 0.0 (tolerance 1e-9), and the four base heights of `results/realcheck/tables_runs.csv` (6.27, 5.45, 5.00 and 5.00 mm). 56 runs were made on this machine (13 shifts x 2 scans x 2 modes, and the towel scan at the two interpolated shifts in both modes); in every one the wrapper was called exactly once per food, and the gate string of each scan was the same at every shift (`results/covgap/support/support_shift.md`, extras).

**5.2 Verdict on the prediction of A1 item 3** (`results/covgap/support/verdict.json`):

H3 is NOT rejected by the prediction of A1 item 3 (base lowering d that equalises the towel-scan plane-closing envelope to the plate-scan envelope, linear interpolation over the 1 mm grid): kiwi: d = 5.89 mm; sweet potato: d = 5.45 mm; both values lie inside 1 to 9 mm and differ by 0.44 mm (less than 3 mm). By A1 item 6 this is consistency with the data, not proof.

**5.3 (a) The sensitivity tables** (`results/covgap/support/support_shift.csv`; plane closing = envelope minus underside term, forced carve = the carve-mode run; shift negative = base lowered; rows marked exact are the towel runs at the interpolated shifts, rows marked extension are -9 and -10 mm). Every estimator rises when the base is lowered and falls when it is raised, at every 1 mm step of the grid, and the shipped gate equals the forced carve at every shift (the gate's decision does not depend on the base). One table per scan and food, copied from `results/covgap/support/support_shift.md`:

Table, plate scan (20261017_212836), kiwi (`results/covgap/support/support_shift.md`):

| shift (mm) | kind | base above fused plane (mm) | footprint (cm2) | envelope (mL) | underside (mL) | plane closing (mL) | err % | forced carve (mL) | err % | BL w=0.75 (mL) | err % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -10.000 | extension | -3.73 | 33.04 | 145.39 | 25.60 | 119.79 | +32.4 | 130.30 | +44.0 | 122.33 | +35.2 |
| -9.000 | extension | -2.73 | 33.04 | 142.29 | 24.94 | 117.35 | +29.7 | 126.89 | +40.2 | 119.66 | +32.2 |
| -8.000 | grid | -1.73 | 33.04 | 139.19 | 24.28 | 114.90 | +27.0 | 123.89 | +36.9 | 117.09 | +29.4 |
| -7.000 | grid | -0.73 | 33.04 | 136.08 | 23.62 | 112.46 | +24.3 | 120.51 | +33.2 | 114.42 | +26.4 |
| -6.000 | grid | 0.27 | 33.04 | 132.98 | 22.96 | 110.02 | +21.6 | 117.51 | +29.8 | 111.85 | +23.6 |
| -5.000 | grid | 1.27 | 33.04 | 129.88 | 22.30 | 107.58 | +18.9 | 114.18 | +26.2 | 109.19 | +20.7 |
| -4.000 | grid | 2.27 | 33.04 | 126.78 | 21.64 | 105.14 | +16.2 | 111.18 | +22.8 | 106.62 | +17.8 |
| -3.000 | grid | 3.27 | 33.04 | 123.68 | 20.98 | 102.70 | +13.5 | 107.91 | +19.2 | 103.98 | +14.9 |
| -2.000 | grid | 4.27 | 33.04 | 120.58 | 20.32 | 100.26 | +10.8 | 105.06 | +16.1 | 101.44 | +12.1 |
| -1.000 | grid | 5.27 | 33.04 | 117.48 | 19.66 | 97.82 | +8.1 | 101.81 | +12.5 | 98.80 | +9.2 |
| +0.000 | grid | 6.27 | 33.04 | 114.38 | 19.05 | 95.33 | +5.3 | 98.80 | +9.2 | 96.19 | +6.3 |
| +1.000 | grid | 7.27 | 33.04 | 111.29 | 18.39 | 92.90 | +2.7 | 95.73 | +5.8 | 93.60 | +3.4 |
| +2.000 | grid | 8.27 | 33.04 | 108.19 | 17.73 | 90.47 | -0.0 | 92.98 | +2.7 | 91.09 | +0.7 |

Table, plate scan (20261017_212836), sweet potato (`results/covgap/support/support_shift.md`):

| shift (mm) | kind | base above fused plane (mm) | footprint (cm2) | envelope (mL) | underside (mL) | plane closing (mL) | err % | forced carve (mL) | err % | BL w=0.75 (mL) | err % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -10.000 | extension | -4.55 | 66.96 | 352.87 | 58.95 | 293.92 | +16.6 | 311.52 | +23.6 | 298.23 | +18.3 |
| -9.000 | extension | -3.55 | 66.96 | 346.91 | 57.61 | 289.30 | +14.8 | 305.73 | +21.3 | 293.33 | +16.4 |
| -8.000 | grid | -2.55 | 66.96 | 340.96 | 56.27 | 284.69 | +13.0 | 300.98 | +19.4 | 288.68 | +14.6 |
| -7.000 | grid | -1.55 | 66.96 | 335.00 | 54.93 | 280.07 | +11.1 | 295.18 | +17.1 | 283.77 | +12.6 |
| -6.000 | grid | -0.55 | 66.96 | 329.04 | 53.59 | 275.45 | +9.3 | 290.32 | +15.2 | 279.10 | +10.8 |
| -5.000 | grid | 0.45 | 66.96 | 323.09 | 52.25 | 270.84 | +7.5 | 284.54 | +12.9 | 274.20 | +8.8 |
| -4.000 | grid | 1.45 | 66.96 | 317.13 | 50.91 | 266.22 | +5.6 | 279.69 | +11.0 | 269.53 | +7.0 |
| -3.000 | grid | 2.45 | 66.96 | 311.18 | 49.57 | 261.60 | +3.8 | 273.84 | +8.7 | 264.61 | +5.0 |
| -2.000 | grid | 3.45 | 66.96 | 305.22 | 48.23 | 256.99 | +2.0 | 268.92 | +6.7 | 259.92 | +3.1 |
| -1.000 | grid | 4.45 | 66.96 | 299.26 | 46.89 | 252.37 | +0.1 | 263.06 | +4.4 | 255.00 | +1.2 |
| +0.000 | grid | 5.45 | 66.96 | 293.31 | 45.64 | 247.66 | -1.7 | 258.00 | +2.4 | 250.21 | -0.7 |
| +1.000 | grid | 6.45 | 66.96 | 287.35 | 44.31 | 243.05 | -3.6 | 252.71 | +0.3 | 245.43 | -2.6 |
| +2.000 | grid | 7.45 | 66.84 | 281.40 | 42.96 | 238.44 | -5.4 | 247.98 | -1.6 | 240.79 | -4.4 |

Table, towel scan (20261017_213105), kiwi (`results/covgap/support/support_shift.md`):

| shift (mm) | kind | base above fused plane (mm) | footprint (cm2) | envelope (mL) | underside (mL) | plane closing (mL) | err % | forced carve (mL) | err % | BL w=0.75 (mL) | err % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -10.000 | extension | -5.00 | 33.20 | 127.54 | 22.05 | 105.48 | +16.6 | 123.17 | +36.1 | 109.65 | +21.2 |
| -9.000 | extension | -4.00 | 33.20 | 124.33 | 21.39 | 102.94 | +13.7 | 119.60 | +32.2 | 106.87 | +18.1 |
| -8.000 | grid | -3.00 | 33.20 | 121.13 | 20.73 | 100.40 | +10.9 | 116.53 | +28.8 | 104.21 | +15.2 |
| -7.000 | grid | -2.00 | 33.20 | 117.92 | 20.06 | 97.86 | +8.1 | 112.96 | +24.8 | 101.44 | +12.1 |
| -6.000 | grid | -1.00 | 33.20 | 114.72 | 19.40 | 95.32 | +5.3 | 109.89 | +21.4 | 98.77 | +9.1 |
| -5.894 | exact | -0.89 | 33.20 | 114.38 | 19.33 | 95.05 | +5.0 | 109.35 | +20.8 | 98.44 | +8.8 |
| -5.452 | exact | -0.45 | 33.20 | 112.96 | 19.03 | 93.93 | +3.8 | 107.72 | +19.0 | 97.20 | +7.4 |
| -5.000 | grid | 0.00 | 33.20 | 111.52 | 18.73 | 92.78 | +2.5 | 106.32 | +17.5 | 96.00 | +6.1 |
| -4.000 | grid | 1.00 | 33.20 | 108.31 | 18.07 | 90.24 | -0.3 | 103.25 | +14.1 | 93.33 | +3.1 |
| -3.000 | grid | 2.00 | 33.20 | 105.11 | 17.41 | 87.70 | -3.1 | 99.68 | +10.1 | 90.55 | +0.1 |
| -2.000 | grid | 3.00 | 33.12 | 101.91 | 16.74 | 85.18 | -5.9 | 96.63 | +6.8 | 87.91 | -2.9 |
| -1.000 | grid | 4.00 | 33.12 | 98.73 | 16.07 | 82.65 | -8.7 | 93.02 | +2.8 | 85.13 | -5.9 |
| +0.000 | grid | 5.00 | 32.80 | 95.56 | 15.31 | 80.25 | -11.3 | 90.05 | -0.5 | 82.59 | -8.7 |
| +1.000 | grid | 6.00 | 32.76 | 92.42 | 14.63 | 77.79 | -14.0 | 86.61 | -4.3 | 79.91 | -11.7 |
| +2.000 | grid | 7.00 | 32.72 | 89.34 | 13.96 | 75.37 | -16.7 | 83.64 | -7.6 | 77.36 | -14.5 |

Table, towel scan (20261017_213105), sweet potato (`results/covgap/support/support_shift.md`):

| shift (mm) | kind | base above fused plane (mm) | footprint (cm2) | envelope (mL) | underside (mL) | plane closing (mL) | err % | forced carve (mL) | err % | BL w=0.75 (mL) | err % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -10.000 | extension | -5.00 | 67.60 | 322.27 | 50.85 | 271.42 | +7.7 | 316.29 | +25.5 | 282.00 | +11.9 |
| -9.000 | extension | -4.00 | 67.60 | 315.90 | 49.50 | 266.40 | +5.7 | 309.51 | +22.8 | 276.58 | +9.8 |
| -8.000 | grid | -3.00 | 67.60 | 309.53 | 48.15 | 261.38 | +3.7 | 302.77 | +20.1 | 271.17 | +7.6 |
| -7.000 | grid | -2.00 | 67.60 | 303.16 | 46.80 | 256.37 | +1.7 | 295.99 | +17.5 | 265.75 | +5.5 |
| -6.000 | grid | -1.00 | 67.60 | 296.80 | 45.44 | 251.35 | -0.3 | 289.25 | +14.8 | 260.33 | +3.3 |
| -5.894 | exact | -0.89 | 67.60 | 296.12 | 45.30 | 250.82 | -0.5 | 288.49 | +14.5 | 259.75 | +3.1 |
| -5.452 | exact | -0.45 | 67.60 | 293.31 | 44.70 | 248.61 | -1.3 | 285.60 | +13.3 | 257.38 | +2.1 |
| -5.000 | grid | 0.00 | 67.60 | 290.43 | 44.09 | 246.34 | -2.2 | 282.47 | +12.1 | 254.91 | +1.2 |
| -4.000 | grid | 1.00 | 67.60 | 284.06 | 42.74 | 241.32 | -4.2 | 275.73 | +9.4 | 249.50 | -1.0 |
| -3.000 | grid | 2.00 | 67.60 | 277.69 | 41.39 | 236.31 | -6.2 | 268.95 | +6.7 | 244.08 | -3.1 |
| -2.000 | grid | 3.00 | 67.60 | 271.33 | 40.04 | 231.29 | -8.2 | 262.22 | +4.1 | 238.66 | -5.3 |
| -1.000 | grid | 4.00 | 67.60 | 264.96 | 38.68 | 226.28 | -10.2 | 255.44 | +1.4 | 233.24 | -7.4 |
| +0.000 | grid | 5.00 | 67.60 | 258.59 | 37.33 | 221.26 | -12.2 | 248.74 | -1.3 | 227.83 | -9.6 |
| +1.000 | grid | 6.00 | 67.60 | 252.22 | 35.98 | 216.25 | -14.2 | 241.85 | -4.0 | 222.38 | -11.8 |
| +2.000 | grid | 7.00 | 67.60 | 245.86 | 34.63 | 211.23 | -16.2 | 235.07 | -6.7 | 216.95 | -13.9 |

**5.4 (c) Per millimetre of base lowering** (`results/covgap/support/verdict.json`: least-squares slope over the planner's 11 shifts, footprint at the shipped base). The plane-closing envelope grows by 3.10 and 3.19 mL per mm for the kiwi (plate, towel; slab 3.30 and 3.28 mL per mm) and by 5.96 and 6.37 mL per mm for the sweet potato (slab 6.70 and 6.76 mL per mm): 0.94, 0.97, 0.89 and 0.94 of the slab, inside the 15 % band of A1.w6 in all four cases. Per millimetre, in % of the weighed truth, plane closing (its underside term grows by about 0.21 of the slab) moves by 1.8 to 2.8 %, the forced carve by 2.1 to 3.6 % (the carve's ratio to the slab is 0.94, 1.01, 0.79 and 1.00: the plate sweet potato is outside the 15 % band, a reported deviation and not a gate) and BL w=0.75 by 1.9 to 3.0 %; the shipped gate equals the forced carve. So a base that is wrong by one millimetre moves a volume by between 1.8 and 3.6 % of its truth on these four scan-food pairs, and the lift the shipped model places under the food is 5.00 to 6.27 mm (`results/covgap/support/support_shift.csv`, column lift_mm).

Table, the slope per millimetre (`results/covgap/support/support_shift.md`):

| scan | food | footprint (cm2) | slab per mm (mL) | estimator | slope (mL per mm) | slope (% of truth per mm) | slope / slab | secant at 0 (mL per mm) | within 15 % |
|---|---|---|---|---|---|---|---|---|---|
| plate | kiwi | 33.04 | 3.30 | plane-closing envelope | +3.10 | +3.43 | 0.94 | +3.09 | yes |
| plate | kiwi | 33.04 | 3.30 | underside term | +0.66 | +0.72 | 0.20 | +0.64 | no |
| plate | kiwi | 33.04 | 3.30 | plane closing | +2.44 | +2.70 | 0.74 | +2.46 | no |
| plate | kiwi | 33.04 | 3.30 | forced carve | +3.10 | +3.42 | 0.94 | +3.04 | yes |
| plate | kiwi | 33.04 | 3.30 | shipped gate | +3.10 | +3.42 | 0.94 | +3.04 | yes |
| plate | kiwi | 33.04 | 3.30 | BL w=0.75 | +2.60 | +2.88 | 0.79 | +2.60 | no |
| plate | sweet potato | 66.96 | 6.70 | plane-closing envelope | +5.96 | +2.36 | 0.89 | +5.96 | yes |
| plate | sweet potato | 66.96 | 6.70 | underside term | +1.33 | +0.53 | 0.20 | +1.29 | no |
| plate | sweet potato | 66.96 | 6.70 | plane closing | +4.63 | +1.84 | 0.69 | +4.66 | no |
| plate | sweet potato | 66.96 | 6.70 | forced carve | +5.32 | +2.11 | 0.79 | +5.17 | no |
| plate | sweet potato | 66.96 | 6.70 | shipped gate | +5.32 | +2.11 | 0.79 | +5.17 | no |
| plate | sweet potato | 66.96 | 6.70 | BL w=0.75 | +4.80 | +1.90 | 0.72 | +4.79 | no |
| towel | kiwi | 32.80 | 3.28 | plane-closing envelope | +3.19 | +3.52 | 0.97 | +3.15 | yes |
| towel | kiwi | 32.80 | 3.28 | underside term | +0.68 | +0.75 | 0.21 | +0.72 | no |
| towel | kiwi | 32.80 | 3.28 | plane closing | +2.51 | +2.77 | 0.76 | +2.43 | no |
| towel | kiwi | 32.80 | 3.28 | forced carve | +3.30 | +3.64 | 1.01 | +3.21 | yes |
| towel | kiwi | 32.80 | 3.28 | shipped gate | +3.30 | +3.64 | 1.01 | +3.21 | yes |
| towel | kiwi | 32.80 | 3.28 | BL w=0.75 | +2.69 | +2.97 | 0.82 | +2.61 | no |
| towel | sweet potato | 67.60 | 6.76 | plane-closing envelope | +6.37 | +2.53 | 0.94 | +6.37 | yes |
| towel | sweet potato | 67.60 | 6.76 | underside term | +1.35 | +0.54 | 0.20 | +1.35 | no |
| towel | sweet potato | 67.60 | 6.76 | plane closing | +5.02 | +1.99 | 0.74 | +5.02 | no |
| towel | sweet potato | 67.60 | 6.76 | forced carve | +6.77 | +2.68 | 1.00 | +6.79 | yes |
| towel | sweet potato | 67.60 | 6.76 | shipped gate | +6.77 | +2.68 | 1.00 | +6.79 | yes |
| towel | sweet potato | 67.60 | 6.76 | BL w=0.75 | +5.42 | +2.15 | 0.80 | +5.43 | no |

**5.5 (b) The lowering d** (`results/covgap/support/verdict.json`). The towel-scan envelope equals the plate-scan envelope at a lowering of 5.89 mm for the kiwi and 5.45 mm for the sweet potato, bracketed by the shifts -6 and -5 mm; the first-order values known before the runs (A1.w5) were 5.74 and 5.14 mm, and the interpolated ones are larger because the measured envelope slope is a little below the slab. At d the towel base lies at -0.89 mm (kiwi) and -0.45 mm (sweet potato) relative to the fused plane (the recorded lift of 5.00 mm minus d): a little below the fused plane, which the pipeline's own rule never produces (A1.w3), by less than the depth noise estimate of the towel scan (4.49 mm, `results/covgap/real/real_arcs.csv`). The runs at d reproduce the plate-scan envelope to 0.00 mL (residual, `results/covgap/support/verdict.json`).

Table, the lowering d (`results/covgap/support/support_shift.md`):

| food | plate envelope at 0 (mL) | towel envelope at 0 (mL) | bracket (shifts, mm) | d by interpolation (mm) | first-order d (mm) | towel base at d, above the fused plane (mm) |
|---|---|---|---|---|---|---|
| kiwi | 114.38 | 95.56 | -6 to -5 | 5.89 | 5.74 | -0.89 |
| sweet potato | 293.31 | 258.59 | -6 to -5 | 5.45 | 5.14 | -0.45 |

**5.6 (d) Errors on the towel scan at d** (`results/covgap/support/verdict.json`, `results/covgap/support/support_shift.csv`; % of the weighed truth). At d the towel plane closing reads +5.0 % (kiwi) and -1.3 % (sweet potato), from -11.3 and -12.2 at the shipped base, and the plate scan's own plane closing reads +5.3 and -1.7 %: equal envelopes give nearly equal plane-closing errors. The forced carve moves by the same slab and reads +20.8 and +13.3 % at d, from -0.5 and -1.3 at the shipped base, against +9.2 and +2.4 % on the plate scan; BL w=0.75 reads +8.8 and +2.1 % (from -8.7 and -9.6); the shipped gate equals the forced carve.

Table, errors at d (`results/covgap/support/support_shift.md`):

| food | d (mm) | run shift (mm) | envelope at d (mL) | target (mL) | residual (mL) | residual (%) | plane closing at 0 | at d | forced carve at 0 | at d | BL w=0.75 at 0 | at d | shipped gate at 0 | at d |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| kiwi | 5.89 | -5.894 | 114.38 | 114.38 | -0.00 | -0.00 | -11.3 | +5.0 | -0.5 | +20.8 | -8.7 | +8.8 | -0.5 | +20.8 |
| sweet potato | 5.45 | -5.452 | 293.31 | 293.31 | -0.00 | -0.00 | -12.2 | -1.3 | -1.3 | +13.3 | -9.6 | +2.1 | -1.3 | +13.3 |

(e) *The disagreement between the estimators* (added after the tables were read, descriptive; `results/covgap/support/verdict.json`): the signed error of the forced carve minus that of plane closing is +10.8 and +10.9 points on the towel scan at the shipped base, +15.8 and +14.7 at d, and +3.8 and +4.1 on the plate scan at its shipped base (kiwi, sweet potato). The shift closes the plane-closing gap between the scans and widens the disagreement between the two estimators.

Table, the disagreement (`results/covgap/support/support_shift.md`):

| scan | food | where | shift (mm) | plane closing err % | forced carve err % | carve minus plane closing (points) |
|---|---|---|---|---|---|---|
| plate | kiwi | shipped base | +0.000 | +5.3 | +9.2 | +3.8 |
| plate | sweet potato | shipped base | +0.000 | -1.7 | +2.4 | +4.1 |
| towel | kiwi | shipped base | +0.000 | -11.3 | -0.5 | +10.8 |
| towel | sweet potato | shipped base | +0.000 | -12.2 | -1.3 | +10.9 |
| towel | kiwi | at d | -5.894 | +5.0 | +20.8 | +15.8 |
| towel | sweet potato | at d | -5.452 | -1.3 | +13.3 | +14.7 |

**5.7 Reading and limits.** (i) The prediction of A1 item 3 holds: a base 5.9 and 5.5 mm lower gives the towel scan the plate scan's plane-closing envelope, the two values differ by less than 3 mm, and plane closing at d reproduces the plate scan's errors; the towel envelope deficit is what a slab under the food of that size would give. (ii) That is consistency, not evidence for a too-high base: the prediction is met by any deficit that scales with the footprint (A1.w5), and the pipeline's envelope does respond like that slab (0.89 to 0.97 of footprint x shift). (iii) The forced carve does not agree with a common support offset: it moves by the same slab (1.01 and 1.00 of it on the towel scan), so at d it reads +20.8 and +13.3 % on the towel scan where it read -0.5 and -1.3 % at the shipped base and +9.2 and +2.4 % on the plate scan; if the towel base were too high by d the carve would have to be biased low by the same slab at the shipped base, and the data contain no measurement of the true contact surface (A1 item 6), so they cannot say which of the two estimators carries the towel scan's error. (iv) The base of 5.00 mm the shipped model places under the food on the towel is its 5 mm floor constant (A1.w2), not a height measured under the food. (v) The towel scan is not a plated scene (A1 item 5): it is reported as a support-surface case, and the plate scan remains the only real plated evidence so far (two foods).

## 6. What this track showed (stage-2 worker, written 2026-12-05 10:16 CST; each item names the files that carry its numbers, and states only what they support)

1. **H1 (coverage) is rejected on the real scans.** With a 150 degree sector removed from the plate scan, plane closing moves by +2.3 points (kiwi) and +2.7 points (sweet potato) against the predicted -10, the forced carve by 1.8 and 3.5 points (mean absolute change) and the noise estimate from 2.30 to 2.18 mm (`results/covgap/real/verdict.json`, section 1).

2. **H3 (support) is not rejected by its prediction; it fits the plane-closing envelope, and the forced carve disagrees.** The towel-scan envelope equals the plate-scan envelope at a base lowered by 5.89 mm (kiwi) and 5.45 mm (sweet potato), inside 1 to 9 mm and 0.44 mm apart (`results/covgap/support/verdict.json`, section 5). At that base the towel plane closing reads +5.0 and -1.3 %, but the forced carve reads +20.8 and +13.3 % (it read -0.5 and -1.3 at the shipped base), and the carve-minus-plane-closing difference is +10.8 and +10.9 points at the shipped base, +15.8 and +14.7 at d and +3.8 and +4.1 on the plate scan: a lowered base closes the plane-closing gap between the scans and widens the disagreement between the estimators. The true contact surface was not measured, so the data cannot say which estimator is wrong on the towel scan (A1 item 6).

3. **Sensitivity to the base height.** A base that is wrong by one millimetre moves plane closing by 1.8 to 2.8 % and the forced carve by 2.1 to 3.6 % of the weighed truth on the four scan-food pairs (`results/covgap/support/verdict.json`); the plane-closing envelope changes by 0.89 to 0.97 of footprint x shift.

4. **What the simulated capture does under a gap** (T0, 24 frames, 46 DEV scenes, rung B, `results/covgap/sim/sim_gap_changes.csv`, `results/covgap/sim/sim_sigma.csv`, `results/covgap/sim/sim_few_frames.csv`, `results/covgap/sim/sim_np.csv`): no paired change of the worse-sensor score has an interval that excludes 0 (the largest, plane closing at 180 degrees, is +3.5 [-0.2, +9.2]); the plane-closing loss appears for sensor v3b (signed median change -5.4 [-12.6, -2.3] points at 180 degrees) and not for ip (-0.5 [-2.4, +2.4]), together with a rising noise estimate for v3b (2.83 mm at gap 0, 4.41 mm at gap 180; ip 3.12 and 3.21), and not in the clean-depth rung NP (APE change -0.3 [-1.2, +1.7] at 150 degrees); in cells with 4 to 7 kept frames the shipped gate falls back to plane closing, which then under-estimates (signed median -22.5 [-38.2, -7.1] at gap 180, 24 rows of 12 scenes).

5. **No guard is needed in simulation and none is registered.** G* = none: BL w=0.75 has a lower worse-sensor score than the forced carve at every nominal gap (7.0 against 16.5 at gap 0, 10.1 against 18.2 at gap 180) and in every reported-gap bin (`results/covgap/sim/sim_gstar.json`); no coverage guard is registered anywhere (A1 item 1). The reported gaps of the T0 scans at gap 0 run from 26 to 241 degrees with median 68.0, 12 of the 92 rows above 150 degrees (`results/covgap/sim/sim_t0_gaps.json`).

6. **What is not separated.** Coverage and noise are confounded in every data set of this track: scan B has both a 147 degree gap and the larger noise estimate, the v3b noise estimate rises with the gap in E-sim, and only the clean-depth rung NP is free of noise (there a gap costs plane closing nothing). The paper-towel scan is not a plated scene: it is a support-surface case, and the plate scan remains the only real plated evidence so far (two foods).

## A. Amendments

### A1 (planner's text, inserted verbatim by the stage-2 worker on 2026-12-05 before any cell of A1 ran)

**A1 (2026-12-05, planner, after the E-real result and before any run of this amendment). H1 is rejected; a third hypothesis, about the support surface.**

1. *Result so far.* E-real rejects H1 for these scans: with a 150 degree sector removed from scan A, plane closing moves by +2.3 / +2.7 points (kiwi / sweet potato), not by about -10 (`results/covgap/real/verdict.json`). No coverage guard is registered anywhere. E-sim is still analysed as declared (0.4, 0.5) as a description of the simulated standard capture; its G* is reported and not used.

2. *A fact the planner had not used when writing section 0.* Scan B is the PAPER-TOWEL scan (`docs/REAL_CHECK.md`: the same two foods on a paper towel, no plate); scan A is the plate scan. `docs/REAL_CHECK.md` reports the support ring under the items 8.5 / 10.2 mm above the fused plane on the plate scan and 4.4 / 5.3 mm on the towel scan (kiwi / sweet potato).

3. *H3 (support).* On the towel scan plane closing loses volume because the base it closes against lies above the true contact surface under the food (a slab of base offset times footprint), not because of coverage or noise. Prediction, fixed now: the base shift d that makes a food's towel-scan plane-closing envelope equal to its plate-scan envelope is between 1 and 9 mm (base lowered) for BOTH foods, and the two values differ by less than 3 mm. If one value lies outside 1 to 9 mm or they differ by 3 mm or more, H3 is rejected.

4. *Measurements* (both real scans, both foods, all frames, the stored masks and the cell conventions of `results/corrfit_real/real_cells.csv`; no pipeline edit: the base is shifted through a run-time override in a wrapper): (a) the sensitivity table: plane closing, its envelope and underside term, and the forced carve, at base shifts of -8 to +2 mm in 1 mm steps (negative = base lowered); (b) the shift d per food that equalises the towel-scan envelope to the plate-scan envelope, by interpolation; (c) the footprint area per food and scan (the slab per millimetre) and the volume change per millimetre in % of the weighed truth; (d) the signed error of plane closing, the forced carve and BL|w0.75 on the towel scan at the shift d of (b).

5. *What it is for.* The sensitivity per millimetre of base height on real scans says how well the support under the food must be known; it is reported whatever the verdict on H3. The towel scan is not a plated scene (the thesis scope is plates): if H3 holds, the towel scan is reported as a support-surface case, and the plate scan as the only real plated evidence so far (two foods).

6. *Limits.* Two scans, two foods, density-derived truth; the true contact surface was not measured, so H3 can be shown consistent with the data, not proven.

### A1.w Worker's reading of A1 (not part of the planner's text; written 2026-12-05 09:38 CST, committed BEFORE any cell of A1 ran)

Sources: results/realcheck/tables_runs.csv, results/corrfit_real/real_cells.csv, docs/REAL_CHECK.md

What was looked at before this text: the code of `foodscan/` (read only, nothing run), the committed tables `results/realcheck/tables_runs.csv`, `results/corrfit_real/real_cells.csv` and `docs/REAL_CHECK.md`, and stage 1's run files; no volume at any shifted base had been computed. The planner can overrule any of it by a dated amendment (nothing of A1 has run).

**A1.w1 The base plane closing closes against on these two scans.** With the arguments of E-real (`run_meal.run(work, masks_dir, nutrition=False, poses='arkit', merge='name', volume=auto|carve)`, every other argument at its default: `dish_surface='flat'` through `resolve_dish_surface`, `support_local` on, `up_hint=ARKIT_UP`) the base of an item is neither the fused table plane itself, nor the item-local support ring, nor a dish of revolution. It is a FLAT plane parallel to the fused table plane and raised above it by `dzs`: `foodscan/run_meal.py`, `dzs = float(np.median(dsf(plane.project_2d(ipts))))` (line 444) and `iplane = Plane(plane.normal, plane.d - dzs)` (line 450) when `dzs > 0.001` m (otherwise the item keeps the fused plane); the item's points are then re-selected above it (`points_above_plane(ipts, iplane, 0.001)`, line 451). The fused plane `plane` is the robust RANSAC support plane of the fused cloud, levelled to the ARKit up axis (`fit_support_plane_info(pts, up_hint=ARKIT_UP)`, line 182). `dsf` is the dish surface of `foodscan/dish_surface.py` (`dish_surface(...)`, called at line 423): one polynomial height field (constant, plane or quadratic, order chosen by the robust scale) fitted to the non-food points 2 to 60 mm above the fused plane in a plan band 4 to 30 mm around the food footprints, clipped below at `DISH_MIN_M` = 5 mm when the median height of those band points is at least 5 mm (`fit_surface`: the base-thickness floor of a dish), evaluated at the item's points and reduced to its median (the 'flat' form; a curved surface is used only for a bowl with a clean rim circle at least 30 mm high, which neither real scan is: mode `flat`, status `ok` in `results/realcheck/tables_runs.csv`). The item-local ring estimate (`ME.item_support`, lines 438 to 442) runs only when `dsf is None`, so it is NOT the base here; `docs/REAL_CHECK.md` (T5) found the same (the shipped arm and the arm without `support_local` agree bit for bit on all four real cells). The same `iplane` is what the quantities of A1 item 4 are measured against: the plane-closing envelope (`item_volume` -> `mesh_prism_volume(sub, iplane)`, line 456; only triangles whose mean height above the base exceeds 1 mm count), the footprint and the underside term (`item_volume_result(vol, ipts, iplane, ...)`, line 467: `item_geometry` and `underside_corrected_ml` take the heights of the item's points above it) and the floor of the carve (`carved(ipts, lid, iplane, ifloor)`, line 469; `carve_item_volume` builds its voxel columns from it). The azimuth-gap and noise gate and the carve views use the fused plane (`carve_plan` and `regate`, lines 277 and 291), so moving the base cannot change which estimator the shipped gate picks (checked in the results: the gate string must not change with the shift).

**A1.w2 Its height on each scan and food, above the fused plane** (`dish_dz_mm` of the shipped arm `base`, all frames, phase 0, `results/realcheck/tables_runs.csv`; the envelopes of that arm are those of `results/corrfit_real/real_cells.csv`, as are the weighed truths 90.5 and 252 mL):

| scan | food | base height above the fused plane (mm) | support ring quoted in A1 item 2 (mm), not used by plane closing | footprint (cm2) | plane-closing envelope (mL) |
|---|---|---|---|---|---|
| plate (20261017_212836) | kiwi | 6.27 | 8.5 | 33.04 | 114.38 |
| plate (20261017_212836) | sweet potato | 5.45 | 10.2 | 66.96 | 293.31 |
| paper towel (20261017_213105) | kiwi | 5.00 | 4.4 | 32.80 | 95.56 |
| paper towel (20261017_213105) | sweet potato | 5.00 | 5.3 | 67.60 | 258.59 |

Reading: (i) the ring numbers of A1 item 2 are a different quantity (the output of the ring estimator of `eval.realcheck_gravity`); the base plane closing uses is the dish lift, 6.27 / 5.45 mm on the plate scan and 5.00 / 5.00 mm on the towel scan. (ii) Both towel values are exactly the 5 mm floor `DISH_MIN_M` of the surface fit: on the towel the base is the model's floor constant, not a height measured under the food. (iii) In the pipeline's own numbers the towel base is LOWER than the plate base (by 1.27 mm for the kiwi, 0.45 mm for the sweet potato), so the smaller towel envelope is not a case of a higher base on the towel than on the plate; what H3 says is that the towel base is above the TRUE contact surface of the towel, and the true surface is not in any file (A1 item 6). The identity runs of this amendment record `dish_dz_mm` again and must reproduce these four values (they are written next to the sensitivity table).

**A1.w3 How the base is shifted at run time, without editing `foodscan/`.** New module `pipeline/eval/covgap_support.py`, context manager `base_shift(shift_mm)`: it replaces the module attribute `foodscan.run_meal.Plane` (the name line 450 calls to build `iplane`) by a function that returns `Plane(normal, d - shift_mm / 1000)` and restores the attribute in a `finally` (the same kind of wrapper as `eval.szp_run.captures`, which wraps `run_meal.item_volume_result`). Line 441 (the ring path) also calls `Plane` but is not reached when `dsf` is not None. Effect: `iplane.height(x)` becomes `plane.height(x) - dzs - shift`, so `shift_mm` is the change of the base height above the fused plane: **negative = base lowered, positive = base raised** (the sign of A1 item 4), and every use of `iplane` listed in A1.w1 (the point re-selection of line 451, the envelope, the footprint, the underside term, the carve floor) moves with it; nothing else is touched (surface fit, labels, mesh, gate, carve views). `shift_mm = 0` passes `d - 0.0`, which is `d` exactly: the identity. The pipeline's own rule `dzs > 0.001` is evaluated before the call and is not shifted, so a shift that takes the base below the fused plane (a lowering beyond 5.00 mm on the towel scan, beyond 6.27 / 5.45 mm on the plate scan) is possible through the wrapper although the pipeline itself never does that; those cells are a what-if, not a configuration the pipeline can produce. Guards in the runner: the wrapper counts its calls and a run is an error unless the count equals the number of items whose recorded `dish_dz_mm` exceeds 1 mm and both foods are present (an item that fell back to the fused plane or to the ring would not be shifted).

**A1.w4 Conventions fixed before the runs.** (1) *Sign.* `shift_mm` as in A1.w3; the planner's d is a positive number of millimetres by which the base is lowered, d = -shift. (2) *Grid.* The planner's -8 to +2 mm in 1 mm steps (11 shifts) plus two extension points, -9 and -10 mm, added now because H3's range for d goes up to 9 mm and the interpolation needs a bracket; the extension points are shown and used for the interpolation but not for the slopes. (3) *Cells.* Both scans, all frames (292 and 207), the stored masks, both modes (volume auto = the shipped gate, volume carve = forced) at every shift: 13 shifts x 2 scans x 2 modes = 52 runs, on this machine's CPU in the venv of stage 1 (`/home/nate/venvs/foodseg-cls`, one BLAS thread, a spawn pool); the plane-closing numbers are those of the item rows (`volume_plane_ml`, `volume_envelope_ml`, underside term = envelope - plane closing), the forced carve those of the carve-mode run (`volume_ml`), BL|w0.75 = `eval.voldial_r2a.log_blend` of the two (`covgap_real.blend`). (4) *Identity gate before anything else.* The shift-0 runs of both scans and both modes must reproduce (a) the 16 numbers of gate (a) against the all-frame rows of `results/corrfit_real/real_cells.csv` (stock, carve, plane, envelope of the four cells) to 1e-6 mL and (b) stage 1's own gap-0 run files (`results/covgap/real/runs/*_g000_p0_*.json`: same code path, same environment) to 1e-9 mL; only then do the other shifts run; `results/covgap/gates/identity_support.json`. (5) *(b), the shift d.* For each food the target is the plate-scan envelope at shift 0 (the shipped base) and the curve is the towel-scan envelope (`volume_envelope_ml`) against the shift; d is found by linear interpolation between the two grid points that bracket the target (-10 to +2 mm); if no two points bracket it, d is reported as outside the grid and H3 is rejected by the rule of the prediction. (6) *(d), the errors at d.* The towel scan is run once more at the interpolated shift of each food (rounded to 0.001 mm; both modes; the food's own item is read from its run), the signed errors of plane closing, the forced carve and BL|w0.75 are those of these runs, and the envelope of the run next to the plate-scan envelope is the check of the interpolation (no further iteration; the residual is reported). Signed error = 100 (V - V_true) / V_true with the truth of `results/corrfit_real/real_cells.csv`. (7) *(c), per millimetre.* Footprint = `footprint_cm2` of the shift-0 runs (the pipeline's own plan-view occupancy of the item); slab per millimetre = footprint x 0.1 mL per cm2 and mm; the sensitivity of an estimator = the least-squares slope of its volume against the shift over the planner's 11 shifts, reported as the change per millimetre of base LOWERING (mL per mm and % of the weighed truth per mm; positive = the volume grows when the base is lowered) and as a multiple of the slab per millimetre, next to the local secant at 0, (V(-1) - V(+1)) / 2, as a check of linearity. (8) *Verdict on the prediction of A1 item 3, mechanical.* H3 is NOT rejected if 1 <= d <= 9 mm for both foods and the two d differ by less than 3 mm; otherwise H3 is rejected; the verdict is one sentence with the numbers, and by A1 item 6 'not rejected' means consistent with the data, not proven. (9) *Descriptive extras, declared now:* the base height on the towel scan at d (the recorded lift plus the shift, relative to the fused plane), the equality of the shipped gate and the forced carve at every shift, and the gate strings.

**A1.w5 What was known before the run (from committed numbers only, so that the prediction is not read as independent of it).** The plate-scan minus towel-scan envelope is 18.82 mL (kiwi) and 34.72 mL (sweet potato) (A1.w2 table, unrounded values of `results/corrfit_real/real_cells.csv` and `results/realcheck/tables_runs.csv`); the slab per millimetre of the towel footprints is 3.28 and 6.76 mL; if the envelope changed by exactly footprint x shift, d would be 5.74 mm (kiwi) and 5.14 mm (sweet potato), inside 1 to 9 mm and 0.60 mm apart, and the towel base would then be at -0.74 and -0.14 mm relative to the fused plane (5.00 mm minus d). The prediction as worded would therefore hold under a pure slab response; its first part (d between 1 and 9 mm) is met by any deficit of 3.3 to 29.5 mL for the kiwi and 6.8 to 60.8 mL for the sweet potato (1 to 9 mm of slab), and its second part only asks that the two slabs differ by less than 3 mm, so the prediction is a weak test: the measurement tests whether the pipeline's envelope really responds to the base like footprint x shift (it also gains triangles and points that cross the 1 mm threshold when the base moves, and the carve and the underside term move with the base), and it reports the sensitivity whatever the verdict (A1 item 5); it cannot tell a too-high towel base from another mechanism that removes a footprint-proportional slab (A1 item 6).

**A1.w6 Addendum (worker, 2026-12-05 09:45 CST; written after `pipeline/eval/covgap_support.py` and its tests were written and before the first A1 cell ran; nothing of A1.w1 to A1.w5 changes).** (1) *Tolerance of the check "the envelope changes by footprint x shift".* The exact relation is a property of the prism: for a fixed set of kept triangles `mesh_prism_volume` is exactly linear in the plane offset, the change per millimetre being the projected area of those triangles (unit test on a synthetic open surface, relative tolerance 1e-9, `pipeline/tests/test_covgap_support.py`). On a fused real mesh the set of kept triangles and the footprint blur it at the item's boundary: the footprint of `item_geometry` is a 2 mm plan occupancy, and triangles near the boundary enter or leave the 1 mm height threshold when the base moves. A band of 2 mm along the boundary is about 12 % of the kiwi footprint (a circle of equal area: perimeter 20 cm of 33 cm2) and 9 % of the sweet potato's (29 cm of 67 cm2). The real-data check is therefore: the least-squares slope of the envelope against the shift (A1.w4 (7)) lies within 15 % of the slab per millimetre (footprint x 0.1 mL), per scan and food, and the same is asked of the forced carve (its voxel columns also grow by footprint x shift); it is reported per cell in `support_shift.md`, a deviation is a result and not the failure of a gate, and the unit test shows that a skirt 1 mm wide stays inside the tolerance and one 20 mm wide does not. (2) *Files.* Code `pipeline/eval/covgap_support.py` (override `base_shift`, runner, gate, tables), tests `pipeline/tests/test_covgap_support.py`; outputs `results/covgap/gates/identity_support.json` and `results/covgap/support/` (`runs/`, `support_shift.csv`, `support_shift.md`, `verdict.json`, `provenance.json`). (3) *Order of the runs.* The gate (4 runs at shift 0), then the grid (the other 48 runs), then the towel scan at the interpolated shift of each food (4 runs: both modes at the two shifts); all on this machine's CPU, at most 6 workers.
