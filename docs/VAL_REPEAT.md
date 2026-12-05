# VAL repeat captures: two more low-ring (T2) captures of each of the 95 validation plate scenes

Status (2026-12-04, 22:20 CST = 23:20 EST, the pipeline has run on the repeats and the consensus tables are in section 10): section 1 (the definition of a repeat scan) was written and committed BEFORE any repeat was rendered (the commit that introduces this file contains no render, no result and no GPU job); sections 2 and later
are appended after the validation and the production run and never edit section 1 (changes get a dated amendment at the end of section 1). Section 2 (validation on two scenes), sections 3-4 (production counts, failures, lists, compute, space, capture-pair statistics) and
sections 5-7 are complete: **92 of the 95 scenes have three valid T2 captures, 94 have at least two; 4 of the 190 repeats fail (E2_near_plane only).** Section 8 (the consensus rule) is a pre-declaration committed before the pipeline was run on any repeat; section 9 records the pipeline run on the repeats (started 2026-12-04 18:15 EST, finished 22:56 EST: all 213 job records COMPLETED, 0 crash rows, 3.11 GPU-hours); **section 10 holds the results: on the 92 three-capture scenes the median per-item volume APE of FROZEN1 (automatic order) is 8.55 % [7.37, 9.37] for the three-capture consensus against 9.32 % [8.03, 10.38] for the existing capture alone, paired difference -0.77 points [-1.66, +0.04]; the declared answer to the 10 % question (8.3) is "yes", and since the single capture was already below 10 % in the point estimate, the paired contrast (an interval that includes zero) is the finding.** Track MAIN/valrep. As of the commit that introduces section 8 no pipeline arm had been run on these scans and no accuracy number existed. Plates only (owner's rule). Simulated scans only (BlenderProc renders of MetaFood3D meshes, LiDAR profile `iphone_v2`). The validation scenes are NOT sealed (development set; nothing here is a test result);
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

**3.4 Space.** Per repeat root (95 scenes each): scans 2.8 GB (about 30 MB per capture), raw frames 34 GB (35.37 / 35.35 million kB, about 0.36 GB per capture); the whole `$S/valrep` tree was 73.2 GiB. After the QA, the readiness check and `FINAL_OK` had passed, the raw frames of both roots were deleted on 2026-12-04 (16:58-16:59 CST = 17:58-17:59 EST by the directory times; `rm -rf $S/valrep/rep2/raw $S/valrep/rep3/raw`; no sensor variants are needed for the repeats): **67.4 GiB freed** (33.7 GiB per root; `du -sk` of `$S/valrep` 76 741 007 kB before, 6 028 428 kB after = 5.75 GiB). The scans and specs are untouched; a new finalize or sensor variant of a repeat now needs a re-render. Scratch is purged after 30 days (about 2027-01-03).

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
has already applied the chain's own preparation checks (scan layout and frame counts via `eval.frozen_seal.check_scan`, per-frame GT masks, `gt/points.npz`, scored GT items equal to the stock capture's via `eval.frozen_score.check_truth_equal`) to every repeat scan. The pipeline runs on the repeats were made with the new chain `scripts/bouchet/vrs_all.sh` (section 9), not by calling `vfz_all.sh`.

**What the scores mean.** (1) The GT items of a scene are identical in every capture (checked), so a per-item consensus is a join on (scene, GT item id); the truth does not change between captures. (2) The existing T2 of a listed scene is valid by construction (the 95 of `val_plates_both.txt`); a repeat is valid when it passed
the gates of section 1.5, so every list is conditional on a clear camera path in each of its captures. (3) The repeats share the scene, the device and the scan-wide habits by design (1.2, 1.3): at shipped sensing (drifted exported poses, noisy depth) the per-item errors of two captures are expected to be nearly uncorrelated (the
drift walk is independent), at true poses they share the scene and the persistent sensor bias; a consensus gain measured here is a lower-bound-type estimate with respect to the modelled sources, not a forecast for real scans. (4) `gt.json provenance.seed` of a repeat is its own finalize seed (scene seed + 1000003 x rep; the scene
seed is in `provenance.valrep.scene_seed`): the harness reconstruction of the true poses works unchanged (checked by the GT-pose gate on every repeat). (5) Compare like with like: rep2 / rep3 / existing T2 all have 32 frames (24 orbit + 8 low) and the same `iphone_v2` device parameters, so no capture is "longer" than another.

## 6. Exact commands

