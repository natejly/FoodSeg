# NIGHTGEN: overnight self-running generation of plated food scenes (train / val / held-out)

Goal: keep generating synthetic plated scans with exact ground-truth volume while nobody is logged in, as data for a learned volume model. Everything resubmits itself on Bouchet. Nothing here runs SAM 3 or the volume pipeline.

`P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36`, `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`. Small files (STATUS, manifest, split, plan) live in `$P/nightgen/` (project file count is at 90 % of its limit, so nothing bulky goes there); scenes, state and logs in `$S/nightgen/` (scratch, purged after 30 days). Code is deployed to `$S/nightgen/code_<sha>`; the chain reads the active one from `$P/nightgen/config.env` (`CODE_DIR`).

## Check progress / stop / resume

```
ssh ... bouchet 'tail -30 $P/nightgen/STATUS.md; squeue -u $USER -n nightgen_w0,nightgen_w1,nightgen_w2,nightgen_w3,nightgen_w4,nightgen_w5,nightgen_fin; wc -l $P/nightgen/manifest.jsonl'
ssh ... bouchet 'bash $S/nightgen/code_<sha>/scripts/bouchet/nightgen_ctl.sh status'
touch $P/nightgen/STOP                      # stop: no new scenes; running scenes finish, finisher drains and ends, nothing resubmits
rm $P/nightgen/STOP; bash .../nightgen_ctl.sh start    # resume (start only submits slots that have no job queued)
```
`manifest.jsonl` has one line per ended scene attempt (`status` accepted / rejected / gen_failed / finalize_failed); the finisher logs a `progress:` line every 15 min. The chain stops itself at: STOP file, deadline (default 2026-12-03 09:00 EST, `DEADLINE_EPOCH` in config.env), scene cap, GB cap, scratch group quota >= 70 %, or a generation failure rate above one third (>= 12 dead scenes). Edit `$P/nightgen/config.env` to change caps or deadline (read at the start of every job; `CODE_DIR` can also be repointed to a newer deployed commit).

## Design (self-resubmitting, no session needed)

* 6 worker slots (`nightgen_w0..5`, GPU, `scripts/bouchet/nightgen_worker.sbatch`), each a chain of 3-hour jobs. Each link submits its successor at its START with `--dependency=afterany:<this job>` (so a crash, time limit or cancel still continues the chain); a successor that finds STOP / deadline / cap / empty queue exits without resubmitting; a slot whose last 3 links died in under 10 minutes without a scene halts itself.
* A link loops: claim the next scene of `queue.jsonl` (atomic `mkdir` claim, stale claims of dead jobs are reaped at link start), render it, mark it ready. It stops claiming 22 min before its wall limit and caps one render at 40 min.
* 1 CPU finisher chain (`nightgen_fin`, partition `day`, `scripts/bouchet/nightgen_fin.sbatch`): QA gate (`synth.qa_gate`) on ready scenes; pass: finalize the sensor variants (`eval.tdsim_make`, from the same render) and write the manifest row; fail: scan moved to `$S/nightgen/gen/../rejected/<sid>.a<k>/` with `reason.txt`, raw dropped, ONE retry with seed + 1000 (queued for the GPU workers), second failure is final. It is also the watchdog: a worker slot with no job queued gets resubmitted; workers resubmit the finisher if it is missing.
* Partitions: `gpu_rtx6000,gpu_h100,gpu_h200` (1 GPU, 6 CPUs, 32 GB: `gpu_h200` rejects 8 CPUs per GPU). `gpu_b200` and the `gpu` (A40/L40S/A5000) partition exist but the recipe has not been run there, so they are not used. Per-user QoS limits (shared by all agents, all jobs run as the same user): rtx6000 16 GPUs, h100 32 GPUs / 12 jobs, h200 16 GPUs / 6 jobs.
* Courtesy: all GPU links `--nice=1000`, finisher `--nice=300`, so evaluation jobs of other agents (nice 0) are scheduled first. Concurrency 6 GPUs: same as the tdsim generation arrays (`%6`), small against the 16-GPU QoS caps; the generation is the only thing we run.

