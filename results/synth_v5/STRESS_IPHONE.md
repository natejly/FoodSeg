# Single-item stress tests with the iphone_v2 sensor (NV-3D, MF3D held-out)

Same objects, trajectories and RGB as the existing 2 mm scans (`eval.mf3d_to_scan`, new option `--noise-profile iphone_v2`; default output bit-identical, test `tests/test_mf3d_noise_profile.py`).
Depth = noise-free cast at RGB resolution, area-averaged to 256x192, then `synth.lidar.simulate` with the iphone_v2 sensor (per-scan sensor drawn from crc32(key); persistent world field, edge ramp, confidence 0/1/2).
Drift = `eval.verify2_drift` (same generator as sections 3.3/3.4, fresh salt 9001, scale 1.0; translation RMS p10/p50/p90 = 6.2 / 13.4 / 19.3 mm on NV-3D, 6.1 / 12.4 / 19.2 mm on MF3D).
Poses are the true ones in the clean rows; the sensor model's own per-frame pose noise is NOT added (the drift rows are the pose-error condition).

Configs, all `run_meal`-equivalent via `eval.mf3d_e2e_run ... --volume auto`, oracle names, GT masks:
- default: built-in pose refinement, `FOODSCAN_GRAVITY_GATE_MODE=hard`
- adapt: built-in kwargs + `noise_adapt: true` (full dict, not just the flag; `run_meal` replaces rather than merges `--pose-refine-kw`)
- shrink: default refinement with `FOODSCAN_GRAVITY_GATE_MODE=shrink`

Tables: `eval.noise_report vol` (APE = |est/truth - 1|, median; paired bootstrap over scans, 10000 draws, seed 12345, 95 % percentile CI of the change in median APE, negative = better than default).
Scan sets: nv_i2 / nv_i2d = clean / drifted NV-3D (105 scans; 41 test half, 99 scored), mf_i2 / mf_i2d = clean / drifted MF3D (125 watertight; 63 held-out). Snapshot: see SNAPSHOT.txt line below.

Commands (Bouchet, own dir `resume_synthv5`, scratch `synthv5/stress`): `scripts/bouchet/synthv5_stress_render.sbatch` (jobs 33148127 nv, 33148128 mf), `synthv5_stress_chain.sh 33148127 33148128` (drift job 33148327, volume jobs 33148328-33148339), `synthv5_stress_tables.sh`.

## Summary (median APE %, change vs default in points [95 % CI])

| Set | n | legacy 2 mm, section 3.4 (for context) | iphone_v2 default | adapt | shrink |
|---|---|---|---|---|---|
| NV-3D clean, all | 99 | 2 mm clean 2.17; 5 mm 4.85 | 9.25 | +0.00 [0.00, 0.00] | +0.00 [-0.36, +0.11] |
| NV-3D clean, test half | 41 | - | 8.14 | +0.00 [0.00, 0.00] | -0.00 [-0.14, +0.06] |
| NV-3D drifted, all | 99 | 2 mm + drift 4.06; 5 mm + drift 8.48 | 7.82 | +0.08 [0.00, +0.38] | -0.00 [-0.27, +0.33] |
| NV-3D drifted, test half | 41 | - | 6.23 | +0.00 [0.00, +0.64] | +0.07 [-0.36, +0.15] |
| MF3D clean, held-out | 63 | 5 mm 4.90 | 5.33 | +0.00 [0.00, 0.00] | -0.21 [-1.09, +0.14] |
| MF3D clean, all | 125 | - | 6.27 | +0.00 [0.00, 0.00] | -0.11 [-0.34, +0.10] |
| MF3D drifted, held-out | 63 | 2 mm + drift 3.09; 5 mm + drift 8.04 | 6.68 | +0.00 [-0.82, +0.58] | -0.29 [-2.13, +0.20] |
| MF3D drifted, all | 125 | - | 7.62 | +0.00 [-0.33, +0.17] | -0.51 [-1.01, +0.05] |

Legacy column: BEST_RESULTS 3.4 / 3.1 (white or `noise_add` correlated noise at 2 mm or 5 mm total, different drift draws, so only indicative; the 2 mm clean MF3D median was 3.92 % on all 290 scans).

## Full tables


#### NV-3D nv_i2, test half 41
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] |
|---|---|---|---|---|---|---|---|---|
| default | 41 | 8.14 | -3.26 | 10.19 | 21.5 | 34 % | 5 % |  |
| adapt | 41 | 8.14 | -3.26 | 10.19 | 21.5 | 34 % | 5 % | +0.00 [+0.00, +0.00] |
| shrink | 41 | 8.14 | -3.26 | 10.19 | 21.5 | 34 % | 5 % | -0.00 [-0.14, +0.06] |
(paired n = 41; scans present in some config but not paired: 174)

#### NV-3D nv_i2, all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] |
|---|---|---|---|---|---|---|---|---|
| default | 99 | 9.25 | -4.45 | 11.49 | 22.5 | 33 % | 2 % |  |
| adapt | 99 | 9.25 | -4.45 | 11.49 | 22.5 | 33 % | 2 % | +0.00 [+0.00, +0.00] |
| shrink | 99 | 9.25 | -4.45 | 11.48 | 22.6 | 33 % | 2 % | +0.00 [-0.36, +0.11] |
(paired n = 99; scans present in some config but not paired: 0)

