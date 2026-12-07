# Restore of the 30 edited test files of the first seal (2026-12-07)

Record of one repair, written on 2026-12-07 after the last full test run. Commit ids are local ids (the public ids are in the commit maps of this folder, see README.md). Each statement is followed by the command that checks it. A statement marked "reported" was taken from a work log or from the coordination log and was not re-run for this record (no cluster call was made). P30 below means the 30 paths of the table in section 2.

## 1. The problem

The first seal (CONFIRM-1) is `results/confirm/sealed/SEAL.json`; its `commit` field is c07844f3e667ebdb88c6596232248091287bf4a9 (2026-12-04 05:03 -0600). It lists 810 files, 184 of them test files under `pipeline/tests` and `pipeline/synth_learn/tests`; the 30 paths of section 2 are among them. Rule R1 (stated in the docstring of `pipeline/conftest.py`): a sealed file is never edited, and the second sealed test refuses to start unless all 810 hashes agree. On 2026-12-06 two commits edited 30 of the sealed test files, so `python -m eval.frozen_config verify results/confirm/sealed/SEAL.json` printed "30 mismatches" on every commit from 4edb36ba until the restore.

Check: SEAL.json read with Python (810 entries under `files`, 184 of them in the two test directories, all 30 paths present, `commit` as above); `git log --format='%h %ci' c07844f3..048ba7d3^ -- <P30>` lists exactly 4edb36ba and 9800e3df.

## 2. The 30 paths and the two commits that edited them

* 4edb36ba (2026-12-06 23:36:09 -0600, "test hygiene") edited 29 files of `pipeline/tests`.
* 9800e3df (2026-12-06 22:22:26 -0600) edited `pipeline/synth_learn/tests/test_rm.py` (and `server/tests/test_server.py`, which is not a sealed path and was left as it is).

Check: `git diff-tree --no-commit-id --name-only -r <commit>` against the list: 4edb36ba 29 of its 29 files are in P30; 9800e3df 1 of its 2.

What they changed: both commits added skip conditions, so that a machine without open3d, torch, scikit-learn or a working cv2 skips a file with a reason instead of stopping at collection. Over the 30 files (`git diff -U0 c07844f3 9bc727fd -- <P30>`, 9bc727fd being the parent of the restore): 30 files changed, 76 insertions (58 non-blank, 18 blank), 7 deletions. 29 of the inserted lines are `pytest.importorskip(...)` lines; the other non-blank ones are the `import pytest` / `import sys` lines they need, two extra lines in test_pose_drift.py (skip when `sys.modules["open3d"]` has no `__file__`) and the helper `_real_open3d()` with the changed skipif marker in test_posefix_arm_level.py. The 7 deleted lines, by file: `import open3d as o3d` in test_determinism.py, test_lift_touching.py and test_volume_fixes.py; `import cv2` in test_pose_correct.py; `import torch` in test_sam3_lora_convert.py and test_seg3d_koc.py; the old `needs_o3d` marker of test_posefix_arm_level.py.

