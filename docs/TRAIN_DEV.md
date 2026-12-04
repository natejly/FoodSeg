# TRAIN development set: train-split plate scenes, stock capture + low-ring (T2) capture, for the food-name chooser work

Status: section 1 (the plan) written 2026-12-04 by track MAIN/traindev BEFORE any train scene was generated; sections 2-5 are filled when the chains have run (see `/home/nate/data/foodseg_main/traindev/STATUS.md`
for what is running and what a fresh agent does next). Plates only (owner's rule). Simulated scans only (BlenderProc renders of MetaFood3D meshes, LiDAR profile `iphone_v2`; sensor variants `lidar_v3b` nominal and high).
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

## 4. Results (to be filled after both chains have finished)

## 5. Not verified / limits (to be filled)
