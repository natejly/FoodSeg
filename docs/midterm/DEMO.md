# Midterm demo

Goal: show iPad scan -> fused 3D model -> per-item masks -> VLM names -> volume -> mass -> kcal/macros on the kiwi + sweet potato scans, then compare against the weighed truth. One script runs everything: `scripts/bouchet/demo.sbatch`. Numbers from the run to date (job 29970341) are in RESULTS.md section 7.

TODO(final run): the demo worker may change `demo_report.py` / `demo.sbatch` and add a combined summary figure. Re-check this file against them and fill the final job ID and timings.

## What the audience sees (planned order)
1. The capture app and a scan folder (`20261017_212836_scan`: 292 frames; `20261017_213105_scan`: 207 frames).

   ![Middle RGB keyframe of each scan: plate (left, 20261017_212836_scan) and paper towel (right, 20261017_213105_scan), each with a kiwi and a sweet potato.](figures/demo/212836_01_rgb_keyframe.png) ![Middle RGB keyframe of each scan: plate (left, 20261017_212836_scan) and paper towel (right, 20261017_213105_scan), each with a kiwi and a sweet potato.](figures/demo/213105_01_rgb_keyframe.png)

   *Middle RGB keyframe of each scan: plate (left, 20261017_212836_scan) and paper towel (right, 20261017_213105_scan), each with a kiwi and a sweet potato.*

2. Per scan, in `results/demo/<scan>/`: `01_rgb_keyframe.png` (middle masked frame), `02_segmentation.png` (SAM 3 instance overlay with legend of VLM names), `03_items_3d.png` (per-item 3D view, from `real_meal_viz.py`), `04_nutrition_table.png` (also `nutrition.md`, `nutrition.json`).

   ![SAM 3 instance overlay with the VLM names in the legend (sweet potato, kiwi): plate (left) and paper towel (right).](figures/demo/212836_02_segmentation.png) ![SAM 3 instance overlay with the VLM names in the legend (sweet potato, kiwi): plate (left) and paper towel (right).](figures/demo/213105_02_segmentation.png)

   *SAM 3 instance overlay with the VLM names in the legend (sweet potato, kiwi): plate (left) and paper towel (right).*


   ![Per-item 3D views with volume and predicted vs true mass: plate (left) and paper towel (right).](figures/demo/212836_03_items_3d.png) ![Per-item 3D views with volume and predicted vs true mass: plate (left) and paper towel (right).](figures/demo/213105_03_items_3d.png)

   *Per-item 3D views with volume and predicted vs true mass: plate (left) and paper towel (right).*

3. The table columns: item, volume, true volume, SAM 3D volume (if `results/sam3d_real/<scan>/volumes.json` exists, `pm` extent-matched median), mass, true mass, kcal, protein, carb, fat, plus a TOTAL row. The caption lists the names, whether they came from the VLM, model and latency, and the Nutrition5k dish-level baseline (mass, kcal at 0.319 m).

   ![Nutrition table, plate scan (212836): TOTAL 343 g predicted vs 365 g true, 271 kcal.](figures/demo/212836_04_nutrition_table.png)
   *Nutrition table, plate scan (212836): TOTAL 343 g predicted vs 365 g true, 271 kcal.*


   ![Nutrition table, paper-towel scan (213105): TOTAL 314 g predicted vs 365 g true, 250 kcal.](figures/demo/213105_04_nutrition_table.png)
   *Nutrition table, paper-towel scan (213105): TOTAL 314 g predicted vs 365 g true, 250 kcal.*

4. Comparison with truth (kiwi 95 g / 90.5 mL; sweet potato 270 g / 252 mL; meal 365 g; `data/demo_truth.json`) and the Nutrition5k baseline.

   ![Demo summary, plate scan (212836): input frame, SAM 3 segmentation, 3D items and mass/nutrition table.](figures/demo/212836_00_demo_summary.png)
   *Demo summary, plate scan (212836): input frame, SAM 3 segmentation, 3D items and mass/nutrition table.*


   ![Demo summary, paper-towel scan (213105): input frame, SAM 3 segmentation, 3D items and mass/nutrition table.](figures/demo/213105_00_demo_summary.png)
   *Demo summary, paper-towel scan (213105): input frame, SAM 3 segmentation, 3D items and mass/nutrition table.*