| path | requirement of the removed lines | edited by |
|---|---|---|
| pipeline/synth_learn/tests/test_rm.py | scikit-learn | 9800e3df |
| pipeline/tests/test_carve_shell.py | open3d | 4edb36ba |
| pipeline/tests/test_container_synthetic.py | open3d | 4edb36ba |
| pipeline/tests/test_determinism.py | open3d | 4edb36ba |
| pipeline/tests/test_dish_subtract.py | open3d | 4edb36ba |
| pipeline/tests/test_dishfit_arms.py | open3d | 4edb36ba |
| pipeline/tests/test_hull_excess.py | open3d | 4edb36ba |
| pipeline/tests/test_labels_synthetic.py | open3d | 4edb36ba |
| pipeline/tests/test_level_plane.py | open3d | 4edb36ba |
| pipeline/tests/test_lidar_profiles.py | open3d | 4edb36ba |
| pipeline/tests/test_lift_touching.py | open3d | 4edb36ba |
| pipeline/tests/test_mask_evidence.py | open3d | 4edb36ba |
| pipeline/tests/test_mass_step.py | open3d | 4edb36ba |
| pipeline/tests/test_partition.py | open3d | 4edb36ba |
| pipeline/tests/test_plated_stack.py | open3d | 4edb36ba |
| pipeline/tests/test_pose_correct.py | cv2 (installed but not importable counts) | 4edb36ba |
| pipeline/tests/test_pose_drift.py | open3d, and the fake module does not count | 4edb36ba |
| pipeline/tests/test_pose_refine.py | open3d | 4edb36ba |
| pipeline/tests/test_posefix_arm_level.py | open3d (tolerates the fake; its tests skip one by one) | 4edb36ba |
| pipeline/tests/test_robust_fallback.py | open3d | 4edb36ba |
| pipeline/tests/test_sam3_lora_convert.py | torch | 4edb36ba |
| pipeline/tests/test_seg3d_anchored.py | scikit-learn | 4edb36ba |
| pipeline/tests/test_seg3d_cluster_metrics.py | scikit-learn | 4edb36ba |
| pipeline/tests/test_seg3d_item_filter.py | torch | 4edb36ba |
| pipeline/tests/test_seg3d_koc.py | torch | 4edb36ba |
| pipeline/tests/test_underside.py | open3d | 4edb36ba |
| pipeline/tests/test_view_policy_dish.py | open3d | 4edb36ba |
| pipeline/tests/test_volume_carve.py | open3d | 4edb36ba |
| pipeline/tests/test_volume_fixes.py | open3d | 4edb36ba |
| pipeline/tests/test_volume_synthetic.py | open3d | 4edb36ba |

Check: the requirement column is the `TABLE` of `pipeline/conftest.py` (sed of its lines 52 to 87).

## 3. The restore and the fix

* 048ba7d3ecb575953f1be6c72ecfa8cb8a9a0a73 (2026-12-07 02:06:38 -0600): the 30 files back to their bytes at c07844f3, plus four other paths: `pipeline/conftest.py` (new, section 4), `pipeline/tests/test_seal1_files_intact.py` (new guard, 4 tests: every file of the first seal has its sealed sha256; the seal record is the committed one; the sealed commit still holds the sealed bytes of each of the two documents docs/CONFIRM_PREREG.md and docs/FROZEN_CONFIG.md), `pipeline/tests/test_seal1_skip_table.py` (new tests of the table) and `scripts/famm_seal_check.py` (gains a `--staged` option: it also checks the paths staged for the next commit).
* 0b0a5cd421a17780e708f041dd1ce67fde3b956a (2026-12-07 03:19:11 -0600): changes `pipeline/conftest.py` and `pipeline/tests/test_seal1_skip_table.py` only; adds the import hook, after the first full run of the restored state showed one test changing its outcome (section 6).
* This record is committed separately, because a file cannot name its own commit.

Check: `git diff-tree --no-commit-id --name-only -r 048ba7d3` (34 paths: P30 and the four above) and the same for 0b0a5cd4 (the two paths above); `git diff --quiet c07844f3 <commit> -- <P30>` exits 0 for 048ba7d3, for 0b0a5cd4 and for the branch tip e9beaf44 (2026-12-07 04:08:57 -0600); `grep -n -- "--staged" scripts/famm_seal_check.py`.

## 4. The mechanism that replaces the edits: `pipeline/conftest.py`

The file is not sealed; pytest loads it for everything under `pipeline/`. `TABLE` maps each of the 30 paths to one requirement (library, kind, reason text), the same as the removed lines expressed. Kinds: INSTALLED (skip when the library is neither in `sys.modules` nor found by `importlib.util.find_spec`; open3d, torch, scikit-learn), IMPORT (skip when `pytest.importorskip(module)` would skip; cv2), REAL (INSTALLED, and also skip when `sys.modules` holds an open3d without `__file__`, the fake of `eval/lidarsim_labelfree.py`; test_pose_drift.py), TOLERATE (never skip; while the file is imported, `find_spec("open3d")` answers None instead of raising when the fake is present; test_posefix_arm_level.py).

