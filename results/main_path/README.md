# Main path (`foodscan.main`) on Bouchet: geometry gate and real scans

Date 2026-11-26, branch `nov-checkpoint`, HEAD 572b55b7 plus this task's scripts. Deploy dir `$PROJ/demo_app/` (`scripts/bouchet/deploy_demo_app.sh`).

**Question.** Does the deployed main path (`foodscan.main`, `SETTINGS` fixed in main.py) reproduce the verified volume numbers, and what does it give end to end on the two real scans (VLM naming + SAM 3 + volume + calories)?

## Cluster wrapper
`sbatch $PROJ/demo_app/scripts/bouchet/main.sbatch SCAN_DIR OUT_DIR` -> `OUT_DIR/result.json`, `overlay.png`, last line `MAIN_DONE status=<status>`. It starts vLLM (Qwen3-VL-8B, envs/vlm), waits for /health, sets `OPENAI_BASE_URL`, then runs `python -m foodscan.main` in envs/thesis (naming happens inside it, before SAM 3), and stops vLLM on exit. Partitions `gpu_h100,gpu_h200`, 6 CPUs (the h200 partition caps at 6 CPUs/GPU, so demo.sbatch's 8 is rejected there).
**GPU memory:** vLLM `--gpu-memory-utilization 0.45` (option 1), not the 2-step flow. The run below fit and finished on both scans (SAM 3 ran beside vLLM), so `main.run` needed no names-only mode.

## Env check (envs/thesis)
Everything the merged stack imports was present except `openai` (naming's openai backend; naming used to run in envs/vlm). Installed `pip install openai==3.33.0` (the version in envs/vlm) into envs/thesis. It added exactly `jiter==0.19.0`, `openai==3.33.0`, `sniffio==1.3.1` and upgraded or removed nothing (freeze before/after diff in `$PROJ/demo_app_verify/thesis_freeze_{before,after}.txt`; `pip check` shows only the sam3 pins on numpy/tqdm/typing_extensions that were already there). Runbook line: `source activate $PROJ/envs/thesis && pip install openai==3.33.0`.

## Geometry gate (oracle mode: GT masks + category name, MF3D held-out n=63 and NV-3D clean n=99)
Harness `pipeline/eval/main_oracle_gate.py` (+ `.sbatch`): the scans, names, masks and view handling of `eval.mf3d_e2e_run ... A --volume auto`, but through `foodscan.main.run`. Comparison script `gate_compare.py` (estimate = sum of `volume_ml` over items with `volume_envelope_ml > 0`, truth as in MERGE_VERIFY.md).

| run | jobs | MF3D held-out median APE | NV-3D clean median APE | per scan vs VERIFY_FINAL F run |
|---|---|---|---|---|
| recorded (VERIFY_FINAL.md) | 34834940 / 34834941 | 3.368 % | 2.173 % | |
| `poses=auto` (main.run as is) | 34837683 / 34837684 | 4.596 % | 4.139 % | 19/63, 39/99 identical (**miss**) |
| `poses="arkit"` (as the verified harness) | 34839324 / 34839325 | **3.368 %** | **2.173 %** | 63/63, 99/99 bit-identical (**pass**, 0.000 pp) |

**The first run missed the +-0.3 pp gate; cause found, nothing tuned.** `main.run` leaves `poses` at run_meal's default (`auto`). The simulated orbit scans step 12-17 deg between frames at synthetic timestamps, which `arkit_runaway` reads as a speed above 0.6 m/s, so `auto` swaps their (exact) ARKit poses for depth-odometry estimates. Diagnostic job 34839228 on `id-80-crispy-pork-rib-21g`: `run_meal.run(**SETTINGS, poses="arkit")` and the harness call give identical volumes (27.84 mL carved); `poses=auto` gives 0.08 mL (odometry poses, azimuth gap 39 vs 21 deg). So `SETTINGS` equal the verified config; the difference is the pose mode on fake scans. The gate script therefore forces `poses="arkit"` (default `--poses arkit`, a `functools.partial` on `run_meal.run`, main.py untouched), exactly what `mf3d_e2e_run` does (`POSES = "arkit"`). Real scans keep `auto` (their meta/timestamps are real; the two scans below were not flagged). This is a harness-fidelity fix, not a parameter change, but it is a judgement call: the first-run numbers are kept above.

## Real scans (`main.sbatch`, jobs 34838539 = 212836, 34838540 = 213105; both `MAIN_DONE status=ok`)
VLM names (vLLM Qwen3-VL-8B) were `kiwi` and `sweet potato` on both scans. Old = `results/demo_meal/<scan>` (midterm demo: pre-merge plane volume, no carve stack or pose refinement). Truth = `data/demo_truth.json` (kiwi 90.5 mL / 95 g, sweet potato 252 mL / 270 g). Job time 516 s (212836; 181 s of it vLLM start-up) and about 350 s (213105).

| scan | item | volume mL old -> new (truth) | mass g old -> new (truth) | kcal old -> new |
|---|---|---|---|---|
| 212836 | kiwi | 121.9 -> 101.5 (-17 %) (90.5) | 95.3 -> 101.5 (+7 %) (95) | 58.1 -> 61.9 |
| 212836 | sweet potato | 288.4 -> 261.1 (-9 %) (252) | 247.8 -> 287.2 (+16 %) (270) | 213.1 -> 247.0 |
| 213105 | sweet potato | 271.1 -> 224.3 (-17 %) (252) | 233.0 -> 246.7 (+6 %) (270) | 200.4 -> 212.2 |
| 213105 | kiwi | 103.7 -> 78.6 (**-24 %**) (90.5) | 81.0 -> 78.6 (-3 %) (95) | 49.4 -> 47.9 |

Only one per-item change exceeds 20 %: kiwi volume on 213105 (-24 %). The old number was the plane-support envelope (103.7 mL, the item's `volume_envelope_ml`); the new stack reports the carved volume (78.6 mL; envelope 88.0 mL), and the carve removes the hull excess a convex envelope adds, which is the verified stack's point (sub-5 % on held-out single items). Against truth the new volume is closer on three of four items; kiwi 213105 went from +15 % to -13 %. Mass and kcal changes are all within 20 % (largest: sweet potato 212836, +16 %, closer to the 270 g truth than before). Meal kcal totals: 212836 271.2 -> 308.9, 213105 249.8 -> 260.1. No per-item change was investigated beyond this.

## Caveats
- Two real scans, one kiwi and one sweet potato each; this is a smoke test of the pipeline end to end, not an accuracy estimate.
- Real-scan scans were not on scratch (purged); re-uploaded from `data/scans` (without `masks/`, `lift.npz`) to `$SCR/scans/`.
- The gate covers oracle masks and names only (geometry); SAM 3 and VLM quality are as measured elsewhere.
- `timings_s` in result.json is one `pipeline` stage (run_meal is monolithic).

## Files
`result.json` + `overlay.png` per real scan in `results/main_path/<scan>/`; scripts `scripts/bouchet/{main.sbatch,deploy_demo_app.sh}`, `pipeline/eval/main_oracle_gate.{py,sbatch}`, `gate_compare.py`. Cluster outputs: `$PROJ/demo_app_verify/main_out/{mf3d,nvc,mf3d_arkit,nvc_arkit}`, scratch `$SCR/main/<scan>`.
