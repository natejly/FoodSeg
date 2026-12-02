# FoodSeg: state of the work, 2026-12-01

Prepared for the author (Nate Ly) and his advisor (Alex Wong). This document merges four independent audits of the repository and was spot-checked against the files in this clone while it was written. Paths are relative to the repository root.

Labels used for every number:

- **verified**: re-computed on this machine from a saved file in this clone (the command is named).
- **quoted**: copied from the file named, not re-computed.
- **inferred**: my reading of the evidence, not a measurement.

Abbreviations, defined once. APE = absolute percentage error (median APE is the median over items of |prediction - truth| / truth). MAPE = mean APE. MF3D = MetaFood3D (about 750 food meshes with weights). NV-3D = NutritionVerse-3D. N5k = Nutrition5k (overhead RGB-D images of cafeteria dishes with weighed mass and kcal). SAM 3 = the promptable segmenter, SAM 3D = single-image shape completion, VLM = vision-language model (Qwen3-VL-8B), TSDF = truncated signed distance fusion, FNDDS = USDA food and nutrient database. CI = 95% confidence interval (bootstrap unless stated). pp = percentage points.

## 1. Summary

1. The thesis asks whether a handheld iPad LiDAR orbit, SAM 3 masks, VLM food names and a density table give per-item mass and energy within about 13% (the published 2D RGB-D level on N5k), and which stage limits accuracy.
2. The code is far along: an end-to-end pipeline exists (`pipeline/foodscan/`) with pre-registered negative results documented in `RESEARCH_HISTORY.md`. No final report draft exists; the only LaTeX is the October midterm (`docs/midterm/thesis/main.tex`), which describes an older pipeline.
3. Sub-5% volume error is only shown on simulated single-item scans (verified: median APE 2.17% on 99 NV-3D scans, 3.92% on 290 MF3D scans).
4. Mass error on MF3D is 21.1% median (verified), dominated by the density table and naming, not volume. On real N5k dishes the zero-shot single-frame pipeline gives 46.9% median kcal APE (quoted, `results/n5k_e2e/RESULTS.md`).
5. Real-scan evidence is 2 scans of one meal, 4 items. `results/BEST_RESULTS.md` itself calls it "not a claimable result".
6. Largest risk: the headline question (error on real handheld scans) has no adequate evidence, and the weighed-meal dataset the proposal promised was not collected. The report is due to the advisor on 7 December, six days from today.
7. Second risk: this clone cannot run the pipeline (no raw scans, no GPU stack), so every claim here rests on saved outputs.
8. Several headline numbers disagree between files by small amounts (section 4.2); the disagreements are explained but not yet resolved in one place.

## 2. What the thesis claims

### 2.1 Research question and sub-questions (quoted, `docs/midterm/thesis/main.tex`, Introduction and Conclusion; proposal `Senior_Thesis_FALL2026__Ly__Nate (1).pdf`, dated 2 October 2026)

Research question: can a handheld LiDAR scan, a promptable segmenter (SAM 3), a language model for names (Qwen3-VL-8B) and a density table give per-item mass and energy within about 13% error, the published 2D RGB-D level on N5k, and which stage limits accuracy.

| RQ | Question | Status in this clone |
|---|---|---|
| RQ1 | Does a full orbit beat a single RGB or RGB-D frame? | Only on synthetic data: orbit vs overhead +26 pp [+20, +34] against the envelope truth, but +0 [-10, +9] against solid-volume truth (quoted, `results/rq1/envelope.md` lines 108 and 113). No real-scan RQ1 test exists. |
| RQ2 | Does lifting SAM 3 into 3D give usable per-item segments, compared with open-vocabulary 3D methods? | The lift is built and scored only through downstream volume error. No 2D IoU or Dice for SAM 3 masks exists anywhere. The comparison with an open-vocabulary 3D method (Search3D) was never run (inferred: no Search3D file or result in the clone). |
| RQ3 | Does SAM 3D completion beat closing the shape at the plate plane? | The midterm reports 3.9% / 5.2% MAPE for SAM 3D (quoted, `results/sam3d_real/improvements/REPORT.md` lines 27 and 60), measured on 4 item-scans with settings tuned on those same scans. Later work rejected every SAM 3D variant (quoted, `RESEARCH_HISTORY.md`). So RQ3 is answered "no, not on current evidence", not by the midterm number. |

### 2.2 Contributions as stated in the midterm

The midterm lists a working capture-to-nutrition pipeline, an N5k 2D regression baseline, a synthetic scan generator, a naming study, a density study and a SAM 3D study (inferred from the section list of `docs/midterm/thesis/main.tex`, lines 151-308).

### 2.3 How the midterm claims relate to the current pipeline

