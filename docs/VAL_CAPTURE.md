# VAL capture: the low-ring (T2) second capture of the 107 accepted plate scenes of the nightgen2 VALIDATION set

Status: written 2026-12-04 by track MAIN/valcap (finished; capture, automatic QA, lists, E2 cause analysis; **no pipeline arm was run on these scenes**, no accuracy number exists). Plates only (owner's rule). Simulated scans only
(BlenderProc renders of MetaFood3D meshes, LiDAR profile `iphone_v2`). The validation scenes are NOT sealed: they are the development set for the next round of work, so (unlike the sealed CONFIRM capture, docs/CONFIRM_CAPTURE.md)
they may be looked at, and section 5 does look at them.

Code (all NEW files, nothing listed under `files` in `results/confirm/sealed/SEAL.json` was edited; checked programmatically before every commit): `pipeline/eval/valcap.py` (thin wrapper over the unchanged `eval.confirmcap`),
`pipeline/tools/valcap_{e2cause,e2report,finalize,scene_table}.py`, `scripts/bouchet/valcap_{deploy.sh,render.sbatch,cpu.sbatch,chain.sh,ctl.sh}`, tests `pipeline/tests/test_valcap.py` (14). Deployed to `$S/valcap/code_4f0a0a62`
(earlier code dirs `code_c4d456bd`, `code_66ecae75` produced the capture itself; the later commit only added the object-level report). Outputs: cluster `$S/valcap`, repo `results/valcap/`, STATUS `/home/nate/data/foodseg_main/valcap/STATUS.md` (copy `$S/valcap/STATUS.md`).

## 0. Result in numbers

| | scenes |
|---|---|
| accepted plate val scenes in the nightgen2 manifest (`set == val`, `container.kind == plate`) | **107** (recipe v1 54, v2 53; strata mixed 28, duplicates 27, lookalike 26, sparse 26; crowded 81, sparse 26) |
| T2 renders (stock 24 frames + 8 low frames = 32) | 107, all first-attempt successes, 0 dead, 0 retries |
| stock capture passes QA | 107 |
| T2 capture passes QA | 95 |
| **both captures pass every gate = `results/valcap/val_plates_both.txt`** | **95** (v1 50, v2 45) |
| failed | **12** (11.2 %), all **E2_near_plane only** (v1 4 of 54 = 7.4 %, v2 8 of 53 = 15.1 %); no other gate failed in any scene |
| bit-identical identity checks / round-off only | 80 / 15 (the 15 are all recipe v2; in the list under the round-off tolerance, `val_plates_strict.txt` = the 80) |
| sensor variants `lidar_v3b` nominal and high | stock and T2 exist for all 107 scenes (95 of 95 listed scenes, `lidar_params` of stock and T2 equal in all 95) |
| family status of the 95 | all `seen_only` (the val split has 5 families, none fresh): 381 items, 0 in fresh held-out families; families Falafel 95, Kiwi 91, Tomato+Tomato_slice 88, Crab cake 78, Yeast_bread 29 items |
| per-scene metadata for the sensitivity splits (listed scenes) | any `mass_suspect` item in 40 scenes (46 items), any mesh from the old 51-mesh pool in 58 scenes (86 items) |

GPU: 13.03 GPU-h (sum of the 12 render tasks' elapsed time, sacct; the per-render seconds add up to 12.99 GPU-h), of the 35 GPU-h budget. Wall clock 1 h 34 min for the T2 renders (2026-12-04 10:56-12:30 EST = 09:56-11:30 CST;
cluster clock EST = CST + 1 h), controller `COMPLETE` at 12:43 EST (11:43 CST). Render GPU: RTX PRO 6000 Blackwell 71 scenes (mean 367 s), H100 36 scenes (mean 575 s); median 403 s, range 286-1050 s per scene.

**Lists a later agent should use:** `results/valcap/val_plates_both.txt` (95 scene ids, one per line; cluster copy `$S/valcap/lists/`). For all 107 scenes with the offending low frame(s) of the 12 failed scenes dropped: `val_plates_e2only.txt`
(`scene<TAB>frame,frame`, 0-based positions in the 32-frame T2 scan, only low frames 24-31, the sealed run's format) on top of the 95. Per-scene metadata and per-scene QA classes: `valcap_summary.json`, `scene_table.tsv`.

## 1. What was rendered and how

For each of the 107 scenes: arm T2 of docs/LOW_RING.md section 0.3: the stock 24 frames (unchanged, in order) + 8 frames at about 20 deg elevation appended, rendered from the SETTLED stock spec (`$S/nightgen2/gen/specs/<sid>/spec.json`, physics not re-run), 128 spp,
1920 x 1440, `iphone_v2`, the stock finalize seed, raw render-resolution frames kept until the sensor variants existed (then deleted). It is exactly the CONFIRM chain (docs/CONFIRM_CAPTURE.md sections 1-3) with a different selection and output root.

**Nothing was missing in nightgen2.** For all 107 scenes the settled spec, the stock scan, the kept raw frames (24 of 24 per scene) and the stock `v3b_nom` / `v3b_high` variants exist, so no generation-only fallback was needed. The scene selection by the manifest rule (`status accepted`, `set val`, `container.kind plate`,
highest attempt) and the generation chain's own list `$S/nightgen2/lists/val_plate_accepted.txt` are the same 107 scenes (cross-check in the summary: 0 on either side only). One recipe-v2 scene (s993225) is a retry (attempt 1, seed 1994); its stock `gt.json` carries seed 1994, so the pre-render check
(`check_row_vs_stock`) passed; neither of the two data inconsistencies that killed two CONFIRM scenes occurs in the val set.

**What the new code does** (`eval.valcap`; `eval.confirmcap`, `synth.lowring_batch` and the worker commands are imported unchanged):
* `accepted_plate_val` replaces `accepted_plate_confirm` for the duration of a command (`patched()`, restored afterwards: importing the module changes nothing). It refuses any CONFIRM scene id and any val row outside the val id range. The manifest it reads is a val-only snapshot
  (`$S/valcap/manifest_val.jsonl`, 107 rows, sha256 `1f0ae5a637c2b3217e74d49bcc63727e535578bffe24150dca30493f43c005c5`, made with `grep '"set": "val"'`): no CONFIRM row was copied or loaded.
* `claim` adds the plate check of the stock `gt.json` for every set (confirmcap runs it for `set == confirm` only). Worker and CPU scripts refuse an output root outside `$S/valcap` and a scene id outside s992xxx / s993xxx.
* `lists`, `e2only` write under val names (`val_plates_both.txt`, `val_plates_strict.txt`, `valcap_summary.{json,md}`, `val_plates_e2only.{txt,json}`); `e2cause` / `e2report` are new (section 5); `finalize` checks the final files and writes `lists/FINAL_OK`.
* Identity checks use the round-off tolerance of the sealed list: relative 1e-12, absolute 1e-12 (amendment B19 of docs/CONFIRM_PREREG.md; `--identity-tol-rel / --identity-tol-abs`, `IDTOL=1e-12:1e-12` in the sbatch); every QA record carries the tolerance and `identity_exact`. All other gates are the fixed gates of docs/CONFIRM_CAPTURE.md section 3, unchanged.
* One unattended controller job (`vcap_ctl`, `scripts/bouchet/valcap_ctl.sh`, model `confirmcap_ctl.sh`): render array (`vcap_render`, `--nice=200`, 12 tasks, throttle 12), one variants -> QA -> lists chain at a time (intermediate and final), retry of an infrastructure death once, GPU-hour account
  (cancel at 33 GPU-h), and the priority rule for the sealed run: while a `frz_` GPU job (gpu_a / gpu_b / kfb) was pending for any reason but its dependency the throttle drops to 3 after 2 min and the workers leave after their current scene after 25 min (`state/YIELD`). **No `frz_` GPU job ever waited during
  the capture (controller log: `frz waiting 0` in every cycle), so neither rule fired.**

**Checks run (none is a pipeline arm):** unit tests (`test_valcap.py` 14, `test_confirmcap.py`, `test_lowring.py` 18, all pass; the `eval.confirmcap` behaviour is asserted unchanged after the patch is removed); CPU replay of all 107 scenes (`synth.batch --settle-only`, the sampler replay plus every equality check of `lowring_batch`): 107 ok, 0 FAIL;
the first 8 captures were QA'd and their variants made while the rest rendered (all pass); `finalize` (`FINAL_OK`: lists are subsets of the accepted scenes, strict <= both, E2-only <= failures, no CONFIRM id, chain list agrees, join check ok, variants complete with equal `lidar_params`, E2 cause analysis covers exactly the E2-failed scenes).

## 2. Failures, with the reason (all 12)

All 12 fail only `synth.qa_gate` E2_near_plane on the T2 capture (a frame whose smallest noise-free depth is below 0.06 m); the stock capture passes in all 107 and no stock frame comes closer than 0.10 m to anything. Offending frames (`val_plates_e2only.txt`, 0-based position in the 32-frame scan; minimum noise-free depth in m):

| scene | recipe | low frame(s) | min depth (m) | | scene | recipe | low frame(s) | min depth (m) |
|---|---|---|---|---|---|---|---|---|
| s992224 | v1 | 27 | 0.0447 | | s993218 | v2 | 25 | 0.0595 |
| s992227 | v1 | 24 | 0.0508 | | s993230 | v2 | 25 | 0.0329 |
| s992252 | v1 | 24 | 0.0335 | | s993232 | v2 | 24 | 0.0325 |
| s992253 | v1 | 25, 28 | 0.0471, 0.0548 | | s993233 | v2 | 25 | 0.0446 |
| s993202 | v2 | 28 | 0.0535 | | s993242 | v2 | 24 | 0.0552 |
| s993203 | v2 | 26 | 0.0428 | | s993250 | v2 | 24 | 0.0524 |

Every scene has a verdict (no pending, no dead). The gate's scene minimum equals the per-frame minima in all 12 (`val_plates_e2only.json`: `gate_min_mismatch` empty), every one has at least one offending LOW frame and none an offending shared frame. Failure rate 12 of 107 (11.2 %); the chain's E2 rate on the sealed CONFIRM set under the same tolerance was 23 of 310 (7.4 %: 22 E2-only + 1 E2 plus F3; docs/CONFIRM_CAPTURE.md 6.7).
The "roughly 20 %" quoted for CONFIRM (62 of 310) included 37 round-off and 2 dead scenes that do not occur here. Whether 11.2 % and 7.4 % differ beyond sampling noise was not tested. By stratum: lookalike 5 of 26, mixed 3 of 28, sparse 2 of 26, duplicates 2 of 27; by item count 2-7: 1 of 6, 3 of 27, 3 of 42, 3 of 24, 1 of 5, 1 of 3 (no trend; `valcap_summary.md`).
As in the CONFIRM set the list is conditional on a clear low-ring path: scenes with something close to the low camera path are under-represented in `val_plates_both.txt` (the 12 are not random, section 5).

## 3. Capture pair (stock vs T2, shared 24 frames; the 95 listed scenes; `valcap_summary.md`)

Same properties as docs/CONFIRM_CAPTURE.md section 5 and the same direction: scene-mean luminance ratio T2 / stock median 1.038 (min 0.983, max 1.138); noisy-depth pixels differing by more than 0.1 mm median 0.467 (independent noise draws); confidence pixels differing median 0.010; RGB mean absolute difference median 5.3 grey levels;
simulated pose drift per scan (median) stock 13.9 mm / 1.87 deg, T2 15.9 mm / 2.40 deg. Clean depth and masks of the shared frames agree (worst per-frame share of clean-depth pixels off by more than 1 mm: median 0, max 2.0e-05; instance-mask pixels that differ: median 1, max 3; the sanity gate passed in all 107). Render GPU differs between captures in part of the scenes: stock H100 81 / RTX PRO 6000 26 (manifest `gen.gpu`),
T2 RTX PRO 6000 71 / H100 36; whether the RGB differences depend on the GPU pair was not examined.

## 4. Sensor variants

`$S/valcap/var/{v3b_nom,v3b_high}/{stock,T2}/<sid>`: 107 scenes each (stock variants are symlinks to the generation chain's own `$S/nightgen2/var`, read-only; T2 variants were made from the kept raw frames with `eval.lidarsim_refinalize`, seed 0, then the T2 raw frames were deleted: the capture cannot be re-varianted without a re-render).
The persistent-bias field and amplitude of stock and T2 variants are identical (`lidar_params` equal in all 95 listed scenes; the 12 failed scenes also have all four variants).

## 5. What the low camera came close to (E2_near_plane), from the scene spec, the labelled GT points and the camera path

**Method** (`pipeline/tools/valcap_e2cause.py`, `valcap_e2report.py`; output `e2_causes.{json,md}`, `e2_report.{json,md}`). For every frame of every T2 scan whose smallest noise-free depth is below the warn threshold (0.10 m; fail < 0.06 m) the pixel(s) at the minimum are back-projected with the SPEC's own (ground-truth) camera pose
and classified with the scene's labelled ground-truth surface samples (`gt/points.npz`: food item id, 252 table, 253 table object / distractor, 254 dish); a point far from every sample is a table or mat point by its height. Back-projection check (s992200): median distance of a depth pixel to the nearest GT sample 0.7 mm.
Independent check from the camera path alone: the nearest labelled GT sample to the camera centre is a table object in all 13 offending frames. Then a look at the 12 deciding frames (`results/valcap/e2_sheet.jpg`, ring at the closest pixel): every one shows a mug, glass, bottle or shaker beside the camera at the frame border; the food and the plate are in the clear.

**Cause of the 12 failing scenes (13 offending frames): a table object (distractor) in 12 of 12 scenes, 13 of 13 frames; never a food item, the dish (rim or well) or the table itself.** The classified pixels of each frame are at least 99.4 % that object. By object: mug 5 scenes, drinking glass 5 (s992227, s992253 frame 28, s993202, s993230, s993250), bottle 2, salt shaker 1 (s992253 has two objects: a mug on frame 25 and a glass on frame 28).
All are tall objects (highest surface sample 7.7-12.3 cm; the two bottles 24.3 and 24.6 cm). **No flat distractor (fork, knife, spoon, napkin, phone, board, chopsticks, second plate) ever tripped the gate** (55 flat objects in 107 scenes), and no scene without a tall object failed:

| scenes by number of tall (>= 5 cm) table objects | 0 | 1 | 2 or more |
|---|---|---|---|
| scenes | 78 | 19 | 10 |
| E2-failed | 0 | 8 | 4 |

(by number of any distractor: 0 of 57 scenes with none failed, 2 of 19 with one, 6 of 18 with two, 4 of 13 with three). Table objects by kind (`e2_report.md`): mug 12 objects (5 decided a failure), glass 11 (5), bottle 9 (2), shaker 7 (1); every one of these 39 tall objects stands 0.20-0.40 m from the plate centre.

**Geometry of the encounter.** The 8 low camera centres of the 107 scenes lie 0.257-0.414 m from the plate axis (median 0.313) and 0.082-0.189 m above the table (median 0.123): the same height as the rim of a mug or glass. Of the 39 tall objects 36 come within 10 cm (3-D) of some low camera centre; 13 of them decided a failure (closest 3-D approach 3.3-6.4 cm,
median 5.3 cm; camera height minus object top median +1 cm, range -13 cm (bottles) to +4 cm). In all 13 frames the closest point lies on the border of the depth map (leftmost / rightmost column or bottom row), 4-9 deg of azimuth about the plate axis from the camera and 2.4-5.6 cm inside the camera's radius: the object stands on or next to the circle the low camera travels, a few cm ahead and to the side of it.
The failures sit in the first low frames (24: 5, 25: 4, 26: 1, 27: 1, 28: 2; none in 29-31; not explained, only counted). Near misses (smallest depth 0.06-0.10 m) are 10 more low frames in 8 scenes, again all table objects (mug 5, glass 3, bottle 1, shaker 1; scenes that pass). The table itself never decided anything: it is the nearest labelled object to the low camera path in 74 of the 95 passing scenes (a table object in the other 21), the minimum clearance of a low camera centre to any labelled sample in the passing scenes has median 0.116 m (range 0.029-0.169 m),
and the camera heights (>= 8.2 cm) keep the table out of the near plane. Tall objects that came as close as the failing ones but did not fail (closest 3-D approach 2.9-13.6 cm, median 7.2 cm; 26 objects) were not in the frame's field of view at that moment: the gate grades the VISIBLE geometry, so the 3-D approach is a correlate (9 of the 15 tall objects within 6 cm decided a failure, 4 of the 21 between 6 and 10 cm), not a rule.

**For the scanning guidance of the real app (a simulation-based hypothesis, not checked on a real scan).** (1) The low-angle pass is endangered by tall table objects near the plate, not by the food, the dish or the table: keep mugs, glasses, bottles and shakers out of roughly the 0.15-0.50 m ring about the plate centre (the path radius 0.26-0.41 m plus about 10 cm), or ask the user to move them before the low pass;
flat items (cutlery, napkin, phone, board) did no harm. (2) A frame check is cheap and local: a depth below 6 cm anywhere in a low frame marks that frame unusable; dropping it loses one of eight low frames (11 scenes have one offending low frame, s992253 has two), so a real app can drop and continue instead of rescanning. (3) The real LiDAR does not return depth closer than 0.18 m
(the sensor model's own dropout), so on a real phone such a frame shows an object that has no depth at all: the app should treat an RGB-visible large object at the frame edge in the low pass as the same warning. (4) The stock (high, orbiting) frames never came within 10 cm of anything, so this concerns the added low ring only.

## 6. Not verified / limits

* No pipeline arm was run on these scenes; no segmentation, volume, naming or correction number exists for them. The E2 analysis and the pictures are the only content looks; I viewed only the 12 deciding frames of the failing scenes (one contact sheet), no frame of a passing scene.
* The cause classification relies on the labelled GT samples (median 0.7 mm to the depth surface; spacing about 2.5 mm; a depth point within 8 mm of a labelled sample takes its label); 0 of the 13 frames fell into `unlabelled`, and the majority label over the sub-threshold pixels equals the label of the minimum pixel in all 13.
* The guidance of section 5 is inferred from 12 scenes with 13 frames (39 tall objects); the thresholds (5 cm = "tall", 10 cm clearance) are descriptive, not tuned; transfer to real tables is not tested. The 3-D approach does not separate failing from non-failing tall objects cleanly (visibility matters).
* All 107 val scenes are `seen_only` by family (the val split has no fresh family): the family-fresh sensitivity split is empty here by construction.
* Render GPU of stock and T2 differs in part of the scenes (section 3); the 11.2 % vs 7.4 % E2 rate (val vs CONFIRM) was not tested for a difference. T2 raw frames were deleted after the variants (disk), so a new sensor variant needs a re-render. Scratch is purged after 30 days (around 2027-01-03): copy what is needed.
* The Slurm controller had a short scheduler outage at about 10:53-10:56 EST (squeue / sacct timeouts); the controller skips a cycle on a failing `squeue`, no job was lost; a local wait script fired once on it, harmless.

## 7. Exact commands

All cluster commands use the one ssh form of CLAUDE.md; `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`; no python on the login node (every python step is a Slurm job).
```
# deploy a COMMITTED state (from the repo root of the worktree; prints $S/valcap/code_<sha8>)
bash scripts/bouchet/valcap_deploy.sh HEAD
# val-only manifest snapshot (login node, bash only; the sha256 must be 1f0ae5a6...):
ssh ... 'S=...; grep "\"set\": \"val\"" $S/nightgen2/manifest.jsonl > $S/valcap/manifest_val.jsonl; sha256sum $S/valcap/manifest_val.jsonl'
# CPU replay check of all 107 scenes (nothing rendered):
export CODE=$S/valcap/code_<sha8> OUT=$S/valcap ARM=T2 STAGE=dry SHARDS=8; sbatch --export=ALL --array=0-7 --job-name=vcap_dry $CODE/scripts/bouchet/valcap_cpu.sbatch
# the whole capture, unattended: render array -> variants -> QA -> E2 causes -> lists -> E2-only -> join check -> finalize (writes $S/valcap/lists/FINAL_OK, then $S/valcap/ctl/DONE)
export CODE=$S/valcap/code_<sha8> INTERVAL=180 THROTTLE_MAX=12; sbatch --export=ALL $CODE/scripts/bouchet/valcap_ctl.sh          # DRY=1: one logged cycle, nothing changed
# stages by hand (env CODE, OUT, STAGE, optional LISTDIR / IDTOL):  STAGE=variants (--array, SHARDS=N) | qa | e2cause | lists | e2only | joincheck | finalize | e2report
# copy the small result files into the repo and commit them with explicit paths (valcap_summary.json is 170 kB, e2_causes.json 300 kB, e2_report.json 110 kB):
for f in val_plates_both.txt val_plates_strict.txt val_plates_e2only.txt val_plates_e2only.json valcap_summary.json valcap_summary.md e2_causes.json e2_causes.md e2_report.json e2_report.md meta_join_check.json FINAL_OK; do ssh ... "cat $S/valcap/lists/$f" > results/valcap/$f; done
PYTHONPATH=pipeline python -m tools.valcap_scene_table --summary results/valcap/valcap_summary.json --e2cause results/valcap/e2_causes.json --out results/valcap/scene_table.tsv
# unit tests (no cluster data needed):
cd pipeline && PYTHONPATH=<repo>:. python -m pytest tests/test_valcap.py tests/test_confirmcap.py tests/test_lowring.py
```
Where things are on the cluster: T2 scans `$S/valcap/T2/{specs,scans}/<sid>` (same layout as the stock scan `$S/nightgen2/gen/scans/<sid>`, 32 frames), variants `$S/valcap/var/...`, QA `$S/valcap/qa/<sid>.json` and `$S/valcap/qa_gate/`, lists `$S/valcap/lists/`, controller log `$S/valcap/ctl/ctl.log`, render account `$S/valcap/state/render_times.tsv`.
`results/valcap/`: `val_plates_both.txt` (95), `val_plates_strict.txt` (80), `val_plates_e2only.{txt,json}` (12), `valcap_summary.{json,md}` (per-scene recipe / family_fresh / mesh_in_old_pool / mass_suspect for every item, failures with reasons, failure breakdown, capture-pair statistics, join check), `scene_table.tsv` (one line per scene),
`e2_causes.{json,md}`, `e2_report.{json,md}`, `e2_sheet.jpg`, `meta_join_check.json`, `FINAL_OK`, `manifest_val.sha256`, `render_times.tsv`, `render_jobs_sacct.tsv`.
