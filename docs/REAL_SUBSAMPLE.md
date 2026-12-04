# Frame subsampling for the real session: the step, what it costs in accuracy, what it saves in time (track MAIN/realsub)

Track MAIN/realsub, started 2026-12-04. Code (all NEW files, none of the 810 files of `results/confirm/sealed/SEAL.json`, checked with `scripts/famm_seal_check.py` before every commit; nothing under `pipeline/foodscan/`): `pipeline/eval/realsession_subsample.py` (the step), `pipeline/tests/test_realsession_subsample.py`, the option `--subsample` of `scripts/real_session/run_session.sh`, `scripts/real_session/subsample_measure.sh` and `subsample_report.py` (the measurement). STATUS: `/home/nate/data/foodseg_main/realsub/STATUS.md`. Tables: `results/realsub/`. Plates only (CLAUDE.md scope rule); nothing is registered here.

**Result (added after the measurement, 2026-12-04).** The rule of section 0 selects **ALL FRAMES**: on the two existing real scans the worst deviation of an item volume from the all-frame run is 3.51 % at N = 48, 3.04 % at N = 96 and 6.29 % at N = 128, none below the 1.5 % of the rule (section 2). Subsampling changed no pose-refinement decision and no estimator (0 of 144 item rows). The 17-hour copy therefore remains: the tables would exist 13.5 / 17.4 / 19.6 h after the last scan, against 0.83 to 3.25 h at N = 48 to 128 (section 3). The clause drafted for A3 says `N = all` (section 4; nothing is registered). A real scan of 900-1350 frames has not been run and remains untested (section 5).

## 0. What is fixed BEFORE the measurement (this section was committed before the first cluster job of the track)

**The problem** (`docs/REAL_SESSION_RUN.md` section 8, `docs/REAL_SESSION_DAY.md`): the session's scans are 36-57 GB (guided scans of about 900-1350 frames, 0.88 MB per frame); this machine uploads to the cluster at 0.75 MB/s, so the copy takes about 17 h and the tables exist 14-20 h after the last scan; and a scan of 1000 frames has never been run through the pipeline (a 292-frame scan costs about 33 CPU-minutes). An earlier check on the two existing real scans (`docs/REAL_CHECK.md` section 2.2, table T3, stored masks, the "adopted" base pipeline) found that evenly spaced subsets of 48 or 96 frames reproduce the all-frame volume within about 1 %.

**The step.** Before upload, on this machine, each scan folder is replaced for the purpose of the pipeline by a DERIVED folder of N frames chosen evenly in time over the whole scan, the first and the last frame kept, by a deterministic rule that looks at nothing but the frame timestamps (`frames.jsonl`): target times `t0 + k (t1 - t0) / (N - 1)`, k = 0..N-1, the frame nearest in time to each target (ties: the earlier frame; collisions resolved by moving to the next free frame, which cannot happen on a scan with a steady frame rate and N well below the frame count). A scan with N or fewer frames is kept whole. The full scans are never touched; only the derived folders are uploaded. Why even in TIME: the guided scan is a steep orbit followed by the low ring, in time order; sampling evenly in time keeps the share of every phase of the scan (steep orbit, low ring) in proportion to its duration, so the proportion of low-ring frames of the full scan is kept by construction (to within one frame), without looking at poses, coverage or images, and with no chance to tune the selection to a result.

**Measurement design (all fixed here).**

* Scans: the two existing real scans, `20261017_212836_scan` (292 frames, the plate scan; read as a guided scan, arms FROZEN1 / CAP) and `20261017_213105_scan` (207 frames, the paper-towel scan; read as a free scan, arms SEG / BASE), exactly as in the realready rehearsal (`docs/REAL_SESSION_RUN.md` section 7). Local copy `/home/nate/Thesis/lidarsim_data/real2/`, cluster copy `$P/geom_real/scans`.
* N in {48, 96, 128, all}. For N < all, three phases of the grid: the targets are shifted by phi x one grid step, phi in {0, 1/3, 2/3}, clipped at the end of the scan (phi = 0 is the production rule; phi > 0 exists only to see how much a volume depends on WHICH frames are chosen, as T3 did with four phases). A phase is run only where the grid spacing is at least 1.5 frames (otherwise the phases choose almost the same frames).
* Chain: the session chain unchanged (`scripts/bouchet/rs_chain.sh`, job names `rsub_*`, nice 2000): both pipelines (frozen FROZEN1 / SEG, shipped CAP / BASE) in both stage orders (automatic, masks-first), fully automatic (no stored masks, no oracle names). Every SAM 3 job (passes A and B) is pinned to ONE GPU type, the H200 (the type of the final realready rehearsal, the one whose chain reproduced the committed real tables to 0.000000 mL; SAM 3 output differs between GPU types). The all-frame run of each scan is run again in the same chain, so that the reference and every variant share code, GPU type and day.
* Reference: for every (scan, pipeline, order) the all-frame run of that chain. The deviation of an item is `100 (v - v_all) / v_all` of `volume_pipeline_ml`, items matched by rank of volume in the all-frame run (the two items of each scan differ by a factor of about 2.5); an item missing in a variant counts as a deviation of 100 % (extra items and name changes are reported, not counted). Nothing is compared with the weighed masses, the handbook volumes or any other truth: the analysis does not open `data/demo_truth.json` or any sheet.
* Reported per item: volume, deviation from the all-frame run of the same order (and its spread over phases), whether the pose refinement was accepted, which estimator the gate chose (carve or plane closing) with its noise estimate (`support.carve.sigma_mm`), the names; per scan and N: CPU seconds (every CPU stage, both pipelines, both orders), GPU seconds (SAM 3 passes, 8B namer; the fixed seconds of a GPU job separately) and the upload size in bytes.
* **Recommendation rule (fixed now, applied as written):** the recommended N is the smallest N in {48, 96, 128} whose worst absolute deviation from the all-frame run, taken over the items, the stage orders, the two pipelines, the two scans and the phases, is below 1.5 %; if no N in the list qualifies, the recommendation is "all frames". Nothing else enters: not the truth, not the cost, not a later look at which item deviates. The cost enters only the projection of the turnaround (section 3), which does not change the recommendation.
* Not claimed: this is two scans of 207 and 292 frames. A scan of 1000 frames subsampled to N keeps a smaller share of its frames than anything measured here; section 2.4 expresses N as degrees of azimuth per kept frame so that the reader can see what was and was not covered.

