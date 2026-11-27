# Honest per-item metric: audit of the plated scorers and a strict re-score

Problem (found while reading `samlift_freed`): when one predicted item owns several GT items (a merged blob), `eval.samlift_report` scores it once against the GT SUM and then shares the blob volume back to the members in GT proportion. Members inherit the blob's error and member errors cancel. This file audits every plated scorer, adds a strict oracle-free metric, and re-scores existing run outputs (no pipeline runs). Nothing in `BEST_RESULTS.md` or in any existing scorer output was changed.

Strict rule (`pipeline/eval/honest_metric.py`): each kept item is assigned to at most ONE scored GT item (best point-IoU match; the same overlap rm_match uses); its FULL volume is scored against that GT item; every other scored GT item it covers, and every GT item with no kept owner, is missed (APE 100 %, flagged with the reason). Second view, group-sum APE: one row per kept item, its volume against the SUM of the GT items it owns (cancellation allowed; this is what the per-kept-item tables already do). Both are reported next to the old number, with the share of GT items missed.

## 1. Audit

All scorers except the GT-mask `plated_report` read `gt_match` from `synth_learn/rm_match.py`. There a scored GT item is OWNED by the pipeline label with the highest point IoU (rm_match.py:~100-125), and a kept item that owns k scored GT items gets `target_ml` = sum of their volumes, `n_gt` = k (rm_match.py:127-129). Unowned GT items get status dropped / no lifted points / other.

| scorer (file:line) | one prediction, several GT items | unmatched GT items | headline numbers affected |
|---|---|---|---|
| `eval/samlift_report.py:75-76` (`gt_rows`), tables 3 and 4 | ORACLE: est = blob volume x g_vol / target (GT proportion); member relative error = blob group error, so a blob is counted k times and cancels | dropped (D) or est 0 (U100, `paired_gt`) | `freed_mn.md` (16.9 vs 33.7); every paired per-GT-item table of `results/samlift_split` (the BEST_RESULTS s.10 dev variant medians 23.8 / 24.4 / 23.4 are from the per-kept-item table 2, next row) |
| `eval/samlift_report.py:88-90`, `item_errors` (table 2) | group-sum: one row per kept item, est vs target = GT sum; no allocation, but the blob is compared with the GT sum | D drops them; U100 adds one 100 % row per GT item with status dropped / no lift / other (NOT the blob-covered ones) | dev default 23.8 / mi 24.4 / linker 23.4 |
| `eval/samlift_freed.py:98-110` | compares the oracle share (default) with own-item APE (mn) and group-sum APE (mn); makes the cancellation explicit | n/a (only freed items) | the 16.9 vs 33.7 vs 18.8 finding |
| `eval/heldout_v5_report.py:34-35` | group-sum (rows = kept items, target = GT sum, `n_gt` kept) | D; U100 adds every scored GT item with status != matched at 100 % (blob-covered items are status matched, so not added) | v5 held-out tables |
| `synth_learn/rm_eval.py:34-66` + `rm_pipeline.py:92,384` (`RUNMEAL_LEARNED.md`, fresh 25.2 -> 17.2, v4 34.5 -> 19.0, 27.4 -> 17.1, class and dish totals) | group-sum per kept item, target = GT sum (`rm_data.py:78`); the learned model is trained on that same target (blob rows included, 101 of 2,598 training items) | D by default; `with_unmatched` adds est 0 for status != matched (blob-covered GT items are not added) | 25.2 / 17.2, 34.5 / 19.0, 27.4 / 17.1, the 11.6 % split-of-dish diagnostic |
| `eval/synthv5_smoke_report.py:72-73` | the full owner volume against EACH covered GT item (pessimistic: a blob is counted k times at its full volume) | dropped | v5 smoke only |
| `eval/plated_report.py:38-46` (GT-mask `run_meal`: v3 24.3, v4 39.7, 25.0 / 43.5 U100, harness-gap attribution) | none: est keyed by item id = GT id, so a same-name-merged survivor is scored in full against its own GT item alone (strict-like); absorbed GT ids have no item | D drops, `--unmatched100` counts est 0 | v3 24.3, v4 39.7, 43.5. In the fin3 runs `merge` is empty (0 merged ids in 100 scenes), so there is no blob at all. |
| `synth_learn` harness eval (14.7 %, 11.1 %, 13.8 %), `amodalscene_*` (8.6 %, 5.1 % all-oracle floor), `errbudget_*` ladder/floor, MF3D/NV-3D single items | none: units are GT items (harness input = GT items, GT masks); grep-level audit, no `gt_match` use | n/a | not affected |
| `eval/final_synth_run.py:29-46` `gt_ids` (older plated runs) | majority GT label per item (a blob scores against one GT item = strict-like) | dropped | older v3/v4 rungs, not audited further |

