# Volume error budget (diagnosis only; no pipeline code or default changed)

Consolidates five part reports (details, commands, job IDs, per-class tables, worst-item lists live there):
`parts/ladder.md` (MF3D, NV-3D clean/drifted), `parts/synth.md` (synth v3/v4), `parts/real.md` (real scans),
`parts/floor.md` (GT / simulator floor), `parts/history.md` (what was tried, what was fitted on what).
Scripts: `pipeline/eval/errbudget_*.py`. Cluster copy: `$PROJ/resume_diag/` (snapshot of the worktree at ~20:30 on 2026-11-10; volume.py md5 154a8077...).
Tables are medians; CIs are paired bootstraps (10k over scans; synth: 4000, scene-clustered). Numbers are copied from the part reports; anything marked UNVERIFIED was not re-run.

## 1. Headline: what the budget says

* The "default" MF3D / NV-3D benchmarks are already oracle in masks (GT), poses (exact on MF3D and NV clean) and names. Real pipeline adds SAM 3 masks: +0.75 pp [+0.09, +2.53] on MF3D (all 125; +1.25 counting 2 failures as 100%); concentrated in scans with mask IoU < 0.9 (+5.2 pp [+1.2, +9.4], n=28).
* MF3D 4.1% and NV-3D 4.4% are **below their own all-oracle floor** (ideal visual hull of the 26 views vs GT mesh: +5.7% MF3D, +6.0% NV-3D). They get under it because the carve erodes the hull (median -4.9 pp MF3D, -7.6 pp NV) via margin+shell constants fitted on MF3D dev categories. Two opposite biases cancel. On 18 analytic shapes (sphere/cylinder/box/torus) the same default path has -5.4% median bias (-11% under 60 mL) (parts/floor.md). So 4.1% is a calibrated-to-MF3D-shapes number, not a verified floor.
* NV-3D drifted (12.9-13.0%) is almost entirely pose drift: GT poses give 3.95% (-9.06 pp [-13.6, -5.7]); sigma 2.8 vs 2.0 mm is +0.44 pp [-0.10, +0.71], not significant.
* Synth v3/v4: 5% is **not reachable without an amodal / shape prior**. Median share of an item's solid hidden under a neighbour is 8.9% [5.9, 11.7] (29% on stacked items); all oracles on still leaves 15.3-15.6% median APE (15% of items within 5%).
* Real scans: n = 4 item-measurements, GT volumes are not measured (they equal mass / handbook density: 95 g/1.05, 270 g/1.0714). Cannot show or refute <5%.

## 2. Budget table (median APE % / median signed %, change vs default with CI)

Already oracle in default row: GT masks, oracle name, exact poses (MF3D, NV clean). "VH_ideal" = all-oracle: exact plane, noise-free depth, 0.5 mm carve, 26 views = visual hull vs GT.

| stage (oracle) | MF3D all 125 | MF3D held-out 63 | NV-3D clean 99 | NV-3D drifted 99 |
|---|---|---|---|---|
| default (shipped: auto carve, shell 0.7) | 4.07 / +0.66 | 4.86 / +0.96 | 4.38 / -3.27 | 13.01 / -7.91 |
| GT instance masks | already | already | already | already |
| GT poses | already | already | already | 3.95 / -2.39 (-9.06 [-13.6,-5.7]) |
| GT plane (alone) | 4.00 | 5.07 | 4.26 | n/m (frame artefact) |
| noise-free depth, shell 0.7 (carve forced; sigma_hat < gate) | 3.79 | 4.25 | 4.14 | 13.91 (sigma only, +0.44 n.s.) |
| noise-free depth, shell 0 | 8.06 / +8.06 | 7.51 | 7.92 / +7.92 | 11.61 |
| cumulative plane+noise-free (+GT poses on drifted), shell 0.7 | 3.64 | 4.46 | 4.02 | 4.02 |
| cumulative, margin 0.25 mm, shell 0 | 5.14 | 5.07 | 4.51 | 4.51 |
| perfect resolution: ideal 0.5 mm carve, 13 views | 6.32 | 5.84 | 6.23 | 6.23 |
| = all-oracle floor VH_ideal, 26 views (hidden-volume term = excess over GT) | 5.72 / +5.72 | 5.73 | 5.98 / +5.98 | 5.98 |
| reference: GT plane-closing height map | 31.4 | 33.8 | 30.8 | 30.8 |
| real SAM 3 masks (not oracle) vs default, usable scans | +0.75 pp [+0.09,+2.53] | oracle-name SAM3 GPU run: 4.86 -> 5.79 (+0.93 [-0.46,+2.53]) | not run | not run |

