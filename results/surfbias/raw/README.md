# Surface-bias study: per-item rows and run files (copies from scratch)

Copied 2026-12-04 (MAIN/evidence2) from the MAIN scratch folder `/home/nate/data/foodseg_main/surfbias/` (outside git): the whole folder,
1,523 files, 17.1 MB. The files here are byte-identical copies at the same relative paths; each copy was re-hashed after copying, nothing in
scratch was changed or moved. Document: `docs/SURFACE_BIAS.md`. The independent audit (`git show par-tracks:results/par_claims/surfbias.md`,
branch `par-tracks`) had to read these rows from scratch because they were not in git.

## Contents

- `out/<tag>/<rung>/<set>/<scene>.json`, 890 files (tags `stock`, `a_p70`, `oracle_s`, `f1`, `f2`, `ng`, `ng2`): one run file per scene and rung with the scored
  items (budget components in mL, areas, offsets; the rows sum to the item's signed error to 1e-14 mL, docs section 2), the run configuration (`kw`,
  `run.items_run[*].volume_pipeline_ml`) and the registration fields. Path pattern of the document: `out/stock/<rung>/*/<scene>.json`.
- `jit/<tag>/<rung>/tdsim/<scene>.json`, 580 files: the pose-jitter x sensor runs of section 3b (tags `lidar` and `v3b_nom` with their jitter, pinned and
  surface arms; tdsim DEV, 29 scenes per arm, 58 for the two base tags).
- Together 1,470 run files with 4,596 item rows (counted from these copies; the audit gives the same figure).
- Root: `STATUS.md`, `chain.sh`, `chain2.sh`, `chain3.sh`, `resume.sh` (launch scripts), `log_*.txt` and `chain*.log` (run logs; the three `chain*.log` are
  empty), scene lists `m1.txt`, `miss12.txt`, `ng_train.txt`, `one.txt`, `one904.txt`.
- `MANIFEST.tsv`: path, bytes, sha256, scratch mtime and `in_repo` (all `yes`) for the 1,523 files.

## Claims these files support (audit ids of `results/par_claims/surfbias.md`; docs/SURFACE_BIAS.md)

- Section 2 budget table (135 numbers) and section 3b jitter table (144 numbers) equal `results/surfbias/dev/budget.json` and `jitter/jitter.json`; the audit
  reproduced `budget.json` exactly from these rows, and the point estimates of the jitter, fix and joint files exactly (their CI endpoints to 1.2, because
  those files used 1000 resamples and the recomputation 2000). So the audit claims on the section-2 and 3b tables (C03 to C11) and on the fix and joint
  tables (C13, C14) rest on committed summary files that reproduce from these rows; C02 and C15 cite the rows directly.
- surfbias-C02 (section 0 committed before any item was scored) also rests on the scratch file times: they are the `mtime` column of `MANIFEST.tsv`
  (earliest and latest in the folder: 2026-12-03T02:26:24-0600 and 2026-12-03T16:54:44-0600), because git keeps no file times.
- surfbias-C15 and docs section 8 (no run used a learned correction): the stored `kw` and `volume_pipeline_ml` fields of the run files.

## Not copied

Nothing: every file of the scratch folder is here (the directory tree `out/work/`, which holds no files, aside).

## Verify

```
# the copies (run in this folder)
awk -F'\t' 'NR>1 && $5=="yes" {print $3 "  " $1}' MANIFEST.tsv | sha256sum -c --quiet
# the scratch folder (run in /home/nate/data/foodseg_main/surfbias, with the path of this MANIFEST.tsv)
awk -F'\t' 'NR>1 {print $3 "  " $1}' /path/to/results/surfbias/raw/MANIFEST.tsv | sha256sum -c --quiet
```