## 1. The step and how the session command uses it

**Code and tests.** `pipeline/eval/realsession_subsample.py` (standard library; numpy only for the descriptive trajectory record), tests `pipeline/tests/test_realsession_subsample.py` (31: the rule, the low-ring share kept by construction with and without dropped frames, determinism, the derived folder byte for byte, idempotence and atomic replacement, a foreign folder never touched, the disk check, the loader reading a derived folder, the CLI) and, for the wiring, `test_realsession_run_session.py` (the `--subsample`, `--allframe-check`, `--only-plates` and clause tests against a fake cluster) and `test_realsession_driver.py` (the `Frame handling` clause, `frame-n`, the plate filter, the per-scan log). `scripts/real_session/subsample_report.py` (20 tests in `test_realsub_report.py`) turns a finished measurement chain into the tables below.

**The rule** (`even_time_v1`, as fixed in section 0): N target times evenly spaced from the first to the last frame timestamp, the nearest frame to each (ties: the earlier one), first and last kept, order kept and collisions moved to the next free position; a scan with N or fewer frames is kept whole; the position is the time when the timestamps are unusable (the record then says `time_axis: position`). Deterministic: the same folder always gives the same frames and the same bytes. **It keeps the proportion of low-ring frames by construction**: the guided scan is a steep orbit followed by the low ring, so each phase is a contiguous stretch of time and even spacing in time gives every stretch its share of the N frames in proportion to its duration (to within one frame; the test builds a scan whose last quarter is the low ring, with and without a 40-frame dropout, and checks the share at N = 48 / 96 / 128 for the production rule and every phase). Nothing in the rule looks at poses, coverage or images. The record `subsample.json` states, as a check and not as an input, the share of frames below 35 deg elevation in the full scan and in the kept frames, the azimuth swept per kept frame and the median angular step between kept frames (the statistic that decides the pipeline's own fusion stride: 2 below 3 deg, else 1).

**The derived folder** is a scan folder of its own: frames renumbered `000000 ...`; `frames.jsonl` holds the kept rows with poses, intrinsics, tracking state and timestamps unchanged (`index` renumbered, the original in `sourceIndex`); `rgb/`, `depth/`, `conf/` of the kept frames, byte for byte; `meta.json` with `savedFrames` = the kept count and a `subsample` block (rule, N, phase, source scan and frame count); the `coverage` summary of the full scan carried over unchanged and marked in that block ("computed there on all source_frames frames; it does not describe the kept frames"); the voxel map of the full scan when there is one (not uploaded, like `smooth_depth/`, which is not copied); and `subsample.json` with the list of the kept frame indices (position, source index, timestamp) and the sha256 of the source `frames.jsonl` and `meta.json`. The source folder is only read (a test hashes it before and after). A folder is written next to its place and renamed, so an interrupted derive never leaves a half folder that looks done; one that already matches is left alone; a folder without the marker file is never replaced; a scan with a frame that has no image or depth is reported and skipped, the others go on.

**In `scripts/real_session/run_session.sh`** (option `--subsample auto|all|N`, default `auto`):

* `auto` reads the registered amendment: a line `Frame handling: N = ...` in the `### A3` section of `docs/REAL_SESSION_PREREG.md` (the clause drafted in `docs/REAL_SESSION_A3_DRAFTS.md`), else all frames (and says so, with the upload time it implies). An explicit value that differs from the registered one is refused (exit 6) except with `--rehearsal`; two different `Frame handling` lines in the amendment make it unregistered, like two pipeline lines.
* Step 1 validates the sheets on the FULL scans (the pre-registered minimum of 96 saved frames, `guideMode`, coverage are properties of the recorded scan, not of N); step 1b derives the valid scans into `--derived-root` (default `SESSION/derived/n<N>`); the plan, the disk check and the upload read the derived folders (so the plan's frame counts, GPU shards, Slurm limits and the upload size are those of what the cluster will get); the upload sends the derived folder with `--delete`, so a changed N cannot leave stale frames on the cluster; the per-scan log shows `frames` (the full scan, with its coverage summary) and `kept`.
* **Free space** is checked before anything is written: a derived folder needs about N/F of the scan (1.1 x its estimated size + 256 MB), the whole session 1.2 x + 1 GB; not enough is exit 3 and nothing is half written. The full scans (36-57 GB) are never copied, moved or modified and stay on this machine or the Mac (they are a thesis deliverable); only the derived folders go to the cluster.
* `--stage early-upload` derives every finished scan folder first, then uploads the derived folders (nothing but the folder name decides, no sheets needed); it can be repeated, a derived folder that is complete and unchanged is neither rebuilt nor sent again.
* `--allframe-check PLATE` is the check the clause prescribes: the scans of that plate at ALL frames through the same chain under the remote id `<id>_allframe_<plate>` and the output folder `out_allframe_<plate>`; it runs part-1 scans through the pipeline, so the A2 and A3 gates apply to it like to the main run (the four full scans can be uploaded during the day with `--stage early-upload`, which needs no gate; the chain is submitted after the A2 entries exist); it is fetched, not scored, and `subsample_report.py check` puts it next to the main run (per scan, pipeline, stage order and item: volume, deviation, refinement decision, estimator, noise estimate, names). `--only-plates P01,P02` is the plate filter it uses.

## 2. The measurement (2026-12-04; every number below is in a file of `results/realsub/`, written by `python3 scripts/real_session/subsample_report.py measure --work /home/nate/data/foodseg_main/realsub/measure --out results/realsub`)

### 2.1 What ran, and the checks made before the tables were believed

**What ran.** Session `realsub_m1` on Bouchet, code commit 19884d4f (`$S/realready/code_19884d4f`), the chain of section 0 unchanged: jobs `rsub_*` 35743909 to 35743919 (prep; SAM 3 pass A on two jobs; mid; SAM 3 pass B on two jobs; run; mprep; masks-first run; kcal fallback; collect), submitted 15:59 CST, finished 17:04 CST: 65 minutes of wall clock for the whole chain, queue waits included. 20 scans: the two real scans at all frames (292 and 207 frames) and 18 derived folders (N = 48 / 96 / 128, three grid phases, two scans; derived on the cluster by job 35743538, 4950 files equal to the locally derived ones byte for byte), each through both pipelines in both stage orders: 80 result cells, 144 item rows.

**(a) Completeness.** All 80 cells exist with status `ok` and no error row; `fetch/stage_status.json` has `first_missing_frozen` and `first_missing_shipped` null for all 20 scans; the rule counted 0 missing items. One bookkeeping error in the report script was found on the way and corrected: its first run flagged 8 of the 20 scans "incomplete" in `cost.md` because they have no SAM 3 pass-B timing row. Pass B only runs for a scan whose A5 names include a prompt that pass A did not already dump (`pipeline/eval/frozen_gpu.py`, `stage_dumpb`, which skips the scan when nothing is new); exactly those 8 variants are the ones in which the frozen pipeline's A5 named the second item "kiwi" instead of "mango" (section 2.3), a name pass A evidently already held, so there was nothing new for pass B and no row exists. Both stage-b job logs contain no `FAIL` line (`grep -c FAIL` prints 0 for each) and together 12 `dumpb` lines, one for each scan that needed pass B. The script now records `pass B: timed / not needed` (a missing row for a scan without stage status stays a gap; tested) and the tables were regenerated. The rule's code path (`deviation_rows`, `apply_rule`) was not changed (the item rows only gained the all-frame refinement gain) and `recommendation.json` is identical before and after. Two descriptive tables were added in the same revision, after the first look at the results: the spread over the grid phases (`deviation.md` section 1b) and the overlap of the phases (`phase_overlap.md`).

**(b) The all-frame runs reproduce rehearsal 2 (H200), with one exception.** `python3 -m eval.realsession_driver reproduce` (the four item measurements of both pipelines in both orders against the committed real tables and rehearsal 2): the automatic order reproduces to 0.000000 mL for both scans and both pipelines, and so does the masks-first order of scan 212836. The masks-first order of scan 213105 does not: sweet potato 249.174 mL against 249.174 (difference 0.000383 mL), kiwi 90.263 mL against 90.274 (0.011116 mL), in both pipelines, 0.012 % at most. The expected difference was 0.000000 mL (the command exits 1 because of it). This is a finding and not a reason to change anything: it is about 100 times smaller than the rule's limit. Its cause was not investigated; two untested candidates are the SAM 3 masks (on the same GPU type they are not bit-identical between chains: the H200 re-run of rehearsal 2 differed from the original in 30 of 4088 (frame, prompt) cells, `results/realready/rehearsal2/dump_compare.txt`) and node-dependent floating point in the masks-first refinement of that scan.

**(c) The GPU pin held where it matters.** All four SAM 3 jobs (`rsub_gpu_a` 35743910 and 35743911, `rsub_gpu_b` 35743913 and 35743914) print `NVIDIA H200, 143771 MiB` (`fetch/gpu_markers.txt`). The one unpinned GPU job, the kcal-fallback pricing job `rsub_kfb` (35743918), ran on an H100 for 5 s and found nothing to price; it does no SAM 3 work.

**(d) GPU budget.** GPU jobs of the chain: 5, 2325 s = 0.65 GPU-h. Types: gpu_h100, gpu_h200. The budget of this track is 3 GPU-h; the table of jobs is in `results/realsub/cost.md`.

### 2.2 Deviation from the all-frame run (the rule's quantity)

The deviation of an item is `100 (v - v_all) / v_all` of `volume_pipeline_ml`, items matched by rank of volume, `v_all` from the all-frame run of the same chain, pipeline and stage order (section 0). Full tables: `results/realsub/deviation.md`; one row per item and variant: `results/realsub/items.csv`.

**Table 1: worst absolute deviation, %** (48 cells per N = 2 items x 2 scans x 3 phases x 2 orders x 2 pipelines):

| N | automatic, frozen | automatic, shipped | masks-first, frozen | masks-first, shipped | worst over all | cells | missing items | qualifies (< 1.5 %) |
|---|---|---|---|---|---|---|---|---|
| 48 | 2.67 | 2.67 | 3.51 | 3.51 | 3.51 | 48 | 0 | no |
| 96 | 1.56 | 1.56 | 3.04 | 3.04 | 3.04 | 48 | 0 | no |
| 128 | 6.29 | 6.29 | 2.97 | 2.97 | 6.29 | 48 | 0 | no |

Largest deviation at each N: N = 48: 3.51 % (212836, n048_p2, shipped, masks-first, item 2 = kiwi, -3.51 %); N = 96: 3.04 % (212836, n096_p2, shipped, masks-first, item 1 = sweet potato, +3.04 %); N = 128: 6.29 % (213105, n128_p2, shipped, automatic, item 2 = kiwi, +6.29 %). **No N is below 1.5 %.** In this measurement the frozen and the shipped pipeline give the same item volume in every matched cell (72 of 72, largest difference 0.000000 mL; they differ in the names of the second item, section 2.3), so the 48 cells per N hold 24 distinct deviations, each counted twice.

**Table 2: the spread over the three grid phases** (descriptive; the rule does not read it). Per N and stage order: the worst deviation within each phase, the spread of those three numbers, and, over the 12 distinct cells of the row (2 scans x 2 items x 3 phases), how many are at or above 1.5 % and their median:

| N | stage order | worst, phase 0 | worst, phase 1 | worst, phase 2 | spread over the phases (max - min) | distinct cells | cells >= 1.5 % | median abs dev % |
|---|---|---|---|---|---|---|---|---|
| 48 | automatic | 2.66 | 2.38 | 2.67 | 0.29 | 12 | 6 | 1.63 |
| 48 | masks-first | 1.40 | 1.65 | 3.51 | 2.11 | 12 | 2 | 0.60 |
| 96 | automatic | 1.56 | 1.56 | 1.28 | 0.28 | 12 | 2 | 0.48 |
| 96 | masks-first | 0.88 | 2.52 | 3.04 | 2.16 | 12 | 3 | 0.67 |
| 128 | automatic | 1.49 | 4.66 | 6.29 | 4.80 | 12 | 3 | 1.18 |
| 128 | masks-first | 2.16 | 1.95 | 2.97 | 1.02 | 12 | 4 | 1.02 |

How much the three phases of one (scan, N) share (`results/realsub/phase_overlap.md`):

| scan | N | phases | kept per phase | Jaccard (mean over pairs) | in every phase | distinct frames over the phases |
|---|---|---|---|---|---|---|
| 212836 | 48 | 3 | 48 | 0.01 | 1 | 142 |
| 212836 | 96 | 3 | 96 | 0.01 | 1 | 286 |
| 212836 | 128 | 3 | 128 | 0.14 | 1 | 292 |
| 213105 | 48 | 3 | 48 | 0.01 | 1 | 142 |
| 213105 | 96 | 3 | 96 | 0.17 | 1 | 207 |
| 213105 | 128 | 3 | 128 | 0.30 | 1 | 207 |

Reading (descriptive; the rule of section 0 is applied in section 4 as written). (i) The worst cell is not monotone in N: in the automatic order it is 2.67 / 1.56 / 6.29 % at N = 48 / 96 / 128, so more kept frames do not by themselves give a smaller worst deviation; which frames are kept matters as much as how many (the phases share almost no frames at N = 48 and 96 on the plate scan, Jaccard 0.01). (ii) In three of the six (N, order) rows the worst values of the three phases differ by 2 points or more (2.11, 2.16 and 4.80): the worst phase is one draw from a wide distribution and three phases are a small sample of it. (iii) At N = 48 in the automatic order the three phases agree with each other (worst 2.66 / 2.38 / 2.67 %) while 6 of the 12 distinct cells are at 1.5 % or more (median 1.63 %); for two items every phase deviates in the same direction (towel scan kiwi +1.87 to +2.66 %, plate scan kiwi -2.67 to -0.40 %, Table 3). (iv) The pipeline's own fusion stride switches from 2 to 1 when the median angular step between its frames is 3 deg or more (section 1): the plate scan at N = 48 (median step 4.75 to 5.13 deg, `cost.md`) is the only variant above it; every other variant (0.59 to 2.66 deg) and the all-frame runs (their frames are closer together than those of any subset) are below it. The N = 48 comparison on the plate scan therefore includes a change of stride; whether this matters was not tested.

**Table 3: per scan and item, mean [min, max] over the phases of the deviation, %** (the frozen and shipped columns are equal because the volumes are):

| scan | item (all-frame name) | N | phases | automatic, frozen | automatic, shipped | masks-first, frozen | masks-first, shipped |
|---|---|---|---|---|---|---|---|
| 212836 | 1: sweet potato | 48 | 3 | -0.49 [-2.64, +0.70] | -0.49 [-2.64, +0.70] | +0.16 [-1.12, +1.65] | +0.16 [-1.12, +1.65] |
| 212836 | 1: sweet potato | 96 | 3 | +0.30 [-1.56, +1.56] | +0.30 [-1.56, +1.56] | +1.56 [-0.88, +3.04] | +1.56 [-0.88, +3.04] |
| 212836 | 1: sweet potato | 128 | 3 | +1.48 [+0.42, +2.67] | +1.48 [+0.42, +2.67] | +1.93 [+1.20, +2.97] | +1.93 [+1.20, +2.97] |
| 212836 | 2: kiwi | 48 | 3 | -1.49 [-2.67, -0.40] | -1.49 [-2.67, -0.40] | -1.67 [-3.51, -0.11] | -1.67 [-3.51, -0.11] |
| 212836 | 2: kiwi | 96 | 3 | +0.17 [-0.42, +0.84] | +0.17 [-0.42, +0.84] | +0.45 [+0.01, +0.70] | +0.45 [+0.01, +0.70] |
| 212836 | 2: kiwi | 128 | 3 | +0.30 [-1.49, +1.37] | +0.30 [-1.49, +1.37] | +0.32 [-2.16, +1.95] | +0.32 [-2.16, +1.95] |
| 213105 | 1: sweet potato | 48 | 3 | +0.35 [-0.98, +1.94] | +0.35 [-0.98, +1.94] | -0.22 [-0.35, -0.07] | -0.22 [-0.35, -0.07] |
| 213105 | 1: sweet potato | 96 | 3 | -0.08 [-0.30, +0.29] | -0.08 [-0.30, +0.29] | -0.32 [-0.70, +0.05] | -0.32 [-0.70, +0.05] |
| 213105 | 1: sweet potato | 128 | 3 | +0.15 [-0.06, +0.26] | +0.15 [-0.06, +0.26] | -0.42 [-0.83, +0.07] | -0.42 [-0.83, +0.07] |
| 213105 | 2: kiwi | 48 | 3 | +2.30 [+1.87, +2.66] | +2.30 [+1.87, +2.66] | +0.77 [+0.15, +1.29] | +0.77 [+0.15, +1.29] |
| 213105 | 2: kiwi | 96 | 3 | +0.64 [+0.11, +1.28] | +0.64 [+0.11, +1.28] | -0.82 [-1.85, +0.01] | -0.82 [-1.85, +0.01] |
| 213105 | 2: kiwi | 128 | 3 | +3.64 [-0.02, +6.29] | +3.64 [-0.02, +6.29] | -0.72 [-0.86, -0.48] | -0.72 [-0.86, -0.48] |

**Table 4: comparison with table T3 of `docs/REAL_CHECK.md`** (stored masks, oracle names, the adopted base pipeline; mean over four grid phases of the deviation from the all-frame run). Here: mean over the three phases of the fully automatic chain; T3 has no stage orders or pipelines, the frozen pipeline in the automatic order is the nearest counterpart.

| scan | item | N | T3 mean dev % | frozen, automatic (mean over phases) % | shipped, automatic % | frozen, masks-first % | shipped, masks-first % |
|---|---|---|---|---|---|---|---|
| 212836 | sweet potato | 48 | +1.1 | -0.49 | -0.49 | +0.16 | +0.16 |
| 212836 | sweet potato | 96 | +1.9 | +0.30 | +0.30 | +1.56 | +1.56 |
| 212836 | kiwi | 48 | +1.4 | -1.49 | -1.49 | -1.67 | -1.67 |
| 212836 | kiwi | 96 | +1.9 | +0.17 | +0.17 | +0.45 | +0.45 |
| 213105 | sweet potato | 48 | +0.0 | +0.35 | +0.35 | -0.22 | -0.22 |
| 213105 | sweet potato | 96 | -0.3 | -0.08 | -0.08 | -0.32 | -0.32 |
| 213105 | kiwi | 48 | +0.5 | +2.30 | +2.30 | +0.77 | +0.77 |
| 213105 | kiwi | 96 | -0.3 | +0.64 | +0.64 | -0.82 | -0.82 |

T3 reported the deviation of the MEAN over the phases: at most 1.9 % at N = 48 and 96. The same statistic here is at most 2.30 % at N = 48, 1.56 % at N = 96 and 3.64 % at N = 128 (the sentence after the per-scan table of `deviation.md`). The two agree in size and not in detail: the largest difference between the T3 mean and the frozen-automatic mean of the same item and N is 2.9 points (212836 kiwi at N = 48: T3 +1.4 against -1.49). The rule reads single phases (the worst over items, orders, pipelines, scans and phases, fixed in section 0), which is stricter than T3's statistic: the "within about 1 %" of section 0 came from the mean over phases of stored-mask runs and does not carry over to single phases of the automatic chain (3.04 to 3.51 % at N = 48 and 96).

### 2.3 Pose refinement, estimator and names (does subsampling change what the pipeline decides?)

| scan | order | all-frame run: refinement (gain), estimator (noise estimate mm) | 9 variants: refinement | gain | estimator | noise estimate mm |
|---|---|---|---|---|---|---|
| 212836 | automatic | accepted (0.53), carve (2.25) | accepted; refinement and estimator as in the all-frame run in 9 of 9 | 0.51-0.56 | carve | 2.17-2.43 |
| 212836 | masks-first | accepted (0.53), carve (2.30) | accepted; refinement and estimator as in the all-frame run in 9 of 9 | 0.51-0.56 | carve | 2.18-2.49 |
| 213105 | automatic | refused (0.27), carve (4.39) | refused; refinement and estimator as in the all-frame run in 9 of 9 | 0.26-0.29 | carve | 4.34-4.60 |
| 213105 | masks-first | accepted (0.27), carve (4.50) | accepted; refinement and estimator as in the all-frame run in 9 of 9 | 0.26-0.30 | carve | 4.35-4.63 |

**No variant flipped the refinement decision or the estimator against its all-frame run** (0 of 144 item rows for each of the two). The towel scan in the automatic order, which the all-frame run refuses by a margin of 0.03 (gain 0.27 against the 0.30 of the accept test; `docs/REAL_SESSION_A3_DRAFTS.md`, row "the two existing real scans"), is refused in all nine variants too; the largest gain among them is 0.29 (3 variants), still below 0.30. So the flip that the hand-off named as the likely source of a large deviation did not occur. The cell with the largest deviation at N = 128 (towel scan, kiwi, automatic order: -0.02 / +4.66 / +6.29 % over the three phases) does lie in the combination whose refinement is refused in every run, the all-frame run included (poses unrefined; noise estimate 4.4 mm against 2.2 to 2.5 mm on the plate scan); for the same item the masks-first order, with the refinement accepted, deviates by -0.86 to -0.48 % at N = 128. One scan, one item, three phases: an observation, not a mechanism. The worst cells at N = 48 and 96 are on the plate scan in the masks-first order (refinement accepted in all runs).

**Names.** 16 of 144 item rows differ in name from the all-frame run, all of them the second item in the frozen pipeline, which names it "mango" in the all-frame run (it is a kiwi; the shipped pipeline says "kiwi" in all 72 of its rows) and named it "kiwi" in 8 of the 18 variants, in both stage orders (plate scan N = 48 phase 0; towel scan N = 48 phases 0-2, N = 96 phases 0-1, N = 128 phases 0-1). The first item (sweet potato) has the same name in all 144 rows. A name does not enter the volume (the frozen and shipped volumes are equal) but it enters mass and kcal through the density and energy of the named food; the kcal consequence was not measured here, and the kcal-fallback stage found nothing to price.

### 2.4 N as degrees of azimuth per kept frame: what the two real scans covered

The same N is a different spacing on a different scan: a scan of F frames kept down to N has about (azimuth swept) / (N - 1) degrees between kept frames, whatever F is. Table (`results/realsub/scaling.md` section 3):

| N | scan 212836 measured, deg per kept frame | scan 213105 measured, deg per kept frame | session guided scan (720 deg), deg | session free scan (360 deg), deg | guided spacing against the measured range | same spacing on scan 212836 = N | same spacing on scan 213105 = N |
|---|---|---|---|---|---|---|---|
| 48 | 8.01 | 4.53 | 15.32 | 7.66 | COARSER than any measured | 26 | 15 |
| 96 | 3.96 | 2.24 | 7.58 | 3.79 | inside | 51 | 29 |
| 128 | 2.96 | 1.68 | 5.67 | 2.83 | inside | 67 | 39 |

Measured here: 1.7 to 8.0 deg per kept frame (the plate scan sweeps 376 deg, the towel scan 213 deg). A guided session scan is a steep orbit and a low ring, about 720 deg by the protocol (`docs/REAL_SESSION.md` section 2; NOT a measurement, nobody has recorded a guided scan), so N = 48 on it would be 15.3 deg per kept frame, COARSER than anything measured, N = 96 7.6 deg (inside the measured range, at its coarse end) and N = 128 5.7 deg. The same spacing on the plate scan would be N = 26 / 51 / 67 and on the towel scan N = 15 / 29 / 39. Under the answer of the rule (section 4) this table is background; it is what a registered N would have to be read against.

### 2.5 Cost per scan: CPU seconds, GPU seconds and upload size at each N

Mean over the three phases (min - max), from the chain's own logs (`results/realsub/cost.md`, `cost_rows.csv`; CPU seconds = prep + lift-a + bundle + the run and masks-first run cells of both pipelines, one thread on a day-partition node; GPU seconds = 8B namer + SAM 3 pass A + pass B, without the fixed seconds of a GPU job; upload = bytes of the folder that is sent). The percent columns are against the all-frame run of the same scan (one run each):

| scan | N | frames | upload MB | CPU s, mean (min - max) | GPU s, mean (min - max) | upload, % of all frames | CPU, % | GPU, % |
|---|---|---|---|---|---|---|---|---|
| 212836 | 48 | 48 | 43.1 | 880 (855 - 896) | 29 (26 - 30) | 17 | 47 | 15 |
| 212836 | 96 | 96 | 85.9 | 1390 (1350 - 1450) | 60 (60 - 60) | 33 | 74 | 32 |
| 212836 | 128 | 128 | 114.4 | 1454 (1429 - 1478) | 86 (82 - 87) | 44 | 77 | 45 |
| 212836 | all | 292 | 261.0 | 1890 (1890 - 1890) | 192 (192 - 192) | 100 | 100 | 100 |
| 213105 | 48 | 48 | 41.0 | 680 (629 - 740) | 26 (25 - 26) | 23 | 50 | 18 |
| 213105 | 96 | 96 | 82.1 | 1074 (1011 - 1110) | 53 (49 - 60) | 46 | 79 | 37 |
| 213105 | 128 | 128 | 109.4 | 1136 (1089 - 1190) | 70 (66 - 77) | 62 | 83 | 49 |
| 213105 | all | 207 | 177.0 | 1365 (1365 - 1365) | 143 (143 - 143) | 100 | 100 | 100 |

The CPU saving is far from proportional: a scan costs about 685 CPU seconds before any frame is counted (sum of the fixed parts of the seven CPU stages in the fit of `cost.md`; the sum of the per-frame slopes is 4.41 s per frame), so N = 96 takes 74-79 % of the CPU seconds of the all-frame run on the two scans, N = 128 77-83 % and N = 48 47-50 %. GPU seconds follow the frames more closely (15-18 / 32-37 / 45-49 % at N = 48 / 96 / 128) because SAM 3 time is per frame, and the upload is proportional to the frames (17-23 / 33-46 / 44-62 %). The three phases of one (scan, N) differ by up to 16 % of their mean in CPU seconds and up to 21 % in GPU seconds (the pass-B row is present in some and absent in others); the earlier realready measurement found the same code on another node and at another time to vary by 1.2 to 1.9 x (`docs/REAL_SESSION_RUN.md` section 8), which these replicates, all from one afternoon on nodes of one generation, do not show.

**Upload over the real link** (`results/realsub/upload_test.md`: `run_session.sh --stage early-upload --subsample N` on the two real scans, one stream, `rsync -az --skip-compress=jpg`):

| N | scan | MiB | s | MiB/s |
|---|---|---|---|---|
| 48 | 20261017_212836_scan | 41 | 65 | 0.63 |
| 48 | 20261017_213105_scan | 39 | 51 | 0.76 |
| 96 | 20261017_212836_scan | 81 | 109 | 0.74 |
| 96 | 20261017_213105_scan | 78 | 141 | 0.55 |
| 128 | 20261017_212836_scan | 108 | 162 | 0.67 |
| 128 | 20261017_213105_scan | 104 | 153 | 0.68 |

The transfers ran at 0.55 to 0.76 MiB/s. All 6 transfers: 451 MiB in 681 s = 0.66 MiB/s = 0.69 MB/s (track MAIN/realready measured 0.70-0.73 MiB/s = 0.75 MB/s for the full scans). This is about 8 % below the 0.75 MB/s measured on the full scans, on a connection that also carried this track's own queue checks; the projections below use 0.75 MB/s.

## 3. Scaling: a scan of 1000 frames, and the 56-scan session at each N

**A real scan of 900-1350 frames was not run through the pipeline, subsampled or not, and remains untested until the app is built and a guided scan is recorded.** The costs of N-frame scans are measured (section 2.5); the cost of a 1000-frame scan in full is an extrapolation by two models that disagree (`results/realsub/scaling.md`).

**One scan of 1000 frames** (CPU minutes = the seven CPU stages, one thread; marginal GPU seconds = SAM 3 passes and namer, a GPU job also has about 506 s of fixed start-up):

| case | frames processed | CPU min | GPU s | upload MB | upload min |
|---|---|---|---|---|---|
| full, this chain's fit | 1000 | 84.9 | 637 | 876 | 19 |
| full, realready scale-test model | 1000 | 71.7 | 631 | 876 | 19 |
| subsampled to N = 48 (this chain's fit) | 48 | 14.9 | 32 | 42 | 1 |
| subsampled to N = 96 (this chain's fit) | 96 | 18.5 | 63 | 84 | 2 |
| subsampled to N = 128 (this chain's fit) | 128 | 20.8 | 83 | 112 | 2 |

The two models for the full scan differ by 18 % in CPU minutes (84.9 against 71.7): this chain's affine fit is made on scans of at most 292 frames, the realready scale test's model on pseudo-scans (frames repeated, SAM 3 dump replayed) of up to 1168 frames. The rows of N lie inside the measured range of this chain.

**The 56-scan session** (41 guided scans of 1125 frames and 15 free scans of 450 frames, the nominal case of `docs/REAL_SESSION_RUN.md` section 8; 12 concurrent GPU jobs; 0.876 MB per frame measured on the derived folders; 0.75 MB/s; a scan with fewer than N frames is kept whole). Hours from "the last scan is on this machine" to "the tables exist" under the three upload strategies of that document:

| N | session upload GB | cluster hours (chain only) | GPU hours | tables after the last scan, h: early upload from the first plate, never idle | tables after the last scan, h: early upload only after each pull (about a third of the day) | tables after the last scan, h: no early upload |
|---|---|---|---|---|---|---|
| 48 | 2.35 | 0.77 | 2.19 | 0.83 | 0.83 | 1.64 |
| 96 | 4.71 | 0.86 | 2.66 | 0.98 | 0.98 | 2.6 |
| 128 | 6.28 | 0.93 | 2.98 | 1.1 | 1.1 | 3.25 |
| all | 46.3 | 2.43 | 10.66 | 13.48 | 17.38 | 19.58 |

The row "all" uses the realready cost model, as section 8 of `docs/REAL_SESSION_RUN.md` does (46 GB, 2.4 h, 13.6 / 17.5 / 19.7 h there at 0.8777 MB per frame, 13.5 / 17.4 / 19.6 h here at 0.876); the rows of N use this chain's fit. With the plan's own rule for the number of GPU jobs (about 45 minutes of SAM 3 per job, at least one per mode) instead of 12:

| N | GPU jobs (plan rule) | cluster hours | GPU hours | 12 GPU jobs: cluster hours | GPU hours |
|---|---|---|---|---|---|
| 48 | 2 | 0.97 | 0.78 | 0.77 | 2.19 |
| 96 | 2 | 1.27 | 1.26 | 0.86 | 2.66 |
| 128 | 2 | 1.47 | 1.57 | 0.93 | 2.98 |
| all | 12 | 2.43 | 10.66 | 2.43 | 10.66 |

Upload behind each strategy (the leftover after the last scan cannot go below the four scans of the last plate):

| N | early upload from the first plate, never idle | early upload only after each pull (about a third of the day) | no early upload |
|---|---|---|---|
| 48 | 0.17 GB left, 0.06 h | 0.17 GB left, 0.06 h | 2.35 GB left, 0.87 h |
| 96 | 0.34 GB left, 0.12 h | 0.34 GB left, 0.12 h | 4.71 GB left, 1.74 h |
| 128 | 0.45 GB left, 0.17 h | 0.45 GB left, 0.17 h | 6.28 GB left, 2.32 h |
| all | 29.83 GB left, 11.05 h | 40.36 GB left, 14.95 h | 46.3 GB left, 17.15 h |

Reading. (i) The cluster is not what sets the turnaround: the chain needs 0.86 h at N = 96 against 2.43 h for all frames; the copy is: 46.3 GB at 0.75 MB/s is 17.2 h, 4.7 GB is 1.7 h. (ii) The tables would exist 0.83 to 1.10 h after the last scan with the early upload running all day (1.64 to 3.25 h with no early upload) at N = 48 to 128, against 13.48 / 17.38 / 19.58 h for all frames. **The answer of the rule (all frames, section 4) therefore costs 12.5 to 17.0 h of turnaround compared with N = 96** (12.5 h with early upload all day, 16.4 h with a third, 17.0 h without). (iii) GPU hours: 10.66 for all frames; 2.66 at N = 96 with 12 jobs, or 1.26 with the plan's rule (2 jobs, cluster time 1.27 h). The measurement chain itself used 0.65 GPU-h for its 20 scans.

## 4. The recommendation by the rule, and where the clause is

The rule, quoted from section 0 (committed as `fa4fb646` before the first cluster job): "the recommended N is the smallest N in {48, 96, 128} whose worst absolute deviation from the all-frame run, taken over the items, the stage orders, the two pipelines, the two scans and the phases, is below 1.5 %; if no N in the list qualifies, the recommendation is 'all frames'." Applied by `subsample_report.py` as written (strict inequality; a missing item counts as 100 %; no truth file is opened):

| N | cells | worst abs deviation % | missing items | qualifies |
|---|---|---|---|---|
| 48 | 48 | 3.510 | 0 | no |
| 96 | 48 | 3.041 | 0 | no |
| 128 | 48 | 6.289 | 0 | no |

**Recommended by the rule: ALL FRAMES.** None of the three N qualifies; the nearest is N = 96 with 3.04 %, about twice the limit. The threshold was not moved and nothing else entered (not the cost, not which item deviates, not the phase means of Table 3, which are smaller).

**The clause** is point 8 of BOTH texts in `docs/REAL_SESSION_A3_DRAFTS.md` (identical in Text 1 and Text 2; a draft, not registered; nothing in this track registers anything): the line `**Frame handling:** N = all`, with the basis stated in the clause (the rule, its result at N = 48 / 96 / 128, the full scans uploaded as recorded). `run_session.sh --subsample auto` reads that line from the registered A3: with `all` no derived folders are written, the full scans (36-57 GB) are uploaded, and the 17-hour copy of `docs/REAL_SESSION_RUN.md` section 8 remains (tables 13.5 / 17.4 / 19.6 h after the last scan, section 3). The all-frame check of the first plate (`docs/REAL_SESSION_DAY.md` section C, point 5) has nothing to compare with under `all` and is skipped. The step, its option `--subsample N` and the tests stay in the repository.

What this answer is not. The rule measures agreement with the all-frame run, not accuracy against the truth (no truth file was opened, section 0): a 96-frame run could be closer to the weighed masses than the all-frame run or farther from them, and nothing here says which. A different N chosen now would be a decision taken after seeing the numbers of sections 2 and 3, and would have to say so in its basis. What would remove the reason to subsample is a faster path to the cluster (`docs/REAL_SESSION_RUN.md` section 8: at 10 MB/s the copy takes 1.3 h); what could justify a number is a new measurement on session scans with a rule fixed before it.

## 5. What is not verified

1. **A real scan of 900-1350 frames** has not been run through the pipeline. The longest scan processed is 292 frames; the 1000-frame costs of section 3 are extrapolations (two models 18 % apart in CPU time); the scale test of `docs/REAL_SESSION_RUN.md` section 8 used repeated frames of the 292-frame scan. Under `all` the first plate of the session is the first look at a long scan, with nothing to compare it against.
2. **No app scan and no session scan.** Both scans are from the October iPad build (no guide, no low ring, no `coverage`): a plate scan read as guided (292 frames, 376 deg) and a paper-towel scan read as free (207 frames, 213 deg), two items each. The deviations rest on four item volumes per pipeline and order (24 distinct cells per N).
3. **A session scan keeps a smaller share of its frames than anything measured.** N = 48 / 96 / 128 of a nominal guided scan of 1125 frames is 4.3 / 8.5 / 11.4 % of its frames, against 16 to 62 % of the two real scans; in degrees of azimuth section 2.4 (N = 48 is coarser than anything measured). The measured deviations therefore do not bound what a registered N would do on a session scan.
4. **Three grid phases** (T3 used four). At N = 48 and 96 on the plate scan they are nearly disjoint draws (Jaccard 0.01); the worst of 24 distinct cells per N is a maximum of a noisy quantity, which grows with the number of cells and phases, so a fourth phase could give a larger or a smaller worst deviation than any in Table 1.
5. **One GPU type, one afternoon.** SAM 3 output differs between GPU types (rehearsal 1 on an RTX PRO 6000 Blackwell differed from the H200 reference in 1821 of 4088 cells, `results/realready/rehearsal2/dump_compare.txt`, with the four volumes still equal in the automatic order); every SAM 3 job here ran on an H200, with the sealed run in the queue. The masks-first order of the towel scan did not reproduce rehearsal 2 to the last digit (section 2.1 b: 0.012 %).
6. **Timing.** The CPU seconds are from nodes of one generation on one afternoon; the earlier measurement found 1.2 to 1.9 x between nodes and times; the cost fit has twenty scans of five distinct sizes (48, 96, 128 and the two all-frame scans); the real-link upload of the derived folders ran at 0.69 MB/s on a shared connection against 0.75 MB/s for the full scans.
7. **Agreement with the all-frame run is not accuracy.** No truth value entered (section 0). Whether the all-frame run or a subsampled run is closer to the weighed masses was not asked and is not known.
8. **Names and kcal.** 16 of 144 item rows changed name (section 2.3); what that does to kcal was not measured.
9. **The Mac side.** Derived folders are written on this machine from the scans pulled off the phone; the path from the Mac, and a faster path to the cluster from it, were not tested. Under `all` this does not matter for the clause.