All cluster commands use the one ssh form of CLAUDE.md (`ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet '<cmds>'`; while a `cluster_wait.sh` runs, put `flock /tmp/cluster_wait_ssh.lock` in front of ad-hoc ssh calls); no python on the login node (every python step is a Slurm job); `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`.
```
# unit tests (no cluster data needed; tests/test_valrep.py 27 tests, tests/test_valrep_consensus.py 11 tests: 38 together, run 2026-12-04)
cd pipeline && PYTHONPATH=..:. python -m pytest tests/test_valrep.py tests/test_valrep_consensus.py tests/test_valcap.py tests/test_confirmcap.py tests/test_lowring.py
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
# the pipeline on the repeats (section 9; job-name prefix vrs_; roots $S/valrep/pipe/rep{2,3} and rep{2,3}_m): deploy a committed state (the run used cf1d6bec), submit the chain (login node, bash only; DRY=1 prints the submissions only),
# ONE wait (exit 4 = re-issue the same command), fetch the small result files (GPU-hours, crash rows, row counts)
bash scripts/bouchet/vrs_deploy.sh <commit>                                    # -> $S/valrep/pcode_<sha8>
bash $CODE/scripts/bouchet/vrs_all.sh $CODE
bash scripts/tools/cluster_wait.sh --prefix vrs_ --marker $S/valrep/pipe/DONE
bash scripts/bouchet/vrs_fetch.sh results/valrep/pipe
# the consensus tables (section 10; CPU only, from the repo root; script commit 63c138eb, committed before it was run on a real row, exploratory tail block added in 42799496; then scripts/valrep_consensus_check.py)
PYTHONPATH=pipeline:. python3 -m eval.valrep_consensus --existing results/frozen/val --rep2 results/valrep/pipe/rep2 --rep3 results/valrep/pipe/rep3 \
    --rep2-m results/valrep/pipe/rep2_m --rep3-m results/valrep/pipe/rep3_m --lists results/valrep --out results/valrep/consensus      # -> consensus.{md,json}, consensus_items.csv, consensus_scenes.csv
```
Where things are on the cluster: captures `$S/valrep/rep{2,3}/{specs,scans}/<sid>` (`raw/` deleted, section 3.4), QA `$S/valrep/qa/rep{2,3}/<sid>.json` and `$S/valrep/qa_gate/rep{2,3}/`, lists `$S/valrep/lists/`, dry run `$S/valrep/dry`, validation `$S/valrep/valcheck` (control scans) and `$S/valrep/valdir`, controller log `$S/valrep/ctl/ctl.log`, render account `$S/valrep/state/render_times.tsv`, code `$S/valrep/code_<sha8>`, STATUS `$S/valrep/STATUS.md`.

## 7. Not verified / limits

* As of the commit of section 8 no pipeline arm had been run on the repeats (no segmentation, volume, naming or correction number existed for them); the run is recorded in section 9 and its results in section 10. Whether the repeats make the per-item errors as independent as the variance arithmetic assumes is what the consensus comparison of section 8 measured: the signed per-item volume errors of two captures of FROZEN1 (automatic order) correlate at r = 0.25 to 0.45 (section 10.5), so they are not independent, and the gain of the median of three (-0.77 points of median APE, interval [-1.66, +0.04]) is of the size the design study's arithmetic predicted (about -0.9) without being established at the 95 % level.
* The repeats hold the device and the scan-wide habits of the person by design (1.2, 1.3); real repeats vary in those too. Nothing in the data says how much; the construction is the conservative one for the consensus question and says nothing about real LiDAR, tracker or segmentation behaviour.
* The Cycles seed is not exposed by the sealed `render.py`: the Monte Carlo noise of a frame is decorrelated between captures only through the different camera poses.
* Render GPU differs between captures in part of the scenes (the existing T2 and stock captures were rendered on H100 and RTX PRO 6000; the repeats on whatever the queue gave); whether RGB differences depend on the GPU pair was not examined (as in docs/VAL_CAPTURE.md section 3).
* The E2 failures of the repeats are a function of the new camera paths (section 3); the lists are conditional on a clear path in every capture they name. Failing repeats were not redrawn.
* Scratch is purged after 30 days (about 2027-01-03).

## 8. Consensus rule (pre-declared; committed before the pipeline was run on any repeat)

**Status of this section.** Written on 2026-12-04 (17:06 CST = 18:06 EST) by MAIN/valrep and committed BEFORE any pipeline job was started on the repeats (job-name prefix `vrs_`). When it was written no pipeline number on a repeat existed, and its author had opened no pipeline number of the existing captures either: their scores are produced by MAIN/valdev (`docs/VAL_DEV_TABLE.md`) and no score, row or summary of that run was read before this commit. It is not edited afterwards; a change would be a dated amendment at its end that says what had been looked at by then. The scenes are the development scenes of section 1.6, not sealed; nothing in this section is a test result. The lists it names are the committed ones (commit 0b0bf034: 92 scenes with three valid captures, 94 with at least two).

