# Archive plan: the sealed test and the development tables (2026-12-04; written, not executed)

Scratch is purged 30 days after a file is written (`getquota`: roberts:scratch, Backup No, Purged 30 days); the project fileset is backed up and not purged. The sealed run's scans and outputs exist on scratch only. Thesis deliverables are due 2026-12-17; the first purge date is 16 days later. Sizes: one read-only ssh call, 2026-12-04 13:17 CST (`du -sk`, `getquota`, `df`).

| tree on `$S` | GiB | first write (COORDINATION.md, CST) | earliest purge | holds |
|---|---|---|---|---|
| nightgen2 | 147.0 | 12-03 ~15:00 plan, generation from 16:10 | 2027-01-02 | manifest, plan, settled specs, stock scans and gt, v3b variants |
| confirmcap | 22.0 | 12-03 20:50 | 2027-01-02 | T2 re-renders (8 low frames per scene), QA records `qa`, `qa_tol`, lists |
| frozen | 16.8 | 12-03 20:43 (DEV dry run) | 2027-01-02 | deployed code, DEV runs; `frozen/confirm` (15.8) = the sealed run: masks, names, per-scene runs, score tables, from 12-04 05:11 (purge 2027-01-03) |
| valcap | 7.3 | 12-04 09:55 | 2027-01-03 | T2 captures of the 107 validation plate scenes |
| valdev | 0.5, growing | 12-04 12:09 | 2027-01-03 | frozen arms on 95 validation scenes (running) |
| lowring | 4.2 | 12-03 ~13:05 | 2027-01-02 | low-ring study, 40 DEV scenes |
| famm | 5.9, growing | 12-04 ~09:55 | 2027-01-03 | family M code and runs; its sealed-set trigger writes here |
| **total** | **203.7** | | | `frozen/confirm` and the sealed run still grow until `RUN_DONE` (expected 20:00-23:30 CST 12-04) |

The dates are estimates from the log. The ssh call did not read file times (directory birth time is not exposed on this NFS; the directory mtimes only show the last write, e.g. nightgen2 12-04 05:37 EST). A file is purged 30 days after its own write, so a tree starts to lose files on its date; step 0 below measures the real oldest write. Also on scratch and not sized here: `$S/poolwide` (the meshes the scenes were built from, docs/POOL_WIDENING.md; MetaFood3D is CC BY-NC: keep it private on `$P`, never in git).

## Where it fits
- **`$P`** (project): group quota 4096 GiB, 2546 used, 1.6 TiB free; **file count 4,647,072 of 5,000,000 (93 %, `getquota` warns)**. Space is no problem, the file count is. The hashed sealed trees alone are 298,110 files (SEAL.json `trees`), so archive as tar files only (about 15 files with checksums; headroom is 352,928 files) and never copy per-scene files to `$P`.
- **This machine**: 63 GB free of 916 GB (93 % full, `df`, 2026-12-04), of which 23-36 GB are reserved for the scan session (docs/REAL_SESSION.md wants 40 GB free that morning). Room for the gzipped K1 only if it measures below about 15 GB; never for the scans.

## What to keep, by claim
| to do this later | needs | where |
|---|---|---|
| read, re-test and audit the sealed result | `SEAL.json`, lists, published rows, code tag `seal/c07844f3`, the three untracked data files (see `results/provenance/sealed_data_files.tsv`) | git (after the force-add decision) |
| recompute rows from saved masks and names | **K1**: `$S/frozen/confirm` (15.8 GiB now) + `confirmcap/{qa,qa_tol}` + `nightgen2/{manifest.jsonl,plan,gen/specs}` (scene specs, seeds, settled specs; small, size not measured) | `$P` tar: 15.8 GiB + small parts before gzip |
| re-run the frozen arms, or check the `SEAL.json` tree digests byte for byte | **K3**: the scans, `nightgen2` + `confirmcap` (169 GiB, includes non-sealed scenes) | `$P` tar, not local |
| rebuild the development tables | **K2**: valcap, valdev, famm, lowring (17.9 GiB); their score rows are already in git | `$P` tars |

**Scans are re-renderable only within a tolerance, not byte for byte** (what the documents state). The T2 capture is the low-ring re-render of the settled stock spec, physics not re-run (docs/CONFIRM_PREREG.md 2.1; docs/LOW_RING.md). docs/CONFIRM_CAPTURE.md section 4 (validation on non-sealed scenes): a re-render matched an existing T2 scan only to noisy depth 6.3e-5 m, clean depth 4.8e-4 m (one edge pixel), instance masks 1 pixel, RGB 8 grey levels (JPEG); the T0 re-render of three stock scenes (s902000, s930000, s960000) gave clean depth <= 9.3e-5 m with identical masks, poses and volumes. So a re-render can re-score but cannot reproduce the sealed digests, and it needs the settled specs, the meshes and the renderer. No document claims a scene can be regenerated from its seed alone (the seed is only checked against `gt.json`, B20). Weights: the cluster scripts read `$P/checkpoints` (project, not purged); confirm that the 30 files of the seal's weight check are there.

## Dates
Copy K1 right after `RUN_DONE` and the planner's go (the run is not repeatable: the pre-registration allows the one command only); K2, K3 and the `famm` sealed outputs when their jobs end. Target: all tars verified on `$P` by **2026-12-14**, before the deliverable; hard stop **2026-12-28**, five days before the first purge (2027-01-02). Files rewritten later restart their clock; do not rely on touching files to defer a purge.

## Commands (CPU jobs, not on the login node)
```bash
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; A=$P/archive_2026-12; mkdir -p $A
# 0  real oldest write per tree (firms up the dates above)
sbatch -p day -c1 --mem=2G -t 4:00:00 -J arch_age --wrap "for t in nightgen2 confirmcap frozen valcap valdev lowring famm poolwide; do echo \$t \$(find $S/\$t -type f -printf '%TY-%Tm-%Td\n' | sort | head -1); done > $A/oldest_write.txt"
# 1  K1, after $S/frozen/confirm/RUN_DONE
sbatch -p day -c2 --mem=4G -t 8:00:00 -J arch_k1 --wrap "cd $S && tar -czf $A/k1_sealed.tar.gz frozen/confirm confirmcap/qa confirmcap/qa_tol nightgen2/manifest.jsonl nightgen2/plan nightgen2/gen/specs && cd $A && sha256sum k1_sealed.tar.gz > k1_sealed.tar.gz.sha256"
# 2  K2 + K3, one job per tree (tar only: the scans are already compressed)
for t in valcap valdev famm lowring confirmcap nightgen2; do sbatch -p day -c2 --mem=4G -t 12:00:00 -J arch_$t --wrap "cd $S && tar -cf $A/$t.tar $t && cd $A && tar -tf $t.tar > /dev/null && sha256sum $t.tar > $t.tar.sha256"; done
# 3  check: ls $A | wc -l ; getquota ; then, only if k1_sealed.tar.gz is below ~15 GB:
rsync -av --partial bouchet:$A/k1_sealed.tar.gz* /home/nate/data/archive/
```

## For the owner to decide
1. Force-add the three USDA data files (0.4 MB, public domain) so a checkout reproduces the seal, or keep them out and rely on the hash record (recommendation: force-add; docs/CLEANUP_PLAN.md item 5 already leans that way).
2. A second copy outside Yale (an external disk of at least 256 GB would hold everything); the project fileset is backed up, scratch is not.
3. The project file count is at 93 %: the plan needs only about 15 files, but any unpacked per-scene copy would not fit; ask YCRC for a higher limit before unpacking anything on `$P`.