| Midterm claim | Check against the repo | Status |
|---|---|---|
| Volume = TSDF envelope / 1.28, per-kind densities, on two real scans (kiwi, sweet potato, 4 items) (main.tex line 214) | The current main path is a space-carving stack with a derived shell model and a hidden-volume term (`pipeline/foodscan/volume.py`), evaluated on simulated scans and N5k. The midterm volume method is no longer the default. | Superseded |
| Per-item real-scan volumes and masses | Match `results/real_meals/*/result.json` (verified by reading: kiwi 94.7 g and sweet potato 247.0 g in scan 212836; sweet potato 233.2 g and kiwi 81.2 g in scan 213105). Truth: kiwi 95 g, sweet potato 270 g (quoted, `results/error_budget/MASS_BUDGET.md` section 1). Derived per-item mass APE: 0.3%, 8.5%, 13.6%, 14.5% (verified, arithmetic from those files). | Matches files; method superseded |
| N5k 2D ensemble: mass 9.51%, kcal 12.82% on 507 dishes | Matches `results/n5k/phase3/metrics.json` (verified: `mae_pct` mass 9.5117, kcal 12.8245, n_dishes 507, 15 models). | Matches |
| RQ1 synthetic orbit +26 pp | Matches `results/rq1/envelope.md`; the same file shows no difference against solid-volume truth. | Matches, but partial |
| SAM 3D 3.9% / 5.2% MAPE | Matches `REPORT.md`; 4 items, tuned on themselves; later rejected. | Matches, not trustworthy |
| Density-fit numbers (35.1 / 43.4 / 30.4 / 24.3%) | No surviving source in the clone. | Unsupported here |
| Naming F1 (0.647 etc.) | No surviving source; the figure script hardcodes the values. | Unsupported here |
| Co-vote lift 0.63 mIoU on 40 scans | No surviving source. | Unsupported here |

Some sources are recoverable from history: `results/demo/*/nutrition.json` and `results/n5k/phase3/val_test_gap.md` are deleted from the tree but readable with `git show 28a5d322^:<path>` (verified for `val_test_gap.md`). Recovery tags named in `RESEARCH_HISTORY.md` do not exist in this clone (verified: `git tag` is empty).

The midterm itself is stale: `docs/midterm/thesis/main.tex` line 22 still reads "Advisor: TODO", line 23 dates it "October 2026", and it contains 3 `\todo{...}` markers (verified by grep).

## 3. The pipeline end to end

Run from `pipeline/`: `python -m foodscan.main SCAN --out DIR [--names a,b] [--masks DIR]`. Alternatives: `python -m foodscan.run_meal` and the FastAPI service in `server/`. Units are metres, then cm^3 (= mL), then grams; no unit mismatch was found by the auditors (inferred from code reading, not tested here).

| # | Stage | What it does | Where |
|---|---|---|---|
| 1 | Load scan, resolve poses | `Scan` class, `pipeline/foodscan/loader.py:105`. Uses ARKit poses, or a depth-odometry refinement when `arkit_runaway()` (`loader.py:92`) fires. | `loader.py` |
| 2 | Naming | Qwen3-VL-8B served by vLLM. | `pipeline/foodscan/naming*.py` |
| 3 | 2D segmentation | `segment_scan()` at `pipeline/foodscan/segment.py:512`; backend class `Sam3ImageBackend` at `segment.py:826`. | `segment.py` |
| 4 | Lift to 3D, link instances | 2D masks vote labels onto a fused cloud; `link_instances` at `segment.py:1169`; default co-vote linker in `labels.py`. | `segment.py`, `labels.py` |
| 5 | Support plane and volume | `fit_support_plane_info` (`volume.py:157`): seeded numpy RANSAC, 2 mm threshold, 2000 iterations, wall rejection against the gravity hint, lowest-band refit; gravity gate `_level_plane` (`volume.py:118`), default mode "hard" (`volume.py:103`) at 2 degrees. Then `carve_item_volume` (`volume.py:623`), shell model `carve_shell_model_ml` (`volume.py:764`), constant `CARVE_SHELL_MM = 0.7` (`volume.py:876`), `UNDERSIDE_K = 0.20` (`volume.py:838`), `item_volume_result` (`volume.py:896`). | `volume.py` |
| 6 | Mass | Envelope volume times bulk density: `estimate_mass` (`density_table.py:361`), `ENVELOPE_RATIO` (`:256`), `RULE_BY_KIND` (`:270`), `BULK_KIND_SCALE = {"solid": 0.87}` (`:292`); densities from `data/density/bulk_density.csv`. Name to table row matching at level L1b (`pipeline/foodscan/matching.py`, header line 4). | `density_table.py`, `matching.py` |
| 7 | Nutrition | FNDDS lookup (`pipeline/foodscan/nutrition.py`). The FNDDS data are not in this clone. | `nutrition.py` |
| 8 | Plated stack (optional) | A frozen learned volume correction `results/plated_volume/frozen/stack_sam_v2.pkl` (exists, verified), gated on at least 2 distinct named foods (`GATE_MIN_ITEMS = 2`, `main.py:82`; `gate_decision` near `main.py:123`; checkpoint hash check `main.py:136-143`). | `main.py` |

Notes:

- The default plane gate, shell model and hidden-volume term are described with their derivations in `results/BEST_RESULTS.md` sections 2-3 and `results/CARVE_PIPELINE.md`.
- `pipeline/seg3d` (a Point Transformer V3 plus Sonata learned refiner) is REJECTED (quoted, `RESEARCH_HISTORY.md:33`) but the directory remains, and `pipeline/foodscan/run_meal.py:371-386` still lazily imports it when `--seg3d-ckpt` is given.
- The auditors' line number for `Sam3ImageBackend` (832-853) is stale; the class starts at line 826 (verified).