## Command
```bash
# on Bouchet, from the project dir after scripts/bouchet/sync.sh
sbatch scripts/bouchet/demo.sbatch                       # both scans
sbatch scripts/bouchet/demo.sbatch 20261017_212836_scan  # one scan
# pull results
rsync -a bouchet:/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/real_alt/demo/ results/demo/
```
Job settings: partitions `gpu_h100,gpu_h200`, 1 GPU, 8 CPUs, 64 GB, 1 h limit, node a1127u05n01 excluded. Output on scratch: `real_alt/demo/<scan>/` (figures, `nutrition.{md,json}`, `names.json`) and `real_alt/meal/<scan>/` (`result.json`, `run.log`, masks). A rerun overwrites.

Stages in `demo.sbatch`:
1. Preflight: at least 20 GB free on scratch; SAM 3 weights present in the offline HF cache; each scan has `meta.json` and `savedFrames` equal to the number of files in `rgb/` (catches half-uploaded scans, CHALLENGES.md B1).
2. Naming: vLLM serves Qwen3-VL-8B-Instruct (`gpu-memory-utilization 0.85`); `pipeline/eval/demo_names.py` picks 3 views (`pick_views(scan, 3)`), calls `naming.name_scan` and writes `names.json` (names, `latency_s`, model). Then vLLM is killed and the script waits for GPU memory to drop below 2 GB so SAM 3 can load. If vLLM does not start or naming fails, the script prints a WARNING and uses `FALLBACK_NAMES` ("kiwi,sweet potato"), with `names_source: fallback` written to `names.json`; otherwise `names_source: vlm`.
3. Pipeline: `python -m foodscan.run_meal SCAN --segment --names "<names>" --out result.json` (fusion, SAM 3 lift, volume, density, mass, local nutrition). Raw per-frame maps are not synced (`rsync --exclude raw`).
4. Report: `pipeline/eval/demo_report.py SCAN RESULT OUT --sam3d results/sam3d_real --truth data/demo_truth.json --names-json names.json` writes the four PNGs and the table.

Runtime: naming took 1.6-3.6 s per scan once the server was up (server start-up not included). TODO(final run): total wall time, per-stage times and node type for the final job.

## Prerequisites
- Cluster access: SSH to `bouchet` needs Yale Duo; the control master lasts 24 h, so authenticate before the demo. Project dir `/nfs/roberts/project/cpsc4900/cpsc4900_njl36`; scans in `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/real_alt/scans`. Do not run conda/python work on the login node; use `sbatch`.
- Offline weights on the cluster: SAM 3 and Qwen3-VL-8B in `checkpoints/hf_cache` (the script sets `HF_HUB_OFFLINE=1`), and the `envs/vlm` (vLLM) and `envs/thesis` environments.
- Data tables: `data/density/bulk_density.csv`, `data/nutrition_local.csv` (21 foods), `data/demo_truth.json`.
- Do not run the demo locally: SAM 3 needs a large GPU, and without masks `run_meal` falls back to geometric clustering that gives meaningless numbers (0.2 mL on 212836).

## Fallbacks (in order)
1. Pre-computed outputs on the laptop: `results/demo/<scan>/` (figures and tables from job 29970341; update after the final run), `results/real_meals/`, `results/sam3d_real/`, `results/real_alt/n5k/`.
2. If the cluster is down or Duo has expired: show the saved figures and the tables in RESULTS.md sections 4-7.
3. Last resort: slides of `results/demo/*/04_nutrition_table.png` and `results/real_meals/*/viz/summary.png`.

## Known failure modes during a live run
- vLLM does not start (foreign process on the GPU, see CHALLENGES.md A1-A3): the script continues with fallback names and says so in the log and `names.json`. Check `names_source` in the table caption before presenting it as VLM naming.
- Both items named kiwi: fixed (CHALLENGES.md C9); if it returns, look at the raw name pixel counts in `run.log`.
- Zero kcal: food missing from `nutrition_local.csv`; a missing food should give `None` and a warning (CHALLENGES.md C3).
- Scratch quota errors when syncing: exclude `masks/raw` (CHALLENGES.md A6).
- Weight source: the sweet potato is 270 g, confirmed by Nate 2026-10-18 (the Oct 17 report's 280 g was an error; CHALLENGES.md C8).

## Checklist before the demo
- [ ] Cluster login works, or the pre-computed fallback is on the laptop.
- [ ] Both scans pass the frame-count check (292 and 207).
- [ ] Demo run once end to end within 24 h; `results/demo/` refreshed from scratch.
- [ ] RESULTS.md section 7 matches the final `nutrition.json` (TODO(final run)).
- [ ] Figures open in advance: `results/demo/*/0?_*.png`, `results/sam3d_real/*/fig_*.png`.
