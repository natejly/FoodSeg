# Crop-naming study: per-item names and usage (cost) files of every arm (copies from the cluster scratch)

Fetched 2026-12-04 (MAIN/evidence2) from `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/cropname/` (cluster scratch, purged after 30 days; outside git) with one tar stream; byte-identical files at the same relative
paths, each re-hashed after writing. Document: `docs/CROP_NAMING.md` (raw outputs `$S/cropname/out{,_hr}/<tag>/<split>/{names,cands,usage}.json, calls.jsonl`, line 131; raw per-stage counts, line 114).
The audit (`par-tracks:results/par_claims/naming.md`) marked the per-item rows of the arms, the cost per scan, the arm set recall of L104 and the 20-failure sheet of L105 as untraceable.

## Contents (20 files, 0.93 MB)

`out/<tag>/<split>/names.json` (per-instance names of every arm of the tag, 35 to 166 KB) and `usage.json` (per-stage call and token counts and wall seconds, 1 to 3.5 KB) for the 10 tag / split directories:

| file | model | n_scenes | wall_s |
|---|---|---|---|
| `out/foodr1c/dev/usage.json` | foodr1c | 40 | 215.2 |
| `out/foodr1t/dev/usage.json` | foodr1t | 40 | 536.8 |
| `out/fr_448/test/usage.json` | fr | 29 | 55.6 |
| `out/q32_896/test/usage.json` | q32 | 29 | 371.2 |
| `out/q8_448/test/usage.json` | q8 | 29 | 60.2 |
| `out/q8_896/test/usage.json` | q8 | 29 | 153.5 |
| `out/qwen32b/dev/usage.json` | qwen32b | 40 | 479.3 |
| `out/qwen8b/dev/usage.json` | qwen8b | 40 | 197.3 |
| `out_hr/qwen32b/dev/usage.json` | qwen32b | 40 | 452.6 |
| `out_hr/qwen8b/dev/usage.json` | qwen8b | 40 | 200.3 |

Keys of a `usage.json`: `model`, `think`, `n_scenes`, `wall_s`, `stages`.

## Manifest only (20 files, 14.0 MB; `in_repo` = no, sha256 `-` because the files were not fetched, sizes from the cluster listing)

`cands.json` (retrieval candidate lists, 0.35 to 1.29 MB each) and `calls.jsonl` (every raw model call, 0.28 to 1.56 MB each) of the same 10 directories.

## Claims these files support and what is not traceable

- The per-item rows of the crop-naming arms (names per instance) are in `names.json`; plate-only paired CIs of CROP_NAMING need these names together with the truth and the scene vessel (the scoring was not rerun here).
- Cost per scan (L114: the recommended arm about 23 calls, 40 k prompt tokens, about 1.9 s GPU per scan; 32B about 2.3 times): the per-stage counts and wall seconds are in the `usage.json` files above. The N0 side of L114 (1 call, about 1.4 k prompt tokens, 0.17 s) is NOT in these files (the string `N0` does not occur in any of the 10).
- LOST: the 20-failure sheet of L105 ("`/tmp` sheet not kept", the document says so itself; nothing named `*sheet*`, `*fail*` or `*rows*` exists to depth 3 under `$S/cropname`). The sampled failures (seed 1, Qwen3-VL-8B plate-pass arm on DEV) were judged by one rater from that sheet; the judgements in the document cannot be checked. They could be redrawn from `names.json` and the truth only if the draw is reproducible, which the document does not specify beyond "seed 1".

## Verify

```
# the committed copies (run in this folder)
awk -F'\t' 'NR>1 && $5=="yes" {print $3 "  " $1}' MANIFEST.tsv | sha256sum -c --quiet
# the source files (run in $S/cropname on the cluster, with the path of this MANIFEST.tsv; rows whose sha256 is '-' were not hashed)
awk -F'\t' 'NR>1 && $3!="-" {print $3 "  " $1}' /path/to/results/cropname/raw/MANIFEST.tsv | sha256sum -c --quiet --ignore-missing
```

`in_repo`: `yes` = byte-identical copy at that path; `tar:<file>` = member of that `.tar.xz` bundle (lossless, deterministic, member names equal the `path` column, member sha256 as in this manifest) (none in this folder); `no` = manifest only. `mtime` is the file time of the source (local zone, UTC-6; for cluster files the time on the cluster); git keeps no file times.
