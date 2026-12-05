# CONFIRM-2: a second sealed plate set (generation, three low-ring captures per scene, sensor variants, capture QA)

Status: sections 1-3 written 2026-12-04 by track MAIN/seal2 (stage 1 of 2) BEFORE any CONFIRM-2 scene was generated; section 4 (results) is filled by stage 2 when the chain has finished (see `/home/nate/data/foodseg_main/seal2/STATUS.md`,
section "HAND-OFF for stage 2"). **THE SET IS SEALED**: until a pre-registration is sealed by MAIN nobody runs the pipeline (segmentation, naming, volume, correction, calories) on a CONFIRM-2 scene and nobody reads any pipeline output on one.
This track does generation, capture and the automatic capture QA gates only: no image is shown, no estimate exists. Plates only (owner's rule). Simulated scans only (BlenderProc renders of MetaFood3D meshes, LiDAR profile `iphone_v2`, sensor
variants `lidar_v3b` nominal and high). The first sealed set (285 plates, `docs/CONFIRM_RESULTS.md`) has been scored and analysed, so it is development data now; CONFIRM-2 is the test data of the next frozen configuration.

Scene ids **s996000-s997999** are reserved for this set (planned: s996000-s996149 recipe v1, render seed 997; s997000-s997149 recipe v2, render seed 998; a retried scene uses seed + 1000). Scratch root `$S/seal2`
(`S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`), marker file `$S/seal2/DO_NOT_SCORE` at its root, Slurm job-name prefix `c2_`.

## 1. Design

### 1.1 What is the same as the first sealed set, and what is not