## 4. Current metrics

### 4.1 Table

All errors are median APE unless stated. "Truth" is the dataset's mesh volume or weight. Everything in the first block is simulated: a ground-truth mesh is rendered into a synthetic scan, with ground-truth masks and oracle names, so it measures geometry only (quoted, `results/BEST_RESULTS.md` section 2, "How the benchmarks feed it").

Re-computation: `python3 -I` over `results/error_budget/final/items.csv`, configuration `F` (the shipped no-flag default), column `ape_pct`.

| Metric | Value | n | Source file | Status |
|---|---|---|---|---|
| Volume, NV-3D clean | 2.17% (computed 2.173) | 99 | `results/BEST_RESULTS.md` section 3.1; `results/error_budget/final/items.csv` (set `nvc`) | verified |
| Volume, NV-3D drifted poses | 4.21% (computed 4.209) | 99 | same (set `nvd`) | verified |
| Volume, MF3D all non-bowl | 3.92% (computed 3.924) | 290 | same (set `mf3d`) | verified |
| Volume, MF3D held-out categories | 3.37% | 63 | `results/error_budget/final/stats.md`; `results/error_budget/VERIFY_FINAL.md` | quoted (the held-out split key for clean scans is not in `items.csv`) |
| Volume, MF3D held-out drifted | 4.41% (computed 4.414) | 63 | `items.csv` (set `mf3dd`) | verified |
| Volume, MF3D held-out, 5 mm correlated depth noise | 4.90% in BEST_RESULTS; 5.04% computed | 63 | `results/BEST_RESULTS.md` section 3.1; `items.csv` (set `mf3dn5`) | verified, disagreement (4.2) |
| Share of single-item scans individually under 5% (cfg F) | 77.8% (NV-3D clean), 56.6% (NV-3D drifted), 55.9% (MF3D 290), 57.1% (MF3D held-out drifted), 49.2% (5 mm noise) | 99 / 99 / 290 / 63 / 63 | `items.csv` | verified |
| MF3D mass, pipeline, held-out | 21.5% median, 31.4% mean (computed) | 147 | `results/error_budget/MASS_BUDGET.md`; `results/error_budget/mass/rows_before.csv` | verified |
| MF3D mass, pipeline, all non-bowl | 21.1% median, 34.3% mean (computed) | 290 | same | verified |
| MF3D mass, density table only (oracle volume and name), held-out | 14.3% | 147 | `MASS_BUDGET.md` section 2 table | quoted |
| MF3D mass, volume only (oracle density), held-out | 4.9% | 147 | same | quoted |
| MF3D kcal, pipeline, before / after density-table edits | 31.9% / 29.7% | 284 | `MASS_BUDGET.md` line 67 | quoted |
| Within-category density floor (leave-one-out, perfect name and volume) | 9.8% median, 27.3% mean, held-out | 147 | `MASS_BUDGET.md` section 2(a) | quoted |
| N5k 2D regression ensemble (trained on N5k) | mass 9.51%, kcal 12.82% (mean absolute percentage error, `mae_pct`) | 507 dishes | `results/n5k/phase3/metrics.json` | verified |
| N5k end-to-end zero-shot, one overhead frame, arm B0 | kcal APE median 46.9% [41.5, 51.6], mean 75.2%; 14% of dishes within 10% | 506 | `results/n5k_e2e/RESULTS.md`; `results/n5k_e2e/test/score_test_B0_ON.json` | quoted (the CI was not re-computed) |
| N5k end-to-end B0 mass | median APE 35.0% | 506 | same | quoted |
| N5k end-to-end oracle true mass / oracle true kcal per gram | kcal median 20.8% / 35.0% | 506 | same | quoted |
| N5k mass, TUNE, ring plane vs interpolated floor (S1) | 31.9% to 21.0% | 100 | `results/n5k_e2e/SCATTER.md` verdict and line 55 | quoted; TEST was never scored |
| Plated scenes, SAM 3 masks, strict per-item median APE, arm C0 / C1 | 73.76 [61.32, 100] / 34.81 [30.78, 42.73] | 150 scenes, 481 items | `results/seg_upgrade/v6/verdict.json`; `results/seg_upgrade/v6/cmp_C1_vs_C0.json` | verified (verdict logic re-read: test A failed on extra items, 1.02 against bound 0.25, so C0 was kept) |
| Plated scenes, dish-total median APE, C0 / C1 | 15.66 / 12.77 | 150 scenes | `results/seg_upgrade/v6/verdict.txt` | quoted |
| Plated error ladder, run_meal, ground-truth masks / SAM 3 | 25.5% / 31.3% | 174 dev scenes | `results/BEST_RESULTS.md:139` | quoted |
| Ground-truth items covered by merged blobs | 33.2% | v5 benchmark | `results/BEST_RESULTS.md:403` | quoted |
| SAM 3 LoRA fine-tune vs stock (not adopted) | 36.1% vs 33.6% | see file | `results/sam3_lora/README.md` | quoted |
| Real scans (phone) | 2 scans, 4 items, one meal; volume median 2.1-3.5% | 4 items | `results/BEST_RESULTS.md` section 1 | quoted, "not a claimable result" |
| Real scans: food sits above fitted table plane | 4-11 mm; each mm costs about 3.1 mL (kiwi), 5.5-6.8 mL (sweet potato) | 4 items | `results/error_budget/REAL_AND_DEFAULTS.md` (section "Main cause") | quoted |

