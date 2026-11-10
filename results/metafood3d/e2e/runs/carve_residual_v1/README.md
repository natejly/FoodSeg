# carve_residual_v1: what the +8 % orbit carve bias is, and a one-parameter fix (shipped, synth caveat)

Scope: MF3D orbit volume only (oracle name + GT masks, run A, `--volume auto`, k = 1.0), vs exact mesh volume, watertight non-bowl objects, drift_v1 split (dev n = 55, held-out n = 57, alphabetical even/odd categories).
Raw per-object numbers: `decomp/*.json` (`eval/carve_decomp.py`, aggregated by `eval/carve_decomp_report.py`).

## Step 1: decomposition (signed median error vs mesh volume, %, same 13 stride-2 camera poses the pipeline uses)
| quantity | what it is | dev | held-out |
|---|---|---|---|
| v_in2 / v_in1 | mesh voxelised at 2 / 1 mm (discretisation of the metric itself) | +0.1 / 0.0 | 0.0 / 0.0 |
| v1 | visual hull of the GT mesh, noise-free rendered depth, margin 0, 1 vote | +0.1 (mean +6.4) | +0.9 (mean +4.1) |
| v1 at 1 mm voxels / on all 26 frames | | +0.4 / -1.8 | +0.8 / -0.7 |
| v2 | clean depth, carve inside the pipeline's candidate set (fused footprint + top cap), margin 0 | +0.3 | +0.7 |
| v3 | v2 with the pipeline margin k x sigma_hat (2.0 mm) and votes | +12.3 | +13.4 |
| v4 | the pipeline (noisy depth, sigma 2 mm) | +7.9 (mean +14.9) | +7.8 (mean +13.2) |
| v4 on all 26 frames / at 1 mm voxels | | +1.4 / +4.4 | +1.8 / +4.0 |

Per-object step (median, % of mesh volume): hull -> in-set carve (v1->v2) -0.1 / 0.0; margin (v2->v3) +13.3 / +13.1; noise + fusion (v3->v4) -4.7 / -5.2.

Answers to (a)-(e):
- (a) Visual hull: NOT the cause of the median. The GT hull from these poses is within +1 % at the median. It does explain the upper tail: mean hull excess +6.4 / +4.1 %, and it is entirely underside gap (hull voxels below the lowest mesh surface of the column: median 5.8 / 5.0 % of volume; cavities and above-top voxels are 0). Orbit elevation is 30-50 deg, so nothing sees under overhangs.
- (b) Margin: the dominant term. Keeping every voxel within k x sigma_hat in front of the surface adds a shell of margin x surface area (+13 %, clean). Depth noise over-carves about 5 points of it back, leaving +8.
- (c) Footprint / plane: negligible. Fitted plane is 0.02 mm off the true table; fused footprint is 1.07 / 1.08 x GT, but the candidate-set hull equals the true hull (v1 -> v2 = 0).
- (d) Voxelisation / views: 2 mm voxels are not a problem for the metric (v_in2 +0.1) but the carve at 1 mm is 3.8 pts lower, and using all 26 frames instead of every second one is 6.5 pts lower. Both just carve more of the margin shell; they are not stable levers (the real scans have 200-300 frames, the vote floor `CARVE_MIN_VOTES = 2` is 15 % of 13 views but 1 % of 146), so not used.
- (e) Size bins (v4 pipeline, dev / held-out): 0-60 mL +10.6 / +8.6, 60-120 +10.6 / +7.8, 120-250 +5.0 / +15.7, >250 +8.6 / +5.8. Small items are about 3 pts worse (the shell is area/volume ~ 1/r) but there is no cliff.

## Step 2: fix
Net excess depends on the noise level in a revealing way. Re-reading the existing noise-sweep runs (`geom_adaptive/e2e/{s1..s4,ipad}/auto/A`, dev categories, V and margin from each run), the best per-condition shell coefficient beta in `V - beta x margin x A` shrinks as 1/margin: 0.625 / 0.35 / 0.25 / 0.20 at margin 1 / 2 / 3 / 4 mm, i.e. beta x margin ~ 0.7 mm. The net shell left after noise erosion is a constant ~0.7 mm, not proportional to the margin. So one parameter:

    volume_ml = V - CARVE_SHELL_MM x A_sphere(V),  A_sphere = area of the sphere of equal volume,  CARVE_SHELL_MM = 0.7

(`volume.carve_shell_corrected_ml`, applied in `run_meal.carved()`; carve path only; plane path / top1 untouched.) Fitted on dev only (pooled dev s1-s4, 204 items; the e2e dev-only fit gives 0.75). Second parameter: no correction when margin > 4.5 mm (`CARVE_SHELL_MAX_MARGIN_MM`): the iPad-artifact condition (margin ~6 mm) is already unbiased (-4 %) and the correction would push it to -11 %. Tried and dropped: a margin-proportional shell beta x margin x {sphere area, sloped top area, footprint} (beta 0.35 / 0.5 / 0.8): the same MF3D gain but synth val +2.8 % -> -7.9 %, so overshoots there.
Underside hull excess (a) was not attacked: it is the unobserved tail (mean, not median), and the `underside_v1` rim-shelf term needs a plane-closed envelope, not a carve; no evidence-backed second term within 2 parameters.

