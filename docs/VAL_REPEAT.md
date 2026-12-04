# VAL repeat captures: two more low-ring (T2) captures of each of the 95 validation plate scenes

Status (2026-12-04, 17:15 CST = 18:15 EST, the production run is finished): section 1 (the definition of a repeat scan) was written and committed BEFORE any repeat was rendered (the commit that introduces this file contains no render, no result and no GPU job); sections 2 and later
are appended after the validation and the production run and never edit section 1 (changes get a dated amendment at the end of section 1). Section 2 (validation on two scenes), sections 3-4 (production counts, failures, lists, compute, space, capture-pair statistics) and
sections 5-7 are complete: **92 of the 95 scenes have three valid T2 captures, 94 have at least two; 4 of the 190 repeats fail (E2_near_plane only).** Track MAIN/valrep. **Generation and automatic QA only, as of this commit: no pipeline arm has been run on these scans, no accuracy number exists.** Plates only (owner's rule). Simulated scans only (BlenderProc renders of MetaFood3D meshes, LiDAR profile `iphone_v2`). The validation scenes are NOT sealed (development set);
nothing of the sealed CONFIRM set (`$S/frozen/confirm`, `$S/confirmcap`, any CONFIRM scene, any file listed under `files` in `results/confirm/sealed/SEAL.json`) is read or written.

Why: the design study (`docs/AGENT_SYSTEM_DESIGN.md` section 4, `results/agentdesign/volume_where.md`) estimates that a consensus over three scans of one plate would bring the simulated median per-item error from about 10.0 %
to about 9.1 %, from the variance arithmetic 11.3^2 = 7.7^2 + 8.3^2 (shipped sensing = true poses + noisy depth, plus a per-scan drift term that two captures do not share: r = 0.01 between T2 and T6 of the same items at level B). Nobody
has measured it: that needs repeat captures of the same scenes. The real protocol already scans every plate three times with the low ring. This track makes the repeats (existing T2 = capture 1, `rep2` = capture 2, `rep3` = capture 3);
another agent scores the pipeline on them.

Code (all NEW files; nothing listed under `files` in `results/confirm/sealed/SEAL.json` is edited, checked with `scripts/famm_seal_check.py` before every commit): `pipeline/eval/valrep.py` (the definition, the generator
replacements, claims / command / QA / lists), `pipeline/tools/valrep_finalize.py`, `pipeline/tools/valrep_compare.py` (validation numbers), tests `pipeline/tests/test_valrep.py`, cluster scripts `scripts/bouchet/vrep_{deploy.sh,render.sbatch,cpu.sbatch,chain.sh,ctl.sh}`.
The generator (`pipeline/synth/*`), `eval.confirmcap` and `eval.valcap` run UNCHANGED.

## 1. What a repeat scan is in the simulator (declared before rendering)

**Definition.** A repeat scan is the SAME settled scene (food, plate, table, table objects, lighting, camera intrinsics, depth of field; the physics is not re-run) scanned AGAIN with the same low-ring protocol (the 24-frame orbit
of the stock scan plus the 8 low frames at about 20 degrees = arm T2 of `docs/LOW_RING.md` 0.3, 32 frames) by the same person with the same phone in the same session. What differs between two such scans is an INDEPENDENT REALISATION of: the
start azimuth of the orbit, the hand jitter of the camera path (position and aim: all 24 + 8 frames), the exported pose-drift realisation, the per-frame sensor noise (LiDAR simulator and phone camera) and the exposure. What is
identical: the scene and the food (bit for bit, checked), the device (LiDAR sensor parameters incl. the persistent bias field, pose-tracker drift process parameters, phone ISP parameters) and the scan-wide habits of the person
(ring elevation, framing distance, arc extent and direction, framing shift, scan duration).

### 1.1 Source by source: where it is seeded in the unchanged generator, and how the repeat varies it

`synth.batch --lowring T2 --from-settled ROOT` replays the sampler of the stock scene id (main stream `default_rng([seed, scene number] + [attempt])`, the SAME `--seed` for the sampler and for `finalize`) to draw the camera with the
real code, checks everything else against the settled spec, composes, renders, finalizes with `seed` (exactly one seed for everything). The repeat keeps the first (scene) role of that seed and replaces the second.

| quantity | existing T2 (stock generator code) | repeat (this track) |
|---|---|---|
| start azimuth `a0` | first draw of `synth.spec.orbit_poses` from the scene's MAIN stream (`rng.uniform(0, 2 pi)`) | the whole path is rotated about the plate axis by an offset drawn from its own stream `[crc32(sid), REP_TAG, rep, 1]` (uniform 0..2 pi, the stock `a0` distribution); the low ring's arc start `info["a0"]` is shifted by the same offset |
| scan-wide orbit draws (the 9 draws of the call before the per-frame ones: `a0`, arc extent, arc direction, two draws the hard preset overwrites, ring elevation `el0` / recipe-v2 elevation profile, framing `frac` -> distance `dist0`, scan-wide framing shift `shift0`, scan duration -> timestamps) | draws 1-9 of the call | UNCHANGED: served from a clone of the main stream positioned at the call, so they equal the existing scan's values (`a0` too; the start azimuth is then moved by the rotation above) |
| hand-held jitter of the 24 orbit frames (5 draws per frame: elevation N(0, 3 deg) on the ring or U(76, 88 deg) on the near-overhead pass, distance N(0, 5 %), aim target N(0, 12 mm), roll N(0, 4 deg), framing shift U(+-0.04 W)) | 24 x 5 draws after the scan-wide ones, same call | FRESH: the real function runs again on a RNG proxy (`SplitRng`) whose per-frame draws come from stream `[crc32(sid), REP_TAG, rep, 0]` (a run-time check counts the 9 + 5 x 24 draws, so a change of the sealed function cannot go unnoticed) |
| the main stream after the orbit (distractors, table, mat, lighting, world_to_arkit, dof: the scene) | consumed by the stock call | the REAL function is also run once on the main stream itself, so every later draw is the stock draw (the scene is the stock scene: `check_same_scene` of the generator + a spec comparison in the QA) |
| low-ring jitter (azimuth N(0, 2 deg), elevation 20 +- N(0, 2 deg) clipped at 4, distance N(0, 5 %), aim, roll, framing shift) and the clutter / rim-clearance rules | `lowring.side_rng`: `default_rng([crc32(sid), 20261204])`, arm independent | `side_rng` replaced by stream `[crc32(sid), REP_TAG, rep, 2]` (fresh draws; the clutter rule, the 0.20 m rim clearance, the camera-height check are the unchanged code) |
| exported pose drift (the SE(3) random walk with jumps that makes `frames.jsonl` differ from the spec's true poses) | `finalize`: `perturb_poses(..., default_rng([seed, scene number, 7]), pn)` | finalize seed `seed + 1000003 * rep` (fresh walk and jumps); `pn` (below) held |
| per-frame sensor noise (LiDAR: per-frame field, white part, dropout, confidence; phone: shot / read noise, blur, JPEG, per-frame AE / AWB jitter) | `finalize`: one stream `default_rng([seed, scene number])`, first the three parameter draws below, then every frame in turn | the same stream under the repeat's finalize seed: fresh draws for every frame |
| exposure | (i) the scene key `scene_key` metered over every 4th frame of the scan (depends on the path); (ii) `PhoneCamera.process`: `ev = ev_bias + drift(ae_phase) - ae_follow log2(frame key / scan key) + N(0, 0.06 EV)`, white-balance wander with the same phases; (iii) recipe v2: `frame_meta` stream `[seed, scene, 99]` | (i) follows from the new path; (ii) per-frame jitter fresh, the 4 `ae_phase` phases REDRAWN (stream `[crc32(sid), REP_TAG, rep, 3]`), `ev_bias`, `ae_target`, ISO, `ae_follow` held; (iii) fresh |

`REP_TAG` = 202612041; `rep` = 2 or 3 (9 is reserved for the validation control); `crc32(sid)` as the generator's own side streams. Everything is a deterministic function of (scene id, rep): a re-render reproduces the repeat bit for bit.

### 1.2 What is held, and which of it is a property of the device (the question the task asks to answer)

* **The sensor's persistent bias parameters are drawn PER SCAN in the simulator, not per device.** `finalize` draws, once per scan and before any frame, `LidarParams.for_profile` (for `iphone_v2`: smooth-error amplitude `lo_sigma_m`
  (log-normal around 1.8 mm, the scan-to-scan spread fitted on 7 real scans), the variance split `lo_mix` between a sensor-fixed pattern, a world-persistent field and a per-frame part, `drop_mult`, `translucent_bias_m`, `far_bias`, and the
  `field_seed` of the persistent world-frame bias field and of the sensor-fixed pattern), then `PoseNoiseParams.sample` (drift step sizes and momentum), then `PhoneCamera.sample` (the ISP / auto-exposure / white-balance parameters). Every scene
  has its own draw; there is no device object shared across scenes, and the persistent field is documented as "PERSISTENT per scan (a smooth 3-D field in world coordinates, so that multi-view fusion cannot average it away)".
  So in the code these are properties of the (device, scene, session) triple, drawn once for that scan.
* **The repeat holds all three parameter sets at the existing scan's values** (they are replayed from the existing scan's finalize stream, in the generator's own draw order, and checked against the values recorded in the existing
  `gt.json` before any render is spent), and redraws only the realisations (drift walk, per-frame noise, metering jitter, the exposure / white-balance wander phases). Why: (1) two scans of one plate in one session see the same phone,
  the same table and the same surfaces; a systematic depth error that is tied to the surfaces and to the sensor (calibration, multipath, material-dependent bias) is seen again, which is exactly what "persistent in the world frame" models; the
  existing stock / T2 pair is built the same way (its QA gate demands equal `lidar_params`); (2) it is the conservative choice for the question asked: re-drawing the field per repeat would let a three-scan average cancel an error
  that real repeat scans share, i.e. it would inflate the consensus gain; (3) the drift step sizes and the ISP parameters are likewise properties of the tracker and the phone in this lighting, not of one pass.
