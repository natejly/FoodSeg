# Claim-reaper defect: a scene generated and accepted twice, and a metadata check of every set the chain produced

Status: written 2026-12-05 about 01:55 CST (02:55 EST on the cluster) by MAIN/reapcheck. Metadata only: manifest rows, chain-log lines, marker files, file modification times; for the already published first sealed set, the validation set and the train set also the item lists, true volumes and placement of `gt.json` / `spec.json` (ground-truth metadata, no image, no pipeline output). Every number below is read from `results/reapcheck/summary.json` (made by `pipeline/tools/reapcheck_report.py` from the files that `scripts/bouchet/reapcheck.sh` wrote on the cluster and that are copied to `results/reapcheck/<set>/`), from `results/reapcheck/confirm1_primary_recompute.json`, or from the file named next to it. Nothing was re-run, re-scored, excluded or repaired, and no chain file was changed; the fix is proposed in section 6, not applied. The sealed CONFIRM-2 set was not opened: only manifest columns and log lines were read (sections 3.4 and 4).

## 1. The defect

Found by MAIN/traindev on the train set (COORDINATION.md entry of 2026-12-05 00:55 CST; `docs/TRAIN_DEV.md` section 2). In the generation chain (`scripts/bouchet/ng2_lib.sh`, copied into `c2_lib.sh` for CONFIRM-2; `reap_claims`, `gen_one` (worker) and `handle_batch` (finisher) are textually identical in the two chains):

1. A first attempt (a0) that fails or times out leaves its claim `state/claims/<sid>.a0` without a `ready` or `dead` marker (`gen_one` writes only `retry/<sid>.todo` for a0); its retry (a1) is generated and accepted as usual.
2. `reap_claims` (run at every worker start) releases any claim whose job is gone and that has no terminal marker, without looking at the scene's other attempt, at the generation record `state/gen/<sid>.a0.json` or at the manifest. A worker then claims a0 again; `gen_one` starts with `rm -rf` of the scene's `scans`, `specs` and `raw` directories (that is, of the accepted scan), and the finisher never asks whether the scene already has an accepted row.
3. What the log and the files show: (a) the second run is accepted too and replaces the stock scan (train s994350, after its capture; first sealed set s991036 and s991207, before any capture); (b) the second run fails again and its failure branch deletes the accepted scan (first set s991405); (c) five claims of generations that were still RUNNING were released at 20:15:12-13 on 12-03 (their workers logged `FAILED rc=0`, a run that exits normally without `gt.json`, 2 to 86 s later, which is what the reaper's `rm -rf` of the scene's directories under a running render would produce); second generations of those scenes followed; why the reaper judged those five jobs gone is not established. The 36 reap lines of the chain log are 21 stale claims (the designed case), 10 claims whose generation never logged an end (worker killed or line lost) and these 5 (`reaper.reap_lines_by_state_of_the_generation` in `summary.json`).

The one guard in the first set's capture chain, `check_row_vs_stock` ("seed mismatch: row 1992 vs stock gt.json 992"), saw an overwrite that happened BEFORE the capture (s991207, dead marker in `results/reapcheck/confirm1/capture_dead_markers/`); an overwrite AFTER the capture is invisible to every incremental check, which is the train case.

## 2. The check

`scripts/bouchet/reapcheck.sh` (login node, bash + jq + gawk + stat + find, no python; tests `scripts/bouchet/reapcheck_selftest.sh` and `pipeline/tests/test_reapcheck.py`). It reads the manifest columns scene, set, status, attempt, t_row and the generation window of each row, the chain's own log, marker files and modification times. With `CONTENT=all` it also compares, for every scene that has a capture, the item ids, per-item volumes, total volume and placement (`spec.json` `matrix_world`) and the bytes of the settled-geometry `.npz` files of the stock scan and the capture (the preset of the sealed CONFIRM-2 set refuses this). Per scene with an accepted row:

| code | observation | excluded |
|---|---|---|
| `A` | more than one `accepted` manifest row (brief, check a) | yes |
| `B`, `Bafter` | the reaper released a claim of the scene, at any time / after the first acceptance (check b) | `Bafter` yes, `B` alone no (the designed use) |
| `C:<capture>:gt`, `:qa`, `:qastale` | stock `gt.json`, `spec.json` or newest raw frame newer than the capture's `gt.json` / QA record / superseded QA record (check c; check d for each validation repeat) | yes |
| `R` | a generation was started (log line `gen <sid> aN`) after the first acceptance | yes |
| `M` | stock `gt.json` or `spec.json` missing | yes |
| `E` | a stock file newer than the last accepted row | yes |
| `W` | a file of the stock scan, specs or raw directory outside the generation window of the last accepted row (manifest `gen.t_start - 5 s`, `gen.t_end + 5 s`) | yes |
| `A2` | a rejected / failed row written after the first acceptance | yes |
| `L` | mf3d only: more than one array-task log names the scene | no |