#### NV-3D nv_i2d, test half 41
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] |
|---|---|---|---|---|---|---|---|---|
| default | 41 | 6.23 | -0.94 | 9.26 | 22.0 | 39 % | 100 % |  |
| adapt | 41 | 6.23 | -0.94 | 9.35 | 22.0 | 37 % | 100 % | +0.00 [+0.00, +0.64] |
| shrink | 41 | 6.30 | -0.94 | 9.27 | 22.0 | 39 % | 100 % | +0.07 [-0.36, +0.15] |
(paired n = 41; scans present in some config but not paired: 174)

#### NV-3D nv_i2d, all 99
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] |
|---|---|---|---|---|---|---|---|---|
| default | 99 | 7.82 | -1.74 | 10.50 | 21.5 | 38 % | 100 % |  |
| adapt | 99 | 7.91 | -1.74 | 10.47 | 21.5 | 38 % | 100 % | +0.08 [+0.00, +0.38] |
| shrink | 99 | 7.82 | -1.75 | 10.50 | 21.5 | 38 % | 100 % | -0.00 [-0.27, +0.33] |
(paired n = 99; scans present in some config but not paired: 0)

#### MF3D mf_i2, held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] |
|---|---|---|---|---|---|---|---|---|
| default | 63 | 5.33 | -0.39 | 10.27 | 24.5 | 48 % | 8 % |  |
| adapt | 63 | 5.33 | -0.39 | 10.27 | 24.5 | 48 % | 8 % | +0.00 [+0.00, +0.00] |
| shrink | 63 | 5.12 | -0.39 | 10.26 | 24.9 | 49 % | 8 % | -0.21 [-1.09, +0.14] |
(paired n = 63; scans present in some config but not paired: 0)

#### MF3D mf_i2, all 125
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] |
|---|---|---|---|---|---|---|---|---|
| default | 125 | 6.27 | -1.30 | 11.66 | 24.6 | 38 % | 9 % |  |
| adapt | 125 | 6.27 | -1.30 | 11.66 | 24.6 | 38 % | 9 % | +0.00 [+0.00, +0.00] |
| shrink | 125 | 6.15 | -1.32 | 11.65 | 24.9 | 38 % | 9 % | -0.11 [-0.34, +0.10] |
(paired n = 125; scans present in some config but not paired: 0)

#### MF3D mf_i2d, held-out 63
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] |
|---|---|---|---|---|---|---|---|---|
| default | 63 | 6.68 | +3.14 | 11.24 | 27.6 | 43 % | 98 % |  |
| adapt | 63 | 6.68 | +3.14 | 11.29 | 27.6 | 43 % | 100 % | +0.00 [-0.82, +0.58] |
| shrink | 63 | 6.39 | +1.88 | 11.04 | 27.5 | 44 % | 98 % | -0.29 [-2.13, +0.20] |
(paired n = 63; scans present in some config but not paired: 0)

#### MF3D mf_i2d, all 125
| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs default [95% CI] |
|---|---|---|---|---|---|---|---|---|
| default | 125 | 7.62 | +2.38 | 12.15 | 26.7 | 38 % | 99 % |  |
| adapt | 125 | 7.62 | +2.38 | 12.22 | 26.7 | 38 % | 100 % | +0.00 [-0.33, +0.17] |
| shrink | 125 | 7.11 | +1.44 | 12.06 | 26.6 | 38 % | 99 % | -0.51 [-1.01, +0.05] |
(paired n = 125; scans present in some config but not paired: 0)
done

## Reading

- iphone_v2 noise without drift is much harsher than 2 mm white noise: NV-3D clean median 9.25 % (2.17 % legacy) with a signed bias of -4.5 %, MF3D held-out 5.33 %. The estimated noise level of these scans (`volume.depth_noise_sigma`, `stress_depthstats_nv_i2.json`, 8 scans, true poses) is about 2.3 mm, below the 2.8 mm threshold at which `noise_adapt` changes anything, so adapt is bit-identical to default on every clean row (and refinement is accepted on only 2-9 % of clean scans, as designed).
- With drift, refinement is accepted on 98-100 % of scans. `noise_adapt` is no better than default on any row (changes +0.00 to +0.08 points, all CIs include 0). The 3-5 point gain seen with 5 mm correlated noise plus drift (section 3.5) does not appear. Likely reason (not tested): that noise was 5 mm in-frame, iphone_v2's in-frame noise is 1.8-2.4 mm, so the silhouette tolerance is not the binding error.
- `shrink` (`FOODSCAN_GRAVITY_GATE_MODE=shrink`) is neutral on NV-3D (|change| <= 0.07) and slightly better on MF3D (-0.11 clean all, -0.29 drifted held-out [-2.13, +0.20], -0.51 drifted all [-1.01, +0.05]); no 95 % CI excludes zero (the MF3D drifted-all upper limit is +0.05). No regression on any clean row.
