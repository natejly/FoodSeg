# Restart test on rehearsal 2 (2026-12-04): a chain that is submitted again recomputes only what is missing

Question: after an interruption, or after a stage failed for a reason outside the pipeline, does `bash scripts/real_session/run_session.sh SESSION --force-step submit` (a new chain with a newer commit) redo only what is missing, give the same numbers, and not waste GPU?

## What was done

Session `sample_session2` (one guided and one free scan, both pipelines, both stage orders; first chain: jobs 35734375-35734385, code `1bf568b6`, finished 15:37 EST, `out_first/`).

1. SHA-256 of every result file of both roots and of `fetch/` (1033 files: result JSONs, `.lift.npz`, the saved masks, csv).
2. Deleted on the cluster: the CAP and BASE cells of BOTH roots (`root/runs/{CAP,BASE}` and `root_m/runs/{CAP,BASE}`: result JSON, lift file and, for the automatic order, the 503 saved mask files) and `fetch/DONE`. The FROZEN1 and SEG cells, every prep / dump / pass-B / A5 file and the kcal cache were left.
3. `run_session.sh SESSION --rehearsal --gpu-shards 2 --commit 421a563a --force-step submit --no-wait` (a newer commit: a new code directory `code_421a563a` was deployed, the old chain's files stayed), then the same command without `--force-step` to wait, fetch and score. Chain: jobs 35738135-35738145.

## What happened

| stage | jobs | seconds | what it did |
|---|---|---|---|
| `rs_prep` | 2 CPU tasks | 3 and 3 | found its outputs, nothing recomputed |
| `rs_gpu_a` | 2 GPU jobs (H100) | 20 and 24 (after 2.4 min in the queue) | `realsession_remote needs` said there was no work: no vLLM server started |
| `rs_mid` | 2 CPU tasks | 52 and 52 | nothing to lift |
| `rs_gpu_b` | 2 GPU jobs (H100) | 15 and 4 (3.3 min in the queue) | no work |
| `rs_run` | 2 CPU tasks | 207 (CAP cell) and 356 (BASE cell) | recomputed only the deleted cells; FROZEN1 and SEG were skipped as done |
| `rs_mprep`, `rs_m` | 1 + 2 tasks | 2; 327 (CAP) and 278 (BASE) | recomputed only the deleted masks-first cells |
| `rs_kfb`, `rs_collect` | 1 GPU job, 1 CPU task | 4; 4 | nothing to price; `fetch/DONE` written again |

Wall time from submission (15:42:58 EST) to `DONE` (16:04:05): 21.1 min, of which queue waits 2.4 + 3.3 + 1.6 + 0.5 min. GPU seconds used: 67 (five jobs that only looked for work). The first chain took 54.4 min.

## Result files after the restart, against the first chain (SHA-256, all 1033 files)

| files | identical | different |
|---|---|---|
| FROZEN1 and SEG cells (JSON, lift, masks), both roots | all (untouched) | 0 |
| recomputed CAP and BASE cells: `.lift.npz` (4) and saved masks (503) | all | 0 |
| recomputed CAP and BASE cells: result JSON (4) | 0 | 4: only the fields `seconds`, `timings_s` and the timing entries in `support` (wall clock); `items`, names, volumes, masses identical in all 8 cells at full precision |
| `fetch/` | 5 | 6 (the four JSON copies above, `stage_times.csv`, `accounting.psv`: wall clock) |

Scored output: `tables/<pipeline>/<order>/tables.{md,json}` byte-identical to the first chain's; `SUMMARY.md` identical; `per_scan_log.csv` differs only in the seconds columns of the recomputed cells (CAP 288.7 -> 340.1 s and 278.4 -> 259.0 s on the guided scan, BASE 207.5 -> 189.0 s and 295.6 -> 289.8 s on the free scan).

## Findings

* Restart is cheap and exact: the pipeline is deterministic on CPU, a recomputed cell reproduces its lift file, its saved masks and its numbers bit for bit.
* A GPU stage that has nothing to do still waits in the GPU queue (2-3 min here) before it can say so. On the day, if the owner starts the command again after a failure, expect that wait; it is not a hang.
* A chain that is submitted again while the previous one is running is refused by the script (`the chain is still queued or running`); `--force-step submit` is the way to resubmit a finished or dead one.
* Found by this run's predecessor (not part of the test): the first waiter exited with "the chain's last job ended without the DONE marker" although `fetch/DONE` had been written 18 s before the check: the login node's NFS cache had not caught up. Fixed in `run_session.sh` (the marker is looked for again, 9 times 20 s) and covered by `test_a_done_marker_that_shows_up_late_is_waited_for`.