Correction to the premise: the 39.7 / 24.3 numbers (GT-mask runs) are not allocation-dependent, and the 17.2 / 25.2 numbers are group-sum (no proportional allocation) with blobs counted once, not k times. Only the paired per-GT-item tables of `samlift_report` (tables 3-4) use the proportional share.

## 2. Re-scored (all medians of APE in %, scene-clustered bootstrap 95 % CI, 10,000 draws, seed 0)

Columns: old = the published metric of that source (stated per block); strict = missed counted 100 %; strict predicted only = GT items that received a prediction; group-sum; group-sum with unmatched 100 %; % GT items missed (of which blob-covered).

### 2.1 SAM 3 dev variants (174 dev scenes: gtrain, gval, v3train, v3val; 552 scored items; v4 sealed sets not read)

Old column here = `samlift_report` paired proportional share. Strict match by point IoU (lift.npz re-matched on the cluster).

| set | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| default (174 scenes) | 552 | 23.5 [20.0, 27.1] | 44.2 [38.1, 54.6] | 27.6 [23.9, 34.5] | 23.8 [21.0, 27.3] | 25.1 [21.4, 27.7] | 23.9 (22.3 blob) |
| mn (174 scenes) | 552 | 26.8 [23.5, 30.3] | 34.3 [29.8, 37.8] | 29.7 [25.6, 33.7] | 27.5 [23.7, 30.7] | 28.9 [24.6, 31.4] | 9.2 (7.4 blob) |
| msn (174 scenes) | 552 | 25.1 [20.9, 27.9] | 40.5 [35.5, 48.3] | 29.6 [25.1, 35.2] | 25.6 [21.7, 29.1] | 26.0 [23.1, 29.9] | 18.3 (16.7 blob) |
| mi (174 scenes) | 552 | 23.9 [20.1, 27.6] | 40.2 [35.5, 47.7] | 27.5 [23.7, 32.5] | 24.4 [21.2, 27.5] | 25.3 [21.8, 27.9] | 20.5 (18.8 blob) |
| mig (174 scenes) | 552 | 25.1 [21.2, 29.0] | 39.3 [34.0, 45.1] | 28.4 [24.6, 34.1] | 25.3 [22.0, 28.4] | 25.9 [23.1, 29.8] | 17.8 (15.9 blob) |
| ln (174 scenes) | 552 | 23.8 [20.0, 27.5] | 45.7 [39.4, 60.0] | 29.3 [24.5, 35.8] | 24.5 [20.8, 27.5] | 25.3 [21.3, 29.0] | 24.6 (23.0 blob) |
| mgn (174 scenes) | 552 | 26.2 [23.5, 29.9] | 36.4 [31.0, 40.2] | 28.9 [24.8, 32.2] | 26.7 [23.7, 29.9] | 27.5 [24.1, 30.8] | 14.3 (12.5 blob) |
| rep (174 scenes) | 552 | 22.4 [19.5, 25.3] | 50.8 [41.5, 66.4] | 29.3 [25.2, 35.2] | 23.4 [20.2, 27.3] | 24.3 [21.1, 28.0] | 26.8 (25.4 blob) |
| sp_mn (174 scenes) | 552 | 44.0 [39.4, 48.6] | 47.9 [43.2, 52.2] | 44.6 [41.4, 49.0] | 44.2 [40.0, 48.8] | 45.1 [41.6, 49.9] | 4.9 (3.3 blob) |
| sp_msn (174 scenes) | 552 | 25.6 [23.7, 30.4] | 54.1 [45.5, 69.7] | 37.1 [31.8, 42.4] | 27.5 [25.3, 33.3] | 28.7 [25.4, 34.0] | 21.7 (20.1 blob) |
| sp_mi (174 scenes) | 552 | 26.5 [23.7, 30.4] | 51.1 [42.9, 60.8] | 34.5 [29.1, 40.4] | 27.5 [24.8, 32.6] | 28.6 [25.3, 33.5] | 21.6 (20.1 blob) |
| sp_mig (174 scenes) | 552 | 27.5 [24.3, 32.9] | 46.1 [40.3, 53.7] | 34.6 [30.8, 40.0] | 28.9 [25.3, 33.8] | 30.4 [25.8, 34.5] | 18.3 (16.8 blob) |

Paired change of strict median APE (missed = 100 %) vs `default`, scene-clustered bootstrap (negative = better):

| variant | change [95 % CI] |
|---|---|
| mn | -9.9 [-18.2, -5.6] |
| msn | -3.7 [-8.3, -0.8] |
| mi | -4.0 [-9.2, -0.8] |
| mig | -4.8 [-11.7, -1.8] |
| ln | +1.6 [-0.5, +7.1] |
| mgn | -7.8 [-15.7, -4.0] |
| rep | +6.7 [-0.4, +18.4] |
| sp_mn | +3.7 [-5.5, +8.9] |
| sp_msn | +9.9 [+3.4, +22.2] |
| sp_mi | +6.9 [+0.1, +12.2] |
| sp_mig | +1.9 [-4.3, +7.0] |