* Collection hook: `pytest_make_collect_report` (a hook wrapper). When a table file is collected and its requirement is not met, the collection report becomes SKIPPED with a reason that names the file (visible with `-rs`, counted in the summary, never an error). When the requirement is met, nothing happens and the file is collected as without the conftest. A file that is not in the table is never touched. `pytest_report_header` and `pytest_terminal_summary` list the files skipped through the table.
* Import hook: `_TableImportFinder`, a `sys.meta_path` finder installed in `pytest_configure` and removed in `pytest_unconfigure`. Some tests import a table module by name while they run (`test_plated_stack.py` lines 225, 234, 255: `from synth_learn.tests.test_rm import ...`; `test_view_policy_dish.py` line 185: `import test_mask_evidence as TM`; `test_carve_fixes.py` line 57: `import test_volume_carve as T`). The removed `importorskip` line used to raise Skipped inside such a test; the finder raises the same Skipped when the requirement is not met, and otherwise lets the normal finders import the module. Only the 30 file names are looked at.

Check: `grep -n -E "^(def|class) " pipeline/conftest.py` (the names above), the docstring of the file (first 38 lines), and the `grep` for the three importers in `pipeline/tests`.

## 5. Proof that the sealed bytes are back

Command, for each commit C: `git archive C` extracted into an empty directory; docs/CONFIRM_PREREG.md and docs/FROZEN_CONFIG.md replaced by `git show c07844f3:<path>` (the two documents the CONFIRM-1 seal hashes; the deploy script does the same, and docs/CONFIRM_PREREG.md received its appendix A after the seal by design); then, inside that directory, `PYTHONPATH=pipeline python3 -m eval.frozen_config verify results/confirm/sealed/SEAL.json`. Run on 2026-12-07 04:03 CST:

| commit | what it is | exit | last output line | HASH MISMATCH lines |
|---|---|---|---|---|
| 7255f2ce | base of the test runs of section 6 | 1 | 30 mismatches | 30 |
| 9bc727fd | parent of the restore | 1 | 30 mismatches | 30 |
| 048ba7d3 | the restore | 0 | seal verified (810 files) | 0 |
| 0b0a5cd4 | the fix | 0 | seal verified (810 files) | 0 |

On the cluster (reported): the entry "2026-12-07 02:40 CST MAIN/replay-rehearsal" of the coordination log says that on the deployed tree of commit 84b8cdbc the same command prints "seal verified (810 files)", and that the development manifests of the repeat roots had said "30 mismatches" before the restore. Checked here: `grep -n "seal verified (810 files)"` finds that sentence; `git merge-base --is-ancestor 048ba7d3 84b8cdbc` is true (84b8cdbc does not contain the fix 0b0a5cd4, which changes no sealed path); `git diff --name-only c07844f3 84b8cdbc -- <P30>` is empty.

## 6. Test runs, before and after

Command of every run (one process; `PYTHONPATH=pipeline:.`; Python 3.10.12, pytest 6.2.5; the run script of the work, reported): `python3 -m pytest pipeline/tests pipeline/synth_learn/tests -q -rfEs -p no:cacheprovider --timeout=900 --continue-on-collection-errors --junitxml=<file> -o junit_family=xunit2`. Trees: "before" is a clean clone at 7255f2ce, the state with the hygiene edits and no conftest; "after" is a clone at 7255f2ce with the 34 paths of 048ba7d3 (first run) or at the bytes of 0b0a5cd4 (final run), so the only difference between the two is the restore. 7255f2ce is an ancestor of 9bc727fd (16 commits of other work lie between them).

Check of the final tree: the clone has HEAD 7a367926 on parent 7255f2ce (the done file of the run names this tree), is clean, differs from 7255f2ce in exactly the 34 paths of 048ba7d3, and `git hash-object` of each of the 34 equals the blob of the same path in 0b0a5cd4 (0 differences). Check of the first run's tree: its done file names the clone commit 878057f5 on 7255f2ce, and the committed blobs of the 34 paths in that commit equal those of 048ba7d3 (0 differences); the working tree of that clone was overwritten with the fix after the run (uncommitted), so the files on disk are no longer those of the first run.