* **The scan-wide habits of the person are held** (ring elevation, framing distance, arc extent and direction, scan-wide framing shift, scan duration): a person following the same app protocol holds the phone at a similar height and
  distance and walks the same way round; the repeats vary where they start and how steadily they hold.
* The scene is held bit for bit: the settled spec (`$S/nightgen2/gen/specs/<sid>/spec.json`), the labelled ground-truth surface samples, the item volumes, the container.

### 1.3 What cannot be varied without changing sealed code, and what the repeats therefore under-represent

All four sources above CAN be varied (by four process-local replacements of the unchanged generator, section 1.4). Not varied, by choice or because the sealed code offers no hook:

1. **Render Monte Carlo noise**: `render.py` (sealed) exposes no Cycles seed; the 128-spp noise pattern of a frame depends on the camera, which differs, so it is not the same pattern, but it is not an independently seeded realisation of identical geometry either.
2. **Scan-wide device parameters** (LiDAR amplitude and bias field, drift step sizes, ISP / AE / WB errors): identical by design (1.2). A real second scan also differs in these (device temperature and calibration state, tracker conditions, where the auto-exposure locks): the repeats
   under-represent that, so the error decorrelation between scans, and with it the gain of a consensus, is if anything UNDER-estimated by this construction.
3. **The person's scan-wide habits** (1.2): real repeats would also differ a little in ring height, distance, arc and duration; the repeats follow the existing scan's values, so the coverage-driven part of the error (what no ring sees) is shared more than in reality.
4. **The scene**: no re-plating, no moved plate or table object, no re-settling of soft food, no change of lighting or of the camera intrinsics between scans; the food and the table objects are exactly where they were.
5. **The failed-gate scenes**: a repeat that fails a gate (typically E2_near_plane: the camera path moved and now passes close to a tall table object) is listed with its reason and NOT redrawn, so the lists of valid captures are conditional on a clear path, as the valcap list is.

Direction of the bias: every omission in 2-4 makes the repeats MORE alike than real repeats would be, so a consensus gain measured on them is a lower-bound-type estimate with respect to the modelled sources; it says nothing about error sources that
this simulator does not contain (real LiDAR bias that varies between scans, real tracker failures, real segmentation changes with the view).

