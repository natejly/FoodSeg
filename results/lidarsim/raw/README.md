# LiDAR simulator study (v3b): SAM-mask per-item rows and per-item budget rows (bundles from the cluster scratch)

Fetched 2026-12-04 (MAIN/evidence2) from `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/lidarsim/` (cluster scratch, purged after 30 days; outside git) as tar streams of the json files, packed into two lossless `.tar.xz` bundles
(deterministic; member names equal the `path` column of `MANIFEST.tsv`; member sha256 re-checked from the bundles after writing). Document: `docs/LIDAR_SIM_V3.md` (cluster scratch paragraph, line 264). The audit
(`par-tracks:results/par_claims/lidarsim.md`) listed "SAM-mask rows ... per-item budget rows" as not committed and computed the plate-only values from GT-mask proxies.

## Contents (1,030 files, 12.2 MB raw, 1.49 MB packed)

| bundle | what |
|---|---|
| `sb_B_P_tdsim.tar.xz` | `sb/<sensor>/{B,P}/tdsim/<scene>.json` (29 DEV tdsim scenes each, 232 files): the surfbias outputs with the per-item budget rows (rung B for lidar, lidclean, v3b_low, v3b_nom, v3b_high; rung P for lidar, lidclean, v3b_nom). The audit named `$S/lidarsim/sb` as the home of the per-item budget rows. |
| `runs_sam_tdsim.tar.xz` | `runs/<arm>_sam/tdsim/<scene>.json` (57 tdsim scenes each, 798 files): the SAM-mask volume runs of the arms lidar, lidclean, td, v3_, v3a, v3p (and its g16, g36, noanchornoise, noleak variants), v3b_low, v3b_nom, v3b_nom_g36, v3b_high (DEV = 29 of the 57 scenes). |

## Claims these files support

The SAM-mask rows of the tables of docs/LIDAR_SIM_V3.md (section 8 to 12 headline tables, "signed bias" under SAM masks, e.g. v3b low / nominal / high and the v3 plate preset) and the per-item budget components of the surfbias tables for the v3b sensors
(`results/surfbias/jitter/`, the audit's "components: not computable"). Plate-only SAM-mask values can now be computed from these rows (not done here).

## Not copied

`runs/*_gt/` (GT-mask rows; the per-item rows are committed as `results/corrfit_policy/sensor_*_items.csv`), `var/` (the simulated scan variants), `lists/`, logs, code directories. Not listed per file.

## Verify

```
# the committed copies (run in this folder)
awk -F'\t' 'NR>1 && $5=="yes" {print $3 "  " $1}' MANIFEST.tsv | sha256sum -c --quiet
# members of the .tar.xz bundles: unpack into a NEW empty directory, then check every member (run in this folder)
mkdir /tmp/unpack_check && for b in $(find . -name '*.tar.xz'); do tar -xJf "$b" -C /tmp/unpack_check; done
awk -F'\t' 'NR>1 && $5 ~ /^tar:/ {print $3 "  " $1}' MANIFEST.tsv | (cd /tmp/unpack_check && sha256sum -c --quiet)
# the source files (run in $S/lidarsim on the cluster (or after unpacking, in the unpack directory), with the path of this MANIFEST.tsv; rows whose sha256 is '-' were not hashed)
awk -F'\t' 'NR>1 && $3!="-" {print $3 "  " $1}' /path/to/results/lidarsim/raw/MANIFEST.tsv | sha256sum -c --quiet --ignore-missing
```

`in_repo`: `yes` = byte-identical copy at that path; `tar:<file>` = member of that `.tar.xz` bundle (lossless, deterministic, member names equal the `path` column, member sha256 as in this manifest); `no` = manifest only. `mtime` is the file time of the source (local zone, UTC-6; for cluster files the time on the cluster); git keeps no file times.
