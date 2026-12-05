# Results: one scoring of FROZEN-1 on the sealed CONFIRM plate set

Status: written 2026-12-04 19:16 CST by track MAIN/results, after the sealed run ended (marker `RUN_DONE` 2026-12-04 18:41:43 CST = 19:41:43 EST). Pre-registration: `docs/CONFIRM_PREREG.md` (sealed commit `c07844f3e667ebdb88c6596232248091287bf4a9`, amendments B1-B23). Plates only. Every number below is read from a file under `results/confirm/` by `pipeline/tools/confirm_results_doc.py` (the scorer's published tables of each root, the post-run outputs `variants/` and `s9_report/`, `accounting.md`, `recompute_main/`); labels are the ones the sealed scorer wrote by the rules of section 7, applied mechanically. Nothing was re-run, re-scored or excluded after the first unblinding.

## Summary for the thesis owner (130 words)

We scored one frozen setup, FROZEN-1 (an extra low ring of camera frames plus better segmentation and naming), once on 285 simulated plate scenes it had never seen, against the shipped pipeline. The pre-registered main test is SUPPORTED: the typical volume error fell from 24.7 % to 19.6 % (-5.1 points, 95 % interval -6.7 to -3.2). All four secondary tests passed and no harm flag fired, so FROZEN-1 ships. The volume gain comes from the extra frames; the new segmentation and naming improve names (right name on the right item 18 % to 39 %) and calories, not volume. With two other simulated sensor models the volume gain shrinks to -1.6 and -0.5 points and its interval includes zero. This is a simulation: it says nothing about real phones.

## 1. The result in one paragraph and one table

H1, the primary test, is **SUPPORTED** at N = 285 plate scenes (1209 scored items): median per-item volume APE 19.6 [17.8, 21.8] % for FROZEN-1 against 24.7 [22.6, 26.5] % for BASE, paired difference -5.08 points with scene-clustered interval [-6.69, -3.19] (upper bound below 0, the rule of 7.1). The family-clustered interval of the same estimate, [-7.62, -2.51] (27 family clusters), has the same sign; the strict-identity subset S11 (248 scenes) gives -4.7 [-6.1, -2.5], the same sign. The four secondary tests (Holm family H2, H3a, H4, H5) are H2 SUPPORTED, H3a SUPPORTED, H4 SUPPORTED, H5 SUPPORTED; H3b is NO HARM. Harm flags (7.3): FROZEN1: none; CAP: none; SEG: none. **What ships by 7.4: FROZEN1.** Two things in the same tables bear on how far that reaches: the whole volume effect is carried by the capture change (C2 -5.5 [-7.1, -3.7]; the segmentation and naming package changes volume by +0.2 [-0.2, +1.3]), and on the other two simulated sensor models (S1, S2) the volume difference is -1.6 [-3.3, +0.6] and -0.5 [-2.7, +1.7], intervals that include 0. The absolute error is large: median 19.6 % for FROZEN-1, +15.2 [+13.0, +17.6] % signed (positive = over-estimate).

| id | statement (section 4.1) | estimate [scene-clustered 95 % CI] | family-clustered 95 % CI (B2, sensitivity) | unadjusted p | Holm-adjusted p | label (7.1 / 7.2) |
|---|---|---|---|---|---|---|
| **H1 (primary)** | median APE(FROZEN1) - median APE(BASE), all items, strict | -5.08 [-6.69, -3.19] points | [-7.62, -2.51] | not a Holm test | not a Holm test | **SUPPORTED** |
| **H2** | median APE(GTM_T2) - median APE(GTM_T0), GT masks (capture effect) | -5.70 [-7.35, -4.02] points | [-8.86, -3.50] | 0.0002 | 0.0008 | **SUPPORTED** |
| **H3a** | RNRI-price(SEG) - RNRI-price(BASE) | +20.60 [+17.24, +23.92] pp | [+11.44, +29.97] | 0.0002 | 0.0008 | **SUPPORTED** |
| **H4** | RNRI-price(FROZEN1) - RNRI-price(NAM8) (A5 against the shipped 8B namer) | +11.91 [+8.75, +15.05] pp | [+3.09, +21.10] | 0.0002 | 0.0008 | **SUPPORTED** |
| **H5** | median per-plate kcal APE(FROZEN1) - median(BASE), kcal population (98 scenes) | -13.87 [-23.18, -1.55] points | none defined (per-scene quantity) | 0.0294 | 0.0294 | **SUPPORTED** |
| H3b (no-harm check, outside the Holm family) | median APE(SEG) - median APE(BASE), upper bound against +2.0 | upper bound +1.34 points | upper bound +1.56 | - | - | **NO HARM** |

(`results/confirm/main/summary.md`, `summary.json`. Bootstrap p-values are floored at 2 / (B + 1) = 0.0002 with B = 10 000: a p of 0.0002 means no resample fell on the other side of 0. Holm over H2, H3a, H4, H5 as in 4.2 and B9.3.)

Claim that these results license (7.5, only the labels of section 7 with N, interval and harm flags): "FROZEN-1 improves on the shipped pipeline in median per-item volume error on simulated `iphone_v2` plate scans of held-out foods: H1 SUPPORTED, N = 285, -5.1 [-6.7, -3.2] points, no harm flag." Nothing else follows from them.

## 2. Run, seal and accounting

### 2.1 What ran

One command (B5, B22): `CONFIRM_SEQ=none bash $S/frozen/code_c07844f3/scripts/bouchet/frz_confirm.sh $S/frozen/code_c07844f3 $S/frozen/confirm/sealed`, issued 2026-12-04 05:14:47 CST, one dependency chain per root (main 285 scenes iphone_v2, all nine arms; v3b_nom and v3b_high 285 scenes, BASE and FROZEN1; e2only 22 scenes, all arms; s9 23 scenes, BASE alone). The marker job `frz_done` (35701693, an operational addition that touches no run data) ended 2026-12-04 19:41:43 EST = 18:41:43 CST, about 13 h 27 min after the start and before the window of 20:00-23:30 CST that the seal track had predicted. Main scorer 35701604 ran 17:26:46-18:14:03 EST.

```
JobID               JobName      State ExitCode               Start                 End    Elapsed 
------------ -------------- ---------- -------- ------------------- ------------------- ---------- 
35701604          frz_score  COMPLETED      0:0 2026-12-04T17:26:46 2026-12-04T18:14:03   00:47:17 
35701612          frz_score  COMPLETED      0:0 2026-12-04T14:22:02 2026-12-04T14:38:23   00:16:21 
35701620          frz_score  COMPLETED      0:0 2026-12-04T15:00:14 2026-12-04T15:24:34   00:24:20 
35701628          frz_score  COMPLETED      0:0 2026-12-04T19:37:27 2026-12-04T19:41:37   00:04:10 
35701634          frz_score  COMPLETED      0:0 2026-12-04T18:51:05 2026-12-04T18:51:59   00:00:54 
35701693           frz_done  COMPLETED      0:0 2026-12-04T19:41:43 2026-12-04T19:41:43   00:00:00 

all frz_ jobs since 05:00 (array tasks, the five scorers and the marker included), sacct State ExitCode counts:
    810 COMPLETED 0:0
RUN_DONE content: 2026-12-04T19:41:43-05:00
```

### 2.2 Seal verification

The seal is verified against the code the run actually used (the deployment of the sealed commit on the cluster), not against the worktree HEAD as a whole (coordinator's rule; files added to `pipeline/` and `scripts/` after the seal by other tracks are not part of the run).

1. Deployed code, after the run: `sha256sum -c` of all 808 non-null file hashes of `results/confirm/sealed/SEAL.json` in `$S/frozen/code_c07844f3` passed with no mismatch, and the two files that SEAL.json records as absent (`data/densities.csv`, `data/name_overrides.csv`) are absent (`results/confirm/seal_check/cluster_code_check.txt`).
2. SEAL.json: sha256 `831732443fada0cc3724045cfa9c72e4ebc0103ab3361fc1e543c1c338ea1350` in the repository and on the cluster; META.json `8d44391d2dfdc4dde0ae4320c16cd34fe752809aee5ad4eccc031489cdb5fb54` (equal to `meta_sha256` of SEAL.json); list sha256 of the main root `d3d90d12b9d31f334f0e92978bbeadfe75db867759cc3b28a0269cd2b608b265` (SEAL.json `scene_list_sha256`; N = 285).
3. The kit's verify step re-run after the run (job `mres_verify` 35756871, read-only): `seal verified (810 files, 285 scenes)`, `verify_rc=0`; chain-start verify of main, v3b_nom, v3b_high and e2only printed `seal verified (810 files, 285 scenes)`; no root's summary.md says REFUSED (the scorer re-verified the seal with `--seal` for main, v3b_nom, v3b_high, e2only). The row hashes written by the scorer before it read a row are in `results/confirm/<root>/rows.sha256`; the run tree of each sealed root hashed again after the run is IDENTICAL to the `rows.sha256` written by the scorer in all four roots (main, v3b_nom, v3b_high, e2only) (`results/confirm/seal_check/mres_verify.log`, `frozen_score hash-rows`).
4. S9 root: by the sealed script's own design (`frz_confirm.sh`, `ARMSET=base` is started without a SEAL argument) the s9 chain ran without `--seal`: no seal-verify line, an empty verify log, no `rows.sha256`; its verify job wrote `hashes_at_start.json` instead. It ran from the same verified deployment (item 1). Recorded, not a failure.
5. Extra check (coordinator): every file of SEAL.json that exists at the worktree HEAD has an unchanged hash there, except the pre-registration text, whose appendix A was filled after the seal as the document itself states (the sealed version carried the empty appendix A template; every differing line of the diff `git diff c07844f3 HEAD -- docs/CONFIRM_PREREG.md` is in appendix A: lines 414, 418-425 and 428-429, so sections 1-10 and appendix B up to B23 are byte-identical to the sealed text; the sha256 of the sealed text recorded in SEAL.json is `ee1bf2e74897ae20ea975bf4ee32d48274249a4c7d9f910a17d356e8ce147439`). Result of `results/confirm/seal_check/seal_vs_head.txt` (HEAD `8e9187b6` when checked; `sealed_commit_match` = the SEAL.json hash equals the blob of commit c07844f3, `HEAD_unchanged` = equals the blob at HEAD, `untracked_in_git_worktree_match` = three `data/` files that were not in git at the sealed commit (git has them since; the deployment holds them and passed item 1), compared here in the worktree copy):

```
seal_null(absent in deployment) 2
    data/densities.csv
    data/name_overrides.csv
sealed_commit_match 805
HEAD_unchanged 804
untracked_in_git_worktree_match 3
    data/fndds/fndds_2019_2020_per100g.csv
    data/fndds/sources.md
    data/nutrition_local.csv
HEAD_changed 1
    docs/CONFIRM_PREREG.md
```

6. After the seal, not part of the run (`git diff --name-status c07844f3 HEAD` over the sealed areas, full list in `results/confirm/seal_check/after_seal_name_status.txt`): 97 paths added by commits of other tracks after the seal (new files under `pipeline/`, `scripts/bouchet/` and `data/`; checked at HEAD `8e9187b6`, before this document's generator `pipeline/tools/confirm_results_doc.py` was added), 6 unsealed `scripts/bouchet` files removed, 2 modified (`docs/CONFIRM_PREREG.md`, `scripts/bouchet/zoo_gpu.sbatch`; the second is not in SEAL.json). No file listed in SEAL.json other than the appendix of the pre-registration differs from its sealed hash.

### 2.3 Crash rows, infrastructure rows, re-runs

Every cell of every arm and root has status `ok`: **0 pipeline failures, 0 infrastructure re-runs, 0 other status**; `crash_rows.csv` of every root holds the header only; no `infra_reruns.json` exists in any root; all 810 `frz_` jobs (array tasks, the five scorers and the marker) ended COMPLETED 0:0 (no FAILED, TIMEOUT, CANCELLED or NODE_FAIL). No re-run of any kind was made, so no entry was needed in `COORDINATION.md` under rule 8.4. Missed items (a scored GT item without a row, counted as APE 100) are the only losses; per arm and root:

| root | arm | scene cells | status ok | pipeline_failure | infra_rerun_ok | other status | scored GT items | items found | items missed |
|---|---|---|---|---|---|---|---|---|---|
| main | BASE | 285 (285 distinct) | 285 | 0 | 0 | 0 | 1209 | 1208 | 1 |
| main | CAP | 285 (285 distinct) | 285 | 0 | 0 | 0 | 1209 | 1208 | 1 |
| main | FROZEN1 | 285 (285 distinct) | 285 | 0 | 0 | 0 | 1209 | 1207 | 2 |
| main | GTM_T0 | 285 (285 distinct) | 285 | 0 | 0 | 0 | 1209 | 1209 | 0 |
| main | GTM_T2 | 285 (285 distinct) | 285 | 0 | 0 | 0 | 1209 | 1208 | 1 |
| main | NAM8 | 285 (285 distinct) | 285 | 0 | 0 | 0 | 1209 | 1207 | 2 |
| main | ORN_T0 | 285 (285 distinct) | 285 | 0 | 0 | 0 | 1209 | 1208 | 1 |
| main | ORN_T2 | 285 (285 distinct) | 285 | 0 | 0 | 0 | 1209 | 1207 | 2 |
| main | SEG | 285 (285 distinct) | 285 | 0 | 0 | 0 | 1209 | 1208 | 1 |
| main | crash_rows.csv | 0 rows | | | | | | | |
| v3b_nom | BASE | 285 (285 distinct) | 285 | 0 | 0 | 0 | 1209 | 1207 | 2 |
| v3b_nom | FROZEN1 | 285 (285 distinct) | 285 | 0 | 0 | 0 | 1209 | 1203 | 6 |
| v3b_nom | crash_rows.csv | 0 rows | | | | | | | |
| v3b_high | BASE | 285 (285 distinct) | 285 | 0 | 0 | 0 | 1209 | 1200 | 9 |
| v3b_high | FROZEN1 | 285 (285 distinct) | 285 | 0 | 0 | 0 | 1209 | 1203 | 6 |
| v3b_high | crash_rows.csv | 0 rows | | | | | | | |
| e2only | BASE | 22 (22 distinct) | 22 | 0 | 0 | 0 | 91 | 91 | 0 |
| e2only | CAP | 22 (22 distinct) | 22 | 0 | 0 | 0 | 91 | 90 | 1 |
| e2only | FROZEN1 | 22 (22 distinct) | 22 | 0 | 0 | 0 | 91 | 91 | 0 |
| e2only | GTM_T0 | 22 (22 distinct) | 22 | 0 | 0 | 0 | 91 | 91 | 0 |
| e2only | GTM_T2 | 22 (22 distinct) | 22 | 0 | 0 | 0 | 91 | 91 | 0 |
| e2only | NAM8 | 22 (22 distinct) | 22 | 0 | 0 | 0 | 91 | 89 | 2 |
| e2only | ORN_T0 | 22 (22 distinct) | 22 | 0 | 0 | 0 | 91 | 91 | 0 |
| e2only | ORN_T2 | 22 (22 distinct) | 22 | 0 | 0 | 0 | 91 | 91 | 0 |
| e2only | SEG | 22 (22 distinct) | 22 | 0 | 0 | 0 | 91 | 91 | 0 |
| e2only | crash_rows.csv | 0 rows | | | | | | | |
| s9 | BASE | 23 (23 distinct) | 23 | 0 | 0 | 0 | 95 | 95 | 0 |
| s9 | crash_rows.csv | 0 rows | | | | | | | |

### 2.4 Independent recomputation (8.2 step 6)

`pipeline/tools/audit_recompute.py` (numpy / csv only, no import of the scorer) recomputed the main root from `rows_items.csv` / `rows_scenes.csv`: row checks 10881 item rows; the table's APE column against the APE recomputed from V_g and V_hat: largest difference 0.0; signed error column 0.0; missed share per scene 2.8e-17; **821 quantities compared, 1 disagreement(s)**: `/contrasts/C2/missed_share_scene_mean/p` recomputed 0.9431, scorer 0.9699. The one disagreement is a bootstrap p-value of an exploratory contrast (missed share, CAP - BASE, C2); its point estimate and interval agree and it enters no label, no Holm adjustment and no harm rule. All 32 hypothesis-level quantities (labels, estimates, intervals, p-values, Holm-adjusted p-values, the H3b upper bound, N and the shipping decision; the harm flags are not part of the compared set, they are in section 5) agree, and the recomputed shipping decision is the scorer's (`results/confirm/recompute_main/recompute.log`: `H1 SUPPORTED ... ships FROZEN1`). The tool lists 60 summary fields it does not recompute (counts `n`, `n_scenes` of contrasts and `extra_volume_share_mean`; the tool prints at most 60). Files: `results/confirm/recompute_main/`.

## 3. Primary hypothesis H1 and the absolute estimate

| | BASE | FROZEN-1 |
|---|---|---|
| median strict per-item volume APE % [95 % CI] (M5) | 24.7 [22.6, 26.5] | 19.6 [17.8, 21.8] |
| median signed error of found items % [95 % CI] (M6; positive = over-estimate) | +21.3 [+18.8, +24.0] | +15.2 [+13.0, +17.6] |
| same, family-clustered interval (B2, sensitivity) | 24.7 [18.2, 33.5] | 19.6 [14.5, 27.3] |
| missed items % | 0.1 | 0.2 |
| items with APE <= 10 % | 23.8 % | 29.8 % |
| 90th percentile APE % / mean APE capped at 100 % | 100.0 / 34.1 | 83.8 / 30.2 |
| per-scan volume APE % [95 % CI] (M7) | 18.7 [16.8, 21.4] | 14.1 [12.2, 16.1] |
| extras per scene / crashed scenes | 0.46 / 0 | 0.40 / 0 |

H1 = -5.08 points, scene-clustered [-6.69, -3.19], family-clustered [-7.62, -2.51]; U = -3.19 < 0, so **SUPPORTED** by 7.1; N = 285 is above N_min = 100 (not UNDERPOWERED); the difference is above 1 point, so the "below the 1-point threshold" sentence does not apply. Median of the paired item differences -3.51; FROZEN-1 is better on 65.2 % of the items and worse on 34.7 %. Median signed error over all items with missed counted as -100 (secondary): +15.2 [+12.8, +17.5] for FROZEN-1, +21.2 [+18.8, +24.0] for BASE.

Expectations written before scoring against what was observed (this table only sets the pre-registered text next to the files):

| expectation written before scoring (4.3, 1.4, B6) | observed |
|---|---|
| capture part of H1 about -2 points (DEV -2.3), segmentation part about -1.6, sum -3.9 | capture part (C2, CAP - BASE) -5.5 [-7.1, -3.7]; package part (C3, SEG - BASE) +0.2 [-0.2, +1.3]; sum of the two -5.3; H1 -5.1; interaction C8 +0.2 [-1.0, +1.1] |
| DEV dry run at N = 21 (B6): H1 -3.31 [-9.27, +1.84], capture part -3.84, package part -0.50 | N = 285: H1 -5.1 [-6.7, -3.2]; capture part -5.5 [-7.1, -3.7]; package part +0.2 [-0.2, +1.3] |
| projected H1 half-width at N = 200 about 2.2 (6.3), at 255 about 1.5 (B6) | observed half-width 1.75 (scene-clustered) |
| H3a expected clearly SUPPORTED (+17 to +19 points of own-name accuracy on DEV and TEST) | +20.6 [+17.2, +23.9] pp RNRI price |
| H4 uncertain (price up, exact down on TEST) | RNRI price +11.9 [+8.8, +15.0] pp; RNRI exact (C7) +4.7 [+1.7, +7.7] pp: both up, no reversal |
| H5 likely INCONCLUSIVE (a difference under about 7 points cannot be resolved at 200 scenes) | -13.9 [-23.2, -1.6] points on 98 scenes, Holm-adjusted p 0.029: SUPPORTED |

## 4. Secondary family and the arms

Holm family H2, H3a, H4, H5: see the table in section 1. Labels by 7.2: H2 SUPPORTED, H3a SUPPORTED, H4 SUPPORTED, H5 SUPPORTED; H3b NO HARM (upper bound +1.34 < +2.0). H4 is judged on price; the exact level has the same sign (C7 RNRI exact +4.7 [+1.7, +7.7] pp), so there is no reversal and the label is not "SUPPORTED WITH CAVEAT". NAM8 exists in the sealed runner, so H4 was TESTED (B3; every NAM8 name has count 1, a limitation stated in B3). H5 rests on the 98 scenes of the kcal population of 3.4 (all scored items carry mass and kcal and the manifest says no suspect mass; of 285 scenes), the same metric on all 278 `kcal_ok` scenes is row S7 below.

The capture change does not lower the per-plate kcal error: C2 (CAP - BASE) +5.9 [-1.9, +15.8] and C5 (FROZEN1 - SEG, exploratory) +5.4 [-3.0, +10.3], both with positive point estimates and intervals that include 0; the kcal gain of FROZEN-1 over BASE (H5) comes with the naming package (C3 -19.3 [-28.6, -4.4]). Per-plate kcal intervals are wide because the population is 98 scenes.

### 4.1 The four arms and NAM8 in one table (main root, iphone_v2, N = 285, 1209 items; kcal columns on the 98-scene kcal population)

| arm | capture / pipeline | median volume APE % [95 % CI] | median signed error % of found items [95 % CI] | missed items % | RNRI exact % | RNRI price % [95 % CI] | naming accuracy among found, price % | per-plate kcal APE % [95 % CI] | per-plate kcal signed % [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| BASE | stock, shipped | 24.7 [22.6, 26.5] | +21.3 [+18.8, +24.0] | 0.1 | 14.7 | 18.0 [15.5, 20.7] | 18.0 | 37.2 [27.1, 46.4] | -17.5 [-29.1, -9.3] |
| CAP | T2, shipped | 19.1 [17.6, 21.2] | +13.5 [+11.3, +15.9] | 0.1 | 14.4 | 16.8 [14.4, 19.5] | 16.8 | 43.2 [35.4, 48.1] | -24.6 [-41.4, -19.9] |
| SEG | stock, P8a + A1 + A5 | 24.9 [23.2, 27.7] | +23.0 [+20.1, +24.9] | 0.1 | 28.1 | 38.6 [35.7, 41.7] | 38.7 | 18.0 [14.4, 27.7] | +6.7 [-3.9, +11.6] |
| FROZEN1 | T2, P8a + A1 + A5 | 19.6 [17.8, 21.8] | +15.2 [+13.0, +17.6] | 0.2 | 28.5 | 39.0 [36.1, 41.9] | 39.0 | 23.3 [20.7, 28.6] | -2.6 [-12.1, +7.6] |
| NAM8 | T2, P8a + A1 + 8B names | 19.5 [17.7, 21.8] | +15.2 [+12.8, +17.5] | 0.2 | 23.7 | 27.0 [24.0, 30.2] | 27.1 | 37.5 [27.9, 43.3] | -21.0 [-33.9, -9.9] |

Paired differences against BASE (scene-clustered 95 % CI; negative APE = better):

| arm minus BASE | median volume APE (points) | RNRI exact (pp) | RNRI price (pp) | per-scan volume APE (points) | per-plate kcal APE (points) |
|---|---|---|---|---|---|
| CAP (C2) | -5.5 [-7.1, -3.7] | -0.3 [-2.0, +1.3] | -1.2 [-3.0, +0.6] | -4.6 [-7.0, -2.8] | +5.9 [-1.9, +15.8] |
| SEG (C3) | +0.2 [-0.2, +1.3] | +13.4 [+10.2, +16.6] | +20.6 [+17.2, +23.9] | +0.0 [-0.2, +0.7] | -19.3 [-28.6, -4.4] |
| FROZEN1 (C1) | -5.1 [-6.7, -3.2] | +13.7 [+10.6, +16.8] | +20.9 [+17.6, +24.3] | -4.6 [-7.0, -2.9] | -13.9 [-23.2, -1.6] |
| NAM8 (C9) | -5.2 [-6.8, -3.4] | +9.0 [+6.6, +11.5] | +9.0 [+6.4, +11.7] | -4.2 [-6.7, -2.5] | +0.2 [-9.8, +10.1] |

All paired contrasts of section 2.2 as printed by the scorer (`results/confirm/main/summary.md`; C4, C5, C8 and C9 are exploratory by 4.2):

| id | contrast | n items / scenes | median APE (points) | RNRI exact (pp) | RNRI price (pp) | per-scan volume APE | per-plate kcal APE | missed share (pp) | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| C1 | FROZEN1 - BASE | 1209 / 285 | -5.1 [-6.7, -3.2] | +13.7 [+10.6, +16.8] | +20.9 [+17.6, +24.3] | -4.6 [-7.0, -2.9] | -13.9 [-23.2, -1.6] | +0.1 [+0.0, +0.2] | -0.07 [-0.16, +0.03] |
| C2 | CAP - BASE | 1209 / 285 | -5.5 [-7.1, -3.7] | -0.3 [-2.0, +1.3] | -1.2 [-3.0, +0.6] | -4.6 [-7.0, -2.8] | +5.9 [-1.9, +15.8] | -0.0 [-0.3, +0.2] | +0.21 [+0.12, +0.32] |
| C3 | SEG - BASE | 1209 / 285 | +0.2 [-0.2, +1.3] | +13.4 [+10.2, +16.6] | +20.6 [+17.2, +23.9] | +0.0 [-0.2, +0.7] | -19.3 [-28.6, -4.4] | +0.0 [+0.0, +0.0] | -0.17 [-0.24, -0.12] |
| C4 | FROZEN1 - CAP | 1209 / 285 | +0.5 [-0.2, +1.4] | +14.1 [+10.8, +17.2] | +22.2 [+18.8, +25.4] | -0.1 [-0.9, +0.8] | -19.8 [-26.3, -10.8] | +0.1 [+0.0, +0.3] | -0.28 [-0.37, -0.21] |
| C5 | FROZEN1 - SEG | 1209 / 285 | -5.3 [-7.2, -3.7] | +0.3 [-1.4, +2.0] | +0.3 [-1.4, +2.1] | -4.6 [-7.3, -3.1] | +5.4 [-3.0, +10.3] | +0.1 [+0.0, +0.2] | +0.11 [+0.03, +0.19] |
| C6 | GTM_T2 - GTM_T0 | 1209 / 285 | -5.7 [-7.4, -4.0] | -0.1 [-0.3, +0.0] | -0.1 [-0.3, +0.0] | -5.3 [-7.6, -3.8] | +0.2 [-2.8, +5.0] | +0.1 [+0.0, +0.2] | +0.00 [+0.00, +0.00] |
| C7 | FROZEN1 - NAM8 | 1209 / 285 | +0.1 [-0.4, +0.8] | +4.7 [+1.7, +7.7] | +11.9 [+8.8, +15.0] | -0.4 [-1.2, +0.0] | -14.1 [-20.1, -3.5] | +0.0 [+0.0, +0.0] | -0.01 [-0.04, +0.01] |
| C8 | (FROZEN1 - SEG) - (CAP - BASE) | 1209 | +0.2 [-1.0, +1.1] | | | | | | |

Diagnostic arms (they use ground-truth masks or names by construction; no decision depends on them):

| arm | capture / pipeline | median volume APE % [95 % CI] | median signed error % of found items [95 % CI] | missed items % | RNRI exact % | RNRI price % [95 % CI] | naming accuracy among found, price % | per-plate kcal APE % [95 % CI] | per-plate kcal signed % [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| GTM_T0 | stock, GT masks and names (diagnostic) | 25.4 [23.0, 27.7] | +24.2 [+21.9, +26.8] | 0.0 | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 16.7 [10.2, 24.1] | +6.9 [+1.3, +13.7] |
| GTM_T2 | T2, GT masks and names (diagnostic) | 19.7 [17.2, 22.0] | +16.8 [+14.9, +19.7] | 0.1 | 99.9 | 99.9 [99.7, 100.0] | 100.0 | 16.9 [12.4, 22.7] | +1.8 [-3.6, +12.4] |
| ORN_T0 | stock, oracle names (diagnostic) | 24.9 [23.0, 27.2] | +22.9 [+20.0, +24.8] | 0.1 | 93.5 | 94.0 [92.1, 95.8] | 94.1 | 15.5 [11.6, 22.9] | +6.0 [+0.8, +12.2] |
| ORN_T2 | T2, oracle names (diagnostic) | 19.6 [17.8, 21.8] | +15.5 [+13.2, +17.6] | 0.2 | 94.5 | 95.1 [93.5, 96.6] | 95.3 | 16.0 [12.4, 23.0] | +0.9 [-4.7, +8.2] |

All nine arms, verbatim from the scorer (`results/confirm/main/summary.md`):

| arm | scenes | items | median APE % | median signed % (found) | missed % (items) | APE<=10 % | p90 APE | per-scan vol APE | RNRI exact | RNRI price | name acc found (price) | per-plate kcal APE | per-plate kcal signed | extras / scene | extra vol share % | crashed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE | 285 | 1209 | 24.7 [22.6, 26.5] | 21.3 [18.8, 24.0] | 0.1 | 24 | 100.0 | 18.7 [16.8, 21.4] | 14.7 | 18.0 [15.5, 20.7] | 18.0 | 37.2 [27.1, 46.4] | -17.5 [-29.1, -9.3] | 0.46 | 3.5 | 0 |
| CAP | 285 | 1209 | 19.1 [17.6, 21.2] | 13.5 [11.3, 15.9] | 0.1 | 31 | 83.2 | 14.1 [11.9, 15.6] | 14.4 | 16.8 [14.4, 19.5] | 16.8 | 43.2 [35.4, 48.1] | -24.6 [-41.4, -19.9] | 0.68 | 4.1 | 0 |
| FROZEN1 | 285 | 1209 | 19.6 [17.8, 21.8] | 15.2 [13.0, 17.6] | 0.2 | 30 | 83.8 | 14.1 [12.2, 16.1] | 28.5 | 39.0 [36.1, 41.9] | 39.0 | 23.3 [20.7, 28.6] | -2.6 [-12.1, 7.6] | 0.40 | 2.2 | 0 |
| GTM_T0 | 285 | 1209 | 25.4 [23.0, 27.7] | 24.2 [21.9, 26.8] | 0.0 | 22 | 105.8 | 20.4 [19.0, 22.8] | 100.0 | 100.0 [100.0, 100.0] | 100.0 | 16.7 [10.2, 24.1] | 6.9 [1.3, 13.7] | 0.00 | 0.0 | 0 |
| GTM_T2 | 285 | 1209 | 19.7 [17.2, 22.0] | 16.8 [14.9, 19.7] | 0.1 | 28 | 85.0 | 15.1 [12.7, 17.1] | 99.9 | 99.9 [99.7, 100.0] | 100.0 | 16.9 [12.4, 22.7] | 1.8 [-3.6, 12.4] | 0.00 | 0.0 | 0 |
| NAM8 | 285 | 1209 | 19.5 [17.7, 21.8] | 15.2 [12.8, 17.5] | 0.2 | 30 | 84.2 | 14.5 [12.7, 16.2] | 23.7 | 27.0 [24.0, 30.2] | 27.1 | 37.5 [27.9, 43.3] | -21.0 [-33.9, -9.9] | 0.41 | 3.2 | 0 |
| ORN_T0 | 285 | 1209 | 24.9 [23.0, 27.2] | 22.9 [20.0, 24.8] | 0.1 | 24 | 100.1 | 18.7 [17.1, 21.7] | 93.5 | 94.0 [92.1, 95.8] | 94.1 | 15.5 [11.6, 22.9] | 6.0 [0.8, 12.2] | 0.29 | 2.0 | 0 |
| ORN_T2 | 285 | 1209 | 19.6 [17.8, 21.8] | 15.5 [13.2, 17.6] | 0.2 | 30 | 83.8 | 14.1 [12.4, 16.1] | 94.5 | 95.1 [93.5, 96.6] | 95.3 | 16.0 [12.4, 23.0] | 0.9 [-4.7, 8.2] | 0.39 | 2.2 | 0 |
| SEG | 285 | 1209 | 24.9 [23.2, 27.7] | 23.0 [20.1, 24.9] | 0.1 | 24 | 100.1 | 18.7 [16.9, 21.7] | 28.1 | 38.6 [35.7, 41.7] | 38.7 | 18.0 [14.4, 27.7] | 6.7 [-3.9, 11.6] | 0.29 | 2.0 | 0 |

## 5. Harm flags and what ships

| criterion (7.3), arm minus BASE | FROZEN1 (C1) value, holds | CAP (C2) value, holds | SEG (C3) value, holds |
|---|---|---|---|
| 1 median volume APE: L > 0 | L = -6.69; no | L = -7.08; no | L = -0.17; no |
| 2 per-plate kcal APE: L > 0 | L = -23.18; no | L = -1.87; no | L = -28.60; no |
| 3 RNRI price: U < 0 | U = +24.26 pp; no | U = +0.57 pp; no | U = +23.92 pp; no |
| 4 missed share: L > 0 and point > +2 pp | point +0.06 pp, L = +0.00 pp; no | point -0.03 pp, L = -0.26 pp; no | point +0.00 pp, L = +0.00 pp; no |
| 5 extras per scene: L > 0 and point > +0.25 | point -0.07, L = -0.16; no | point +0.21, L = +0.12; no | point -0.17, L = -0.24; no |
| 6 crash share more than 2 pp above BASE | difference +0.0 pp; no | difference +0.0 pp; no | difference +0.0 pp; no |

Scorer's flags (`summary.json`, `hypotheses.harm`): FROZEN1: none; CAP: none; SEG: none. By the table of 7.4: H1 SUPPORTED and no harm flag for FROZEN-1, so **FROZEN1 ships**; the component rule is not invoked. No harm flag was raised for the half-arms CAP and SEG either. Near-threshold case, stated so that it is visible: CAP has +0.21 extras per scene against BASE (interval [+0.12, +0.32], lower bound above 0), which satisfies the first condition of criterion 5 but not the second (point estimate above +0.25); FROZEN-1 has -0.07.

## 6. Pre-registered sensitivity rows (all exploratory: unadjusted intervals, no label, none enters section 7)

### 6.1 S1 and S2: other simulated sensors (`variants/variants.json`; `frozen_score variants`, run after the primary; 285 scenes each)

| row (SENSITIVITY) | scenes | basis | items | BASE median APE % | FROZEN1 median APE % | paired FROZEN1 - BASE (points) |
|---|---|---|---|---|---|---|
| S1 lidar_v3b nominal | 285 | variant sensor | 1209 | 23.3 [20.9, 25.4] | 21.7 [19.9, 23.7] | -1.6 [-3.3, +0.6] |
| S1 lidar_v3b nominal | 285 | iphone_v2, same scenes | 1209 | 24.7 [22.6, 26.5] | 19.6 [17.8, 21.8] | -5.1 [-6.7, -3.2] |
| S2 lidar_v3b high (bias 4.8 mm) | 285 | variant sensor | 1209 | 26.5 [24.5, 29.1] | 26.0 [24.3, 28.5] | -0.5 [-2.7, +1.7] |
| S2 lidar_v3b high (bias 4.8 mm) | 285 | iphone_v2, same scenes | 1209 | 24.7 [22.6, 26.5] | 19.6 [17.8, 21.8] | -5.1 [-6.7, -3.2] |

| variant root (SENSITIVITY) | arm | median signed error of found items % | RNRI price % | per-plate kcal APE % |
|---|---|---|---|---|
| v3b_nom | BASE | +16.6 [+13.3, +18.9] | 17.8 [15.2, 20.5] | 37.0 [27.3, 42.9] |
| v3b_nom | FROZEN1 | +11.8 [+8.8, +14.8] | 38.3 [35.5, 41.2] | 20.3 [16.6, 24.6] |
| v3b_nom | FROZEN1 - BASE | - | +20.5 [+17.1, +23.9] pp | -16.7 [-24.6, -6.0] points (98 scenes) |
| v3b_high | BASE | +14.2 [+11.8, +17.4] | 17.8 [15.2, 20.5] | 34.0 [25.6, 42.7] |
| v3b_high | FROZEN1 | +13.9 [+10.8, +16.0] | 38.4 [35.5, 41.3] | 18.1 [13.4, 24.4] |
| v3b_high | FROZEN1 - BASE | - | +20.6 [+17.3, +23.8] pp | -16.0 [-26.1, -6.0] points (98 scenes) |

The scorer also printed a section-7 label for each variant root (v3b_nom H1 INCONCLUSIVE, "ships BASE"; v3b_high H1 INCONCLUSIVE, "ships BASE"): section 5 gives these rows no label and no decision, so these printouts are not results of the pre-registration; they are listed so that nothing is withheld.

### 6.2 S3 to S8 and S11, S7 (main root, same single run restricted to subsets chosen once from the BASE rows; B9.5, B19.7)

| row (all SENSITIVITY: unadjusted intervals, no label) | items | BASE median APE % | FROZEN1 median APE % | paired FROZEN1 - BASE (points) |
|---|---|---|---|---|
| S3_fresh_families | 952 | 25.9 [24.0, 28.7] | 21.8 [19.1, 24.3] | -4.2 [-6.4, -2.2] |
| S3_seen_families | 257 | 19.8 [15.9, 23.6] | 13.3 [11.0, 16.4] | -6.5 [-9.4, -3.0] |
| S4_scenes_without_an_old_pool_mesh | 939 | 23.6 [20.6, 26.0] | 19.2 [17.3, 22.0] | -4.3 [-5.9, -1.9] |
| S5_convex | 271 | 10.6 [8.8, 11.8] | 9.0 [7.8, 10.5] | -1.6 [-2.9, +0.2] |
| S5_concave | 938 | 31.1 [28.1, 33.6] | 25.7 [22.8, 28.1] | -5.4 [-7.7, -2.8] |
| S6_recipe_v1 | 600 | 21.3 [18.8, 24.6] | 18.3 [16.0, 21.3] | -2.9 [-5.5, -0.6] |
| S6_recipe_v2 | 609 | 27.9 [24.7, 32.6] | 21.1 [18.1, 24.9] | -6.9 [-10.2, -4.0] |
| S8_volume_source_mesh_repaired_meshfix | 1074 | 24.6 [22.4, 26.4] | 19.6 [17.7, 21.9] | -5.0 [-6.5, -3.0] |
| S8_volume_source_mesh_weld | 135 | 27.9 [18.3, 35.4] | 17.9 [13.7, 27.1] | -10.0 [-17.2, -0.1] |
| S11_identity_bit_exact_scenes | 1050 | 24.3 [21.8, 26.3] | 19.7 [17.8, 22.0] | -4.7 [-6.1, -2.5] |
| S11_identity_roundoff_only_scenes | 159 | 27.1 [22.4, 35.2] | 18.5 [14.2, 26.5] | -8.7 [-15.6, -2.0] |
| S7_kcal_all_kcal_ok_scenes (per-plate kcal APE, 278 scenes) | - | 32.8 [28.7, 37.4] | 24.8 [21.2, 28.9] | -8.0 [-14.0, -2.4] |

Family status of the scenes (counts only, from SEAL.json): fresh_only 106, mixed 176, seen_only 3. S11 compares the 248 scenes whose shared-frame records are bit-identical (`identity_exact`) with the 37 round-off-only scenes of B19.

### 6.3 S9: selection check for the T2 requirement (`s9_report/s9.json`; BASE alone, stock scans; 23 scenes absent only because their T2 capture failed QA, 7.4 % of the 310 accepted scenes)

| set | scenes | items | BASE median APE % [95 % CI] |
|---|---|---|---|
| included (the sealed list) | 285 | 1209 | 24.7 [22.6, 26.5] |
| excluded, T2 failed | 23 | 95 | 27.9 [21.7, 31.2] |
| excluded minus included (SENSITIVITY) | | | +3.3 [-3.8, +8.1] |

### 6.4 S10 (B12): the 22 scenes that fail only the near-plane gate, T2 scan with the offending low frames removed (e2only root, all arms; 22 scenes, 91 items, below N_min; SENSITIVITY, no label, verdict unchanged)

| arm (S10, SENSITIVITY, 22 scenes, 91 items) | median volume APE % [95 % CI] | median signed error % of found items | RNRI price % [95 % CI] | per-plate kcal APE % [95 % CI] |
|---|---|---|---|---|
| BASE | 27.3 [21.3, 31.0] | +24.7 [+13.0, +29.6] | 14.3 [8.5, 20.9] | 39.2 [12.3, 62.8] |
| CAP | 24.1 [17.1, 37.3] | +13.0 [+1.1, +22.2] | 16.5 [9.5, 24.4] | 30.5 [23.6, 73.6] |
| SEG | 27.9 [22.0, 35.7] | +25.0 [+13.2, +29.6] | 37.4 [27.8, 47.4] | 12.2 [5.3, 70.3] |
| FROZEN1 | 23.5 [17.4, 36.6] | +14.9 [+4.0, +23.5] | 34.1 [25.6, 43.2] | 23.5 [13.5, 54.0] |
| NAM8 | 24.0 [17.3, 36.6] | +14.5 [+3.7, +23.4] | 20.9 [12.8, 30.2] | 34.1 [9.1, 93.0] |

C1 (FROZEN1 - BASE) on these scenes: median APE -3.8 [-8.6, +9.2], family-clustered [-6.59, +3.87], RNRI price +19.8 [+9.3, +29.7] pp, per-plate kcal APE -15.7 [-46.3, +41.4] (5 scenes). The scorer printed H1 INCONCLUSIVE (N = 22, UNDERPOWERED) and "ships BASE" for this root; B12 gives S10 no label and no decision, so that printout is scorer output, not a result of the pre-registration. Full table: `results/confirm/e2only/summary.md`.

### 6.5 Family M (masks-first, B15): pending

Family M is not built here and is not part of this document. Its sealed-set run belongs to track MAIN/famM-sealed (trigger job `fm_trigger` 35725292, queued before the run ended, started by `RUN_DONE`); its tables go to `results/famm/sealed/` and `docs/FAMILY_M.md`. State at the time of writing is given in section 10. B14 / threat 23 (the automatic order refines poses before masks exist) cannot be assessed until family M is read.

## 7. Deviations from the pre-registration

### 7.1 Amendments made before sealing (appendix B; all dated 2026-12-03 / 04, before any CONFIRM scene was scored or run; none changes sections 3, 4 or 7)

| no. | content |
|---|---|
| B1 | scene target 300, list frozen at 300 passing scenes or 08:00 CST 2026-12-04 (applied through B18) |
| B2 | family-clustered sensitivity interval next to every scene-clustered item-level interval (reported above) |
| B3 | NAM8 as implemented: the shipped 8B namer's set with every name count 1; H4 TESTED |
| B4 | threats 18-21 added |
| B5 | the one command, chain structure and time limits (3600 s per CPU cell, 7200 s per GPU scan) |
| B6 | section 6 updated with the DEV dry run (label DEV) |
| B7 | correction of the simulator pose statement (rotation inconsistency about twice real, translation matches) |
| B8 | open choices closed (NAM8 exists, hash table, kcal cache starts empty, file locations, time limits, monitoring) |
| B9 | five clarifications of section 3 (no usable lift = crash row, extra volume share, N and Holm with NOT TESTED p = 1, sealed-scoring refusal, convexity / S4 / S5 subset conventions) |
| B10 | primary population = scenes whose stock and T2 captures pass every automatic QA gate incl. E2_near_plane; S9 triggered by construction |
| B11 | threat 22, selection on capture geometry |
| B12 | sensitivity S10, E2-only scenes with offending low frames removed |
| B13 | no amendment of this number exists in `docs/CONFIRM_PREREG.md` (numbering goes from B12 to B14) |
| B14 | stage order of the automatic chain (pose refinement before masks exist) against the component studies; threat 23; GTM arms and component studies ran masks-first |
| B15 | sensitivity family M (masks-first), not built before sealing |
| B16 | P8a alone instead of the formal Ca freeze (P8a + P3fg) of SAM_PROMPTING Addendum 3 |
| B17 | left open (root order; owner veto of the 7.1 thresholds); settled by B22 for the root order |
| B18 | list frozen on 2026-12-04 04:44 CST: 310 accepted, 285 in the list |
| B19 | identity-gate tolerance 1e-12: the tolerant list (285) is primary, the strict list (248) is sensitivity S11; E2-only 22 scenes, S9 23 scenes |
| B20 | two dead scenes (s991207, s991405) excluded as data inconsistencies |
| B21 | threat 24, render hardware differs between the captures |
| B22 | `CONFIRM_SEQ=none` (independent root chains), sealed run has GPU priority over validation generation |
| B23 | code and tooling changes between the audit and the seal (identity tolerance, near-plane classification of the kit, S11 and `identity_exact`, `volume_source`, metadata join check, weights re-check) |

### 7.2 What happened during or after the run

* The marker job `frz_done` (35701693) is an operational addition to the registered command; it touches no run data.
* No cell failed, no re-run was made, no scene was dropped, no scorer or list edit was made, and the first table printed by the scorer is the result reported here (8.2 step 5). The post-run steps that STATUS.md of MAIN/seal lists as separate (S1 / S2 `variants`, S9 report, independent recomputation) were run exactly as documented (jobs `mres_post` 35756705 and `mres_verify` 35756871, CPU, outputs outside every sealed path).
* The run finished earlier than the seal track's estimate; GPU a, b and kcal stages had no time-out (all `frz_` jobs COMPLETED 0:0).
* The scorer's own list of pre-registration mismatches (`summary.md`, "Prereg mismatches") is printed verbatim in `results/confirm/main/summary.md`: M1 (a cell with fewer than 50 lifted food points would be a crash row; 0 such cells here) and three notes about DEV metadata that do not apply to the CONFIRM root.
* A clarification of the label rule was logged by the planner before the run ended (section 9); the pre-registration file was not edited.
* Naming of this file: the pre-registration (8.2 step 7) calls it `docs/CONFIRM_RESULT.md`; the track brief and this repository use `docs/CONFIRM_RESULTS.md`.
* The s9 root has no `kcal_cache.json` (B8.5 says the cache of each root is published; the other four roots have one, s9 wrote none; not examined further).
* A family M job was queued by another track before the run ended and starts only after `RUN_DONE`; it writes under `$S/famm/sealed`, nothing under `$S/frozen/confirm`.

## 8. Limits (pre-registration section 9, restated with what this run adds)

* **Simulated everything.** BlenderProc renders of scanned meshes, the `iphone_v2` depth simulator and ARKit-like simulated poses (rotation inconsistency about twice real, translation about real, B7; global tilt 3 to 10 times the real up deviation, N = 2 real scans). `lidar_v3b` calibration is calibration, not validation. The result depends on the sensor model: S1 and S2 show the volume difference of -1.6 [-3.3, +0.6] and -0.5 [-2.7, +1.7] on the two `lidar_v3b` models against -5.1 [-6.7, -3.2] on `iphone_v2`.
* **The automatic chain refines poses before masks exist** (B14, `docs/REAL_MASKS.md`): in every automatic arm the pose refinement uses its depth-only accept rule and `support_local` is skipped; the component studies and the GTM arms ran masks-first, so H2 / C6 measure the capture effect in the component studies' volume path, not in the automatic arms' path. Family M (B15) is the pre-registered check and is pending.
* **Pose-drift model (PAR/posereal, another track's finding on DEV evidence, 21 scenes, not a pre-registered row):** the sealed scans carry the simulator's poses, whose drift grows with the frame count, so T2 (32 frames) is penalised against the stock capture (24 frames) relative to a pose model matched to the two real scans (COORDINATION.md, "2026-12-04 18:54 CST PAR/posereal", `results/par_posereal/summary.md` on `par-tracks` commit `c6b6c51e`). So the size of the capture effect measured here depends on the simulator's drift model (B7 and threat 20 say the benefit of the extra frames is probably understated, PAR's DEV evidence points the same way); whether it holds under real ARKit drift is open (the matched model itself rests on N = 2 real scans).
* **No real scan, no real food.** Whether the low ring is accepted by users, whether the real sensor behaves like the simulator at grazing angles and whether naming works on real photographs are not tested; nothing here is a real-world accuracy. Real validation is a separate pre-registered session.
* **One generator, one set, plates only.** Held-out families test the food, not the generator; no statement about bowls.
* **Capture geometry selection (B10, B11):** scenes whose low-ring path hits the near-plane gate are not in the primary list; S9 and S10 above report what BASE and all arms do on them, and neither changes the verdict.
* **Learned correction is OFF in BASE:** BASE is the shipped geometry stage with the correction switched off, not the correction-on pipeline of `docs/KCAL_E2E_BASELINE.md`.
* **BASE is a weak namer** (RNRI price 18.0 %, exact 14.7 %), so H3a, H4 and H5 are easy against it (threat 15); the ORN diagnostic shows the naming ceiling (95.1 % price at T2 against 39.0 % for FROZEN-1).
* **Kcal truth** comes from the same FNDDS table the pipeline prices with (circularity, threat 13); H5 uses only 98 of 285 scenes.
* **Not compared with DEV numbers one to one:** the DEV dry run (21 scenes, B6) had median APE 13.31 % (BASE) and 10.00 % (FROZEN1); here 24.7 [22.6, 26.5] and 19.6 [17.8, 21.8].

## 9. Readings the text left open

PAR (second session) wrote a blind second scorer from the pre-registration text alone and found 28 places where the text allows two readings: register `git show par-tracks:docs/BLIND_SCORE.md`, section 6 (entries A01-A28; blind scorer frozen at commit `aa714ed8`, register read at `par-tracks` head `c6b6c51e`). The planner logged a clarification in `/home/nate/Thesis/COORDINATION.md` BEFORE the run ended, entry headed "2026-12-04 13:59 CST MAIN - clarification of the sealed pre-registration's label rule" (marker job PENDING, `RUN_DONE` absent at that moment): the operational definition is the behaviour of the sealed scorer; for 7.1, SUPPORTED takes precedence whenever U < 0 (`pipeline/eval/frozen_score.py` line 440, hashed in SEAL.json; the text's INCONCLUSIVE row, "L <= -2.0 and U >= 0", agrees). **Every label in this document is the sealed scorer's.**

At the published numbers the reading of A06 does not arise for H1: U = -3.19 < 0 and L = -6.69 is not above -2.0, so the NOT SUPPORTED condition (L > -2.0) does not hold and no alternative reading of the 7.1 table gives a different label. A15 (N < 100) does not apply at N = 285.

**The comparison with PAR's alternative switches on the sealed rows is PENDING:** at the time of writing `COORDINATION.md` holds no entry of PAR with results of its blind scorer on the sealed rows (PAR's entry of 14:10 CST announced that it would read them from `results/confirm/` once MAIN/results had logged the run as over; that was logged at 18:52 CST, commit `8e9187b6`). This document does not wait for it. When PAR logs the results, this section is to be completed with every number or label that an alternative reading changes, side by side with the sealed scorer's value and marked as alternative (regenerate with `--par-section FILE`).

PAR's own note names the register entries that can move a label or the ship decision (A06, A15, A07, A17) or a printed number (A01, A02). At the published numbers: A06 and A15 do not arise (above); A07 (the H4 caveat needs an exact-level interval of the opposite sign) does not arise either, the exact-level interval of C7 being [+1.7, +7.7] pp; A17 (the component rule) is not invoked because H1 is SUPPORTED with no harm flag; A01 (missed share pooled over items or mean over scenes) changes the printed figure for FROZEN-1 from 0.15 % (scene mean) to 0.17 % (pooled), against a threshold of +2 pp in criterion 4. A02 (median or mean of the per-scan volume and per-plate kcal APE) is not evaluated here.

## 10. Pending items

* Family M on the sealed set (B15): not built here; state at the time of writing: RUNNING when checked (2026-12-04 19:06 CST, job states only, no output read): the trigger `fm_trigger` 35725292 COMPLETED (it started the chain 19:42:35 EST, right after `RUN_DONE`), `fm_prep` 35756242 COMPLETED, the array `fm_m` 35756243 (56 tasks) RUNNING since 19:43 EST, `fm_mprice` 35756244 and `fm_scoreM` 35756245 PENDING behind it. Its tables are MAIN/famM-sealed's to produce (`results/famm/sealed/`, `docs/FAMILY_M.md`). The command was issued by MAIN/famM-sealed's trigger and must NOT be issued again (it is `docs/FAMILY_M.md` section 7: `bash $S/famm/code_951db70b/scripts/bouchet/fm_sealed.sh $S/famm/code_951db70b`; it refuses a second start). The next steps (wait for `fm_scoreM`, fetch, tables, seal check) are in the section "HAND-OFF for the sealed-set tables" of `/home/nate/data/foodseg_main/famm/STATUS.md`, to be done by a fresh agent of that track; the family M numbers then replace "pending" in section 6.5 and in the B14 / threat 23 row of section 11 (regenerate this document).
* PAR blind second scorer on the sealed rows with each alternative switch: see section 9.
* Real validation (separate pre-registered session).

## 11. Threats of section 10 against what the pre-registered rows show

This table only sets the pre-registered handling (the row named in the threat table) next to its published number; it adds no analysis.

| threat | pre-registered row | published value |
|---|---|---|
| 1 leakage of DEV choices | S3 fresh / seen families, S4 | fresh -4.2 [-6.4, -2.2] (952 items), seen -6.5 [-9.4, -3.0] (257 items); S4 -4.3 [-5.9, -1.9]; the effect is present in both, the errors are lower on seen families |
| 3 composed chain untested | absolute estimate, ORN diagnostic | FROZEN-1 19.6 [17.8, 21.8] %; ORN_T2 (oracle names) 19.6 [17.8, 21.8] %; naming accuracy RNRI price 39.0 % against 95.1 % with oracle names |
| 4 matching rule | missed share, extras, p90, share <= 10 % | missed 0.2 % vs 0.1 %; extras per scene 0.40 vs 0.46; p90 83.8 vs 100.0 |
| 5 selective scene acceptance | S9 | +3.3 [-3.8, +8.1] points (23 excluded scenes, BASE alone); the interval includes 0 |
| 9 T2 on recipe-v2 scenes | S6 | v1 -2.9 [-5.5, -0.6]; v2 -6.9 [-10.2, -4.0] |
| 13 kcal truth | S7 | all `kcal_ok` scenes (278): -8.0 [-14.0, -2.4] against -13.9 [-23.2, -1.6] on the 98-scene population |
| 15 baseline strawman | BASE naming, ORN rows | BASE RNRI price 18.0 %, exact 14.7 % |
| 20-21 sensor and drift dependence (B4) | S1, S2 | -1.6 [-3.3, +0.6] and -0.5 [-2.7, +1.7] (intervals include 0), against -5.1 [-6.7, -3.2] on `iphone_v2` |
| 22 selection on capture geometry (B11) | S9, S10 | S9 above; S10 C1 -3.8 [-8.6, +9.2] on 22 scenes |
| 23 automatic order vs masks-first (B14) | family M | pending (section 6.5) |
| 7, 18, 19, 24 noise draws, exposure, render hardware | covariates in the QA JSON | not examined here (published as covariates, no row is pre-registered) |
| 10, 14 winner's curse, namer nondeterminism | none | winner's curse: the DEV expectation was a sum of -3.9 and H1 is -5.1; namer nondeterminism (about 3 % of names) was not measured |

## 12. Exploratory (not pre-registered)

None.

## 13. Files

`results/confirm/<root>/` for root in main, v3b_nom, v3b_high, e2only, s9: `rows_items.csv`, `rows_scenes.csv`, `crash_rows.csv`, `summary.json`, `summary.md`, `rows.sha256` (not for s9), `kcal_cache.json`, `RUN_MARKER` (commit `8e9187b6`, copied unchanged from `$S/frozen/confirm/<root>/`). `results/confirm/variants/`, `results/confirm/s9_report/` (post-run steps), `results/confirm/accounting.md`, `results/confirm/recompute_main/`, `results/confirm/seal_check/`. Regenerate this document: `python3 -I pipeline/tools/confirm_results_doc.py --confirm results/confirm --out docs/CONFIRM_RESULTS.md`.