Validation of the instrument: (i) positive control on the train set, which must flag s994350 and nothing else among its accepted scenes: it flags exactly s994350 among 127 (`A,B,Bafter,R,C:T2:gt,C:T2:qastale`) and the content comparison finds 126 scenes identical and s994350 different (stock 2 items, T2 3 items; stock seed 995, T2 seed 1995; `results/reapcheck/train/content.tsv`); (ii) a self-test on a synthetic chain (13 scenes covering every code, a second set, a scene never accepted, `FILES=0`, the CONFIRM-2 refusal and the mf3d preset) passes on the cluster login node (`results/reapcheck/selftest_output.txt`); (iii) 21 hand-made mutations of the script (a threshold, a comparison, the time zone, the first-acceptance rule, each content comparison) are each caught by the self-test (`results/reapcheck/mutation_output.txt`).

## 3. Result per set

Scene counts are scenes with an `accepted` manifest row; "evaluable" is what the files that still exist allow. The per-scene tables behind it are `results/reapcheck/<set>/{summary.txt,flags.tsv,scenes.tsv,timelines.txt,content.tsv}`; the chain log of the three nightgen2 sets is `results/reapcheck/events_nightgen2.tsv` (1965 events, 36 reap lines, 18 distinct claims, first 12-03 20:15:12 EST, last 12-04 23:58:53 EST).

| set | accepted scenes (rows) | checks evaluated | flagged (excluded) | other codes | stock = capture by content |
|---|---|---|---|---|---|
| train (control) | 127 (128) | A A2 B R M E W; C for T2 on 127 (QA record 127, one superseded) | s994350 | none | 126 yes, 1 no |
| first sealed set (all accepted CONFIRM scenes: 310 plates, 47 bowls) | 357 (359) | A A2 B R M E W on 357 (stock `gt.json` / `spec.json` / raw dir on 356 of 357); C for T2 on the 308 scenes that have a T2 `gt.json` (QA record 310) | s991036 (bowl), s991207, s991405 | `B` alone: s990038 (bowl), s991037 | 308 yes, 49 no capture |
| validation | 107 (107) | all of the above; C for T2 on 107, for rep2 on 95, for rep3 on 95 | s993225 (`B,Bafter` only) | none | T2 107 yes; rep2 95 yes (12 have no repeat); rep3 95 yes (12 none) |
| CONFIRM-2 (running, sealed) | 16 at 02:48 EST | A, A2, B, Bafter, R from the manifest columns and the log only (`FILES=0`) | none | none | not run (sealed) |
| EASY-single (mf3d) | 3 done at 02:38 EST | A E W C (T2, T6, stock QA) L | none | `L` on s998000-s998002 | not run |

In the train set the stock raw directories are gone for 127 of 127 scenes (raw frames were deleted after verification), so the raw part of C / E / W is not evaluable there; `gt.json` and `spec.json` are. The stock raw directory exists for 356 of 357 first-set scenes and for 107 of 107 validation scenes. Exposure: the second-acceptance mode needs a scene whose a0 failed first (its claim has no terminal marker) and whose retry was accepted: 12 of the 357 first-set scenes (3 of them had their a0 claim released), the one retry scene of the validation set (released), 3 of 127 in the train set (1 released). The reaps of running generations (section 1, item 3c) reached scenes accepted at attempt 0 as well (s990038, s991037); of those only s991037 is a plate in the sealed set.

### 3.1 First sealed set (285 plates, `docs/CONFIRM_RESULTS.md`)

No flagged scene is among the 285 sealed plates, the 23 S9 scenes or the 22 E2-only scenes (`summary.json` `sealed`). The three flagged scenes of the 357:

| scene | dish | codes | history (EST, `results/reapcheck/confirm1/timelines.txt`) | stock and low-ring capture the same instance? |
|---|---|---|---|---|
| s991036 | bowl | `A,B,Bafter,R` | a1 accepted 12-03 20:46:24; a0 claim reaped 23:09:15, generated again 23:09:17-23:24:29, accepted 23:25:57 | no T2 capture exists (a bowl): not shown, not applicable |
| s991207 | plate | `A,B,Bafter,R` | a1 accepted 22:33:35; reaped 23:01:40; a0 generated 23:02:32-23:42:12, accepted 23:42:42 | no T2 scan: the capture refused it (dead marker "seed mismatch: row 1992 vs stock gt.json 992"): not shown |
| s991405 | plate | `B,Bafter,R,M` | a1 accepted 22:45:29; reaped 23:40:16; a0 started 23:40:19, timed out 12-04 00:20:19 (rc 124); the stock scan, spec and raw are gone | no stock scan, no T2 scan: not shown |