Missed GT items by reason (pooled over scenes), % of scored GT items:

| variant | blob (owned by a prediction assigned to another GT item) | dropped | no lifted points | other |
|---|---|---|---|---|
| default | 22.3 | 0.4 | 1.3 | 0.0 |
| mn | 7.4 | 0.4 | 1.4 | 0.0 |
| msn | 16.7 | 0.4 | 1.3 | 0.0 |
| mi | 18.8 | 0.4 | 1.3 | 0.0 |
| mig | 15.9 | 0.4 | 1.4 | 0.0 |
| ln | 23.0 | 0.4 | 1.3 | 0.0 |
| mgn | 12.5 | 0.4 | 1.4 | 0.0 |
| rep | 25.4 | 0.4 | 1.1 | 0.0 |
| sp_mn | 3.3 | 0.2 | 1.4 | 0.0 |
| sp_msn | 20.1 | 0.4 | 1.3 | 0.0 |
| sp_mi | 20.1 | 0.2 | 1.3 | 0.0 |
| sp_mig | 16.8 | 0.2 | 1.3 | 0.0 |

### 2.2 `run_meal` + learned correction (RUNMEAL_LEARNED.md, SAM 3 masks unless stated)

Old column here = the same proportional share, for comparison only; the PUBLISHED numbers are the group-sum column (25.2, 17.2, 20.8, 34.5, 19.0, 27.4, 17.1 reproduced exactly). No lift.npz was kept for these runs, so the strict match is the largest-GT-volume member (a proxy; the member the blob fits best is identical in every row).

| set | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| fresh (89 scenes): run_meal (89 scenes) | 266 | 26.5 [20.4, 32.0] | 31.7 [23.7, 37.8] | 28.1 [20.8, 33.8] | 25.2 [20.4, 31.9] | 25.9 [20.4, 32.5] | 7.9 (7.5 blob) |
| fresh (89 scenes): + learned (89 scenes) | 266 | 18.0 [15.4, 21.5] | 20.9 [16.5, 24.7] | 18.7 [15.4, 21.7] | 17.2 [14.2, 20.9] | 17.2 [14.4, 20.9] | 7.9 (7.5 blob) |
| *paired change, strict missed = 100 %, learned - run_meal: fresh (89 scenes)* | | | -10.8 [-16.5, -4.8] | | | | |
| fresh, unseen categories: run_meal (29 scenes) | 88 | 21.3 [17.3, 30.5] | 23.7 [20.4, 31.5] | 21.0 [17.8, 26.6] | 20.8 [17.1, 28.5] | 20.8 [17.1, 28.5] | 8.0 (8.0 blob) |
| fresh, unseen categories: + learned (29 scenes) | 88 | 17.3 [12.5, 22.7] | 21.5 [14.2, 28.3] | 19.8 [13.5, 24.3] | 17.2 [11.4, 21.7] | 17.2 [11.4, 21.7] | 8.0 (8.0 blob) |
| *paired change, strict missed = 100 %, learned - run_meal: fresh, unseen categories* | | | -2.1 [-10.2, +3.9] | | | | |
| v4 test (not pristine): run_meal (50 scenes) | 182 | 32.2 [22.4, 40.0] | 44.0 [33.6, 58.8] | 37.3 [29.1, 45.5] | 34.5 [22.8, 42.4] | 37.3 [24.4, 44.8] | 12.1 (7.1 blob) |
| v4 test (not pristine): + learned (50 scenes) | 182 | 19.0 [13.2, 21.2] | 21.6 [19.1, 27.9] | 19.5 [16.1, 21.9] | 19.0 [13.4, 21.2] | 19.5 [15.4, 22.0] | 12.1 (7.1 blob) |
| *paired change, strict missed = 100 %, learned - run_meal: v4 test (not pristine)* | | | -22.4 [-35.0, -13.0] | | | | |
| v4 novel (not pristine): run_meal (30 scenes) | 101 | 27.1 [18.2, 49.6] | 30.3 [22.1, 52.2] | 27.9 [20.6, 49.3] | 27.4 [19.1, 49.3] | 27.4 [19.1, 49.3] | 5.0 (5.0 blob) |
| v4 novel (not pristine): + learned (30 scenes) | 101 | 17.5 [15.0, 19.6] | 17.5 [15.6, 27.1] | 17.1 [14.5, 20.7] | 17.1 [14.5, 19.0] | 17.1 [14.5, 19.0] | 5.0 (5.0 blob) |
| *paired change, strict missed = 100 %, learned - run_meal: v4 novel (not pristine)* | | | -12.8 [-32.2, -4.9] | | | | |
| fresh (89), GT masks: run_meal (89 scenes) | 266 | 25.9 [21.4, 31.1] | 29.9 [25.3, 36.1] | 27.0 [22.8, 32.8] | 25.9 [19.8, 31.1] | 26.4 [21.5, 31.1] | 6.8 (5.6 blob) |
| fresh (89), GT masks: + learned (89 scenes) | 266 | 15.8 [13.9, 20.3] | 19.8 [14.9, 24.1] | 16.6 [14.0, 20.8] | 15.6 [13.6, 19.8] | 15.8 [13.8, 20.0] | 6.8 (5.6 blob) |
| *paired change, strict missed = 100 %, learned - run_meal: fresh (89), GT masks* | | | -10.1 [-15.7, -5.9] | | | | |