### MF3D (median bias / median APE / mean APE %, vs mesh volume)
| set | n | before | after |
|---|---|---|---|
| orbit dev (fit) | 55 | +7.9 / 7.9 / 14.9 | +0.4 / 3.7 / 10.0 |
| orbit held-out | 57 | +7.8 / 7.8 / 13.2 | +1.0 / 4.3 / 8.2 |
| top1 (never carves: 1 view < 8, plane path + underside_v1) | 55 / 57 | unchanged: +2.0 / 10.3 and +2.1 / 9.1 (bias / median APE) | unchanged |
| noise sweep held-out, s1 / s2 / s3 / s4 (margin 1-4 mm) | 55 | median APE 5.8 / 7.7 / 9.2 / 10.5 | 4.5 / 4.4 / 4.5 / 4.6 (bias +0.2 / +1.0 / +1.6 / +2.5) |
| noise sweep held-out, ipad (margin ~6 mm, gated off) | 54 | -2.8 / 9.1 | unchanged by the gate (ungated would be -10.0 / 13.3) |

Porous / leafy check: no MF3D object has `infer_kind == leaf` (kinds: pieces 48, solid 22, single 19, pile 14, puree 8, liquid 1). Porous-looking categories (broccoli, cauliflower, coleslaw, nachos, beans, peanuts, grapes, fried rice, mac, tuna salad, cottage cheese, strawberry; the meshes are solid enclosures, so mesh volume = observed envelope) reported apart: dev n = 10 +10.6 / 10.6 -> +1.4 / 2.8; held-out n = 9 +17.6 / 17.6 -> +11.3 / 11.3. The rest (n = 45 / 48): +6.3 -> +0.1 and +6.6 -> +0.4 bias, median APE 6.3 -> 4.3 and 6.6 -> 4.1.

### Synth nvpilot_v3 (GT poses, GT masks, items gt > 1 mL, on dish, `stack_frac_any < 0.10`, carve used by the gate; leaves apart, GT = envelope for leaves per nvsynth)
Measured bias of the baseline carve here is +3 %, not -13 % (stacked items, which carve under-counts, are excluded).
| set | n | before bias / med APE / mean APE | after (c = 0.7) | paired bootstrap of change in median APE |
|---|---|---|---|---|
| non-leaf val | 36 | +2.8 / 7.2 / 30.0 | -2.9 / 7.9 / 27.9 | +0.7 pp, CI [-2.8, +6.6], 15 better / 17 worse |
| non-leaf test | 24 | +14.6 / 14.6 / 66.2 | +8.7 / 18.5 / 59.7 | +3.9 pp, CI [-11.9, +10.1], 10 / 7 |
| non-leaf pooled | 60 | +3.3 / 10.1 / 44.5 | -1.1 / 13.0 / 40.7 | +3.0 pp, CI [-1.6, +6.2], 25 / 24 |
| leaf (envelope GT) | 8 | -16.0 / 23.6 / 26.4 | -16.0 / 23.9 / 26.3 | margin above 4.5 mm for most: gated off |

Reading: bias moves toward zero and mean APE improves, but median APE is 3 pp worse as a point estimate (CI includes 0, 25 vs 24 items). Not distinguishable from noise, not a gain. Synth sigma_hat is 3.4-3.9 mm, inside the fitted range.

### Real scans (`--volume auto`, saved GT masks, mL; GT kiwi 90.5, sweet potato 252)
| scan | sigma_hat = margin | kiwi before -> after | sweet potato before -> after |
|---|---|---|---|
| 20261017_212836_scan | 5.5 mm (gated off) | 90.7 -> 90.6 (+0.2 %) | 278.6 -> 278.3 (+10.4 %) |
| 20261017_213105_scan | 4.4 mm | 93.6 -> 86.8 (+3.4 -> -4.1 %) | 257.0 -> 243.6 (+2.0 -> -3.3 %) |
Real margins sit at the 4.5 mm gate edge, so the real-scan effect is one scan changed by about 1.5 pp of |error|, slightly worse. Real evidence is 4 items and cannot confirm or reject the correction.

## Ship decision
MF3D held-out orbit improves clearly (7.8 -> 4.3 median APE, bias +7.8 -> +1.0) across all four sim noise levels; top1 untouched; synth non-stacked is not significantly worse (pooled CI [-1.6, +6.2] pp) though the point estimate of median APE is +3 pp; real scans change by about 1 mm-scale. Shipped per the stated rule, with the caveat that synth and real show no gain: the gain is MF3D-specific, where the margin shell is the whole story. Revert = set `CARVE_SHELL_MM = 0.0` in `foodscan/volume.py`.

## Reproduce
Cluster (CPU, `$PROJ/pipeline_carve2`, no sync.sh): `scripts/bouchet/carve_decomp.sbatch` (array 0-13, needs data/density in the copy), then `python -m eval.carve_decomp_report decomp`; fit/eval `python -m eval.carve_resid_fit underside_v1/dump decomp data/footprint2_synth/c0/G` (needs `pipeline_carve2/results/metafood3d/e2e/runs` symlink). Noise-sweep fit: per-item V and margin from `geom_adaptive/e2e/<cond>/auto/A/orbit/*.json`. Test: `pipeline/tests/test_carve_shell.py`; `pytest tests -q`: 213 passed, 21 skipped.
