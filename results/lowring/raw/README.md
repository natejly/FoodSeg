# Low-ring study: raw per-item evidence (copies from scratch)

Copied 2026-12-04 (MAIN/evidence2) from the MAIN scratch folder `/home/nate/data/foodseg_main/lowring/` (outside git), sub-folders
`oracle/`, `cov/`, `gtcheck/`, `repro/`. The files here are byte-identical copies at the same relative paths; each copy was re-hashed
after copying, nothing in scratch was changed or moved. Document: `docs/LOW_RING.md`. The independent audit
(`git show par-tracks:results/par_claims/lowring.md`, branch `par-tracks`) had to read these files from scratch because they were not in
git; this folder makes the figures it recomputed traceable.

## Contents (206 files, 0.24 MB)

| path | files | what it is |
|---|---|---|
| `oracle/s<scene>.json` | 40 | oracle ceiling per scene (`pipeline/eval/lowring_oracle.py`): 21 plate scenes with 66 plate items and 19 bowl scenes (122 items in all). Per item `gt_ml`, `env_el0_ml`, `env_el15_ml`, `residual_el0_pct`, `residual_el15_pct` (unseeable residual (O_env - V_true) / V_true), `seeable0_frac`, `seeable15_frac`, contact flags; per scene `n_dirs` (256 view directions), `n_dirs_el15`, `pitch_m` |
| `oracle/run.log` | 1 | printout of the oracle run (per scene, per item) |
| `cov/<arm>/s<scene>.json` | 160 | coverage of the seeable surface samples per item (`cov15`, `cov0`, counts) and pooled; arms T0, T2, T6, T6s, 40 scenes each; clean depth, GT poses (`scripts/bouchet/lowring_cov.sbatch`) |
| `gtcheck/<arm>.json` | 4 | GT-pose gate, one record per scan: `max_t_err_m`, `max_rot_err_deg`, `ok`, pose drift (`scripts/bouchet/lowring_gtcheck.sbatch`) |
| `repro/T2.json` | 1 | T0 reproduction by the shared frames of T2, one record per scene (gate of docs/LOW_RING.md 0.6.2): clean-depth differences, frames and pixels with mask differences, `reproduces` (`scripts/bouchet/lowring_repro.sbatch`) |
| `MANIFEST.tsv` | 1 | path, bytes, sha256, scratch mtime, `in_repo` for all 246 files of the four folders |

## Claims these files support (audit ids of `results/par_claims/lowring.md`; docs/LOW_RING.md)

- lowring-C04 (section 1.2, hidden + far against the el >= 15 oracle ceiling), lowring-C06 (section "Oracle ceiling", unseeable residual and its heavy tail), lowring-C14 (residual after complete coverage; share held by the heaviest items): `oracle/`.
- lowring-C07 (section "Coverage", coverage per arm, the 0.95 statement): `cov/`.
- lowring-C08 (section 1.4, pose table and B - P gaps from the gtcheck files, gate ok): `gtcheck/`.
- lowring-C15 ("T0 reproduction ... verified ... on all 40 by the shared frames of T2"): `repro/T2.json`. The audit names it as the only record of this check.

## Checks run on these copies (2026-12-04)

`oracle/`: 40 scenes, 66 plate items in 21 plate scenes. `cov/`: 40 scenes in each of the 4 arms. `gtcheck/`: `ok` in 40 of 40 scans in every arm
(largest translation error 3.7e-16 m). `repro/T2.json`: 40 scenes; `reproduces` is false in 34 (the declared gate is not met), the largest
clean-depth difference is 0.0640 m, 20 scenes have mask differences of at most 4 pixels. These agree with the statements of the audit file (C15).

## Not copied (in MANIFEST.tsv only, `in_repo` = no)

`oracle/s<scene>.npz`, 40 files, 9.6 MB: per item 8,000 surface sample points (xyz) with visibility flags. Bulk arrays derived from the third-party
meshes, so only their sha256 is kept; they can be regenerated with `pipeline/eval/lowring_oracle.py`.

## Verify

```
# the committed copies (run in this folder)
awk -F'\t' 'NR>1 && $5=="yes" {print $3 "  " $1}' MANIFEST.tsv | sha256sum -c --quiet
# the scratch folder including the .npz (run in /home/nate/data/foodseg_main/lowring, with the path of this MANIFEST.tsv)
awk -F'\t' 'NR>1 {print $3 "  " $1}' /path/to/results/lowring/raw/MANIFEST.tsv | sha256sum -c --quiet
```

`mtime` is the scratch file time (local, UTC-6) when the copy was made; git keeps no file times.

## Other files of the scratch study folder, not part of this batch (not copied, not hashed)

`out/` (1,200 per-scene run files of the arms, 13.7 MB; the audit's check that the learned correction was off in every arm, lowring-C02, reads them),
`pilot/` (1,940 files, 232 MB), `dry/` and `dry2/` (14.8 and 4.3 MB), `stock_specs/` (5.7 MB), `arm_meta/` (3.4 MB), `vol_sam/` (0.45 MB),
`STATUS.md` (10 KB, cited in docs/LOW_RING.md 1.9), `gtinfo.json` (23 KB), `dry_summary.json` (102 KB).