| run | failed | passed | skipped | errors | test cases in the junit file | time |
|---|---|---|---|---|---|---|
| before (7255f2ce) | 72 | 6056 | 59 | 5 | 6192 | 2566.98 s |
| after, first run (before the fix) | 73 | 6065 | 58 | 5 | 6201 | 2528.29 s |
| after, final run (bytes of 0b0a5cd4) | 72 | 6066 | 59 | 5 | 6202 | 2500.46 s |

Final run against before (`compare_full.py` on the two junit files, `diff` of the sorted FAILED/ERROR lines, `compare_collect.py` on the SKIPPED lines of the two text outputs):

* only in the final run: 10 test cases, 4 in test_seal1_files_intact.py and 6 in test_seal1_skip_table.py, all passing; only in before: 0; outcomes that differ: 0.
* the FAILED/ERROR lines are 77 in each run (72 failed + 5 errors) and the two sorted lists are identical (`diff` prints nothing). They are the failures of the hygiene state on this machine (missing libraries or data).
* the SKIPPED lines of the text outputs name 42 skipped files in both runs, the same files, 0 reason mismatches.
* one test is skipped in both runs with a different message text: `test_plated_stack.py::test_apply_learned_replaces_volume_scales_mass_and_gates_single_items`; before the text is "could not import 'sklearn': No module named 'sklearn'"; in the final run it is the same sentence preceded by "pipeline/synth_learn/tests/test_rm.py (sealed file, skip table in pipeline/conftest.py): " and followed by the table's reason "synth_learn.rm_model imports scikit-learn; without it the module cannot be collected" (read from the two junit files).
* the outcome counts per file of the 30 files are equal in the two runs (the `before -` and `after -` lines of the comparison output are equal; read from the junit files: 12 of the 30 files have test cases, with the same counts in both runs; the SKIPPED lines of the text outputs show the same 17 files skipped at collection; test_volume_synthetic has neither test cases nor a skip line, in both runs).

The first run of the restored state (before the fix) differed in ONE outcome: `test_apply_learned_replaces_volume_scales_mass_and_gates_single_items` was SKIPPED before and FAILED after (ModuleNotFoundError for sklearn, raised in `pipeline/synth_learn/rm_model.py`). Cause: that test imports a sealed test module at run time (`from synth_learn.tests.test_rm import fake_result`); in the hygiene state the module-level `importorskip` of test_rm.py skipped the test, the restored file does not, and the table acted only when pytest collects a file. The fix is the import hook of 0b0a5cd4 (section 4); the final run above is the run after it.

Collect-only listings (`pytest --collect-only`) of the clean clone at 7255f2ce and of a snapshot of the restored state with the fix (which tree exactly: reported by the work log, not re-derived here), compared with `compare_collect.py`: 6169 and 6179 node ids; nothing lost (two parametrized ids of test_thinprior.py contain a memory address that changes from run to run; with the address replaced the list of ids only in before is empty); the 10 ids only in after are the new tests (all 10 start with `pipeline/tests/test_seal1_`, counted with `comm` on the two sorted listings); 23 skipped files in both, the same files, 0 reason mismatches. Restored files without the conftest: 6158 tests collected and 18 errors, so the table is needed.

Live check of the guard and the table tests on 2026-12-07, after the final run, in the working tree: `python3 -m pytest pipeline/tests/test_seal1_files_intact.py pipeline/tests/test_seal1_skip_table.py -q -p no:cacheprovider`: 10 passed.

Reported, not repeated here: seven deliberate defects of the conftest (never skips, no `find_spec` tolerance, REAL ignores the fake, INSTALLED treats the fake as missing, touches a file not in the table, no import finder, the finder skips regardless of the requirement) are each caught by test_seal1_skip_table.py; the guard was shown to fail for a changed test file, a changed pipeline file, a deleted file, a file present that the seal lists as absent, an edited SEAL.json and edits staged.

