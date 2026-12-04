# Low-ring study: per-scene run files of the arms (copies from scratch)

Copied 2026-12-04 (MAIN/evidence2) from the MAIN scratch folder `/home/nate/data/foodseg_main/lowring/out/` (outside git): the whole folder, 1,200 files,
13.7 MB. The files here are byte-identical copies at the same relative paths (relative to `lowring/out/`); each copy was re-hashed after copying (sha256),
nothing in scratch was changed or moved. Document: `docs/LOW_RING.md`. The independent audit (`git show par-tracks:results/par_claims/lowring.md`, branch `par-tracks`)
read these files from scratch for its check that the learned correction was off in every arm (lowring-C02); the earlier batch (`results/lowring/raw/`, commit 77ff9a1b)
had left them out for size and listed them as "not copied".

## Contents (1,200 files, 13.71 MB, plus MANIFEST.tsv)

Per-scene run files of the study's arms (volume pipeline runs on the low-ring scans; `out/<arm>/...` in the scratch folder, here `<arm>/...`):

| path | files | MB |
|---|---|---|
| `T0` | 120 | 1.383 |
| `T0_so` | 120 | 1.400 |
| `T2` | 120 | 1.375 |
| `T2_so` | 120 | 1.390 |
| `T6` | 120 | 1.365 |
| `T6_so` | 120 | 1.354 |
| `T6_v2` | 120 | 1.364 |
| `T6s` | 120 | 1.361 |
| `T6s_so` | 120 | 1.358 |
| `T6s_v2` | 120 | 1.362 |

`MANIFEST.tsv`: path, bytes, sha256, scratch mtime, `in_repo` for all 1,200 files of the folder (all `yes`).

## Claims these files support (audit ids of `results/par_claims/lowring.md`; docs/LOW_RING.md)

- lowring-C02 (the learned correction was off in every arm: the stored run configuration and the per-item volume fields of these run files). The audit read them from scratch;
  they are traceable from here now. The other lowring claims trace to the files of `results/lowring/raw/` (batch 77ff9a1b) and to committed summaries.

## Not copied

Nothing: every file of `lowring/out/` is here. Not part of this folder (and not copied by anyone): `lowring/STATUS.md` (10 KB, cited in docs/LOW_RING.md 1.9), `pilot/` (232 MB),
`dry/`, `dry2/`, `stock_specs/`, `arm_meta/`, `vol_sam/`, `gtinfo.json`, `dry_summary.json` (see `results/lowring/raw/README.md`).

## Verify

```
# the committed copies (run in this folder)
awk -F'\t' 'NR>1 && $5=="yes" {print $3 "  " $1}' MANIFEST.tsv | sha256sum -c --quiet
# the source files (run in /home/nate/data/foodseg_main/lowring/out, with the path of this MANIFEST.tsv; rows whose sha256 is '-' were not hashed)
awk -F'\t' 'NR>1 && $3!="-" {print $3 "  " $1}' /path/to/results/lowring/raw/out/MANIFEST.tsv | sha256sum -c --quiet --ignore-missing
```

`in_repo`: `yes` = byte-identical copy at that path; `tar:<file>` = member of that `.tar.xz` bundle (lossless, deterministic, member names equal the `path` column, member sha256 as in this manifest) (none in this folder); `no` = manifest only. `mtime` is the file time of the source (local zone, UTC-6; for cluster files the time on the cluster); git keeps no file times.
