# VAL DEV table: the frozen pipeline arms on the 95 validation plate scenes (development set)

**Status: DEVELOPMENT data. Nothing in this document is a test result.** The 95 scenes are NOT sealed; they exist so that later work on calorie error can use a set larger than the 21 old development scenes.
The sealed test (the CONFIRM set, `docs/CONFIRM_PREREG.md`, run by `scripts/bouchet/frz_confirm.sh`) is a separate run: it was not touched, read or scored here, and no number below may be quoted as an effect size for it.
The frozen scorer prints its pre-registered labels as it always does (here H1 SUPPORTED, H2 NOT SHOWN, H3a SUPPORTED, H3b NO HARM, H4 NOT SHOWN, H5 SUPPORTED, ships FROZEN1; `results/frozen/val/summary.md`); on a development set of N = 95 < 100 they are informational and carry no weight for the sealed test.

**The set is narrow in foods.** All 95 scenes show one of five food families (falafel, kiwi, tomato / tomato slice, crab cake, yeast bread); none is a fresh family, so the fresh-versus-seen split is empty (section 2.2). The naming rates and the per-plate calorie errors below are numbers for these five foods: falafel alone carries 49.3 % of the true calories of the per-plate calorie population (section 2.3). They are not food-general rates.

## 1. What was run

* **Scenes.** The 95 plate scenes that pass every gate in both captures (`results/valcap/val_plates_both.txt`, docs/VAL_CAPTURE.md): stock capture `$S/nightgen2/gen/scans/<sid>` (24 frames) and low-ring capture T2 `$S/valcap/T2/scans/<sid>` (32 frames), generator sensor `iphone_v2` only (the main root; no sensor variants).
  381 scored GT items; recipe v1 50 / v2 45 scenes; strata mixed 25 / duplicates 25 / sparse 24 / lookalike 21; layout crowded 71 / sparse 24; 2-7 items per scene. The 12 scenes that fail only the near-plane gate (docs/VAL_CAPTURE.md section 2) are not in this set.
* **Arms (the frozen configuration, unchanged).** BASE (stock scan, shipped segmentation and 8B namer), CAP (T2 scan, shipped), SEG (stock, P8a + A1 + A5), FROZEN1 (T2, P8a + A1 + A5), NAM8 (T2, P8a + A1 with the 8B names); diagnostic rows GTM_T0 / GTM_T2 (GT masks and GT names through the shipped path) and ORN_T0 / ORN_T2 (oracle names and counts through the FROZEN-1 chain); then family M (masks first, docs/FAMILY_M.md) for BASE, CAP, SEG and FROZEN1 from the saved masks.
* **Code identity.** The frozen runner and scorer (`eval.frozen_run`, `frozen_gpu`, `frozen_a1`, `frozen_score`, `eval.famm_run`) ran UNCHANGED from a fresh deploy (`$S/valdev/code_15bda3e4`, `git archive` of the committed tree + the data tree of the sealed deployment): `python -m eval.frozen_config verify` of the 810 file hashes of `results/confirm/sealed/SEAL.json` against that deployment printed `seal verified (810 files)` (the two documents were taken from the sealed commit c07844f3; appendix A of the pre-registration was filled after the seal). Everything the validation layout needed is in NEW files: `pipeline/eval/valdev_{prep,kcal,table,kcal_family}.py`, `scripts/bouchet/vfz_*`, `scripts/valdev_post.sh`, `pipeline/tests/test_valdev.py` (25 tests). No file listed in SEAL.json was edited (`scripts/famm_seal_check.py` before every commit). Nothing under `$S/frozen/confirm`, no CONFIRM scene and no sealed output was read.
* **Scoring.** `python -m eval.frozen_score all --root $S/valdev/main --out .../score --meta META.json --variant iphone_v2` (development mode: no `--seal`), META.json built from `results/valcap/valcap_summary.json` by the sealing kit's own `frozen_seal.build_meta`. Scene-clustered percentile bootstrap, B = 10 000, seed 0 per statistic; differences are arm minus BASE, negative APE = better.
* **Chain and compute.** One dependency chain, job-name prefix `vfz_`: verify, prep (CPU array 32; GTM arms), gpu_a for T0 and T2 (8B namer + SAM 3 dump), mid (lift-a, bundle, BASE / CAP), gpu_b for T0 and T2 (A5 + pass-B dump), fin (SEG, FROZEN1, NAM8, ORN), kfb (kcal fallback), score, collect; after kfb: family M (mprep, m, mprice, mscore, mcollect). Submitted 2026-12-04 12:09 CST (13:09 EST); the arms and the pricing (kfb) were done at 17:11 EST and `vfz_done` wrote `$S/valdev/DONE` at 18:18 EST: 5 h 9 min wall, the last hour of it the family-M re-run described next. **GPU: 7 jobs, 3.27 GPU-hours** (GPUs x elapsed from sacct, `jobs_sacct.tsv`; budget 15): gpu_aT0 1.04, gpu_aT2 1.13, gpu_bT0 0.19, gpu_bT2 0.62, kfb 0.05 and 0.12 for each of the two `mprice` jobs. **Crash accounting: 0 crash rows.** All 855 automatic cells (9 arms x 95 scenes) and all 380 family-M cells (4 x 95) ended with status `ok` and an empty `failure_reason`; `crash_rows.csv` and `famm/m_rows/crash_rows.csv` hold only their header; no cell was re-run and no result file was edited by hand. Jobs: 142 COMPLETED, 32 FAILED and 1 CANCELLED (the last two are the family-M submission error below, not a pipeline failure). **GPU types:** gpu_aT0, gpu_aT2, gpu_bT2 and kfb ran on H200; gpu_bT0 (A5 and the pass-B SAM 3 dump of the stock capture, i.e. the SEG arm) ran on an H100 (`jobs_sacct.tsv`; the job script allowed three types). Other sessions have seen SAM 3 output differ between GPU types (COORDINATION.md, MAIN/realready and MAIN/realsub, 2026-12-04), so SEG may differ slightly from an H200 run; this was not measured.
* **One deviation, recorded** (COORDINATION.md, MAIN/valdev entries of 2026-12-04 16:16 and 16:19 CST; `$S/valdev/STATUS.log`). The first version of `vfz_all.sh` expanded `--auto-root $ROOT` and `--a5-root $ROOT` after the `ROOT=$M_ROOT` of the same prefix-assignment list, so all 32 tasks of the first family-M array `vfz_m` (35729006) stopped within 3-9 s at the root check of `eval.famm_run` ("the family-M root must not be the automatic root"): no cell started, nothing was written, no number is affected. The pending first `vfz_mcollect` (35729009, the same error in `--a5-root`) was cancelled. Re-submitted with literal paths and the chain's flags: `vfz_m` 35745812, `vfz_mprice` 35745813, `vfz_mcollect` 35746110 (`vfz_mscore` 35729008 and `vfz_done` 35729010 re-linked). The first `vfz_mprice` (35729007) had already started on the still empty M root; it read 48 finished M cells and repriced none (the stage writes a file only when it reprices an item); the second one repriced none of the 380 cells (no LLM call was needed, so the GPU type of its partition, an RTX PRO 6000, cannot matter). `vfz_all.sh` is fixed (`AUTO_ROOT`, commit 78ccd2ce). Frozen code, sealed files and the automatic-arm jobs were not touched. The other chain deviations (afterok links, array throttle 32, `vfz_mprep` replaced) are in `/home/nate/data/foodseg_main/valdev/STATUS.md`.

