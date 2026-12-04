# Real-scan check: run files, tables and small inputs of the volatile /tmp/rc (copies)

Copied 2026-12-04 (MAIN/evidence2) from `/home/nate/data/foodseg_main/tmp_keep/rc` (1,175 files, 22.0 MB; a copy of the volatile `/tmp/rc`, made 2026-12-03, outside git):
the run files of `eval.realcheck_run` and the rsync of `$S/realcheck/{out,gravity,posearms,sfm48}` plus the local tables and drafts. Only the small text files (json, jsonl, md, csv, txt, py:
615 files, 1.50 MB) are copied, byte-identical at the same relative paths, each re-hashed after copying; nothing in scratch was changed or moved. Documents: `docs/REAL_CHECK.md`
(and `docs/REAL_MASKS.md` for `masks_root/`). The independent audit (`git show par-tracks:results/par_claims/realscans.md`, branch `par-tracks`) read the rim parameters and the frame indices from `/tmp/rc`
(volatile, uncommitted); this folder makes them traceable.

## Contents (copies, by top entry; `MANIFEST.tsv` lists all 1,175 files)

| path | files | MB |
|---|---|---|
| `(top level)` | 19 | 7.776 |
| `20261002_210342_scan` | 1 | 0.072 |
| `gpu` | 72 | 10.098 |
| `gravity` | 1 | 0.053 |
| `masks_root` | 1002 | 3.134 |
| `out` | 72 | 0.730 |
| `posearms` | 4 | 0.056 |
| `sfm48` | 4 | 0.034 |

- `out/<tag>/<scan>__n<n>_p<phase>.json`: the run files (72 files; tags `base` 34, `dish_a_p70` 6, `dish_s` 6, `maskev` 6, `norefine` 6, `nosl` 6, `noup` 6, `smoke` 1, `smoke2` 1) with the scored items, the run configuration, `frame_indices` and, for the dish arm, `arm_info`.
- `gravity/`, `posearms/`, `sfm48/`: the rsynced outputs of `eval.realcheck_gravity`, `realcheck_posearms`, `realcheck_sfm` (json; the two `.npz` of `posearms/` are manifest-only).
- `masks_root/<scan>/*.json`: per-frame json of the stored SAM 3 masks of the two real scans (the 499 mask `.png` are manifest-only).
- `gpu/`: bundle, crop and dump metadata json of the GPU job (the SAM 3 dumps `.npz` and the crop `.jpg` are manifest-only).
- top level: `tables*.json|md|csv`, `agg*.json|md`, `doc_*.md`, `build_doc.py`, `posefix_md5.txt`, `ns_test.json`: intermediate and draft files of the volatile folder (the committed tables are under `results/realcheck/`; these are kept because the folder was volatile).

## Claims these files support (audit ids of `results/par_claims/realscans.md`; docs/REAL_CHECK.md)

- realscans-C01 (dish-arm rim parameters): `out/dish_a_p70/*.json`, `arm_info`. Scan 20261017_212836 (plate) and 20261017_213105 (towel), the three runs each (n 48 phase 0, n 48 phase 1, all frames):

| file | arm_info |
|---|---|
| `20261017_212836_scan__n48_p0` | declined: `axis:no clean rim circle (R 25 mm, mad 33.0 mm, arc 12/12)` |
| `20261017_212836_scan__n48_p1` | declined: `axis:no clean rim circle (R 25 mm, mad 23.9 mm, arc 12/12)` |
| `20261017_212836_scan__nall_p0` | declined: `axis:no clean rim circle (R 68 mm, mad 11.0 mm, arc 12/12)` |
| `20261017_213105_scan__n48_p0` | rim fitted: height 18.26 mm, radius 70.35 mm, MAD 2.92 mm, arc 8 |
| `20261017_213105_scan__n48_p1` | rim fitted: height 18.42 mm, radius 69.88 mm, MAD 2.99 mm, arc 9 |
| `20261017_213105_scan__nall_p0` | rim fitted: height 17.94 mm, radius 70.34 mm, MAD 3.01 mm, arc 8 |

- realscans-C11 (frame indices of the variants): `out/<tag>/*__n48_p<phase>.json`, key `frame_indices` (32 of 32 n = 48 files carry it; 48 indices each, e.g. base 20261017_212836 phase 1 starts 1, 7, 13).

## Not copied (in MANIFEST.tsv only, `in_repo` = no): 560 files, 20.45 MB

56 `.jpg`, 4 `.npz`, 1 `.ply`, 499 `.png`: the 499 mask `.png` and 56 crop `.jpg` of the two real scans (images derived from the two real scans), `fused.ply` (7.3 MB fused point cloud of scan 20261002_210342),
and four `.npz` (two SAM 3 dumps, 2.2 and 1.9 MB; two pose-arm arrays). The repository is public, so images and point clouds are not committed; their sha256 is in the manifest.

## Verify

```
# the committed copies (run in this folder)
awk -F'\t' 'NR>1 && $5=="yes" {print $3 "  " $1}' MANIFEST.tsv | sha256sum -c --quiet
# the source files (run in /home/nate/data/foodseg_main/tmp_keep/rc, with the path of this MANIFEST.tsv; rows whose sha256 is '-' were not hashed)
awk -F'\t' 'NR>1 && $3!="-" {print $3 "  " $1}' /path/to/results/realcheck/raw/MANIFEST.tsv | sha256sum -c --quiet --ignore-missing
```

`in_repo`: `yes` = byte-identical copy at that path; `tar:<file>` = member of that `.tar.xz` bundle (lossless, deterministic, member names equal the `path` column, member sha256 as in this manifest) (none in this folder); `no` = manifest only. `mtime` is the file time of the source (local zone, UTC-6; for cluster files the time on the cluster); git keeps no file times.