### 2.3 GT-mask plated `run_meal` (v3 val+test, v4; PLATED_RUNMEAL fin3 R2)

Old = published 24.3 / 39.7 (reproduced). Group-sum merges nothing here because no ids were merged.

| run | GT items | old (= predicted items only; unmatched dropped) | strict, missed = 100 % | group-sum (survivor + absorbed GT vs survivor volume) | group-sum, unmatched = 100 % | % GT missed |
|---|---|---|---|---|---|---|
| fin3_v3/R2 (v3) | 142 | 24.3 [18.3, 29.5] | 25.0 [19.1, 33.5] | 24.3 [18.3, 29.5] | 25.0 | 4.9 |
| fin3_v4/R2 (v4) | 175 | 39.7 [26.9, 48.4] | 43.5 [29.5, 55.5] | 39.7 [26.9, 48.4] | 43.5 | 7.4 |

## 3. Do the conclusions change?

* 39.7 (v4) and 24.3 (v3), 17.2 and 25.2: no number is inflated by oracle allocation. They are group-sum or per-id numbers. The strict metric with missed counted as 100 % is higher (v4 GT-mask 43.5, fresh run_meal 31.7, learned 20.9) because it now charges the 8-12 % of GT items that have no own prediction.
* The learned correction survives the strict metric: fresh 31.7 -> 20.9 (paired change -10.8 [-16.5, -4.8]), v4 test 44.0 -> 21.6 (-22.4 [-35.0, -13.0]); on unseen categories it stays not significant (-2.1 [-10.2, +3.9]).
* Merge / split variants (SAM dev): the proportional table was biased in favour of the default (it hides the 22 % blob-covered items). Under strict-with-missed, `mn` (merge none) is best (34.3 vs 44.2, paired -9.9 [-18.2, -5.6]), then mgn, mi, mig, msn. That win is bought by missing fewer items (9 % vs 24 %), not by a better per-item volume: on the items that get a prediction `mn` is worse than default (29.7 vs 27.6) and by group-sum worse (27.5 vs 23.8). Splitting variants (`sp_*`) are not better than default (sp_msn +9.9 [+3.4, +22.2] worse). The strict median with 22-27 % of items at 100 % sits close to the 100 % mass, so its CIs are wide; read it together with the predicted-only column.

## 4. Commands

```
cd pipeline; export OMP_NUM_THREADS=4
# overlap counts for the strict point-IoU match (cluster, own dir; recomputes the rm_match overlap from lift.npz):  sbatch resume_honest/ov.sbatch   -> scratch/.../honest_ov/<variant>/<set>/<scene>.json
python -m eval.honest_rescore samlift --runs RUNS --ov OV --variants default,mn,msn,mi,mig,ln,mgn,rep,sp_mn,sp_msn,sp_mi,sp_mig --out samlift.md
python -m eval.honest_rescore rmlearn --runs RMLEARN_RUNS --scores results/error_budget/runmeal_learned/score --out rmlearn.md
python -m eval.honest_rescore plated --root PLATED_OUT --items results/error_budget/synth/items.csv --runs fin3_v3/R2:v3,fin3_v4/R2:v4
# new opt-in flags on existing scorers (default output unchanged)
python -m eval.samlift_report ... --strict [--ov OV]        # appends section 6
python -m eval.heldout_v5_report OUT.md ... --strict          # appends a strict table
```
Data pulled to /tmp/honest (samlift/runs without the v4 sets, rmlearn/runs, resume_plated fin3). Code: `pipeline/eval/honest_metric.py` (shared helper), `honest_rescore.py` (driver), `tests/test_honest_metric.py` (2 items + 1 blob). `samlift_report.py` and `heldout_v5_report.py` gained only the `--strict` flag(s); `runmeal_learned_run.py` is not touched (it does not score; future runs would need rm_match to store the overlap counts for an overlap-based strict match).
