# Frame subsampling: cost per scan (CPU and GPU seconds, upload size), measured on the chain's own logs

CPU seconds = prep + lift-a + bundle + the run cells (2 pipelines, automatic order) + the run-M cells (2 pipelines, masks-first order) of the scan, as the runner printed them (one thread, one day-partition node; the same code on another node, another time, varies by 1.2-1.9 x, so the replicates over phases are shown). GPU seconds = the 8B namer + SAM 3 pass A + SAM 3 pass B of the scan (pass B runs only for a scan whose A5 names hold a prompt that pass A did not dump: column 'pass B'); the fixed seconds of a GPU job (server and model start-up) are not in them. Upload = bytes of the folder the upload sends (rgb, depth, conf, frames.jsonl, meta.json, subsample.json).

| scan | N | phase | frames | upload MB | CPU s | GPU s | pass B | complete | deg per kept frame | median step deg |
|---|---|---|---|---|---|---|---|---|---|---|
| 212836 | 48 | 0 | 48 | 43.3 | 890 | 26 | not needed | yes | 8.01 | 4.90 |
| 212836 | 48 | 1 | 48 | 42.9 | 855 | 30 | timed | yes | 8.01 | 5.13 |
| 212836 | 48 | 2 | 48 | 43.2 | 896 | 30 | timed | yes | 8.01 | 4.75 |
| 212836 | 96 | 0 | 96 | 85.8 | 1450 | 60 | timed | yes | 3.96 | 2.53 |
| 212836 | 96 | 1 | 96 | 85.9 | 1350 | 60 | timed | yes | 3.96 | 2.52 |
| 212836 | 96 | 2 | 96 | 86.0 | 1372 | 60 | timed | yes | 3.96 | 2.66 |
| 212836 | 128 | 0 | 128 | 113.8 | 1429 | 82 | timed | yes | 2.96 | 1.98 |
| 212836 | 128 | 1 | 128 | 114.9 | 1456 | 87 | timed | yes | 2.96 | 1.88 |
| 212836 | 128 | 2 | 128 | 114.5 | 1478 | 87 | timed | yes | 2.96 | 1.94 |
| 212836 | all | 0 | 292 | 261.0 | 1890 | 192 | timed | yes | - | - |
| 213105 | 48 | 0 | 48 | 41.0 | 672 | 26 | not needed | yes | 4.53 | 1.62 |
| 213105 | 48 | 1 | 48 | 40.8 | 740 | 25 | not needed | yes | 4.53 | 1.80 |
| 213105 | 48 | 2 | 48 | 41.2 | 629 | 26 | not needed | yes | 4.53 | 1.70 |
| 213105 | 96 | 0 | 96 | 82.3 | 1100 | 49 | not needed | yes | 2.24 | 0.89 |
| 213105 | 96 | 1 | 96 | 81.9 | 1011 | 50 | not needed | yes | 2.24 | 0.89 |
| 213105 | 96 | 2 | 96 | 82.2 | 1110 | 60 | timed | yes | 2.24 | 0.84 |
| 213105 | 128 | 0 | 128 | 109.6 | 1089 | 66 | not needed | yes | 1.68 | 0.60 |
| 213105 | 128 | 1 | 128 | 109.3 | 1131 | 66 | not needed | yes | 1.68 | 0.61 |
| 213105 | 128 | 2 | 128 | 109.5 | 1190 | 77 | timed | yes | 1.68 | 0.59 |
| 213105 | all | 0 | 207 | 177.0 | 1365 | 143 | timed | yes | - | - |

## Per scan and N: mean over the phases (min - max)

| scan | N | runs | frames | upload MB | CPU s mean (min - max) | GPU s mean (min - max) | upload at 0.75 MB/s, s |
|---|---|---|---|---|---|---|---|
| 212836 | 48 | 3 | 48 | 43.1 | 880 (855 - 896) | 29 (26 - 30) | 58 |
| 212836 | 96 | 3 | 96 | 85.9 | 1390 (1350 - 1450) | 60 (60 - 60) | 115 |
| 212836 | 128 | 3 | 128 | 114.4 | 1454 (1429 - 1478) | 86 (82 - 87) | 153 |
| 212836 | all | 1 | 292 | 261.0 | 1890 (1890 - 1890) | 192 (192 - 192) | 348 |
| 213105 | 48 | 3 | 48 | 41.0 | 680 (629 - 740) | 26 (25 - 26) | 55 |
| 213105 | 96 | 3 | 96 | 82.1 | 1074 (1011 - 1110) | 53 (49 - 60) | 109 |
| 213105 | 128 | 3 | 128 | 109.4 | 1136 (1089 - 1190) | 70 (66 - 77) | 146 |
| 213105 | all | 1 | 207 | 177.0 | 1365 (1365 - 1365) | 143 (143 - 143) | 236 |

GPU jobs of the chain: 5, 2325 s = 0.65 GPU-h. Types: gpu_h100, gpu_h200.

| job | name | partition (GPU type) | elapsed s | node |
|---|---|---|---|---|
| 35743910 | rsub_gpu_a | gpu_h200 | 757 | a1124u02n01 |
| 35743911 | rsub_gpu_a | gpu_h200 | 706 | a1124u02n01 |
| 35743913 | rsub_gpu_b | gpu_h200 | 303 | a1124u19n01 |
| 35743914 | rsub_gpu_b | gpu_h200 | 554 | a1126u11n01 |
| 35743918 | rsub_kfb | gpu_h100 | 5 | a1127u05n01 |

## Fitted cost model (fixed + per-frame seconds, affine fit over the scans of this chain)

| stage | fixed s | s per frame | scans |
|---|---|---|---|
| prep | 97.2 | 0.28178 | 20 |
| lift_a | 83.8 | 0.66516 | 20 |
| bundle | 8.2 | 0.11077 | 20 |
| run | 139.6 | 1.15338 | 20 |
| run_shipped | 79.4 | 0.71486 | 20 |
| run_m | 130.0 | 0.89713 | 20 |
| run_shipped_m | 146.8 | 0.58887 | 20 |

GPU: SAM 3 pass A 0.5143 s/frame, pass B 0.1214 s/frame, 8B namer 1.53 s/scan, fixed seconds of a GPU job: stage a 168.2, stage b 338.0.