None of the plane and noise-free (shell 0.7) CIs excludes 0 (full CIs: `ladder/out/ladder.md`). Fitted plane is -0.02 mm from truth beside the object (the earlier "0.87 mm low" does not reproduce). Reproduction: MF3D and NV clean bit-identical to recorded gate runs; drifted NV not bit-reproducible (known non-determinism, +-0.3 pp noise).

Hidden volume is the floor: per-item default error vs hull excess r = +0.97 (MF3D), +0.80 (NV clean). Floor is elevation-limited, not view-count-limited: 100 ideal views on the benchmark's 30-50 deg orbit leave +5.75% / +6.4%; 100 views on a hemisphere give +3.0% / +2.2%. `depth_views(stride=2)` feeds the carve only 13 of 26 views (+0.6 pp hull excess MF3D).

### Synth v3 + v4 (pooled n=317; v3 142: 30.7; v4 175: 32.5; scene-clustered CI)
Already oracle in the 30.7 row: GT container support (ICP-registered), GT masks through stock lift, all 24 views at stride 1 / conf>=1 (run_meal uses stride 2 / conf 2). Not oracle: poses (drifted), lidar noise.

| rung | median APE | change vs default [CI] |
|---|---|---|
| default | 32.1 | |
| + GT poses | 24.3 | -7.8 [-12.5, -3.0] |
| + noise-free depth (carve forced) | 22.3 | -9.8 [-15.8, -5.1] (noise-free alone +0.6 n.s.) |
| + shell 0 (a tuning choice, not an oracle) | 18.3 | -13.8 [-19.3, -8.7] |
| + GT stacked volume restored | 15.3 | -16.8 [-22.1, -10.9] |
| finer carve grid (1 mm vs 2 mm) | 19.4 vs 18.3 | resolution is not a limit |
| real run_meal on the same scans (285 items): harness 28.7; run_meal fusion 46.7 (+17.9 [+8.8,+25.2]); no container 56.2; --container 59.6 | | container template built from GT dish points |
| perfect GT column model (top+bottom per 2 mm cell) | 10.0 | 23% of items within 5% |

By class (default -> GT poses -> GT poses + clean depth, median APE): stacked n=172 39.1/33.7/30.6; isolated 145 21.9/13.5/13.7; soft 166 30.7/22.9/14.5; rigid 151 32.5/26.8/29.7; leafy 27 568/723/598 (GT is solid volume of 4-12 mL in a 20-40x envelope: a definition problem); bowl 133 36.3/31.6/24.1; plate 184 27.7/20.7/20.9. Items not touching a neighbour (n=37) reach 5.0% with GT poses + clean depth. Hidden-volume headroom: -3.0 pp beyond the oracle point, -5.2 (v3) / -11.5 (v4) on default. Two opposite stacking modes among non-leaf worst items: buried items (30%, median -50%, down to -100%) and draped sauces/cheese/guacamole (median +56%, up to +311%; column reaches through the neighbour; no existing fix). The "GT ideal height map 12.8%" row in tables_v3.md is stale (24.0% on the same 142 v3 items today).

