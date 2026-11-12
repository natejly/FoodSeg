# Synthetic v5 benchmark: noise model, split, held-out run, stress tests

Status 2026-11-12: noise model (iphone_v2) fitted and validated on 5 scenes; 150 held-out scenes generated and disjoint; single-item stress tests complete (`STRESS_IPHONE.md`);
the plated held-out run_meal evaluation is complete (`HELDOUT_V5.md`), including the independent 150-scene check of iphone_v2, which does NOT confirm the tilt and edge-bleed tuning (tilt 1.72 vs real 1.03, bleed 0.05 vs 0.33). Nothing here is committed.

## Files
| file | content |
|---|---|
| `sensor_table.md`, `sensor_v5_smoke.json`, `real_stats.json`, `v4_stats.json`, `global_plane_stats.json`, `depthstats_v5smoke.json`, `iphone_v1_fit.json`, `validate_analytic.*` | earlier work: real iPad statistics (7 usable scans), legacy and iphone_v1 columns |
| `sensor_table_v2.md` | real (median, min-max over 7 scans) / iphone_v1 / iphone_v2, every row of sensor_table.md plus the three global-plane rows; `tune_out/*.json` = raw per-scene stats of every tuning variant, `tune_variants.json` = variant definitions |
| `disjointness_smoke.txt`, `disjointness_heldout.txt` | split check output (smoke 5 scenes; held-out 150 scenes) |
| `HELDOUT_V5.md` | held-out run_meal evaluation (GT and SAM 3 masks; default, noise_adapt, shrink, learned correction; strict metric), jobs 33174560-67, commands |
| `heldout/` | raw report outputs (`rep_*.md/json`), learned-correction applicability evidence |
| `sensor_table_v2_150.md`, `sens150_scans_stats.json` | iphone_v2 sensor statistics of the 150 held-out scenes vs real spread |
| `STRESS_IPHONE.md`, `STRESS_IPHONE_tables.md`, `stress_depthstats_nv_i2.json`, `stress_chain_jobs.txt` | single-item stress tests with iphone_v2, full tables and job IDs |
| `SNAPSHOT.txt` | cluster code snapshot used for everything below |
| `lists_heldout.txt`, `gen_attempt1_failed.txt`, `heldout_jobs_*.txt` | scene list, scenes that failed the first generation attempt, job submissions |

## Snapshot
Cluster copy `~/project_cpsc4900/cpsc4900_njl36/resume_synthv5/code`, built by `scripts/bouchet/synthv5_push.sh`: commit 56096043, `pipeline/foodscan` from git HEAD EXCEPT `foodscan/volume.py` from the working tree
(uncommitted `gate_mode` / `FOODSCAN_GRAVITY_GATE_MODE=shrink`; default `hard` is behaviour-identical to HEAD; HEAD has no `shrink`, so the shrink runs need it), everything else from the working tree at 2026-11-12T18:33Z
(`SNAPSHOT.txt`). `run_meal.py`, `sam_replay.py`, `samlift_*` are HEAD versions (another agent edits them). Later single-file rsyncs: `synth/lidar.py` (final constants), `synth/spec_hard.py` (bug fix below), `eval/lidar_tune_v2.py`, `eval/runmeal_learned_run.py`.

## iphone_v2 (`synth/lidar.py`, `LidarParams.iphone_v2`, `PoseNoiseParams.sample(rng, "iphone_v2")`)
iphone_v1 plus: `edge_sigma_px` 1.5 -> 1.2; `min_range_m` 0.18 -> 0.12; `p_drop_dark` and `p_drop_spec` 0.3 -> 0.1; per-frame rotation step range 0.05-0.2 -> 0.3-0.9 deg rms (translation step unchanged).
Same random stream as v1 (per-scan sensor draws identical, only constants differ). legacy and iphone_v1 are unchanged (golden tests in `tests/test_lidar_profiles.py`; v1 golden taken before v2 existed).
Wiring: `synth.batch --noise-profile iphone_v2`, `synth.finalize --noise-profile iphone_v2`, `eval.mf3d_to_scan --noise-profile iphone_v2` (default `white` bit-identical, `tests/test_mf3d_noise_profile.py`).

