# v5 held-out run_meal evaluation (150 scenes, iphone_v2 noise, v5 foods)

150 scenes, scratch `synthv5/heldout/scans` (seed 5, indices 6000-6149), 509 scored GT items. 0 mesh / generator / template overlap with the 820 training scenes (`disjointness_heldout.txt`).
Snapshot: `SNAPSHOT.txt` (HEAD foodscan + working-tree `volume.py`). Jobs: default/noise_adapt/shrink/rml x GT/SAM = 33174560-33174567 (partial GT runs on 122 scenes 33158621-24 were completed by these; results skipped if present), sensor stats 33184972 (first attempt 33174601 failed: the pushed `lidar_tune_v2.py` had no `--scans`).
Commands (cluster, `resume_synthv5/code/pipeline`, `PYTHONPATH=.`): `bash synthv5_heldout_submit.sh run`, `bash synthv5_apply.sh`, then
`python -m eval.heldout_v5_report OUT.md --runs $SCR/synthv5/heldout_runs --base default_gt --strict --json OUT.json default_gt=default_gt/gt adapt_gt=adapt_gt/gt shrink_gt=shrink_gt/gt rml_gt=rml_default_gt/gt learned_gt=learned_gt:volume_learned_ml`
(same for `_sam`, `--base default_sam`; second run with `--base rml_gt` / `rml_sam` for the learned-vs-its-own-snapshot pairing). Raw outputs: `heldout/rep_*.md`, `heldout/rep_*.json`.

Definitions. Per item = kept run_meal item that owns >= 1 scored GT item, APE vs the sum of owned GT volumes (existing metric, `rm_match` target). Strict = `eval.honest_metric`: each kept item scored against ONE GT item (largest-GT proxy; no overlap data kept), all other scored GT items (blob-covered, dropped) = 100 % error, % GT missed reported; group-sum = per kept item vs sum of owned GT. Dish total = |sum kept volumes / sum scored GT - 1| per scene. CIs: scene-clustered bootstrap, 10000 draws, seed 0, 95 % percentile; paired differences on shared rows (negative = better than the base).
`rml_*` = defaults on the snapshot the frozen learned correction was trained on (`resume_rmlearn/code`, foodscan sha 199c925f); `learned_*` = `synth_learn.apply` on those results (`volume_learned_ml`). The correction is REFUSED on this snapshot's own results (`heldout/learned_applicability.txt`: foodscan f044947a != 199c925f, exit 2), hence the extra rml runs; learned vs default compares different pipeline versions, so use the learned-vs-rml pairing.

## GT masks
| config | scenes ok | kept items | matched items (items w/ owner) | scored GT items matched | median item APE % [95% CI] | mean APE % | signed bias % | unmatched = 100 %: median % | dish total median APE % [95% CI] | sec/scene |
|---|---|---|---|---|---|---|---|---|---|---|
| default_gt | 150 (0 errors) | 476 | 476 | 508 / 509 | 29.5 [25.1, 34.7] | 132.9 | -1.8 | 29.7 | 10.3 [8.4, 13.7] | 84 |
| adapt_gt | 150 (0 errors) | 474 | 474 | 508 / 509 | 32.6 [27.6, 39.6] | 138.3 | -1.0 | 32.7 | 13.2 [10.9, 15.5] | 60 |
| shrink_gt | 150 (0 errors) | 476 | 476 | 508 / 509 | 26.9 [23.3, 31.1] | 122.5 | -0.4 | 27.0 | 12.3 [9.3, 14.9] | 52 |
| rml_gt | 150 (0 errors) | 474 | 474 | 508 / 509 | 30.3 [24.0, 34.5] | 131.6 | -0.6 | 30.6 | 10.6 [8.5, 14.2] | 42 |
| learned_gt | 150 (0 errors) | 474 | 474 | 508 / 509 | 21.1 [18.3, 25.1] | 60.0 | +9.9 | 21.2 | 10.1 [7.7, 14.0] | 42 |

Paired differences vs `default_gt` (negative = better), on rows both configs have; scene-clustered bootstrap:

