# v7 plated synthetic test set (tag `v7h`): pre-registration (written before generation, 2026-11-30)

Purpose: ONE use, the final claim of the plated-volume effort (per-item median volume APE < 10%). v5h and v6h are spent.

## Rules
- **v7h is NOT opened** until a freeze commit names the frozen pipeline config: no dump, no mask, no overlay, no score, no viewing of any image or depth. Allowed before then: file counts, gt.json/meta.json/frames.jsonl parsing for the sanity and leakage checks, and the generator log.
- Guard: `v7h` is in `RESERVED` (`pipeline/eval/samlift_report.py`), so `samlift_report` refuses it without `--look` and `eval.sam3_lora.score` (and `seg_upgrade.compare`, which calls it) require a valid freeze marker with `"set": "v7h"` whose commit equals the run's git commit. Test: `test_v7h_reserved`.
- The freeze commit must name the pipeline config (SETTINGS / flags / adapter sha if any) and is made before any v7h dump. After the single look the set is spent; no re-runs with changed config.

## Spec
- N = 120 scenes, indices 8000-8119 (ids s008000..s008119), tag `v7h`. Collision check: dev/adapter-side indices 0-3089, v5 5000-5149, v6 7000-7149 (7150-7299 reserved by v6 extension, never generated). 8000-8119 is disjoint from all.
- Seed 7 (v6 = 6, adapter side {0, 2}, v5 per its sbatch; 7 is unused); scene rng = `default_rng([SEED, scene_index])`.
- Recipe = v6 unchanged (`scripts/bouchet/synthv6_gen.sbatch`): preset hard, physics mpm (mpm-time 1.0), 24 views, spp 64, noise `iphone_v2`, `--v5-foods`, generator synth-2.2. Driver `scripts/bouchet/synthv7_heldout_submit.sh gen`, 12 array tasks x 10 scenes, 1 GPU rtx6000 each, cap 10 GPU-h.
- Expected precision: median CI about +-5 points at N=120 (v6 at N=150 gave 7.9 on a strict-median effect scale; the claim threshold is a median < 10%).

## Asset policy
- Food meshes: `--split novel` (the 8 meshes of `splits_nv.json` `novel`: nv3d ids 36, 37, 52, 66, 82, 83, 84, 85). They are in no training scene (train/val/gtrain/v3train) and no dev scene, and unlike v5/v6 (split `test`, ids 11,12,13,14,16,29,34,39,67,69) they were not in either spent set. Caveat: the novel pool is narrow (8 meshes, 4 of them pork feet; sushi/rice-roll items) and was used in earlier spent sets (v3novel/v4novel/fresh_novel), not in any dev or training scene.
- Procedural generators, meal templates, dish kinds, HDRIs, tables: the generator has no pool option for these, so the v5-foods held-out set is reused without code changes. Overlap with dev/train is 0 for generators and templates (v6 leakage check, same pools); overlap with v5/v6 is 100% (disclosure, as for v6 vs v5). Not independent of v5/v6 in dish/generator variety, only in meshes and instances.
- Leakage checks to run after generation (`seg_v7_prep.sh`): split_check vs adapter train, val and dev (mesh, generator, template; scene ids; seeds/indices) must be zero overlap, else the set is void.

## Procedure
1. This commit (prereg + guard + scripts). 2. Fresh code dir `$PROJ/v7/code` from `git archive` of the prereg commit (COMMIT file, never sync.sh). 3. Generate to scratch `synthv7/heldout`. 4. Sanity + leakage; pull only gt.json, meta.json, frames.jsonl, batch_report. 5. `results/v7/V7.md`. Scratch purges after 30 days (~2026-12-30): copy the list, marker and deciding JSON into the repo before then.
