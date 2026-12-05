# TRAIN development set: train-split plate scenes, stock capture + low-ring (T2) capture, for the food-name chooser work

Status: section 1 (the plan) written 2026-12-04 by track MAIN/traindev BEFORE any train scene was generated; sections 2-5 filled 2026-12-05 after both chains had ended: **127 of the planned 150 scenes were generated (the GPU-hour guard stopped the generation) and 118 of them have both captures passing every gate**
(section 4). **No pipeline arm has been run on these scenes (the frozen arms are on hold, section 6): no accuracy number exists.** What a fresh agent does next: `/home/nate/data/foodseg_main/traindev/STATUS.md`. Plates only (owner's rule). Simulated scans only (BlenderProc renders of MetaFood3D meshes, LiDAR profile `iphone_v2`; sensor variants `lidar_v3b` nominal and high).
The train split of the food pool is the largest (176 meshes, 35 categories, 34 families) and had never been generated. The next piece of work (a better food-name chooser and user questions, to cut calorie error) needs a
development set with MANY different foods; the validation set (docs/VAL_CAPTURE.md) has 95 scenes but only five families. Generation only here: no pipeline arm is run on these scenes, no accuracy number exists.
These scenes are a DEVELOPMENT set (not sealed). The sealed CONFIRM test is untouched: no file of `results/confirm/sealed/SEAL.json` is edited (checked with `scripts/famm_seal_check.py` before every commit), nothing under `$S/frozen/confirm`,
`$S/confirmcap` or any CONFIRM scene is read or written, the CONFIRM and validation targets of the generation chain are unchanged (closed at their accepted counts).

## 1. Plan (written before generation)

**Target.** 150 accepted train-split plate scenes, chosen for FOOD DIVERSITY, not volume, each with both captures (stock 24 views = the nightgen2 scan; T2 = the same settled scene with 8 extra low-ring frames, 32 frames; docs/LOW_RING.md),
each in two sensor variants (`v3b_nom`, `v3b_high`; docs/LIDAR_SIM_V3.md). The chain accepts scenes until 150 are accepted; scenes in flight at that moment finish and are kept, so the final count can be a few above 150
(the achieved family table is computed from the manifest at the end, section 4).

**What the plan offers.** The 340 planned, unstarted train plate scenes (`results/poolwide/ng2/plateonly/`: s994200-s994369 recipe v1, s995200-s995369 recipe v2; strata mixed / duplicates / lookalike / sparse, 42-43 per recipe and stratum;
`docs/POOL_WIDENING.md` section 10) use 99 of the 176 train meshes (the plate rule `mesh_place.eligible`) and 29 of the 34 train families (1400 items). The other five cannot enter a plate scene under the unchanged placement rules:
Banana (0 of 7 meshes plate-eligible, `results/poolwide/ng2/placeable.json`), Tortilla (0 of 2), Lasagna and Pasta_mixed_dishes (volume above the plate limit, `plateonly/plateability.json`), Omelet (1 of 7 eligible, never drawn in the 340).
29 families is therefore the most the plan can give; no rule was loosened and nothing was re-planned. In the planned queue order (3 train : 1 val after the CONFIRM lines, v1 / v2 alternating) the FIRST 150 train lines already contain all
29 families, but very unevenly: 601 items, Melons 9.0 %, Strawberry 8.8 %, Tofu 8.8 %, Egg 7.3 %, 12 families with at least 20 items, 11 families below 10 items (Bagel 1 item, Pizza 2, Mango 2, Pancake 3, Lobster 3, Pie 3), effective number of families
(exp of the entropy of the item shares) 20.8.

**Rule (plan metadata only; `pipeline/tools/traindev_select.py`, tests `pipeline/tests/test_traindev_select.py`).** Choose 150 of the 340 planned scenes such that (1) 75 are recipe v1 and 75 recipe v2; (2) every recipe x stratum cell has 18 or 19 scenes (the strata keep their 25 % shares);
(3) NO FAMILY has more than 5 % of the items of the chosen scenes (the even share of 29 families is 3.4 %); (4) among those, maximise sum over families of ln(1 + items of the family) plus 0.02 per distinct mesh used. The logarithm is concave, so an item of a rare family
counts more than an item of a frequent one: the optimum gives every family as much as the plan offers up to the cap and takes the surplus from the families the plan draws most. It is solved exactly (mixed-integer program, scipy / HiGHS, status "optimal", gap 1e-6;
checked with the same tool: a cap of 4.5 % is infeasible for this plan (HiGHS: infeasible), 4.8 % is feasible; 5 % is the round value just above). Queue order = the 150 chosen scenes first (the 8 cells in a fixed rotation so that any prefix has both recipes and all strata; inside a cell the scene that keeps every
family's progress closest to the overall progress; all 29 families are present after the first 30 scenes), then the 190 others as a RESERVE that replaces QA rejects, dead scenes and the scenes in flight when the target is reached (same rotation, largest marginal gain first).
Only the order of the train lines of the live queue changes; every line is kept byte for byte (`scripts/bouchet/ng2_trainstart.sh` checks that the new queue is a permutation). `results/traindev/selection.json` holds the choice with its statistics; `python -m tools.traindev_select verify` recomputes them without the solver.

**Result of the rule** (150 scenes, 540 items, 29 families, 92 distinct meshes; largest family share 5.0 % (13 families sit exactly at the cap), smallest family 4 items, effective number of families 25.3 against 20.8, families below 10 items 7 against 11,
families with at least 20 items 16 against 12; items per scene 3.6 against 4.0 (the cap removes crowded scenes of the frequent families); recipes 75 / 75; strata 38 duplicates, 38 lookalike, 38 mixed, 36 sparse). The six families the plan can place in only 4-7 scenes
(Bagel 4, Pizza 6, Pancake 6, Lobster 6, Pie 7, Mango 7 scenes in all 340) keep 4-6 items each; the only fresh train family (Corn dog: no mesh of it was in the old 51-mesh pool) has 15 items.

| family | fresh | items (chosen 150) | share | scenes | meshes | items, first 150 of the planned queue order | share | items in all 340 planned scenes |
|---|---|---|---|---|---|---|---|---|
| Broccoli | no | 27 | 5.0 % | 21 | 5 | 39 | 6.5 % | 112 |
| Carrot | no | 27 | 5.0 % | 21 | 3 | 28 | 4.7 % | 61 |
| Cauliflower | no | 27 | 5.0 % | 25 | 4 | 38 | 6.3 % | 86 |
| Cinnamon_Roll | no | 27 | 5.0 % | 21 | 3 | 23 | 3.8 % | 65 |
| Cookies | no | 27 | 5.0 % | 18 | 5 | 29 | 4.8 % | 70 |
| Egg | no | 27 | 5.0 % | 21 | 3 | 44 | 7.3 % | 105 |
| Melons | no | 27 | 5.0 % | 21 | 6 | 54 | 9.0 % | 118 |
| Muffin | no | 27 | 5.0 % | 24 | 4 | 38 | 6.3 % | 88 |
| Onion | no | 27 | 5.0 % | 22 | 4 | 19 | 3.2 % | 52 |
| Salmon_Grill | no | 27 | 5.0 % | 23 | 4 | 19 | 3.2 % | 53 |
| Sausages | no | 27 | 5.0 % | 24 | 3 | 28 | 4.7 % | 75 |
| Strawberry | no | 27 | 5.0 % | 26 | 3 | 53 | 8.8 % | 107 |
| Tofu | no | 27 | 5.0 % | 24 | 4 | 53 | 8.8 % | 112 |
| Meatloaf | no | 25 | 4.6 % | 18 | 5 | 26 | 4.3 % | 53 |
| Apple | no | 23 | 4.3 % | 23 | 5 | 18 | 3.0 % | 42 |
| Cake | no | 22 | 4.1 % | 22 | 2 | 15 | 2.5 % | 27 |
| Baked_Potato+Sweet Potato | no | 16 | 3.0 % | 15 | 5 | 13 | 2.2 % | 25 |
| Corn dog | yes | 15 | 2.8 % | 15 | 2 | 13 | 2.2 % | 28 |
| Burger | no | 13 | 2.4 % | 13 | 1 | 9 | 1.5 % | 20 |
| Doughnut | no | 13 | 2.4 % | 13 | 3 | 8 | 1.3 % | 20 |
| Breaded_Fish | no | 12 | 2.2 % | 12 | 4 | 7 | 1.2 % | 17 |
| Waffle | no | 11 | 2.0 % | 11 | 2 | 8 | 1.3 % | 15 |
| Croissant | no | 9 | 1.7 % | 9 | 2 | 5 | 0.8 % | 13 |
| Pie | no | 6 | 1.1 % | 6 | 3 | 3 | 0.5 % | 7 |
| Lobster | no | 5 | 0.9 % | 5 | 1 | 3 | 0.5 % | 6 |
| Mango | no | 5 | 0.9 % | 5 | 1 | 2 | 0.3 % | 7 |
| Pancake | no | 5 | 0.9 % | 5 | 2 | 3 | 0.5 % | 6 |
| Pizza | no | 5 | 0.9 % | 5 | 2 | 2 | 0.3 % | 6 |
| Bagel | no | 4 | 0.7 % | 4 | 1 | 1 | 0.2 % | 4 |
| **total** | | **540** | | | 92 | 601 | | 1400 |

(`fresh` = no mesh of the family was in the old 51-mesh pool; columns 3-6 are the chosen 150 scenes; columns 7-8 the first 150 train lines of the planned queue order; the last column all 340 planned scenes. Source: `results/traindev/family_table_plan.md`.)

**Disjointness from CONFIRM and validation (checked from `results/poolwide/v2/SPLIT_v2.json`, script output `results/traindev/split_check.json`).** The split has train 176 meshes / 35 categories / 34 families, val 34 / 7 / 6, held-out (`test`, the CONFIRM pool) 135 / 33 / 27.
Train, val and held-out are pairwise disjoint at the level of meshes, categories and families (all 9 intersections empty; merged families such as Tomato+Tomato_slice are one unit). Every item of every one of the 340 planned scenes is a mesh of the train split and of a train family
(0 exceptions); the generator's own train asset file (`plan/assets_train.jsonl`, 176 ids) contains train meshes only; none of the 29 chosen families is a held-out family (0 of 27) or a family of the val split (0 of 6); the five families of the validation SCENES
(Crab cake, Falafel, Kiwi, Tomato+Tomato_slice, Yeast_bread; `results/valcap/valcap_summary.json`) are all val-split families and none of them is a train family. So the train families are disjoint from the held-out families used by CONFIRM and from the five validation families.

**Budget and space.** Planning figures of the brief: about 12 GPU-minutes per generated scene and about 13 per low-ring render, i.e. about 165 generations and 165 renders (150 scenes plus the in-flight overshoot and a few retries), about 69 GPU-hours of the 90 GPU-hour budget; the first measurements are higher
(section 2: the pilot scene needed 1687 s because two sampler attempts failed with `plan_unplaced`; the first T2 render took 757 s), so the capture controller stops the generation at 78 GPU-hours and cancels the renders at 88 GPU-hours of MY jobs (section 3). Scratch (2026-12-04 15:00 EST: group scratch 1,091 of 10,240 GiB used, 9.0 TiB free;
the seven existing trees hold about 204 GiB). Measured per accepted scene (du, KiB converted): generation scan 24.7 MiB + raw render frames 272.4 MiB + nominal variant 14.7 MiB = 312 MiB; capture T2 scan 32.1 MiB + T2 raw frames 373.2 MiB + T2 specs 0.2 MiB + T2 variants 2 x 19.5 MiB + stock `v3b_high` 14.7 MiB = 459 MiB (86 MiB without the T2 raw frames); about 800 files per capture scene.
For about 165 scenes: about 124 GiB with every raw frame kept, about 20 GiB once the raw frames are dropped (the 272 MiB stock and 373 MiB T2 raw frames per scene are only needed to build another sensor variant without a re-render); that is about 1.2 % of the quota. The plan keeps the raw frames until everything is verified; the commands to drop them are in the STATUS file.

## 2. Generation

**Start (2026-12-04 15:40-15:42 EST = 14:40 CST), `scripts/bouchet/ng2_trainstart.sh --order train_queue_order.txt --target 150 --throttle-first 1 --high-sets none`** (new file, committed in cf3bcd91 / d4734f08, run from the deployed copy `$S/traincap/code_d4734f08`; log `$S/traincap/logs/trainstart.log`; model: `ng2_valstart.sbatch`). Checks it made before it changed anything, all passed on the live state:
the CONFIRM / val chain had ended (no `ng2_gen` / `ng2_fin` job, no STOP file; the chain's last finisher link had ended it at 08:18 EST); accepted plate scenes confirm 311 (target 300), val 107 (target 100), train 0, so CONFIRM and val are CLOSED and the targets stay as they were (`TARGET_CONFIRM=300 TARGET_VAL=100`, only `TARGET_TRAIN=150` was set; `sets_done` = confirm, val afterwards);
no retry file of any set was waiting (the three CONFIRM retries parked by the validation start stay in `state/retry_parked/`; any other would have been parked); the 340 train lines of the live queue were rewritten in the order of `results/traindev/train_queue_order.txt` (a permutation: the sorted line multiset is identical, non-train lines untouched and first, backup `$S/nightgen2/inputs/pre_traindev/`).
The generation chain's own code is run unchanged (`$S/poolwide/code_pw8`, generator commit a55b8c4e): array `ng2_gen` **35737882** (30 tasks, nice 300, 3 h tasks), finisher `ng2_fin` **35737883** (+ successor 35737885). The array was submitted with throttle 1 (the pilot) instead of the configured 6 (`CAP_RUN=6` in config.env was not touched).
`HIGH_SETS="none"` was set in config.env: the one-off `backfill_high` of every finisher link builds the `v3b_high` variant of accepted CONFIRM / val scenes that lack it, and one accepted CONFIRM plate scene has no `var/v3b_high/<sid>` directory (418 accepted CONFIRM + val plate scenes, 417 directories, found by a names-only count), so the next link would have written a new variant directory inside the sealed tree.
The train scenes get their stock `v3b_high` from the capture chain instead (section 3).

**Pilot (one scene through the QA gate, then the rest).** The first claimed scene, s994252 (v1, mixed; Cookies + Burger + Meatloaf), needed 1687 s on an H100 (two sampler attempts ended with `plan_unplaced`, the Burger did not fit next to the other two, about 6.5 min each; the third attempt placed all three planned items), passed `synth.qa_gate` and was accepted at 16:10 EST
(`v3b_nom` 25 s; 25 MB scan, 279 MB raw frames, 15 MB variant). After the acceptance the checks were: the manifest row has `set train`, `dish plate`, all 3 planned meshes, `counts_toward_target`; the sha256 of the non-train manifest rows is unchanged (10c98b7f9dd8716b before and after); the CONFIRM / val lists still hold 311 / 107; `sets_done` still confirm, val; the chain's finisher reported "reconcile: 485 rows, 0 changed".
The array throttle was then raised to 6 (`scontrol update JobId=35737882 ArrayTaskThrottle=6`, 16:11:21 EST, logged in the chain's STATUS). Measured so far (16:40 EST, six scenes): generation seconds 536, 673, 713, 873, 886 and 1687 (median 793 s; the validation set had median 419 s, mean 462 s, maximum 1642 s), because a planned item that does not fit costs a full sampler attempt; the final numbers are in section 4.
Guards of the chain (unchanged): STOP file, the train target (a target reached stops the claims; scenes in flight finish and are kept), scratch quota >= 70 %, a generation failure rate above one third; the deadline is 2026-12-07 09:00 EST. A rejected first attempt gets ONE retry with seed + 1000, a second failure is final (`gen_failed`).

**Outcome of the generation** (files in `results/traindev/capture/`: `generation_table.tsv` (one row per attempt), `gen_attempts.jsonl`, `gpu_jobs_sacct.tsv`, `render_times.tsv`, `ctl.log`). Start 2026-12-04 15:41 EST; the controller's GPU guard wrote the STOP file at 2026-12-05 00:07 EST (80.35 GPU-h of my jobs against the limit of 78; scenes in flight finished) and the last scene was accepted at 00:30 EST;
no `ng2_gen` / `ng2_fin` job was alive during the last 18 controller cycles. Of the 150 chosen scenes **127 were accepted** (124 at attempt 0, 3 at attempt 1) and 23 were not: 7 failed for good (two scenes rejected twice by the generator's QA gate, s994202 and s995333; five scenes whose attempts ended in the 40-minute generation timeout, rc 124:
s994289 (attempt 0 rejected, attempt 1 timed out), s994297, s995229, s995278 and s995300 (both attempts timed out)); 16 were not generated (s995316: attempt 0 timed out at 00:35 EST and the retry did not start; 15 were never claimed). No scene of the reserve was started, so every accepted scene is one of the chosen 150.
The manifest holds 140 train rows: 128 accepted (127 scenes, one of them accepted twice, see below), 7 rejected, 5 gen_failed. Gates of the 7 reject rows: `B1_item_item_depth` 6, `B1_item_item_overlap` 3, one each of `C2_off_container`, `C3_over_rim`, `D2_volume_internal`, `E3_food_cut_by_border`, `E4_orbit_azimuth`.
Generation time of the accepted attempts: median 786 s, mean 937 s, maximum 2353 s (the validation set: median 419 s, section 2 above); 78 of them ran on an H100, 49 on an RTX PRO 6000. **GPU hours** (sum of the Elapsed column of `gpu_jobs_sacct.tsv`, one GPU per task): `ng2_gen` 48.81 (30 array tasks, all COMPLETED) and `tcap_render` 35.48
(28 tasks, all COMPLETED; the 127 renders took 97,088 s = 26.97 GPU-h, mean 764 s each, the rest is start-up and waiting for the next scene), together **84.29 of the 90 GPU-hour budget**. Wall clock from the start to `FINAL_OK`: 10 h 11 min (15:41 to 01:52 EST). The controller lowered the render and generation throttles three times while another track's GPU job waited (`ctl.log`).

**An incident of the generation chain, found by the final join check.** A first attempt that ends in the 40-minute timeout leaves its claim without a `ready` / `dead` marker; `reap_claims` (`scripts/bouchet/ng2_lib.sh`) later removes such a claim once the worker's array task is gone, and the scene is generated AGAIN as attempt 0.
Nine claims of train scenes were reaped, nine extra attempt-0 runs of 20,002 s in all = 5.56 GPU-h (seven timed out again, 4.67 GPU-h: s995300 three times, s994297 and s995278 twice each; s994289 took 1541 s and was rejected; s994350 took 1661 s and was accepted). For s994350 the retry (attempt 1) had been accepted at 21:16 EST, its T2 capture rendered (21:36) and QA'd (21:37);
the second attempt 0 (22:06 to 22:34 EST, only 2 of the 3 planned items placed) was accepted by the finisher as well and OVERWROTE the stock scan, spec and raw frames: the stock scan (items 1 and 2) and the T2 capture (items 1 to 3) show different scenes, the manifest holds two accepted rows for the scene and the chain's status line counts "train 128/150" for 127 scenes.
The capture QA missed it: its incremental rule compares a QA record only with the T2 scan, so the record from 21:37 stayed "pass". The scorer metadata join check caught it (stock gt item ids [1, 2], summary [1, 2, 3]); the controller ran its final chain three times (01:05, 01:18, 01:30 EST) and ended `FINAL_CHECKS_FAILED` (the controller's own files are kept as `$S/traincap/ctl/*.controller_original`).
A stat check of all 127 scenes found no other scene whose stock gt.json, spec or raw directory was written after its T2 capture, and the item ids of the stock gt.json, the T2 gt.json and the summary agree for the other 126 scenes (jq on the cluster files). Handling (own tree only, CPU, nothing rendered again): the stale QA record was moved to `$S/traincap/qa_stale/`, the capture QA recomputed from the files on disk (s994350 fails the pose-identity, sensor-identity and shared-frame checks: class `other`),
the final chain re-run by hand (jobs 35788264-35788271), `FINAL_OK` written, `ctl/DONE` rewritten to start with COMPLETE. Logged in COORDINATION.md (2026-12-05). The first CONFIRM set and the validation set were generated by the same chain code and CONFIRM-2 uses a copy of the same function (`c2_lib.sh`): this track did not look at any of them.


## 3. Capture (design; the run itself is logged in section 4 when it is done)

**What is rendered.** For every accepted train plate scene: arm T2 of docs/LOW_RING.md section 0.3 exactly as in the validation capture (docs/VAL_CAPTURE.md section 1): the stock 24 frames (unchanged, in order) + 8 frames at about 20 deg elevation appended, rendered from the SETTLED stock spec
(`$S/nightgen2/gen/specs/<sid>/spec.json`, physics not re-run), 128 spp, 1920 x 1440, `iphone_v2`, the stock finalize seed, raw render-resolution frames kept. Both captures get the sensor variants `lidar_v3b` nominal and high. Output root `$S/traincap`
(`T2/{specs,scans,raw}/<sid>`, `var/{v3b_nom,v3b_high}/{stock,T2}/<sid>`, `qa/`, `qa_gate/`, `lists/`, `ctl/`, `state/`, `logs/`).

**Code (all NEW files; nothing listed under `files` in `results/confirm/sealed/SEAL.json` was edited, checked with `scripts/famm_seal_check.py` before every commit).** `pipeline/eval/traincap.py` (thin wrapper over the unchanged `eval.confirmcap`, built like `eval.valcap`),
`pipeline/tools/traincap_{finalize,scene_table}.py` (the E2 cause analysis reuses the generic `tools.valcap_e2cause` / `valcap_e2report`), `scripts/bouchet/traincap_{deploy.sh,render.sbatch,cpu.sbatch,chain.sh,ctl.sh}`, `scripts/bouchet/ng2_trainstart.sh`, tests `pipeline/tests/test_traincap.py` (13),
`test_traincap_ctl.py` (7, the controller against stub squeue / sbatch with the real Python and the real chain script), `test_ng2_trainstart.py` (7), `test_traindev_select.py` (7). Deployed from a committed state with `scripts/bouchet/traincap_deploy.sh` to `$S/traincap/code_<sha8>`.

**What differs from the validation capture (docs/VAL_CAPTURE.md), because this chain FOLLOWS a generation chain that is still running.**
* The manifest is live. `eval.traincap snapshot` makes the train-only snapshot `$S/traincap/manifest_train.jsonl` atomically: the source is read as bytes, only COMPLETE lines that contain the train marker are parsed (no CONFIRM or validation row is ever decoded; a train row with a CONFIRM or validation id aborts),
  a read that shows fewer accepted rows than the existing snapshot (the source was being rewritten) keeps the old one. The render workers refresh it before every claim.
* One controller (`tcap_ctl`, a 1-core CPU job, 23 h) instead of a one-shot chain: it derives its state from files and the queue every 3 min (so it can be restarted at any time), submits render waves (`tcap_render`, nice 200, at most 12 tasks alive, one GPU each; a worker waits up to 10 min for the next accepted scene while the generation chain is alive),
  runs ONE variants -> QA -> lists chain at a time (the first as soon as the first T2 scan exists, then whenever 6 scans lack variants), and ONE final chain (E2 causes, table-object report, lists, E2-only list, metadata join, `FINAL_OK`) once the generation chain has ended (no `ng2_gen` / `ng2_fin` job for 2 cycles),
  every accepted scene has a T2 scan or a dead marker and no render task is alive. Ending: `$S/traincap/ctl/DONE` (first word COMPLETE or the reason; anything else also writes `$S/traincap/FAILED`).
* Stock sensor variants: the generation chain makes only the nominal `v3b_nom` for train scenes (`HIGH_SETS` does not contain train; it is set to `none`, see section 2). The variants stage links what the chain made and BUILDS the missing stock `v3b_high` from the kept stock raw frames into the capture's own tree
  (same call as `eval.lidarsim_make`: `eval.lidarsim_refinalize.build`, seed 0); `--delete-raw` is refused for the stock label and for anything under the nightgen2 root. The T2 raw frames are kept (they allow a new sensor variant without a re-render; `DELETE_T2_RAW=1` removes them after the variants exist).
* QA is incremental (only scenes without a QA record or whose scan is newer): `synth.qa_gate` on the T2 scan + `eval.traincap qa` of both captures with the round-off tolerance of the sealed list (relative 1e-12, absolute 1e-12; amendment B19 of docs/CONFIRM_PREREG.md); every other gate is the fixed gate of `eval.confirmcap`.
* Priority and budget: while a GPU job of another track (`frz_`, `vfz_`, `rs_` gpu / kfb / mprice, `vrep_render`) is pending for a reason other than its dependency or its own array limit, the render throttle and the generation array's throttle drop to 3 after 2 min and the render workers yield after 25 min (undone after 10 min without such a job; a yield is dropped after 3 h).
  GPU hours of MY jobs (sacct elapsed of `ng2_gen` tasks since the train start plus `tcap_render` tasks, never below the per-scene seconds): generation is stopped (STOP file, scenes in flight finish) at 78 GPU-h, the render arrays are cancelled at 88 GPU-h (my budget is 90).
* Lists: `train_plates_both.txt` (both captures pass every gate), `train_plates_strict.txt` (the bit-identical subset), `train_plates_e2only.{txt,json}` (`scene<TAB>frame,frame`, the offending low frames of the scenes that fail ONLY `E2_near_plane`), `traincap_summary.{json,md}` (per scene recipe, layout, stratum, per item family / mesh origin `pool_origin` /
  `mesh_in_old_pool` / `mass_suspect` / `volume_source` / truth volume, mass, kcal), `e2_causes.{json,md}`, `e2_report.{json,md}`, `meta_join_check.json`, `FINAL_OK`; `tools.traincap_scene_table` writes `scene_table.tsv`, `item_table.tsv` and the achieved family table.

**First capture (hand-off check).** The CPU replay of the first accepted scene (`STAGE=dry`, job 35740324: sampler replay and every equality check of `lowring_batch`, nothing rendered) passed; the first T2 render (s994252, array 35740336, RTX PRO 6000 Blackwell, 757 s, rc 0) was followed by the variants stage (stock `v3b_high` built from the kept stock raw frames, T2 nominal and high) and QA:
both captures pass every gate (`ok` true, stock and T2, identity checks bit-identical, `synth.qa_gate` pass, `lidar_params` of stock and T2 equal in both variants), the first `lists` stage wrote `train_plates_both.txt` with that scene. The controller (job 35740326) was submitted 16:12 EST and had submitted its third render wave by 16:35 EST; its dry run on the cluster (`DRY=1`) and its sandbox tests passed before it was started.

## 4. Results

**Counts** (`results/traindev/capture/traincap_summary.{json,md}`, `FINAL_OK`; the capture QA is `eval.confirmcap`'s, unchanged, with the round-off tolerance of the sealed list). **127 accepted** train plate scenes (target 150, not reached: section 2), **both captures pass every gate in 118** (stock 24 frames and T2 32 frames; recipe v1 57 / v2 61; strata mixed 30, sparse 30, lookalike 30, duplicates 28; layout crowded 88 / sparse 30;
17 / 61 / 26 / 8 / 6 scenes with 2 / 3 / 4 / 5 / 6 items, 397 items in all); the strict subset with bit-identical identity checks is 98 scenes (the other 20 pass at round-off level, tolerance 1e-12 relative and absolute, amendment B19 of docs/CONFIRM_PREREG.md; all 20 are recipe v2). **9 of the 127 scenes fail (7.1 %)**: 8 fail only `E2_near_plane` (the stock capture passes, the T2 capture has a low frame whose nearest geometry is
closer than 0.06 m) and 1, s994350, fails the identity checks because its stock scan was rewritten after the capture (section 2). The E2 cause of all 8 is a tall table object next to the plate (`e2_causes.md`, `e2_report.md`): glass 5 scenes, mug 2, shaker 1; 9 offending low frames in all; v1 6 of 64 scenes, v2 2 of 63; all 8 scenes have at least one table object, none of the 72 scenes without one fails (with 3 table objects: 5 of 19).
**Final lists:** the scenes with both captures passing are `results/traindev/capture/train_plates_both.txt` (118; `train_plates_strict.txt` 98); the 8 E2-only scenes with the offending low frames (`scene<TAB>frame,frame`) are `train_plates_e2only.txt` (dropping those frames makes them usable as in the sealed derived set; not built here); both lists are subsets of the accepted scenes (checked by `FINAL_OK`).
Per-scene table (recipe, layout, stratum, families, mesh origins, verdict, E2 cause, whether the scene was in the plan) `scene_table.tsv`, per-item table (family, fresh, mesh origin, volume, mass, kcal) `item_table.tsv`, per-attempt generation table `generation_table.tsv`.

**Achieved family table next to the plan.** The plan was 150 scenes, 540 items, 29 families, largest share 5.0 % (13 families at the cap), effective number of families 25.3, 7 families below 10 items. **Achieved (118 listed scenes): 397 items, 29 families (every family of the plan is present), largest share 6.0 % (Strawberry, 24 items), effective number of families 24.3, 11 families below 10 items, 10 families with at least 20 items (plan 16), smallest family Mango with 2 items.**
(Over all 127 accepted scenes: 427 items, 29 families, largest 5.6 %, effective number 24.3.) The achieved set is smaller than the plan for three reasons that act together: 23 of the 150 scenes were not accepted (section 2), 9 accepted scenes fail a gate, and 26 of the 453 planned items of the accepted scenes were not placed (below); since the cap was set on the planned counts, the largest share now sits above 5 %.

| family | fresh | planned items (chosen 150) | share | achieved items (118 listed scenes) | share | scenes | meshes | achieved minus planned items |
|---|---|---|---|---|---|---|---|---|
| Strawberry | no | 27 | 5.0 % | 24 | 6.0 % | 23 | 3 | -3 |
| Broccoli | no | 27 | 5.0 % | 22 | 5.5 % | 18 | 5 | -5 |
| Cauliflower | no | 27 | 5.0 % | 22 | 5.5 % | 22 | 4 | -5 |
| Cinnamon_Roll | no | 27 | 5.0 % | 22 | 5.5 % | 18 | 2 | -5 |
| Cookies | no | 27 | 5.0 % | 22 | 5.5 % | 17 | 4 | -5 |
| Egg | no | 27 | 5.0 % | 22 | 5.5 % | 16 | 3 | -5 |
| Muffin | no | 27 | 5.0 % | 22 | 5.5 % | 20 | 3 | -5 |
| Onion | no | 27 | 5.0 % | 22 | 5.5 % | 17 | 4 | -5 |
| Salmon_Grill | no | 27 | 5.0 % | 21 | 5.3 % | 17 | 4 | -6 |
| Melons | no | 27 | 5.0 % | 20 | 5.0 % | 17 | 6 | -7 |
| Apple | no | 23 | 4.3 % | 18 | 4.5 % | 18 | 4 | -5 |
| Sausages | no | 27 | 5.0 % | 18 | 4.5 % | 17 | 3 | -9 |
| Tofu | no | 27 | 5.0 % | 18 | 4.5 % | 16 | 4 | -9 |
| Cake | no | 22 | 4.1 % | 17 | 4.3 % | 17 | 2 | -5 |
| Carrot | no | 27 | 5.0 % | 17 | 4.3 % | 15 | 1 | -10 |
| Meatloaf | no | 25 | 4.6 % | 16 | 4.0 % | 14 | 4 | -9 |
| Baked_Potato+Sweet Potato | no | 16 | 3.0 % | 11 | 2.8 % | 10 | 5 | -5 |
| Breaded_Fish | no | 12 | 2.2 % | 11 | 2.8 % | 11 | 4 | -1 |
| Burger | no | 13 | 2.4 % | 7 | 1.8 % | 7 | 1 | -6 |
| Croissant | no | 9 | 1.7 % | 7 | 1.8 % | 7 | 2 | -2 |
| Waffle | no | 11 | 2.0 % | 7 | 1.8 % | 7 | 2 | -4 |
| Doughnut | no | 13 | 2.4 % | 6 | 1.5 % | 6 | 3 | -7 |
| Bagel | no | 4 | 0.7 % | 4 | 1.0 % | 4 | 1 | +0 |
| Corn dog | yes | 15 | 2.8 % | 4 | 1.0 % | 4 | 2 | -11 |
| Lobster | no | 5 | 0.9 % | 4 | 1.0 % | 4 | 1 | -1 |
| Pancake | no | 5 | 0.9 % | 4 | 1.0 % | 4 | 2 | -1 |
| Pie | no | 6 | 1.1 % | 4 | 1.0 % | 4 | 2 | -2 |
| Pizza | no | 5 | 0.9 % | 3 | 0.8 % | 3 | 1 | -2 |
| Mango | no | 5 | 0.9 % | 2 | 0.5 % | 2 | 1 | -3 |
| **total (29 families)** | | **540** (150 scenes) | | **397** (118 scenes) | | | | -143 |

**Planned items that were not placed.** In 25 of the 127 accepted scenes the generator finished with fewer items than planned (453 planned items, 427 placed): when a planned item does not fit after repeated sampler attempts (`plan_unplaced`) the unchanged generator takes the layout of the kinds that fit (the log of s994350: two failed sampler attempts, then a two-item layout, `kinds 2 -> ok`). By family, planned to placed: Corn dog 11 to 4, Burger 10 to 7, Doughnut 11 to 8, Waffle 10 to 7, Apple 20 to 18,
Onion 25 to 23, Cookies 23 to 22, Muffin 24 to 23, Carrot 18 to 17, Lobster 5 to 4, Cinnamon_Roll 2 to 0 (the mesh `cinnamon_bun_2` was never placed). The large items (Corn dog, Burger, Doughnut, Waffle) are therefore NOT placed as planned in about a quarter to a third of their draws, and the only fresh family, Corn dog, has 4 items in 4 listed scenes instead of the planned 15.

**Fresh families, old pool, suspect masses** (`traincap_summary.json`, `sensitivity_counts`, `by_family_status`). Items of a fresh family (no mesh of it in the old 51-mesh pool): 4 of 397 (Corn dog; 4 scenes of the 118 are "mixed" fresh and seen, none is fresh only); items whose mesh is in the old pool: 65 (53 scenes); mesh origin of the 397 items: v1 65, v2_extra33 207, v2_repaired 125; items with `mass_suspect` true: 91 (in 66 scenes), to be excluded from calorie-mass statistics as in the validation table.
**Sensor variants:** `lidar_v3b` nominal and high exist for the stock and the T2 capture of all 127 scenes (118 listed scenes checked with equal `lidar_params`); generator sensor `iphone_v2` is the scan itself. **Disjointness:** all 29 families of the listed items are train families of `plan/families.json` (`FINAL_OK` check, 0 exceptions); the metadata join of the scorer (every scored item has a family, mesh, volume source) is ok on the 118 listed scenes.

**Space.** The raw render frames were dropped after the variants existed and the QA had passed (job 35788621, log `$S/traincap/logs/rawdrop.log`): T2 raw 48,480,335 KiB (46.2 GiB, 127 directories) and the stock raw frames of the train ids s994* / s995* 35,937,922 KiB (34.3 GiB, 128 directories), **80.5 GiB freed**; the other 463 stock raw directories were not touched. What remains of `$S/traincap` is 10.5 GiB (scans, specs, variants, QA). A new sensor variant of these scenes now needs a re-render.
Scratch is purged after 30 days (about 2027-01-03).

## 5. Not verified / limits

* **No pipeline arm was run on these scenes**: no volume, naming or calorie number exists for them, and none is claimed. The frozen arms are on hold (section 6).
* The set is smaller than the plan: 127 accepted of 150 (the GPU-hour guard of the controller stopped the claims at 78 GPU-h, 16 chosen scenes were never generated, 7 failed for good); the achieved family table differs from the plan (largest share 6.0 % against the 5 % cap; Corn dog 4 items against 15). Nothing was re-planned and no reserve scene was generated.
* The listed set is CONDITIONAL on a clear low-ring path (the near-plane gate removes 8 scenes that have a tall table object close to the camera path; the 8 are on the E2-only list); scenes with a glass, mug or shaker near the plate are under-represented in `train_plates_both.txt`.
* One scene (s994350) was overwritten after its capture by a repeated generation attempt of the chain (section 2) and is excluded; the same chain code ran for the first CONFIRM set and the validation set and `c2_lib.sh` has the same function: this track did not check them (it never read a CONFIRM, validation or CONFIRM-2 file).
* Reported counts and statistics come from files produced here (`traincap_summary.json`, `gpu_jobs_sacct.tsv`, the manifest snapshot of the train rows). The manifest snapshot itself is not committed (about 0.4 MB, on the cluster as `$S/traincap/manifest_train.jsonl`); the per-attempt numbers of section 2 are in `generation_table.tsv`.
* The non-train manifest rows are byte-identical to before the start (sha256[:16] of the non-train lines 10c98b7f9dd8716b before and after); the CONFIRM and validation lists hold 311 / 107; the three parked CONFIRM retries are unchanged; five retry files of train scenes remain in `state/retry` (s995316's retry was not started after the STOP; the other four, s994289, s994297, s995278 and s995300, are left over from the repeated attempt-0 runs of scenes whose retry had already failed, section 2).
* Simulated scans only (BlenderProc renders of MetaFood3D meshes): no real-capture claim. The truth densities are the sheet's; `mass_suspect` items carry a mass the sheet marks as unreliable.
* Scratch is purged after about 30 days (2027-01-03): the scans, variants and lists under `$S/traincap` and `$S/nightgen2/gen/scans` are not archived by this track (only the small tables are in git).

**Final lists.** The scenes with both captures passing: `results/traindev/capture/train_plates_both.txt` (118); with the offending low frames dropped, `train_plates_e2only.txt` (8 scenes) on top.

## 6. The frozen arms on this set: ON HOLD (not started, on hold by the planner)

The planned follow-up (the frozen pipeline arms on the 118 listed scenes, generator sensor `iphone_v2` only, to produce the per-item calorie-input table for a better food-name chooser) was NOT started: the planner moved the focus to the single easy foods and the volume stage (2026-12-05). The chain is built to be submitted by a fresh agent without further design work: see the section "HAND-OFF for the train development table" of `/home/nate/data/foodseg_main/traindev/STATUS.md`.

What exists (commit f1c54c28; all NEW files, no sealed file edited): `scripts/bouchet/tfz_{all.sh,deploy.sh,done.sh,fetch.sh,cpu.sbatch,gpu.sbatch,py.sbatch}` (job-name prefix `tfz_`, roots `$S/trainfz/{main,m}`, `--nice=1000`, GPU stages pinned to `gpu_h200`, every dependency `afterok`), `scripts/traindev_post.sh`, `pipeline/eval/traindev_prep.py` (lists, META and the pre-flight checks with a train-id guard),
`pipeline/eval/traindev_table.py` (the table builder; labels from the data, the VAL and DEV tables beside), `pipeline/tests/test_traindev_run.py` (27 tests: stub `sbatch`, the dependency structure, the root and input guards, the DRY mode, the clean-up after a failed submission, the committed train and validation results).
The same nine arms as on the validation scenes (BASE, CAP, SEG, FROZEN1, NAM8, GTM_T0 / GTM_T2, ORN_T0 / ORN_T2) and family M for BASE, CAP, SEG, FROZEN1, on the 118 listed scenes (397 items), generator sensor `iphone_v2` only; the per-item calorie-input table is `eval.valdev_kcal`'s (the validation run's collector, generic). GPU budget 20 GPU-h; the chain's GPU time limits add up to 19.5 GPU-h.
Checked without submitting anything: the code is deployed at `$S/trainfz/code_f1c54c28` and `python -m eval.frozen_config verify` on it printed `seal verified (810 files)`; a CPU pre-flight (job 35789602, 2026-12-05 02:08 EST) made the lists and `META.json` of the 118 scenes (397 items) and passed the scan-layout and truth-identity checks (118 scenes, 397 scored GT items, OK);
the chain script's `DRY=1` mode ran on the cluster (16 chain jobs + done, nothing submitted). No `tfz_` job exists.