## 2. The table (95 scenes, 381 items, generator sensor)

The tables of this section are copied from `results/frozen/val/tables.md` (built by `eval.valdev_table` from the scorer's rows; the numbers are also in `tables.json`). Intervals: 95 % scene-clustered percentile bootstrap, B = 10 000. Median APE and median signed error are per item (381 items); RNRI = right name on the right item, at the exact and the price level (every arm found all 381 items, so the name accuracy among found items equals RNRI); per-plate kcal = median absolute (and signed) percentage error of the predicted plate calories on the 55 scenes of the kcal population (complete truth, no mass-suspect item; 226 items per arm); item mass APE on the 335 items of the mass population (the same items for every arm). N = 95 is below the pre-registered N_min = 100.

### The five automatic arms

| arm | scenes | items | median APE % | median signed % (found) | RNRI exact % | RNRI price % | name acc found exact % | name acc found price % | per-plate kcal APE % | per-plate kcal signed % | item mass APE % | item mass signed % (found) | per-plate mass APE % | per-plate mass signed % | extras / scene | crashed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 95 | 381 | 10.9 [9.9, 12.8] | 5.1 [2.2, 8.5] | 21.3 [16.4, 26.4] | 33.3 [27.6, 39.2] | 21.3 [16.4, 26.4] | 33.3 [27.6, 39.2] | 53.0 [44.0, 56.2] | -50.5 [-55.8, -39.1] | 22.7 [19.8, 25.5] | -1.1 [-7.0, 5.8] | 12.9 [8.0, 16.0] | 2.3 [-5.8, 6.3] | 0.24 | 0 |
| CAP | 95 | 381 | 10.2 [9.2, 11.5] | 0.3 [-2.9, 1.9] | 22.3 [17.6, 27.2] | 34.4 [29.3, 39.6] | 22.3 [17.6, 27.2] | 34.4 [29.3, 39.6] | 52.5 [47.7, 63.3] | -49.4 [-56.2, -36.8] | 21.2 [18.2, 25.2] | -6.3 [-8.7, -1.3] | 13.8 [11.1, 16.9] | -1.1 [-9.5, 7.7] | 0.41 | 0 |
| SEG | 95 | 381 | 10.2 [8.9, 11.8] | 6.0 [2.7, 9.5] | 27.0 [22.5, 31.5] | 40.9 [36.2, 45.8] | 27.0 [22.5, 31.5] | 40.9 [36.2, 45.8] | 27.4 [20.2, 34.8] | -22.1 [-32.7, -17.6] | 19.5 [17.1, 22.9] | -16.8 [-19.5, -14.0] | 12.7 [9.9, 16.7] | -12.1 [-16.5, -9.2] | 0.01 | 0 |
| FROZEN1 | 95 | 381 | 9.6 [8.3, 10.5] | 0.9 [-1.6, 3.0] | 29.1 [24.6, 33.8] | 42.0 [37.2, 46.9] | 29.1 [24.6, 33.8] | 42.0 [37.2, 46.9] | 26.3 [22.7, 32.4] | -22.7 [-31.3, -13.6] | 20.0 [18.0, 22.4] | -18.4 [-20.7, -15.7] | 14.5 [12.4, 17.1] | -14.3 [-16.8, -11.9] | 0.11 | 0 |
| NAM8 | 95 | 381 | 9.6 [8.2, 10.5] | 0.9 [-1.6, 3.0] | 24.7 [19.8, 29.6] | 40.9 [35.9, 45.9] | 24.7 [19.8, 29.6] | 40.9 [35.9, 45.9] | 47.7 [31.0, 51.2] | -45.2 [-50.7, -29.7] | 19.6 [16.9, 21.6] | -6.0 [-8.1, -1.3] | 13.6 [12.6, 16.5] | -3.0 [-11.8, 2.6] | 0.11 | 0 |

### Diagnostic rows (GT masks and GT names, or oracle names: not automatic arms)

| arm | scenes | items | median APE % | median signed % (found) | RNRI exact % | RNRI price % | name acc found exact % | name acc found price % | per-plate kcal APE % | per-plate kcal signed % | item mass APE % | item mass signed % (found) | per-plate mass APE % | per-plate mass signed % | extras / scene | crashed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| GTM_T0 | 95 | 381 | 11.0 [9.0, 12.8] | 7.5 [5.1, 11.1] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 9.8 [5.9, 11.5] | 5.4 [-0.1, 10.8] | 14.1 [11.2, 15.5] | 2.5 [-0.9, 4.9] | 8.7 [5.6, 11.1] | 4.4 [-1.5, 9.5] | 0.00 | 0 |
| GTM_T2 | 95 | 381 | 9.2 [7.6, 10.5] | 2.4 [-0.6, 4.1] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 7.6 [5.7, 9.4] | 2.3 [-0.5, 5.5] | 13.7 [11.3, 16.0] | -3.2 [-6.0, -0.7] | 7.8 [6.3, 9.9] | -1.4 [-5.6, 1.9] | 0.00 | 0 |
| ORN_T0 | 95 | 381 | 10.2 [8.9, 11.8] | 5.9 [2.7, 9.5] | 97.9 [95.7, 99.5] | 100.0 [100.0, 100.0] | 97.9 [95.7, 99.5] | 100.0 [100.0, 100.0] | 8.7 [5.7, 9.4] | 4.4 [0.1, 9.2] | 14.5 [12.2, 16.4] | 0.4 [-2.3, 4.1] | 9.0 [6.7, 10.2] | 2.3 [-2.8, 8.6] | 0.02 | 0 |
| ORN_T2 | 95 | 381 | 9.7 [8.3, 10.5] | 0.9 [-1.6, 3.0] | 97.9 [95.8, 99.5] | 100.0 [100.0, 100.0] | 97.9 [95.8, 99.5] | 100.0 [100.0, 100.0] | 7.5 [5.4, 9.0] | 1.2 [-2.4, 4.3] | 13.9 [11.9, 16.4] | -4.4 [-6.9, -1.9] | 8.2 [5.3, 10.1] | -2.9 [-6.5, 0.6] | 0.12 | 0 |

### Paired differences against BASE (scene-clustered 95 % CI)

| arm | median APE (points) | median signed (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) | item mass APE (points) | per-plate mass APE (points) |
|---|---|---|---|---|---|---|---|
| CAP | -0.7 [-2.3, +0.3] | -4.9 [-7.9, -2.5] | +1.0 [-1.8, +3.9] | +1.0 [-3.2, +5.0] | -0.5 [-5.8, +9.7] | -1.5 [-4.0, +1.2] | +0.9 [-2.8, +5.2] |
| SEG | -0.7 [-1.8, -0.2] | +0.9 [+0.1, +2.4] | +5.8 [+1.1, +10.3] | +7.6 [+1.6, +13.4] | -25.6 [-34.8, -14.5] | -3.2 [-6.6, +0.6] | -0.2 [-4.6, +5.6] |
| FROZEN1 | -1.3 [-3.0, -0.4] | -4.2 [-6.9, -1.8] | +7.9 [+3.4, +12.3] | +8.7 [+3.0, +14.0] | -26.7 [-32.3, -15.6] | -2.7 [-6.0, +0.5] | +1.6 [-2.1, +7.1] |
| NAM8 | -1.3 [-3.0, -0.4] | -4.2 [-6.9, -1.8] | +3.4 [-0.5, +7.5] | +7.6 [+2.3, +13.0] | -5.3 [-21.0, +1.3] | -3.1 [-6.1, -0.5] | +0.6 [-2.4, +5.6] |

Mass error population: kcal_ok scenes, true mass not mass_suspect; 335 items (the same items for every arm; a missed item counts APE 100).  With the mass-suspect items included: BASE 22.8 [20.0, 25.2]; CAP 21.8 [19.7, 25.4]; FROZEN1 20.9 [18.8, 23.1]; NAM8 19.9 [18.0, 21.9]; SEG 20.4 [18.3, 24.0] (381 items).

Consistency check: the 3429 scored rows of kcal_inputs.csv agree with the scorer's rows_items.csv in every compared column (volume APE and signed error, kcal APE, name levels, found flag, names, true and predicted kcal, true volume): OK.

Reading (descriptive; development data):

* **Volume.** The median item volume error falls from 10.9 % (BASE) to 10.2 % (CAP, SEG) and 9.6 % (FROZEN1, NAM8); paired against BASE: CAP -0.7 [-2.3, +0.3], SEG -0.7 [-1.8, -0.2], FROZEN1 and NAM8 -1.3 [-3.0, -0.4] points. The low-ring capture mainly removes the volume bias: the median signed error goes from +5.1 [2.2, 8.5] % (BASE) to 0.3 [-2.9, 1.9] % (CAP) and 0.9 [-1.6, 3.0] % (FROZEN1), paired -4.9 [-7.9, -2.5] and -4.2 [-6.9, -1.8] points; the segmentation chain alone on the stock capture (SEG) leaves it at 6.0 [2.7, 9.5] %. Item mass follows volume (BASE 22.7 [19.8, 25.5] %, FROZEN1 20.0 [18.0, 22.4] %, paired -2.7 [-6.0, +0.5]: the interval includes 0).
* **Naming.** The closed-list namer A5 lifts right-name-on-right-item at the price level from 33.3 % (BASE) to 40.9 % (SEG) and 42.0 % (FROZEN1), paired +7.6 [+1.6, +13.4] and +8.7 [+3.0, +14.0] pp (exact level: 21.3 to 27.0 and 29.1 %, paired +5.8 [+1.1, +10.3] and +7.9 [+3.4, +12.3] pp). NAM8, the FROZEN1 chain with the shipped 8B names, reaches 40.9 % at the price level (+7.6 [+2.3, +13.0] pp) but only 24.7 % exact (+3.4 [-0.5, +7.5] pp): at the price level most of the gain comes with the segmentation and assignment chain (P8a + A1); A5 adds +1.0 [-2.9, +4.9] pp (price) and +4.5 [-0.5, +9.3] pp (exact) over it (FROZEN1 minus NAM8, section 3). Absolute naming is low: the best arm names 29 % of the items exactly and 42 % at the price level, because the SigLIP 2 shortlist holds the true name in its top 10 for only 53.0 [48.3, 57.6] % (exact) and 62.7 [57.9, 67.5] % (price) of the items (table below; DEV: 78.8 % and 87.9 %).
* **Calories.** Per-plate calorie error is 53.0 % (BASE), 52.5 % (CAP), 47.7 % (NAM8), 27.4 % (SEG), 26.3 % (FROZEN1); paired against BASE SEG -25.6 [-34.8, -14.5] and FROZEN1 -26.7 [-32.3, -15.6] points, CAP -0.5 [-5.8, +9.7] and NAM8 -5.3 [-21.0, +1.3] (both include 0). The capture does not move calories; the A5 names do (FROZEN1 minus NAM8 -21.4 [-25.8, -4.2] points, while the exact-name rate differs by +4.5 [-0.5, +9.3] pp). Every automatic arm under-estimates plate calories (median signed -50.5 % for BASE, -22.7 % for FROZEN1); with the true names and counts (ORN_T2) the signed error is 1.2 [-2.4, 4.3] % and the per-plate error 7.5 [5.4, 9.0] %, with GT masks and names (GTM_T2) 7.6 [5.7, 9.4] %: what is left on this set is naming, through the kcal per gram of the name (section 2.3).
* **Intervals.** The scene is the unit of independence. The scorer's family-clustered sensitivity intervals have five clusters and are wide (H1 -1.3 [-5.2, -0.2], H3a +7.6 [-5.0, +26.2]; `summary.md`): say nothing about generalisation across foods.

### The SigLIP 2 shortlist of A5 against the truth (recall of the true name, VAL beside DEV)

| set | capture (arm) | items | true name in the top 10: exact % | price % | true name is the top candidate: exact % | price % | the arm's final name right: exact % | price % |
|---|---|---|---|---|---|---|---|---|
| VAL (95 scenes) | T0 (SEG) | 381 | 53.0 [48.3, 57.6] | 62.7 [57.9, 67.5] | 31.8 [27.4, 36.1] | 34.9 [30.5, 39.4] | 27.0 [22.5, 31.5] | 40.9 [36.2, 45.8] |
| VAL (95 scenes) | T2 (FROZEN1) | 381 | 52.8 [48.2, 57.2] | 63.0 [58.3, 67.7] | 31.2 [26.8, 35.6] | 34.4 [29.7, 39.1] | 29.1 [24.6, 33.8] | 42.0 [37.2, 46.9] |
| DEV (21 scenes) | T0 (SEG) | 66 | 78.8 [69.7, 87.1] | 87.9 [78.8, 95.5] | 28.8 [16.2, 42.2] | 50.0 [35.5, 64.2] | 60.6 [47.8, 74.6] | 71.2 [56.1, 86.2] |
| DEV (21 scenes) | T2 (FROZEN1) | 66 | 77.3 [68.1, 86.2] | 87.9 [80.9, 95.0] | 27.3 [14.5, 40.8] | 50.0 [36.2, 63.5] | 59.1 [45.7, 73.0] | 71.2 [56.3, 85.9] |

### 2.1 Automatic order against family M (masks first), same 95 scenes

One line per arm (`famm/famm_dev.md`; M = the saved masks of the automatic run given to `run_meal` first, docs/FAMILY_M.md; M minus automatic is paired by item, scene-clustered). Exploratory, no label.

| arm | median APE %: automatic | M (masks first) | M minus automatic (points) | median signed %: automatic | M | M minus automatic (points) | per-plate kcal APE %: automatic | M | M minus automatic (points) | RNRI price %: both | refinement decision flips |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 10.9 [9.9, 12.8] | 11.9 [9.6, 13.5] | +1.0 [-0.4, +1.6] | 5.1 [2.2, 8.5] | 6.5 [3.4, 9.3] | +1.4 [+0.1, +2.9] | 53.0 [44.0, 56.2] | 52.9 [39.4, 56.0] | -0.1 [-3.0, +0.3] | 33.3 | 5 of 95 |
| CAP | 10.2 [9.2, 11.5] | 10.8 [9.1, 11.7] | +0.6 [-0.4, +1.2] | 0.3 [-2.9, 1.9] | -0.5 [-3.5, 1.7] | -0.7 [-2.6, +1.2] | 52.5 [47.7, 63.3] | 52.9 [48.0, 63.9] | +0.4 [-1.2, +7.5] | 34.4 | 6 of 95 |
| SEG | 10.2 [8.9, 11.8] | 10.6 [8.5, 12.5] | +0.4 [-0.7, +1.4] | 6.0 [2.7, 9.5] | 7.3 [4.8, 10.0] | +1.3 [+0.2, +2.6] | 27.4 [20.2, 34.8] | 27.0 [19.8, 35.6] | -0.3 [-4.9, +1.6] | 40.9 | 5 of 95 |
| FROZEN1 | 9.6 [8.3, 10.5] | 10.0 [8.3, 11.1] | +0.4 [-0.5, +1.2] | 0.9 [-1.6, 3.0] | 0.4 [-2.5, 3.3] | -0.4 [-2.3, +1.4] | 26.3 [22.7, 32.4] | 27.2 [23.8, 34.8] | +0.9 [-0.8, +4.6] | 42.0 | 6 of 95 |

Naming is the automatic run's in both orders: the name set and counts are the automatic run's own (SEG-M and FROZEN1-M re-run A1 on the new lift), and RNRI is identical at the exact and the price level for all four arms (price level 33.3 / 34.4 / 40.9 / 42.0 %; `famm/famm_dev.json`), so only volumes and the refinement decision differ. Masks first costs +0.4 to +1.0 points of median APE (no interval excludes 0), moves the signed error by +1.3 (SEG) and +1.4 (BASE) points (intervals exclude 0) and flips the refinement decision (refine / refused) in 5 or 6 of 95 scenes per arm; the carve gate agrees in 94 of 95 scenes, and 90 to 121 of 381 items change by more than 2 % (`famm/famm_dev.md`). The contrasts replicate inside M: C1 (FROZEN1-M minus BASE-M) -1.9 [-3.7, -0.1] points against -1.3 [-3.0, -0.4] in the automatic order; the difference of the two primary contrasts is -0.6 [-1.6, +0.9] points. Per-plate calories are unchanged within the intervals.

### 2.2 Fresh versus seen families, recipe, mesh origin

All 95 scenes are family `seen_only`: the validation split has five families (Falafel, Kiwi, Tomato / tomato slice, Crab cake, Yeast bread), none of them fresh (docs/VAL_CAPTURE.md section 0). **The fresh-versus-seen split is therefore empty by construction** (0 fresh items, 381 seen items); the scorer's rows S3 hold nothing. What the set offers instead is the split by mesh origin (295 items are meshes that were not in the old 51-mesh pool, 86 are from it), by recipe (v1 / v2), by stratum and layout, and by family.
The family-clustered intervals of `summary.json` use five clusters and say nothing.

Condensed from the "by ..." tables of `tables.md` (BASE and FROZEN1 only; the paired columns are FROZEN1 minus BASE; the full tables with all five arms are in `tables.md`; "sparse" layout and "sparse" stratum are the same 77 items):

| split | level | items (scenes) | BASE median APE % | FROZEN1 median APE % | paired FROZEN1 - BASE: APE (points) | BASE RNRI price % | FROZEN1 RNRI price % | paired RNRI price (pp) |
|---|---|---|---|---|---|---|---|---|
| recipe | v1 | 197 (50 scenes) | 10.2 [8.8, 12.3] | 8.7 [7.3, 10.2] | -1.5 [-2.8, -0.3] | 33.0 [25.1, 41.4] | 39.6 [33.5, 46.3] | +6.6 [-1.1, +13.7] |
| recipe | v2 | 184 (45 scenes) | 12.8 [9.9, 15.3] | 10.4 [8.4, 12.2] | -2.4 [-4.3, +0.0] | 33.7 [25.3, 42.3] | 44.6 [37.3, 51.9] | +10.9 [+2.7, +19.0] |
| mesh origin | new mesh (not in the old pool) | 295 (95 scenes) | 11.8 [10.3, 13.5] | 9.5 [8.1, 10.8] | -2.4 [-3.8, -0.7] | 34.9 [29.1, 40.9] | 44.4 [38.9, 50.0] | +9.5 [+2.7, +16.0] |
| mesh origin | mesh from the old 51-mesh pool | 86 (58 scenes) | 8.6 [5.9, 12.9] | 9.6 [6.8, 11.8] | +1.1 [-2.3, +3.2] | 27.9 [17.0, 40.0] | 33.7 [23.2, 45.4] | +5.8 [-4.6, +16.5] |
| stratum | duplicates | 117 (25 scenes) | 11.4 [9.7, 16.4] | 10.4 [7.8, 13.8] | -1.1 [-4.1, +1.0] | 33.3 [19.8, 47.3] | 47.9 [34.7, 61.5] | +14.5 [+1.7, +26.1] |
| stratum | lookalike | 78 (21 scenes) | 12.1 [7.5, 14.1] | 9.3 [7.3, 11.9] | -2.8 [-4.8, +0.8] | 26.9 [18.2, 35.4] | 32.1 [28.0, 36.5] | +5.1 [-2.5, +13.0] |
| stratum | mixed | 109 (25 scenes) | 8.9 [6.3, 11.3] | 7.6 [5.7, 9.6] | -1.4 [-3.4, +1.0] | 37.6 [28.1, 46.6] | 43.1 [36.9, 49.5] | +5.5 [-4.5, +15.6] |
| stratum | sparse | 77 (24 scenes) | 13.8 [9.9, 17.7] | 10.8 [8.9, 12.9] | -3.0 [-6.0, +1.1] | 33.8 [22.5, 46.4] | 41.6 [34.7, 48.1] | +7.8 [-4.1, +18.4] |
| layout | crowded | 304 (71 scenes) | 10.7 [9.1, 12.4] | 9.1 [7.8, 10.4] | -1.7 [-3.1, -0.4] | 33.2 [26.5, 39.9] | 42.1 [36.2, 48.0] | +8.9 [+2.3, +15.0] |
| layout | sparse | 77 (24 scenes) | 13.8 [9.9, 17.7] | 10.8 [8.9, 12.9] | -3.0 [-6.0, +1.1] | 33.8 [22.5, 46.4] | 41.6 [34.7, 48.1] | +7.8 [-4.1, +18.4] |
| family | Crab cake | 78 (66 scenes) | 11.2 [7.8, 15.9] | 10.4 [7.9, 12.6] | -0.7 [-4.5, +2.1] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | +0.0 [+0.0, +0.0] |
| family | Falafel | 95 (72 scenes) | 9.4 [6.3, 10.8] | 8.7 [6.5, 11.2] | -0.7 [-2.2, +2.4] | 8.4 [1.1, 18.7] | 2.1 [0.0, 5.6] | -6.3 [-17.1, +2.2] |
| family | Kiwi | 91 (69 scenes) | 18.6 [14.7, 26.2] | 10.4 [6.7, 12.9] | -8.2 [-15.8, -4.3] | 67.0 [54.4, 78.0] | 91.2 [85.1, 96.6] | +24.2 [+11.1, +38.6] |
| family | Tomato+Tomato_slice | 88 (57 scenes) | 10.3 [8.5, 13.8] | 10.1 [7.7, 13.0] | -0.2 [-3.0, +1.8] | 59.1 [47.5, 71.2] | 55.7 [48.3, 63.3] | -3.4 [-15.2, +8.0] |
| family | Yeast_bread | 29 (29 scenes) | 6.1 [4.1, 11.1] | 5.5 [2.4, 8.5] | -0.6 [-5.2, +2.0] | 20.7 [6.9, 37.9] | 89.7 [75.9, 100.0] | +69.0 [+51.7, +86.2] |

* **Recipe.** The volume gain of FROZEN1 over BASE is larger on v2 (-2.4 [-4.3, +0.0] points) than on v1 (-1.5 [-2.8, -0.3]), and the naming gain is clear only on v2 (+10.9 [+2.7, +19.0] pp at the price level; v1 +6.6 [-1.1, +13.7]); per-plate calories improve on both (v1 51.9 to 31.3 %, v2 53.7 to 25.5 %; 29 and 26 kcal-population scenes; `tables.md` "by recipe: scene-level").
* **Mesh origin (the proxy for "not seen").** The gain is on the 295 items of meshes outside the old pool (-2.4 [-3.8, -0.7] points; naming +9.5 [+2.7, +16.0] pp); on the 86 old-pool items it is +1.1 [-2.3, +3.2] points and +5.8 [-4.6, +16.5] pp (wide, no gain shown). This is a split by shape, not by food: all 381 items are of the same five families.
* **Stratum and layout.** No stratum shows a volume interval that excludes 0 (duplicates -1.1 [-4.1, +1.0], lookalike -2.8 [-4.8, +0.8], mixed -1.4 [-3.4, +1.0], sparse -3.0 [-6.0, +1.1]); the crowded layout does (-1.7 [-3.1, -0.4]). The naming gain is largest where several pieces of one food lie on the plate (duplicates, +14.5 [+1.7, +26.1] pp at the price level).
* **Family.** The volume gain sits in kiwi (-8.2 [-15.8, -4.3] points; BASE 18.6 %), the naming gain in kiwi (price level 67.0 to 91.2 %) and yeast bread (20.7 to 89.7 %). Falafel and crab cake, 173 of the 381 items, are named right at the price level for at most 8.4 % of their items by any arm (crab cake 0.0 % for every arm): those two foods are what the per-plate calorie error is made of (section 2.3).

### 2.3 Where the per-plate calorie error sits: by food family

From `kcal_by_family.md` (`eval.valdev_kcal_family`, descriptive, from `kcal_inputs.csv` only; no intervals, five families):

Median kcal per gram USED by the arm (first block) and sum(predicted kcal) / sum(true kcal) (second block; 1.00 = unbiased, an item the arm missed counts 0).

| family | items per arm | share of the true kcal | true kcal/g (median) | BASE kcal/g used | CAP kcal/g used | NAM8 kcal/g used | SEG kcal/g used | FROZEN1 kcal/g used | ORN_T2 kcal/g used |
|---|---|---|---|---|---|---|---|---|---|
| Crab cake | 50 | 20.4 % | 2.14 | 0.61 | 0.80 | 0.86 | 3.70 | 3.70 | 2.14 |
| Falafel | 53 | 49.3 % | 5.14 | 0.61 | 0.61 | 1.16 | 2.66 | 3.43 | 5.14 |
| Kiwi | 55 | 17.4 % | 0.64 | 0.61 | 0.61 | 0.61 | 0.61 | 0.61 | 0.61 |
| Tomato+Tomato_slice | 49 | 3.2 % | 0.20 | 0.18 | 0.18 | 0.18 | 0.18 | 0.18 | 0.18 |
| Yeast_bread | 19 | 9.8 % | 2.59 | 0.61 | 0.86 | 0.93 | 2.65 | 2.65 | 2.65 |

| family | share of the true kcal | BASE | CAP | NAM8 | SEG | FROZEN1 | ORN_T2 |
|---|---|---|---|---|---|---|---|
| Crab cake | 20.4 % | 0.51 | 0.57 | 0.70 | 1.03 | 1.11 | 1.35 |
| Falafel | 49.3 % | 0.19 | 0.21 | 0.25 | 0.39 | 0.43 | 0.94 |
| Kiwi | 17.4 % | 1.04 | 0.87 | 0.86 | 1.15 | 0.94 | 0.88 |
| Tomato+Tomato_slice | 3.2 % | 1.97 | 1.98 | 1.61 | 1.92 | 1.85 | 0.79 |
| Yeast_bread | 9.8 % | 0.79 | 0.99 | 1.18 | 1.05 | 1.23 | 0.89 |
| all families | 100 % | 0.52 | 0.53 | 0.58 | 0.77 | 0.78 | 1.01 |

Falafel carries 49.3 % and crab cake 20.4 % of the true calories of the 55 scenes (the sheet's truth: 5.14 and 2.14 kcal/g; the oracle rows reproduce it, the truth being circular with the table, section 4). BASE and CAP price falafel at a median 0.61 kcal/g and crab cake at 0.61 (BASE) and 0.80 (CAP), NAM8 at 1.16 and 0.86, FROZEN1 at 3.43 and 3.70. The energy-weighted calorie ratio (predicted over true) is 0.52 (BASE), 0.58 (NAM8), 0.78 (FROZEN1) and 1.01 (ORN_T2); for falafel alone 0.19, 0.25, 0.43 and 0.94. Kiwi and tomato (20.6 % of the calories together) are priced at the table's kcal per gram by every arm (0.61 against a true 0.64; 0.18 against 0.20). So the per-plate calorie numbers of this set, and the gain of A5 over the 8B namer in them, are mostly a falafel and crab-cake pricing result; they say little about other foods.

## 3. Comparison with the 21-scene development table (`results/frozen/dev`, same arms, same scorer)

DEV = the 21 old development scenes (66 items, 25 different foods), VAL = this run (381 items, five families); both are development sets. The naming rates are not like for like. From `tables.md` ("The 21-scene DEV table next to the 95-scene validation table"):

| arm | set | scenes | items | median APE % | median signed % | RNRI exact % | RNRI price % | per-plate kcal APE % | per-plate kcal signed % |
|---|---|---|---|---|---|---|---|---|---|
| BASE | DEV (21) | 21 | 66 | 13.3 [9.8, 18.9] | 4.7 [-6.0, 10.2] | 34.8 [20.6, 50.8] | 47.0 [31.1, 63.6] | 32.0 [18.6, 66.7] | -31.9 [-43.9, 4.9] |
| BASE | VAL (95) | 95 | 381 | 10.9 [9.9, 12.8] | 5.1 [2.2, 8.5] | 21.3 [16.4, 26.4] | 33.3 [27.6, 39.2] | 53.0 [44.0, 56.2] | -50.5 [-55.8, -39.1] |
| CAP | DEV (21) | 21 | 66 | 9.5 [5.8, 13.5] | -0.4 [-5.8, 3.2] | 37.9 [25.3, 52.4] | 50.0 [37.3, 63.6] | 40.8 [23.3, 48.6] | -29.1 [-45.4, -8.2] |
| CAP | VAL (95) | 95 | 381 | 10.2 [9.2, 11.5] | 0.3 [-2.9, 1.9] | 22.3 [17.6, 27.2] | 34.4 [29.3, 39.6] | 52.5 [47.7, 63.3] | -49.4 [-56.2, -36.8] |
| SEG | DEV (21) | 21 | 66 | 12.8 [8.6, 19.4] | 6.0 [-2.8, 12.2] | 60.6 [47.8, 74.6] | 71.2 [56.1, 86.2] | 18.2 [12.8, 28.5] | -8.6 [-18.4, 7.2] |
| SEG | VAL (95) | 95 | 381 | 10.2 [8.9, 11.8] | 6.0 [2.7, 9.5] | 27.0 [22.5, 31.5] | 40.9 [36.2, 45.8] | 27.4 [20.2, 34.8] | -22.1 [-32.7, -17.6] |
| FROZEN1 | DEV (21) | 21 | 66 | 10.0 [6.3, 15.3] | 0.1 [-5.4, 4.3] | 59.1 [45.7, 73.0] | 71.2 [56.3, 85.9] | 21.8 [5.7, 31.5] | -2.9 [-21.8, 1.5] |
| FROZEN1 | VAL (95) | 95 | 381 | 9.6 [8.3, 10.5] | 0.9 [-1.6, 3.0] | 29.1 [24.6, 33.8] | 42.0 [37.2, 46.9] | 26.3 [22.7, 32.4] | -22.7 [-31.3, -13.6] |
| NAM8 | DEV (21) | 21 | 66 | 10.0 [6.3, 15.3] | 0.1 [-5.4, 4.3] | 42.4 [29.2, 57.4] | 56.1 [43.1, 70.3] | 29.8 [20.4, 49.3] | -26.5 [-49.3, -7.0] |
| NAM8 | VAL (95) | 95 | 381 | 9.6 [8.2, 10.5] | 0.9 [-1.6, 3.0] | 24.7 [19.8, 29.6] | 40.9 [35.9, 45.9] | 47.7 [31.0, 51.2] | -45.2 [-50.7, -29.7] |
| ORN_T2 | DEV (21) | 21 | 66 | 10.0 [6.3, 15.3] | 0.1 [-5.4, 4.3] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 9.4 [5.7, 16.7] | 0.3 [-8.0, 5.7] |
| ORN_T2 | VAL (95) | 95 | 381 | 9.7 [8.3, 10.5] | 0.9 [-1.6, 3.0] | 97.9 [95.8, 99.5] | 100.0 [100.0, 100.0] | 7.5 [5.4, 9.0] | 1.2 [-2.4, 4.3] |

(The diagnostic rows GTM_T0, GTM_T2 and ORN_T0 of both sets are in `tables.md`.)

Paired differences against BASE (arm minus BASE; negative APE = better; RNRI in percentage points):

| contrast | set | median APE (points) | median signed (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |
|---|---|---|---|---|---|---|
| CAP - BASE | DEV (21) | -3.8 [-9.9, +0.6] | -5.1 [-10.8, +2.8] | +3.0 [-3.0, +8.9] | +3.0 [-4.6, +9.7] | +8.8 [-21.3, +15.0] |
| CAP - BASE | VAL (95) | -0.7 [-2.3, +0.3] | -4.9 [-7.9, -2.5] | +1.0 [-1.8, +3.9] | +1.0 [-3.2, +5.0] | -0.5 [-5.8, +9.7] |
| SEG - BASE | DEV (21) | -0.5 [-3.1, +2.1] | +1.3 [+0.0, +6.6] | +25.8 [+10.4, +41.7] | +24.2 [+9.2, +40.5] | -13.8 [-49.1, +0.0] |
| SEG - BASE | VAL (95) | -0.7 [-1.8, -0.2] | +0.9 [+0.1, +2.4] | +5.8 [+1.1, +10.3] | +7.6 [+1.6, +13.4] | -25.6 [-34.8, -14.5] |
| FROZEN1 - BASE | DEV (21) | -3.3 [-9.3, +1.8] | -4.6 [-9.6, +4.6] | +24.2 [+9.7, +38.8] | +24.2 [+9.8, +39.7] | -10.2 [-44.9, +1.9] |
| FROZEN1 - BASE | VAL (95) | -1.3 [-3.0, -0.4] | -4.2 [-6.9, -1.8] | +7.9 [+3.4, +12.3] | +8.7 [+3.0, +14.0] | -26.7 [-32.3, -15.6] |
| NAM8 - BASE | DEV (21) | -3.3 [-9.2, +1.8] | -4.6 [-9.6, +4.6] | +7.6 [-1.4, +17.7] | +9.1 [+0.0, +19.1] | -2.2 [-21.3, +15.2] |
| NAM8 - BASE | VAL (95) | -1.3 [-3.0, -0.4] | -4.2 [-6.9, -1.8] | +3.4 [-0.5, +7.5] | +7.6 [+2.3, +13.0] | -5.3 [-21.0, +1.3] |
| FROZEN1 - SEG | DEV (21) | -2.8 [-9.7, +3.4] | -6.0 [-11.8, +1.0] | -1.5 [-10.0, +6.0] | +0.0 [-4.6, +4.2] | +3.6 [-13.2, +13.3] |
| FROZEN1 - SEG | VAL (95) | -0.6 [-2.0, +0.4] | -5.2 [-7.9, -3.0] | +2.1 [+0.5, +3.7] | +1.0 [-0.5, +2.7] | -1.1 [-6.1, +6.4] |
| FROZEN1 - CAP | DEV (21) | +0.5 [-1.4, +3.6] | +0.5 [-0.0, +3.6] | +21.2 [+7.6, +35.2] | +21.2 [+7.1, +36.4] | -19.0 [-36.4, +2.4] |
| FROZEN1 - CAP | VAL (95) | -0.6 [-1.4, -0.1] | +0.6 [+0.2, +2.1] | +6.8 [+2.4, +11.3] | +7.6 [+2.9, +12.5] | -26.2 [-37.3, -17.1] |
| FROZEN1 - NAM8 | DEV (21) | +0.0 [-0.2, +0.0] | +0.0 [-0.0, +0.0] | +16.7 [+4.8, +28.1] | +15.2 [+3.0, +28.3] | -8.0 [-38.3, +3.6] |
| FROZEN1 - NAM8 | VAL (95) | +0.0 [+0.0, +0.1] | +0.0 [-0.0, +0.0] | +4.5 [-0.5, +9.3] | +1.0 [-2.9, +4.9] | -21.4 [-25.8, -4.2] |

* **Replicated (the VAL interval excludes 0 with the DEV sign).** FROZEN1 minus BASE: median APE -1.3 [-3.0, -0.4] (DEV -3.3 [-9.3, +1.8]: the interval included 0 there), signed error -4.2 [-6.9, -1.8], RNRI exact +7.9 [+3.4, +12.3] and price +8.7 [+3.0, +14.0], per-plate kcal APE -26.7 [-32.3, -15.6] (DEV -10.2 [-44.9, +1.9]); SEG minus BASE per-plate kcal -25.6 [-34.8, -14.5] (DEV -13.8 [-49.1, +0.0]).
* **Smaller on VAL: the naming gains.** SEG minus BASE RNRI exact +25.8 [+10.4, +41.7] in DEV against +5.8 [+1.1, +10.3] in VAL (price level +24.2 [+9.2, +40.5] against +7.6 [+1.6, +13.4]); FROZEN1 minus BASE exact +24.2 [+9.7, +38.8] against +7.9. The absolute rates fall as well (SEG exact 60.6 to 27.0 %, price 71.2 to 40.9 %), because the shortlist holds the true name less often on VAL's five families (top 10, exact: 78.8 % in DEV, 53.0 % in VAL).
* **Did not replicate.** The A5 gain over the 8B namer in the same segmentation chain (FROZEN1 minus NAM8): RNRI exact +16.7 [+4.8, +28.1] in DEV, +4.5 [-0.5, +9.3] in VAL; price level +15.2 [+3.0, +28.3] against +1.0 [-2.9, +4.9]. In per-plate calories A5 still helps (-21.4 [-25.8, -4.2] points in VAL against -8.0 [-38.3, +3.6] in DEV). The signed-error advantage of the low-ring capture over the stock capture (FROZEN1 minus SEG) is clearer on VAL (-5.2 [-7.9, -3.0] against -6.0 [-11.8, +1.0]).
* **Calories differ more than volume.** Per-plate calorie error is worse on VAL for the weak-name arms (BASE 32.0 to 53.0 %, signed -31.9 to -50.5 %) and for FROZEN1 (21.8 to 26.3 %, signed -2.9 to -22.7 %); the oracle rows are as good (ORN_T2 9.4 to 7.5 %). Section 2.3 shows where the VAL error is.
* **Precision.** The VAL intervals are narrower for the volume statistics (BASE median APE 10.9 [9.9, 12.8] against DEV 13.3 [9.8, 18.9]).

## 4. What the validation set adds, and its limits

Adds: 4.5 times the scenes (95 against 21) and 5.8 times the scored items (381 against 66), hence narrower scene-clustered intervals (compare the intervals of sections 2 and 3); recipe v2 scenes (the DEV scenes are all v1); duplicates and lookalike strata (several pieces of one food, look-alike foods), which matter for the per-instance counts of P8a and A1; 295 items whose meshes are new shapes of the known families; per-plate calorie truth for 55 scenes that carry no mass-suspect item (`kcal_pop`).
Does not add: any fresh food family (see 2.2), any food variety (five families against 25 foods in the DEV set: naming accuracy and the spread of kcal per gram are narrow here, and falafel and crab cake make up 70 % of the true calories of the kcal population, section 2.3), any real scan, any other sensor (the variants exist, `$S/valcap/var`, but were not run), the 12 scenes with a tall table object in the low-ring path (the set is conditional on a clear low-ring path, docs/VAL_CAPTURE.md section 5).
Limits: simulated scans only; the truth kcal is the MetaFood3D sheet, which is circular with the FNDDS table the pipeline prices from (docs/FROZEN_CONFIG.md section 3), so the kcal errors are lower bounds for real food; 46 items in 40 scenes carry a mass-suspect flag and are out of the per-plate kcal and item mass populations; N = 95 is below the pre-registered N_min = 100; these scenes are a development set, so anything tuned on them is no longer independent of them; the sealed test is the only test.

## 5. Calorie inputs: what is saved where (task 3)

`results/frozen/val/kcal_inputs.csv` (5147 rows; one table for every arm: 9 arms x 381 scored GT items = 3429 rows plus 96 rows of extra predicted items, plus the 4 family-M arms as `BASE_M` ... `FROZEN1_M`, 1524 scored rows plus 98 extra rows; no fragment rows: no scored item absorbed a fragment; column `role` = scored | fragment | extra, column `label` = auto | M) was assembled by the NEW collector `pipeline/eval/valdev_kcal.py` from the saved run JSONs and intermediate files; the runner itself was not changed. Companion tables: `kcal_scenes.csv` (1235 rows: per arm and plate: true totals, predicted totals of rows / fragments / extras, missed true kcal, the scorer's per-plate errors), `a5_instances.csv` (per pass-A instance: the linked GT item, pixel IoU, A5's choice, the shortlist with scores, whether and where the true name is in it), `a5_candidates.csv` (the same, long format: one row per shortlist candidate with its table kcal per g, density and kind). The same four tables exist for the 21 DEV scenes in `results/frozen/dev/` (`kcal_inputs.csv` ... `kcal_collect_check.json`, collector run on `$S/frozen/dev`).

| what a calorie analysis needs | where the frozen runner saves it | column(s) of `kcal_inputs.csv` |
|---|---|---|
| predicted volume | run JSON `runs/<arm>/val/<scene>.json`, `items[].volume_pipeline_ml` (= `volume_ml`), `volume_envelope_ml`, `mass_volume_ml` (the volume the mass rule took: carved x 1.28 for kind `single`) | `pred_volume_ml`, `volume_envelope_ml`, `mass_volume_ml` |
| density value and kind used | `items[].density_g_per_ml` and `items[].kind` are saved; the density KIND (bulk / material), its table source and the mass rule are **not** saved by the runner: derived by re-running the shipped `estimate_mass` on the saved name, kind, mass volume, footprint and height, and accepted only when it reproduces the saved mass and density (`derive_ok`) | `density_g_per_ml`, `pred_kind`, `kind_source`, `density_kind`, `density_source` (first 60 characters), `density_conf`, `mass_rule`, `derive_ok` |
| kcal per gram used | `items[].kcal`, `mass_g`, `nutrition_source`, `nutrition_provenance` (table / generic / llm_ingredients) | `kcal_per_g_used` (= kcal / mass), `nutrition_provenance`, `nutrition_source`, `nutrition_table_row`, `kcal_per_100g_table` (derived: the table row `nutrition.local_per100g` matches) |
| predicted mass and kcal | `items[].mass_g`, `items[].kcal` | `pred_mass_g`, `pred_kcal` |
| assigned name | `items[].name`, `name_source`, `name_shipped`; A1 weights in `a1_assign` | `pred_name`, `pred_name_source`, `pred_name_shipped`, `a1_score` |
| the namer's shortlist with scores per instance, and whether the true name is in it | `a5/<cap>/retrieval.json` (SigLIP 2 top-30 names per pass-A instance, scores of the top 10), `lists.json` (the 10 shown to MiniCPM-V), `names.json` (its choice); linked to the GT item by the pixel IoU of the saved pass-A masks `a/<cap>/<scene>/masks` with the per-frame GT masks (derived) | `a5_inst`, `a5_iou`, `a5_n_inst_on_gid`, `a5_inst_is_pred_item`, `a5_name`, `a5_shortlist` (`name:score|...`), `a5_in_shortlist_exact`, `a5_in_shortlist_price`, `a5_rank_exact`, `a5_rank_price`, `a5_chosen_rank`; for BASE / CAP the shipped 8B namer's name set `namer8b_set`, `namer8b_has_true_exact`, `namer8b_has_true_price` |
| matched GT item: true volume, mass, kcal, name | `gt.json` of the scan; the matching is the scorer's (`row_item` of `rows_items.csv`) | `gid`, `true_name`, `true_category`, `true_asset`, `true_volume_ml`, `true_mass_g`, `true_kcal`, `true_density_g_ml`, `true_kcal_per_g`, `found`, `pred_item`, `n_fragments` |
| errors | `rows_items.csv` (volume, kcal), mass derived | `vol_ape`, `vol_signed`, `mass_ape`, `mass_signed`, `kcal_ape`, `kcal_signed`, `exact`, `price` |
| counts where an item is one of several pieces | run JSON `name_counts` (the count the namer gave each name; GT counts for ORN, 1 for NAM8) | `name_set_count`, `n_gt_same_name`, `n_pred_same_name`, `n_scored_gt`, `n_pred_items` |
| metadata for splits | META.json | `recipe`, `family`, `family_fresh`, `mesh_in_old_pool`, `mass_suspect`, `volume_source`, `kcal_ok`, `kcal_pop`, `any_mass_suspect` |

Checks that were run (files `collect_check_main.json`, `collect_check_m.json`, `tables.json`, `recompute.json`): the collector recomputes every item and scene row of the frozen scorer through the scorer's own `build_rows` (matching recorded, not re-implemented) and they equal the scorer's rows (21 DEV scenes: 594 of 594 item rows, 189 of 189 scene rows, 0 field differences; **validation run: 3429 of 3429 item rows and 855 of 855 scene rows of the automatic arms, 1524 of 1524 and 380 of 380 of family M, 0 field differences**; `kcal_scenes.csv` totals reproduce `tot_k_ape`); the derived density fields reproduce the saved mass in every item that has one (DEV: 611 of 611; **validation: 3508 of 3508 automatic and 1616 of 1616 family-M items, `derive_mass_mismatches` 0**); the scored rows of `kcal_inputs.csv` agree with `rows_items.csv` column by column (**`tables.json` `kcal_inputs_vs_scorer_rows`: 3429 rows checked, no mismatch**); every scored row links to a pass-A instance with pixel IoU of at least 0.3 and carries a shortlist (the linked instance is the arm's own item in 2759 of the 3429 automatic rows; 1419 of 1524 in family M, where the collector read the A5 files of the automatic root). The independent recomputation (`pipeline/tools/audit_recompute.py`, which imports nothing from the scorer) compared **821 quantities of the scorer's summary with 0 disagreements** (DEV: 0); 60 summary quantities are not recomputed by it (the extra-volume share per arm and the n counts of two contrasts).

**What is missing / cannot be derived.** (1) SigLIP scores below rank 10 and any VLM probability: the runner stores the top-30 names but only the top-10 scores, and MiniCPM-V's raw answers only in `a5/<cap>/calls.jsonl` on the cluster. (2) The shipped 8B namer (BASE, CAP, NAM8) has no shortlist or score by construction: it returns a free-text name set with votes (`names8b/<cap>/<scene>.json`, `namer8b_set`). (3) The A5 shortlist belongs to the pass-A instances of a capture, not to an arm's final item; it is attached to each scored GT item through the best pixel overlap (`a5_iou` says how good; `a5_inst_is_pred_item` compares with the arm's own item id; the final name of a frozen-chain arm comes from A1's assignment of the name set to the final instances, so it can differ from `a5_name`). (4) The candidate columns of `a5_candidates.csv` (`kcal_per_g_table`, `density_g_ml_at_100ml`, `g_per_ml_carved`) are the nutrition TABLE's values at the pipeline's rules; a candidate without a table row would be priced by the LLM fallback in the pipeline and is blank here. (5) The run directories (`lift.npz`, saved masks, dumps) are on scratch only (purged after 30 days, about 2027-01-03); the run JSONs (items with every field above) of all 13 arm roots (9 automatic + 4 family M, 1235 files, no npz, no masks) are archived in `results/frozen/val/runs_json.tar.gz` (1.48 MB).

## 6. Reproduce

All cluster commands use the one ssh form of CLAUDE.md; `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`; no python on the login node.
```
bash scripts/bouchet/vfz_deploy.sh <commit>                    # prints $S/valdev/code_<sha8>; the sealed-file check: python -m eval.frozen_config verify $S/valdev/sealed_files.json (job)
python -m eval.valdev_prep lists|meta|check ...                # lists T0.txt / T2.txt, META.json from valcap_summary.json, pre-flight checks
bash $CODE/scripts/bouchet/vfz_all.sh $CODE                    # the whole chain on the login node (bash only); last job vfz_done writes $S/valdev/DONE
bash scripts/tools/cluster_wait.sh --prefix vfz_ --marker "$S/valdev/DONE"
bash scripts/bouchet/vfz_fetch.sh results/frozen/val           # small files + job accounting (GPU-hours)
bash scripts/valdev_post.sh results/frozen/val                 # merge calorie inputs, family M tables, table builder, independent recomputation, kcal by family
cd pipeline && PYTHONPATH=..:. python -m pytest tests/test_valdev.py
```

## 7. Files

`results/frozen/val/`: `summary.md`, `summary.json`, `rows_items.csv`, `rows_scenes.csv`, `crash_rows.csv` (the frozen scorer, development mode); `kcal_inputs.csv`, `kcal_scenes.csv`, `a5_instances.csv`, `a5_candidates.csv`, `collect_check_main.json`, `collect_check_m.json` (collector); `famm/` (family M rows `m_rows/` and tables `famm_dev.md`, `famm_dev.json`); `tables.md`, `tables.json` (table builder); `kcal_by_family.md`, `kcal_by_family.json` (section 2.3); `recompute.json`, `recompute.compare.tsv` (independent recomputation); `jobs_sacct.tsv`, `chain_jobs.txt`, `DONE`, `preflight_check.json` (job accounting and pre-flight); `runs_json.tar.gz` (the per-item run JSONs). Cluster: `$S/valdev` (roots `main`, `m`; logs; STATUS). STATUS: `/home/nate/data/foodseg_main/valdev/STATUS.md`.