| config | paired items | median item APE change, points [95% CI] | mean APE change | paired scenes | dish total median APE change, points [95% CI] |
|---|---|---|---|---|---|
| adapt_gt | 470 | +2.6 [-0.0, +6.8] | +4.9 | 150 | +2.9 [+0.5, +5.3] |
| shrink_gt | 476 | -2.6 [-5.7, +0.1] | -10.4 | 150 | +2.1 [-0.5, +4.1] |
| rml_gt | 472 | +0.6 [-2.4, +2.7] | -1.7 | 150 | +0.4 [-1.2, +2.6] |
| learned_gt | 472 | -8.8 [-12.9, -3.7] | -73.6 | 150 | -0.1 [-3.2, +3.8] |

## Strict metric (eval.honest_metric; pick = largest-GT proxy, a kept item that covers several GT items is scored against its largest only, the others count as missed = 100 %)

| config | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| default_gt | 509 | 29.8 [25.3, 34.7] | 36.0 [30.2, 43.1] | 32.0 [27.0, 38.1] | 29.5 [25.1, 34.7] | 29.7 [25.2, 34.9] | 6.5 (6.3 blob) |
| adapt_gt | 509 | 32.3 [27.0, 39.5] | 42.5 [34.2, 47.5] | 36.0 [30.9, 43.5] | 32.6 [27.6, 39.6] | 32.7 [27.6, 40.0] | 6.9 (6.7 blob) |
| shrink_gt | 509 | 27.1 [23.3, 31.6] | 32.8 [27.9, 38.9] | 28.6 [25.4, 33.7] | 26.9 [23.3, 31.1] | 27.0 [23.4, 31.3] | 6.5 (6.3 blob) |
| rml_gt | 509 | 30.3 [24.2, 34.6] | 36.7 [31.6, 42.8] | 32.3 [27.7, 37.3] | 30.3 [24.0, 34.5] | 30.6 [24.2, 34.6] | 6.9 (6.7 blob) |
| learned_gt | 509 | 21.1 [18.1, 25.4] | 27.0 [23.8, 30.4] | 24.4 [20.4, 27.6] | 21.1 [18.3, 25.1] | 21.2 [18.5, 25.4] | 6.9 (6.7 blob) |

Strict paired difference vs `default_gt` (per scored GT item, strict APE with missed = 100 %; change in median, points, scene-clustered bootstrap):

| config | paired GT items | change [95% CI] |
|---|---|---|
| adapt_gt | 509 | +6.4 [+1.0, +9.9] |
| shrink_gt | 509 | -3.2 [-7.9, +0.4] |
| rml_gt | 509 | +0.7 [-3.8, +3.5] |
| learned_gt | 509 | -9.0 [-15.5, -4.0] |

Learned correction vs its own snapshot (`rml_gt`):

| config | scenes ok | kept items | matched items (items w/ owner) | scored GT items matched | median item APE % [95% CI] | mean APE % | signed bias % | unmatched = 100 %: median % | dish total median APE % [95% CI] | sec/scene |
|---|---|---|---|---|---|---|---|---|---|---|
| rml_gt | 150 (0 errors) | 474 | 474 | 508 / 509 | 30.3 [24.0, 34.5] | 131.6 | -0.6 | 30.6 | 10.6 [8.5, 14.2] | 42 |
| learned_gt | 150 (0 errors) | 474 | 474 | 508 / 509 | 21.1 [18.3, 25.1] | 60.0 | +9.9 | 21.2 | 10.1 [7.7, 14.0] | 42 |

Paired differences vs `rml_gt` (negative = better), on rows both configs have; scene-clustered bootstrap:

| config | paired items | median item APE change, points [95% CI] | mean APE change | paired scenes | dish total median APE change, points [95% CI] |
|---|---|---|---|---|---|
| learned_gt | 474 | -9.2 [-12.6, -3.7] | -71.6 | 150 | -0.5 [-3.8, +3.2] |

