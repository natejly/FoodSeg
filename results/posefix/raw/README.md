# Pose-and-depth refinement study: local grids, reports, scores, scan variants and logs (copies from scratch)

Copied 2026-12-04 (MAIN/evidence2) from the MAIN scratch folder `/home/nate/data/foodseg_main/posefix/` (outside git): the whole folder, 673 files, 2.82 MB, byte-identical
copies at the same relative paths, each re-hashed after copying (sha256); nothing in scratch was changed or moved. Document: `docs/POSE_DEPTH_REFINE.md`. The independent audit
(`git show par-tracks:results/par_claims/posefix.md`, branch `par-tracks`) could not read the grid summaries of e_bias and c_col (uncommitted) and found the per-item rows of the arms gone.
The cluster files (run directories, residuals, the 75 `v3b` run directories) are in the sub-folder `cluster/` (own README.md and MANIFEST.tsv).

## Contents

| path | files | MB |
|---|---|---|
| `(top level)` | 16 | 0.026 |
| `grav` | 100 | 0.655 |
| `grid` | 133 | 0.228 |
| `half` | 100 | 0.655 |
| `logs` | 184 | 0.604 |
| `refit_grav_out` | 25 | 0.106 |
| `refit_half_out` | 25 | 0.106 |
| `refit_out` | 25 | 0.106 |
| `refit_test_out` | 29 | 0.123 |
| `report_dev` | 2 | 0.039 |
| `report_grav` | 2 | 0.017 |
| `report_rot_full` | 2 | 0.017 |
| `report_rot_half` | 2 | 0.019 |
| `report_test` | 2 | 0.008 |
| `score_a_icp` | 2 | 0.008 |
| `score_a_icp_E` | 2 | 0.008 |
| `score_b_pg` | 2 | 0.008 |
| `score_c_col` | 2 | 0.008 |
| `score_e_bias` | 2 | 0.008 |
| `score_e_dn` | 2 | 0.008 |
| `score_f1` | 2 | 0.008 |
| `score_f2` | 2 | 0.008 |
| `score_f3` | 2 | 0.008 |
| `score_f4` | 2 | 0.008 |
| `score_grav` | 2 | 0.011 |
| `score_ident` | 2 | 0.008 |
| `score_pose` | 2 | 0.014 |

- `grid/<arm>/`: the grid runs (a_icp, b_pg, c_col, e_bias, e_dn; per-scene json and a `grid.md` / `grid.json` summary per arm; c_col has no summary, one grid point). Sections 3 and 7 of the document.
- `report_dev`, `report_grav`, `report_rot_full`, `report_rot_half`, `report_test`, `score_*`: the aggregated outputs (`.md` and `.json`) of the harness for the DEV table, the gravity-anchored condition, the rotation-halved condition, the TEST run, and per arm (`score_a_icp` ... `score_f4`, `score_ident`, `score_pose`, `score_grav`).
- `grav/`, `half/`: the re-synthesised scan variants (gravity-anchored and rotation-halved exported poses; per scene `frames.jsonl`, `gt.json`, `meta.json`, `variant_meta.json`); `refit_*_out/`: per-scene refit arrays (`.npz`, no images).
- `logs/`: 184 job logs; `STATUS.md`, `STATUS_local.md` (the run log of the local runs, cited by the audit for the disclosed deviations), `queue*.sh`, `score.sh`, `grids*.sh`, `pick_f3.py`, `*_list.txt`.

## Claims these files support (audit ids of `results/par_claims/posefix.md`)

- e_bias and c_col grid summaries ("exist only under /home/nate/data/foodseg_main/posefix/grid"): `grid/e_bias/grid.md`, `grid.json`, `grid/c_col/s901000.json` (c_col, scene s901000: `info.updates_kept` = None, `info.updates_rejected` = None; the document says 2 kept, 70 rejected of 72).
- The disclosed deviations and the run chronology: `STATUS_local.md`.

## LOST (not in this folder, not on the cluster)

The per-item rows of the arms of section 7 on the 25 DEV scenes (a_icp, a_icp_E, b_pg, e_dn, e_bias, c_col, f1 to f4, ident = B, and their gravity-anchored and rotation-halved runs written by the local harness) and of the TEST runs were written to
`/home/nate/data/foodseg_main/posefix/runs` and `runs_test`, deleted on 2026-12-04 to free disk. `STATUS_local.md` and docs section 7 say these arms were run locally because the cluster login was down; no run directory of them
exists under `$S/posefix` (its `runs/` holds only g_level*, ident, ident_grav, ident_rot0.5, oracle_pose*, shipped_poses*; see `cluster/README.md`). What survives: the aggregated `score_*` / `report_*` outputs here and
`results/posefix/step3c/` (summaries, `item_scatter.csv`). The claims that need the per-item rows of those arms (paired differences d vs B of the DEV table, the TEST table, their plate-only splits) cannot be re-derived; they stand on the
committed summaries only.

## Not copied

Nothing: every file of the scratch folder is here.

## Verify

```
# the committed copies (run in this folder)
awk -F'\t' 'NR>1 && $5=="yes" {print $3 "  " $1}' MANIFEST.tsv | sha256sum -c --quiet
# the source files (run in /home/nate/data/foodseg_main/posefix, with the path of this MANIFEST.tsv; rows whose sha256 is '-' were not hashed)
awk -F'\t' 'NR>1 && $3!="-" {print $3 "  " $1}' /path/to/results/posefix/raw/MANIFEST.tsv | sha256sum -c --quiet --ignore-missing
```

`in_repo`: `yes` = byte-identical copy at that path; `tar:<file>` = member of that `.tar.xz` bundle (lossless, deterministic, member names equal the `path` column, member sha256 as in this manifest) (none in this folder); `no` = manifest only. `mtime` is the file time of the source (local zone, UTC-6; for cluster files the time on the cluster); git keeps no file times.
