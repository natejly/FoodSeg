# SAM prompting study (samprompt2): the P0 2D metrics and the dump timings (copies / extract from the cluster scratch)

Fetched 2026-12-04 (MAIN/evidence2) from `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sp2/` (cluster scratch, purged after 30 days; outside git). Document: `docs/SAM_PROMPTING.md` (line 45, the P0 2D metrics of DEV and nightgen-val;
line 92, the runtimes, from which `docs/FROZEN_AUDIT.md` line 115 prices P3fg). The audit (`par-tracks:results/par_claims/samprompt2.md`, samprompt2-C03) marked line 45 UNTRACEABLE ("none committed"); line 92 rests on the field `sp2_timing_s` of the dumps.

## Contents (3 files, 0.27 MB)

- `m2d/P0.json` (15.7 KB, copy): P0 2D metrics on the DEV dump, `per_scene` 40 scenes and a `summary`; `m2d/P0_B.json` (12.6 KB, copy): the same for the nightgen-val dump (`dump` = `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sp2/baseB`), `per_scene` 32 scenes and a `summary`. Both byte-identical.
- P0.json (DEV, 40 scenes): `summary` keys `n_scenes`, `n_items`, `merged_item_share`, `merged_diff_share`, `missed_share`, `clean_share`, `mean_best_iou`, `iou50_share`, `merged_mask_share`, `fp_mask_share`, `masks_per_item`, `name_wrong_area_share`, `name_wrong_area_of_all`, `name_right_area_of_all`, `det_wrong_major_share`, `det_right_major_share`, `top1_wrong_major_share`, `top1_right_major_share`
- P0_B.json (nightgen-val, 32 scenes): `summary` keys `n_scenes`, `n_items`, `merged_item_share`, `merged_diff_share`, `missed_share`, `clean_share`, `mean_best_iou`, `iou50_share`, `merged_mask_share`, `fp_mask_share`, `masks_per_item`, `name_wrong_area_share`, `name_wrong_area_of_all`, `name_right_area_of_all`, `det_wrong_major_share`, `det_right_major_share`, `top1_wrong_major_share`, `top1_right_major_share`
- `sp2_timing_s.tsv` (EXTRACT, not a copy): one row per dump file `dump/*/*/*.npz`, `dumpB/*/*/*.npz`, `dumpT/*/*/*.npz` (1,359 files) with the file's bytes, its mtime (epoch) and the field `sp2_timing_s` copied verbatim from the `index` member of the npz (read with
  `unzip -p <npz> index.npy | tr -d '\000' | grep -o '"sp2_timing_s": {[^}]*}'` on the login node, no python). 930 files carry the field (keys `crop`, `full`, `p3_crop`, `p3_full`, `p4`, `p4c`, `tiles`); 429 carry none (dump directories: `dump/p4b`, `dump/p6`, `dump/p6p`, `dump/p7a`, `dump/p7b`, `dump/p7x3`, `dump/p7x4`, `dump/p8a`, `dump/p8aT`, `dump/p8b`, `dump/p8c`).
  The field is the timing of the whole call that wrote the dump (the same dict in all arms of that call). TEST (`dumpT/p3fg`): 29 scenes with the field, mean of the sum of all its entries 14.0 s per scene (min 4.0, max 33.1); this is the sum of the stored entries, no attribution to arms is made here.

## Claims these files support

- samprompt2-C03 / SAM_PROMPTING.md line 45: the stored metrics of the nightgen-val dump are in `m2d/P0_B.json` (the figure 0.978 of line 45 occurs in it as a stored number; the DEV figure 0.973 occurs in `P0.json`). Percentages of line 45 are stored as fractions; they were not recomputed here.
- SAM_PROMPTING.md line 92 (runtimes): `sp2_timing_s.tsv`; the 17 s per scene of P3fg on TEST and the DEV 60 s per scene have to be read from the entries above (the audit did not recompute them either).

## Check run on these copies (2026-12-04, stored values read from the `summary` blocks, nothing recomputed)

- `P0_B.json` (nightgen-val, 32 scenes, 2664 items): `merged_item_share` 0.0000, `mean_best_iou` 0.9780, `name_wrong_area_share` 0.3635; keys whose stored value reads 90.3 % when multiplied by 100: ['top1_right_major_share']. Line 45 gives 0.0 % / 0.978 / 36.3 % / 90.3 %.
- `P0.json` (DEV, 40 scenes, 2928 items): `merged_item_share` 0.0010, `mean_best_iou` 0.9731, `name_wrong_area_share` 0.3477; keys that read 98.7 %: ['top1_right_major_share']. Line 45 gives 0.1 % / 0.973 / 34.8 % / 98.7 % for DEV.

## Not copied

The dump `.npz` files themselves (978 under `dump/*/*/` plus `dumpB/`, `dumpT/`: 2.41 GB in all; SAM 3 detections per frame, bulk arrays); their names, sizes and times are the first three columns of `sp2_timing_s.tsv`.

## Verify

```
# the committed copies (run in this folder)
awk -F'\t' 'NR>1 && $5=="yes" {print $3 "  " $1}' MANIFEST.tsv | sha256sum -c --quiet
# the source files (run in $S/sp2 on the cluster, with the path of this MANIFEST.tsv; rows whose sha256 is '-' were not hashed)
awk -F'\t' 'NR>1 && $3!="-" {print $3 "  " $1}' /path/to/results/sp2/raw/MANIFEST.tsv | sha256sum -c --quiet --ignore-missing
```

`in_repo`: `yes` = byte-identical copy at that path; `tar:<file>` = member of that `.tar.xz` bundle (lossless, deterministic, member names equal the `path` column, member sha256 as in this manifest) (none in this folder); `no` = manifest only. `mtime` is the file time of the source (local zone, UTC-6; for cluster files the time on the cluster); git keeps no file times.
