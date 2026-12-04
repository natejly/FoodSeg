# Heat-map study: per-scene summaries (copies) and a manifest of the scratch mirror

Copied 2026-12-04 (MAIN/evidence2). Source: the per-scene mirror of the cluster outputs, `/home/nate/data/foodseg_main/tmp_keep/heat`
(1,608 files, 1.18 GB; a copy of the volatile `/tmp/heat`, outside git). Document: `docs/HEATMAP_CONSENSUS.md`. The independent audit
(`git show par-tracks:results/par_claims/heat.md`, branch `par-tracks`) read these files from the mirror because they were not in git.
The mirror is far too large to commit, so only the compact per-scene summaries the audit used are copied (byte-identical, same relative paths,
each copy re-hashed after copying); `MANIFEST.tsv` lists every file of the mirror so that the scratch copy can be verified later.

## Contents (96 files, 2.2 MB, plus MANIFEST.tsv)

- `single/<scene>.heat.json` (25 DEV scenes of the single-item dump), `food/<scene>.heat.json` (40 DEV food scenes), `test/field/<scene>.heat.json` (29 TEST
  scenes): 94 files, 122 KB, the per-scene record of `pipeline/eval/heat_field.py`: `cloud_max_dev_m` (rebuilt fused cloud against the baseline cloud),
  `baseline_check` (`mine` and `ref` item volumes of the baseline re-run), names, counts, volume summaries per arm.
- `rep/single/diag.json`, `rep/test/diag.json` (0.92 and 1.1 MB; 25 DEV and 29 TEST scenes): per-scene diagnostics (point accuracies with and without the
  normalisation, per-name AUC, Brier, NLL, entropy) written by `pipeline/eval/heat_report.py diag`; `results/heat/single/diag.md` and `results/heat/test/diag.md`
  aggregate them (the audit reproduced the all-scene values from these files).
- `MANIFEST.tsv`: path, bytes, sha256, mtime (mirror file time when the manifest was made) and `in_repo` for all 1,608 files of the mirror.

## Claims these files support (audit ids of `results/par_claims/heat.md`)

- heat-C02 (docs/HEATMAP_CONSENSUS.md, the identity check of `eval.heat_field`: cloud point-for-point identical, max deviation 0.0 m, item volumes within 4.4e-16).
  The audit marked it UNTRACEABLE because no committed file carried these values; they are in the 94 `.heat.json`. Check run on these copies: `cloud_max_dev_m`
  is 0.0 in 94 of 94 files; the largest `|mine / ref - 1|` of the item volumes is 4.44e-16 (DEV single, 25 scenes, 86 items), 4.44e-16 (DEV food, 40 scenes,
  131 items) and 2.22e-16 (TEST, 29 scenes, 115 items), as in the audit file.
- heat-C03 (AUC / entropy-tercile statements of the "raw evidence" section; plate-only re-aggregation of the audit, `results/par_claims/scripts/heat_03_h1_plates.py`
  on branch `par-tracks`): `rep/single/diag.json`, `rep/test/diag.json`.
- The other audited heat claims (C04, C14, ...) trace to committed files under `results/heat/` and need nothing from here.

## Not copied (in MANIFEST.tsv only, `in_repo` = no): 1,512 files, 1.18 GB

601 `.npz` (1.07 GB: per-scene heat fields, volume, label, lift and segmentation arrays; 68 under `ng/dumproot/` are empty placeholders), 6 `.pkl` (90 MB,
under `h6/` and `ng/h6/`), 851 other `.json` (18.9 MB: scored per-scene run files under `volseg/out/`, `out/` and `test/out/`, H6 outputs under `h6/` and `ng/`,
manifests, `rep/food/diag.json` 1.5 MB, `truth.json` 0.2 MB), 21 `.md`, 17 `.txt`, 3 `.py`, 2 `.jsonl`, 4 `.png` (2.7 MB), 2 `.log`, 2 `.sh`, 2 `.stdout`,
1 `.fail`. The single `smoke/s901000.heat.json` is the output of a pipeline smoke run (scene s901000 is also in `single/` and `food/`) and is manifest-only.

## Verify

```
# the committed copies (run in this folder)
awk -F'\t' 'NR>1 && $5=="yes" {print $3 "  " $1}' MANIFEST.tsv | sha256sum -c --quiet
# the whole mirror (run in /home/nate/data/foodseg_main/tmp_keep/heat, with the path of this MANIFEST.tsv)
awk -F'\t' 'NR>1 {print $3 "  " $1}' /path/to/results/heat/raw/MANIFEST.tsv | sha256sum -c --quiet
```