Tuning method: raw frames of the 5 smoke scenes were re-rendered without amodal pass at 16 spp (`scripts/bouchet/synthv5_tune_render.sbatch`, job 33141740; the smoke's raw frames had been deleted), then re-finalized per variant on CPU
(`eval.lidar_tune_v2`, `scripts/bouchet/synthv5_tune.sbatch`, jobs 33144679, 33146596, 33147537) and measured by the same code as the real scans. Table: `eval.sensor_v2_report`.

| gap | real (min-max, 7 scans) | v1 | v2 | what it took |
|---|---|---|---|---|
| confidence 0 share | 0.009 (0.001-0.036) | 0.033 | 0.010 | `drop_mult` was not the lever (0.3 gave 0.028). Per-scene breakdown: up to 21 % of pixels of a scene were closer than 18 cm (camera next to a tall dish), plus dark pixels; min range and dark/spec probability were lowered |
| per-frame tilt, deg median | 1.03 (0.30-1.45) | 0.56 | 0.84 (seed 7: 0.90) | rotation step; tilt grows slowly (0.5 deg step -> 0.81, 0.7 -> 1.14). Stopped inside the real range, not at the median |
| edge bleed | 0.33 (0.25-0.40, n=2 scans) | 1.12 | 0.63 as defined; near-edge 0.27 | the original bleed definition is contaminated by dish rim / neighbours in plated scenes (clean-depth baseline 0.29, up to 5.4). Matched on bins -3..-1 and on the clean analytic scene (0.296) |

Caveats: 5 scenes only, scene-to-scene spread is large (tilt per scene 0.5-2.6 deg), so the median of 5 is noisy; the 150 scenes (job 33184972) are the independent check: see `sensor_table_v2_150.md` and HELDOUT_V5.md: conf-0 confirmed, tilt (1.72) and global-plane sigma (8.3 mm) overshoot, edge bleed (0.05) undershoots. 19 of 29 rows are inside the real range; the 10 outside are untouched v1 shortfalls (autocorrelation, high-pass autocorrelation, ramp shape, conf-2 share at edges).
The split of noise into sensor-fixed / world-fixed / per-frame parts is still assumed. Heavier pose rotation (0.3-0.9 deg steps) also raises sigma against a global plane (5.0 mm vs real 5.14, fine) but makes the pose-drift condition harsher than v1's.

## Held-out generation (150 scenes)
`scripts/bouchet/synthv5_gen.sbatch` (default noise now iphone_v2; `NOISE=iphone_v1` for the smoke), `SPLIT=test START=6000 N=10 SEED=5 --array=0-14`, job 33148124. Generator bug found: 28 of 150 scenes failed with IndexError in
`spec_hard.py` (`next(..., GREENS[3])` evaluates its default eagerly and foods_v5 has only 3 greens), i.e. exactly the scenes with a leafy green from a template; the 5-scene smoke had none. Fixed with `GREENS[min(3, len(GREENS) - 1)]` (no change for the default 6 greens), failed scenes regenerated (job 33158618), all 150 present.
Disjointness: `python -m eval.v5_split check inv.json --train gtrain,gval,v3train,v3val --held v5h --strict-generators --strict-templates` via `scripts/bouchet/synthv5_heldout_submit.sh check`: 0 mesh / 0 generator / 0 template overlap. HDRIs, tables, dish kinds shared with training (same generator and presets as v4).

## Run drivers
`synthv5_run.sbatch`, `synthv5_heldout_submit.sh`, `synthv5_apply.sh`, `eval.heldout_v5_report`, `eval.runmeal_learned_run --pose-refine-kw` (new). Note `run_meal --pose-refine-kw '{"noise_adapt": true}'` REPLACES the built-in kwargs (drops masks, raw points, object rule); `runmeal_learned_run` merges instead, as does the stress chain (full dict).

## Stress tests
`STRESS_IPHONE.md`. Render jobs 33148127 (NV-3D) and 33148128 (MF3D), drift 33148327, volume jobs 33148328-33148339 (`stress_chain_jobs.txt`). Result: no change from noise_adapt, small non-significant gain from shrink on MF3D; iphone_v2 noise itself costs 7 points on clean NV-3D (9.25 % vs 2.17 %).
Caveat: the clean rows are far worse than the legacy rows because the sim noise differs in kind (smooth, world-persistent, edge ramp), and because the carve sees sigma-hat 2.3 mm, below noise_adapt's 2.8 mm trigger. Whether real scans behave like this is not tested.

## Tests
From `pipeline/`: `PYTHONPATH=..:. python -m pytest tests -q` -> 325 passed, 22 skipped (`tests/test_level_plane.py` imports `pipeline.foodscan` and needs the repo root on the path; without it that module fails at collection, not related to this work).

## Files changed (uncommitted)
`synth/lidar.py`, `synth/finalize.py` (overrides arg, profile choice), `synth/batch.py`, `synth/spec_hard.py` (one-line fix), `eval/mf3d_to_scan.py` (`--noise-profile`, `--keys`), `eval/runmeal_learned_run.py` (`--pose-refine-kw`), new `eval/lidar_tune_v2.py`, `eval/sensor_v2_report.py`, `eval/heldout_v5_report.py`, `tests/test_lidar_profiles.py` (+4 tests), `tests/test_mf3d_noise_profile.py`, `scripts/bouchet/synthv5_{gen,run,push,tune,tune_render,stress_render,stress_vol,stress_chain,stress_tables,heldout_submit,apply}`.

## Held-out evaluation caveats (details in HELDOUT_V5.md)
- The learned correction is refused on this snapshot (foodscan hash mismatch); it was evaluated on results from `resume_rmlearn/code` (extra `rml_default_*` runs).
- The rml SAM runs look GT-masked (472 items, names equal GT); only HEAD `default/adapt/shrink_sam` are real SAM 3 results (33 % of GT items merged into blobs).
- `heldout_v5_report.py --strict` uses the largest-GT proxy (no lift overlap data kept).
- First sensor-stats job 33174601 failed (stale `lidar_tune_v2.py` on the cluster); rerun 33184972.
