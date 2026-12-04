# VAL repeat captures: two more low-ring (T2) captures of each of the 95 validation plate scenes

Status (2026-12-04): section 1 (the definition of a repeat scan) was written and committed BEFORE any repeat was rendered (the commit that introduces this file contains no render, no result and no GPU job); sections 2 and later
are appended after the validation and the production run and never edit section 1 (changes get a dated amendment at the end of section 1). Section 2 (validation on two scenes) is written; sections 3-4 (production counts, failures, capture-pair statistics) are
filled when the production run has finished (`/home/nate/data/foodseg_main/valrep/STATUS.md` says what is left); sections 5-7 are complete. Track MAIN/valrep. **Generation and automatic QA only: no pipeline arm is run
on these scans, no accuracy number exists.** Plates only (owner's rule). Simulated scans only (BlenderProc renders of MetaFood3D meshes, LiDAR profile `iphone_v2`). The validation scenes are NOT sealed (development set);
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

PENDING_VALIDATION_SECTION

## 3. Production run: counts, failures, lists

PENDING_PRODUCTION_SECTION

## 4. How the repeats differ from the existing T2 captures (all scenes)

PENDING_PAIR_SECTION

## 5. What a later agent must run to score the pipeline on the repeats

**Roots (cluster, `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`).** Capture 1 = the existing T2 capture `$S/valcap/T2/{specs,scans}/<sid>` (already scored by MAIN/valdev, `results/frozen/val/`); capture 2 = `$S/valrep/rep2/{specs,scans}/<sid>`; capture 3 =
`$S/valrep/rep3/{specs,scans}/<sid>` (same layout as the existing T2 scans: 32 frames, generator sensor `iphone_v2`, `gt/` with masks, clean depth and labelled points, `raw/<sid>` kept, no sensor variants); the stock 24-frame capture is `$S/nightgen2/gen/scans/<sid>` (read-only).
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
# deploy a COMMITTED state (from the repo root of the worktree; prints $S/valrep/code_<sha8>); the renders of the validation used code_8f887579, the production controller code_d323e8d3 (the render path is identical)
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
export CODE=$S/valrep/code_<sha8> INTERVAL=180 THROTTLE_MAX=12 GPU_H_BUDGET=45; sbatch --export=ALL $CODE/scripts/bouchet/vrep_ctl.sh          # DRY=1: one logged cycle, nothing changed
bash scripts/tools/cluster_wait.sh --prefix vrep_ --marker $S/valrep/ctl/DONE          # ONE background command; exit 4 = re-issue the same command
# the post chain by hand (login node, bash only), e.g. after a controller timeout:
NORENDER=1 NSHARD=8 bash $CODE/scripts/bouchet/vrep_chain.sh          # qagate array -> qa -> lists -> e2cause -> finalize
# stages one by one (env CODE, OUT, STAGE): dry | drycheck | qagate (--array, SHARDS=N) | qa | lists | e2cause | readiness | finalize | validate | valreport
# copy the small result files into the repo (explicit paths when committing)
bash scripts/bouchet/vrep_fetch.sh
# space: du -sh $S/valrep/rep2/scans $S/valrep/rep2/raw ...; the raw frames (about 0.35 GB per scene) are only needed to re-finalize / make sensor variants and can be deleted with
#   rm -rf $S/valrep/rep2/raw $S/valrep/rep3/raw        (nothing reads them; a new sensor variant then needs a re-render)
```
Where things are on the cluster: captures `$S/valrep/rep{2,3}/{specs,scans,raw}/<sid>`, QA `$S/valrep/qa/rep{2,3}/<sid>.json` and `$S/valrep/qa_gate/rep{2,3}/`, lists `$S/valrep/lists/`, dry run `$S/valrep/dry`, validation `$S/valrep/valcheck` (control scans) and `$S/valrep/valdir`, controller log `$S/valrep/ctl/ctl.log`, render account `$S/valrep/state/render_times.tsv`, code `$S/valrep/code_<sha8>`, STATUS `$S/valrep/STATUS.md`.

## 7. Not verified / limits

* No pipeline arm was run on the repeats: no segmentation, volume, naming or correction number exists for them; whether the repeats make the per-item errors as independent as the variance arithmetic assumes is exactly what the scoring track measures.
* The repeats hold the device and the scan-wide habits of the person by design (1.2, 1.3); real repeats vary in those too. Nothing in the data says how much; the construction is the conservative one for the consensus question and says nothing about real LiDAR, tracker or segmentation behaviour.
* The Cycles seed is not exposed by the sealed `render.py`: the Monte Carlo noise of a frame is decorrelated between captures only through the different camera poses.
* Render GPU differs between captures in part of the scenes (the existing T2 and stock captures were rendered on H100 and RTX PRO 6000; the repeats on whatever the queue gave); whether RGB differences depend on the GPU pair was not examined (as in docs/VAL_CAPTURE.md section 3).
* The E2 failures of the repeats are a function of the new camera paths (section 3); the lists are conditional on a clear path in every capture they name. Failing repeats were not redrawn.
* Scratch is purged after 30 days (about 2027-01-03).
