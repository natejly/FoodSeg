# CONFIRM capture: the low-ring (T2) second capture of every accepted plate scene of the sealed nightgen2 CONFIRM set

Status: written 2026-12-03 by track MAIN/confirmcap. GENERATION + AUTOMATIC QA ONLY. The CONFIRM set is SEALED: nothing in this track opens an image of a CONFIRM scene, runs a volume / segmentation / naming method on one, or computes an
accuracy number (section 6 says exactly what was and was not looked at). Plates only (owner's rule): no bowl scene is rendered. Simulated scans only (BlenderProc renders of MetaFood3D meshes, LiDAR profile `iphone_v2`).

Code: `pipeline/eval/confirmcap.py` (job table, claims, QA gates, variants, lists, validation), the one-line fix in `pipeline/synth/lowring_batch.py::compose` (section 2), tests `pipeline/tests/test_confirmcap.py` (18) and the
unchanged `pipeline/tests/test_lowring.py` (18, all pass), cluster scripts `scripts/bouchet/confirmcap_{deploy.sh,render.sbatch,cpu.sbatch,chain.sh}`, validation table `results/confirmcap/validation_rows.tsv`, results `results/confirmcap/`.
Nothing in `pipeline/foodscan/` is edited or added (fingerprint untouched). The existing lowring arms (T0-T6x) behave exactly as before (the only change to shared code is section 2).

## 1. What is rendered

For every ACCEPTED PLATE scene of the CONFIRM set (`manifest.jsonl` rows of `$S/nightgen2` with `status == accepted`, `set == confirm`, `container.kind == plate`; the chain's own `dish == plate` / `counts_toward_target` fields and its list
`$S/nightgen2/lists/confirm_plate_accepted.txt` are the same condition and are cross-checked in the summary JSON) a SECOND capture, arm T2 of `docs/LOW_RING.md` section 0.3: the stock 24 frames (unchanged, in order) + 8 frames at 20 deg elevation appended
(32 frames), rendered from the SETTLED stock spec of the scene (`$S/nightgen2/gen/specs/<sid>/spec.json`; the physics is not re-run), 128 spp, 1920 x 1440, `iphone_v2` noise profile, the stock `finalize` seed. Output: `$S/confirmcap/T2/{specs,scans,raw}/<sid>`
(same file layout as the stock scan `$S/nightgen2/gen/scans/<sid>`, so the same runner reads both; `raw/` holds the render-resolution frames until the sensor variants are made, then it is deleted).

## 2. What had to be adapted (smallest change)

`synth.batch --lowring T2 --from-settled ROOT` replays the sampler of the stock scene id (`rng [seed, scene index, attempt]`) to draw the camera with the real generator code, checks that everything else the sampler produced equals the settled spec, composes the settled spec with the new camera path
and renders. Needed for a nightgen2 scene, all verified by reading the code and by the validation below:
* **Spec location**: ROOT = `$S/nightgen2/gen` (`specs/<sid>/spec.json`, `scans/<sid>/gt.json`; the sampler attempt is read from `gt.json provenance.mesh_only.attempt`).
* **Assets / plan / caches**: the arguments of the stock generation of the scene, `ng2_worker.sbatch gen_one`: `--assets $S/nightgen2/plan/assets_confirm.jsonl --mesh-plan $S/nightgen2/plan/plan.json --collision-cache $S/poolwide/collision_v2 --asset-rejects $S/poolwide/v2/asset_rejects_v2.json`, layout crowded (`--mesh-layout crowded --mesh-gap-mm 0.1 0.4`)
  or sparse (`--mesh-margin-mm 7 --mesh-items 2 4`) from the manifest row, `--recipe v2` for recipe-v2 scenes, `--seed` = manifest `seed_arg` (= queue seed + 1000 x attempt = what `gt.json` records), `--start` the scene number; pool v2 (collision caches are not used by a replay).
  `eval.confirmcap.render_args` builds this command from one job-table row; a unit test compares its option set with the text of `ng2_worker.sbatch` (any drift in the stock command fails the test), and `check_row_vs_stock` compares seed / scene index / plate / recipe of the row with the stock `gt.json` before a render is started.
* **Recipe v1 / v2**: both replay. The recipe-v2 orbit (`traj`) is the stock orbit of those scenes, so the first 24 poses of the replay must equal the stock poses. `lowring_batch.compose` used to skip ALL shared-frame checks whenever the replay carried a recipe (it was written for T4 / T5, whose recipe-v2 orbit differs from a v1 stock scene by design).
  Change (one condition): the skip now applies only when the replay's recipe differs from the settled scene's own recipe; for a v2 scene replayed with `--recipe v2` the T0 (bit for bit) / add (first n_stock poses) checks run and `recipe_equals_settled` is recorded. T4 / T5 on v1 scenes behave exactly as before (test).
* **Sensor preset**: `iphone_v2` (`--noise-profile iphone_v2`), recipe v2 additionally applies its finalize-time flags from the spec's own recipe record (`conf`, `meta`, `rot`, `traj` drift scaling per unit time: the timestamps of the 8 extra frames continue at the stock spacing, so the per-unit-time drift model is the stock one).
* **Output layout**: `--root $S/confirmcap/T2`, `--keep-raw` (the sensor variants need the raw frames), `--no-amodal --max-attempts 1` as in the lowring study.

## 3. Gates (fixed before any CONFIRM scene was rendered; calibrated on the 21 DEV plate T2 scans of the lowring study)

Per scene, both captures (`eval.confirmcap qa`, per-scene JSON `$S/confirmcap/qa/<sid>.json`; a scene fails with the listed reasons, nothing is dropped silently):

| check | rule |
|---|---|
| `files_stock`, `files_t2` | 24 / 32 frames; every per-frame file present with the right size (depth / smooth depth / clean depth 256 x 192 float32, confidence uint8), the RGB JPEG and the instance-mask PNG decode (PIL `load`, nothing displayed) with the declared size, no non-finite depth, confidence in 0..2, `gt.json` / `meta.json` / `frames.jsonl` parse |
| `pose_identity` | spec camera poses and timestamps of the 24 shared frames equal the stock spec bit for bit; exported (drifting) poses and every other frames.jsonl field of the shared frames equal; `spec["lowring"]` is the T2 add record (n_stock 24, 32 frames, 0 dropped); low frames: elevation 10-30 deg about the dish centre (generator record 16-24 deg, pose vs record within 8 deg; DEV plates 12.8-27.4), nearest dish rim >= 0.19 m from the camera (design 0.20; DEV >= 0.199), distance <= 0.52 m, camera height >= 0.04 m |
| `sensor_identity` | `gt.json` scene_id, preset, distractors, phone_camera, container, table plane, world_to_arkit, total volume, **`lidar_params` (sensor parameters incl. persistent bias amplitude / mix / field seed)** and `pose_noise` equal the stock capture's; items equal except `frames_visible` / `visible_surface_frac` / `contact_surface_frac` (depend on the frame set); provenance seed, scene index, resolution, spp, preset args, noise profile, recipe record, mesh-only record, `settle_*` equal |
| `provenance` | the T2 scan says: physics `reused_settled`, arm T2, `stock_frames_equal`, 32 frames, `iphone_v2`, same recipe record as stock, container kind plate |
| `gt_pose_t2`, `gt_pose_stock` | GT-pose gate of `docs/LOW_RING.md` 0.6.3 (`eval.lowring_run.check_scan`): spec-based GT poses equal the harness reconstruction (`sam3d_synth_drift.gt_poses`) to < 1e-6 m / 1e-6 deg for every frame |
| `shared_frames` | sanity gate on the 24 shared frames' GT channels (not the noisy ones): clean depth off by > 1 mm on at most 0.05 % of the pixels of any frame, at most 50 instance-label pixels different (GPU float noise moves a few edge pixels: DEV <= 4); the noisy-depth / confidence / RGB differences are recorded, not gated |
| `error_rows_t2`, `error_rows_stock` | zero error rows: no `failed/<sid>.log` and no dead marker in the render root; for the stock capture the manifest row says generation rc 0 and the generator's own QA gate `pass` with nothing failed |
| `qa_gate_t2` | `synth.qa_gate` (no sheets) on the T2 scan: status not `fail` (warnings are recorded) |

A scene is in `confirm_plates_both.txt` iff every check of both captures passes (`ok`). Scenes without a T2 scan are `pending` (not yet rendered) or `failed` (dead marker with the reason from the batch's own failure log), both listed in `confirmcap_summary.json`.

## 4. Validation of the adapted path on NON-sealed scenes (before any CONFIRM scene was rendered)

Scenes (`results/confirmcap/validation_rows.tsv`; images of these may be inspected, the contact sheets are in `$S/confirmcap/val/sheets/`): DEV plate **s902000** (segbench, recipe v1), the pool-v2 smoke plate **s930000** (docs/POOL_WIDENING.md section 7; recipe v1, pool v2, crowded), and the nightgen-v1 chain plate
**s960000** (recipe **v2**, crowded; the only non-sealed recipe-v2 plate scenes on the cluster are those of the old nightgen chain: nightgen2 has no val / train scene yet). Raw record: `results/confirmcap/validation.json`.
* **(a) DEV, existing T2.** The camera spec composed by the new path for s902000 (CPU replay) equals the existing low-ring T2 spec of the lowring study bit for bit (32 c2w, timestamps, the `lowring` frame record, items). After a GPU render of the same scene through the new worker (`ccap_render`):
  frames.jsonl records equal (exported poses included), noisy depth differs from the existing T2 scan by at most 6.3e-5 m (float noise), confidence 0 pixels, clean depth at most 4.8e-4 m (one edge pixel), instance masks 1 pixel, RGB at most 8 grey levels (JPEG), `lidar_params` and items equal.
  Over the 40 DEV T2 scans of the lowring study (21 plates) the identity checks of section 3 (`pose_identity`, `sensor_identity`, `provenance`) pass on all 21 plates (the 19 bowls fail only the plate check); the DEV plate extremes behind the thresholds: low elevation 12.8-27.4 deg, nearest rim >= 0.199 m, distance <= 0.44 m, camera height >= 0.088 m, pose vs record <= 4.5 deg.
* **(b) T0 re-render reproduces the stock scan** (the "arm T0" check of `docs/LOW_RING.md` 0.6.2: same replay, no ring): clean depth max 9.3e-5 / 1.0e-5 / 7.6e-6 m (median 0), instance masks identical (0 pixels), exported poses identical (0.0), item volumes identical, the replayed camera equals the stock camera bit for bit
  (the v2 scene too: `recipe_equals_settled`), and the NOISY channels are reproduced as well (noisy depth: 3e-6 / 0 / 0 of the pixels differ; confidence 0; RGB mean absolute difference 0.006-0.03 grey levels, luminance ratio 1.000000). So the replay path re-creates the stock capture exactly: s902000, s930000 (v1) and s960000 (v2).
* **(c) T2 on the same scenes passes every gate of section 3** (QA `ok` for all three): 32 frames readable, shared-frame identity (spec poses bit for bit, exported poses 0.0), low frames 12.8-21.2 / 14.6-18.2 / 19.2-23.0 deg, nearest rim >= 0.202 m, **GT-pose gate max 2.3e-16 m / 8.8e-15 deg on the stock and the T2 scan of all three, the recipe-v2 scene included**, `lidar_params` (so the sensor parameters and the persistent-bias field seed) equal, GT channels of the shared frames equal (clean depth 0 pixels > 1 mm, masks 0-1 pixel).
* **(d) CPU replay of the 88 plate CONFIRM scenes accepted at that time** (`synth.batch --settle-only`: the sampler replay and every equality check of `lowring_batch`, nothing rendered, no image): 88 ok, 0 fail (v1 and v2, crowded and sparse).
* **(e) Sensor variants** (`lidar_v3b` nominal and high, `eval.lidarsim_refinalize`, seed 0): made for the T2 scans of s902000 / s930000 / s960000 and for the stock scans of s930000 / s960000 (stock raw frames of s902000 were not kept); `lidar_params` of the stock and T2 variant equal (same persistent-bias field and amplitude: 1.5 mm nominal, 4.8 mm high);
  the 32-frame variants have 32 frames. The shared 24 frames of a stock / T2 variant pair differ only by per-frame noise draws: for the nominal variant 10-17 % of the depth pixels differ by more than 0.1 mm, 0.4-0.5 % by more than 1 mm, median difference 3-13 micrometres, confidence differs on 0.06-0.09 % of the pixels.

## 5. What could bias a later comparison of the two captures (measured on the validation scenes; recorded per CONFIRM scene in the QA JSON `checks.shared_frames`)

1. **Independent noise draws on the shared 24 frames.** The generator's finalize noise stream (`synth/finalize.py`: phone chain + LiDAR simulator share one `rng`; docs/LOW_RING.md amendment (ii)) depends on the frame set, so the per-frame noise / dropout draws of the shared frames differ between the stock and the T2 scan
   (iphone_v2 noisy depth, share of pixels that differ by more than 0.1 mm on the three validation scenes s930000 / s960000 / s902000: 0.007 % / 46 % / 80 %, depending on where the streams diverge; confidence 0.007 % / 0.8 % / 5.2 %). Identical: scene, GT poses, exported (drifting) poses, sensor parameters, the persistent sensor / world bias fields, the phone-camera model, the clean depth and masks.
   The paired comparison is therefore noisier than a shared-noise design (not biased); the CIs of the later scoring include it.
2. **Exposure key.** The finalizer meters the exposure over every 4th frame of the whole scan, so the RGB of the 24 shared frames is developed with a slightly different exposure in the T2 scan: **mean luminance ratio T2 / stock 1.011 / 1.050 / 1.061 on the three validation scenes (single frames 0.97 to 1.12)**,
   RGB mean absolute difference 3.4-7.8 grey levels. A segmentation / naming model sees a slightly brighter picture of the same frames in the T2 capture; a systematic effect of a few percent, recorded per scene (`luminance_ratio_t2_over_stock_mean / min / max`) so that it can be examined as a covariate.
3. **More frames, more simulated drift.** The simulator's pose random walk is per time step; 32 frames walk further than 24 (DEV: median drift 14 mm / 3.3 deg at 24 frames, 17 mm / 3.8 deg at 32; validation scans 4.4-12.3 mm / 1.6-3.3 deg stock vs 6.1-17.5 mm / 1.9-4.5 deg T2). At rung B this works against T2 (docs/LOW_RING.md 1.4); rungs P / NP are not affected.
4. **Low frames are deliberately noisier** (grazing incidence, `iphone_v2`: 1.9x smooth error at 70 deg incidence, about 28 % of the pixels without LiDAR return: confidence-2 share about 0.68 vs 0.97 for stock frames), and the low frames sit further from the plate (camera 0.30-0.39 m, rim clearance >= 0.20 m).
5. **Nominal vs high sensor variants share the render and the frame draws**; only the persistent-bias amplitude (1.5 vs 4.8 mm) and the preset change. The variants of the shared frames carry their own draws as described in section 4(e).
6. Scenes that fail QA are excluded from the list, whatever the reason (listed with reasons in `confirmcap_summary.json`): the list is a QA filter, not a selection on any outcome.

## 6. Results (counts; FINAL, production chain finished 2026-12-04)

Files (copied from `$S/confirmcap/lists/`): `results/confirmcap/confirm_plates_both.txt` (the primary list), `confirmcap_summary.json` / `.md` (counts, per-scene metadata, failures with reasons, failure breakdown), `confirm_plates_e2only.txt` / `.json` (section 6.3), `identity_diag.json`, `identity_ulp_candidate.txt` / `.json` (section 6.4, a CANDIDATE only).
Timeline (CST = workstation clock; the cluster writes EST = CST + 1 h): render array started about 21:58 CST on 2026-12-03; the capture controller wrote `ctl/DONE` (`COMPLETE`) at **2026-12-04 04:36:55 CST (05:36:55 EST)**; the lists were re-written with the final code (commit ff52c85b: failure breakdown + E2-only list; the primary list is byte-identical to the controller's) at 04:38:14 CST. Not frozen, not hashed (the sealing step does that).

### 6.1 Counts

| | scenes |
|---|---|
| accepted plate CONFIRM scenes (nightgen2 manifest, plates only) | **310** (target 300; generation ended at 310) |
| with a T2 capture rendered | 308 (all 308 renders succeeded at the first attempt, none failed, none retried) |
| dead before rendering (stock capture does not match its manifest row, 6.5) | 2 |
| stock capture passes QA | 308 |
| T2 capture passes QA | 248 |
| **both captures pass every gate = `confirm_plates_both.txt`** | **248** |
| failed (62 = 20.0 %), by class | E2_near_plane only 18; E2 + another reason 5; identity round-off only 37; dead 2 |
| not rendered in time | **0** (the chain finished 2 h 8 min before the render stop of 06:45 CST) |

Primary list by recipe: **v1 142, v2 106** (of 155 v1 and 155 v2 accepted scenes). Family status (scenes in the list): fresh_only 91, mixed 154, seen_only 3; items 1050, of which 820 (78.1 %) in fresh held-out families and 230 in seen families; 27 families, 21 fresh, largest family share 7.8 % of the items.
Sensor-variant coverage of the 248 scenes: `lidar_v3b` nominal AND high exist for both captures (stock 248 / 248, T2 248 / 248; `lidar_params` of stock and T2 equal in all 248, 0 differ).

### 6.2 Failure rate (every number from the QA records and the manifest metadata of the accepted attempt)

Overall 62 of 310 (20.0 %). By recipe: v1 13 of 155 (8.4 %; 12 of them E2-only), v2 49 of 155 (31.6 %; 6 E2-only, 37 identity round-off only, 4 E2 plus identity round-off, 2 dead, 6.4). By layout: sparse 16 of 76 (21.1 %), crowded 46 of 234 (19.7 %). By stratum: mixed 17 / 77, sparse 16 / 76, lookalike 14 / 78, duplicates 15 / 79 (17.9-22.1 %). By item count (2 to 7 items): 14.7-31.6 %, no trend (table in `confirmcap_summary.md`).
**What the low camera came close to (food item, distractor, table object, plate) is NOT recorded** in the QA output (E2 stores `depth_clean_min_m`, `depth_noisy_min_m`, `cam_to_gt_min_m`), the manifest or the plan queue, and neither is any object height; the scenes were not opened to find out, so the E2 failures cannot be split by object type.
**The primary list is conditional on a clear low-ring path** (and on a numerically identical shared-frame record, 6.4): a scene is in it only if its T2 capture passes every `synth.qa_gate` check including E2_near_plane (no frame whose nearest visible geometry is closer than 0.06 m to the camera) and its stock capture passes; scenes with something close to the low camera path are under-represented. The rule concerns camera geometry only, was fixed before any CONFIRM scene was rendered and uses no outcome. Gates were not changed after the first CONFIRM render, no frame was dropped, no capture altered or re-rendered.

### 6.3 The E2-only sensitivity list (planner decision of 2026-12-03 23:45 CST)

`confirm_plates_e2only.txt` (one line per scene, `scene<TAB>frame,frame`, the audit kit's format: 0-based positions of the offending LOW frames in the 32-frame T2 scan, 24-31, ascending; parsed by `eval.frozen_seal.read_e2only` in the unit test) lists the **18** scenes whose stock capture passes and whose T2 capture fails ONLY E2_near_plane (12 v1, 6 v2; 11 crowded, 7 sparse). Each has exactly one offending low frame with a minimum noise-free depth of 0.0405-0.0599 m (threshold 0.06 m); the gate's own scene minimum matches the per-frame minima in all 18, no scene has an offending shared stock frame. `confirm_plates_e2only.json` holds the frames, depths (numbers only) and per-scene metadata. These scenes stay sealed like the rest; the later sensitivity analysis removes the listed frames. The class 'E2 plus another reason' (5 scenes: 1 v1 with F3_depth_vs_clean, 4 v2 with identity round-off) is not in this list.

### 6.4 Identity round-off failures: a finding that needs a decision (NOT applied)

37 scenes (23 + 14, all recipe v2) fail ONLY `sensor_identity` / `pose_identity`, and 4 more fail E2 as well (they are in the 5 of 6.1). The checks demand tolerance 0: the `pose_noise` block of `gt.json` must equal the stock capture's, and the exported poses of the 24 shared frames must be bit-identical. In these 41 scenes (26 % of the v2 scenes) the T2 replay differs from the stock capture **at float64 round-off only**: the `pose_noise` block differs in the last bit (max relative difference 4.7e-16, max absolute 1.1e-16), the exported shared-frame pose records differ by at most 2.2e-16 (25 of the 41), no other `gt.json` key, no non-numeric field differs, and every other non-gate check of the 41 passes (`results/confirmcap/identity_diag.json`, produced by `pipeline/tools/confirmcap_identity_diag.py` as a CPU job from gt.json config blocks and frames.jsonl pose records only). No validation scene showed it (the one recipe-v2 validation scene happened to be bit-identical); the probable cause (not investigated) is an arithmetic path of the recipe-v2 pose-noise parameters that rounds one ulp differently in the T2 replay in about a quarter of the v2 scenes. It costs the primary list 37 v2 scenes and moves the v2 share from 50 % of the accepted scenes to 42.7 % of the list.
**(Superseded by 6.7: the planner amended the tolerance on 2026-12-04 04:44 CST; the sealed list is the tolerant one.)** At the time of writing the primary list was unchanged (strict gates, tolerance 0). If the planner amends the identity tolerance to round-off BEFORE unblinding, `identity_ulp_candidate.txt` is the resulting list: **285 scenes (v1 142, v2 143)** = the 248 + the 37; the E2-only list would then grow to 22 (the 4 scenes that fail E2 plus round-off; their offending frames are not yet computed: re-run the `e2only` stage with the tolerant class). Tool: `pipeline/tools/confirmcap_identity_candidate.py` (tolerance 1e-12 absolute / relative; pure function of the summary and `identity_diag.json`). Nothing was re-rendered.

### 6.7 Identity tolerance applied for the seal (MAIN/seal, 2026-12-04; amendment B19 of docs/CONFIRM_PREREG.md)

The planner decided at 04:44 CST on 2026-12-04 (no outcome data) to replace the exact-equality comparison of the identity checks by a float64 round-off tolerance (relative 1e-12, absolute 1e-12 in the quantity's own unit). `eval.confirmcap qa --identity-tol-rel 1e-12 --identity-tol-abs 1e-12` re-ran the QA of all 310 accepted scenes into `$S/confirmcap/qa_tol` (the production records `$S/confirmcap/qa` are untouched; same decode checks as in production, numbers only, no image shown); `lists` and `e2only` (same functions, `--identity-tol-*` refuse records of another tolerance) wrote `$S/confirmcap/lists_tol`, copied to `results/confirmcap/primary/`. Result: **285 scenes with both captures passing (v1 142, v2 143)** = the 248 bit-identical scenes + the 37 round-off-only scenes, byte-identical to `identity_ulp_candidate.txt` (derived independently from `identity_diag.json`); the QA comparison (`qa_compare.json`) shows that only the identity verdicts changed (no other check of any scene); the E2-only list under the same tolerance has **22 scenes** (v1 12, v2 10; the 18 + s991013, s991053, s991438, s991491; each with one offending low frame, 24-31; per-frame minima of the noise-free depth read as numbers for the 4 new scenes); failure classes of the 310: pass 285, E2 only 22, E2 + F3 1, dead 2. Sensor variants (nominal and high, both captures, equal `lidar_params`) exist for all 285 scenes. The `volume_source` of the manifest items is now copied into the summary's item metadata (it was missing: sensitivity row S8). `meta_join_check.json`: for all 285 scenes and both captures the gt.json item ids and asset ids agree with the summary's items and meshes (the scorer asserts this). The strict 248-scene list (this document's 6.1) is the pre-registered sensitivity row S11, the same rows of the single run. Commands: section 7 (`IDTOL=1e-12:1e-12 QADIR=... LISTDIR=... SKIP_GATE=1`, stages `qa`, `qacompare`, `lists`, `e2only`, `joincheck` of `scripts/bouchet/confirmcap_cpu.sbatch`).

### 6.5 Dead scenes and render facts

* **s991207** (v2): the manifest holds two accepted rows, attempt 1 (seed 1992) and attempt 0 (seed 992, written later); the scan on disk carries seed 992, the highest-attempt row says 1992: the pre-render check refused it (`seed mismatch`), deterministic, left dead and listed.
* **s991405** (v2): accepted row (attempt 1, seed 1992) but `gen/scans/s991405` and `gen/raw/s991405` do not exist and `gen/specs/s991405` has no `spec.json`: left dead and listed. Both are nightgen2 data inconsistencies, nightgen2 was not touched (reported in COORDINATION.md).
* Renders: 308 of 308 first-attempt successes, 58.5 GPU-h in all (median 712 s, min 403 s, max 1532 s per scene). GPU per worker task (a task renders about 10 scenes): H100 24 tasks / 228 scenes, RTX PRO 6000 Blackwell 6 tasks / 80 scenes (6.6). Peak 24 render tasks alive (the first array of 12 + a wave of 12 + a wave of 6 submitted by the controller once generation had stopped at 01:27 CST).

### 6.6 What could bias the comparison beyond section 5

1. **Selection by clearance and round-off (6.2, 6.4):** the primary list drops 20 % of the accepted scenes by camera-geometry and replay-round-off gates, not by outcome; the dropped scenes are not random (E2: something close to the low path, 12 v1 / 6 v2; round-off: recipe v2 only), so the v2 share falls to 42.7 % and the population has a clear low-ring path.
2. **Render GPU differs between captures in part of the scenes:** the T2 captures were rendered on H100 (228 scenes, 74 %) and RTX PRO 6000 Blackwell (80); the stock captures were generated on whatever GPU the generation task had (both types; the stock render's GPU is in the nightgen2 task logs, not in the manifest). The shared-frame gate (clean depth, masks) passes in all 248 scenes; whether the RGB differences of the shared frames depend on the GPU pair was NOT examined.
3. **Section 5 items 1-4 hold with the final numbers over the 248 scenes** (`confirmcap_summary.md`): scene-mean luminance ratio T2 / stock median 1.038 (min 0.957, max 1.182, wider than the three validation scenes: examine it as a covariate), shared-frame RGB mean absolute difference median 5.1 grey levels (max 22.7), noisy-depth pixels that differ by more than 0.1 mm median 11.5 % (max 92.7 %; independent noise draws), confidence pixels that differ median 0.5 %, simulated pose drift (median per scan) 14.5 mm / 2.4 deg for T2 vs 12.3 mm / 2.1 deg for stock.

## 7. Exact commands

All cluster commands use the one ssh form of CLAUDE.md (`ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet '<cmds>'`), `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`; no python on the login node (every python step is a Slurm job).
```
# deploy a COMMITTED state (from the repo root of the worktree; prints the code dir $S/confirmcap/code_<sha8>)
bash scripts/bouchet/confirmcap_deploy.sh HEAD
# render T2 for every plate CONFIRM scene accepted so far that has no scan, make the variants, QA both captures, rebuild the lists (idempotent, re-run whenever more scenes are accepted;
# ONE chain, wait for its last job `ccap_lists`).  Normal priority, throttle 6 while generation runs.
ssh ... 'bash $S/confirmcap/code_<sha8>/scripts/bouchet/confirmcap_chain.sh'          # NORENDER=1: only variants / QA / lists of what exists;  NWORK / THROTTLE / NSHARD override 12 / 6 / 8
# once ng2_gen has ended the throttle may be raised:  scontrol update JobId=<render array id> ArrayTaskThrottle=12
# a scene whose render failed twice is dead (state/dead/T2_<sid>.json holds the reason from the batch's failure log); after the cause is fixed, clear its markers (bash only) and run the chain again:
ssh ... 'rm -rf $S/confirmcap/state/dead/T2_<sid>.json $S/confirmcap/state/fails/T2_<sid> $S/confirmcap/state/claims/T2_<sid>'          # (`eval.confirmcap retry-dead --out $S/confirmcap` does it for all dead scenes: needs python, i.e. a CPU job)
# stages one by one (env CODE, STAGE, OUT=$S/confirmcap; sbatch --export=ALL scripts/bouchet/confirmcap_cpu.sbatch): STAGE=dry (CPU replay check, sharded: SHARDS=N, --array=0-N-1) | variants | qa | lists
# the list and the summary are written on the cluster ($S/confirmcap/lists/{confirm_plates_both.txt,confirmcap_summary.json,confirmcap_summary.md}); copy the three small files into the repo and commit them with explicit paths
# (the sealing step freezes the list later; this does not):
for f in confirm_plates_both.txt confirmcap_summary.json confirmcap_summary.md confirm_plates_e2only.txt confirm_plates_e2only.json; do ssh ... "cat $S/confirmcap/lists/$f" > results/confirmcap/$f; done
# unattended production (what was actually run, 2026-12-03 / 04): ONE controller job (CPU, no GPU) instead of the chain script's own dependent CPU jobs: scripts/bouchet/confirmcap_ctl.sh, copied to $S/confirmcap/ctl/, submitted with
#   export INTERVAL=180; sbatch --export=ALL $S/confirmcap/ctl/confirmcap_ctl.sh          (DRY=1: log one cycle, change nothing)
# it raises the render throttle and submits more render arrays once generation has stopped, runs ONE variants -> QA -> lists chain at a time (NORENDER=1 chain), retries a dead scene once if the reason is infrastructure,
# stops the renders at 06:45 CST, writes $S/confirmcap/ctl/DONE (COMPLETE ...) and $S/confirmcap/ctl/{ctl.log,state.txt}.
# final step with the final code (E2-only list + failure breakdown in the summary; commit ff52c85b):
export CODE=$S/confirmcap/code_ff52c85b OUT=$S/confirmcap SRC=manifest ARM=T2; STAGE=lists sbatch --export=ALL --job-name=ccap_lists_final $CODE/scripts/bouchet/confirmcap_cpu.sbatch; STAGE=e2only sbatch --export=ALL --dependency=afterany:<that job> --job-name=ccap_e2only $CODE/scripts/bouchet/confirmcap_cpu.sbatch
# candidate list for an identity-tolerance decision (6.4; numbers only; needs results/confirmcap/identity_diag.json from the diagnostic job of 2026-12-04 05:4x EST):
cd pipeline && PYTHONPATH=..:. python -m tools.confirmcap_identity_candidate --summary ../results/confirmcap/confirmcap_summary.json --diag ../results/confirmcap/identity_diag.json --e2only ../results/confirmcap/confirm_plates_e2only.txt --out ../results/confirmcap
```
Which scenes are identified (the rule): `python -m eval.confirmcap rows --manifest $S/nightgen2/manifest.jsonl` prints one job-table row per accepted plate CONFIRM scene (sorted by scene id; the chain's own `$S/nightgen2/lists/confirm_plate_accepted.txt` is cross-checked in the summary: `cross_check_ng2_list`).
The list script is a pure function of the manifest and the per-scene QA JSONs (`inputs_digest` in the summary): no clock, no randomness; the same inputs give byte-identical files (unit test).
Unit tests (no cluster data needed): `cd pipeline && PYTHONPATH=<repo>:. python -m pytest tests/test_confirmcap.py tests/test_confirmcap_identity_candidate.py tests/test_lowring.py` (21 + 2 + 18 pass).

## 8. The metadata join for the pre-registration's sensitivity rows (docs/CONFIRM_PREREG.md section 5)

`confirmcap_summary.json` carries, for every accepted plate CONFIRM scene (key `scenes`, with `in_both_list` true / false) and every item: `recipe` (v1 / v2), `family`, `family_fresh`, `mesh_in_old_pool`, `mass_suspect` (+ `pool_status`, `category`, the mesh id), and the counts in `by_recipe`, `by_family_status`
(scene classes `fresh_only` / `mixed` / `seen_only`; item counts of fresh-family vs seen-family items; per-family table) and `sensitivity_counts`. Metadata only: no image, no method output. All values are copied from the nightgen2 manifest row of the accepted attempt (`$S/nightgen2/manifest.jsonl`, written by `eval.poolwide_ng2_manifest`); the join to the pool index is checked, not re-derived:

| field in the JSON | manifest field (row of the accepted attempt) | where it comes from / how it joins |
|---|---|---|
| `recipe` | `recipe_requested` (= `recipe`, the generator's applied recipe; 99 of 99 checked equal) | queue line recipe of the scene |
| item `mesh` | `items[].mesh` | **join key to `pool_v2_index.jsonl`: `items[].mesh` == pool index `id`** (e.g. `metafood3d_Fried mushrooms_new_fried_mushroom_5`); `category` must equal the index `category` (checked) |
| item `mass_suspect` | `items[].mass_suspect` | the pool index field `mass_suspect` of the row with `id == mesh` (47 meshes flagged; checked equal in `join_check`) |
| item `family` | `items[].family` | `eval.poolwide_split.unit_of(category)` = the key of `plan/families.json` (categories of near-identical foods merged; checked) |
| item `family_fresh` | `items[].family_fresh` | `plan/families.json[family].fresh`: no category of the family had a usable mesh in the old 51-mesh pool (`SPLIT.json`), any split (checked) |
| item `mesh_in_old_pool` | `items[].mesh_in_old_pool` | that mesh id itself was in the old 51-mesh pool (`eval.poolwide_ng2_manifest`) |
| scene `family_status` | derived: `fresh_only` (all items `family_fresh`), `seen_only` (none), `mixed` | from the items |
| scene `any_mass_suspect`, `any_mesh_in_old_pool`, `n_fresh_items`, `fresh_item_share` | `any_mass_suspect`, `n_fresh_items`, `fresh_item_share` (manifest) / derived | |

`join_check` in the summary reports the result of the pool-index / family-table check (`ok`, and the lists of mismatching items; all empty when the metadata is consistent).

## 9. What was and was NOT looked at on the sealed CONFIRM set

* Generated and checked automatically only: T2 renders of accepted plate CONFIRM scenes; the CPU replay check (`--settle-only`) of 88 of them; QA records (file integrity incl. JPEG / PNG decode, counts, pose gates, spec-based GT-pose gate, shared-frame identity, sensor-parameter identity, `synth.qa_gate` without sheets); the sensor variants; lists and counts.
* Also read from the sealed set after the production run, numbers only: the per-frame minimum of the noise-free depth (`gt/depth_clean`) of the 18 E2-only T2 scans (planner decision of 2026-12-03 23:45 CST), and the `gt.json` config blocks / `frames.jsonl` pose records of the stock and T2 captures of the 41 identity-failure scenes (`identity_diag.json`); the failure reasons, counts and rates by recipe / layout / stratum / item count.
* NOT done: no image, thumbnail or contact sheet of any CONFIRM scene was opened or produced (the module has no code path that writes a picture; a unit test checks this; `eval.lowring_qa --sheet` and `synth.qa_gate --sheet` were used on the NON-sealed validation scenes only); no segmentation, volume, naming, correction or other method was run on a CONFIRM scan; no error and no accuracy number was computed;
  the luminance / noise numbers of section 5 are measured on non-sealed scenes (the per-CONFIRM-scene values are recorded in the QA JSONs but were not read as results, only the failure reasons and counts were).
* Read from the sealed set (metadata only): the nightgen2 manifest rows (scene, recipe, seed, layout, items' family / fresh / mass_suspect flags, QA status), the stock `gt.json` / `frames.jsonl` / `meta.json` / `spec.json` of the stock scans (numeric comparison with the T2 records), no RGB beyond the decode check and the luminance ratio inside `shared_frame_stats`.
