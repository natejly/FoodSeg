## 1. Inventory of every real scan (step 1)

Searched: local `/home/nate/Thesis/data`, `results/real_meals`, `results/sam3d_real`, `lidarsim_data/real2`, the whole local disk (`find / -name "*_scan"`, `frames.jsonl`, `*scan*.tar|zip`); cluster `$P/geom_real/scans`, `$P/data/scans`, `$P`/`$S` to depth 4 for `*_scan`, tarballs and zips; the sync targets of `scripts/bouchet/sync.sh` (code, scripts, docs, `data/`; it pushes from the Mac, `pull_scans.sh` pulls iPad to `data/scans/` on the Mac, neither exists on this machine).

| location | what | usable |
|---|---|---|
| `$P/geom_real/scans/20261017_212836_scan`, `..._213105_scan` | full scans: rgb, depth, conf, frames.jsonl, meta.json (iPad14,3, iOS 26.6.1), stored SAM 3 masks in `$P/geom_real/masks/<scan>/masks` (586 and 416 files = per-frame label PNG + json + instances / concepts) | **yes, 292 and 207 frames** |
| `/home/nate/Thesis/lidarsim_data/real2/<same two>` | local copy of the same two scans, 250 MB and 170 MB, frame counts equal | yes (duplicate) |
| `$P/data/scans/20261017_212836_scan` | rgb 200 of 292 files (depth, conf 292) | partial duplicate |
| `$P/data/scans/20261017_213105_scan` and the 7 scans `20261017_201428, 201507, 201530, 202343, 202402, 203105, 203137` | **all zero files** (N = 8 directories; the brief said "5 of 7 older scans", it is 7 of 7 empty, plus 213105) | no |
| `$P/data/scans/20261002_210342_scan` | `frames.jsonl` (162 poses), 5 old `frames_refined_*.jsonl`, `fused.ply` (7.3 MB); rgb / depth / conf / smooth_depth folders empty | **poses only** (trajectory statistics; the fused cloud could give a tilt, section 8) |
| `/tmp/box_scan` | synthetic 12-frame box (`"app": "synthetic"`) | no (not real) |
| `data/demo_truth.json` | weights and handbook-density volumes of kiwi and sweet potato (270 g confirmed by Nate 2026-10-18; the 280 g of the Oct 17 report was an error) | the only ground truth |
| `data/meals.csv`, `data/calibration.csv` | **header only, no rows**; no calibration scans, no empty-plate scans, no container templates (`data/containers/` does not exist) | none |

Backups: no tarball, zip, rsync leftover or second copy of the 7 empty scans was found on the cluster (project and scratch, depth 4) or locally. If the 8 older captures still exist they are on the iPad (FoodScan app Documents) or the Mac `~/Desktop/Thesis/data/scans`; I could not look there.

Trajectory statistics (`eval.realcheck_inventory`, from `frames.jsonl` only; elevation = camera above the horizontal plane through the least-squares look-at point, ARKit +Y up):