Plane-gate comparison (`results/BEST_RESULTS.md` lines 295-302, quoted): NV-3D drifted hard 4.231 / shrink 4.263 / soft 3.936; MF3D held-out drifted hard 4.507 / shrink 4.132 / soft 4.639. The shrink and soft modes change the median by up to 0.4 pp in either direction, so the sign of the effect depends on the data set.

The N5k 2D ensemble result is a trained regressor on N5k and is not comparable to the zero-shot pipeline number in the same table (the N5k e2e report says so itself, `results/n5k_e2e/RESULTS.md` Verdict).

### 4.2 Known disagreements between files

| Item | Value A | Value B | What explains it | Resolved? |
|---|---|---|---|---|
| NV-3D clean and MF3D held-out volume | 1.98% and 3.18% in `results/PROGRESS.md:7` (opt-in carve config) | 2.17% and 3.37% in `results/BEST_RESULTS.md` and `results/error_budget/VERIFY_FINAL.md` (default) | View policy: fusing every second frame vs all frames (`VERIFY_FINAL.md:149-152`, quoted). The NV-3D difference is +0.20 [-0.03, +0.39], inside the CI. | Explained, not unified; two headline numbers remain |
| MF3D held-out, 5 mm noise | 4.90% (`BEST_RESULTS.md`) | 5.04% (computed from `items.csv`) | Truth definition: mesh volume vs `vol_gt` (flagged in `VERIFY_FINAL.md`, quoted). | Not unified |
| Drifted sets in section 3.1 vs plane-gate table | NV-3D drifted 4.21%, MF3D held-out drifted 4.41% (and 4.209 / 4.414 computed from `items.csv`) | 4.231 and 4.507 labelled "hard (default)" in the plane-gate table | Not stated in the files I read (I found no explanation). Differences are 0.02 and 0.09 pp. | Open (new finding) |
| Mass error source: MF3D vs N5k | `MASS_BUDGET.md`: density table 57% and naming 39% of mass variance, volume 4% (verified) | `results/n5k_e2e/RESULTS.md`: correct names give no gain (46.9 to 51.0), "mass (volume + segmentation + density) is the largest component", naming "no measurable lever" | The settings differ: MF3D is simulated multi-view with ground-truth masks; N5k is one real overhead frame with 18.6 SAM 3 items per dish against about 3 true ingredients. The conclusions cannot both be a statement about the whole pipeline. | Open (inferred: they describe different regimes) |
| Medians vs variance shares in BEST_RESULTS section 6 | Held-out medians | All-290 variance shares | Mixed subsets in the same paragraph (quoted from the audit; not re-read by me) | Open |
| `results/error_budget/README.md` default volume | 4.07 (line 23, quoted) | 2.17 / 3.37 final default | The README is a stale snapshot. | Stale |
| Date stamp of `results/BEST_RESULTS.md` | "2026-11-12, branch resume-precrash" (line 5) | Contains results dated 2026-11-30 (line 139) | Header not updated. | Stale |
| Number of pytest collection errors | 28 in the audit | 29 when I re-ran collection (section 6) | The 29th is a missing `pandas` module. | Corrected here |

## 5. Error budget: what dominates

### 5.1 Mass on MF3D (`results/error_budget/MASS_BUDGET.md`)

The budget splits the log error exactly: ln(m_pipe / w) = table + name + volume, where table is the density-table error at oracle volume and name, name is the extra error from a wrong predicted name at oracle volume, and volume is the remainder. Additivity: maximum absolute residual 0.0 over all rows (verified from `results/error_budget/mass/rows_before.csv`). Shares of variance (Cov(component, total) / Var(total)), verified by re-computation:

| Subset | n | Density table | Wrong name | Volume |
|---|---|---|---|---|
| All non-bowl | 290 | 56.8% | 39.1% | 4.1% |
| Held-out categories | 147 | 48.5% | 48.3% | 3.2% |

These match the file's 57 / 39 / 4 (all) and the auditors' 48 / 48 / 3 (held-out). Caveats:

- The volume term is a remainder and absorbs interactions between the other two (inferred from the definition in `MASS_BUDGET.md`).
- Truth density is noisy: weight divided by sheet volume is physically implausible (below 0.15 or above 1.6 g/mL) for 8 of 290 objects (quoted, `MASS_BUDGET.md` section 1). On the 282 plausible objects the shares are 8% / 48% / 44% (volume, name, table; quoted).
- A within-category density floor of about 10% median means no name-to-density table can reach 5% mass error even with perfect names (quoted, `MASS_BUDGET.md` 2(a)).
- NV-3D cannot measure density error because its volume truth is mass divided by an assumed class density (quoted, `MASS_BUDGET.md` section 1). MF3D kcal truth uses the same FNDDS table as the prediction, so it is circular (quoted, `RESEARCH_HISTORY.md` and `results/BEST_RESULTS.md`).