## SAM 3 masks (oracle names as prompts)
| config | scenes ok | kept items | matched items (items w/ owner) | scored GT items matched | median item APE % [95% CI] | mean APE % | signed bias % | unmatched = 100 %: median % | dish total median APE % [95% CI] | sec/scene |
|---|---|---|---|---|---|---|---|---|---|---|
| default_sam | 150 (0 errors) | 340 | 340 | 507 / 509 | 25.3 [18.9, 30.8] | 76.4 | -0.4 | 25.4 | 11.4 [9.2, 15.7] | 44 |
| adapt_sam | 150 (0 errors) | 332 | 332 | 506 / 509 | 27.8 [23.4, 33.4] | 75.8 | +1.6 | 28.0 | 16.3 [12.4, 21.2] | 48 |
| shrink_sam | 150 (0 errors) | 339 | 339 | 506 / 509 | 23.6 [18.4, 28.7] | 74.3 | +1.5 | 23.9 | 11.7 [9.5, 14.2] | 43 |
| rml_sam | 150 (0 errors) | 472 | 472 | 508 / 509 | 28.9 [23.9, 33.7] | 135.3 | -1.6 | 29.0 | 11.0 [8.8, 14.2] | 47 |
| learned_sam | 150 (0 errors) | 472 | 472 | 508 / 509 | 21.9 [19.1, 24.9] | 59.6 | +7.3 | 21.9 | 13.9 [11.8, 17.6] | 47 |

Paired differences vs `default_sam` (negative = better), on rows both configs have; scene-clustered bootstrap:

| config | paired items | median item APE change, points [95% CI] | mean APE change | paired scenes | dish total median APE change, points [95% CI] |
|---|---|---|---|---|---|
| adapt_sam | 274 | +2.4 [-0.8, +5.9] | +2.0 | 150 | +4.8 [+1.4, +8.3] |
| shrink_sam | 298 | -2.6 [-5.7, +1.8] | +2.4 | 150 | +0.3 [-3.1, +1.7] |
| rml_sam | 105 | -2.6 [-7.2, +3.1] | +17.3 | 150 | -0.4 [-4.1, +2.0] |
| learned_sam | 105 | -0.7 [-9.8, +5.0] | -38.8 | 150 | +2.4 [-1.8, +6.0] |

## Strict metric (eval.honest_metric; pick = largest-GT proxy, a kept item that covers several GT items is scored against its largest only, the others count as missed = 100 %)

| config | scored GT items | old: proportional share, median APE | strict, missed = 100 % | strict, predicted items only | group-sum (per kept item) | group-sum, unmatched = 100 % | % GT items missed |
|---|---|---|---|---|---|---|---|
| default_sam | 509 | 25.4 [18.2, 31.0] | 80.0 [59.8, 98.2] | 31.1 [23.9, 37.3] | 25.3 [18.9, 30.8] | 25.4 [19.0, 31.0] | 33.2 (32.8 blob) |
| adapt_sam | 509 | 28.2 [24.2, 34.9] | 81.6 [66.5, 100.0] | 33.5 [27.6, 42.2] | 27.8 [23.4, 33.4] | 28.0 [23.8, 33.9] | 34.8 (34.2 blob) |
| shrink_sam | 509 | 24.0 [18.3, 29.3] | 77.6 [58.1, 99.3] | 29.8 [24.6, 36.5] | 23.6 [18.4, 28.7] | 23.9 [18.4, 29.2] | 33.4 (32.8 blob) |
| rml_sam | 509 | 29.5 [23.8, 33.4] | 36.8 [30.7, 42.1] | 32.3 [26.2, 37.6] | 28.9 [23.9, 33.7] | 29.0 [23.9, 33.8] | 7.3 (7.1 blob) |
| learned_sam | 509 | 22.3 [19.3, 26.3] | 27.6 [22.3, 30.6] | 22.6 [20.4, 28.0] | 21.9 [19.1, 24.9] | 21.9 [19.1, 25.0] | 7.3 (7.1 blob) |

Strict paired difference vs `default_sam` (per scored GT item, strict APE with missed = 100 %; change in median, points, scene-clustered bootstrap):

| config | paired GT items | change [95% CI] |
|---|---|---|
| adapt_sam | 509 | +1.6 [-3.7, +14.7] |
| shrink_sam | 509 | -2.5 [-11.3, +5.8] |
| rml_sam | 509 | -43.3 [-60.6, -25.4] |
| learned_sam | 509 | -52.4 [-69.7, -34.5] |

Learned correction vs its own snapshot (`rml_sam`):

