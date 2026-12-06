# Costs of rehearsal (ii) of A11 (measured, cluster chain) and a projection for the registered session

Measured numbers are read from `costs.csv`, `projection.json` and the files named in `tools.realsession_a11_projection`.  Everything under 'Projection' is arithmetic on those numbers and nothing else; no scan of session length was run (the two development scans have 292 and 207 frames, the session's up to 1125), so the frame-dependent figures extrapolate beyond the measured range and are given under two models.

## Measured: the stages of the chain (Slurm accounting: Elapsed, TotalCPU, MaxRSS of the batch step; MaxRSS is sampled by Slurm and can miss a short peak)

| attempt | stage | job id | scan | frames | state | elapsed s | CPU s | peak RSS GiB |
|---|---|---|---|---|---|---|---|---|
| 1 | cell | 35966225_0 | 212836 | 292 | COMPLETED | 277 | 331.3 | 2.13 |
| 1 | cell | 35966225_1 | 213105 | 207 | COMPLETED | 517 | 647.0 | 1.59 |
| 1 | sil | 35966297_0 | 212836 | 292 | FAILED | 4 | 2.4 | 0.08 |
| 1 | sil | 35966297_1 | 213105 | 207 | FAILED | 5 | 2.5 | 0.07 |
| 1 | gpu | 35966300 |  |  | COMPLETED | 334 | 300.3 | 25.54 |
| 1 | sam | 35966371_0 | 212836 | 292 | COMPLETED | 152 | 148.5 | 2.39 |
| 1 | sam | 35966371_1 | 213105 | 207 | COMPLETED | 174 | 170.6 | 2.24 |
| 1 | collect | 35966373 |  |  | COMPLETED | 2 | 1.1 | 0.04 |
| 2 | cell | 35968443_0 | 212836 | 292 | COMPLETED | 1 | 0.8 | 0.04 |
| 2 | cell | 35968443_1 | 213105 | 207 | COMPLETED | 1 | 0.8 | 0.04 |
| 2 | sil | 35968445_0 | 212836 | 292 | COMPLETED | 76 | 72.9 | 0.25 |
| 2 | sil | 35968445_1 | 213105 | 207 | COMPLETED | 96 | 93.0 | 0.23 |
| 2 | sam | 35968446_0 | 212836 | 292 | COMPLETED | 44 | 41.4 | 1.76 |
| 2 | sam | 35968446_1 | 213105 | 207 | COMPLETED | 80 | 78.3 | 2.14 |
| 2 | collect | 35968447 |  |  | COMPLETED | 2 | 0.9 | 0.04 |

## Measured: the cell stage (first attempt; one array task per cell) and the runs

| scan | frames | runs | seconds per run | elapsed s | CPU s | peak RSS kB | seconds outside the runs |
|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | 292 | 1 | 259.2 | 277 | 331.3 | 2237284 | 17.8 |
| 20261017_213105_scan | 207 | 2 | 253.9, 248.6 | 517 | 647.0 | 1666112 | 14.5 |

Seconds per frame of a run: 761.7 s over 706 frame-runs = 1.0789 s per frame (proportional model); through the two shift-0 runs [292, 259.2] and [207, 253.9] (frames, seconds): slope 0.0624 s per frame, intercept 241.0 s (linear model).  Seconds outside the runs per frame: 0.0647.  CPU seconds over elapsed seconds of the cell tasks: 1.232.

Peak RSS of the cell task: 7822.4 kB per frame (proportional); linear through the two scans: slope 6719.7 kB per frame, intercept 275140 kB.

## Measured: sil, sam, the GPU job

* sil (repaired attempt): 6 fits, 164.0 s in all over 1412 hull frames = 0.1161 s per fit and frame; peak RSS 258792 kB.
* sam (first, cold attempt; the meshes are loaded and voxelised by the first fit of an item): first fit of an item 70.2 s on average over 4 items; a later shift of the same item 17.8 s on average over 2 fits; task seconds 148.2, 170.1; peak RSS 2508444 kB.
* GPU job on NVIDIA H100 80GB HBM3: 48 views in 334 s of job wall time = 0.0928 GPU-hours (cap of the rehearsal 0.5); per-view seconds summed 224.0 s; first view 11.72 s, the other views 4.52 s on average; start-up and model load = 334 - 224.0 = 110.0 s; peak GPU memory allocated 17.8 GB, reserved 22.1 GB; host peak RSS 26775316 kB.

## Measured: sizes and transfers

* meshes: 48 files, 284014035 bytes in all, mean 5916959 bytes, smallest 3684168, largest 8506153 (from `ls -l` on the cluster; they stay on scratch).
* views: 68115680 bytes for 48 = 1419077 bytes per view; cells (lift and poses) 2095679 bytes; sil 7702; sam 7395; fetch_a11 43880; sam3d_out folder 284026763 (du -sb).
* deploy: 48087040 bytes in 132.59 s (first, includes the cluster-side copy of the data folder) and 48199680 bytes in 92.30 s (second); submit 21.51 s; fetch: 43880 bytes (du -sb of the fetched folder).

## Projection for the registered session (arithmetic on the numbers above; a PROJECTION, not a measurement)

Parameters (planner's brief, run sheet): 12 plates, 56 cells, 1344 views = 1344 / 12 views per item = 112 items = 2 items per cell, scans up to 1125 frames, GPU cap 8 GPU-hours, `--cpu-mem` default 40G, run sheet section 11: 24.2 to 34.1 GiB per cell.

* Seconds per run at 1125 frames: proportional 1.0789 x 1125 = 1214 s; linear 241.0 + 0.0624 x 1125 = 311 s.  Outside the runs: 0.0647 x 1125 = 73 s per cell.
* Runs per cell: shift 0, plus one per distinct measured shift (the hull run is inside the run's time).  Fits per cell: one per item and run of the item (an item has its own shift at most).

| scenario | runs per cell | fits per cell | cell task s (proportional) | cell task s (linear) | sil task s | sam task s | CPU hours, 56 cells (proportional) | CPU hours, 56 cells (linear) |
|---|---|---|---|---|---|---|---|---|
| A no plate floor file | 1 | 2 | 1287 | 384 | 261 | 140 | 30.9 | 13.6 |
| B plate floor file, one measured shift per cell (as the rehearsal) | 2 | 4 | 2500 | 695 | 523 | 176 | 58.8 | 24.2 |
| C plate floor file, a measured shift per item | 3 | 4 | 3714 | 1006 | 523 | 176 | 82.1 | 30.2 |

CPU hours = 56 x (cell task s x 1.232 + sil task s + sam task s) / 3600.  Wall time with all 56 tasks of a stage running at once = the longest task of the stage; queue time is not in these numbers (measured here: the cell and sil tasks started within 4 s of being eligible, the GPU job within 1 s of the last cell; the queue was light).

* GPU: 110.0 s start-up + (11.72 - 4.52) s for the first view + 1344 x 4.52 s = 6189 s = 1.72 GPU-hours = 21 % of the cap of 8.
* Peak memory of a cell task at 1125 frames: proportional 7822.4 x 1125 / 1048576 = 8.39 GiB; linear 7.47 GiB; against `--cpu-mem` 40G and the 24.2 to 34.1 GiB of section 11 (a larger figure: keep it as the safe value for the request).  For comparison, quoted from docs/REAL_SESSION_RUN.md and not measured here: a run of the same two scans in the A3 rehearsal took 261 to 313 s and 4.6 to 6.3 GiB, so the sampled peaks above (2.13 and 1.59 GiB for the cell tasks) are lower than that measurement by a factor of 2.2 to 4.0 and the request must follow the larger figure.  sil task 0.95 GiB (proportional to frames), sam task 2.39 GiB (independent of frames).
* Scratch bytes: views 1344 x 1419077 = 1907239040; meshes 1344 x 5916959 = 7952392980; cells (lift, poses; proportional to frames, every scan at 1125 frames) 264584723; sil + sam + fetch folder 1651356.
* Bytes fetched: 43880 x 28 = 1228640; bytes uploaded per deploy: 48199680 at 0.52 MB/s or better (48199680 / 92.30 s, includes the cluster-side copy).