## 7. What ran on the changed files in between

Window: from 9800e3df (first edit, 2026-12-06 22:22:26 -0600) to 048ba7d3 (restore, 2026-12-07 02:06:38 -0600): 161 commits (`git rev-list --count 9800e3df..048ba7d3`); of them only 4edb36ba and 048ba7d3 touch the paths of P30.

### 7a. Cluster deployments made from commits of the window

Method: every `code_<8 hex digits>` name in the status files of the work and in the coordination log (111 distinct names, plus the two other forms `code_run2_<8 hex>` and `code_v5_<8 hex>`) was resolved with `git rev-parse` to a commit and compared with the sealed bytes: `git diff --name-only c07844f3 <commit> -- <P30> | wc -l` counts the files of P30 that differ at that commit. All 111 names are commits of this repository. Results: 89 names have 0 differing files (commits that hold the sealed bytes, among them 84b8cdbc, which contains the restore); 19 names are commits dated 2026-11-27 to 2026-12-03, before the seal, where 1 to 5 files differ for the older reason that the files were still changing; 3 names are commits of the window with 30 differing files (89 + 19 + 3 = 111). The two other forms: `code_run2_df24ade6` is commit df24ade6 (2026-12-06 22:03:36, before the first edit, 0 differing files), `code_v5_9df159bb` is commit 9df159bb (2026-11-27, before the seal).

The three deployments of the window, with what the status files and the coordination log say (reported):

| deployment | commit | what the records say |
|---|---|---|
| code_242cc4c1 | 2026-12-07 00:12 -0600 | Development replays of the volume chain on the validation repeat roots (smokes and full arrays), and later a replay through the wrapper `scripts/bouchet/ptv_single_submit.sh` that reused the same deployment. The `seal_verify` field of their development manifests reads "30 mismatches"; the records call it an informational finding about 30 edited test files that the chain does not execute. |
| code_3454913d | 2026-12-07 00:57 -0600 | Rehearsal of the CONFIRM-2 seal kit on the 95 validation plates (a rehearsal seal, not the real second seal), deployed with `OVERLAY_SEALED_TESTS=1`: the deploy script of that commit then takes the differing files under `pipeline/**/tests/` from c07844f3 instead (and refuses the deployment without that variable when sealed test files differ; checked in `scripts/bouchet/frz_c2_deploy.sh` at that commit, lines 11, 57 and 62). Its 12-second verification job printed "seal verified (810 files)", "seal verified (1311 files, 95 scenes)" twice and "seal2 verified (1311 files, 95 scenes, roots ['main', 'rep2', 'rep3'])". |
| code_b0e26e5f | 2026-12-07 00:52 -0600 | Named in a hand-off note (marked superseded) as the deployment to make next. No status file and no log entry says that it was made; the replay rehearsal was run on code 84b8cdbc instead. |

Check: `git merge-base --is-ancestor 4edb36ba <commit>` and `git merge-base --is-ancestor <commit> 048ba7d3^` are true for the three commits, and `git diff --name-only c07844f3 <commit> -- <P30> | wc -l` is 30 for each.

What is not recorded: no cluster call was made for this record; the cluster directories, the job accounting and the job logs were not read, only what the status files and the coordination log say. A deployment that no status file or log entry names is not in this list. For the three deployments above the job logs were not opened. Whether a job that is not named anywhere ran pytest on a deployment of the window is not known.

### 7b. No chain job executes the changed files

The chain is taken as the brief of this task defines it: the scripts `scripts/bouchet/frz_*` and the modules `pipeline/eval/frozen_*.py`. Checked with `git grep` at six commits: the three deployments of 7a, 4edb36ba (all 30 files edited), 048ba7d3 (the restore) and the branch tip e9beaf44 (2026-12-07 04:08:57 -0600).

