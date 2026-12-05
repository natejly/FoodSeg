# E2_near_plane: what did the low camera come close to? (train set, T2 captures)

* scenes with a T2 scan: 127; T2 capture fails E2_near_plane (a frame with smallest noise-free depth < 0.06 m): **8**
* cause of the deciding frame, per scene: {'table_object': 8} (of those failing E2 ONLY: {'table_object': 8})
* cause per offending frame: {'table_object': 9}; kinds {'low_frame': 9}
* near misses, low frames with smallest depth in [0.06, 0.1) m (scenes that pass or fail): {'n_frames': 13, 'n_scenes': 11, 'cause_counts': {'table_object': 11, 'table': 2}}
* E2 failures in scenes with at least one distractor: 8 of 8 (scenes with a distractor: 55 of 127); failures without any distractor: []

## Failure rate by scene property (all scenes with a T2 scan)

* by distractors: 0: 0 of 72 (0 %); 1: 1 of 19 (5 %); 2: 2 of 17 (12 %); 3: 5 of 19 (26 %)
* by recipe: v1: 6 of 64 (9 %); v2: 2 of 63 (3 %)
* by layout: crowded: 5 of 94 (5 %); sparse: 3 of 33 (9 %)
* by stratum: duplicates: 2 of 30 (7 %); lookalike: 1 of 32 (3 %); mixed: 2 of 32 (6 %); sparse: 3 of 33 (9 %)

## Failing scenes

| scene | class | frame | min depth (m) | cause | object | object top (m) | camera height (m) | camera radius (m) | radial gap (m) | az offset (deg) |
|---|---|---|---|---|---|---|---|---|---|---|
| s994203 | e2_only | 30 (low) | 0.0386 | table_object | glass | 0.102 | 0.112 | 0.315 | 0.037 | 5 |
| s994240 | e2_only | 30 (low) | 0.0518 | table_object | mug | 0.086 | 0.107 | 0.338 | 0.046 | 7 |
| s994261 | e2_only | 29 (low) | 0.0207 | table_object | glass | 0.123 | 0.118 | 0.309 | 0.020 | -3 |
| s994275 | e2_only | 27 (low) | 0.0426 | table_object | glass | 0.111 | 0.123 | 0.299 | 0.039 | -6 |
| s994321 | e2_only | 27 (low) | 0.0571 | table_object | shaker | 0.082 | 0.107 | 0.307 | 0.043 | -9 |
| s994336 | e2_only | 24 (low) | 0.0573 | table_object | mug | 0.082 | 0.097 | 0.341 | 0.052 | 8 |
| s994336 | e2_only | 31 (low) | 0.0549 | table_object | mug | 0.082 | 0.113 | 0.335 | 0.037 | -8 |
| s995246 | e2_only | 25 (low) | 0.0425 | table_object | glass | 0.122 | 0.122 | 0.302 | 0.033 | -6 |
| s995291 | e2_only | 26 (low) | 0.0579 | table_object | glass | 0.095 | 0.106 | 0.297 | 0.056 | -8 |
