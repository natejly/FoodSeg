# E2_near_plane: what did the low camera come close to? (validation set, T2 captures)

* scenes with a T2 scan: 107; T2 capture fails E2_near_plane (a frame with smallest noise-free depth < 0.06 m): **12**
* cause of the deciding frame, per scene: {'table_object': 12} (of those failing E2 ONLY: {'table_object': 12})
* cause per offending frame: {'table_object': 13}; kinds {'low_frame': 13}
* near misses, low frames with smallest depth in [0.06, 0.1) m (scenes that pass or fail): {'n_frames': 10, 'n_scenes': 8, 'cause_counts': {'table_object': 10}}
* E2 failures in scenes with at least one distractor: 12 of 12 (scenes with a distractor: 50 of 107); failures without any distractor: []

## Failure rate by scene property (all scenes with a T2 scan)

* by distractors: 0: 0 of 57 (0 %); 1: 2 of 19 (10 %); 2: 6 of 18 (33 %); 3: 4 of 13 (31 %)
* by recipe: v1: 4 of 54 (7 %); v2: 8 of 53 (15 %)
* by layout: crowded: 10 of 81 (12 %); sparse: 2 of 26 (8 %)
* by stratum: duplicates: 2 of 27 (7 %); lookalike: 5 of 26 (19 %); mixed: 3 of 28 (11 %); sparse: 2 of 26 (8 %)

## Failing scenes

| scene | class | frame | min depth (m) | cause | object | object top (m) | camera height (m) | camera radius (m) | radial gap (m) | az offset (deg) |
|---|---|---|---|---|---|---|---|---|---|---|
| s992224 | e2_only | 27 (low) | 0.0447 | table_object | mug | 0.095 | 0.117 | 0.361 | 0.035 | 6 |
| s992227 | e2_only | 24 (low) | 0.0508 | table_object | glass | 0.095 | 0.106 | 0.278 | 0.046 | 9 |
| s992252 | e2_only | 24 (low) | 0.0335 | table_object | bottle | 0.246 | 0.114 | 0.321 | 0.024 | -5 |
| s992253 | e2_only | 25 (low) | 0.0471 | table_object | mug | 0.091 | 0.129 | 0.301 | 0.036 | 4 |
| s992253 | e2_only | 28 (low) | 0.0548 | table_object | glass | 0.104 | 0.122 | 0.308 | 0.051 | 8 |
| s993202 | e2_only | 28 (low) | 0.0535 | table_object | glass | 0.106 | 0.086 | 0.304 | 0.055 | -8 |
| s993203 | e2_only | 26 (low) | 0.0428 | table_object | bottle | 0.243 | 0.155 | 0.381 | 0.044 | 5 |
| s993218 | e2_only | 25 (low) | 0.0595 | table_object | mug | 0.084 | 0.120 | 0.296 | 0.041 | 9 |
| s993230 | e2_only | 25 (low) | 0.0329 | table_object | glass | 0.123 | 0.121 | 0.320 | 0.035 | -4 |
| s993232 | e2_only | 24 (low) | 0.0325 | table_object | mug | 0.096 | 0.112 | 0.304 | 0.026 | -4 |
| s993233 | e2_only | 25 (low) | 0.0446 | table_object | shaker | 0.077 | 0.108 | 0.306 | 0.034 | 6 |
| s993242 | e2_only | 24 (low) | 0.0552 | table_object | mug | 0.096 | 0.105 | 0.342 | 0.055 | 6 |
| s993250 | e2_only | 24 (low) | 0.0524 | table_object | glass | 0.105 | 0.082 | 0.303 | 0.056 | -7 |