* `git grep -n -E "pipeline/tests|synth_learn/tests|pytest" <commit> -- 'scripts/bouchet/frz_*'`: 0 lines at the first five commits (10, 13, 19, 10 and 19 frz_* files), 4 lines at the tip (23 files), all four in `scripts/bouchet/frz_c2_required_paths.txt` (data, one repository path per line, read by `pipeline/eval/c2_seal.py` as REQUIRED_LIST; not a call) and naming test_c2_seal.py, test_frz_c2_confirm.py, test_c2_threevol.py and test_c2_arms.py, none of them in P30.
* `git grep -n -E "tests\.|pipeline/tests|import test_|pytest" <commit> -- 'pipeline/eval/frozen_*.py'`: 1 line at every commit (6 frozen_*.py modules): `pipeline/eval/frozen_config.py:84: SKIP_PARTS = ("__pycache__", ".pytest_cache", ".git")`, a directory name skipped while hashing, not an import or a call.
* The names of the 30 modules (`git grep -c -w -F -f <the 30 module names> <commit> -- scripts pipeline ':!pipeline/tests' ':!pipeline/synth_learn/tests'`): at 4edb36ba and at each of the three deployments one line, `pipeline/foodscan/segment.py:849`, a comment that mentions tests/test_sam3_lora_convert.py; at 048ba7d3 32 lines in `pipeline/conftest.py` plus that comment; at the tip 33 lines in `pipeline/conftest.py` plus that comment. No other file outside the two test directories names one of the 30 modules, so nothing there imports or calls them by name.
* Beyond the chain, `git grep -l -E "pytest|unittest" <commit> -- scripts/bouchet` finds the same six files at all six commits: `deploy_demo_app.sh`, `synthv5_push.sh` (both only exclude `.pytest_cache` from a copy), `segbench/PILOT_README.md` (a documentation line), `fm_check.sbatch` (runs pytest on `tests/test_famm.py` and `tests/test_frozen.py`, a different directory, when PYTEST=1) and `s3f_fit.sbatch` / `s3f_fit2.sbatch` (a `tests` mode: pytest on the files of a list given at submission). No `ptv_*` script, the scripts of the replays on code_242cc4c1, mentions pytest. The only recorded use of the `tests` mode in the window is run 2 of the segmentation-3D fit on code_run2_df24ade6: 7 files `pipeline/tests/test_s3f_*.py` named in `s3f_fit_submit.sh` at that commit, none of them in P30 (checked: 0 of 7), and its commit predates the first edit.

Conclusion, limited to what the checks show: no frz_* script and no frozen_* module calls into or imports any of the 30 test files, no recorded job in the window executed one of them, and the "30 mismatches" of the development manifests come from `eval.frozen_config verify`, which hashes the files and does not run them. The three deployments of 7a carried the edited bytes; what ran on them is the replay and verification code of the status files above.

## 8. Open points and limits

* SEAL2 (reported): new files under `pipeline/` are hashed when the second seal is made. `pipeline/conftest.py` and the two new test files are not sealed now, but must not change after the second seal exists.
* The fake open3d (the mechanism is reported by the work log; the line exists: `sys.modules.setdefault("open3d", types.ModuleType("open3d"))` at `pipeline/eval/lidarsim_labelfree.py:57`): the fake satisfies `pytest.importorskip("open3d")` for every file collected after that module was first imported, so in a combined run on a machine without open3d 13 of the 30 files are not skipped, in the hygiene state and in the restored state alike: 12 are collected with tests (11 of them run against the fake; test_posefix_arm_level.py by design) and test_volume_synthetic collects 0 tests. Checked in the junit files and the SKIPPED lines: 12 of the 30 files have test cases in both runs; the 11 without test_posefix_arm_level.py have 117 tests, of which 95 pass, 20 fail and 2 are skipped, in the before run and in the final run alike (test_posefix_arm_level.py: 4 pass, 7 skipped by its marker); 17 files are skipped at collection and test_volume_synthetic has neither test cases nor a skip line. Whether they should be skipped instead (treating the fake as missing for INSTALLED, a one-line change in `_not_installed`) is open; it changes the collected set and should be decided before the second seal is made.
* Not re-run for this record: the deliberate defects and guard demonstrations of section 6 (reported), the cluster output of section 5 (reported), the job outputs of section 7a (reported).