## Asset pool and split

Pool: the 56 MetaFood3D watertight meshes (`$P/mf3dplate/assets_mf3d.jsonl`), minus the 5 in `asset_rejects.json` (colour problems; 4 of them are single-mesh categories, 1 belongs to a category with a train mesh) = 51 meshes in 48 categories. The 16 "down-ranked" meshes (dull / dark / oversized texture, or duplicates) ARE served here (segbench excluded them from planned strata) and are flagged `usable_downranked` in `SPLIT.json`, so they can be filtered.

Split unit: food category (families merged so near-identical foods never straddle: chicken nugget / breast / tender / wings, tomato / tomato slice, baked / sweet potato), stratified by a shape kind computed from mesh extents and volume (floret, flat, piece, elongated, bulky; a heuristic, not a MetaFood3D label), about 70 / 15 / 15, seeded (`eval/nightgen_plan.py`; seed search over 60 candidates keeps all three groups buildable and the smallest group best supplied). `$P/nightgen/SPLIT.json` lists every mesh with split, status, kind and volume; `assets_{train,val,test}.jsonl` are what the generator receives, so a scene can only contain meshes of its own split.

| group | meshes | categories | scene ids |
|---|---|---|---|
| train | 33 | 32 | s910000-s910759 |
| val | 7 | 7 (Corn_Stick, Crab cake, Falafel, Kiwi, Tomato, Tomato_slice, Yeast_bread) | s920000-s920119 |
| held-out test | 11 | 9 (Avocado, Chicken_Nugget, Chicken_breast, Chicken_tender, Chicken_wings, Gyoza, Peach, Pork_Chop, Quickbread) | s930000-s930119 |

Held-out is small and chicken-heavy (5 of 9 categories are the chicken family): treat held-out numbers as a coarse check, not a benchmark with tight intervals. Existing evaluation scenes that contain ONLY held-out meshes (the rest mix splits, so they are not clean tests of a model trained on train meshes only): `s900001, s901002, s901011` (pilot), `s902015, s902019` (segbench), `s903027` (tdsim) = 6 scenes (`eval_scenes_heldout_only` in SPLIT.json; per-scene split sets in `eval_scenes`). Scenes mixing val and held-out meshes only: 8. Anything trained on the other pool meshes has seen the pilot / segbench / tdsim scenes' remaining meshes, so those sets are not held-out for a model trained on `train`.

Pool widening (assessment only, not done tonight; nothing here was measured beyond `selection.json`): MetaFood3D has 299 objects; 126 are watertight, 123 of them agree with the spreadsheet volume within 15 %, 89 survive the food filters (no liquids / piles / bowls, density 0.25-1.3, <= 22 cm, <= 700 mL, 52 categories), and the selection kept the best-agreeing instance per category (two for cookies, nuggets, strawberries, sushi, gyoza) = 56. So 33 more meshes pass every filter today (extra instances of existing categories: more shape variety for train, no new categories) and need extraction (~7 min job), the index step, collision decomposition (CoACD, ~15 min for 56), and the colour check that produced the reject list (a render + sheet + visual review); skipping that check would put purple / grey textures into the data. The 173 non-watertight objects are the large loss; whether the weld repair used by the index step can close more of them was not tested (needs the 3D_Mesh tar streamed once and a closure test per mesh; estimated hours, not minutes). New categories (the thing the held-out set needs most) only come from that second path or from excluded categories (soup, rice, piles) that need a different generator.

## Scene mix