| | first sealed set (CONFIRM-1) | CONFIRM-2 |
|---|---|---|
| generator, hard preset, MPM settle 2.0 s, 24 views, 128 spp, `iphone_v2`, `--mesh-only`, scale 0.95-1.05, layouts (crowded gap 0.1-0.4 mm / sparse margin 7 mm), recipes v1 / v2 | `ng2_worker.sbatch` gen_one | the same command (clone script, section 2.1) |
| scene composition: strata mixed / duplicates / lookalike / sparse on plates, family-balanced draw (families equally likely, cap 10 %), 2-7 items, held-out v2 meshes only (135 meshes, 33 categories, 27 families, 121 plate-eligible meshes) | `eval.poolwide_ng2_plate.cmd_plan` | the same function, UNCHANGED (`tools.seal2_plan` patches two module constants for the call and restores them) |
| start state of the planner | the plate scenes already started in earlier layers | EMPTY (one piece) |
| scene ids / render seeds / planner rng seeds | s990000-s991999 / 991, 992 / 4991, 4992 | s996000-s997999 / 997, 998 / 4997, 4998 |
| capture QA gates | `docs/CONFIRM_CAPTURE.md` section 3, identity tolerance of amendment B19 (relative / absolute 1e-12) | the same gates, the same tolerance |
| captures per scene | stock (T0) + one T2 | stock (T0) + THREE T2 captures: capture 1 (= the first set's T2) and two repeats (`docs/VAL_REPEAT.md`) |
| sensor variants | `v3b_nom`, `v3b_high` for the stock scan and the T2 | the same for the stock scan, capture 1 AND both repeats |
| ground truth | `gt.json` / `gt/` of every scan (labelled surface points, masks, clean depth, item volumes, containers) | the same files, from the same commands |

### 1.2 The plan

`tools.seal2_plan` (job `c2_plan`) runs the planner of the first set once more: 150 scenes per recipe, queue lines in the order the chain claims them (recipes alternate, strata cycle), best of 12 planner draws by maximum family share and then
fresh coverage (the first set's selection rule). Output `$S/seal2/plan/{plan.json,queue.jsonl,families.json,assets_confirm.jsonl,SPLIT_v1.json,SPLIT_v2b.json,plateonly_stats.json,seal2_plan_meta.json,disjointness.json}`, copied to
`results/confirm2cap/plan/` (committed with this document; the plan files are small). `assets_confirm.jsonl`, `families.json`, `SPLIT_v1.json` and `SPLIT_v2b.json` are byte copies of the first set's inputs (sha256 recorded in `seal2_plan_meta.json`).

**Plan numbers** (`plan/seal2_plan_meta.json`, `plateonly_stats.json`; planner try 9 of 12 chosen by the first set's rule): 300 queue lines = 150 recipe v1 + 150 recipe v2; strata {'duplicates': 76, 'lookalike': 74, 'mixed': 76, 'sparse': 74}; layouts {'crowded': 226, 'sparse': 74}; first 270 lines (the generation target, projected if every scene is accepted): by recipe {'v1': 135, 'v2': 135}, by stratum {'duplicates': 68, 'lookalike': 68, 'mixed': 68, 'sparse': 66}; 1123 items, 27 families (21 fresh, 78.7 % of the items), largest family share 7.1 % (the first sealed set's plan of 300 scenes: 1279 items, 27 families, 21 fresh = 79.0 %, 7.3 %: `docs/POOL_WIDENING.md` section 10).

| family | fresh | planned items (first 270 lines) | share |
|---|---|---|---|
| Sushi | yes | 80 | 7.1 % |
| Green_Bean+Green_beans | yes | 79 | 7.0 % |
| Fried mushrooms | yes | 77 | 6.9 % |
| Asparagus | yes | 75 | 6.7 % |
| Gyoza | no | 72 | 6.4 % |
| Tortilla_Chips | yes | 69 | 6.1 % |
| Edamame | yes | 67 | 6.0 % |
| Shrimp | yes | 60 | 5.3 % |
| Chocolate | yes | 58 | 5.2 % |
| Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | no | 57 | 5.1 % |
| Cereal bars+Nutrition bars | yes | 53 | 4.7 % |
| Bell Pepper | yes | 52 | 4.6 % |
| Peach | no | 47 | 4.2 % |
| Cabbage | yes | 39 | 3.5 % |
| Cucumber | yes | 36 | 3.2 % |
| Avocado | no | 31 | 2.8 % |
| French_Fry | yes | 30 | 2.7 % |
| Biscuits | yes | 30 | 2.7 % |
| Quickbread | no | 28 | 2.5 % |
| Peanut butter and jelly sandwiches+Sandwich | yes | 18 | 1.6 % |
| Brownies | yes | 17 | 1.5 % |
| French_toast | yes | 13 | 1.2 % |
| Burrito | yes | 10 | 0.9 % |
| Quesadilla | yes | 7 | 0.6 % |
| Frankfurter_Sandwich | yes | 7 | 0.6 % |
| Taco | yes | 7 | 0.6 % |
| Pork_Chop | no | 4 | 0.4 % |

**Disjointness from every earlier set.** `disjointness.json` is a machine check of the 300 planned ids and of the render seeds (with their retry seeds) against every id and seed in: the queues and plans of nightgen v1 / v2 (`$P/nightgen/queue*.jsonl`,
`plan.json`, `manifest.jsonl`), of the pool-v2 nightgen plan (`$S/poolwide/nightgen_v2`), of nightgen2 (queue, plan, manifest: first sealed set s990000-s991999, validation s992200-s993257, train development s994200-s995369) and the listing of every
scene directory on scratch of 2026-12-04 21:00 EST (`results/confirm2cap/inputs/ids_in_use_scratch.txt`: 2637 ids, largest s995362; the listing covers the segbench / tdsim / lowring / simv2 / plating / valcap / valrep / traincap / confirmcap trees to depth 5).
The record (`results/confirm2cap/plan/disjointness.json`) says: `ok` true, 5146 distinct ids found in all sources together, the largest s995369 (a planned train id), no clashing id, no id outside s996000-s997999; render seeds in use 911, 921, 931, 951, 961, 971, 991-996 (and each +1000), no clash with 997 / 998 / 1997 / 1998.
Every planned id is outside every one of them and inside s996000-s997999; the seeds 997 / 998 (retry 1997 / 1998) occur in none of them. The validation repeats' derived seeds (scene seed + 1000003 x rep) are of another magnitude. Test fixtures of the
repository use ids s999000 / s999001 / s999999 only (outside the range).

### 1.3 Size: measured rates, margin

Target: 200 scenes in which the stock capture, capture 1 and both repeats pass every gate. `tools.seal2_sizing` (`results/confirm2cap/sizing.md`, `sizing.json`) combines the measured acceptance rates of the earlier captures:
* the generation chain accepts a plate scene almost always: 310 of 311 started plate scenes of the first set ended accepted (rate 0.9968; 1 scene ended without an accepted row);
* capture 1 and the stock capture pass every gate (the first set's 'both pass', identity tolerance B19): 285 of 310 in the first sealed set (0.9194), 95 of 107 in the validation capture (0.8879, Wilson 95 % 0.814-0.935: the lowest measured, used below);
* both repeats pass given that capture 1 passed: 92 of 95 validation scenes (0.9684; one repeat passes in 186 of 190 = 0.9789).

The product of the capture stages with the LOWEST measured rate of each is 0.8598 (with the first set's capture-1 rate: 0.8903). The generation chain is asked for **270 accepted plate scenes**: the expected number of scenes that pass all four captures is then 232.1 (lowest measured rates) to 240.4 (first-set rates) and P(at least 200) is 1.0 / 1.0 (binomial, rates taken as known; with 260 it would be 223.6 expected). Carrying the uncertainty of the rates as well (uniform-prior Beta posteriors, fixed seed, `posterior_predictive` in sizing.json), P(fewer than 200) at n = 270 is 0.0001 with the first set's capture-1 rate, 0.0002 pooled with the validation capture, and 0.0100 with the validation capture's rate alone (the most pessimistic reading); at n = 260 it would be 0.0013 / 0.0019 / 0.0394. 270 was chosen for that tail (the 10 extra scenes cost about 6.5 GPU-h); the queue holds 300 lines, so about 30 lines are a reserve for failed scenes and for an extension.
GPU estimate 174.2 GPU-h: generation 0.183 h per accepted scene (mean of the first set's accepted attempts), capture 1 0.190 h per render (first set; validation 0.121), repeats 0.136 h per render (validation repeats).

### 1.4 Food families no earlier set used

`tools.seal2_family_audit` (`results/confirm2cap/unused_families.md`, `.json`): the pool (pool v2) has 67 families (train 34, held-out 27, validation 6); 61 have an item in an accepted scene of some earlier generation manifest (nightgen v1 / v2, nightgen2 confirm / val /
train); **6 were never used: Banana, Omelet, Tortilla, Lasagna, Pasta_mixed_dishes (train split) and Corn_Stick (validation split)**. All 27 held-out families were used by the first sealed set, so the held-out pool has no unused family. The six cannot be included:
they belong to the train / validation splits (family-disjointness from training would be lost), and the plate rule `mesh_place.eligible` admits 0 of their meshes (Omelet: 1 of 7, a train mesh; Lasagna and Pasta_mixed_dishes are above the plate volume limit); taking them in
would need a change of the placement rules or of the split, i.e. generator or planner changes. The open-licence foods of `docs/OPEN_ASSETS.md` (12 accepted Poly Haven foods; categories not in the pool: lemon, lime, lychee, pomegranate, whole cake) are reachable
through the generator's own options (`--open-index`, `--asset-pool polyhaven_food`) but not through the planner of the first set, and their mass would come from a default density of 0.80 g/mL, not from the sheet weights the set's mass and calorie truth rests on: not included.
**Count of unused families included: 0** (6 exist, none usable).

### 1.5 The captures

* **T0** = the stock capture: the generation chain's 24-frame scan (`$S/seal2/ng/gen/scans/<sid>`), quality-gated by the chain's `synth.qa_gate` (a rejected first attempt gets one retry with seed + 1000).
* **Capture 1** = arm T2 of `docs/LOW_RING.md` section 0.3, exactly the first set's T2: the stock 24 frames (bit-identical camera) + 8 frames at about 20 degrees elevation (32 frames), rendered from the SETTLED stock spec (`synth.batch --lowring T2 --from-settled`, physics not re-run),
  128 spp, 1920 x 1440, `iphone_v2`, raw frames kept for the variants. `$S/seal2/T2/{specs,scans,raw}/<sid>`.
* **Captures 2 and 3** = the repeats defined in `docs/VAL_REPEAT.md` section 1 (same settled scene, same device, same person's scan-wide habits; an independent realisation of the start azimuth, the hand jitter of all 32 frames, the exported pose drift, the per-frame sensor
  noise and the exposure), rendered by `eval.valrep.patched_generator` UNCHANGED through `eval.seal2cap batch --rep K`. `$S/seal2/rep2/...`, `$S/seal2/rep3/...`. A repeat depends only on the settled stock scene (not on capture 1), so the three captures of a scene are
  rendered independently and in parallel; the claim-time device check replays the STOCK scan's finalize stream.
* **Sensor variants** (`lidar_v3b` nominal `v3b_nom`, high `v3b_high`; CPU, about 25 s per scene and variant, so all four captures get both): stock = the variants the generation finisher makes from the same render (linked into `var/<variant>/stock/<sid>`);
  capture 1 = `eval.confirmcap.make_variants` (seed 0) as in the first set; the repeats = the same device parameters (the persistent bias field, amplitude, mix, dropout of seed 0: `lidar_params` of the variants of all four captures are equal, checked) with the
  per-frame noise drawn FRESH from the repeat's own seed (gt.json `provenance.seed` = scene seed + 1000003 x rep), so the noise of the three captures is independent. Without that, the same seed would give every capture the same random numbers frame by frame.
  Unit test `test_repeat_variants_hold_the_device_and_draw_fresh_noise` runs the real `lidarsim_refinalize.build` on a fixture: equal `lidar_params`, different depth for the same raw frames, deterministic per seed.

### 1.6 Gates, acceptance, lists

Capture 1 and the stock capture: the fixed gates of `docs/CONFIRM_CAPTURE.md` section 3 (`eval.confirmcap.qa_scene`: files and decode, pose identity of the 24 shared frames, sensor identity, provenance, GT-pose gate, shared-frame sanity, error rows, `synth.qa_gate` without
sheets incl. E2_near_plane), with the round-off identity tolerance of amendment B19 (relative 1e-12, absolute 1e-12). Repeats: the gates of `docs/VAL_REPEAT.md` section 1.5 (`eval.valrep.qa_rep` against capture 1: scene identity, device identity, provenance, camera path, GT-pose, `synth.qa_gate`).
A repeat is judged only once capture 1 of its scene has a scan or a dead marker; if capture 1 died, the repeat gets the record `no_reference` (the scene fails anyway). Nothing is redrawn or repaired.
**Accepted scene = stock, capture 1, repeat 2 and repeat 3 all pass** (`confirm2_plates_all4.txt`). **Primary list** (rule fixed here, before generation): the first 200 scenes of `confirm2_plates_all4.txt` in the plan's queue order (`plan/queue.jsonl`: recipes alternate,
strata cycle); when more than 200 scenes pass, the rest are spare (listed, not part of the primary list); when fewer pass, the primary list is all of them and the controller ends with `SHORTFALL` instead of `COMPLETE` (extension procedure in the STATUS file).
Other lists: `confirm2_t2_both.txt` (stock + capture 1), `confirm2_rep2_ok.txt`, `confirm2_rep3_ok.txt`, `confirm2_failures.tsv` (every failed capture with class and reasons), `confirm2_plan_order.tsv`, `confirm2_e2only_{T2,rep2,rep3}.{txt,json}` (scenes that fail ONLY
E2_near_plane and the offending low frames, `scene<TAB>frame,frame`, as the first set's E2-only list), `confirm2cap_summary.{json,md}` (acceptance table, failure classes per capture, by recipe / layout / stratum / item count, family table, sensitivity counts, the metadata join).
As in the first set the lists are CONDITIONAL ON A CLEAR LOW-RING PATH in every capture they name (camera geometry and file / identity checks only, no outcome).
Dated note (2026-12-05, amendment R1 in section 6.1): a scene flagged by the metadata reap check (second accepted row, stock files newer than a capture or QA record, claim released after an acceptance) is excluded from every list above, and the primary list is then re-derived by the rule of this section.

### 1.7 Isolation

Nothing is written under `$S/nightgen2`, `$S/confirmcap`, `$S/frozen`, `$S/traincap`, `$S/valrep`, `$S/valcap`; the first set's inputs under `$S/nightgen2/inputs` and `plan` are only read (copied). Every command of `eval.seal2cap` refuses a scene id outside s996000-s997999, including the first
sealed set's (test `test_ids_and_selection_accept_only_the_new_range`). The module has no code path that writes or shows a picture; `synth.qa_gate` is run without `--sheet`; the QA reads RGB only to decode it and to compute a luminance ratio (as in the first set). No file listed in
`results/confirm/sealed/SEAL.json` is edited (`scripts/famm_seal_check.py` before every commit); every file of `pipeline/` and `scripts/` that the seal hashes is verified byte-identical in the deployed copy (section 2.2).

## 2. What runs

### 2.1 Code (all NEW files)

`pipeline/eval/seal2cap.py` (wrapper over the unchanged `eval.confirmcap` and `eval.valrep`), `pipeline/tools/{seal2_plan,seal2_clones,seal2_finalize,seal2_sizing,seal2_family_audit}.py`, tests `pipeline/tests/test_seal2{cap,_ctl,_finalize,_clones,_plan}.py`,
scripts `scripts/bouchet/c2_{lib.sh,gen.sbatch,fin.sbatch,ngctl.sh}` (CLONES of the nightgen2 chain scripts `ng2_{lib.sh,worker.sbatch,fin.sbatch,ctl.sh}` produced by `tools.seal2_clones` from the originals by exact text substitutions: the chain root `$S/nightgen2` becomes `$S/seal2/ng`, the plan directory `$S/seal2/plan`, logs `$S/seal2/logs`,
job names `c2_gen` / `c2_fin`, the status file `$S/seal2/STATUS_gen.md`, the one read of `SPLIT_v1.json`, two defaults of the control script (target 270, deadline 2026-12-10 09:00 EST); every other character of the generator command, the claim / retry / reap logic, the QA gate call and the
finisher is the first set's; `test_clones_are_original_plus_rules` fails on any drift), `c2_render.sbatch` (render worker, three captures), `c2_cpu.sbatch` (CPU stages), `c2_chain.sh` (post chains), `c2_ctl.sh` (controller), `c2_deploy.sh`, `c2_plan.sbatch`, `c2_smoke.sbatch`.

**Controller `c2_ctl`** (one CPU job, model `traincap_ctl.sh`; submitted with `--dependency=afterany:35740326`, the train development controller): starts the generation chain itself (`c2_ngctl.sh start`: array `c2_gen` at most 6 tasks, finisher `c2_fin`) unless its target is reached; every 180 s derives its state from files and the queue;
submits render waves (`c2_render`, nice 200, at most 12 tasks alive; a worker claims (scene, capture) pairs scene by scene in queue order and waits up to 10 min for new scenes while the chain is alive); runs ONE variants -> QA -> lists chain at a time and, once the chain has ended and every accepted scene has all
three captures or dead markers, ONE final chain (lists, E2-only lists, the frozen runner's layout check on all scans, the scorer's metadata join for the three captures, the consistency checks `tools.seal2_finalize`, marker `lists/FINAL_OK`); retries a dead capture once when the reason is infrastructure; restarts a generation chain that died before its
target (at most 3 times, then it finalizes with what exists); yields to other tracks (while a GPU job of another track waits for gpu_rtx6000 / gpu_h100 with the reason Resources / Priority / QOS, the render and generation throttles drop to 3 after 2 min and the render workers yield after 25 min; undone after 10 min);
keeps the GPU-hour account of its own jobs (sacct + per-scene seconds; sacct hours include the workers' start-up and idle waits, so they run above the work estimate of 174 GPU-h): RUNAWAY guards, not a throttle: generation stopped at 270 GPU-h, render arrays cancelled at 320 GPU-h; after 22.5 h it hands over to a successor controller (submitted at its start, cancelled at a real ending). Markers: `$S/seal2/ctl/DONE` (first word `COMPLETE`
= FINAL_OK and the target number of scenes pass all four captures; `SHORTFALL` = consistent but fewer; anything else is a failure), `$S/seal2/FAILED` for every ending but COMPLETE.

### 2.2 Which code ran

Deployed with `scripts/bouchet/c2_deploy.sh <commit>` (a `git archive` of a committed state) to `$S/seal2/code_<sha8>`, and every file of `pipeline/` and `scripts/` that `SEAL.json` hashes (793 files) is checked byte-identical in the deployed copy by `sha256sum -c` (`SEAL_VERIFY.txt` in the code directory). The generator `pipeline/synth/*` at the
deployed commit equals the sealed commit c07844f3 (`git diff c07844f3 HEAD -- pipeline/synth` is empty) and, compared with the commit that generated the stock captures of the first set (a55b8c4e, `code_pw8`), differs only in `--attempt0` (default 0: the same loop), the lowring / hemi arms, the recipe-v2 shared-frame check of
`lowring_batch.compose` and the robustness of `plating_metrics` (none on the stock generation path; `git diff --stat a55b8c4e c07844f3 -- pipeline/synth`: 4 files). Commits and code directories actually used: see section 4.

### 2.3 GPU plan and storage

At most 6 generation tasks + 12 render tasks (gpu_rtx6000, gpu_h100) after the train controller has ended; estimate and guards above. Scratch, measured 2026-12-04 21:00 EST (`getquota`): user 1109 GiB and 3,803,976 files on scratch, group limit 10,240 GiB; `df`: 8.9 TiB free. Per scene (the per-file sizes measured for the train development set, `docs/TRAIN_DEV.md` section 1):
stock 24.7 + 272.4 (raw) + 14.7 + 14.7 MiB, each of the three captures 32.1 + 373.2 (raw) + 0.2 + 2 x 19.5 MiB: about 1.6 GiB per scene with every raw frame, so about 0.43 TiB for 270 scenes at the peak, about 0.14 TiB once the captures' raw frames are deleted (the practice of the validation repeats: after QA, readiness and `FINAL_OK` have passed; a new variant of a capture then needs a re-render).
Scratch is purged after 30 days: the scans are not archived by this track.

## 3. Verification before launch

Everything below was done before the first CONFIRM-2 GPU job; numbers are from the files named.

1. **Unit and stub tests** (`cd pipeline && PYTHONPATH=..:. python3 -m pytest tests/test_seal2cap.py tests/test_seal2_ctl.py tests/test_seal2_finalize.py tests/test_seal2_clones.py tests/test_seal2_plan.py tests/test_seal2_render.py tests/test_seal2_cpu.py -q`: 73 passed, about 50 s, no cluster data): the id range and the refusal of every other id, the claim order (scene by scene, plan order) and the per-capture claim-time checks, the repeat variants (device held, noise fresh; real `lidarsim_refinalize.build` on a fixture), the lists / primary-list rule / acceptance table, the final consistency checks (every kind of inconsistency blocks `FINAL_OK`), the controller against stub squeue / sbatch / scontrol / scancel / sacct with the real `eval.seal2cap` and `c2_chain.sh` (completion, SHORTFALL, priority yield and restore, GPU guards, dead captures and the infrastructure retry, hand-over and its failure, a failing squeue, the queue used up, a failing refresh, DRY), the render worker (stub renders), the CPU stages (which captures each stage works on).
2. **The chain scripts are the first set's** (`tests/test_seal2_clones.py`, `tools.seal2_clones check`): `c2_{lib.sh,gen.sbatch,fin.sbatch,ngctl.sh}` equal `ng2_{lib.sh,worker.sbatch,fin.sbatch,ctl.sh}` plus the listed substitutions, nothing else.
3. **The sealed bytes ran**: `scripts/bouchet/c2_deploy.sh` checked 793 sealed files of `pipeline/` and `scripts/` byte-identical in every deployed copy (`SEAL_VERIFY.txt` of `$S/seal2/code_a1504418`, `code_56bdd5d5`, `code_b970329a` and `code_8146aa8e`; the controller and the chain run from `code_8146aa8e`, commit 8146aa8e).
4. **The plan reproduces**: the planner ran on the cluster (job 35769700 wrote `plan.json`, `queue_new.jsonl`, `plateonly_stats.json`, `id_map.json` and was cancelled in its last step, a per-family plate-eligibility table that loads every mesh of the pool: about 20 min and 7 GB; the post-processing alone, job 35771319, `POST_ONLY=1 SKIP_PLATEABILITY=1`) and twice locally from the same inputs: `plan.json`, `queue.jsonl`, `plateonly_stats.json` have the same sha256 on the cluster and in both local runs (`plan/seal2_plan_meta.json`, `plan/local_rerun_meta.json`); `assets_confirm.jsonl` equals the first set's file (sha256 50662c58...).
5. **Independent review** by a fresh agent that had only the code and the models (not my reasoning): eleven findings that mattered (DO_NOT_SCORE never created by the chain, a stale failure log failing a valid retried capture, a failing squeue read as "nothing queued", a scene left open after the target, the budget stop never ending in COMPLETE / SHORTFALL, a failing refresh skipping the hand-over, completion waiting for variants of failed scans, a successor starting with fresh state, the yield reasons, leftover `.tmp` scan directories, a used-up queue) plus test gaps; all were fixed and tested (commit 8146aa8e, tests named in the commit), except that the controller's own squeue guard cannot reach the one `squeue` inside the cloned `c2_ngctl.sh start` (a window of milliseconds; the controller calls it only when its own successful squeue shows no chain job).
6. **CPU smoke test** (job 35771349, `scripts/bouchet/c2_smoke.sbatch`): two planned scenes (the first recipe-v1 and the first recipe-v2 line of the queue: s996000 crowded, 3 items; s997000 crowded, 5 items) were generated on CPU by the unchanged generator (8 spp, no CUDA: MPM fell back to Bullet; 1566 s and 1410 s, rc 0, `gt.json` written) into the dry tag of the generation chain; the REAL clone finisher (`c2_fin.sbatch`, `sbatch` / `scancel` stubbed) accepted both (QA gate pass, `v3b_nom` made in 45 s for the two, `v3b_high` present, manifest rows `accepted` attempt 0 `dish plate` with the family metadata, lists and `sets_done` written, report written, 'chain ended', rc 0); the capture wrapper claimed 6 of 6 (scene, capture) pairs in the right order (s996000 T2 / rep2 / rep3, then s997000) with 0 dead markers, i.e. the claim-time checks of capture 1 and of the repeats (sensor replay of the stock finalize stream) pass on real stock scans of both recipes; settle-only replays through the real code path (the sampler replay, every equality check of `lowring_batch`, the replacements of `eval.valrep`): 6 of 6 ok, and the camera gates: 4 of 4 repeats composed, camera gates ok 4, spec equal beyond the camera 4, 0 problems, start-azimuth offsets 13.4-87.9 deg (`results/confirm2cap/smoke/`: `summary_0.tsv`, `drycheck.json`, `dry_log_tails.txt`, `STATUS.md` = the finisher's log, `smoke_job_log_excerpt.txt`). Not covered: any GPU render, the QA of the three captures on real renders, the variants of a repeat on real raw frames (the variant code is tested on a fixture), the controller with real queue states beyond the DRY cycle.
7. **Controller DRY run on the cluster** (job 35773358, `DRY=1`): the self-test (`sbatch --test-only` inside the job) passed, `config.env` and `sets_done` of the chain were found, one cycle with a failing-free `squeue`, the decision "DRY would run: c2_ngctl.sh start", state file written, nothing submitted (`$S/seal2/ctl_dry/ctl.log`).

## 4. Results

### 4.0 As submitted (stage 1, 2026-12-04 22:20 CST)

Controller `c2_ctl` = Slurm job **35777258** (CPU, partition day, 23 h), `--dependency=afterany:35740326` (the train development controller), code `$S/seal2/code_8146aa8e` = commit 8146aa8e, state at hand-off PENDING (Dependency), no CONFIRM-2 job on a GPU. Plan jobs 35769700 (cancelled in its last step) and 35771319 (post-processing), CPU smoke 35771349, controller DRY run 35773358.
`$S/seal2/ng/config.env`: `CODE_DIR` = code_8146aa8e, `NARRAY=30`, `CAP_RUN=6`, `TARGET_CONFIRM=270`, `TARGET_VAL=0`, `TARGET_TRAIN=0`, deadline 2026-12-10 09:00 EST, `VARIANTS=v3b_nom`, `VARIANTS_HIGH=v3b_high`, `HIGH_SETS="confirm val"`; `sets_done` = val, train. Controller defaults: render tasks at most 12, generation throttle 6, runaway guards 270 / 320 GPU-h, interval 180 s. Logged in `COORDINATION.md` (entries of 2026-12-04 20:40 and 22:20 CST, MAIN/seal2).

### 4.1 Results of the run

(To be filled by stage 2 from `results/confirm2cap/` after the chain has finished: the acceptance table, the counts by recipe / layout / stratum, the family table of the primary list, GPU hours, the code directories and commits that ran.)

## 5. Not verified / limits

* No GPU smoke test of the generation clone or of the renders was run before the train controller ended (the brief: nothing of CONFIRM-2 starts on a GPU before it); the CPU smoke test (section 3) exercises the planner's output with the unchanged generator and the capture path up to the render.
* The captures are rendered on whatever GPU type the queue gives (gpu_rtx6000, gpu_h100), as in the first set; whether RGB differences between captures depend on the GPU pair was not examined.
* The repeats hold the device and the person's scan-wide habits by design (`docs/VAL_REPEAT.md` 1.2-1.3): a consensus gain measured on them is a lower-bound-type estimate for the modelled sources.
* The lists are conditional on a clear low-ring path in every capture they name (camera geometry only); scenes with something close to a low camera path are under-represented.
* Generation seconds in the GPU estimate are those of the first set's accepted attempts (failed attempts cost extra).

## 6. Amendments (dated; nothing above this line was changed by them)

### 6.1 Amendment R1: scenes touched by the claim reaper are excluded (2026-12-05 about 01:50 CST = 02:50 EST; MAIN/reapcheck; written while the generation chain was running and before any list existed: at 02:48 EST 16 scenes accepted, none with a second accepted row, no reap line in the chain log, `results/reapcheck/confirm2_20261205_0248/`)

A scene with more than one accepted manifest row, or whose stock files are newer than one of its captures or QA records, or whose claim was released by the reaper after an acceptance, is excluded from every list; the check is metadata-only and is run before the lists are final.

Why: the generation chain's claim reaper (`reap_claims` in `c2_lib.sh`, byte-identical in this respect to `ng2_lib.sh` that ran the first sealed set, the validation set and the train development set) can release the claim of a first attempt that timed out after its retry was accepted; a worker then generates attempt 0 again and the finisher accepts it a second time, replacing the stock scan after the captures were rendered (it happened to one train scene, s994350, and was found only because the two instances had different item counts). `docs/REAP_CHECK.md` has the mechanism, the check of the first sealed set (no scene of its 285 plates was affected), of the validation set and of the train set (positive control), and the proposed fix. The chain of this set is NOT changed (it is running from its deployed copy `$S/seal2/code_8146aa8e`; its `reap_claims`, `gen_one` and `handle_batch` are textually identical to the first set's, checked with `diff` on the repository copies).
Operational definition: `scripts/bouchet/reapcheck.sh` with `PRESET=confirm2` on the cluster login node (bash, jq, gawk; no python), exact commands in step 1b of the stage-2 hand-off (`/home/nate/data/foodseg_main/seal2/STATUS.md`, copy `$S/seal2/STATUS.md`). It reads only the manifest columns scene / status / attempt / t_row, the chain-log lines of `ng/STATUS.md` and file modification times; it opens no scan, spec, `gt.json`, QA record or pipeline output and refuses the content comparison for this set. It reports each condition as a code: `A` (second accepted row), `Bafter` (claim released after an acceptance), `C:<capture>:gt|qa` (stock `gt.json`, `spec.json` or newest raw frame newer than a capture's `gt.json` or QA record, for capture 1 and both repeats) and, as other observations of the same defect, `R` (a generation started after an acceptance), `M` (stock `gt.json` or `spec.json` missing), `E` (stock file newer than the last accepted row), `W` (stock file outside the generation window of the accepted run) and `A2` (a rejected or failed row written after an acceptance); a scene with any of these codes is excluded. A claim released BEFORE the scene's acceptance (`B` alone) is the reaper's designed use and is not an exclusion.
Procedure when scenes are flagged: they are removed from every list file after the fetch (the unfiltered files are kept as `lists_prefilter/`), the primary list is re-derived by the rule of 1.6 (the first 200 scenes of `confirm2_plates_all4.txt` in queue order, so spare scenes move up), and section 4.1 states the counts before and after; no chain file, render or gate is changed. The first sealed set needed none of this (its flagged scenes are outside its lists); for scale, the check flagged 3 of its 357 accepted scenes, and 12 of the 357 were accepted through a retry (`results/reapcheck/summary.json`).
