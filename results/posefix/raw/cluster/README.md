# Pose-and-depth refinement study: run files fetched from the cluster scratch (bundles)

Fetched 2026-12-04 (MAIN/evidence2) from `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/posefix/` (cluster scratch, purged after 30 days; outside git) as tar streams of the small text files only,
then packed into lossless `.tar.xz` bundles (deterministic; member names equal the `path` column of `MANIFEST.tsv`; the sha256 of every member is in the manifest and was re-checked from the bundle after writing).
Document: `docs/POSE_DEPTH_REFINE.md`. The audit (`par-tracks:results/par_claims/posefix.md`) listed the per-item rows of g_level, B anchored, B_grav, P, b_aligned and the rotation-halved B as not checkable because the local run directories are gone;
these are the copies that still existed on the cluster.

## Contents (5,088 files, 52.8 MB raw, 5.50 MB in 11 bundles)

| bundle | what |
|---|---|
| `runs_resid_glevel.tar.xz` | 506 files. `runs/<arm>/` run files (json, 25 scenes x 2 json per arm): `g_level`, `g_level_g1_cap8`, `g_level_g2`, `g_level_g3`, `g_level_g4`, `g_level_grav`, `ident_grav` (B on the gravity-anchored copies), `ident_rot0.5` (B on the rotation-halved scans); `ident`, `oracle_pose`, `oracle_pose_v0_unsynced`, `shipped_poses`, `shipped_poses_sync` (3 validation scenes each, section 5). `resid/<scene>.json`: the raw outputs of the residual analysis (section 3a, named in the document). `glevel/`: 51 json files (the cluster folder of that name). |
| `v3b_runs_key_<sensor>.tar.xz` | `v3b/runs/<sensor>_<arm>/{metrics,tdsim}/<scene>.json`, 29 tdsim DEV scenes per arm, for the arms of section 8.1: `ident` (B), `ident_grav` (B_grav), `oracle_pose` (P) and, where it exists, `b_aligned`; sensors `lidar` (= iphone_v2), `lidclean`, `v3b_low`, `v3b_nom`, `v3b_high`. `tdsim/` holds the per-item rows, `metrics/` the pose, depth and plane metrics. |
| `v3b_runs_other_<sensor>.tar.xz` | the other arms of section 8.2 (a_icp, b_pg, c_col, e_bias, e_dn, f1 to f4 and their `_grav` variants), same layout. With the key bundles: all 75 run directories (2,175 runs) of the section 8.2 table. |

## Claims these files support

Per-item rows of B_grav, P, b_aligned and of every arm under the v3b sensors (section 8.1 and 8.2 tables), g_level and the gravity-anchored B on iphone_v2 (section 6.5), the rotation-halved B (section 5 / `results/posefix/step3/half_vs_full/`).
The cluster runs of `ident_grav`, `g_level*` and `ident_rot0.5` were written 2026-12-03 01:35 to 01:53, earlier than the local re-runs of 12:42 to 14:25 (`../STATUS_local.md`); whether they are the very runs the document's tables used is not
established here, compare before treating them as the same.

## Not copied (cluster only, sizes from the listing of 2026-12-04, no manifest rows)

`runs/*/` `.npz` (215 files, per-scene binary arrays, about 40 MB per 25-scene arm directory), `v3b/cache`, `v3b/grav`, `v3b/refit` (1,392 non-text files), `v3b_smoke`, `cf/` (cf_exp, cf_gtrot, cf_gttrans, cf_jumponly, cf_nojump, cf_rotonly: 175 json, 2.2 MB, not part of the request),
`grav/`, `half/`, `refit*`, `grid/`, `chk/` (local copies of `grav`, `half`, `grid` are in `../`). The 25-scene DEV arms of section 7 and the TEST arms are not on the cluster (see `../README.md`, LOST).

## Verify

```
# the committed copies (run in this folder)
awk -F'\t' 'NR>1 && $5=="yes" {print $3 "  " $1}' MANIFEST.tsv | sha256sum -c --quiet
# members of the .tar.xz bundles: unpack into a NEW empty directory, then check every member (run in this folder)
mkdir /tmp/unpack_check && for b in $(find . -name '*.tar.xz'); do tar -xJf "$b" -C /tmp/unpack_check; done
awk -F'\t' 'NR>1 && $5 ~ /^tar:/ {print $3 "  " $1}' MANIFEST.tsv | (cd /tmp/unpack_check && sha256sum -c --quiet)
# the source files (run in /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/posefix on the cluster (or after unpacking, in the unpack directory), with the path of this MANIFEST.tsv; rows whose sha256 is '-' were not hashed)
awk -F'\t' 'NR>1 && $3!="-" {print $3 "  " $1}' /path/to/results/posefix/raw/cluster/MANIFEST.tsv | sha256sum -c --quiet --ignore-missing
```

`in_repo`: `yes` = byte-identical copy at that path; `tar:<file>` = member of that `.tar.xz` bundle (lossless, deterministic, member names equal the `path` column, member sha256 as in this manifest); `no` = manifest only. `mtime` is the file time of the source (local zone, UTC-6; for cluster files the time on the cluster); git keeps no file times.