### 1.4 How it is done without editing sealed code (`pipeline/eval/valrep.py`)

`python -m eval.valrep batch --rep K -- <the synth.batch arguments of the existing T2 capture of the scene, with --root $S/valrep/repK>` runs `synth.batch.main()` with four process-local replacements installed for that one scene
(`patched_generator`; restored afterwards, also after an error; importing the module changes nothing; tests assert both): `synth.spec_hard.orbit_poses` (the proxy construction of 1.1), `synth.lowring.side_rng`, `synth.lowring_batch.compose`
(the original minus the check that the first 24 poses equal the stock poses, plus checks that the replay is the T2 add record, that the recipe equals the settled scene's and that the 24 timestamps equal the settled ones; the repeat is recorded in
`spec["lowring"]["valrep"]`), `synth.finalize.finalize` (fresh seed; the existing scan's `LidarParams` passed as `params`, its pose-noise step sizes and momentum as `overrides["pose"]`, its phone camera with redrawn `ae_phase` served through
`finalize.PhoneCamera.sample`; **`gt.json provenance.seed` is set to the finalize seed**, because the harness reconstruction of the true poses (`eval.sam3d_synth_drift.gt_poses`) re-creates the drift walk from `provenance.seed`; the scene's own
seed, the held / redrawn lists and the streams go to `provenance.valrep`). Every other argument of the stock generation command is unchanged (`eval.confirmcap.render_args`, only `--root` differs). The render output has the layout of the existing T2 scans:
`$S/valrep/rep2/{specs,scans,raw}/<sid>`, `$S/valrep/rep3/...`.

### 1.5 Gates a repeat must pass (fixed before rendering; the fixed gates of docs/CONFIRM_CAPTURE.md section 3, with the checks that cannot apply to a repeat replaced)

Per repeat (`eval.valrep qa`, one JSON per scene and repeat in `$S/valrep/qa/repK/`); a repeat fails with the listed reasons, nothing is dropped silently, nothing is re-drawn:
`error_rows` (no failure log, no dead marker); `scan_present`; `files` (32 frames, every per-frame file present with the right size, JPEG / PNG decode, finite depth, confidence 0..2); `scene_identity` (the composed spec equals the existing T2 spec in
everything but the camera path and the lowring record; `gt/points.npz` (labelled ground-truth surface samples) and `gt/container.npz` identical); `sensor_identity` (`lidar_params` and `pose_noise` equal the existing T2's up to float64 round-off, relative and absolute 1e-12 as the sealed list, and the stock
capture's `lidar_params`; `phone_camera` equal except `ae_phase`, which must differ; scene, container, table plane, `world_to_arkit`, items (except the per-frame-set numbers), total volume and the provenance fields that define the scene equal; `provenance.seed` = scene seed + 1000003 x rep, different from the existing capture's);
`provenance` (physics `reused_settled`, arm T2, the repeat marker, 32 frames, `iphone_v2`, plate); `camera_path` (the low-frame gates of the existing capture: elevation 10-30 deg, recorded 16-24 deg, pose vs record within 8 deg, nearest dish rim >= 0.19 m, distance <= 0.52 m, camera height >= 0.04 m, 32 frames, none dropped);
`gt_pose` (spec-based true poses equal the harness reconstruction from `provenance.seed` and `pose_noise` to 1e-6 m / deg for every frame: the check that the drift can be undone for the repeat); `qa_gate` (`synth.qa_gate`, no sheets: status not `fail`; E2_near_plane = no frame whose smallest noise-free depth is below 0.06 m).
Dropped relative to the existing capture's QA: the identity of the 24 shared frames (a repeat has its own orbit) and the shared-frame sanity gate (cameras differ, nothing is comparable per frame; the scene-identity gate and the validation of section 2 replace them).
Informational per repeat (not gates): start azimuth offset, camera-path difference after undoing that offset, drift-realisation difference, scene-mean luminance ratio, marginal depth-noise statistics, all against the existing T2.

### 1.6 Counting rule and lists

The existing T2 capture of every listed scene is valid by construction (the 95 of `results/valcap/val_plates_both.txt`: stock and T2 pass every gate). A scene has `1 + (number of passing repeats)` valid T2 captures. Lists: `val_plates_rep2_ok.txt`, `val_plates_rep3_ok.txt`,
`val_plates_3valid.txt` (both repeats pass), `val_plates_ge2valid.txt` (at least one passes), the failure table `val_plates_rep_failed.tsv` (scene, repeat, class, reason), and for repeats failing only E2 the offending low frames (`val_plates_rep{2,3}_e2only.txt`, `scene<TAB>frame,frame`, 0-based in the 32-frame scan).

## 2. Validation on two scenes (before the production run)

Scenes: **s992200** (recipe v1, crowded, 3 items) and **s993200** (recipe v2, crowded, 5 items), repeats rep2 AND rep3 of both: four renders into the production roots with the production code path (`code_8f887579`; 479, 519, 591 and 603 s on H100 GPUs, return code 0; they are production captures, the controller skips them), analysed with
`tools.valrep_compare` (`code_f2002753`, report fix `code_bd420029`) and `eval.valrep qa` (the gates of 1.5). Full numbers: `results/valrep/validation.md` / `.json`, the four QA records and `synth.qa_gate` records in `results/valrep/validation_qa/`. "Existing T2" = capture 1 of the same scene (`$S/valcap/T2`), "stock" = the 24-frame stock capture.
A pre-render check (CPU, a second per scene) replayed the existing scan's finalize stream for all 95 scenes: the replayed LiDAR parameters, pose-noise parameters and phone camera equal the values recorded in the existing `gt.json` in 95 of 95 (so no scene had to be skipped for a device mismatch); the CPU replay (`batch --settle-only`, nothing rendered; job 35734155) of all 95 x 2 pairs composed 190 of 190 specs, none failed; `drycheck` (`results/valrep/drycheck.json`) found the camera-path gates passed (190 of 190: low-frame elevation 11.5-27.5 deg, nearest dish rim at least 0.198 m, low-camera distance at most 0.466 m, camera height at least 0.075 m, no low frame dropped, 12 moved by the clutter rule, 1178 of 1520 raised for the rim clearance), the composed spec equal to the existing T2 spec beyond the camera path (190 of 190) and the claim-time device check passed (95 of 95 scenes); the start-azimuth offsets of the 190 planned paths have a median of 78.7 deg (0.6-179.7).

