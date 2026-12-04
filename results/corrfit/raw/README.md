# Correction refit study: the stored SAM-mask rung-B run files of the 25 DEV scenes (copies from the cluster scratch)

Fetched 2026-12-04 (MAIN/evidence2) from `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/volseg/out/sam/B/segbench/` (cluster scratch, purged after 30 days; outside git): the 25 per-scene run json files,
byte-identical, each re-hashed after writing. Document: `docs/CORRECTION_REFIT.md` (line 99: with SAM masks on 25 DEV scenes, 78 matched items, the median per-item APE goes 14.8 -> 17.9; `results/corrfit/frozen_check.txt` names this folder
as its source). The audit (`par-tracks:results/par_claims/corrfit.md`) listed "SAM-mask DEV-25 per-item rows (cluster-only)" as not checked.

## Contents (25 files, 0.34 MB)

`segbench/<scene>.json` (25 scenes): per scan the run configuration, `items` (86 items in all; every item carries `volume_pipeline_ml` and `volume_ml`, the raw and the corrected volume that `frozen_check.txt` compares) and `totals`. The pairing with the truth that
gives the 78 matched items is done by `frozen_check` (not rerun here).

## Not copied (manifest rows with `-` sizes, `in_repo` = no)

`segbench/<scene>.lift.npz` (25 files, about 39.5 MB together, per-scene lift feature arrays; sizes were not listed per file).

## Not traceable

The smoke-test numbers of corrfit F.5.4 that the audit names as "/tmp only" were not part of this fetch and were not searched for; they are presumed lost with the volatile folder.

## Verify

```
# the committed copies (run in this folder)
awk -F'\t' 'NR>1 && $5=="yes" {print $3 "  " $1}' MANIFEST.tsv | sha256sum -c --quiet
# the source files (run in $S/volseg/out/sam/B on the cluster, with the path of this MANIFEST.tsv; rows whose sha256 is '-' were not hashed)
awk -F'\t' 'NR>1 && $3!="-" {print $3 "  " $1}' /path/to/results/corrfit/raw/MANIFEST.tsv | sha256sum -c --quiet --ignore-missing
```

`in_repo`: `yes` = byte-identical copy at that path; `tar:<file>` = member of that `.tar.xz` bundle (lossless, deterministic, member names equal the `path` column, member sha256 as in this manifest) (none in this folder); `no` = manifest only. `mtime` is the file time of the source (local zone, UTC-6; for cluster files the time on the cluster); git keeps no file times.
