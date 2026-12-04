# Clean-up plan (track MAIN/cleanup)

Status 2026-12-04. READ-ONLY: nothing was moved, renamed, deleted or edited. Inventory `results/cleanup/inventory.tsv` (9,686 tracked rows + 314 untracked, pinned to commit `5d076579`; `python3 pipeline/tools/cleanup_inventory.py --commit 5d076579 --out /tmp/inv.tsv`, stdlib only). Evidence: AST import graph, citations by path / module / basename in 1,700 documents, scripts, tests and COORDINATION.md, SEAL.json. `referenced_by`: D documents, R reports, T tests, I imports, J jobs, C COORDINATION (`d`: via a cited directory only).
**CORE** frozen path + import closure, app, real-session kit, shipped pipeline, data. **EVIDENCE** stays in place (cited tables; code behind cited numbers or imported by another track). **ARCHIVE** closed null-track code / dumps that no other track imports. **REMOVE** nothing names it. **UNSURE** the reason column says what would decide.

## 0. Facts that shape the plan
1. **The seal freezes all code.** SEAL.json hashes 810 files: the whole `pipeline/` tree at c07844f3 (783 of 797 tracked files), the 10 `frz_*` jobs, `data/`, two docs, two results files. `frozen_seal verify` also flags any ADDED file under `pipeline/` (this track's script is one) as `UNSEALED FILE`: verify on the `code_c07844f3` deployment, never on HEAD. So Phase 1 can only touch `results/`, `docs/`, `scripts/`, `iamges/`.
2. **Hold.** COORDINATION 12-04 09:50: nothing is moved or deleted before the sealed run and its side analyses end. Phase 1 meets the planner's rule (`scripts/famm_seal_check.py` exits 0 on its 359 paths) but needs the hold lifted (decision 1).
3. **A cleanup already happened.** 28a5d322 (12-01) removed 9,178 files; its announced tag `archive/pre-cleanup-2026-12-01` does not exist (`git tag` is empty; STATE_OF_WORK 2.3 agrees); recovery: `git show 28a5d322^:<path>`. 215 removed code paths are still cited by 92 old documents.

## 1. Summary numbers (files / MB; 288.9 MB tracked; `.git` keeps every blob: deletions shrink the tree, not the clone)
| class | files [sealed] | MB | top dir | files | MB | CORE | EVID. | ARCH. | REMOVE | UNSURE |
|---|---|---|---|---|---|---|---|---|---|---|
| CORE | 480 [332] | 13.5 | results | 8,385 | 187.9 | 69 | 5,414 | 2,522 | 349 | 31 |
| EVIDENCE | 5,888 [260] | 141.7 | docs | 148 | 89.2 | 12 | 52 | 73 | 2 | 9 |
| ARCHIVE | 2,907 [210] | 67.6 | pipeline | 797 | 8.1 | 316 | 266 | 212 | 2 | 1 |
| REMOVE | 361 [2] | 6.2 | scripts | 288 | 0.7 | 19 | 155 | 100 | 6 | 8 |
| UNSURE | 50 [1] | 59.9 | other | 68 | 3.0 | 64 | 1 | 0 | 2 | 1 |

Largest files (MB): docs/midterm MIDTERM_REPORT.pdf 30.8 and SAM3D_IMPROVEMENTS.pdf 15.5, results/n5k_e2e/test/geom_test.json 10.2, plated_volume/frozen/stack_sam.pkl 6.4 (v1, needed by v7 reruns), stack_sam_v2.pkl 5.1 (CORE). Largest dir: docs/midterm 82.1. UNSURE is mostly 9 docs files (56.2 MB: 6 midterm binaries, 3 unreferenced figures).

## 2. Phase 1: safe now (359 files, 6.2 MB; no sealed, CORE or EVIDENCE file)
Tag first (decision 2); one commit per row.
| commit | what, and why nothing needs it | files | MB | exact lines |
|---|---|---|---|---|
| P1.1 | Slurm logs: 337 seg_upgrade eval `.out`, 12 metafood3d real-scan `auto/plane.log`. Neither file nor directory is named by any doc, test, script or import. | 349 | 4.6 | `git rm -q 'results/seg_upgrade/head_d98b8a25/logs/*.out'`; `git rm -q $(git ls-files results/metafood3d/e2e/runs/integrated_v1/real results/metafood3d/e2e/runs/integrated_v1/real_replay results/metafood3d/e2e/runs/lift_v1/real \| grep -E '(auto\|plane)\.log$')` (exactly the REMOVE rows) |
| P1.2 | `iamges/`: tracked although gitignored; a script calling a module removed 12-01, a 1.4 MB image; uncited. | 2 | 1.4 | `git rm -q -r iamges` |
| P1.3 | Byte-identical strays in docs/midterm/figures (originals tracked beside / at the root). | 2 | 0.2 | `git rm -q docs/midterm/figures/RESULTS.md 'docs/midterm/figures/Senior_Thesis_FALL2026__Ly__Nate (1).pdf'` |
| P1.4 | Six rsync / deploy / collect helpers of closed tracks (`git archive` deploys replaced them); unreferenced. | 6 | 0.01 | `git rm -q scripts/bouchet/{corrfit_sync,gsr_deploy,name3d_sync,nv3d_sync,splat_collect,splat_deploy}.sh` |
| P1.5 | `.gitignore` only: add `__tracked_surface.stl`, `results/**/logs/`, `slurm-*.out`; drop `iamges/`. | | | edit |

Working tree: `rm __tracked_surface.stl pipeline/__tracked_surface.stl` (stray STLs, 1.6 MB, writer unknown). The other 309 untracked files are other agents' live outputs: leave. Kept: `results/amodal_scene/looks.log` (held-out look ledger), 18 `error_budget/real/logs/*.out` (directory cited), byte-identical pairs (UNSURE).
**Checks after each commit:** (a) `git diff --stat --diff-filter=D HEAD~1 HEAD` shows deletions only; (b) `scripts/famm_seal_check.py <paths>` exit 0; (c) rerun the inventory: `unresolved_imports == {}`, REMOVE = 2; (d) both suites of section 5: failing set equals baseline. **Dry run**: the 359 deletions in a shared clone of 6554ef5b (9,325 files left): 0 unresolved imports; all 1,205 test outcomes identical to the baseline.

## 3. Phase 2: after the sealed analyses (ARCHIVE moves; sealed files only here)
**Rule for sealed files.** (1) No SEAL.json path changes path or bytes until the planner records that the sealed run, `frozen_seal verify` and every registered side analysis (famm sealed set) are finished. (2) First tag `seal/c07844f3`; its `git archive` reproduces the hashed tree and later verifies run against it; SEAL.json is never edited. (3) `famm_seal_check.py` refuses commits touching sealed paths: retire or re-point it in the same decision. (4) Sealed moves are pure `git mv` commits (100 % renames); import rewrites follow separately.
**Layout and fixes.** `archive/<track>/<module>.py` (flat package), tests in `archive/<track>/tests/`, jobs in `archive/<track>/scripts/`; run from the repo root with `PYTHONPATH=pipeline:.`; never under `pipeline/` (hashed, deployed whole). `from eval import <moved>` -> `from archive.<track> import <moved>`; staying modules keep importing. Doc lines `python -m eval.<m>` -> `PYTHONPATH=pipeline:. python -m archive.<track>.<m>`; job scripts likewise.
**Tier A: movable (no CORE file in the track; no other track imports or names it).**
| track (verdict) | code | tests | jobs | MB | import stmts | doc rerun sites (docs) |
|---|---|---|---|---|---|---|
| splatfuse (null) | 26 | 1 | 6 | 0.21 | 24 | 6 (4) |
| corrfit (withdrawn) | 20 | 2 | 4 | 0.18 | 7 | 7 (2) |
| madima (diagnosis) | 18 | 1 | 1 | 0.19 | 56 | 13 (1) |
| bayes (null) | 16 | 1 | 1 | 0.19 | 25 | 31 (13) |
| kcalpath (null) | 9 | 4 | 1 | 0.18 | 25 | 16 (1) |
| n5k (null) | 8 | 0 | 1 | 0.10 | 15 | 25 (10) |
| realmask, mvsgeo, modelzoo | 7, 6, 4 | 0 | 5, 13, 2 | 0.16 | 0 | 12 (3) |
| **total** | **114** | **9** | **34** | **1.2** | **152** | **110 (34)** |

No mixed `from eval import a, b` line needs a hand split; all 123 code and test files are sealed (the 34 job scripts are not). Per track: `git mv` the TSV rows (class ARCHIVE, track T), sed, doc lines, import check per module, `pytest archive/<track>/tests`, full suite, deploy check. 1.2 MB / 114 files is tidiness, not size.
**Tier B: leave** (86 code and test files in 15 tracks, listed in the TSV): pinned. `frozen_*` and `confirmcap` import name3d_*, cropname_*, heat_*, surfbias_*, volseg_*; `posefix_harness` loads every `posefix_arm_*` by pkgutil; segbench and heat jobs start segmethods_*; fingerprinted `foodscan` imports seg3d and amodal (both REJECTED) and eval.lift_sweep. Sealed REMOVE: `seg3d/ablate_v2.py`, `report_v2.py` (superseded by v3). 66 more ARCHIVE jobs stay with Tier B. **results/ stays**: 163 markdown files cite its paths; its 2,522 ARCHIVE rows are raw dumps.

## 4. Phase 3: documentation (start now; sealed docs after the freeze)
`docs/INDEX.md`: a row per document (doc, track, verdict, status, one line) from the `verdict=` text of the TSV reason column; of 61 `docs/*.md`: adopted 20, null 13, superseded 11, reference 7, protocol 6, diagnosis 3, withdrawn 1; plus 6 `results/*.md`, RESEARCH_HISTORY. Banners (first line, no deletion):
| document(s) | banner points to |
|---|---|
| docs/midterm/*.md (7), midterm main.tex, progress_report_2026-10-17 / -20 | superseded: STATE_OF_WORK 2.3, RESEARCH_HISTORY (TSDF / 1.28 volume; SAM 3D 3.9 / 5.2 % on 4 tuned items; unsupported density and naming numbers) |
| STATE_OF_WORK, results/BEST_RESULTS, results/PROGRESS, RESEARCH_HISTORY | snapshots of 11-30 / 12-01; RESEARCH_HISTORY: tag missing (`git show 28a5d322^:<path>`) |
| POSE_DEPTH_REFINE (sec 1-3), DISH_SURFACE, LIDAR_SIM_V3 (4-5), CORRECTION_REFIT | 'frame ~2 deg off up' is a simulator artefact (POSE_DEPTH_REFINE 6.4, SURFACE_BIAS); v3 preset mis-calibrated (v3b); recipe-refit headline withdrawn (audit); top notes exist in the last two |
| 8 old notes (TSV reason `[banner proposed]`: n5k_preregistration, density, reconstruction, ...) | historical: code removed 12-01 or replaced |
| CONFIRM_PREREG (status still "DRAFT ... NOT YET SEALED"), FROZEN_CONFIG sec 7, CONFIRM_CAPTURE 6.x | sealed: INDEX carries the status; edit after the freeze |

Also refresh README.md (describes only fuse + compare with frames). Verify: banner commits add lines only, `famm_seal_check.py` exit 0.

## 5. Verification baseline and risks
**Baseline NOW** (commit 6554ef5b; `cd pipeline && python -m pytest tests -q -p no:cacheprovider -rfEs --continue-on-collection-errors --junitxml=OUT.xml`; compare sorted `classname::name` of failed / errored / skipped): **env B** (`/home/nate/venvs/foodseg-cls`: numpy 1.26.4, open3d 0.20, sklearn, cv2, pandas, no torch; clone with git history, `data/` copied): 1,205 tests, **1,160 pass, 6 fail, 35 skip, 4 collection errors**. Failing: `test_corrfit_fit::test_frozen_old_scores_only_and_gates`, `test_corrfit_run::test_cols_match_frozen_stack` (numpy PCG64 pickle), `test_density_table::test_density_v2_lookups`, `test_mf3d_noise_profile::test_default_output_bit_identical`, `test_pose_refine::test_refined_frame_stays_anchored` and `_noise_adapt`. Errors (no torch): `test_sam3_lora_convert`, `test_seg3d_item_filter`, `test_seg3d_koc`, `test_splat_core`. **No failure is an open3d one: the note of two open3d failures matches neither environment.** **env A** (system `python3`, numpy 2.2.6, no open3d / sklearn / torch): 1,078 pass, 66 fail, 22 error, 40 skip (47 open3d, 24 sklearn, 10 numpy 2, 3 torch, 4 other). Reference = env B; compare failing sets, not counts.
`unresolved_imports` is `{}`: no test or module imports removed code. Skips for gone or gitignored data: test_name_fusion (results/metafood3d/e2e/gt cut from history), hard_v10 / hard_v12 scene tests, cluster-only gsr tests.
**Risks.** R1 Deploys run `git archive "$C" pipeline scripts` (frz_deploy.sh adds 4 files of results/ and docs/): what leaves `pipeline/` or `scripts/` vanishes on the cluster; 122 of 274 scripts/bouchet files name sibling paths and 256 hard-code `/nfs/roberts/...`: a script move means editing its callers; `server/runner.py` calls `demo_app/scripts/bouchet/main.sbatch` (CORE). R2 The fingerprint (sha256 of `pipeline/foodscan/*.py` less FINGERPRINT_SKIP) guards `stack_sam_v2.pkl`: no edits, moves or adds there. R3 CLS (31 added python files) and FARFIX (13; edits foodscan/run_meal.py, rm_features.py) import eval.__init__, honest_metric, volseg_*, surfbias_*, corrfit_fit, segbench_score, heat_field, rm_match, foodscan.*: moving them breaks their next merge. R4 Three sealed data files (fndds csv, sources.md, nutrition_local.csv) are untracked: deploys and the seal are not reproducible from git alone.

## 6. Decisions for the planner
1. **Timing.** Lift the 09:50 hold for Phase 1 only? Yes, after the tags (seal untouched, checked; nothing imports the files, dry run). Phase 2 after the sealed analyses and the 12-07 report.
2. **Tags (metadata only).** `archive/pre-cleanup-2026-12-01` at a4c78edd1f28, `archive/pre-cleanup-2026-12-04` at the Phase 1 base, `seal/c07844f3`. Yes, now.
3. **Phase 2 scope.** Tier A (9 tracks, 114 files) or none? None until the thesis is submitted (1.2 MB gain vs 152 import edits, 110 doc lines, deploy and merge risk). Do Phase 3 now.
4. **Midterm binaries and proposal PDF** (53.5 MB; `*.pdf` is gitignored yet 7 are tracked; the repo is public): keep until submission, then a release asset; clear the root proposal PDF with MAIN/push first.
5. **Untracked sealed data** (fndds csv 0.4 MB, USDA; nutrition_local.csv): `git add -f` so deploys reproduce the seal? Yes, after MAIN/push checks licences.
6. **seg3d / amodal pinned by foodscan:** leave; renew the fingerprint only with a retrain.
7. **results/:** leave; no tarballs, no history rewrite.
8. **Sealed documents' status lines** (CONFIRM_PREREG "DRAFT"): fix after the freeze; INDEX carries the truth now.

## 7. Phase 1 applied (2026-12-04)
Phase 1 applied: 0a71fe19 (P1.1, 349 Slurm logs), 09b49d82 (P1.2, iamges/, 2 files), b44fedbf (P1.3, 2 strays), 5ff2e4b5 (P1.4, 6 helpers), c8723932 (P1.5, .gitignore); 359 files, 6.21 MB; local tags `archive/pre-cleanup-2026-12-04` (6c9f9fa7), `seal/c07844f3`, `archive/pre-cleanup-2026-12-01` (a4c78edd), none pushed. Every path was checked against SEAL.json (`scripts/famm_seal_check.py`: none sealed) and had no change since 5d076579. Skipped: the two sealed REMOVE rows `pipeline/seg3d/ablate_v2.py` and `report_v2.py` (Phase 2 only); the two untracked stray STLs (`__tracked_surface.stl`, `pipeline/__tracked_surface.stl`, mtime 2026-12-03 00:33, not before 2026-12-03 as the rule for untracked deletions requires; now gitignored, still on disk). Checks: pytest in /home/nate/venvs/foodseg-cls on clones of 6c9f9fa7 and c8723932: 1,215 tests each, all 1,215 outcomes identical (1,170 pass, 6 fail, 35 skip, 4 collection errors; the failing ids are those of section 5); inventory rerun at c8723932: `unresolved_imports == {}`, 9,330 tracked rows; REMOVE is now 0 instead of 2 because this document now names the two sealed seg3d files (class ARCHIVE). Phase 2 deferred by the planner until after submission.
