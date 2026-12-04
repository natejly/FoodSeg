# The one command of the real session: what it does, how it was rehearsed, what it costs

Track MAIN/realready, 2026-12-04. Code (all NEW files; none of the 810 files of `results/confirm/sealed/SEAL.json` is edited, checked with `scripts/famm_seal_check.py` before every commit; nothing under `pipeline/foodscan/` is touched): `scripts/real_session/run_session.sh`, `scripts/bouchet/rs_{deploy.sh,chain.sh,cpu.sbatch,gpu.sbatch}`, `pipeline/eval/realsession_{driver,remote,kcal}.py`, tests `pipeline/tests/test_realsession_{driver,kcal,run_session}.py`. The one-page checklist for the owner is `docs/REAL_SESSION_DAY.md`; the two drafts of amendment A3 are `docs/REAL_SESSION_A3_DRAFTS.md`. STATUS: `/home/nate/data/foodseg_main/realready/STATUS.md`.

## 0. In short

* **One command** (`bash scripts/real_session/run_session.sh SESSION_DIR`, section 1) validates the sheets, copies the scans to the cluster, runs the frozen configuration on every scan with BOTH pipelines (frozen: FROZEN1 / SEG; shipped: CAP / BASE) in BOTH stage orders (automatic and masks-first) as one restartable chain, waits, fetches, and writes the pre-registered tables for all four combinations, the per-scan log (frames, coverage, guided or free, refinement accepted or not, estimator, names, volume, mass, kcal in every combination) and the failed-scan list with reasons. It refuses to run or score until the A2 log entries and amendment A3 exist (exit 5 / 6; it never writes either).
* **Rehearsed end to end on the cluster** on the two real scans as a one-plate sample session (section 7): the four item measurements of both pipelines in both orders reproduce `results/frozen/real/real_table.md` and `results/famm/real` to **0.000000 mL** (rehearsal 2); the sealed `read_runner_results` reads normal runner output correctly (8 of 8 files) and has four defects on failure paths, corrected in a new file (section 5); a chain submitted again recomputes only what is missing, bit for bit.
* **Cost** (section 8): per 292-frame scan about 33 CPU minutes and 3 GPU minutes (both pipelines, both orders); the 56-scan session needs about 10 GPU-hours (8.6-12.6) and **2.4 h on the cluster (2.0-2.7)** at the 12 concurrent GPU jobs the account allows. **The copy of the 46 GB (36-57) over this machine's link (0.75 MB/s) takes 17 h**, so the tables exist **13.6 h** after the last scan if `--stage early-upload` ran all day, 17.5 h if it ran a third of it, 19.7 h if it did not. A faster path to the cluster is the one thing that would change this.
* **Not rehearsed** (section 9): a scan from the new app (nothing Apple-side was compiled), scans of 900-1350 frames (scale-tested with repeated frames only), items that need the LLM kcal fallback, control and calibration plates, a free-scan primary. Four changes the sealed files need (and the call-order fix of `frozen_score.real_table`) are listed in section 9 for after the sealed analyses.

## 1. The command

```
bash scripts/real_session/run_session.sh SESSION_DIR [--stage all|validate|upload|early-upload|submit|wait|fetch|score] [--rehearsal] [--gpu-shards N] [--commit SHA] [--retry-errors]
                                         [--scans-root DIR] [--out DIR] [--id ID] [--coordination FILE] [--prereg FILE] [--no-wait] [--force-step STEP] [--publish DIR]
```
`SESSION_DIR` holds the filled sheets (`items.csv`, `scans.csv`, optionally `plates.csv`, `parts.csv`) and the scan folders (in `SESSION_DIR/scans/`, or in `SESSION_DIR`, or `--scans-root`). Steps, each skipping what is done:

| step | what | refuses / stops with |
|---|---|---|
| 1 validate | `realsession_sheet validate` on the sheets and the scan folders; the typed `kcal_per_100g` is checked against the nutrition table at the pipeline's level (information only, `out/kcal_check.txt`); the sheets are hashed | exit **2** on sheet errors (warnings are listed and do not stop); exit **9** later if the sheets differ from the copy taken at submission |
| 2 plan | which valid scans run (invalid ones and missing folders are listed as skipped), one GPU shard per capture tag (guided `G00..`, free `F00..`), CPU array size, Slurm limits from the cost model | exit 2 if no valid scan |
| 3 disk | local output disk (5 GB), scan disk (information), cluster scratch (2 x the scans + 20 GB; `df -Pk` over the ssh form) | exit **3** |
| 4 upload | one `rsync -az --skip-compress=jpg` stream per scan folder, one scan after the other, never `smooth_depth/` or `coverage_voxels.bin` (the pipeline does not read them); a folder that is unchanged since its last upload is skipped, a partial one resumes | exit 7 if the cluster door is closed |
| 5 deploy | `rs_deploy.sh`: the committed tree to `$S/realready/code_<sha8>` (the frozen runner, family M and the rs_ scripts of ONE commit); refuses when a file the chain runs differs between the working tree and the commit | exit 64 |
| 6 submit | **gates**, then `rs_chain.sh`: ONE dependency chain, see section 2; a chain that is still queued or running is not submitted again, one that ended without its DONE marker is submitted again (every stage skips what exists) | exit **5** (A2), **6** (A3) |
| 7 wait | `scripts/tools/cluster_wait.sh --jobs LAST --marker .../fetch/DONE --ignore-fail`, 110 minutes per call, repeated up to 4 times (otherwise a once-a-minute check) | exit **8** if the chain's last job ended without DONE |
| 8 fetch | `tar` of the collector's small files over the ssh form, one stream | |
| 9 score | gates again, then every pipeline x stage order through the registered scorer (section 3), the per-scan log, the failed-scan list, the adapter check, the cost report, `SUMMARY.md`; with `--rehearsal` also the comparison with the existing real tables | exit 5 / 6 |

`--stage early-upload` needs no sheets: it copies every FINISHED scan folder (its `meta.json` has `savedFrames`) to the cluster and starts nothing; the owner runs it during the session. `--rehearsal` reports the two gates and does not enforce them and labels the summary REHEARSAL. `--retry-errors` is for infrastructure failures only (error rows are otherwise results: a failed cell is counted, never re-run). Only the sanctioned ssh form is used, one short call at a time (`RS_SSH` replaces it in the tests); rsync and tar go over it, one stream at a time.

Outputs in `SESSION_DIR/out/`: `results/SUMMARY.md`, `results/tables/<frozen|shipped>/<automatic|masks-first>/tables.{md,json}` (and `tables_all.*` when `parts.csv` was given), `results/per_scan_log.{md,csv}`, `results/per_item_all.csv`, `results/failed_scans.{md,csv}`, `results/{adapter_check,cost,reproduce}.*`, `validate.txt`, `kcal_check.txt`, `plan/`, `fetch/` (stage status, stage times, accounting), `chain/` (job ids, the sheets as submitted), `run_session.log`.

## 2. The chain (`scripts/bouchet/rs_chain.sh`, jobs `rs_*`, `--nice=2000` behind the frz_ / fm_ / vfz_ jobs, account cpsc4900)

| job | partition / resources | work (the frozen runner and family M are called unchanged) |
|---|---|---|
| `rs_prep` | day, array of NSH x (2 CPUs, 32 GB) | `frozen_run prep`: the shipped namer's crops |
| `rs_gpu_a` | one GPU job per shard (gpu_rtx6000, gpu_h100, gpu_h200; 1 GPU, 6 CPUs, 80 GB) | the 8B namer (vLLM Qwen3-VL-8B) and the SAM 3 dump of every frame (`frozen_gpu names8b`, `dump --no-oracle`) |
| `rs_mid` | CPU array | `frozen_run lift-a` (the instances) and `bundle` (A5 views), frozen pipeline |
| `rs_gpu_b` | one GPU job per shard | A5 (SigLIP 2, MiniCPM-V 4.6) and the pass-B SAM 3 dump (`a5-embed`, `a5-vlm`, `dumpb`) |
| `rs_run` | CPU array | **automatic order**: `frozen_run run --arms FROZEN1,CAP` on guided tags, `--arms SEG,BASE` on free tags (the masks each run used are saved) |
| `rs_mprep` | 1 CPU | the masks-first root: lists, A1 cache, kcal cache copied |
| `rs_m` | CPU array | **masks-first order** (family M): `famm_run run` with the same arms |
| `rs_kfb` | one GPU job | kcal fallback (`frozen_run price`, `famm_run price`) for the items the table cannot price |
| `rs_collect` | 1 CPU | the small result files, stage status, stage times, accounting, sizes into `fetch/`; writes `fetch/DONE` last |