**2.1 The repeats pass the same automatic gates (4 of 4).** QA `ok` for every repeat, `synth.qa_gate` status `pass`, no failed gate. Low-frame elevation 18.5-27.2 / 18.2-25.1 / 18.1-25.5 / 18.8-23.9 deg, nearest dish rim 0.204 / 0.203 / 0.228 / 0.226 m, camera height at least 0.11 m, no low frame dropped or moved by the clutter rule (all 8 low frames raised for the rim clearance), smallest noise-free depth
0.134 / 0.140 / 0.145 / 0.137 m (E2 fails below 0.06 m), GT-pose gate 2.6e-16 m / 1.1e-14 deg at most (the drift can be undone exactly from `provenance.seed` and `pose_noise`: the harness reconstruction works on the repeats). Warnings, recorded not gated, as for the existing captures: E2 warn on the two s992200 repeats (the camera centre passes 0.038 / 0.043 m from a GT sample; the visible geometry is 0.134 / 0.140 m away) and F2 on the two s993200 repeats (at most 36 % / 33 % of the depth pixels of a frame outside 0.1-3.0 m).
The frozen runner's own preparation checks (`eval.valrep readiness`: layout, 32 frames, per-frame masks, `gt/points.npz`, scored GT items equal to the stock capture's) pass on s992200 rep2 (trial run of the readiness stage; the full run is part of section 3).

**2.2 The camera path differs in the intended quantities, and only those.** (repeat vs the existing T2 of the same scene)

| repeat | start-azimuth offset (deg) | hand-jitter difference after undoing the offset: position median (max) mm / viewing direction median (max) deg | nearest-camera distance between the two paths, median (max) mm | orbit frames equal to the stock poses |
|---|---|---|---|---|
| s992200 rep2 | 54.4 | 29.7 (57.0) / 4.95 (14.2) | 29.1 (53.2) | no (existing T2: yes) |
| s992200 rep3 | 160.4 | 27.2 (48.5) / 4.11 (9.9) | 27.2 (73.4) | no |
| s993200 rep2 | -178.1 | 24.9 (71.8) / 4.30 (8.9) | 42.0 (153.6) | no |
| s993200 rep3 | 4.2 | 23.8 (73.0) / 4.80 (10.5) | 24.4 (75.1) | no |

The scan-wide descriptors are the existing scan's: ring elevation (median over the 24 orbit frames) 58.8 / 58.7 vs 59.3 deg and 63.7 / 62.5 vs 63.9 deg, framing distance 0.250 / 0.251 vs 0.257 m and 0.302 / 0.295 vs 0.296 m, low-ring elevation 22.6 / 22.7 vs 22.5 deg and 21.2 / 21.7 vs 21.9 deg, low-ring distance 0.322 / 0.324 vs 0.322 m and 0.351 / 0.350 vs 0.348 m, scan duration identical (42.150 s, 43.202 s), 32 frames; the ring arc agrees within the azimuth jitter of its end frames (361.0 / 356.4 vs 350.0 deg; -341.2 / -340.4 vs -356.2 deg: the framing shift of a frame moves its camera centre by several degrees of azimuth). rep2 and rep3 of a scene differ from each other as much (start offsets 54.4 vs 160.4 deg and -178.1 vs 4.2 deg; nearest-camera distance 27.8 and 43.6 mm). Start offsets are drawn uniformly, so some repeats start near the existing scan (s993200 rep3: 4.2 deg): its path still differs by the hand jitter (23.8 mm, 4.8 deg).

**2.3 The pose drift is an independent realisation.** Translation difference of the drift transforms between the repeat and the existing T2, median over the 32 frames (max): 16.3 (26.3) / 17.3 (43.0) mm for s992200 rep2 / rep3 and 27.0 (46.0) / 31.4 (40.9) mm for s993200; rotation 4.37 / 6.19 / 2.39 / 2.39 deg; the drifts are of the same size class as the existing ones (repeat 14.3 / 7.3 / 11.3 / 9.1 mm median against 13.9 mm for s992200 and 21.2 mm for s993200 of the existing T2; rotation 2.10 / 1.62 / 0.90 / 1.22 deg against 4.57 and 2.60 deg).
For the existing stock / T2 pair the drift of the shared frames is identical (difference 0.000 mm / 0.000 deg), and the exported poses of a repeat equal the existing ones on frame 0 only (frame 0 carries no drift in any realisation). rep2 vs rep3: drift translation difference 17.8 mm (s992200) and 7.8 mm (s993200).

**2.4 Per-frame sensor noise and exposure are independent; the device is held.** (a) Device: `lidar_params` (incl. the persistent bias field seed 63527174 / 175699241, amplitude, mix, dropout) and `pose_noise` equal the existing T2's, the phone camera equals it except the redrawn `ae_phase`, `provenance.seed` is 2000999 / 3001002 (s992200 rep2 / rep3) and 2001000 / 3001003 (s993200 rep2 / rep3) = scene seed (993 for s992200, 994 for s993200) + 1000003 x rep.
(b) Marginal depth-noise statistics are those of the existing captures: error std of the confidence-2 pixels (median per frame) 1.913 / 1.879 mm vs 1.870 mm (s992200) and 2.185 / 2.232 mm vs 2.220 mm (s993200), low-confidence share 0.037-0.038 vs 0.037 and 0.010 vs 0.010; scene-mean luminance ratio repeat / existing T2 0.987 / 0.997 / 1.002 / 0.994 (exposure differs by the path-dependent key, the per-frame metering jitter and the redrawn exposure / white-balance wander phases, as designed; no scan-level exposure offset).
(c) Control on the kept raw frames of rep2 (same camera path, same clean depth, finalized again with another realisation; error = noisy minus noise-free depth where both have a return, away from depth discontinuities, 0.9-1.0 million pixels): the clean depth is identical (0 m), 92.2 % (s992200) / 93.9 % (s993200) of the noisy-depth pixels differ by more than 0.1 mm, confidence differs on 6.6 % / 1.8 % of the pixels, RGB differs by 3.5 grey levels (mean absolute), 31 of 32 exported poses differ; the two realisations' smooth errors correlate at **0.737 / 0.736**, which is the held persistent share of the error (the scan's `lo_mix` gives 0.75 / 0.73: sensor-fixed plus world-persistent parts, the rest is the fresh per-frame part), and their difference has a std of 0.85 / 1.09 mm.
On the existing stock / T2 pair (24 shared frames, same device) 64.7 % / 46.7 % of the noisy-depth pixels differ and the correlation is 0.82 / 0.87: there the per-frame stream is partly shared between the two captures (docs/LOW_RING.md amendment (ii)), which the repeats are not.

