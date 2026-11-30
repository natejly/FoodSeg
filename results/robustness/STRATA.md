# Robustness experiment 1: dev replays stratified by scene condition, and a model-based plated kcal estimate (2026-11-30, branch nov-checkpoint)

CPU only, laptop, no ssh, no new pipeline run. Inputs: the per-scene replay JSONs of arms C0, C1, C3 on the 174 dev scenes (`results/seg_upgrade/cluster_pull_2026-11-29/dev06ff8224/runs/` and `ov/`), scene conditions from `results/synth_v5/inventory_existing.json` (generator spec per scene: HDRI, table, dish, per-item kind and source) plus fields stored in the run JSONs (GT `touch`, camera elevation, pose RMS). v5 and v6 not touched. Code: `results/robustness/strata.py`, `results/robustness/compose.py`; raw output `strata_out.json`, `compose_out.json`.

**Status: exploratory dev.** Dev shares assets with the adapter's training set (C3 flattered), C1 settings were chosen on a dev subset, strata were chosen after looking at what the data carries. Nothing here is a confirmatory estimate. Oracle names, GT poses from the replay (`poses=arkit`), synthetic scenes only.

Metric: strict per-GT-item APE (`eval.honest_metric.scene_rows`; a missed or merged-away GT item counts 100 %, see `results/error_budget/HONEST_METRIC.md`), own-item rate = share of scored GT items whose kept item owns that item alone, dish-total APE = median over scenes of |sum of kept item volumes / scored total - 1|. CIs: the repo's scene-clustered bootstrap (`boot_median`, `boot_mean`, paired `boot`), 10,000 draws, seed 0. Reproduction check: the unstratified rows match `crosscheck_table.md` exactly (C0 45.04 [38.33, 55.47], own 59.2 %, dish 15.24; C1 31.34 [27.29, 36.06], 88.2 %, 16.39; C3 27.87 [23.66, 31.98], 95.3 %, 16.28; n = 552 items, 174 scenes).

## 1. Top findings