### 5.2 Geometry

- Simulated single items: volume error is a small term (median 2-4%). Verified above.
- Real scans: the support surface dominates. Food rests 4-11 mm above the fitted table plane (plate floor or paper towel), and each millimetre adds a slab under the item (quoted, `REAL_AND_DEFAULTS.md`). Only 4 items.
- N5k single view: mass is overestimated by about 10% in total and the scatter is mostly the support surface under the food (quoted, `results/n5k_e2e/SCATTER.md`); replacing the ring plane by an interpolated floor cut TUNE mass median APE from 31.9% to 21.0% (quoted; TEST never scored).
- Plated multi-item scenes: 25.5% with ground-truth masks and 31.3% with SAM 3 on the dev ladder; over-merging puts 33.2% of ground-truth items inside merged blobs (quoted).

### 5.3 What this says about the thesis question

Inferred. On simulated data volume is not the limit, density and naming are. On real data, which is the question the thesis asks, the support surface and segmentation matter more than anything the simulation can show. The two views are consistent only if one reads them as describing different regimes; the document that should reconcile them is the final report.

## 6. What can and cannot be reproduced in this clone

### 6.1 What is present

- Tracked saved outputs: `results/error_budget/final/items.csv`, `results/error_budget/mass/rows_*.csv`, `results/n5k_e2e/test/score_test_B0_ON.json`, `results/seg_upgrade/v6/*.json`, `results/n5k/phase3/metrics.json`, `results/real_meals/*/result.json`.
- `data/` contains only `density/` (7 files, quoted from audit; verified that no other subdirectory exists).
- `results/v7/manifests/scans` has 120 scan directories, each holding only `frames.jsonl`, `gt.json` and `meta.json` (verified for the first directory). No RGB or depth: `find data results scripts -name '*.f32'` returns 0.
- The code under `pipeline/`, `server/`, `scripts/`, `capture-app/`.

### 6.2 Resolution of the auditor conflict about the cleanup commit

Commit `28a5d322` (Tue 1 Dec 2026, "Cleanup: remove closed research threads, add RESEARCH_HISTORY.md") deleted 9,182 file entries and about 1.37 million lines (verified, `git show --shortstat`). One auditor said it removed `results/error_budget`, `results/metafood3d` and `pipeline/eval`. Another found them present. Both are partly right; the commit removed **most of the contents** of these directories, not the directories themselves (verified with `git ls-tree` on `28a5d322^` and `28a5d322`):

| Path | Files before cleanup | Files after cleanup | Present now |
|---|---|---|---|
| `results/error_budget/` | 5,454 | 374 | Yes: `final/items.csv`, `final/stats.md`, `mass/rows_before.csv`, `mass/rows_after.csv`, `MASS_BUDGET.md`, `VERIFY_FINAL.md`, `REAL_AND_DEFAULTS.md`, `README.md`, `CARVE_FIXES.md`, `FINAL_DEFAULTS.md` and other markdown files |
| `results/metafood3d/` | 2,647 | 1,070 | Only `e2e/` (README, tables, `per_object.csv`, `runs/`, `diag/`); `e2e/gt` is absent |
| `pipeline/eval/` | 415 (counting all `pipeline/ev*` entries) | 117 | Yes, 85 entries: the eval scripts for N5k e2e, food matching, seg_upgrade, v7 scoring, `mass_budget.py`, `nv3d_report.py` and others. Many scripts that produced the budgets are gone (for example the 40-plus `errbudget_*` and `final_*` scripts listed as deleted in `git show --stat 28a5d322`). |

The "415 / 117" for `pipeline/eval` is a count of tracked files under `pipeline/` whose path begins with `pipeline/ev` (my command could not name the path directly), so it includes any other directory with that prefix. The count of 85 present entries is `ls`.

Consequence: `results/error_budget/MASS_BUDGET.md` says its tables regenerate from `pipeline/eval/mass_budget_report.py`. That file is **missing** from the tree (verified); it exists at `28a5d322^` (201 lines, verified with `git show`). `pipeline/eval/mass_budget.py` is present. Also `results/n5k/phase3/val_test_gap.md` and `results/demo/` are gone (verified), but readable from history.

### 6.3 What I could and could not run