| config | scenes ok | kept items | matched items (items w/ owner) | scored GT items matched | median item APE % [95% CI] | mean APE % | signed bias % | unmatched = 100 %: median % | dish total median APE % [95% CI] | sec/scene |
|---|---|---|---|---|---|---|---|---|---|---|
| rml_sam | 150 (0 errors) | 472 | 472 | 508 / 509 | 28.9 [23.9, 33.7] | 135.3 | -1.6 | 29.0 | 11.0 [8.8, 14.2] | 47 |
| learned_sam | 150 (0 errors) | 472 | 472 | 508 / 509 | 21.9 [19.1, 24.9] | 59.6 | +7.3 | 21.9 | 13.9 [11.8, 17.6] | 47 |

Paired differences vs `rml_sam` (negative = better), on rows both configs have; scene-clustered bootstrap:

| config | paired items | median item APE change, points [95% CI] | mean APE change | paired scenes | dish total median APE change, points [95% CI] |
|---|---|---|---|---|---|
| learned_sam | 472 | -7.0 [-11.5, -2.7] | -75.7 | 150 | +2.8 [-0.3, +6.7] |

## Findings and caveats
- GT masks, this snapshot: per-item median 29.5 % [25.1, 34.7] (strict with missed = 100 %: 36.0 %), dish total 10.3 %. For comparison BEST_RESULTS gives v3 24.3 %, v4 39.7 % (GT masks) and fresh held-out 25.2 % (SAM 3); v5 sits in the same range.
- noise_adapt is worse than default on v5 (GT +2.6 [-0.0, +6.8] per item, dish total +2.9 [+0.5, +5.3]; strict +6.4 [+1.0, +9.9]); with SAM +2.4 [-0.8, +5.9], dish +4.8 [+1.4, +8.3]. Not a candidate default.
- shrink is better on the median in both mask kinds (GT -2.6 [-5.7, +0.1], strict -3.2 [-7.9, +0.4]; SAM -2.6 [-5.7, +1.8]), no CI excludes zero, dish total slightly worse with GT (+2.1 [-0.5, +4.1]). Direction agrees with the MF3D stress result; not significant.
- Learned correction: with GT masks per item 30.3 -> 21.1 % on the matching snapshot (-9.2 [-12.6, -3.7]; strict 36.7 -> 27.0), dish total unchanged. With SAM the same size of gain on the rml runs (-7.0 [-11.5, -2.7]) BUT see next point.
- SAM 3 comparability problem: `rml_default_sam` has 472 kept items, 7 % of GT missed and item names identical to GT-mask runs (rml_gt 474 items), while the HEAD SAM run has 340 items and misses 33 % of GT items (blob merges). The old snapshot's SAM path therefore appears to have used ground-truth masks (the `--sam-masks` loads-GT bug of BEST_RESULTS section 10, not confirmed on this path). The `rml_sam` / `learned_sam` rows are effectively GT-mask rows and must not be read as SAM 3 results. Genuine SAM 3 on v5: HEAD `default_sam`, strict median 80.0 % [59.8, 98.2] because a third of GT items are covered by merged blobs, 31.1 % on the items that got a prediction, group-sum 25.3 %. The learned correction has no valid SAM test here.
- Matched counts: GT 508/509 scored GT items have an owner under every config; SAM 506-507/509 (but see blobs).
- Mean APE is dominated by a few huge errors (default_gt mean 132.9 %, median 29.5 %), the learned correction cuts the mean to 60 %.

## Sensor statistics of the 150 scenes vs the real spread (independent validation of iphone_v2)
`sensor_table_v2_150.md` (`eval.lidar_tune_v2 --scans`, `sens150_scans_stats.json`): 18 of 29 rows inside the real min-max. Held-out confirms confidence 0 (0.008 vs real 0.009), autocorrelations, incidence and confidence sigmas, bridged fraction.
It does NOT confirm two of the three tuned gaps: per-frame tilt 1.72 deg (real 1.03, max 1.45) and sigma against a global plane 8.31 mm (real 5.14, max 6.48): the 0.3-0.9 deg rotation step range overshoots on 150 scenes (the 5-scene median 0.84 was noise); and edge bleed is now 0.05 px (real 0.25-0.40), the profile at -1 px 0.04 (real 0.25): the 1.2 px ramp is too sharp on this larger set (n=5 near-edge 0.27). Not re-tuned (generation was done with this profile; re-tuning on the same data would be fitting to the check). Consequence: these v5 scenes carry about 1.7x too much pose rotation error and too little edge bleed relative to real iPad scans; a retune would aim for rotation step about 0.2-0.5 and edge sigma about 1.4.