**2.5 The persistent bias is the same across different paths, a different field is not.** Compared across the repeat's and the existing T2's different camera paths (smooth pixels): the sensor-fixed pattern (mean error per depth pixel) correlates at 0.922 / 0.928 and the world-frame field (mean error binned in world coordinates, 1 cm cells, 1607 / 2030 cells) at 0.770 / 0.706 (s992200 rep2 / s993200 rep2); the negative control, the same raw frames finalized with `field_seed + 1`, gives -0.099 / -0.124 and -0.130 / -0.216.

**2.6 The scene is identical.** For all four repeats the composed spec equals the existing T2 spec in everything but the camera path (items with their settled poses, container, distractors, table, lighting, intrinsics, depth of field), `gt/points.npz` and `gt/container.npz` are identical, the item volumes are equal, and the labelled ground-truth surface samples projected through each capture's true poses land on the same instance label as the capture's masks in 0.9991-1.0000 of the visible points (repeats) against 0.9992-1.0000 (existing T2; 145-190 thousand points per capture): the masks of both captures describe the same 3-D scene.

**What this validation does not show.** No segmentation, volume or accuracy number: whether the repeats make the per-item errors as independent as the variance arithmetic assumes is what the scoring track measures. Two scenes (one per recipe) and four repeats; the rate of failed gates (E2_near_plane after the path moved) is a production number (section 3). The controls of 2.4(c) and 2.5 were run on rep2 only. The camera-path claims rest on the generator's own records plus the measured poses; the device claims on the recorded `gt.json` blocks plus the pixel-level controls above.

## 3. Production run: counts, failures, lists

**Run.** All 190 (scene, repeat) pairs were rendered by the production controller `vrep_ctl` (job 35735877, code `code_bb7a453d`) through render array 35735427 (12 workers, `--nice=200`), the first controller (35735421) having been cancelled at 15:10 EST because its second wave (array 35735673, 5 tasks) would have put more than 12 render tasks in the queue; that array was cancelled while pending (0 s) and the claims of the running workers stayed valid. Renders ran from 15:01 to 17:28 EST (each of the 12 workers 1 h 52 min to 2 h 18 min); the post chain (`qagate` array 35746765, `qa`, `lists`, `e2cause`, `finalize` 35746769) took 13 min; `ctl/DONE` (17:41:08 EST, 2026-12-04): `COMPLETE pairs=190 scans=190 dead=0 backlog=0 qa_missing=0 n_3valid=92 n_ge2valid=94 failed_repeats=4 gpu_h=25.88`. The four validation renders of section 2 (array 35734555) are among the 190. The final consistency checks (`tools.valrep_finalize`: every scene has a verdict for both repeats, the lists agree with each other, with the failure table and with the summary, every listed repeat has its scan, no CONFIRM or non-validation id anywhere) found no problem (`FINAL_OK`, `ok: true`, `problems: []`), and the frozen runner's own preparation checks (`eval.valrep readiness`: layout, 32 frames, per-frame GT masks, `gt/points.npz`, scored GT items equal to the stock capture's) accept all 190 repeat scans (`readiness.json`: 190 checked, 0 with problems; the 4 failing repeats included).

**3.1 Counts** (`results/valrep/valrep_summary.{json,md}`, `scene_table.tsv`).

| | scenes (of 95) |
|---|---|
| with 3 valid T2 captures (the existing one + rep2 + rep3): `val_plates_3valid.txt` | **92** |
| with at least 2 valid captures: `val_plates_ge2valid.txt` | **94** |
| with exactly 2 (one repeat failed): s992220 (rep3 failed), s993225 (rep2 failed) | 2 |
| with 1 (both repeats failed): s993213 | 1 |

rep2: 93 of 95 pass every gate (`val_plates_rep2_ok.txt`), rep3: 93 of 95 (`val_plates_rep3_ok.txt`): 186 of 190 repeats pass, 4 fail. All 190 renders ended with return code 0, no pair died, none was retried (`dead=0`), every repeat has a scan.

**3.2 Failures by class and reason (4 repeats; listed in `val_plates_rep_failed.tsv`, not redrawn).** All four are class `e2_only`: the only gate that failed is `synth.qa_gate` E2_near_plane (a frame whose smallest noise-free depth is below 0.06 m); no repeat failed any other gate (files, scene and sensor identity, provenance, camera path, GT-pose reconstruction). All offending frames are LOW frames (0-based frame numbers of the 32-frame scan, `val_plates_rep{2,3}_e2only.txt`); no frame of a repeat's orbit failed.

| repeat | scene (recipe, stratum, items) | offending low frame(s) | smallest clean depth (m) | what the camera came close to (`val_plates_rep_e2_causes.md`) |
|---|---|---|---|---|
| rep3 | s992220 (v1, mixed, 5) | 26, 27 | 0.019 | table objects: a bottle (top 0.224 m, camera height 0.110 m, radius 0.337 m) at frame 26, a glass at frame 27 |
| rep2 | s993213 (v2, duplicates, 4) | 25 | 0.045 | a bottle (top 0.229 m) |
| rep3 | s993213 (v2, duplicates, 4) | 27 | 0.056 | a bottle (top 0.229 m) |
| rep2 | s993225 (v2, duplicates, 6) | 25 | 0.055 | a glass (top 0.118 m, camera height 0.101 m) |

