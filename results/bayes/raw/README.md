# Fusion study (Bayesian belief and stopping): rows, selections, chains, scores and logs (copies from scratch)

Copied 2026-12-04 (MAIN/evidence2) from the MAIN scratch folder `/home/nate/data/foodseg_main/bayes/` (outside git): 387 files. Plain copies (`yes`, 84 files, 0.67 MB) and lossless `.tar.xz` bundles
(`tar:`, 299 files, 38.0 MB raw, 4.61 MB packed; member names equal the `path` column, member sha256 in `MANIFEST.tsv`, re-checked from the bundle).
Each copy was re-hashed after writing; nothing in scratch was changed or moved. Document: `docs/BAYES_FUSION.md`. This study was not yet audited by `par-tracks`; the local folders `cl_out`, `out` and `cl_json` were deleted on 2026-12-04.

## Contents

| path | files | MB |
|---|---|---|
| `(top level)` | 5 | 22.995 |
| `chain` | 39 | 8.629 |
| `chain6` | 4 | 2.685 |
| `cl_rows` | 89 | 4.629 |
| `logs` | 13 | 0.115 |
| `nbv` | 40 | 1.077 |
| `nbv_lowP` | 40 | 1.169 |
| `real` | 1 | 0.015 |
| `rows` | 34 | 9.996 |
| `score` | 30 | 0.514 |
| `sel` | 53 | 9.807 |
| `stopsets` | 39 | 0.024 |

- `score/<set>/` (plain): the score outputs (`.md` and `.json`) of the tables (c1_dense, c1_lrT2, c1_lrT2sel, c3, corr, dev_a_mc, dev_a_nomc, dev_b, lowring, nbv, td_v2_a, train_a_nomc, v3b_a, v3b_nom_a); the committed tables are under `results/bayes/`.
- `stopsets/`, `real/`, `logs/` (plain), `cap.sh`.
- `bundles/rows.tar.xz` (`rows/{dev_mc,dev_nomc,train_nomc}/*.jsonl`: the per-item rows of the fits), `cl_rows.tar.xz` (closed-loop rows), `sel.tar.xz` (selection files), `chain.tar.xz` (chains of the T2 pool, 39 files), `chain6.tar.xz` (chains of T6, 4 files), `nbv.tar.xz`, `nbv_lowP.tar.xz` (next-best-view files).

## Not copied (MANIFEST.tsv, `in_repo` = no)

- `STATUS.md` (4.7 KB): not copied because it contains an e-mail-like string (the attribution line of a commit message quoted in it); its sha256 is in the manifest, and the cluster mirror `$S/bayes/STATUS.md` has the same size.
- `train_rows_scan.npz`, `train_rows_scan2.npz`, `train_rows_scan3.npz` (7.6 MB each, 23 MB): binary training-row arrays.

## On the cluster (`$S/bayes`, listed 2026-12-04, not fetched)

- `out/` (the capture outputs; tags bay, dense_n12, dense_n24, dense_n48, dense_n96, dense_sel, lr_T2, lrT2_sel, lr_T6, stop, td_v2, v3b_nom, work): 6,325 json files (69.8 MB) down to depth 4 excluding `work/`, plus per-scene `.bay.npz`; too large to commit. The deleted local `out` and `cl_json` were fetches of this tree; `cl_out` has no counterpart under that name.
- `chain/T2` (39 files, 8.4 MB) and `chain/T6` (4 files, 2.6 MB), `sel` (53 files, 9.6 MB), `nbv` (40 files), `nbv_lowP` (40 files), `stopsets` (39 files) have the same file counts and sizes (within 8 KB) as the local folders of the committed bundles (compared by count and size, not by hash); `params/` (9 files, 13 KB) is committed under `results/bayes/`.
- Differ from the local folders of the same names and were not fetched: `real/` (11 files, 7.1 MB), `rows/` (82 files, 2.6 MB), `logs/` (528 files, 7.8 MB), `lists/` (101 files, 0.7 MB scene lists).

## Verify

```
# the committed copies (run in this folder)
awk -F'\t' 'NR>1 && $5=="yes" {print $3 "  " $1}' MANIFEST.tsv | sha256sum -c --quiet
# members of the .tar.xz bundles: unpack into a NEW empty directory, then check every member (run in this folder)
mkdir /tmp/unpack_check && for b in $(find . -name '*.tar.xz'); do tar -xJf "$b" -C /tmp/unpack_check; done
awk -F'\t' 'NR>1 && $5 ~ /^tar:/ {print $3 "  " $1}' MANIFEST.tsv | (cd /tmp/unpack_check && sha256sum -c --quiet)
# the source files (run in /home/nate/data/foodseg_main/bayes, with the path of this MANIFEST.tsv; rows whose sha256 is '-' were not hashed)
awk -F'\t' 'NR>1 && $3!="-" {print $3 "  " $1}' /path/to/results/bayes/raw/MANIFEST.tsv | sha256sum -c --quiet --ignore-missing
```

`in_repo`: `yes` = byte-identical copy at that path; `tar:<file>` = member of that `.tar.xz` bundle (lossless, deterministic, member names equal the `path` column, member sha256 as in this manifest); `no` = manifest only. `mtime` is the file time of the source (local zone, UTC-6; for cluster files the time on the cluster); git keeps no file times.
