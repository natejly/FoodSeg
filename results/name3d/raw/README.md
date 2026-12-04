# 3D naming study: scored per-item records (copies from scratch)

Copied 2026-12-04 (MAIN/evidence2) from the MAIN scratch folder `/home/nate/data/foodseg_main/name3d/score/` (outside git): the whole folder, 2,829 files, 60.6 MB.
Plain copies (`yes`, 27 files, 2.74 MB) and lossless `.tar.xz` bundles (`tar:`, 2,801 files, 57.7 MB raw, 1.48 MB packed; one bundle per scratch sub-folder;
member names equal the `path` column, member sha256 in `MANIFEST.tsv`, re-checked from the bundle). Three of the members are over 5 MB on their own (`final_dev/score_dev.json` 11.4 MB, `models5_dev/score_dev.json` 11.3 MB, `models4_dev/score_dev.json` 9.6 MB); they are inside bundles of 0.3 MB.
Nothing in scratch was changed or moved. Document: `docs/NAME_3D.md`. The independent audit (`git show par-tracks:results/par_claims/naming.md`, branch `par-tracks`) took the plate-only and Madima23 values of NAME_3D from these per-item records outside the repository.
The arms are open models according to the study notes (Qwen3-VL, SigLIP2, Uni3D, PointLLM); no API-key, access-token, private-key or e-mail pattern was found in any file (every added file and bundle member was scanned).

## Contents

| path | files | MB |
|---|---|---|
| `(top level)` | 10 | 0.047 |
| `E` | 4 | 1.243 |
| `G3_dev_sam` | 562 | 2.492 |
| `G_dev` | 4 | 0.226 |
| `embed_dev` | 2 | 3.116 |
| `final_dev` | 8 | 11.852 |
| `kcal_models_dev_sam` | 1122 | 5.000 |
| `kcal_q8_dev_sam` | 802 | 3.536 |
| `kcal_test_sam` | 292 | 1.408 |
| `madima` | 3 | 1.150 |
| `models4_dev` | 2 | 9.714 |
| `models5_dev` | 2 | 11.504 |
| `ng` | 3 | 3.549 |
| `pllm_dev` | 2 | 1.171 |
| `q8_dev` | 4 | 4.372 |
| `real_final` | 1 | 0.010 |
| `real_partial` | 1 | 0.006 |
| `report_dev` | 3 | 0.194 |
| `test_once` | 2 | 0.036 |

- `score_dev.json`, `score_test.json`, `score_real.json`, `score_ng.json` (`records.gt|sam`): per-item scored records of the arms (the audit's per-item records); `final_dev` holds the frozen DEV set (A5 and the narrow rule), `models4_dev` / `models5_dev` the four- and five-VLM grids, `q8_dev`, `embed_dev`, `pllm_dev` (PointLLM / Uni3D), `E` (arm E), `ng` (nightgen-val), `madima` (Madima23), `test_once` (TEST, run once), `G_dev` (Bayes arm G).
- `kcal_*_sam/` (`reprice/ov`, `reprice/runs`): the re-priced per-scene kcal records of the DEV (two model sets, G3) and TEST runs (the audit: per-scan kcal needs the re-priced stored runs).
- `*.log` (top level): the scoring logs.

## Claims these files support (audit ids of `results/par_claims/naming.md`)

The plate-only and Madima23 values of docs/NAME_3D.md (e.g. the A5 DEV/TEST plate gains, Madima23 N = 34 items clustered by meal) and the SAM-condition all-item statistics; the committed summaries are `results/name3d/{dev,test,E,ng,madima,real}/`.

## Not copied (MANIFEST.tsv, `in_repo` = no)

`report_dev/size_plot_dev.png` (0.17 MB chart; the committed `results/name3d/dev/size_plot_dev.png` is the published copy).

## Verify

```
# the committed copies (run in this folder)
awk -F'\t' 'NR>1 && $5=="yes" {print $3 "  " $1}' MANIFEST.tsv | sha256sum -c --quiet
# members of the .tar.xz bundles: unpack into a NEW empty directory, then check every member (run in this folder)
mkdir /tmp/unpack_check && for b in $(find . -name '*.tar.xz'); do tar -xJf "$b" -C /tmp/unpack_check; done
awk -F'\t' 'NR>1 && $5 ~ /^tar:/ {print $3 "  " $1}' MANIFEST.tsv | (cd /tmp/unpack_check && sha256sum -c --quiet)
# the source files (run in /home/nate/data/foodseg_main/name3d/score, with the path of this MANIFEST.tsv; rows whose sha256 is '-' were not hashed)
awk -F'\t' 'NR>1 && $3!="-" {print $3 "  " $1}' /path/to/results/name3d/raw/MANIFEST.tsv | sha256sum -c --quiet --ignore-missing
```

`in_repo`: `yes` = byte-identical copy at that path; `tar:<file>` = member of that `.tar.xz` bundle (lossless, deterministic, member names equal the `path` column, member sha256 as in this manifest); `no` = manifest only. `mtime` is the file time of the source (local zone, UTC-6; for cluster files the time on the cluster); git keeps no file times.