Every job depends on the previous stage with `afterany` (a failed cell is a result row, never a skipped scan; a stage that finds a missing input reports it and `fetch/stage_status.json` says which stage each scan reached). GPU stages are sharded by capture tag: `frozen_gpu` has no shard option, so a shard is its own list `root/lists/<cap>.txt`; a tag holds scans of ONE mode (the arms of a scan follow its mode) and the CPU stages stride over the concatenation of the lists, with a per-tag offset so that a 56-scan session spreads over the array whatever the shard sizes. The number of GPU shards follows the frames (about 45 min of SAM 3 per shard, at most 12 = the account's `part_gpu` MaxJobsPerUser, at least one per mode present). A vLLM server is started only when its stage has work (`realsession_remote needs`), so a restart of a finished chain costs seconds of GPU. No Hugging Face token is passed: like `frz_gpu.sbatch` the jobs run offline from the cached checkpoints (`HF_HUB_OFFLINE=1`, `HF_HOME=$P/checkpoints/hf_cache`); the token file was never read.

## 3. Both pipelines, both stage orders, and what amendment A3 selects

Four combinations are computed from every scan: pipeline **frozen** (P8a + A1 + A5; arm FROZEN1 on guided scans, SEG on free scans) or **shipped** (Qwen3-VL-8B names + SAM 3 plated stack; CAP on guided, BASE on free scans), each in the **automatic** stage order or the **masks-first** order (family M). A guided scan (steep orbit + low ring) is the session's T2 capture, a free scan the stock capture; for real scans an arm is only the label of (pipeline, capture): `ARM_SPEC` runs the same chain for FROZEN1 and SEG and for CAP and BASE (checked on the rehearsal, section 7). Amendment A3 (drafts in `docs/REAL_SESSION_A3_DRAFTS.md`) names the primary pipeline, the configuration the sealed decision rule (CONFIRM_PREREG 7.4) ships, and the primary order; `a3_gate` reads the lines `**Primary pipeline:** FROZEN1|CAP|SEG|BASE` and `**Primary order:** automatic|masks-first` (exactly one each, no draft placeholder). FROZEN1 and CAP are read on the **guided** scans, SEG and BASE on the **free** scans (one scan per item). The sealed scorer has "guided" built in as its primary mode, so for a free-scan primary the two mode names are exchanged before the sealed code runs (`swap_modes`) and a banner says so in every file; `score_combo` repeats the flow of `realsession_bands.main` and a test pins its output to `realsession_bands.main` byte for byte for the normal case. `SUMMARY.md` has one table "P1 by pipeline and stage order" with the primary row marked and the other three labelled descriptive; until A3 exists no row is labelled primary and the tables are computed on the guided scans.

## 4. The two gates (refusals, never silent; the program only READS the log and the amendment)

* **A2 marker rule** (`REAL_SESSION_PREREG.md` section 8, A2 point 4): before any part-1 scan is run through the pipeline or scored, `COORDINATION.md` must hold a heading containing `REALSESSION-PART2-DECISION: RUN|NO` and below it one containing `REALSESSION-PART1-SCORING-STARTS`. `marker_gate` uses `realsession_bands.decision_state` (the code that later labels the result), names which heading is missing (states: no log, waiting for the decision entry, waiting for the scoring-start entry, unsatisfiable, OK) and exits 5. It is checked before the chain is submitted and before scoring, and a score-only call refuses before it waits for or fetches anything. The real `COORDINATION.md` has no such heading today; a test asserts that no code of the path writes to it.
* **A3** (section 3): exit 6 until the amendment is registered; a pasted draft that still holds `<<...>>` or `2026-12-DD`, or several alternatives, is refused.

## 5. The adapter: `read_runner_results` against the real runner output

`realsession_score.read_runner_results` (the FROZEN-1 branch, sealed) was coded from `frozen_run._save_run` and tested on a synthetic file. Checked against the files the real runner wrote (`results/famm/real/{auto,m}/runs/{FROZEN1,BASE}/real/*.json`, and the rehearsal's fetched output, section 7): **for a normal result it is right** (every volume, mass, kcal and name of 8 of 8 cells read identically by the sealed and the corrected adapter: `results/realready/rehearsal*/adapter_check.md`). Four defects on the failure paths, each shown by a test (`pipeline/tests/test_realsession_driver.py`) and corrected in the new file `realsession_driver.read_runner_results_real` (swapped in only for the process of the one command; the sealed file is not edited):

1. A **crashed cell** is written by `frozen_run.stage_run` as `{"scene", "set", "arm", "cap", "error", "tb"}` with no `status` and no items; the sealed adapter takes it for an empty OK result, so a crashed empty-plate control is counted as **"0 false items"** (a clean control) and a crashed food scan as "item not found". The corrected adapter reports an error (`pipeline error: ...`), the control counts as "without a runner result", and the failed-scan list names the reason.
2. **`naming_failed` with no item on an empty-plate control** (the pipeline found no food: the right answer) is a runner error in the sealed adapter, so the control is "without a result"; the corrected adapter reads it as zero items. On a food plate it stays an error.
3. An **unreadable result file** stops the whole scoring (`JSONDecodeError`) in the sealed adapter; a scan found under **two sets** has its items doubled. Both are error rows now.
4. The sealed matcher takes the **first** item of the right name, i.e. the runner's order (instance id); a small fragment carrying the same name as the food can be matched instead of the food (a -99 % row). The corrected adapter lists the items by decreasing volume. The pre-registration does not specify this tie-break; it is stated here, for the planner.

To be applied after the sealed analyses: fold 1-4 into `realsession_score.read_runner_results` (and `match_items`' tie-break) and retire `realsession_driver.read_runner_results_real`.

## 6. Reference calories, and the call-order dependence found in `frozen_score.real_table`

PAR/testtriage (COORDINATION.md, 2026-12-04 13:11 CST) found that the sealed `eval.frozen_score.real_table` computes a scan's reference kcal with `foodscan.nutrition.local_per100g` **before anything has set the matching level**; the level is set only as a side effect of a later `cropname_core.match_level` -> `price_key` (L1b). In a fresh process the first scan's reference is priced at the default **L0** and every later scan at **L1b**. For a name that is an exact row of `data/nutrition_local.csv` nothing changes (kiwi, sweet potato: 58.0 and 232.2 kcal either way, `results/frozen/real/real_table.md`); for any other name the FNDDS fallback depends on the level: "french fries" is 273 kcal / 100 g at L0 (matched to "French toast, NFS") and 225 at L1b ("Potato, french fries, NFS"), "donut" is no row at all at L0. Shown on foodscan itself in a fresh process (`tests/test_realsession_kcal.py`: the sealed call pattern gives 273.0 then 225.0 for the same name, the new module 225.0 and 225.0).

In this path: `realsession_score.py`, `realsession_bands.py` and `realsession_sheet.py` **do not call the nutrition lookup at all** (the kcal truth is the weighed mass x the `kcal_per_100g` that the owner types into the sheet), so they have no such order dependence (a test checks that none of the three mentions `foodscan`, `local_per100g`, `set_level`, `match_level` or `price_key`, and that permuting the item and scan rows leaves every kcal truth and the S2 table unchanged). What the owner types, however, is a table lookup done by a person, and the pipeline prices at L1b: the new `eval.realsession_kcal` looks a name up with the level set **explicitly** (L1b, restored afterwards: no state leaks in or out, same answer in any order and any process), and `run_session.sh` runs `realsession_kcal check` on the items sheet (warns when a typed value differs from the table, notes when a name is not an exact table row and prints the matched row: "a food matched to the wrong table row", the limit of A1 point 3, becomes visible before the session). The rehearsal's `reproduce` recomputes the reference kcal of the two existing scans with it (equal to the sealed table to 1e-9).

**To be applied after the sealed analyses: fix the call order in `frozen_score.real_table`** (set the level explicitly, e.g. `matching.set_level("L1b")`, before the first `local_per100g`).

## 7. The rehearsal on the cluster (2026-12-04): what ran, what it reproduced, what it showed

**Setup.** The two real scans of `docs/REAL_CHECK.md` (October iPad build: `20261017_212836_scan`, 292 frames, the plate scan; `20261017_213105_scan`, 207 frames, the towel scan) as a ONE-PLATE SAMPLE session through the real command with `--rehearsal`: sheets `data/real_session/sample2/{items,scans}.csv` (kiwi and sweet potato, weighed masses, handbook-density volumes; the first scan in the guided slot, the second in the free slot, so that both capture tags and both arm sets run; neither scan was recorded with the guide, "guided" is only a label). Validate, plan, disk, upload, deploy, ONE nine-stage chain with both pipelines in both stage orders, wait, fetch, score. Nothing was tuned on these scans: the frozen configuration runs unchanged. Two chains: **rehearsal 1** (code `0df3962d`, frozen pipeline only, jobs 35732434-45) and **rehearsal 2** (code `1bf568b6`, both pipelines, jobs 35734375-85). Evidence: `results/realready/rehearsal1/`, `results/realready/rehearsal2/` (README there lists the files).

**Reproduction (rehearsal 2; `reproduce.md`).** The four item measurements of every pipeline x order against the committed tables, `results/frozen/real/real_table.md` for the automatic order and `results/famm/real` for the masks-first order (volume in mL; the pipelines give the same volumes on these scans, as in the existing tables; the frozen pipeline names the kiwi "mango", the shipped one "kiwi", as in the existing tables):

| scan | item | automatic, existing table | automatic, rehearsal 2 | masks-first, existing table | masks-first, rehearsal 2 |
|---|---|---|---|---|---|
| plate scan | sweet potato | 262.153 | 262.153 | 259.467 | 259.467 |
| plate scan | kiwi | 101.668 | 101.668 | 100.630 | 100.630 |
| towel scan | sweet potato | 224.314 | 224.314 | 249.174 | 249.174 |
| towel scan | kiwi | 78.566 | 78.566 | 90.263 | 90.263 |

All four combinations (frozen / shipped x automatic / masks-first) PASS: maximum difference 0.000000 mL; names, masses and kcal equal. The reference kcal of the two items (`realsession_kcal` at the explicit level) equals the sealed `real_table` to 1e-9 (57.95 and 232.20 kcal).

**GPU type and the masks-first order (rehearsal 1).** Rehearsal 1 ran its SAM 3 pass on an RTX PRO 6000 Blackwell; the committed real tables come from an H200 run. The automatic order reproduced the four volumes to 6 decimals anyway, the masks-first order moved them by 0.004-0.19 mL (at most 0.07 %). Cause, measured (`results/realready/rehearsal2/dump_compare.txt`, `scripts/real_session/dump_compare.py`, prompts matched by name): the RTX dump differs from the dump behind the committed tables in 1821 of 4088 (frame, prompt) cells (50 of them in the number of detections; the 8B namer also returned its two names in the other order), the dump of rehearsal 2 (H200) in only 30 cells (2 in the number of detections, at most 69 mask pixels in a cell) and rehearsal 2 reproduces all four volumes in both orders to 6 decimals. The masks-first step is deterministic given the masks: re-running it on the ORIGINAL masks (job 35734790, `results/realready/rehearsal2/mrepro/`) reproduces the committed `results/famm/real/m` result files at full precision. Consequence for the session: SAM 3 output depends on the GPU type, so the real session's numbers are reproducible on the same GPU type and move by a fraction of a percent on another one in the masks-first order; the chain does not pin a GPU type (a pin would lengthen the queue); `gpu_markers.txt` of every fetch records which type each shard ran on.

**The adapter** (section 5): 8 of 8 result files of rehearsal 2 are read identically by the sealed and the corrected adapter (`adapter_check.md`); the four defects are on failure paths and are shown by tests.

**Arm labels.** `ARM_SPEC` maps FROZEN1 and SEG to one chain and CAP and BASE to another; the rehearsal ran the guided scan under FROZEN1 / CAP and the free scan under SEG / BASE. The same inputs were re-run under the swapped arms (job 35735660 on a copy of the automatic root: guided scan under SEG / BASE, free scan under FROZEN1 / CAP; `results/realready/rehearsal2/armcheck/`): names, volumes and masses are identical in 4 of 4 cells, only wall-clock fields differ. So which arm label a scan is read under changes nothing but the label.

**Restart** (`results/realready/rehearsal2/restart_test.md`). The CAP and BASE cells of both roots were deleted and the chain submitted again with a newer commit (`--force-step submit`): only those four cells were recomputed (207-356 s per cell), FROZEN1 and SEG files stayed byte-identical, the recomputed lift files and 503 saved mask files are byte-identical, the result files differ only in wall-clock fields, the tables and `SUMMARY.md` are identical; the five GPU jobs only looked for work (4-24 s each after 2-3 min in the queue), 21 min in all.

**Found and fixed by the rehearsal (all in new files, none sealed):** (1) the sealed adapter's failure-path defects (section 5); (2) the upload link and the real data volume (section 8: 0.88 MB per frame, 0.75 MB/s); (3) the login node's NFS cache hid a `fetch/DONE` written 18 s before the check, so the waiter called a finished chain unfinished: the marker is now looked for again (`test_a_done_marker_that_shows_up_late_is_waited_for`); (4) a CPU-stage time limit of 3 x the estimate was too tight against the node-to-node spread seen in the scale test (a stage ran 1.8 x slower than the sum of its cells measured elsewhere): 4 x and at least 2 h now; (5) a hand-edited script under a running instance corrupts it (bash reads scripts while running): edits go through a temporary file and `mv`.

**Tests.** `pipeline/tests/test_realsession_{driver,kcal,run_session}.py`: 60 tests (45 + 5 + 10; the driver tests include the adapter against the sealed one on the real run files, the plan, the mode swap, the parity of `score_combo` with `realsession_bands.main` byte for byte, the collector, the cost fit and the projection; the run_session tests drive the whole script against a fake cluster: sheet errors, early upload, both gates, order of the chain, restart, sheet change after submission, finished-chain fetch and score, late DONE marker); together with the sealed-file tests (`test_realsession_{sheet,score,bands}.py`, 60) and the coverage reader tests (3): 123 passed. App: 29 SwiftPM tests, 0 failures (`results/realready/coverage_core_tests.txt`).

## 8. What it costs: measured on the rehearsal, projected for 56 scans, and what sets the turnaround

All numbers are generated by `scripts/real_session/rehearsal_report.py` from files of the rehearsal and are in `results/realready/rehearsal2/COSTS.md` (cost model fitted: `results/realsession/cost_model.json`, which `run_session.sh` loads for its plan). The scale tests and the whole-chain test are cluster jobs `rs_scale` (35734540-42, 35734995-99) and `rs_scalefull` (35735149-51).

**Data and link (the finding that sets the turnaround).** A frame is 0.88 MB on disk (RGB JPEG, depth float32, confidence), 15 frames per second: a guided scan of 60-90 s is 0.8-1.2 GB, a free scan of 20-40 s 0.26-0.5 GB, the session **36-57 GB (46 GB nominal), not the 25-35 GB** an earlier version of `docs/REAL_SESSION.md` said (corrected there). Link from this machine to the cluster, one rsync stream: **0.56 MiB/s with `rsync -a`, 0.70-0.73 MiB/s (0.75 MB/s, 2.7 GB per hour) with `rsync -az --skip-compress=jpg`**, which the script uses (zlib on the depth and confidence files, none on the JPEGs); the download is about 3.3 MB/s. At 0.75 MB/s the 46 GB take **17.2 h**. Several parallel streams are refused by the cluster, so there is no way to add bandwidth; only a faster path helps (a different network, or an `rsync -az` from the Mac with its own login; the Mac was not available, so its rate is not measured).

**Per scan (rehearsal 2: 292 and 207 frames, one thread per CPU cell on a day-partition node, one scan per GPU job).**

| stage | plate scan (292 frames) | towel scan (207 frames) |
|---|---|---|
| prep (CPU) | 163 s | 93 s |
| GPU a: 8B namer + SAM 3 dump | 7 s + 144 s (H200: 0.49-0.53 s per frame; RTX PRO 6000 Blackwell 0.37-0.42) | 4 s + 110 s |
| lift-a + bundle (CPU) | 237 s + 42 s | 171 s + 31 s |
| GPU b: pass-B dump (A5 per job: fixed) | 31 s | 27 s |
| run, automatic order (CPU) | FROZEN1 634 s, CAP 289 s | SEG 290 s, BASE 208 s |
| run, masks-first order (CPU) | FROZEN1 321 s, CAP 278 s | SEG 306 s, BASE 296 s |

A GPU job also has a fixed part: about 200 s (stage a: vLLM server start, model load) and 190 s (stage b); a kcal-fallback job that finds nothing to price takes 5 s, one that starts the server took 127 s. GPU seconds of the two rehearsal chains: 2396 s = 0.67 GPU-h (0.31 GPU-h for rehearsal 2: five GPU jobs, 1114 s); the whole track so far, with the restart test: 0.68 GPU-h of the 4 allowed. Queue waits, Eligible to Start after the previous stage ended: GPU jobs 121 s on average (n = 10, longest 240 s), CPU jobs 43 s (n = 20, longest 215 s); the GPU partitions were busy with other users' jobs (the kcal-fallback job of rehearsal 2 waited 4 min).

**Scale test (CPU stages on long scans; the only thing that could break the one chain at 900-1350 frames).** Pseudo-scans of k x 292 frames (the plate scan's frames repeated, its SAM 3 dump replayed, `eval.realsession_scaletest`), same environment as the real stages (one thread, 2 CPUs, 32 GB). Single cell, seconds and peak memory: CAP 280 / 377 / 461 / 573 s and 3.1 / 5.3 / 7.5 / 9.2 GB at 292 / 584 / 876 / 1168 frames; FROZEN1 516 / 704 / 742 / 878 s and 6.0 / 12.6 / 18.6 / 24.5 GB. Time is a large fixed part plus a small slope (CAP: 182 s + 0.33 s per frame; FROZEN1: 428 s + 0.39 s per frame), **memory grows 21 MB per frame** (FROZEN1 cell; 29 GB at 1350 frames). The whole stage as the chain runs it (both pipelines of a scan in one process): run (automatic) 865 / 1082 / 2616 s at k = 1 / 2 / 4, run (masks-first) 610 / 737 / 1275 s, prep 171 / 210 / 250 s, lift-a 285 / 437 / 811 s, bundle 43-53 s. **The k = 4 stage took 1.8 x the sum of its two cells measured separately** (1450 s) on a node whose memory was 86 % allocated: the same code on another node, another time, varies by 1.2-1.9 x (all nodes are the same CPU generation; the spread is load). The projection uses the whole-stage fits, i.e. the slow end. No cell comes near the 3600-s per-cell limit of the frozen runner (`frozen_config.SCENE_LIMIT_S["cpu"]`): the largest whole stage, two cells at 1168 frames on the slow node, took 2616 s. Consequences built into the plan: Slurm time limit of a CPU stage = 4 x the estimate and at least 2 h (2.2-3.3 h for the session sizes below), memory request = 1.5 x 21 MB per frame x the largest scan (32-43 GB), both from `results/realsession/cost_model.json`.

**Projection for the session (41 guided + 15 free scans; the chain only, from the moment the last scan is on the cluster; 12 GPU jobs = the account's `part_gpu` MaxJobsPerUser).**

| scan lengths (guided / free) | frames per scan | session size | cluster hours, 12 GPU jobs | 4 GPU jobs | 1 GPU job | GPU-hours |
|---|---|---|---|---|---|---|
| short, 60 s / 20 s | 900 / 300 | 36 GB | 2.0 | 3.2 | 8.6 | 8.6 |
| nominal, 75 s / 30 s | 1125 / 450 | 46 GB | 2.4 | 4.0 | 10.9 | 10.7 |
| long, 90 s / 40 s | 1350 / 600 | 57 GB | 2.7 | 4.6 | 13.1 | 12.6 |

Nominal case, stage by stage (12 GPU jobs): prep 4 min, GPU a 41 min, lift-a + bundle 14 min, GPU b 12 min, run (automatic) 41 min, run (masks-first) 20 min, kcal fallback 5 min, collect and fetch 2 min, plus six queue waits of about 1 min: 2.4 h. **The session needs about 10 GPU-hours (8.6-12.6)**, which is more than this track's 4 GPU-hour rehearsal budget and has to be budgeted separately by the owner; SAM 3 on every frame (0.5 s per frame) is 70 % of it, and it is shared by both pipelines (running only the primary pipeline would save the CPU cells of the other one, 35 % of the `run` time if the frozen pipeline is primary and 65 % if the shipped one is, and in the second case also the pass-B dump and A5, about 20 % of the GPU time; the script has no option for it).

**Hours after the last scan until the tables exist** (nominal scans, 12 GPU jobs; upload at 0.75 MB/s, one stream; the day is 6.6 h):

| strategy | uploaded during the day | left after the last scan | hours until the tables |
|---|---|---|---|
| `--stage early-upload` running all day from the first plate, never idle | 16 GB | 30 GB | **13.6** |
| started after each pull from the phone (about a third of the day) | 6 GB | 40 GB | **17.5** |
| nothing uploaded before the end | 0 GB | 46 GB | **19.7** |

**The cluster itself needs about 2.4 h (2.0-2.7); everything else is the copy of the scans.** Tables on the evening of the session day are therefore not possible at this link speed; the next morning is, if the early upload ran all day (and the phone-to-this-machine pulls kept up, `docs/REAL_SESSION_DAY.md` section B). At 10 MB/s the copy would take 1.3 h and the tables would exist about 4 h after the last scan. Running the chain on part of the scans during the day is not supported on purpose: the sheets are fixed when the chain is submitted (exit 9), and the A2 gates would have to be satisfied before the first scan is run through the pipeline.

## 9. What is not verified, limits, and what is to be applied after the sealed analyses

**Not verified (each is a risk on the day, stated so that nobody assumes it was rehearsed):**

1. *A scan from the new app.* The two real scans come from the October iPad build (no guide, no `scanMode`, `guideMode`, `coverage`, no `smooth_depth/`, no `coverage_voxels.bin`). The new folder layout is covered by fixtures only. The upload leaves `smooth_depth/` and `coverage_voxels.bin` out because nothing reads them (`foodscan.loader.Frame.depth(smoothed=False)` is the only call; `blind_workdir` links `smooth_depth/` only when it exists); `meta.json` is copied with its new keys, of which only `scanMode` is read (the frozen chain forces the plated stack on anyway).
2. *Long scans.* The rehearsal had 207 and 292 frames; a guided scan is 900-1350 frames. Scale test (section 8): pseudo-scans of up to 1168 frames (the plate scan's frames repeated, its SAM 3 dump replayed) ran through every CPU stage; the largest whole stage took 2616 s (two cells) on a busy node, no cell is near the 3600-s limit, memory grows 21 MB per frame (25 GB at 1168 frames, 29 GB at 1350). What this does not cover: a real long scan has its own content (more camera motion, the low ring, more frames of the same table), the time per cell varies 1.2-1.9 x with the load of the node, and nothing was run beyond 1168 frames; the plan sizes the Slurm limit (4 x, at least 2 h) and the memory (1.5 x) for the largest scan of the session.
3. *Items that need the LLM kcal fallback.* All four rehearsal items were priced from the table (`realsession_remote needs price` said no, so `rs_kfb` started no server); the code that would run is the sealed `frozen_run price` (run on the DEV set in the sealed chain) plus the cache merge of `rs_gpu.sbatch`, which is unit-tested; the combination was not run on the cluster with an item that needs it.
4. *Control and calibration plates through the cluster.* No empty-plate scan exists; the handling of `naming_failed` and of crashed cells on controls is tested on synthetic files only.
5. *A free-scan primary (SEG / BASE) and two-part sheets* on synthetic data only; the output for a guided primary is pinned to `realsession_bands.main` byte for byte, with and without `parts.csv`.
6. *The link and the GPU queue on the day.* The rates and waits below were measured once, on one afternoon, with the sealed run and other tracks using the same ssh connection and the cluster.
7. *The Mac side.* Nothing Apple-side was compiled (`docs/COVERAGE_UI.md` section 6); the app's tall-object hint is Linux-tested text.

**To be applied after the sealed analyses** (nothing below touches a sealed file now; every item is a change the sealed files need, or a decision of the planner):

1. `realsession_score.py`: `PRIMARY_MARGIN_PCT = 5.0`, fold `apply_bands` / `bands_section` / the two-part functions into `tables` / `write_markdown`, add the `part` column, retire `realsession_bands.py` (already recorded in `REAL_SESSION_PREREG.md` A1 point 2 and A2 point 7).
2. `realsession_score.read_runner_results` and `match_items`: fold in the four corrections of section 5 (error rows, `naming_failed` on a control, unreadable and doubled files, largest item first) and retire `realsession_driver.read_runner_results_real`; read the arms by pipeline and mode as in `docs/REAL_SESSION_A3_DRAFTS.md` (FROZEN1 / SEG, CAP / BASE) and give the sealed scorer a primary-mode argument instead of the mode swap.
3. **Fix `frozen_score.real_table` call order** (section 6): set the matching level explicitly (`matching.set_level("L1b")`) before the first `local_per100g`.
4. `frozen_config.SCENE_LIMIT_S["cpu"]` (3600 s per cell) if the scale test says a real guided scan can exceed it; a time-out is a pipeline failure (CONFIRM_PREREG 8.4) and the session has no second try.
5. The planner's choices that this track only drafted: amendment A3 (`docs/REAL_SESSION_A3_DRAFTS.md`), the two A2 log entries (the program never writes them), `--retry-errors` policy for infrastructure failures, and whether to run only the primary pipeline on the day (section 8: saves 35-65 % of the `run` CPU time; not implemented as an option).


## 10. Commands

```
cd pipeline && python3 -m pytest -q tests/test_realsession_sheet.py tests/test_realsession_score.py tests/test_realsession_bands.py tests/test_coverage_reader.py tests/test_realsession_driver.py tests/test_realsession_kcal.py tests/test_realsession_run_session.py
cd capture-app/CoverageCore && /home/nate/swift-toolchain/usr/bin/swift test -c release -Xswiftc -enable-testing        # 29 tests
# the rehearsal (the two real scans as a one-plate SAMPLE session, guided + free): sheets data/real_session/sample2/{items,scans}.csv
bash scripts/real_session/run_session.sh SAMPLE_SESSION --rehearsal --gpu-shards 2 --commit SHA
python3 -m eval.realsession_driver cost-fit --fetch OUT/fetch --plan OUT/plan/plan.json --out ../results/realsession/cost_model.json
python3 -m eval.realsession_driver project --gpu-jobs 12 --queue-wait-s 180 --upload-gb 46 --upload-mb-s 0.76
```