### Real scans (parts/real.md)
Default (8 replicates): 212836 kiwi +0.3 / sweet potato +10.5; 213105 kiwi -4.2 / sweet potato -3.4; median APE 3.8, mean 4.6, n=4. No stage has an oracle; sensitivities (median / max volume change): plane +-1 mm 3.0/14.5%; mask +-3 px 1.8/11.9%; margin k 0.75/1.5: 8.1/13.5%; shell 0 vs 0.7 2.9/8.0%; pose-corr on 6.4/10.7%. Two discontinuities: the auto gate's azimuth centre (mean of all above-table points, 10 cm from the food on 212836: gap 198 deg vs 11 deg about the food; a 2 mm plane raise turns carving off, sweet potato -21.7%) and the shell cutoff at 4.5 mm margin (213105 sits at 4.4 mm; 0.1 mm flips it, +9% on kiwi). Kiwi plane-closed overcounts +28%; the default is near truth because the 5.5 mm margin erodes about as much (kiwi +0.3% looks like cancellation). Real sigma_hat 4.4-5.5 mm vs 2.0 mm in the MF3D/NV sim.

## 3. Residual by class

MF3D (n, default median APE / signed; VH_ideal APE): round 31: 2.4/-2.4 (3.8); flat 37: 7.8/+7.7 (13.6); piled 15: 5.3/+5.3 (7.6); irregular 42: 3.0/+0.7 (5.2). NV clean: round 28: 5.0/-4.8 (4.6); flat 12: 5.9/-4.3 (4.9); piled 36: 3.9/-3.0 (7.4); irregular 23: 3.1/-0.3 (7.2). No leafy class in either set; in-bowl only in synth and the 9 excluded MF3D bowls. Small items worst (MF3D 5.7%, NV clean 5.5%, NV drifted 20.1%). NV drifted APE by drift RMS: 8.0% (4-9 mm), 15.1% (9-15), 24.5% (15-21). Size terciles and all per-class oracle columns: `ladder/out/ladder.md`.

## 4. Worst-15 lists (cause per item in the part reports; overlays in `ladder/sheets/`, `synth/figs/`)
* MF3D held-out: all 15 positive and equal to the ideal hull = undercut/hollow underside/overhang no view removes (Carrot_3 +59, Papaya_2 +43, Chocolate_1 +43).
* NV clean: 8 hidden volume (lobster +58); 7 tiny/thin 1-17 mL items where the 0.7 mm shell removes 38-50% (shell 0 fixes them).
* NV drifted: 14 of 15 pose drift (sigma_hat 5-12 mm, GT poses recover to -20..+11%).
* Synth: top 15 are all leafy greens (definition); non-leaf worst are buried or draped items (s000270:1 egg whites -98%; s000255:1 hummus is -89% with drift, within 2% with GT poses).
* Real: n=4, see above.

## 5. Measurement floor (parts/floor.md)
* GT volume is exact where headlines are scored: MF3D watertight sheet = mesh (0.002%), NV-3D clean meshes self-consistent (1e-6), synth gt volume = closed mesh for 1253/1256 items; MPM volume change median -0.004%.
* MF3D headline covers 125 of 290 non-bowl objects. The other 165 (sheet volume only) score 6.13% median APE, +5.0% bias (+1.94 pp [+0.10, +4.15] vs watertight); 29 categories (rice, pasta, sandwich, fries, lasagna...) are absent from the scored set; 14% of the 165 have sheet and mesh disagreeing >20% (pipeline error vs sheet 51% there); 4/126 watertight objects have wrong sheets (headline unaffected). Real food in the unscored half is harder; "5% on MF3D" is a statement about the watertight subset.
* NV-3D GT is mass-derived; median 31% deviation between the density used to scale and the pipeline's material density; APE claim moves only 4.39 -> 4.82% under a rescale model (a model, not a re-run). 6 open meshes use a hull GT (true surface 0.67-0.78x on the two bracketed): excluded.
* Simulator vs real: sigma_hat real 5.1 vs 2.0 mm (MF3D/NV sim), spatial autocorrelation 0.97 vs 0.05, per-frame offset 3.4 vs 0.03 mm, table tilt 1.0 vs 0.01 deg. Synth sensor model matches real. So MF3D/NV clean are optimistic: NV clean -> drifted costs +8.5 pp; inferred ~+4.7 pp on MF3D (UNVERIFIED, older config).
* Floor table (implied minimum median APE): MF3D ~2.5% sim, 4-7% with real-like noise; NV-3D 3-4.4% sim, ~13% with drift; synth: plane-closing estimator >= ~13%, any visible-only estimator >= ~9-15% (hidden share).