1. **Contact with a neighbour is the strongest driver of segmentation/volume error.** Items in the top tertile of GT touch fraction (>= 0.184): C1 strict median 51.0 [43.1, 66.8] vs 21.4 [18.8, 26.0] in the bottom tertile; C0 100 [89.9, 100] vs 24.9. In the multivariable check (section 4) it is the only continuous covariate whose CI excludes 0 for both C1 and C3: +6.5 [+3.5, +9.4] capped APE points per 0.1 of touch (C1), +5.8 [+3.0, +8.6] (C3). C1's gain over C0 is -3.4 [-8.0, 0.0] points in the low-touch tertile and -49.0 [-54.5, -32.6] in the high-touch one.
2. **Small items and thin-layer food kinds.** Smallest tertile of GT volume (< 34 mL): C1 50.1 [42.5, 65.3] vs 23.7 [20.4, 31.0] mid and 25.2 [18.3, 34.7] large; C0's median for small items is the 100 % cap (own-item rate 40 %). By kind (C1): single 25.4, piece 25.6, pile 34.9, topping 90.9 [58.8, 100], leaves 207.7 [66.6, 361.9] (C3 leaves 935). Caveat for leaves and toppings: the strict metric scores `volume_ml` against the solid GT volume, while the mass path uses envelope x bulk density for these kinds, so their volume APE is partly a definition mismatch (leaves: median est/GT ratio 3.4 in C1). They are 59 of 552 items (11 %); the medians barely move without them (section 3). After adjusting for touch and size, "kind leaves" is the one kind term that survives (+44 [+25, +64] C1, +69 [+59, +80] C3), and it is that mismatch plus C3's adapter doing worse on leaves, not evidence of a pipeline failure on salad.
3. **Container and table surface (suggestive, not established).** Bowls: C1 42.1 [28.2, 49.5] (n = 208 items, 70 scenes) vs plates 29.7 [24.9, 32.0]; adjusted +5.3 [-1.2, +10.8] (C1). Textile table (poplin, jersey, hessian, linen): C1 41.2 [28.6, 57.0] vs plain 30.1 and wood 29.9; adjusted +7.4 [-0.2, +14.9]. Both lose most of their effect once touch and size are in the model and neither CI excludes 0.
4. **Not drivers on this evidence.** Item count: raw gradient (C1 25.2 at 1-2 items -> 36.3 at 7+, C0 31.0 -> 56.9) but the adjusted coefficient is -1.0 [-5.4, +2.9] per 3 items: count acts through contact and item size, not by itself. HDRI lighting: lit-room scenes (n = 423 items) and studio scenes (n = 75) give C1 31.2 and 31.0; only the 16 scenes with no HDRI (`none`) look worse (C0 85.4, C1 36.4) with CIs that run from about 20 to 100 and an adjusted +7.2 [-2.2, +17.5]: not interpretable at n = 16 scenes. Depth noise / pose RMS tertile: non-monotone (mid is worst), no trend. Camera coverage (lowest camera elevation, tertiles 22-37 / 37-45 / 45-59 deg): C1 35.2 / 32.0 / 25.8, raw gradient with overlapping CIs and adjusted -1.3 per 10 deg [-4.4, +1.9]. There is no measurement of lighting in the pixel sense (the HDRI name is the only handle) and the camera elevations are the sim's 24-view orbits; neither is a stress test.
5. **C1's gain over C0 is concentrated; C3's gain over C1 is small and roughly uniform.** C1 - C0 own-item rate rises from +17 pts (1-2 items per scene) to +29, +34 and +40 pts (7+), and the strict-median change from -5.8 [-23.2, +0.4] to -20.6 [-60.3, -6.1] (the 7+ stratum has 12 scenes and is flagged). By item: low-touch -3.4 [-8.0, 0.0], high-touch -49.0 [-54.5, -32.6]; large items +1.7 [-4.6, +7.9] (no gain), small -49.9 [-57.5, -34.7]; pieces +0.8 [-4.4, +5.2] (no gain), single -14.3, pile -65.1 [-72.0, -22.4]; plate -9.5, bowl -27.8. In other words C1 (the "merge none" structural change) fixes merged blobs of touching, small, heaped items and does nothing for isolated or large ones. C3 - C1: strict median -0.4 to -7.7 points at every item-count level, own-item +2 to +10 points, most per-stratum CIs include 0. Where the data can separate them, the C3 gain sits on NV-3D mesh items (-5.3 [-8.0, -0.3]; these meshes are in the adapter's training set) and is -0.4 [-8.0, +5.2] on procedural items, which is the pattern asset contamination predicts. Do not read dev C3 as a generalization gain.
6. **Model-based plated kcal error (section 5): about 50 % per item and about 37 % per dish, even for C3.** Density, naming and the kcal lookup (MF3D marginals) are as large a share as the segmentation/volume error. The C0 -> C1 upgrade moves the per-item estimate 73 -> 52 % but the dish-total estimate only 38.7 -> 37.3 % (CIs overlap fully). This is a model, not a measurement.

## 2. Strata tables (strict median APE [scene-bootstrap 95 % CI], own-item rate, dish-total median APE)

n = scored GT items / scenes. † = fewer than 15 items or fewer than 15 scenes: do not read. Item-level strata (kind, source, touch, size) have no dish-total column (dish total is a scene quantity). Tertile cuts: min camera elevation 37.4 / 44.7 deg; pose RMS 3.11 / 3.95 mm; GT touch 0.040 / 0.184; GT volume 33.8 / 110 mL. HDRI classes: `none` = no environment light, `studio` = HDRI name contains "studio" or "kominka", `room` = the rest (grouping is mine, post hoc). Table classes by name (textile: stretch_poplin, cotton_jersey, hessian_380, rough_linen; stone/plaster: concrete, plaster; plain; wood = veneers and tables). "dish mesh" gso = a scanned (GSO) dish mesh instead of the procedural plate or bowl; "source set" is nuisance (dev is the union of four generator sets).

#### items per scene (scored)

| level | items / scenes | C0 strict | C0 own % | C1 strict | C1 own % | C3 strict | C3 own % | dish-total C0 / C1 / C3 |
|---|---|---|---|---|---|---|---|---|
| 1-2 | 133 / 81 | 31.0 [20.3, 51.3] | 77 | 25.2 [19.6, 37.4] | 94 | 24.7 [19.8, 34.5] | 100 | 12.8 / 13.7 / 14.0 |
| 3-4 | 178 / 53 | 41.5 [33.5, 87.1] | 60 | 32.9 [25.8, 37.3] | 88 | 26.8 [20.2, 34.6] | 96 | 17.5 / 19.6 / 19.4 |
| 5-6 | 150 / 28 | 49.4 [37.0, 83.1] | 50 | 32.3 [25.6, 43.8] | 84 | 24.6 [20.8, 36.5] | 94 | 11.8 / 14.4 / 12.6 |
| 7+ † | 91 / 12 | 56.9 [36.6, 100.0] | 47 | 36.3 [29.9, 48.4] | 87 | 32.9 [28.7, 42.5] | 89 | 20.4 / 24.0 / 25.5 |

#### dish

| level | items / scenes | C0 strict | C0 own % | C1 strict | C1 own % | C3 strict | C3 own % | dish-total C0 / C1 / C3 |
|---|---|---|---|---|---|---|---|---|
| plate | 344 / 104 | 39.3 [30.8, 47.0] | 64 | 29.7 [24.9, 32.0] | 90 | 24.1 [21.3, 28.9] | 96 | 14.5 / 14.6 / 15.5 |
| bowl | 208 / 70 | 69.9 [43.7, 100.0] | 52 | 42.1 [28.2, 49.5] | 85 | 36.3 [25.4, 45.7] | 94 | 16.2 / 18.1 / 18.0 |

#### lighting: HDRI class

| level | items / scenes | C0 strict | C0 own % | C1 strict | C1 own % | C3 strict | C3 own % | dish-total C0 / C1 / C3 |
|---|---|---|---|---|---|---|---|---|
| none | 54 / 16 | 85.4 [20.1, 100.0] | 48 | 36.4 [20.2, 69.3] | 80 | 29.5 [20.1, 55.0] | 91 | 15.2 / 17.6 / 20.3 |
| studio | 75 / 29 | 60.0 [34.3, 100.0] | 61 | 31.0 [25.8, 49.5] | 91 | 31.7 [22.2, 44.2] | 95 | 17.5 / 18.1 / 19.7 |
| room | 423 / 129 | 42.5 [36.6, 52.9] | 60 | 31.2 [26.1, 36.3] | 89 | 27.1 [22.9, 31.7] | 96 | 14.6 / 15.1 / 15.5 |

#### table surface

| level | items / scenes | C0 strict | C0 own % | C1 strict | C1 own % | C3 strict | C3 own % | dish-total C0 / C1 / C3 |
|---|---|---|---|---|---|---|---|---|
| plain | 225 / 66 | 44.0 [29.3, 72.5] | 60 | 30.1 [24.3, 37.4] | 88 | 24.7 [21.3, 31.0] | 95 | 16.6 / 15.0 / 14.6 |
| textile | 98 / 32 | 62.7 [40.2, 100.0] | 55 | 41.2 [28.6, 57.0] | 86 | 39.6 [26.5, 48.4] | 97 | 21.5 / 20.7 / 24.3 |
| wood | 193 / 60 | 40.2 [29.9, 48.8] | 60 | 29.9 [21.6, 34.6] | 90 | 24.7 [19.8, 34.6] | 94 | 12.9 / 15.1 / 14.6 |
| stone/plaster | 36 / 16 | 68.0 [29.2, 100.0] | 61 | 39.3 [27.2, 67.8] | 89 | 28.9 [23.4, 68.0] | 100 | 11.5 / 17.1 / 21.6 |

#### dish mesh

| level | items / scenes | C0 strict | C0 own % | C1 strict | C1 own % | C3 strict | C3 own % | dish-total C0 / C1 / C3 |
|---|---|---|---|---|---|---|---|---|
| plain dish | 523 / 163 | 42.5 [36.7, 52.9] | 60 | 31.2 [26.4, 35.9] | 89 | 27.9 [23.1, 32.3] | 95 | 14.6 / 15.2 / 15.6 |
| gso dish † | 29 / 11 | 100.0 [42.9, 100.0] | 38 | 40.2 [23.4, 45.8] | 79 | 31.7 [23.4, 49.4] | 100 | 29.4 / 29.4 / 29.4 |

#### camera coverage: lowest-elevation tertile (scene mean elev_lo)

| level | items / scenes | C0 strict | C0 own % | C1 strict | C1 own % | C3 strict | C3 own % | dish-total C0 / C1 / C3 |
|---|---|---|---|---|---|---|---|---|
| low | 214 / 57 | 50.3 [39.3, 76.2] | 57 | 35.2 [27.7, 43.4] | 86 | 27.3 [21.9, 36.0] | 94 | 16.1 / 16.4 / 15.6 |
| mid | 183 / 57 | 54.3 [38.0, 94.2] | 57 | 32.0 [26.6, 39.4] | 89 | 32.9 [26.5, 40.3] | 95 | 15.8 / 16.5 / 16.1 |
| high | 155 / 60 | 30.8 [23.0, 50.6] | 66 | 25.8 [21.6, 33.7] | 90 | 20.7 [16.8, 31.0] | 98 | 12.9 / 15.3 / 16.6 |

#### depth noise / pose RMS tertile (hold_rms0_mm)

| level | items / scenes | C0 strict | C0 own % | C1 strict | C1 own % | C3 strict | C3 own % | dish-total C0 / C1 / C3 |
|---|---|---|---|---|---|---|---|---|
| low | 178 / 58 | 44.7 [32.3, 76.2] | 58 | 28.1 [21.8, 37.0] | 91 | 22.4 [19.9, 30.4] | 97 | 15.7 / 15.3 / 15.5 |
| mid | 201 / 58 | 51.2 [36.6, 89.1] | 57 | 35.8 [30.7, 43.1] | 83 | 32.7 [27.0, 40.8] | 95 | 16.2 / 17.6 / 16.6 |
| high | 173 / 58 | 40.2 [28.4, 52.9] | 63 | 28.8 [20.8, 37.1] | 91 | 25.4 [19.8, 33.9] | 94 | 13.0 / 15.2 / 17.9 |

#### source set

| level | items / scenes | C0 strict | C0 own % | C1 strict | C1 own % | C3 strict | C3 own % | dish-total C0 / C1 / C3 |
|---|---|---|---|---|---|---|---|---|
| gtrain | 308 / 98 | 47.0 [39.3, 68.8] | 60 | 35.5 [30.8, 42.2] | 88 | 31.7 [26.8, 38.6] | 95 | 15.9 / 15.4 / 15.6 |
| gval † | 24 / 7 | 81.9 [20.1, 100.0] | 50 | 42.7 [18.3, 70.2] | 92 | 44.9 [19.0, 68.1] | 88 | 27.1 / 28.7 / 31.4 |
| v3train | 138 / 39 | 36.4 [26.1, 51.6] | 61 | 25.9 [20.6, 30.2] | 91 | 22.1 [19.3, 27.9] | 97 | 12.7 / 18.0 / 19.0 |
| v3val | 82 / 30 | 53.1 [19.7, 100.0] | 55 | 31.2 [16.4, 42.1] | 84 | 22.0 [14.0, 39.3] | 94 | 15.3 / 16.2 / 15.6 |

#### item kind

| level | items / scenes | C0 strict | C0 own % | C1 strict | C1 own % | C3 strict | C3 own % |
|---|---|---|---|---|---|---|---|
| single | 212 / 102 | 39.7 [33.5, 45.4] | 68 | 25.4 [21.3, 31.5] | 94 | 23.2 [20.3, 28.0] | 98 |
| piece | 193 / 127 | 24.8 [19.6, 34.5] | 68 | 25.6 [19.2, 33.7] | 91 | 20.7 [16.8, 31.7] | 97 |
| pile | 88 / 33 | 100.0 [52.9, 100.0] | 34 | 34.9 [25.1, 50.2] | 73 | 28.9 [21.9, 39.1] | 91 |
| topping | 36 / 32 | 100.0 [100.0, 100.0] | 25 | 90.9 [58.8, 100.0] | 69 | 100.0 [56.9, 101.6] | 81 |
| leaves | 23 / 21 | 564.7 [460.0, 1479.1] | 52 | 207.7 [66.6, 361.9] | 96 | 935.1 [787.8, 1403.3] | 96 |

#### item source

| level | items / scenes | C0 strict | C0 own % | C1 strict | C1 own % | C3 strict | C3 own % |
|---|---|---|---|---|---|---|---|
| nv3d mesh | 300 / 106 | 45.0 [37.9, 61.0] | 58 | 29.8 [23.6, 33.1] | 88 | 24.5 [21.7, 29.3] | 96 |
| procedural | 252 / 133 | 45.0 [30.3, 65.9] | 61 | 35.4 [27.4, 47.1] | 88 | 34.9 [24.2, 47.7] | 94 |

#### occlusion proxy: GT touch fraction tertile

| level | items / scenes | C0 strict | C0 own % | C1 strict | C1 own % | C3 strict | C3 own % |
|---|---|---|---|---|---|---|---|
| low | 184 / 112 | 24.9 [20.0, 32.1] | 84 | 21.4 [18.8, 26.0] | 98 | 21.7 [18.8, 27.1] | 99 |
| mid | 185 / 88 | 40.2 [30.8, 51.5] | 54 | 28.6 [23.7, 31.5] | 90 | 25.6 [20.3, 30.1] | 97 |
| high | 183 / 82 | 100.0 [89.9, 100.0] | 40 | 51.0 [43.1, 66.8] | 77 | 49.5 [35.1, 62.0] | 90 |

#### item size: GT volume tertile

| level | items / scenes | C0 strict | C0 own % | C1 strict | C1 own % | C3 strict | C3 own % |
|---|---|---|---|---|---|---|---|
| small | 188 / 85 | 100.0 [100.0, 100.0] | 40 | 50.1 [42.5, 65.3] | 77 | 47.1 [36.4, 61.3] | 89 |
| mid | 232 / 114 | 33.9 [25.7, 39.5] | 68 | 23.7 [20.4, 31.0] | 94 | 20.7 [18.8, 23.5] | 99 |
| large | 132 / 112 | 23.5 [17.6, 34.6] | 71 | 25.2 [18.3, 34.7] | 93 | 24.6 [16.6, 35.1] | 98 |

## 3. Paired gains per stratum (arm minus reference, negative = better; strict median difference and own-item rate difference in points, paired scene-bootstrap 95 % CI)

| stratum | level | items / scenes | C1 - C0 strict (pts) | C1 - C0 own (pts) | C3 - C1 strict (pts) | C3 - C1 own (pts) |
|---|---|---|---|---|---|---|
| items per scene | 1-2 | 133 / 81 | -5.8 [-23.2, +0.4] | +17 [+7, +26] | -0.4 [-5.4, +4.5] | +6 [+1, +12] |
| items per scene | 3-4 | 178 / 53 | -8.6 [-50.5, -2.9] | +29 [+21, +36] | -6.1 [-10.9, -0.7] | +8 [+2, +13] |
| items per scene | 5-6 | 150 / 28 | -17.1 [-46.6, -5.0] | +34 [+23, +45] | -7.7 [-16.9, +2.7] | +10 [+2, +18] |
| items per scene | 7+ † | 91 / 12 | -20.6 [-60.3, -6.1] | +40 [+24, +55] | -3.4 [-7.8, +4.4] | +2 [-6, +10] |
| dish | plate | 344 / 104 | -9.5 [-17.3, -3.3] | +26 [+20, +33] | -5.7 [-7.9, -0.9] | +6 [+2, +10] |
| dish | bowl | 208 / 70 | -27.8 [-55.9, -12.2] | +33 [+24, +41] | -5.8 [-11.6, +1.2] | +9 [+3, +15] |
| lighting | none | 54 / 16 | -49.0 [-64.2, +4.6] | +31 [+16, +46] | -6.9 [-23.1, +11.1] | +11 [+0, +21] |
| lighting | studio | 75 / 29 | -29.0 [-61.3, -5.0] | +29 [+11, +46] | +0.7 [-12.2, +4.0] | +4 [-6, +17] |
| lighting | room | 423 / 129 | -11.3 [-19.8, -6.2] | +29 [+22, +35] | -4.1 [-7.9, -0.7] | +7 [+3, +11] |
| table surface | plain | 225 / 66 | -13.9 [-40.0, -3.6] | +27 [+19, +36] | -5.4 [-8.9, +1.2] | +8 [+2, +13] |
| table surface | textile | 98 / 32 | -21.6 [-57.9, -2.7] | +31 [+19, +41] | -1.6 [-10.4, +4.0] | +11 [+3, +20] |
| table surface | wood | 193 / 60 | -10.2 [-20.1, -2.6] | +31 [+21, +40] | -5.2 [-9.5, +3.1] | +4 [-1, +9] |
| table surface | stone/plaster | 36 / 16 | -28.7 [-62.2, +5.5] | +28 [+6, +49] | -10.4 [-35.1, +2.3] | +11 [+0, +23] |
| dish mesh | plain dish | 523 / 163 | -11.3 [-20.2, -6.7] | +28 [+23, +34] | -3.4 [-7.4, -0.5] | +6 [+3, +10] |
| dish mesh | gso dish † | 29 / 11 | -59.8 [-73.1, -6.4] | +41 [+18, +61] | -8.4 [-17.2, +10.9] | +21 [+0, +36] |
| camera coverage | low | 214 / 57 | -15.0 [-37.0, -4.3] | +29 [+22, +37] | -7.9 [-15.0, -1.3] | +8 [+2, +14] |
| camera coverage | mid | 183 / 57 | -22.3 [-57.8, -7.2] | +32 [+22, +42] | +0.9 [-4.3, +5.3] | +5 [+0, +12] |
| camera coverage | high | 155 / 60 | -5.0 [-19.1, +0.3] | +25 [+15, +35] | -5.1 [-11.2, +1.0] | +8 [+3, +14] |
| depth noise / pose RMS tertile | low | 178 / 58 | -16.5 [-45.3, -7.1] | +33 [+23, +43] | -5.7 [-11.6, +0.0] | +6 [+1, +13] |
| depth noise / pose RMS tertile | mid | 201 / 58 | -15.4 [-47.7, -3.8] | +26 [+17, +34] | -3.1 [-8.2, +3.0] | +11 [+5, +17] |
| depth noise / pose RMS tertile | high | 173 / 58 | -11.3 [-22.9, -3.3] | +28 [+18, +38] | -3.5 [-7.9, +2.4] | +3 [-2, +8] |
| source set | gtrain | 308 / 98 | -11.4 [-29.4, -5.2] | +27 [+20, +34] | -3.9 [-8.5, +1.0] | +8 [+4, +12] |
| source set | gval † | 24 / 7 | -39.1 [-65.0, +18.7] | +42 [+6, +60] | +2.2 [-23.9, +31.3] | -4 [-11, +0] |
| source set | v3train | 138 / 39 | -10.5 [-24.4, -0.7] | +30 [+19, +42] | -3.8 [-7.4, +0.7] | +6 [-1, +14] |
| source set | v3val | 82 / 30 | -21.9 [-66.3, +0.4] | +29 [+16, +41] | -9.2 [-15.8, +1.0] | +10 [+3, +18] |
| item kind | single | 212 / 102 | -14.3 [-20.1, -6.9] | +26 [+19, +34] | -2.2 [-7.5, +1.0] | +4 [+0, +8] |
| item kind | piece | 193 / 127 | +0.8 [-4.4, +5.2] | +23 [+16, +30] | -4.9 [-9.0, +2.3] | +6 [+2, +10] |
| item kind | pile | 88 / 33 | -65.1 [-72.0, -22.4] | +39 [+24, +53] | -6.1 [-19.2, +0.6] | +18 [+7, +30] |
| item kind | topping | 36 / 32 | -9.1 [-41.2, +0.0] | +44 [+28, +61] | +9.1 [-20.2, +36.0] | +11 [-3, +26] |
| item kind | leaves | 23 / 21 | -357.0 [-1204.1, -195.5] | +43 [+17, +68] | +727.5 [+549.7, +1139.5] | +0 [-13, +13] |
| item source | nv3d mesh | 300 / 106 | -15.2 [-30.8, -9.5] | +30 [+23, +37] | -5.3 [-8.0, -0.3] | +8 [+4, +13] |
| item source | procedural | 252 / 133 | -9.7 [-25.6, +0.1] | +28 [+20, +36] | -0.4 [-8.0, +5.2] | +6 [+1, +11] |
| occlusion proxy | low | 184 / 112 | -3.4 [-8.0, +0.0] | +14 [+8, +21] | +0.2 [-2.5, +2.8] | +1 [-2, +4] |
| occlusion proxy | mid | 185 / 88 | -11.5 [-22.6, -3.9] | +36 [+27, +46] | -3.0 [-8.0, +0.8] | +8 [+2, +13] |
| occlusion proxy | high | 183 / 82 | -49.0 [-54.5, -32.6] | +37 [+28, +45] | -1.4 [-15.3, +4.8] | +13 [+6, +20] |
| item size | small | 188 / 85 | -49.9 [-57.5, -34.7] | +37 [+28, +46] | -3.0 [-13.8, +5.8] | +12 [+4, +19] |
| item size | mid | 232 / 114 | -10.3 [-15.2, -2.1] | +26 [+19, +33] | -3.0 [-8.5, -0.3] | +4 [+1, +8] |
| item size | large | 132 / 112 | +1.7 [-4.6, +7.9] | +22 [+14, +30] | -0.6 [-6.3, +4.7] | +5 [+2, +9] |

## 4. Which covariates survive adjustment (OLS of strict APE capped at 100, scene-cluster bootstrap 2,000 draws, descriptive)

Unadjusted strata overlap heavily (touch, item size, item count and kind are correlated: more items means more contact and smaller items). Coefficients are capped APE points per unit; reference = plate, non-textile table, kinds single/piece, a lit HDRI, procedural dish.

| term | C1 coef [95% CI] | C3 coef [95% CI] |
|---|---|---|
| intercept | +24.5 [+18.1, +31.7] | +20.8 [+14.7, +28.3] |
| touch (per 0.1) | +6.5 [+3.5, +9.4] | +5.8 [+3.0, +8.5] |
| ln(GT vol/100mL) | -3.2 [-6.5, +0.2] | -0.7 [-4.1, +2.2] |
| items/3 | -1.0 [-5.4, +2.9] | +1.3 [-3.6, +4.9] |
| bowl | +5.3 [-1.2, +10.8] | +5.2 [-1.4, +11.1] |
| textile table | +7.4 [-0.2, +14.9] | +4.6 [-1.9, +10.8] |
| min camera elev (per 10deg) | -1.3 [-4.4, +1.9] | -1.2 [-4.0, +1.9] |
| kind pile | +2.1 [-6.8, +11.7] | -1.5 [-10.0, +8.3] |
| kind topping | +5.3 [-12.8, +24.3] | +15.7 [-2.2, +34.3] |
| kind leaves | +43.8 [+25.1, +63.6] | +68.7 [+58.5, +80.1] |
| HDRI none | +7.2 [-2.2, +17.5] | +5.1 [-4.0, +15.0] |
| gso dish | +1.6 [-15.8, +15.0] | +3.9 [-5.8, +11.6] |

Reading: touch is robust; leaves is a metric-definition effect; bowl, textile table and no-HDRI are positive but their CIs include 0 once adjusted; item count, camera elevation and size add nothing detectable after touch. A linear capped-APE model on a median-of-bounded outcome is a rough lens; it ranks, it does not estimate effects.

## 5. Composed plated end-to-end kcal error (MODEL-BASED ESTIMATE, NOT A MEASUREMENT)

Construction (`compose.py`). For each of the 552 dev GT items, the estimated item volume is the arm's strict estimate (ratio est/GT volume; a missed or merged-away item has ratio 0, i.e. APE 100). Each item then receives one density x name x kcal-lookup factor F drawn at random from the MetaFood3D pool (non-bowl, n = 284): F = kcal(oracle volume, VLM-predicted name, table density, FNDDS kcal/g) / sheet kcal, from `results/error_budget/mass/rows_after.csv` (the stage errors of `MASS_BUDGET.md`: density at oracle name 14.3 % held-out, wrong-name effect, and the lookup). Item kcal ratio = volume ratio x F. True item kcal = GT volume x a kcal/mL drawn jointly with F (GT kcal / sheet volume of the same MF3D object). Dish total = sum over scored items plus the volume of extra kept items (those owning no scored GT item) at a random estimated kcal/mL, against the scored GT total. 2,000 replicates; each resamples the 174 scenes and the MF3D pool, so the interval carries the scene sampling and the pool's finite size. Per-item statistic = median strict kcal APE over 552 items (missed = 100); dish statistic = median over scenes.

**Assumptions, stated plainly:** (a) the segmentation/volume error and the F factor are independent; (b) MF3D single-item objects with their VLM name accuracy (~70 % top-1) stand in for plated foods and for what the VLM would name on a plate, which is unmeasured (all dev seg numbers use oracle names); (c) each plated item draws F independently, no meal-level correlation of density bias; (d) the synthetic dev scenes' GT volumes are the truth, MF3D densities come from real weighed food, so the two halves of the product are never observed together; (e) leaves and toppings are scored through their `volume_ml` ratio as above (sensitivity row without them); (f) dev is exploratory and the arm numbers carry the shared-asset flattering of C3.

**Validation of the independence assumption on MF3D, where the true joint is observable.** Actual joint kcal APE of the MF3D pipeline (carved volume x predicted-name table density, n = 284): 29.7 % median. Recomposing it by pairing each object's volume-error factor with a random other object's F: 33.0 [28.2, 39.1] %. The independent composition covers the observed value and sits about 3 points above it, so independence probably over-states the composed error slightly (real volume and density errors partly offset) on single items; on plated food the sign of that bias is unknown.

| scenario | arm | per-item kcal APE median (strict) | per-item mean | dish-total kcal APE median |
|---|---|---|---|---|
| headline | C0 | 73.5 [60.5, 85.7] | 132 | 38.7 [30.0, 48.2] |
| headline | C1 | 52.3 [44.9, 61.0] | 84 | 37.3 [28.9, 46.7] |
| headline | C3 | 50.8 [43.6, 59.2] | 116 | 37.6 [29.3, 46.8] |
| seg perfect (ratio=1) | C0 | 30.4 [23.5, 37.9] | 50 | 27.8 [20.6, 36.6] |
| seg perfect (ratio=1) | C1 | 30.4 [23.5, 37.9] | 50 | 27.8 [20.6, 36.6] |
| seg perfect (ratio=1) | C3 | 30.4 [23.5, 37.9] | 50 | 27.8 [20.6, 36.6] |
| density/name/kcal perfect (F=1) | C0 | 45.0 [38.4, 55.6] | 107 | 19.3 [15.3, 25.2] |
| density/name/kcal perfect (F=1) | C1 | 31.3 [27.4, 36.1] | 57 | 18.4 [14.2, 22.6] |
| density/name/kcal perfect (F=1) | C3 | 27.9 [23.7, 31.7] | 86 | 18.6 [14.4, 23.5] |
| pool = MF3D held-out only | C0 | 76.5 [61.0, 88.4] | 129 | 38.6 [29.3, 50.2] |
| pool = MF3D held-out only | C1 | 52.8 [44.6, 62.4] | 82 | 37.0 [28.1, 47.7] |
| pool = MF3D held-out only | C3 | 51.0 [42.6, 60.7] | 113 | 37.3 [28.7, 47.6] |
| excl. leaves + toppings | C0 | 63.9 [52.0, 77.5] | 84 | 38.6 [29.4, 48.3] |
| excl. leaves + toppings | C1 | 49.1 [41.7, 57.9] | 69 | 37.6 [29.0, 46.9] |
| excl. leaves + toppings | C3 | 46.9 [39.7, 54.9] | 66 | 37.9 [29.4, 47.2] |
| equal kcal/mL across items | C0 | 73.5 [60.5, 85.7] | 132 | 33.7 [26.0, 43.1] |
| equal kcal/mL across items | C1 | 52.3 [44.9, 61.0] | 84 | 32.4 [25.4, 41.2] |
| equal kcal/mL across items | C3 | 50.8 [43.6, 59.2] | 116 | 32.6 [25.4, 41.4] |

Headline (C1, the current main-path candidate on dev): **per-item kcal APE median 52.3 % [44.9, 61.0], dish-total kcal APE median 37.3 % [28.9, 46.7]**. C0 (the shipped default `foodscan.main.SETTINGS`): 73.5 % [60.5, 85.7] per item, 38.7 % [30.0, 48.2] per dish. C3 (dev-flattered): 50.8 % [43.6, 59.2], 37.6 % [29.3, 46.8].

What the decomposition says (C1; same replicates with a stage made perfect): with perfect segmentation/volume (ratio 1 for every item, no extras) the per-item median is 30.4 % [23.5, 37.9] and the dish total 27.8 % [20.6, 36.6]; with perfect density/name/kcal (F = 1) the per-item median is 31.3 % [27.4, 36.1] and the dish total 18.4 % [14.2, 22.6]. Per item the two stages are of equal size (about 21 points each off the 52 %). Per dish the density/name side is the larger share (37.3 -> 18.4 when it is removed, -> 27.8 when segmentation is). The measured dish-total volume error (15-16 %, section 2) is the only fully measured part of the chain; the dish-total kcal figure is larger than that because item-level density and naming errors (median APE 30 %; F 5th to 95th percentile 0.18 to 2.28 of the true kcal, heavy tails) do not cancel across the 1-8 items of a plate.

Consequences, with the same status as the model:
- A perfect segmentation upgrade would move dish-total kcal by about 9-10 points (37 -> 28), a perfect density/name stage by about 19 points. The earlier hypothesis (AUDIT, "even a perfect segmentation upgrade moves dish-total kcal by under ~3 points; dish total ~20-25 %") is not supported at its size: the composed dish total is higher (about 37 %) and the segmentation share is larger than 3 points, though still the smaller share. The realized C0 -> C1 change in dish-total kcal is small (-1.4 points, CIs overlapping), consistent with that C1 changes which item owns the volume but leaves the dish volume as it was (dish-total volume APE 15.2 -> 16.4 %, section 2 header check).
- Sensitivities do not change the story: held-out MF3D pool only (C1 52.8 / 37.0), without leaves and toppings (49.1 / 37.6), equal kcal/mL for all items (52.3 / 32.4, the dish figure falls because kcal/mL spread across items no longer weights errors).

## 6. Caveats

- Everything here is dev, synthetic, oracle names and oracle (arkit) poses; dev shares assets with C3's training set and C1's prompt was chosen on a 40-scene subset of dev. Not confirmatory.
- Strata are not independent; effective sample is scenes (174), not items (552). Strata with fewer than 15 scenes or items are marked † and not interpreted (7+ items per scene 12 scenes, HDRI none 16 scenes just above the line but with CIs to 100, gso dish 11, gval 7, topping and leaves are thin and affected by the volume-definition mismatch).
- Lighting and camera coverage are weakly measured: HDRI is a name, not a luminance; camera elevation is the sim's 24-view orbit. Real low-light, specular, glossy-plate and short or uneven orbits remain untested; this experiment cannot rule them out.
- Table and HDRI groupings and tertile cuts were fixed in the script before the numbers were seen, but the choice of what to stratify was driven by availability in the spec; no multiplicity correction was applied across about 35 strata and three arms.
- The composed kcal is a model with an assumed-independence structure and MF3D marginals that are not plated, not VLM-named on plates, and use the density table's 14 % at oracle name plus 30 % effects of naming. It validated within 3.3 points on single items; there is no plated weighed-kcal measurement behind it.
- The "own-item" rate counts 'matched' status from `eval.samlift_report.gt_rows`; the dish-total statistic uses the scorer's convention (sum of kept item volumes, includes extra items).