Planned by `eval/nightgen_plan.py` (reuses `synth.segbench_plan` helpers) for every scene, sparse ones included, so the split is enforced even if a draw is resampled. Strata x dish cycle inside each split: mixed (distinct foods, touching), duplicates (2-5 copies of a small food + 1-3 others), lookalike (similar mean colour, up to dE 50 when the pool is small), sparse (7 mm clearance layout); plate and bowl equally. Crowded strata use `--mesh-layout crowded --mesh-gap-mm 0.1 0.4` (the gap segbench ran; it was chosen from a 2-scene test, not tuned), sparse use `--mesh-margin-mm 7`. When a split cannot build a stratum (small pools) the plan falls back and records the stratum actually built (`stratum` vs `planned_stratum` in plan.json / manifest): across all splits 26 sparse-plate and 17 lookalike-bowl scenes fell back to mixed. Items per scene in the plan: 2 to 6 (train 228 / 245 / 162 / 65 / 60 scenes with 2 / 3 / 4 / 5 / 6 items; val and test mostly 2-4); 7-8 item scenes did not come out because the hull-area budget (crowded plate 140 cm2 / bowl 70 cm2, sparse 80 / 40; a first 5-item bowl plan with budget 90 did not fit in the dry run and was lowered) limits items. Generator settings (the tdsim recipe): hard preset, MPM settle 2.0 s, 24 views, 128 spp, `iphone_v2` noise, `--mesh-only`, scale 0.95-1.05, `--keep-raw --no-amodal`. Seeds: 911 train, 921 val, 931 test (the generator derives per-scene randomness from seed and scene id); retry = +1000.

Queue order (`queue.jsonl`): 60 held-out and 60 val alternately, then blocks of 10 (8 train, 1 val, 1 test), strata cycling inside each split, so any prefix is balanced across strata and held-out / val fill first. Plan size 1000 scenes (760 / 120 / 120), more than one night can make.

## Per-scene outputs (all under `$S/nightgen/`)

* `gen/scans/<sid>`: the LiDAR scan (iphone_v2, 256x192, 24 frames, RGB, gt.json with item volumes / masses, gt/points.npz, masks), `gen/raw/<sid>` render-resolution frames (kept: needed to re-finalize), `gen/specs/<sid>`.
* `var/tdm/<sid>`: matched-structure TrueDepth (`truedepth_v1`, structure "matched", 640x480, no conf, `smooth_depth`), `var/tdclean/<sid>`: noise-free 640x480, `var/lidclean/<sid>`: noise-free 256x192. All from the same render: identical poses and RGB (symlinks into the LiDAR scan). Produced by `eval.tdsim_make` at the commit in `config.env`.
* `rejected/<sid>.a<k>/`, `qa/<sid>.json`, `state/` (claims, ready, retry, dead, per-scene generation json with host / GPU / seconds), `logs/` (Slurm and per-scene generation logs).
* To re-finalize other sensors later (CPU, ~20 s per noisy variant): `python -m eval.tdsim_make --gen $S/nightgen/gen --scenes LIST --out $S/nightgen/var --variants td,td_nopose,sens_...` (list: `--list-variants`). If storage ever has to shrink, delete `var/*` and keep `gen/{scans,raw,specs}`; or delete `raw` after variants exist.

## Caps and quotas (measured with `getquota` at 21:17 EST, 2026-12-02)

Scratch (group): 176 GiB used of 10240 GiB, 690,305 of 15,000,000 files. Project (group): 2502 of 4096 GiB, 4,513,120 of 5,000,000 files (90 %: nothing bulky is written there). Per scene about 0.3 GB (raw ~0.29 GB + LiDAR scan 0.03 GB, measured on tdsim) + variants. Caps: 1000 scenes and 500 GB of kept data (about 5 % of scratch quota, far above the 30 % free requirement; the chain also stops itself if the scratch group quota reaches 70 %), about 600 files per scene so under 0.6 M files at the cap.

## Next steps (not run tonight)

SAM 3 dumps and the volume pipeline compete for GPUs, so they are left for the day. Per split, make a list (`<tag>\t<scan dir>` lines from `manifest.jsonl` rows with `status == accepted`) and run the same commands as `scripts/bouchet/tdsim_README.md` steps 4-5 (`tdsim_stage.sbatch` STAGE=dump / run) with `--set` / list pointing at `$S/nightgen/gen/scans` (LiDAR) and `$S/nightgen/var/tdm` etc. The volume-model data spec is whatever `docs/VOLUME_MODEL.md` / `$P/volmodel/STATUS.md` say once written (neither existed when this was set up).

## Fairshare and throughput

See the section appended below by the launch notes.