| Task | Possible here? | Evidence |
|---|---|---|
| Re-score saved outputs (volume medians, mass variance shares, verdict logic, N5k scores) | Yes | Done in this document for items.csv and rows_before.csv |
| Run the pipeline on a scan | No | No raw RGB or depth; `open3d`, `torch`, `sklearn`, `pandas` are not installed in the system Python (verified) |
| Re-run any accuracy evaluation on MF3D, NV-3D or N5k | No | `results/metafood3d/e2e/gt`, `results/nv3d/e2e/raw`, `results/seg3d`, `data/fndds` are absent |
| Unit tests | Partly | System Python is 3.10.12 with numpy 1.21.5 (verified); requirements pin 1.26.4 (quoted from audit). Re-running `pytest --collect-only -q` in `pipeline/`: 320 tests collected, 29 collection errors (verified): 22 `open3d`, 3 `torch`, 2 `sklearn`, 1 `pandas`, 1 missing file `results/metafood3d/e2e/gt/Almond(bowl)__almond_1/gt.json`. The audit's full run (quoted, not repeated by me): 255 passed, 45 failed, 19 skipped, 33 errors. |
| Check recovery tags | No | `git tag` is empty (verified); `archive/pre-cleanup-2026-12-01` and `pre-jsoncut-backup 5bb0f906` are named in `RESEARCH_HISTORY.md` but not present. History itself is available through the commit `28a5d322^`. |

## 7. Weak spots, ranked

Ranking is by how much each could change a claim in the final report, then by cost to fix.

### 7.1 Evaluation

1. **No adequate real-world evidence.** 2 scans, 4 items, one meal, truth from handbook density on two foods (quoted, `results/BEST_RESULTS.md` section 1). All sub-5% claims are simulated. Weighed meals promised in the proposal are not delivered.
2. **Constants fitted on the data they are evaluated on** (quoted from audits and docs): `UNDERSIDE_K` 0.20 and `CARVE_SHELL_MM` 0.7 on MF3D dev; `BULK_KIND_SCALE` solid 0.87 on the MF3D A-orbit; phi = 1.19 mm on 62 MF3D dev objects plus 35 procedural shapes; density-table edits were made while looking at all 290 objects, including the held-out ones. The MF3D held-out set has been reused many times, and the v4, v6 and v7 sealed sets are spent. The reported held-out numbers are therefore optimistic by an unknown amount.
3. **Circular ground truth.** NV-3D volume truth = mass / assumed density; MF3D kcal truth uses the same FNDDS table as prediction.
4. **Medians hide tails.** Only 49-78% of single-item scans are individually under 5% (verified, section 4.1). Mean volume APE on MF3D held-out is 7.9% (quoted, `final/stats.md`) and mass p90 error is 73% (quoted, `MASS_BUDGET.md`).
5. **Failed rows silently dropped** in `pipeline/eval/nv3d_report.py:63` (quoted from audit; not re-read by me).
6. **Segmentation never scored directly.** No 2D IoU or Dice for SAM 3 masks.
7. **Two headline numbers per set** (section 4.2) and no single script that regenerates the headline table with confidence intervals from the saved CSVs.

### 7.2 Code