## 6. Is <5% reachable? (plain statements)
| benchmark | verdict | why |
|---|---|---|
| MF3D (watertight 125 / held-out 63) | **at 4.1 / 4.9 already, but fragile and not a true floor**; held-out is 4.86 (CI of change to GT poses etc. includes 0). Needs: do not regress when fixing others; sheet-only half (6.1%) and real-noise (+~4.7 pp, unverified) are the exposure | all-oracle visual hull is 5.7%; margin/shell cancellation gets it under; a shape prior or a lower-elevation view set is needed to be *robustly* under 5% |
| NV-3D clean | reachable (4.4%), same fragility; tiny items hurt (shell) | floor 6.0%, same cancellation |
| NV-3D drifted | **reachable with a method change**: GT poses give 3.95%. Pose estimation that actually fixes object-frame drift (drift correction + shell tied to remaining error) is the lever | drift is 9.06 pp of 13 |
| Synth v3/v4 | **not reachable with the current method class**: all-oracle 15.3%, perfect-column 10%; needs amodal/shape prior for stacked + a leafy GT redefinition. Even then hidden share 8.9% median means median <5% is unlikely without strong priors | GT includes hidden parts |
| Real scans | **unknown**: n=4, GT not measured; needs ~120 independent items (~40 scans x 3; ~60 if correlated) to separate 5% from 8% with 90% power; certifying <5% when truth ~4% not feasible even at 160 items | real.md |

## 7. Ranked plan (expected reduction in median APE on the worst benchmarks)
Fitted-constant warning: shell 0.7, k=1.0, UNDERSIDE_K, 12 mm gate were fitted on MF3D dev categories; the dev/test splits are inconsistent across experiments (35 of 72 watertight categories flip sides between the 104- and 72-category splits; 7 of 57 shell-test objects leaked); v3 val+test is reused for many decisions; real scans were inspected during tuning. Any validation below must use a fresh split (v4-style new scenes; MF3D categories frozen before looking; new real scans).