The E2 cause analysis (the unchanged valcap analysis, `eval.valrep`'s `e2cause` stage) gives for all 4 repeats and all 5 offending frames a table object (distractor) as the deciding cause: bottle 3 frames, drinking glass 2; never a food item, the dish or the table itself. By recipe: v1 1 of 100 repeats, v2 3 of 90. Rate: 4 of 190 repeats (2.1 %); 3 of the 95 scenes have a failed repeat (3.2 %). The existing T2 captures of valcap failed E2 in 12 of 107 scenes (11.2 %, docs/VAL_CAPTURE.md section 2), but the 95 listed scenes are exactly those where the existing low-ring path was clear, so the two rates are not comparable and no difference between them is claimed. The passing repeats are not close calls: smallest clean depth over the 186 passing repeats median 0.130 m (quartiles 0.118-0.142, range 0.063-0.190 m; E2 fails below 0.06 m). Low frames moved by the clutter rule: 12 (in 9 repeats); low frames raised for the 0.20 m rim clearance: 1178 of 1520 (in 166 repeats): both equal the CPU dry-run plan of section 2 (12 and 1178). Dropping the offending low frames would re-admit the four repeats, as the sealed run's E2-only list does; that is not done here: a failed repeat is not repaired and the lists are conditional on a clear path in every capture they name.

**3.3 Compute.** 190 renders, median 481 s per render (quartiles 384-558 s, range 273-929 s): 96 on H100 (median 552 s, 15.29 GPU-h) and 94 on RTX PRO 6000 Blackwell (median 380 s, 10.58 GPU-h). **GPU-hours 25.88** by render seconds (`render_times.tsv`, 190 renders) and **26.04** by `sacct` (elapsed of the 16 worker tasks that held a GPU: 4 validation + 12 production, `render_jobs_sacct.tsv`; the 17th line is the cancelled pending array), against the plan of about 23 GPU-h and the budget of 55 (the controller's cap was 45): 47 % of the budget. Controller events (`ctl.log`): 15:34:22 EST a GPU job of another track had waited 3 min for a GPU, render throttle lowered to 3; 16:05:03 EST no other track's GPU job had waited for 10 min, yield removed, throttle back to 12; every controller cycle from 15:40 to 17:13 EST counted 12 running render tasks. Code: renders of the validation `code_8f887579`, production renders, QA and lists `code_bb7a453d` (they differ in post-processing code only, section 6); commits of the track 70254777 (definition, before any render) to 9f7310f4.

**3.4 Space.** Per repeat root (95 scenes each): scans 2.8 GB (about 30 MB per capture), raw frames 34 GB (35.37 / 35.35 million kB, about 0.36 GB per capture); the whole `$S/valrep` tree was 73.2 GiB. After the QA, the readiness check and `FINAL_OK` had passed, the raw frames of both roots were deleted on 2026-12-04 (about 16:55 CST, 17:55 EST; `rm -rf $S/valrep/rep2/raw $S/valrep/rep3/raw`; no sensor variants are needed for the repeats): **67.4 GiB freed** (33.7 GiB per root; `du -sk` of `$S/valrep` 76 741 007 kB before, 6 028 428 kB after = 5.75 GiB). The scans and specs are untouched; a new finalize or sensor variant of a repeat now needs a re-render. Scratch is purged after 30 days (about 2027-01-03).

## 4. How the repeats differ from the existing T2 captures (all scenes)

The informational per-repeat quantities of section 1.5 (not gates), for the 190 repeats against the existing T2 capture of the same scene (`results/valrep/valrep_summary.md` "capture pair", `scene_table.tsv`); each value is the per-repeat median over its frames, then summarised over the repeats. The four validation repeats of section 2 are among the 190.

| quantity (repeat vs existing T2 unless stated) | 190 repeats: median (quartiles) [range] | four validation repeats, section 2 |
|---|---|---|
| start-azimuth offset, absolute (deg) | 78.7 (31.8-139.1) [0.6-179.7] | 54.4, 160.4, 178.1, 4.2 |
| path difference after undoing the offset: position (mm) | 28.2 (24.8-32.4) [17.9-43.7] | 29.7, 27.2, 24.9, 23.8 |
| path difference after undoing the offset: viewing direction (deg) | 4.56 (4.16-5.03) [3.21-6.72] | 4.95, 4.11, 4.30, 4.80 |
| drift transform difference: translation (mm) | 17.1 (11.7-23.2) [4.1-55.5] | 16.3, 17.3, 27.0, 31.4 |
| drift transform difference: rotation (deg) | 3.46 (1.95-4.94) [0.63-12.6] | 4.37, 6.19, 2.39, 2.39 |
| drift translation, repeat / existing T2 (mm) | 11.1 (7.3-16.8) [1.4-36.8] / 11.3 (7.6-16.5) [1.8-44.2] | repeat 14.3, 7.3, 11.3, 9.1; existing 13.9 (s992200), 21.2 (s993200) |
| drift rotation, repeat / existing T2 (deg) | 2.38 (1.46-3.56) [0.36-11.0] / 2.40 (1.50-3.67) [0.49-7.33] | repeat 2.10, 1.62, 0.90, 1.22; existing 4.57, 2.60 |
| scene-mean luminance ratio repeat / existing T2 | 0.999 (0.990-1.007) [0.944-1.044] | 0.987, 0.997, 1.002, 0.994 |
| error std of the confidence-2 depth pixels, repeat / existing T2 (mm, median per frame) | 2.53 (2.21-3.16) [1.69-72.7] / 2.51 (2.20-3.21) [1.67-72.9] | 1.913, 1.879 / 1.870 (s992200); 2.185, 2.232 / 2.220 (s993200) |
| low-confidence share of the depth pixels, repeat / existing T2 | 0.036 (0.010-0.043) [0.009-0.062] / 0.034 (0.010-0.042) [0.009-0.060] | 0.037-0.038 / 0.037; 0.010 / 0.010 |

* **The camera path is a new path, not a copy.** After undoing the start-azimuth rotation the hand-held path still differs by a median 28.2 mm in position and 4.6 deg in viewing direction; the smallest median differences of any repeat are 17.9 mm and 3.2 deg, so even a repeat whose start azimuth lies close to the existing one (offset 0.6 deg at the smallest) is a different path. The offsets themselves cover the whole half circle (a uniform draw has a median absolute offset of 90 deg; the 190 draws have 78.7 deg).
* **The pose drift is an independent realisation of the same size class.** Repeat and existing drift have the same medians (11.1 vs 11.3 mm, 2.38 vs 2.40 deg) and quartiles; the difference between the two realisations is 17.1 mm and 3.46 deg, about the size independent walks of that size would differ by (square root of 2 times the repeat's own median is 15.7 mm and 3.4 deg: a rough check, not a test).
* **Exposure and sensor noise: no scan-level shift.** The luminance ratio is centred on 1 (median 0.999, range 0.944-1.044); the marginal depth-noise statistics of the repeats equal those of the existing captures in median, quartiles and maximum (2.53 vs 2.51 mm, 0.036 vs 0.034 low-confidence share; the heavy tail has the same maximum, 72.7 vs 72.9 mm), as expected when the device parameters are held and the per-frame realisations are fresh.
* **The two validation scenes were typical.** Every value of the four validation repeats lies inside the range of the 190 (table); the production run adds the distribution, not a different picture. What it cannot add: the same-path control with fresh noise (2.4 (c)) and the persistent-bias comparison with its negative control (2.5) were run on two scenes and rep2 only and are not repeated at scale.

## 5. What a later agent must run to score the pipeline on the repeats

**Roots (cluster, `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`).** Capture 1 = the existing T2 capture `$S/valcap/T2/{specs,scans}/<sid>` (scored by MAIN/valdev: `docs/VAL_DEV_TABLE.md`, results in `results/frozen/val/` once that track has committed them); capture 2 = `$S/valrep/rep2/{specs,scans}/<sid>`; capture 3 =
`$S/valrep/rep3/{specs,scans}/<sid>` (same layout as the existing T2 scans: 32 frames, generator sensor `iphone_v2`, `gt/` with masks, clean depth and labelled points; the raw frames `raw/<sid>` were deleted after the QA on 2026-12-04, section 3.4; no sensor variants); the stock 24-frame capture is `$S/nightgen2/gen/scans/<sid>` (read-only).
Scratch is purged after 30 days (about 2027-01-03): copy what is needed.

**Lists (scene ids, one per line; repo `results/valrep/`, cluster `$S/valrep/lists/`).** `val_plates_rep2_ok.txt` and `val_plates_rep3_ok.txt`: the scenes whose repeat passes every gate (score repeat k on exactly these); `val_plates_3valid.txt`: both repeats pass,
so the scene has three valid T2 captures (existing + rep2 + rep3): the primary set for a three-scan consensus; `val_plates_ge2valid.txt`: at least one repeat passes (two or three captures; a consensus of two). `val_plates_rep_failed.tsv` lists every failed repeat with its class and reason;
`val_plates_rep{2,3}_e2only.txt` (`scene<TAB>frame,frame`) the offending low frames of the repeats that fail only E2_near_plane (dropping them re-admits the scene, as the sealed run's E2-only list does).

**Runner input.** The frozen runner reads scan lists of the form `<set><TAB><scan dir>` (the `frz_all.sh` / `vfz_all.sh` format). For repeat k:
`python -m eval.valdev_prep lists --ids results/valrep/val_plates_rep<k>_ok.txt --stock-root $S/nightgen2/gen/scans --t2-root $S/valrep/rep<k>/scans --out $V/lists_rep<k> --sset val` writes `T0.txt` (stock) and `T2.txt` (the repeat) for the same scenes in the same order; run the
valdev chain (`scripts/bouchet/vfz_all.sh`, `docs/VAL_DEV_TABLE.md`) with that LISTDIR and a root of its own (the chain refuses an existing `RUN_MARKER`), capture "T2" of the chain being the repeat. `python -m eval.valrep readiness` (stage `readiness` of `vrep_cpu.sbatch`, result `results/valrep/readiness.json`)
has already applied the chain's own preparation checks (scan layout and frame counts via `eval.frozen_seal.check_scan`, per-frame GT masks, `gt/points.npz`, scored GT items equal to the stock capture's via `eval.frozen_score.check_truth_equal`) to every repeat scan.

**What the scores mean.** (1) The GT items of a scene are identical in every capture (checked), so a per-item consensus is a join on (scene, GT item id); the truth does not change between captures. (2) The existing T2 of a listed scene is valid by construction (the 95 of `val_plates_both.txt`); a repeat is valid when it passed
the gates of section 1.5, so every list is conditional on a clear camera path in each of its captures. (3) The repeats share the scene, the device and the scan-wide habits by design (1.2, 1.3): at shipped sensing (drifted exported poses, noisy depth) the per-item errors of two captures are expected to be nearly uncorrelated (the
drift walk is independent), at true poses they share the scene and the persistent sensor bias; a consensus gain measured here is a lower-bound-type estimate with respect to the modelled sources, not a forecast for real scans. (4) `gt.json provenance.seed` of a repeat is its own finalize seed (scene seed + 1000003 x rep; the scene
seed is in `provenance.valrep.scene_seed`): the harness reconstruction of the true poses works unchanged (checked by the GT-pose gate on every repeat). (5) Compare like with like: rep2 / rep3 / existing T2 all have 32 frames (24 orbit + 8 low) and the same `iphone_v2` device parameters, so no capture is "longer" than another.

## 6. Exact commands

All cluster commands use the one ssh form of CLAUDE.md (`ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet '<cmds>'`; while a `cluster_wait.sh` runs, put `flock /tmp/cluster_wait_ssh.lock` in front of ad-hoc ssh calls); no python on the login node (every python step is a Slurm job); `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`.
```
# unit tests (no cluster data needed; 27 tests)
cd pipeline && PYTHONPATH=..:. python -m pytest tests/test_valrep.py tests/test_valcap.py tests/test_confirmcap.py tests/test_lowring.py
# deploy a COMMITTED state (from the repo root of the worktree; prints $S/valrep/code_<sha8>); the renders of the validation used code_8f887579, the production controller and its render arrays code_bb7a453d, the validation analysis code_f2002753 / code_bd420029 (the render path is identical in all of them; they differ in post-processing and validation code only)
bash scripts/bouchet/vrep_deploy.sh HEAD
# CPU replay of every (scene, repeat) pair, nothing rendered (about 50 min for 190 pairs on 8 tasks), then the camera-gate / spec-equality / claim-time check of the composed specs (-> $S/valrep/dry/drycheck.json)
export CODE=$S/valrep/code_<sha8> OUT=$S/valrep STAGE=dry SHARDS=8; sbatch --export=ALL --nice=500 --array=0-7 --job-name=vrep_dry $CODE/scripts/bouchet/vrep_cpu.sbatch
export CODE=$S/valrep/code_<sha8> OUT=$S/valrep STAGE=drycheck DRY=$S/valrep/dry; sbatch --export=ALL --nice=500 --job-name=vrep_dchk $CODE/scripts/bouchet/vrep_cpu.sbatch
# validation renders (4 pairs: s992200 and s993200, rep2 and rep3) into the production roots
printf "s992200\ns993200\n" > $S/valrep/lists/validation_ids.txt
export CODE=... OUT=$S/valrep IDS=$S/valrep/lists/validation_ids.txt MANIFEST=$S/valcap/manifest_val.jsonl; sbatch --export=ALL --nice=200 --array=0-3%4 $CODE/scripts/bouchet/vrep_render.sbatch
# validation analysis: synth.qa_gate -> QA -> control re-finalize + analysis (one scene per array task) -> report   (IDS = the validation list for the first three)
export CODE=... OUT=$S/valrep IDS=$S/valrep/lists/validation_ids.txt SHARDS=1; STAGE=qagate sbatch --export=ALL --job-name=vrep_gate $CODE/scripts/bouchet/vrep_cpu.sbatch
STAGE=qa sbatch --export=ALL --dependency=afterany:<gate> --job-name=vrep_qa $CODE/scripts/bouchet/vrep_cpu.sbatch
STAGE=validate VSIDS="s992200 s993200" sbatch --export=ALL --dependency=afterany:<qa> --array=0-1 --job-name=vrep_val $CODE/scripts/bouchet/vrep_cpu.sbatch
STAGE=valreport sbatch --export=ALL --dependency=afterany:<val> --job-name=vrep_valrep $CODE/scripts/bouchet/vrep_cpu.sbatch          # -> $S/valrep/valdir/report/validation.{json,md}
# production, unattended: ONE controller job (CPU): render arrays (vrep_render, nice 200, throttle <= 12) -> synth.qa_gate -> QA -> lists -> E2 causes -> consistency checks (writes $S/valrep/lists/FINAL_OK, then $S/valrep/ctl/DONE)
export CODE=$S/valrep/code_<sha8> INTERVAL=180 THROTTLE_MAX=12 MAX_RENDER_TASKS=12 GPU_H_BUDGET=45; sbatch --export=ALL $CODE/scripts/bouchet/vrep_ctl.sh          # at most 12 render tasks alive in all arrays together; DRY=1: one logged cycle, nothing changed
bash scripts/tools/cluster_wait.sh --prefix vrep_ --marker $S/valrep/ctl/DONE          # ONE background command; exit 4 = re-issue the same command
# the post chain by hand (login node, bash only), e.g. after a controller timeout:
NORENDER=1 NSHARD=8 bash $CODE/scripts/bouchet/vrep_chain.sh          # qagate array -> qa -> lists -> e2cause -> finalize
# stages one by one (env CODE, OUT, STAGE): dry | drycheck | qagate (--array, SHARDS=N) | qa | lists | e2cause | readiness | finalize | validate | valreport
# copy the small result files into the repo (explicit paths when committing)
bash scripts/bouchet/vrep_fetch.sh
# space: du -sh $S/valrep/rep2/scans ...; the raw frames (about 0.36 GB per capture) were only needed to re-finalize / make sensor variants: deleted on 2026-12-04 after the QA (section 3.4, 67.4 GiB freed; was
#   rm -rf $S/valrep/rep2/raw $S/valrep/rep3/raw); a new finalize or sensor variant of a repeat now needs a re-render
```
Where things are on the cluster: captures `$S/valrep/rep{2,3}/{specs,scans}/<sid>` (`raw/` deleted, section 3.4), QA `$S/valrep/qa/rep{2,3}/<sid>.json` and `$S/valrep/qa_gate/rep{2,3}/`, lists `$S/valrep/lists/`, dry run `$S/valrep/dry`, validation `$S/valrep/valcheck` (control scans) and `$S/valrep/valdir`, controller log `$S/valrep/ctl/ctl.log`, render account `$S/valrep/state/render_times.tsv`, code `$S/valrep/code_<sha8>`, STATUS `$S/valrep/STATUS.md`.

## 7. Not verified / limits

* No pipeline arm was run on the repeats: no segmentation, volume, naming or correction number exists for them; whether the repeats make the per-item errors as independent as the variance arithmetic assumes is exactly what the scoring track measures.
* The repeats hold the device and the scan-wide habits of the person by design (1.2, 1.3); real repeats vary in those too. Nothing in the data says how much; the construction is the conservative one for the consensus question and says nothing about real LiDAR, tracker or segmentation behaviour.
* The Cycles seed is not exposed by the sealed `render.py`: the Monte Carlo noise of a frame is decorrelated between captures only through the different camera poses.
* Render GPU differs between captures in part of the scenes (the existing T2 and stock captures were rendered on H100 and RTX PRO 6000; the repeats on whatever the queue gave); whether RGB differences depend on the GPU pair was not examined (as in docs/VAL_CAPTURE.md section 3).
* The E2 failures of the repeats are a function of the new camera paths (section 3); the lists are conditional on a clear path in every capture they name. Failing repeats were not redrawn.
* Scratch is purged after 30 days (about 2027-01-03).