**8.1 The consensus.** The unit is a scored ground-truth item (scene, gid) of the frozen scorer's item rows (`eval.frozen_score`: `V_g` true volume, `V_hat` the volume of the predicted item matched to it with its absorbed fragments, `V_hat` = 0 and `ape` = 100 for a missed item; the mass and kcal columns of `eval.valdev_kcal`'s `kcal_inputs.csv`). The valid captures of a scene are the existing T2 capture plus the repeats that pass (lists of section 1.6). Each valid capture gives one `V_hat` per item. **For each item the consensus volume is the MEDIAN of its `V_hat` over the valid captures of its scene: three where available, otherwise two (the median of two is their mean).** A capture that misses the item contributes `V_hat` = 0 (the scorer's convention), and a crashed scene contributes 0 for all its items (the scorer's crash rows): neither is dropped, and no capture, item or scene is excluded after a result has been seen. The consensus error is the scorer's: APE = 100 |V_cons - V_g| / V_g (signed: 100 (V_cons / V_g - 1)). The same rule gives the item's consensus mass (median of the predicted masses; APE against the true mass on the collector's mass population, `docs/VAL_DEV_TABLE.md` section 5) and the per-plate kcal: the consensus plate total is the median over the valid captures of each capture's predicted plate total (rows + absorbed fragments + extras, the scorer's `tot_k`), compared with the true plate total on the scorer's `kcal_pop` scenes.

**8.2 Primary comparison.** Arm FROZEN1 (the frozen configuration: T2 capture, P8a + A1 + A5, automatic order), per-item volume APE, on the scenes with three valid captures (`val_plates_3valid.txt`), the same items in both columns: **the three-capture consensus against the existing capture alone** (capture 1 = the T2 capture scored by MAIN/valdev, `results/frozen/val`; its rows are not re-run). Statistic: the median over items of the APE. Contrast: median APE of the consensus minus median APE of the existing capture (negative = the consensus is better), by the frozen scorer's own paired scene-clustered percentile bootstrap, `eval.frozen_score.boot2` imported unchanged (B = 10 000, `default_rng(0)` afresh, scenes resampled with all their items, both columns jointly, 2.5 / 97.5 percentiles, p as in docs/CONFIRM_PREREG.md 3.5); single-column intervals by its `boot1`; reported with the median of the item differences and the shares of items improved and worse. Scene clusters only (the validation set has five food families, so family-clustered intervals say nothing).

**8.3 The question.** Does the median per-item volume error of the frozen configuration go below 10 %? It is answered by the primary comparison: the consensus median APE with its interval beside the single-capture median on the same items. Declared reading: **yes** if the three-capture consensus median APE is below 10.0 % and the upper limit of its scene-clustered 95 % interval is below 10.0 % too; **below in the point estimate only** if the point estimate is below 10.0 % and the upper limit is not; **no** otherwise. If the single capture is already below 10 % on these items that is stated, and the answer is then the paired contrast.

**8.4 Secondary comparisons** (labelled secondary; fixed here, none changes the primary reading, none is added after seeing a result): (a) the mean instead of the median as the consensus (identical with two captures); (b) the two-capture consensus: the mean of the existing capture and one repeat (rep2, and separately rep3) against the existing capture alone, same items of the same 92 scenes; and the consensus of whatever valid captures exist (median of three, mean of two) on the 94 scenes with at least two, against the existing capture alone, same items; (c) the same contrasts for the per-item mass APE and the per-plate kcal APE; (d) the same for arm CAP (the shipped chain on T2) and for the family-M versions of both arms (masks first, docs/FAMILY_M.md), reported as separate rows; (e) descriptive: the median APE of each capture alone (existing, rep2, rep3) on the 92 scenes, the correlation of the signed per-item volume errors between the captures, the spread of `V_hat` across captures per item. Reading limits fixed in advance: the repeats share the scene, the device and the person's scan-wide habits by design (1.2, 1.3), so a gain measured here is the one the modelled independent sources (pose drift, per-frame sensor noise, hand-held path, exposure) allow; it says nothing about error sources the simulator does not contain; a consensus cannot remove an error that all captures share.

**8.5 What is run on the repeats.** Only the arms that use the low-ring capture: CAP and FROZEN1 in the automatic order, and their family-M versions; the other arms (BASE, SEG: stock capture; NAM8, ORN, GTM: other chains or diagnostics) are not run. The frozen runner, scorer and `eval.famm_run` run unchanged (the sealed-file check of the deployment is the first job of the chain); scoring in development mode (`frozen_score rows`, no seal); one root per repeat; no arm, scene or list is added, dropped or re-run after a result is seen, except an infrastructure failure re-run logged beforehand (docs/CONFIRM_PREREG.md 8.4).

**8.6 Amendment (2026-12-04 17:19 CST = 18:19 EST; no pipeline result of any capture had been produced or opened; the pipeline jobs on the repeats were still in their first stage).** In 8.1 the gloss "`V_hat` the volume of the predicted item matched to it with its absorbed fragments" was wrong: in the scorer's per-item rows (`eval.kcal_e2e_plated.arm_values`) `V_hat` is the volume of the matched predicted item ALONE (`volume_ml`), and the per-item APE is 100 |`V_hat` - `V_g`| / `V_g`; absorbed fragments and extras enter only the per-plate totals (rows + absorbed fragments + extras), as 8.1 already says for the plate kcal. The rule itself is unchanged: the consensus is the median of the scorer's own `V_hat` column (and of `pred_mass_g` / the per-plate predicted total for mass and kcal), the error is the scorer's formula.

## 9. Pipeline runs on the repeats (started 2026-12-04 18:15 EST = 17:15 CST, after section 8 was committed; finished 22:56 EST = 21:56 CST; results are section 10)

* **Code identity.** Deployment `$S/valrep/pcode_cf1d6bec` (`git archive` of commit cf1d6bec, the data tree of the sealed deployment, the two documents SEAL.json hashes taken from the sealed commit c07844f3): both verify jobs (35750406 for rep2, 35750420 for rep3) printed `seal verified (810 files)` (`python -m eval.frozen_config verify`), so the frozen runner, scorer and `eval.famm_run` run unchanged. New wrapper files, copies of MAIN/valdev's `vfz_*` with the paths under `$S/valrep/pipe`: `scripts/bouchet/vrs_{deploy.sh,all.sh,cpu.sbatch,gpu.sbatch,py.sbatch,done.sh,fetch.sh}`.
* **What runs.** Only the arms that use the low-ring capture (section 8.5): CAP and FROZEN1 in the automatic order and their family-M versions, on rep2 (93 scenes, 371 scored GT items: `val_plates_rep2_ok.txt`) and rep3 (93 scenes, 372 items: `val_plates_rep3_ok.txt`); `valdev_prep check` (scan layout, 32 frames, per-frame GT masks, GT identical to the stock capture's, every item in the metadata) passed for both. T2 only (T0.txt holds the stock scans of the same scenes only because the scorer reads both lists). The existing capture's scores are MAIN/valdev's (`results/frozen/val`), not re-run.
* **Chain.** One chain per repeat, job-name prefix `vrs_`, roots `$S/valrep/pipe/rep2` and `rep3` (family M: `rep2_m`, `rep3_m`): verify, prep (CPU array 24), gpu_a (8B namer, SAM 3 dump), mid (lift-a, bundle, CAP), gpu_b (A5, pass-B dump), fin (FROZEN1), kfb (kcal fallback), score (`frozen_score rows`, development mode, no seal, `--variant iphone_v2`), collect (`eval.valdev_kcal`, per-item calorie inputs); after kfb family M: mprep, m, mprice, mscore, mcollect; the last job `vrs_done` writes `$S/valrep/pipe/DONE`. Every dependency is `afterok`.
* **GPU.** 8 GPU jobs (gpu_a, gpu_b, kfb, mprice per repeat), pinned to `gpu_h200`, the GPU type of the existing T2 capture's GPU stages (valdev: gpu_a 1 h 08 min, gpu_b 37 min, kfb 3 min on H200), `--nice=1000` behind every other track's jobs; plan about 4.1 GPU-h, budget 10 GPU-h (time limits sum to 9.0).
* **Same names, same prices.** The kcal fallback cache of each repeat root starts as a copy of the existing capture's (`$S/valdev/main/kcal_cache.json`, read-only access, its sha256 in `kcal_cache_seed.sha256`), so a name priced there is priced identically; a name new to a repeat is asked of the shipped LLM fallback in the kfb stage.


## 10. Results: the pipeline on the repeats and the consensus tables (2026-12-04)

**Provenance.** Every number below is produced by `pipeline/eval/valrep_consensus.py` (commit 63c138eb, committed together with its unit tests BEFORE it was run on any real row; B = 10 000; the scorer's `boot1` / `boot2` imported unchanged; after the first run had been read, ONE exploratory block was added to it, the tail statistics of the between-capture SD of section 10.5, commit 42799496, which changes no pre-declared number: the two `consensus.json` files differ only by the added keys) from committed row files: capture 1 = `results/frozen/val` (MAIN/valdev, commit a8683386; its scores were not re-run, and its 95-scene medians agree with docs/VAL_DEV_TABLE.md: FROZEN1 9.6 %, CAP 10.2 %, family M 10.0 % and 10.8 %), captures 2 and 3 = `results/valrep/pipe/rep{2,3}` and `rep{2,3}_m` (fetched by `scripts/bouchet/vrs_fetch.sh`). Outputs in `results/valrep/consensus/`: `consensus.md` (every table), `consensus.json` (every number, the 148 checks, the sha256 of the inputs), `consensus_items.csv` (1524 rows = 4 rows x 381 items: `V_hat` of each capture, the three errors, the consensus), `consensus_scenes.csv` (380 rows: per-plate kcal), `indep_check.txt`. Before any table was written the script asserted 148 checks: the list counts (92 scenes / 366 items, 94 / 377, 93 / 371, 93 / 372, 95 / 381), a row for every listed scene in every capture it is valid in (and none elsewhere), `V_g`, true mass, true kcal and `kcal_pop` identical across the three captures, both arms and both stage orders, the scorer's `ape` / `signed` equal to the recomputation from `V_hat` and `V_g` in all 12 (capture, arm, order) tables (1e-6), and the collector's volume, mass and per-plate columns equal to the scorer's rows and to their recomputation. `scripts/valrep_consensus_check.py` recomputes 23 volume numbers per row from the raw row files without importing the module (the middle value by `np.sort`; only the scorer's bootstrap is shared) and agrees with `consensus.json` for all four rows (`indep_check.txt`). Nothing here is a test result: the validation scenes are development data, the sealed run was not touched, no file of `results/confirm/sealed/SEAL.json` was edited.

### 10.1 Run accounting

The chain `vrs_` (section 9) was submitted 2026-12-04 18:15 EST and wrote its marker at 22:56 EST: `RESULT=ALL_COMPLETED jobs_not_completed=0`, all 213 sacct records COMPLETED (array tasks included; the 29 job ids of `chain_jobs.txt`, none resubmitted), no infrastructure failure. Both verify jobs printed `seal verified (810 files)`. GPU: 8 jobs (gpu_a, gpu_b, kfb, mprice for each repeat), all on `gpu_h200`, **3.11 GPU-hours** (GPUs x elapsed, sacct: gpu_a 0.98 + 1.50, gpu_b 0.29 + 0.21, kfb 0.04 + 0.03, mprice 0.05 + 0.02), plan 4.1, budget 10. **Crash rows: 0** in all four repeat roots (`rows_scenes.csv`: every scene `ok`, `crash_rows.csv` header only) and 0 in the existing capture (both orders); no `FAIL` line in any gpu, kfb, mid, fin, m or mprice log. Items missed (V_hat = 0; kept in every table): automatic order CAP rep2 2 of 371, family M CAP rep2 2 of 371, family M FROZEN1 rep3 1 of 372, every other (root, arm) 0, the existing capture 0 of 381 in all four rows. Runs flagged `partial` by the collector (at least one item without a kcal value; not a crash) are listed per root in `consensus.md` section 6. The 4 of 190 repeats that failed the QA (E2_near_plane) are not pipeline crashes: they were excluded before the pipeline and define the lists (section 3).

### 10.2 Each capture alone, on the 92 scenes with three valid captures (366 items, the same items in every column)

Median per-item volume APE, % [95 % scene-clustered interval]:

| row | capture 1 (existing) | capture 2 (rep2) | capture 3 (rep3) | consensus (median of three) |
|---|---|---|---|---|
| FROZEN1, automatic order | 9.32 [8.03, 10.38] | 9.52 [8.62, 11.13] | 9.46 [8.33, 10.64] | 8.55 [7.37, 9.37] |
| CAP, automatic order | 9.96 [8.74, 11.39] | 10.55 [9.29, 12.85] | 10.09 [8.92, 11.74] | 9.35 [8.33, 10.64] |
| FROZEN1, masks first (family M) | 9.57 [7.99, 10.98] | 10.58 [9.10, 12.92] | 9.15 [8.33, 10.19] | 8.56 [7.72, 9.92] |
| CAP, masks first (family M) | 10.29 [8.72, 11.58] | 11.58 [9.62, 13.86] | 10.08 [8.75, 11.69] | 9.17 [8.01, 10.77] |

The scan-to-scan range of the single-capture median: FROZEN1 automatic 9.32 to 9.52; CAP automatic 9.96 to 10.55; FROZEN1 masks first 9.15 to 10.58; CAP masks first 10.08 to 11.58. The consensus is below each of the three single captures in every row.

Median signed per-item error, % (100 (V_hat / V_g - 1); a miss counts as -100), before (each capture) and after (consensus):

| row | capture 1 | capture 2 | capture 3 | consensus |
|---|---|---|---|---|
| FROZEN1, automatic order | +0.88 | +1.23 | +2.43 | +2.32 |
| CAP, automatic order | +0.27 | -0.34 | +1.41 | +1.34 |
| FROZEN1, masks first (family M) | +0.51 | +0.73 | +1.54 | +1.19 |
| CAP, masks first (family M) | -0.43 | -0.48 | +0.35 | -0.05 |

FROZEN1, automatic order: existing capture +0.88 %, consensus +2.32 % (consensus interval [0.45, 4.46]; the existing capture's own interval [-1.82, 2.84]): the consensus does not remove the small common over-estimate; it moves it by +1.4 points.

### 10.3 Primary comparison and the 10 % question (8.2, 8.3)

FROZEN1 (P8a + A1 + A5), automatic order, per-item volume APE, 366 items of 92 scenes, the same items in both columns; statistic: median over items; contrast = consensus minus existing capture (negative = better), `boot2`:

|  | median APE, % [95 % scene-clustered interval] |
|---|---|
| existing capture alone (capture 1) | 9.32 [8.03, 10.38] |
| three-capture consensus (median of three) | 8.55 [7.37, 9.37] |
| difference, consensus minus existing | -0.77 [-1.66, +0.04], p = 0.0680 |

Median of the item differences +0.000; items improved 134 (36.6 %), worse 101 (27.6 %), tied 131 (35.8 %; tied = the existing capture is the middle value, so the consensus equals it).

**Answer in the words declared in 8.3: yes.** The three-capture consensus median APE (8.55 %) is below 10.0 % and the upper limit of its scene-clustered 95 % interval (9.37 %) is below 10.0 % too. As 8.3 requires it is also stated that **the single capture is already below 10 % on these items in the point estimate** (9.32 %; its own interval [8.03, 10.38] reaches above 10 %, so the same words applied to the existing-capture column would read "below in the point estimate only"), so the answer is then the paired contrast: **-0.77 points [-1.66, +0.04], p = 0.0680**. The consensus lowers the median error by 0.77 points, about the size the design study's arithmetic predicted (10.0 % to 9.1 %, the "Why" paragraph at the top), but the interval includes zero (upper limit +0.04): at the 95 % level the data do not establish a gain over a single capture, and they do not rule one out. All three single captures (9.32, 9.52, 9.46 %) lie above the consensus.

The 8.3 words applied to the four rows of 8.4 d (only the first row is the pre-declared question):

| row | existing alone | consensus | difference [95 % interval] | reading (8.3 words) |
|---|---|---|---|---|
| FROZEN1, automatic order | 9.32 [8.03, 10.38] | 8.55 [7.37, 9.37] | -0.77 [-1.66, +0.04], p = 0.0680 | yes |
| CAP, automatic order | 9.96 [8.74, 11.39] | 9.35 [8.33, 10.64] | -0.61 [-1.57, +0.06], p = 0.0800 | below in the point estimate only |
| FROZEN1, masks first (family M) | 9.57 [7.99, 10.98] | 8.56 [7.72, 9.92] | -1.01 [-2.08, +0.21], p = 0.1328 | yes |
| CAP, masks first (family M) | 10.29 [8.72, 11.58] | 9.17 [8.01, 10.77] | -1.12 [-2.07, -0.05], p = 0.0384 | below in the point estimate only |

### 10.4 Secondary comparisons (8.4 a to d), each against the existing capture alone on the same units; unadjusted

Difference of medians, consensus minus existing, in points [95 % scene-clustered interval] (negative = the consensus is better). Columns: the pre-declared consensus (median of three), (a) mean of three, (b) mean of existing + rep2, mean of existing + rep3, all valid captures on the 94 scenes (median of three, mean of two). Units: volume 366 items / 92 scenes (94-scene column 377 / 94); mass 211 items / 52 plates (222 / 54); kcal 52 plates (54). Full tables with the single-column intervals, p-values and shares: `consensus.md`.

Per-item volume APE:

| row | median of three | (a) mean of three | (b) existing + rep2 | (b) existing + rep3 | (b) all valid, 94 scenes |
|---|---|---|---|---|---|
| FROZEN1, automatic order | -0.77 [-1.66, +0.04] | -1.57 [-2.51, -0.52] | -0.82 [-1.74, +0.24] | -0.84 [-1.82, +0.24] | -0.82 [-1.74, -0.02] |
| CAP, automatic order | -0.61 [-1.57, +0.06] | -1.45 [-2.29, -0.05] | -0.56 [-1.52, +0.53] | -0.60 [-1.73, +0.38] | -0.79 [-1.71, +0.00] |
| FROZEN1, masks first (family M) | -1.01 [-2.08, +0.21] | -0.62 [-1.91, +0.71] | -0.23 [-1.35, +1.33] | -0.43 [-1.50, +0.96] | -1.01 [-2.13, +0.09] |
| CAP, masks first (family M) | -1.12 [-2.07, -0.05] | -0.79 [-1.80, +0.75] | -0.04 [-1.39, +1.17] | -0.13 [-1.38, +1.21] | -1.52 [-2.11, -0.17] |

Per-item mass APE (items of kcal_pop plates):

| row | median of three | (a) mean of three | (b) existing + rep2 | (b) existing + rep3 | (b) all valid, 94 scenes |
|---|---|---|---|---|---|
| FROZEN1, automatic order | +0.26 [-1.89, +2.18] | +0.58 [-1.38, +2.75] | +0.12 [-2.29, +2.37] | +1.26 [-1.06, +3.35] | +0.13 [-1.99, +1.92] |
| CAP, automatic order | -1.41 [-4.10, +1.34] | -2.46 [-6.02, +0.59] | -3.73 [-7.10, -0.45] | -1.67 [-4.88, +1.61] | -1.63 [-4.00, +1.16] |
| FROZEN1, masks first (family M) | -0.12 [-3.22, +2.29] | +1.16 [-1.86, +3.07] | +1.18 [-2.72, +2.83] | +1.62 [-1.48, +2.79] | -0.66 [-3.27, +1.79] |
| CAP, masks first (family M) | -2.96 [-6.50, +1.22] | -4.56 [-7.72, -0.17] | -5.15 [-7.17, +0.46] | -2.54 [-5.79, +1.31] | -2.47 [-6.36, +1.14] |

Per-plate kcal APE (kcal_pop plates):

| row | median of three | (a) mean of three | (b) existing + rep2 | (b) existing + rep3 | (b) all valid, 94 scenes |
|---|---|---|---|---|---|
| FROZEN1, automatic order | +1.83 [-5.58, +8.87] | +4.93 [-9.53, +9.57] | +3.40 [-6.03, +7.04] | +4.36 [-6.54, +8.06] | +1.39 [-5.72, +7.21] |
| CAP, automatic order | -0.71 [-9.57, +1.97] | -5.00 [-13.77, -0.69] | -5.03 [-15.48, +1.78] | -2.04 [-11.15, +2.37] | -0.71 [-9.71, +2.07] |
| FROZEN1, masks first (family M) | -1.29 [-8.65, +6.25] | +1.19 [-9.06, +7.88] | +2.05 [-5.64, +6.15] | +2.69 [-7.25, +6.93] | -2.22 [-8.10, +4.94] |
| CAP, masks first (family M) | -1.39 [-10.50, +1.54] | -2.31 [-16.90, +0.35] | -3.46 [-16.06, +2.43] | -2.42 [-12.09, +1.94] | -1.39 [-10.58, +1.63] |

One line each. **(a) Mean instead of median:** for FROZEN1 in the automatic order the mean of the three captures reaches 7.76 [6.61, 8.91] % (-1.57 [-2.51, -0.52], p = 0.0024), more than the median of three; CAP in the automatic order -1.45 [-2.29, -0.05]; with the masks first the mean gains less than the median (FROZEN1 -0.62 [-1.91, +0.71], CAP -0.79 [-1.80, +0.75]), so neither statistic wins in every row. **(b) Two captures:** FROZEN1 in the automatic order, the mean of existing + rep2 gives -0.82 [-1.74, +0.24] and of existing + rep3 -0.84 [-1.82, +0.24], as much at the point estimate as the median of three (-0.77); the consensus of what exists on the 94 scenes (median of three, mean of two) gives 8.55 [7.50, 9.37] % against 9.38 [8.16, 10.46] % for the existing capture, -0.82 [-1.74, -0.02], p = 0.0438. **(c) Mass and per-plate kcal:** no gain for FROZEN1 (mass +0.26 [-1.89, +2.18], plate kcal +1.83 [-5.58, +8.87]); CAP moves by -1.41 (mass) and -0.71 (kcal), inside its intervals. The FROZEN1 medians stay at 19.44 % (item mass) and 28.15 % (plate kcal) with median signed errors of -18.3 % and -24.9 % (existing capture -17.3 % and -23.2 %): a large under-estimate that the three captures share and that averaging volumes cannot remove (where it sits: docs/VAL_DEV_TABLE.md section 2.3; not examined here). **(d) CAP and family M:** in all four volume rows the consensus is lower than the existing capture (FROZEN1 automatic -0.77, CAP automatic -0.61, FROZEN1 masks first -1.01, CAP masks first -1.12 points); in the median-of-three column only CAP with the masks first has an interval away from zero (upper limit -0.05). Of the 60 paired intervals of 8.2 and 8.4 (4 rows x 5 consensus variants x 3 metrics) 8 exclude zero, all of them on the side of the consensus being better (5 volume, 2 mass, 1 kcal) and 0 on the other side; the intervals are unadjusted and the contrasts share their items, so the tally describes the tables and tests nothing.

### 10.5 Descriptive (8.4 e): the same item across the three captures

Correlation of the signed per-item volume errors between the captures (Pearson r, 366 items):

| row | r(1,2) | r(1,3) | r(2,3) |
|---|---|---|---|
| FROZEN1, automatic order | 0.40 | 0.45 | 0.25 |
| CAP, automatic order | 0.50 | 0.57 | 0.34 |
| FROZEN1, masks first (family M) | 0.24 | 0.31 | 0.20 |
| CAP, masks first (family M) | 0.37 | 0.47 | 0.33 |

Between-capture spread of an item's volume. Definition (fixed in `eval.valrep_consensus` before any number was seen): the sample standard deviation (ddof 1) of the item's three `V_hat`, as a percentage of its true volume `V_g` (= the standard deviation of its signed error across the scans); a miss counts as `V_hat` = 0. Median over the 366 items, pooled RMS over items (the square root of the mean within-item variance, the repeatability standard deviation), mean over items, and the absolute standard deviation in ml:

| row | median item SD, % of V_g | pooled RMS SD, % of V_g | mean item SD, % of V_g | median item SD, ml | pooled RMS SD, ml |
|---|---|---|---|---|---|
| FROZEN1, automatic order | 5.31 | 15.56 | 9.24 | 1.96 | 8.23 |
| CAP, automatic order | 5.63 | 17.11 | 10.16 | 2.14 | 9.22 |
| FROZEN1, masks first (family M) | 5.96 | 19.96 | 11.84 | 2.33 | 10.03 |
| CAP, masks first (family M) | 6.38 | 19.86 | 11.93 | 2.41 | 10.63 |

The tail of the per-item SD (exploratory block, added after the first run; % of V_g):

| row | p50 | p75 | p90 | p95 | max | items over 10 / 20 / 30 / 50 % | share of the total variance from the top 5 % of items, % |
|---|---|---|---|---|---|---|---|
| FROZEN1, automatic order | 5.3 | 10.6 | 21.3 | 29.6 | 104.2 | 103 / 41 / 17 / 7 | 65.0 |
| CAP, automatic order | 5.6 | 11.3 | 24.2 | 35.1 | 104.2 | 110 / 51 / 22 / 10 | 64.4 |
| FROZEN1, masks first (family M) | 6.0 | 13.2 | 35.0 | 47.9 | 104.8 | 125 / 62 / 40 / 15 | 55.7 |
| CAP, masks first (family M) | 6.4 | 13.3 | 30.8 | 48.6 | 104.8 | 126 / 67 / 39 / 16 | 56.4 |

**For the real-session sizing: the between-scan standard deviation of an item's volume** is, for the frozen configuration (FROZEN1), 5.31 % of the item's volume for the median item and 15.56 % pooled (RMS) in the automatic order, 5.96 % and 19.96 % with the masks first (CAP: 5.63 % and 17.11 %, 6.38 % and 19.86 %). The distribution is heavy-tailed: p90 21.3 % (automatic) and 35.0 % (masks first), 41 and 62 of 366 items vary by more than 20 % between scans, and the top 5 % of the items carry 65.0 % and 55.7 % of the total between-scan variance. A sizing therefore has to choose: the median SD describes the typical item, the pooled RMS (what variance arithmetic uses) is set by the tail; which items vary and why is not analysed here (`consensus_items.csv` has the `V_hat` of each capture per item). (For three values the median of the sample SD is about 0.83 of the true SD for Gaussian scatter, sqrt(ln 2); the RMS has no such bias.) For comparison the single-capture median error is 9.32 % (automatic order). The signed errors of two captures correlate at r = 0.25 to 0.45 (automatic order; 0.20 to 0.31 with the masks first), not 0: part of each item's error is shared by the captures and a consensus cannot remove it.

### 10.6 Exploratory (not pre-declared)

Spearman rank correlations of the signed errors are higher than the Pearson ones (0.55 / 0.56 / 0.54 for FROZEN1 in the automatic order), which suggests that the extreme errors are less shared than the bulk. Mean signed error of FROZEN1 (automatic order), existing capture to consensus: +2.63 % to +3.76 %. The existing capture on all 95 scenes (381 items), the numbers of docs/VAL_DEV_TABLE.md: FROZEN1 9.62 %, CAP 10.23 %, family M 9.97 % and 10.83 %. Items found in all three captures: FROZEN1 automatic 366 of 366, so the spread above is unchanged by that restriction (`consensus.md` section 7). The tail statistics of 10.5 are the other exploratory block.

### 10.7 Reading limits and what is not verified

* Fixed in 8.4 and unchanged: the repeats share the scene, the device and the person's scan-wide habits by design (1.2, 1.3), so the gain measured here is the one the modelled independent sources (pose drift, per-frame sensor noise, hand-held path, exposure) allow; it says nothing about error sources the simulator does not contain, and a consensus cannot remove an error that all captures share. These are simulated scans.
* The unit of the consensus is a scored ground-truth item: the scorer matches each capture's predicted items to the ground-truth items (`gid`) by ground-truth overlap, so the consensus here is formed over oracle-matched items. A real session has no `gid`: the predicted items of three scans of one plate must be matched to each other first (by name and position), and the errors of that step are not measured here.
* Three captures only; no result for four or more. Scene-clustered intervals on 92 scenes of five food families (a family-clustered interval was not computed: five clusters). The secondary rows are descriptions, unadjusted for their number; only section 10.3 answers the pre-declared question.
* Capture 1's rows are MAIN/valdev's committed files (not re-run here; checked against docs/VAL_DEV_TABLE.md's 95-scene medians and by the script's consistency checks). The repeat chain's code identity (`seal verified (810 files)`, deployment cf1d6bec) is read from the job logs; the sealed hashes were not re-derived here.
* Render GPUs differ between captures in part of the scenes (section 7); the pipeline GPU stages of all three captures ran on H200. Whether render-GPU differences enter the spread was not examined.
* Development data, not sealed: no number here is a test result, and the sealed CONFIRM run is a different set.