| # | change | measured headroom | where | cost | regression risk | validation |
|---|---|---|---|---|---|---|
| 1 | Make pose drift visible to the noise/margin estimate and fix object-frame drift (GT-pose oracle): drift-aware margin, or correction whose success is checked by object silhouette consistency, not table sigma. Keep the 1000-match gate, with shell 0.7 when applied (GATED+0.7 is neutral on clean sets) | NV drifted -9.06 pp [-13.6,-5.7]; synth -7.8 [-12.5,-3.0] | foodscan/pose_correct.py, volume.depth_noise_sigma, run_meal.carved | M-H | clean sets: low if gated (GATED+0.7 d +0.11 [-0.42,+0.57] MF3D) | NV drifted (nondeterminism: use >=3 reps), v4 scenes, new real scans |
| 2 | Replace constant shell by a margin/sigma-aware shell (physically: shell = f(margin, residual drift)); fixes thin/tiny items (shell removes 38-50% of 1-17 mL items) and the drifted sign flip | shell 0 on drifted: NV -2.3 [-5.9,-0.0], synth -4.0; but clean +3.3 to +4.2 pp. A drift-dependent form could take both | volume.carve_shell_corrected_ml | S | tune only on dev; high overfit risk if refitted on test | frozen MF3D categories + v4 |
| 3 | Hidden-volume (stacked/draped) handling in multi-item scenes: amodal fill gated by stack fraction; for draped sauces cap the column at the item's own surface (no reach-through) | synth oracle -3.0 beyond point, -5.2 (v3)/-11.5 (v4); draped items +56% median | volume.carve_item_volume (owner logic), amodal fill (eval code) | M-H | single-item scans unaffected (S empty on all 576 MF3D scans) | v4 held-out; learned U-Net was tuned after seeing test: re-validate |
| 4 | Carve with all views (stride 1) and include low-elevation coverage guidance in the capture protocol | +0.6 pp hull (MF3D), hemisphere hull +3.0% vs +5.75%; elevation coverage, not view count | run_meal depth_views(stride) , collection protocol | S (stride) / protocol | stride change shifts carve bias: re-fit shell jointly (not a free win) | MF3D/NV + new real scans with low views |
| 5 | Robustness of discontinuities found on real scans: auto-gate azimuth centre should be the food (item) centroid, not mean of all above-table points; hysteresis on the 4.5 mm shell cutoff | real: 198 vs 11 deg gap; 2 mm plane shift gives -21.7%; 0.1 mm flips +9% | volume.auto_carve/run_meal centre, carve_shell_corrected_ml | S | low | the two real scans + perturbation tests (not a tuning target) |
| 6 | SAM 3 mask failures: fall back to generic prompt / flag; erode-robust lift for scans with IoU < 0.9 | +5.2 pp [+1.2,+9.4] on the 28/125 scans with IoU<0.9 | segment.py, run_meal | M | low | MF3D B-mode on held-out 63 (oracle-name run gave +0.93 [-0.46,+2.53]) |
| 7 | Leafy/thin: define GT as solid volume and apply a leaf rule (kind) or exclude from the volume target; do not tune a fudge factor | leafy median APE 568% (27 items) | benchmark definition + density_table kind rule | S | low | n/a |

Not worth doing (measured null): finer voxels (1 mm vs 2 mm, +1.1 pp worse), noise-free depth alone, GT plane (<= 0.4 pp), SAM 3D as hidden fill (null on synth; MF3D 13.0% with a 5-8% high fill), global 1.28 divisor, footprint closing, lift fix, ICP pose refinement (parts/history.md). Anything that sets a per-benchmark constant (shell, k) to hit 5% on MF3D is a fudge factor: MF3D's all-oracle floor is 5.7%.

## 8. What I could not measure / caveats
* B-side code (SAM 3 + lift) beyond the integrated_v1 tree; mask oracle on NV-3D; MF3D bowls.
* No GT pose error for real ARKit; no real-scan stage oracles; real GT volume provenance (mass/density, not measured: confirm with Nate whether any volume was physically measured).
* Synth: exact GT-mesh floor; container-support oracle in isolation; noise-free rung under the pipeline's own gate (carve forced). Synth rows used the cluster snapshot volume.py (md5 154a8077...); newer local edits to fuse.py/run_meal.py by other agents are not reflected.
* Learned amodal and SAM-stacked were never run on v4. MF3D mesh self-intersection tests and base-plate flags not verified; ~+4.7 pp real-noise exposure for MF3D unverified (only inferred).
* Drifted NV-3D is non-deterministic (+-0.3 pp); sigma in the earlier README ("plane 0.87 mm low") not reproduced.

## 9. Reproduce
Job IDs: ladder 32864982/801/999, 32865895, 32865000/001/072/082, 32865905/949, hulls 32865950/32866216, self-test 32865767, overlays 32867800/801, 32868471, oracle-name SAM3 32866269/32867834/32868587. Synth 32864758/63/861/62/64-69, 32865657/62, 32865920/21, 32865361-64, stack oracle 32865100/01/116/102/674/675, overlays 32865387. Real 32865030, 32864818. Floor 32864592/675/676, 32865343, 32866060, 32866536. Commands are in each part report (`parts/*.md`) and `results/error_budget/*/slurm|*.sbatch`.