s991207 and s991405 are failures in the published capture summary (`results/confirmcap/confirmcap_summary.json`, `failures`), s991036 is a bowl (no capture, out of scope); none could have entered a list. For the 285 sealed plates: stock `gt.json`, T2 `gt.json`, T2 QA record and stock raw directory exist for all 285; the stock and the T2 capture have identical item ids, per-item true volumes, total volume, placement and geometry bytes for all 285 (`content_same_instance`: yes 285); the smallest margin between the T2 `gt.json` and the newest stock file is 5624 s; the newest stock file of any sealed scene was written at 12-04 01:56:15 EST, the newest T2 `gt.json` at 05:14:43, the seal (`SEAL.json`) at 06:11:47, so no sealed scene has a file newer than the seal. One sealed scene carries `B` alone: s991037 (claim released 12-03 20:15:13 while its generation was running; the accepted instance is the next a0 run, 20:19:34-20:35:35; all its stock files lie in that window; stock = T2 by content). Primary contrast from the published rows (`pipeline/tools/reapcheck_recompute.py`, the scorer's own `boot2`, scene-clustered bootstrap, B = 10000):

| rows used | scenes | items | FROZEN1 minus BASE, points [scene-clustered 95 % CI] |
|---|---|---|---|
| published (reproduces `results/confirm/main/summary.json` C1 exactly) | 285 | 1209 | -5.08 [-6.69, -3.19] |
| the 3 flagged scenes removed (none is in the rows) | 285 | 1209 | -5.08 [-6.69, -3.19] |
| flagged plus the 2 `B`-only scenes removed (s991037 is in the rows) | 284 | 1202 | -5.10 [-6.66, -3.20] |

This is a robustness check after a generation defect, not a new result: the published H1 (-5.08 points) stands unchanged, the numbers come from `confirm1_primary_recompute.json`.

### 3.2 Validation set (development data)

Flagged: s993225 (`B,Bafter` only; recipe v2, 6 items). Its a0 claim was released at 12-04 15:41:16 EST, eight hours after the retry a1 was accepted (07:40:31); no generation of it was started afterwards (code `R` absent), the stock files were not touched (not newer than T2, rep2 or rep3), and stock and T2 and rep2 and rep3 agree in item ids, volumes, placement and geometry bytes. By the rule written for CONFIRM-2 it would be excluded; here nothing indicates two instances, so nothing was recomputed. Counts if the planner excludes it anyway: 1 scene of 107 accepted, of 95 in `val_plates_both`, of 80 in `val_plates_strict`, of 93 in `val_plates_rep3_ok` (it is not in `rep2_ok` or `3valid`). Tables that contain it: `docs/VAL_DEV_TABLE.md` (frozen arms on the 95-scene list), `docs/VAL_REPEAT.md` (repeat and consensus tables on the rep3 / 3valid lists), `docs/VAL_CAPTURE.md` (capture counts) and the MAIN/sizepolicy validation cells (`results/sizepolicy/validation_*.csv`, not yet committed).

### 3.3 Train set

Control, section 2. s994350 is excluded already by MAIN/traindev (`docs/TRAIN_DEV.md`).

### 3.4 CONFIRM-2 so far

At 02:48 EST (`results/reapcheck/confirm2_20261205_0248/`): 16 accepted rows on 16 scenes, none with a second accepted row (check a), 0 reap lines in `ng/STATUS.md` (check b, 54 events); at 02:55 EST (`results/reapcheck/confirm2_20261205_0255/`): 18 accepted rows on 18 scenes, none with a second accepted row, 0 reap lines (62 events). Checks c, E, W, M were not run (they would stat files of the sealed set). The amendment is `docs/CONFIRM2_CAPTURE.md` section 6.1 and the exact commands are step 1b of `/home/nate/data/foodseg_main/seal2/STATUS.md`.

### 3.5 EASY-single (MAIN/mf3d)

It does not use the reaper: `mf3_scene.sbatch` has no claims at all (array task k handles line k+1 of `plan/ids.txt`, `mf3cap.plan_step` skips a scene with a done or dead marker, attempt 1 starts only after attempt 0 was rejected in the same task; no `reap` in `mf3_*.sbatch`, `mf3_*.sh`, `mf3cap.py`). A scene can be worked on twice only if two tasks hold it at once (a second array over open scenes, which its hand-off warns about: "no per-scene lock"); then two runs write the same directories and both can finish and write the done marker. It would show as `C`, `W`, `E` (stock files newer than a capture, a QA record or the done marker, or outside the generation window of the done marker) and as `L` (two task logs). `PRESET=mf3d` runs this on the done markers (selftest case included); on the 3 scenes done at 02:38 EST there is no exclusion code; `L` appears on all three because their first tasks ran in the cancelled array 35787388 and the scenes were resumed in 35788244 (expected). The check was added to the hand-off (`/home/nate/data/foodseg_main/mf3d/STATUS.md`, section B2); no job of that track was touched.

## 4. What was and was not verified

1. All four checks a to d were evaluated for the first sealed set and the validation set with the limits of the table (no T2 for 49 first-set scenes, mostly bowls, so C was not evaluable for those; 12 validation scenes have no repeat; train has no stock raw). The time stamps are file modification times: a copy that preserved times could hide an overwrite, which is why the content comparison (independent of times) was run on every scene that has a capture and agrees.
2. The log is not a perfect record: one accepted row (s990487 a0) has no `accepted` line in `ng/STATUS.md`; the manifest, not the log, decides `A`; `Bafter` and `R` depend on the log.
3. Why the reaper judged five running jobs gone on 12-03 20:15 is not established (the `squeue` listing at that moment is not recorded).
4. For CONFIRM-2 only A, A2, B, Bafter, R were evaluated (manifest columns and log lines); the file checks are specified for the end of the run and not yet run. A scene that is affected later cannot be seen now.
5. The recomputation changes nothing because no flagged scene is in the published rows; it is a reproduction (exact) plus one sensitivity row. The other tables of `docs/CONFIRM_RESULTS.md` need no recomputation either: the scene lists of every root of the sealed run (`SEAL.json` `lists`: main, v3b_nom, v3b_high, e2only, s9) lie within the 285, E2-only and S9 lists, and none of these contains a flagged scene.

## 5. Decision for the planner

(a) CONFIRM-2: nothing to decide now, the rule is written (section 6.1 of its doc) and the check is a step of the stage-2 hand-off; (b) the validation scene s993225 is flagged by the strict rule and intact by the content comparison: keep it (this document's recommendation) or drop it from the validation lists and recompute the tables of section 3.2; (c) whether to build the corrected chain of section 6 before any further set is generated.

## 6. Proposed fix (not applied; the chain files are not touched)

1. Reaper: treat a claim that has a generation record (`state/gen/<sid>.a<N>.json`, written by `gen_one` in the ok and the failed case) as terminal, never release it; take the scheduler verdict from `sacct`/`scontrol show job` and not from one `squeue` listing; never `rm -rf` outputs of a claim younger than the generation timeout plus a margin.
2. Worker: `gen_one` must refuse (and never delete anything) when the manifest already has an accepted row for the scene, and must write into a private directory per (scene, attempt, job) that only the single-writer finisher moves into `gen/scans|specs|raw/<sid>`; the failure branch then cannot touch an accepted scan.
3. Finisher: refuse a second `accepted` row for a scene id (log it and keep the first); `chmod -R a-w` of an accepted scene's directories, so a stray `rm -rf` fails loudly.
4. For a set that is already running (CONFIRM-2): the post-hoc check of section 2 and the exclusion rule are the only protection; they cost the scenes they flag (3 of 357 in the first set).

## 7. Commands and files

On the cluster login node (`S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`; the script is deployed at `$S/reapcheck/reapcheck.sh`, sha256 `c69daee4b5f5b4ae...`; results land under `$S/reapcheck/<label>`):

```
cd $S/reapcheck
PRESET=train    CONTENT=all bash reapcheck.sh      # positive control        (also: confirm1, val with CONTENT=all)
PRESET=confirm2 FILES=0     bash reapcheck.sh      # manifest and log only, sealed set, any time
PRESET=confirm2             bash reapcheck.sh      # the full metadata check at the end (never CONTENT)
PRESET=mf3d                 bash reapcheck.sh      # EASY-single
bash $S/reapcheck/test/reapcheck_selftest.sh      # self-test (copy of scripts/bouchet/reapcheck_selftest.sh)
```

Local, from the copied files: `python3 -B pipeline/tools/reapcheck_report.py` (writes `results/reapcheck/summary.json`), `python3 -B pipeline/tools/reapcheck_recompute.py --rows results/confirm/main --summary results/confirm/main/summary.json --remove flagged=results/reapcheck/confirm1/flagged.txt --remove coded=results/reapcheck/confirm1/coded.txt --out results/reapcheck/confirm1_primary_recompute.json`. Tests: `cd pipeline && PYTHONPATH=..:. python3 -m pytest tests/test_reapcheck.py -q` (the shell self-test is skipped where jq or gawk is missing; run it on the cluster).