1. `simplify()` in `pipeline/foodscan/segment.py:86-94`: with the default `table=True`, a name not in `SIMPLE_NAMES` of more than two words is cut to its last two words, so "mac and cheese" becomes "and cheese" (read directly; the audit's line 92 is the right region). The `table=False` branch keeps the whole name, with a comment about exactly this case. This changes the SAM 3 prompt for multi-word foods. Listed as unfixed in `results/BEST_RESULTS.md` (quoted from audit). Whether any caller passes `table=False` was not checked by me.
2. `fit_support_plane_info` fails with "attempt to get argmax of an empty sequence" on fewer than 3 or collinear points (`pipeline/foodscan/volume.py:90`, `np.argmax(cnt)` read directly; the crash message is quoted from the audit).
3. `height_map_volume` (`volume.py:363`) returns a negative volume for points below the plane and relies on callers to filter (quoted from audit).
4. The hard 2-degree gravity gate is a cliff (`volume.py:103`, `:128`); the `shrink` and `soft` alternatives are opt-in and not clearly better (section 4.1).
5. `arkit_runaway` (`loader.py:92`) uses a hard-coded 0.6 m/s limit, and falsely fires on synthetic orbits: 4.596% vs 3.368% on MF3D held-out and 4.139% vs 2.173% on NV-3D clean (quoted, `results/main_path/README.md` lines 19-21). The workaround is `poses="arkit"`.
6. Rejected `pipeline/seg3d` code remains and is still imported lazily by `run_meal.py:371-386`.
7. Hard-coded `/home/kyle/Desktop/FoodSeg` paths (verified by grep): `pipeline/synth/realism.py:105`, `pipeline/synth/tstr.py:53`, `pipeline/synth/scan_colour.py:47`, `pipeline/synth/n5k_colours.py:21`, `pipeline/synth/colour_audit.py:26`, `pipeline/tests/test_synth_realism.py:14`; also found by my grep and not in the audit list: `pipeline/synth/food_textures.py:29`, `pipeline/tools/mass_step_synth.py:3`, `pipeline/tests/test_mass_step.py:3`, several files under `pipeline/seg3d/`. Midterm figure scripts under `docs/midterm/figures/scripts/` hard-code `/Users/natejly` paths and typed-in values.
8. `THIN_THICKNESS_MM["leaf"]` is dead code (`density_table.py:263`; the leaf rule is not reached, quoted from audit).
9. `pipeline/eval/mass_budget_report.py` is missing although `MASS_BUDGET.md` names it (section 6.2).

### 7.3 Documentation

1. The midterm is stale and still has "Advisor: TODO" and 3 `\todo` markers. No final report draft exists.
2. `results/BEST_RESULTS.md` header is dated 2026-11-12 and names a branch (`resume-precrash`) that is not the current one; it also cites a recovery tag that is absent.
3. `results/error_budget/README.md` is a stale snapshot.
4. Several midterm numbers have no source in the clone (section 2.3).
5. No advisor feedback is recorded anywhere in the repo (inferred from the audits; no such file found).
6. History was rewritten and the merge `c1a97dab` has a tree identical to its parent `28a5d322`, replacing the old `main` (48eb06a8, 17 Oct, 77 commits) wholesale (quoted from audit); commit dates are approximate (`RESEARCH_HISTORY.md`).

## 8. Highest-leverage improvements, ranked

Headline = per-item mass or kcal error on real scans. Effort is a rough guess by the audits, not a measurement.

| Rank | Improvement | Expected impact on headline metric | Effort | Verifiable in this clone? | Notes |
|---|---|---|---|---|---|
| 1 | Collect 8-10 weighed real meals with measured volume and run the current pipeline | Only way to make any real-world claim; turns "not claimable" into a measured number | High | No | Needs the iPad, a scale, a displacement rig, and the cluster for SAM 3 and Qwen3-VL. Proposal promised it; only two meals exist. |
| 2 | Write the final report around the evidence that exists (error budget, pre-registered negative results, N5k e2e), retiring the stale midterm numbers | Does not change accuracy; makes every claim defensible and honest | About one week | Partly | Due to the advisor 7 Dec. Must reconcile the MF3D and N5k conclusions (section 4.2). |
| 3 | Density table and naming (57% and 39% of MF3D mass variance) | Biggest lever on simulated mass error; floor of about 10% from within-category density spread | High | No | Needs MF3D and FNDDS data. Several pre-registered attempts were null (`RESEARCH_HISTORY.md`). Note the N5k e2e result says correct names do not help there, so the benefit may not transfer to real dishes (section 4.2). |
| 4 | Local support surface instead of a flat table plane under plated food | Plausible large gain on real scans: 4-11 mm lift, 3-7 mL per mm per item; N5k TUNE mass 31.9% to 21.0% | Medium | No (real gain) | TEST never scored (`results/n5k_e2e/SCATTER.md`). A `--support-local` option already exists, opt-in (`results/CARVE_PIPELINE.md:322`). |
| 5 | Pin one headline and one truth definition; add bootstrap CIs; one re-runnable script over the saved CSVs | Resolves 4.90 vs 5.04 and 1.98 vs 2.17; no change to accuracy | Low | Yes | Selected for Phase 2. |
| 6 | Make the test suite a trustworthy gate: reproducible environment, triage the failures and 29 collection errors | None directly; prevents silent regressions | Low | Yes | Selected for Phase 2. Counts are in section 6.3. |
| 7 | Fix known code bugs with tests: `simplify()` truncation, degenerate plane-fit crash, a synthetic known-volume plane-and-box test | Unknown; `simplify()` affects SAM 3 prompts for multi-word foods | Low | Unit tests yes; accuracy effect no | Selected for Phase 2. |
| 8 | Fix the `arkit_runaway` false positive on synthetic orbits | Removes a 1.2 pp and 2.0 pp artefact on default-pose runs (`results/main_path/README.md`) | Low to medium | Unit test yes; gate effect needs the cluster | |
| 9 | Out-of-fold refit of dev-tuned constants; failure-penalised single-item metric (`nv3d_report.py:63`) | Gives honest held-out numbers; likely slightly worse than today | Medium | No | Needs the full data. |
| 10 | Remove rejected `seg3d` code and hard-coded `/home/kyle` and `/Users` paths; restore the deleted source files behind midterm numbers | None on accuracy; fixes portability and provenance | Low | Mechanically yes | Source files are in `git show 28a5d322^:<path>`. |

Why items 5, 6 and 7 were chosen for Phase 2 even though they are not the highest-impact ones: the higher-ranked items (1, 3, 4) need raw scans, MF3D or FNDDS data and the cluster, none of which are in this clone, while items 5-7 can be implemented and checked here.

## 9. Planned vs done against the proposal timeline

Plan source: `docs/midterm/thesis/main.tex` lines 339-350 ("Plan for the rest of the semester", dates "pending advisor review"), plus the proposal PDF (deadlines quoted from the audit; I did not open the PDF).

| Planned item | Planned date | Status | Evidence |
|---|---|---|---|
| Capture app and reconstruction | Oct | Done | `capture-app/`, `pipeline/foodscan/loader.py`, two real scans in `results/real_meals/` |
| Naming and segmentation | Oct to Nov | Done (naming and SAM 3 lift), but segmentation not scored by IoU; naming F1 source lost | `RESEARCH_HISTORY.md`; section 2.3 |
| Calibration session and weighed meals (target 15, minimum extension to 31 Oct) | Late Oct | **Missed.** Still two meals, one session | `results/real_meals/` has 2 scans |
| Recalibrate density per kind from weighed meals | Late Oct to early Nov | Not done on real meals; density work done on MF3D and FNDDS only | `MASS_BUDGET.md` |
| Real-scan RQ1 baseline (single overhead vs orbit, bootstrap CI) | Early to mid Nov | Not done on real scans; synthetic RQ1 only | `results/rq1/envelope.md` |
| SAM 3D vs plane closing with held-out protocol | Early to mid Nov | Done on simulation and 4 real items; SAM 3D rejected | `RESEARCH_HISTORY.md`, `results/sam3d_real/improvements/REPORT.md` |
| Volume check on known-size objects | Nov | Done only on simulated scans (and 18 analytic shapes, 3.68% at 2 mm noise, quoted `BEST_RESULTS.md` section 3.1) | `results/BEST_RESULTS.md` |
| Stacked and loose items, ablations | Mid to late Nov | Done on simulated plated scenes: 25-39% per item, far from 5% | `results/BEST_RESULTS.md` sections 1 and 11 |
| End-to-end results | Late Nov | Done on synthetic and N5k (46.9% median kcal APE, zero-shot, one frame); not on real orbit scans | `results/n5k_e2e/RESULTS.md` |
| Weighed-scan dataset deliverable | Proposal | Not delivered | section 7 |
| Draft final report to advisor | 7 Dec 2026 | Pending; no draft | `docs/midterm/thesis/main.tex:349` |
| Poster | 8 Dec 2026 | Pending | same |
| Demo video | Dec | Pending | proposal (quoted from audit) |
| Thesis submission | 17 Dec 2026 | Pending | same |

### 9.1 Time left, as of 2026-12-01

Report to advisor: 6 days. Poster: 7 days. Submission: 16 days. A new real-meal collection (rank 1 in section 8) plus cluster runs is unlikely to fit before 7 December; whether it fits before 17 December depends on access to the cluster, which this clone cannot tell me (inferred).

### 9.2 Development history, for context (quoted from audit and `RESEARCH_HISTORY.md`)

398 commits since 1 Oct 2026; dates are approximate because history was rewritten. Bursts: 11-17 Oct (synthetic generator, SAM 3 lift, N5k 2D training, first real meals); 6-12 Nov (volume error budget, carve stack as default); 26-27 Nov (demo app and server, SAM 3 LoRA, rejected); 30 Nov (98 commits: pre-registered N5k end-to-end, v7, food matching); 1 Dec (N5k e2e results, cleanup commit `28a5d322`, `RESEARCH_HISTORY.md`, merge `c1a97dab`). `main`, `origin/main` and `origin/nov-checkpoint` all point at `c1a97dab` (quoted from audit; not re-checked).

## 10. Discrepancies found while writing

Differences between the fact sheet given to me and the repository, or between files:

1. **Cleanup commit and removed paths.** The claim that `28a5d322` removed `results/error_budget`, `results/metafood3d` and `pipeline/eval` is only correct about their contents (5,454 to 374, 2,647 to 1,070 files; `pipeline/eval` 85 entries remain). The directories exist (section 6.2).
2. **Pytest collection errors: 29, not 28.** One more than reported: a missing `pandas` module (verified by re-running `pytest --collect-only` in `pipeline/`). The 320 collected count matches.
3. **`results/error_budget/mass/rows_before.csv` held-out count.** Selecting `split != dev` and `bowl == 0` gives 147 rows (matches). No discrepancy, noted because the column holds `held`, not `heldout`.
4. **Fraction of scans under 5%.** The fact sheet says 51-79%. From `items.csv` cfg F I get 49.2% (MF3D 5 mm noise) to 77.8% (NV-3D clean). I did not find which configurations give 51 and 79; `stats.md` shows 78 for NV-3D clean and 63 for MF3D held-out clean (cfg F).
5. **Line references.** `Sam3ImageBackend` is at `segment.py:826`, not 832-853. `simplify()`'s last-two-words rule is at `segment.py:94` inside lines 86-94 (the fact sheet said line 92). `main.py:136-143` is the checkpoint hash check; the gate rule itself is `GATE_MIN_ITEMS` at `main.py:82` and `gate_decision` near line 123.
6. **`simplify()` behaviour.** The default argument is `table=True`; the "last two words" rule applies only on that path when the name is not in `SIMPLE_NAMES`. The fact sheet states the bug unconditionally. I did not check which callers use which value.
7. **Plane-gate table vs section 3.1.** Drifted rows differ (4.231 vs 4.209 and 4.507 vs 4.414) without a stated reason (section 4.2); not in the fact sheet.
8. **Extra hard-coded paths** beyond the fact sheet list, section 7.2.
9. **Not re-verified by me** (taken from the fact sheet): the 45 failed / 33 error full-test run; `nv3d_report.py:63`; the `fit_support_plane_info` crash message; `height_map_volume` negative volume; the commit-history counts; branch pointers; the proposal PDF deadlines (the midterm confirms 7, 8 and 17 December); the MF3D held-out 3.37% (`items.csv` has no split key for clean held-out scans, so I used `stats.md`).
10. **Interpretation gap.** Fact-sheet ranking item 3 treats density and naming as the biggest lever, while `results/n5k_e2e/RESULTS.md` concludes names are not a lever and mass from one view is. I kept the given ranking but noted this in section 8.
