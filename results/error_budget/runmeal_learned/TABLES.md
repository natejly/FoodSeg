# run_meal-learned correction: generated tables


## Data counts, run_meal condition `sam`

| cond | group | scenes | errored_scenes | kept_items | scored_items | orphan_items | merged_items(n_gt>=2) | gt_items_scored | unmatched_dropped | unmatched_no_lift | unmatched_other | scenes_ge2_items | versions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | train | 820 | 0 | 2622 | 2598 | 24 | 101 | 2729 | 5 | 24 | 0 | 658 | 199c925f1654 |
| sam | fresh_test | 60 | 0 | 167 | 164 | 3 | 13 | 178 | 0 | 1 | 0 | 46 | 199c925f1654 |
| sam | fresh_novel | 29 | 0 | 83 | 81 | 2 | 7 | 88 | 0 | 0 | 0 | 23 | 199c925f1654 |
| sam | v4test | 50 | 0 | 164 | 160 | 4 | 13 | 182 | 2 | 7 | 0 | 37 | 199c925f1654 |
| sam | v4novel | 30 | 0 | 98 | 96 | 2 | 5 | 101 | 0 | 0 | 0 | 24 | 199c925f1654 |

## Data counts, run_meal condition `gt`

| cond | group | scenes | errored_scenes | kept_items | scored_items | orphan_items | merged_items(n_gt>=2) | gt_items_scored | unmatched_dropped | unmatched_no_lift | unmatched_other | scenes_ge2_items | versions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gt | train | 820 | 0 | 2632 | 2614 | 18 | 81 | 2729 | 23 | 11 | 0 | 659 | 199c925f1654 |
| gt | fresh_test | 60 | 0 | 168 | 165 | 3 | 10 | 178 | 2 | 1 | 0 | 46 | 199c925f1654 |
| gt | fresh_novel | 29 | 0 | 83 | 83 | 0 | 5 | 88 | 0 | 0 | 0 | 23 | 199c925f1654 |
| gt | v4test | 50 | 0 | 164 | 162 | 2 | 12 | 182 | 5 | 3 | 0 | 37 | 199c925f1654 |
| gt | v4novel | 30 | 0 | 98 | 96 | 2 | 5 | 101 | 0 | 0 | 0 | 24 | 199c925f1654 |

## Selection, ablations, calibration (training pool only)

### Training pool, condition `sam` (out-of-fold, strict scene + asset folds)

Rows (kept items of scans with >= 2 kept items): 2460, with a GT target: 2436, scenes 658, features 119 (108 without name information). Share of the pool that is training data in a fold: 0.64, 0.58, 0.57, 0.55, 0.58. Selected spec: `{'loss': 'squared_error', 'lr': 0.05, 'n_iter': 200, 'depth': 4, 'leaf': 20, 'l2': 1.0, 'use_name': True}`.

Top 8 of the selection grid (median APE on the out-of-fold items):

| loss | depth | trees | min leaf | median APE % | mean APE % |
|---|---|---|---|---|---|
| absolute_error | 4 | 300 | 10 | 20.8 | 31.6 |
| squared_error | 4 | 300 | 20 | 20.8 | 30.5 |
| squared_error | 4 | 200 | 20 | 20.9 | 30.5 |
| squared_error | 4 | 200 | 40 | 21.0 | 31.3 |
| absolute_error | 4 | 300 | 20 | 21.1 | 31.3 |
| absolute_error | 3 | 300 | 40 | 21.2 | 32.8 |
| absolute_error | 3 | 300 | 10 | 21.2 | 32.2 |
| squared_error | 4 | 300 | 40 | 21.2 | 31.1 |

Out-of-fold per-item error, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 2436 | 29.8 | [28.2, 31.8] | -6.2 | 102.6 | 120.2 | 10 | 20 | 37 |  |  |
| constant bias shift | 2436 | 32.1 | [29.5, 33.9] | -1.5 | 107.2 | 131.2 | 11 | 20 | 37 | +2.4 [+1.0, +2.9] | +4.7 [+4.0, +5.5] |
| run_meal + learned | 2436 | 20.9 | [19.8, 21.9] | -3.1 | 30.5 | 62.4 | 13 | 26 | 48 | -8.9 [-10.8, -7.4] | -72.0 [-85.0, -60.5] |
| learned, no name info | 2436 | 28.8 | [27.5, 30.2] | -7.1 | 57.2 | 83.5 | 10 | 19 | 37 | -0.9 [-2.9, +0.7] | -45.4 [-54.1, -37.2] |

Out-of-fold per-item error, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 2463 | 30.3 | [28.8, 32.3] | -6.6 | 102.5 | 114.8 | 10 | 20 | 37 |  |  |
| constant bias shift | 2463 | 32.6 | [30.0, 34.4] | -2.1 | 107.2 | 127.0 | 11 | 20 | 36 | +2.3 [+1.1, +2.9] | +4.6 [+3.9, +5.4] |
| run_meal + learned | 2463 | 21.1 | [20.1, 22.3] | -3.5 | 31.3 | 66.8 | 13 | 26 | 48 | -9.2 [-11.0, -7.6] | -71.3 [-84.0, -59.9] |
| learned, no name info | 2463 | 29.3 | [27.7, 30.4] | -7.8 | 57.6 | 91.3 | 10 | 19 | 37 | -1.0 [-3.1, +0.7] | -44.9 [-53.5, -36.7] |

Out-of-fold subsets (median APE):

| subset | n | run_meal median APE % | learned median APE % |
|---|---|---|---|
| bowl | 841 | 35.0 | 22.9 |
| isolated | 518 | 33.9 | 19.3 |
| kind=leaf | 145 | 854.1 | 24.2 |
| kind=liquid | 456 | 24.8 | 19.7 |
| kind=pieces | 100 | 28.5 | 19.5 |
| kind=pile | 1053 | 22.1 | 18.7 |
| kind=puree | 271 | 45.5 | 24.5 |
| kind=single | 25 | 32.2 | 32.1 |
| kind=solid | 261 | 31.1 | 29.3 |
| kind=topping | 125 | 61.3 | 21.7 |
| merged (>=2 GT items) | 95 | 32.0 | 21.1 |
| plate | 1595 | 28.2 | 20.0 |
| single GT item | 2341 | 29.7 | 20.9 |
| size large | 500 | 24.5 | 17.5 |
| size mid | 1124 | 25.6 | 19.9 |
| size small | 812 | 47.4 | 24.5 |
| stacked | 1918 | 29.2 | 21.3 |

Out-of-fold Dish total (scene-grouped folds):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 658 | 17.6 | [16.1, 19.2] | -5.6 | 24.4 | 46.6 | 14 | 29 | 55 |  |  |
| constant bias shift | 658 | 17.6 | [16.4, 19.2] | 0.1 | 25.3 | 51.6 | 15 | 31 | 56 | -0.1 [-1.1, +1.1] | +0.9 [+0.4, +1.5] |
| sum of corrected items | 658 | 13.3 | [12.1, 14.6] | -6.9 | 17.4 | 35.4 | 19 | 38 | 68 | -4.3 [-6.1, -2.6] | -7.0 [-9.6, -4.8] |
| scene model | 658 | 11.4 | [10.4, 13.1] | 0.2 | 20.0 | 43.3 | 24 | 45 | 69 | -6.2 [-7.5, -4.6] | -4.4 [-5.2, -3.5] |
| scene model, no name | 658 | 12.9 | [11.6, 14.3] | -0.3 | 21.2 | 45.8 | 19 | 41 | 67 | -4.7 [-6.0, -3.4] | -3.1 [-4.0, -2.3] |

Out-of-fold Food class on the dish (scene-grouped folds):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 2005 | 29.7 | [28.2, 32.4] | -7.0 | 117.8 | 177.2 | 10 | 19 | 37 |  |  |
| constant bias shift | 2005 | 31.4 | [28.7, 33.6] | -0.0 | 125.9 | 196.4 | 12 | 22 | 37 | +1.7 [+0.1, +2.5] | +8.1 [+6.9, +9.3] |
| sum of corrected items | 2005 | 20.4 | [19.3, 21.6] | -2.9 | 30.8 | 64.8 | 13 | 26 | 49 | -9.3 [-11.7, -7.8] | -87.0 [-102.3, -72.8] |
| class model | 2005 | 22.3 | [20.7, 24.0] | 0.2 | 37.8 | 79.1 | 15 | 28 | 47 | -7.5 [-9.3, -6.2] | -80.0 [-95.0, -66.3] |
| class model, no name | 2005 | 24.6 | [22.7, 26.6] | 0.2 | 118.9 | 136.3 | 15 | 28 | 44 | -5.2 [-6.8, -3.9] | +1.1 [-1.4, +3.5] |

Interval coverage (nominal 80 %), out-of-fold:

```
{
 "coverage_oof": {
  "raw_q10_q90": {
   "n": 2436,
   "cover": 0.6896551724137931,
   "below_lo": 0.15147783251231528,
   "above_hi": 0.15886699507389163,
   "median_width_log": 0.725202741487077
  },
  "calibrated_oof(in-sample Q)": {
   "n": 2436,
   "cover": 0.7951559934318555,
   "below_lo": 0.09852216748768473,
   "above_hi": 0.10632183908045977,
   "median_width_log": 0.902613863600042
  },
  "calibrate_on_half_the_scenes_test_on_the_other(20 splits)": {
   "mean": 0.8009815675020171,
   "min": 0.7797173732335827,
   "max": 0.8333333333333334
  },
  "subsets_calibrated": {
   "kind=leaf": {
    "n": 145,
    "cover": 0.7310344827586207,
    "below_lo": 0.2620689655172414,
    "above_hi": 0.006896551724137931,
    "median_width_log": 1.3510312687840669
   },
   "kind=liquid": {
    "n": 456,
    "cover": 0.8552631578947368,
    "below_lo": 0.11403508771929824,
    "above_hi": 0.03070175438596491,
    "median_width_log": 0.9436794726194632
   },
   "kind=pieces": {
    "n": 100,
    "cover": 0.84,
    "below_lo": 0.03,
    "above_hi": 0.13,
    "median_width_log": 0.9667490301591766
   },
   "kind=pile": {
    "n": 1053,
    "cover": 0.8100664767331434,
    "below_lo": 0.06267806267806268,
    "above_hi": 0.12725546058879392,
    "median_width_log": 0.8063939215052038
   },
   "kind=puree": {
    "n": 271,
    "cover": 0.7380073800738007,
    "below_lo": 0.11439114391143912,
    "above_hi": 0.14760147601476015,
    "median_width_log": 1.058695733946321
   },
   "kind=single": {
    "n": 25,
    "cover": 0.52,
    "below_lo": 0.0,
    "above_hi": 0.48,
    "median_width_log": 0.7272109743368614
   },
   "kind=solid": {
    "n": 261,
    "cover": 0.7394636015325671,
    "below_lo": 0.11494252873563218,
    "above_hi": 0.14559386973180077,
    "median_width_log": 0.9036871438373739
   },
   "kind=topping": {
    "n": 125,
    "cover": 0.784,
    "below_lo": 0.16,
    "above_hi": 0.056,
    "median_width_log": 0.9148371780057332
   },
   "isolated": {
    "n": 518,
    "cover": 0.7606177606177607,
    "below_lo": 0.17953667953667954,
    "above_hi": 0.059845559845559844,
    "median_width_log": 0.8767030863532852
   },
   "stacked": {
    "n": 1918,
    "cover": 0.8044838373305526,
    "below_lo": 0.07664233576642336,
    "above_hi": 0.11887382690302398,
    "median_width_log": 0.9094489161684617
   },
   "bowl": {
    "n": 841,
    "cover": 0.7847800237812128,
    "below_lo": 0.12247324613555291,
    "above_hi": 0.09274673008323424,
    "median_width_log": 1.0432957480455183
   },
   "plate": {
    "n": 1595,
    "cover": 0.8006269592476489,
    "below_lo": 0.08589341692789969,
    "above_hi": 0.11347962382445141,
    "median_width_log": 0.8396955836553227
   }
  }
 },
 "coverage_oof_scene": {
  "n": 658,
  "cover": 0.8024316109422492,
  "below_lo": 0.10030395136778116,
  "above_hi": 0.0972644376899696,
  "median_width_log": 0.6313016381421822
 },
 "coverage_oof_class": {
  "n": 2005,
  "cover": 0.7970074812967581,
  "below_lo": 0.09775561097256857,
  "above_hi": 0.10523690773067332,
  "median_width_log": 1.0621354410582524
 }
}
```

Selective prediction (out-of-fold; items with the smallest uncertainty kept):

| rule | coverage | n | learned median APE % on kept | mean APE % | p90 APE % | run_meal median APE % on the same kept items |
|---|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 2436 | 20.9 | 30.5 | 62.4 | 29.8 |
| calibrated interval width | 0.9 | 2192 | 19.7 | 28.2 | 57.6 | 27.0 |
| calibrated interval width | 0.8 | 1949 | 18.3 | 25.4 | 50.5 | 23.8 |
| calibrated interval width | 0.7 | 1705 | 17.3 | 24.2 | 48.0 | 21.8 |
| calibrated interval width | 0.5 | 1218 | 15.8 | 20.7 | 41.3 | 19.0 |
| oracle (true error) | 1.0 | 2436 | 20.9 | 30.5 | 62.4 | 29.8 |
| oracle (true error) | 0.9 | 2192 | 18.6 | 22.5 | 45.3 | 26.8 |
| oracle (true error) | 0.8 | 1949 | 16.3 | 18.2 | 35.4 | 24.2 |
| oracle (true error) | 0.7 | 1705 | 13.9 | 15.1 | 28.5 | 21.9 |
| oracle (true error) | 0.5 | 1218 | 9.7 | 10.1 | 18.6 | 18.2 |
| random | 1.0 | 2436 | 20.9 | 30.5 | 62.4 | 29.8 |
| random | 0.9 | 2192 | 20.9 | 30.5 | 62.4 | 29.7 |
| random | 0.8 | 1949 | 21.1 | 30.8 | 64.3 | 29.7 |
| random | 0.7 | 1705 | 21.2 | 30.9 | 63.2 | 30.4 |
| random | 0.5 | 1218 | 21.5 | 31.7 | 64.9 | 31.2 |
| flag smallest volumes | 1.0 | 2436 | 20.9 | 30.5 | 62.4 | 29.8 |
| flag smallest volumes | 0.9 | 2192 | 19.8 | 28.8 | 57.9 | 27.5 |
| flag smallest volumes | 0.8 | 1949 | 18.9 | 27.3 | 54.8 | 25.3 |
| flag smallest volumes | 0.7 | 1705 | 19.0 | 27.1 | 53.9 | 25.0 |
| flag smallest volumes | 0.5 | 1218 | 17.9 | 25.8 | 49.7 | 23.1 |

Learning curve (out-of-fold median APE vs share of the training scenes; mean and sd over 3 subsamples):

| share of training scenes | approx. training rows | median APE % | sd pp |
|---|---|---|---|
| 0.1 | 142 | 31.3 | 0.3 |
| 0.2 | 284 | 26.6 | 0.7 |
| 0.35 | 497 | 23.4 | 0.3 |
| 0.5 | 711 | 22.5 | 0.5 |
| 0.75 | 1066 | 21.6 | 0.9 |
| 1.0 | 1422 | 20.9 | 0.0 |

### Training pool, condition `gt` (out-of-fold, strict scene + asset folds)

Rows (kept items of scans with >= 2 kept items): 2471, with a GT target: 2453, scenes 659, features 139 (128 without name information). Share of the pool that is training data in a fold: 0.64, 0.59, 0.56, 0.57, 0.55. Selected spec: `{'loss': 'absolute_error', 'lr': 0.05, 'n_iter': 200, 'depth': 4, 'leaf': 20, 'l2': 1.0, 'use_name': True}`.

Top 8 of the selection grid (median APE on the out-of-fold items):

| loss | depth | trees | min leaf | median APE % | mean APE % |
|---|---|---|---|---|---|
| absolute_error | 4 | 200 | 20 | 19.7 | 30.2 |
| squared_error | 4 | 200 | 40 | 19.7 | 29.2 |
| absolute_error | 4 | 300 | 20 | 19.7 | 29.7 |
| absolute_error | 3 | 300 | 10 | 19.7 | 30.7 |
| squared_error | 4 | 300 | 40 | 19.8 | 29.1 |
| squared_error | 3 | 300 | 40 | 19.8 | 29.1 |
| squared_error | 4 | 200 | 10 | 19.9 | 29.0 |
| squared_error | 3 | 300 | 10 | 19.9 | 28.7 |

Out-of-fold per-item error, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 2453 | 29.2 | [27.6, 31.3] | -7.5 | 99.7 | 109.9 | 11 | 21 | 38 |  |  |
| constant bias shift | 2453 | 30.4 | [28.1, 32.3] | -2.9 | 105.3 | 123.8 | 10 | 21 | 37 | +1.2 [-0.0, +2.1] | +5.6 [+4.7, +6.5] |
| run_meal + learned | 2453 | 19.7 | [18.5, 20.7] | -0.6 | 30.2 | 64.1 | 14 | 27 | 51 | -9.6 [-11.1, -8.1] | -69.4 [-80.7, -58.6] |
| learned, no name info | 2453 | 22.7 | [21.4, 24.1] | -0.9 | 79.4 | 82.9 | 13 | 25 | 46 | -6.6 [-8.0, -5.0] | -20.3 [-24.7, -15.9] |

Out-of-fold per-item error, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 2485 | 29.8 | [28.2, 31.6] | -8.0 | 99.7 | 108.2 | 10 | 20 | 38 |  |  |
| constant bias shift | 2485 | 31.0 | [28.7, 33.0] | -3.5 | 105.2 | 121.4 | 10 | 20 | 37 | +1.2 [+0.1, +2.1] | +5.5 [+4.7, +6.4] |
| run_meal + learned | 2485 | 20.0 | [18.9, 21.3] | -1.2 | 31.1 | 67.4 | 14 | 26 | 50 | -9.8 [-11.3, -8.3] | -68.5 [-79.7, -58.0] |
| learned, no name info | 2485 | 23.2 | [21.8, 24.5] | -1.2 | 79.6 | 97.1 | 13 | 25 | 45 | -6.5 [-8.2, -5.1] | -20.0 [-24.4, -15.7] |

Out-of-fold subsets (median APE):

| subset | n | run_meal median APE % | learned median APE % |
|---|---|---|---|
| bowl | 852 | 34.1 | 23.5 |
| isolated | 519 | 32.3 | 17.9 |
| kind=leaf | 146 | 859.3 | 23.2 |
| kind=liquid | 457 | 23.3 | 16.0 |
| kind=pieces | 99 | 29.5 | 25.5 |
| kind=pile | 1062 | 21.8 | 17.4 |
| kind=puree | 273 | 45.6 | 28.8 |
| kind=single | 25 | 34.1 | 41.5 |
| kind=solid | 263 | 28.0 | 26.6 |
| kind=topping | 128 | 53.9 | 26.3 |
| merged (>=2 GT items) | 76 | 27.0 | 24.7 |
| plate | 1601 | 28.0 | 18.1 |
| single GT item | 2377 | 29.4 | 19.5 |
| size large | 501 | 23.5 | 16.5 |
| size mid | 1131 | 24.7 | 19.5 |
| size small | 821 | 46.8 | 24.3 |
| stacked | 1934 | 28.7 | 19.9 |

Out-of-fold Dish total (scene-grouped folds):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 659 | 18.2 | [16.4, 19.4] | -6.7 | 24.1 | 44.8 | 14 | 28 | 56 |  |  |
| constant bias shift | 659 | 17.2 | [15.8, 19.1] | 0.1 | 25.1 | 51.1 | 16 | 31 | 56 | -0.9 [-1.9, +0.7] | +0.9 [+0.3, +1.5] |
| sum of corrected items | 659 | 10.9 | [9.9, 12.2] | -2.6 | 16.0 | 34.9 | 23 | 47 | 73 | -7.2 [-8.5, -5.2] | -8.2 [-10.6, -6.2] |
| scene model | 659 | 11.3 | [10.4, 12.1] | 0.4 | 19.5 | 41.6 | 23 | 44 | 68 | -6.8 [-8.0, -5.1] | -4.6 [-5.6, -3.7] |
| scene model, no name | 659 | 12.7 | [11.6, 13.7] | 0.5 | 20.7 | 44.5 | 21 | 40 | 68 | -5.4 [-6.6, -3.6] | -3.5 [-4.4, -2.6] |

Out-of-fold Food class on the dish (scene-grouped folds):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 2009 | 29.1 | [27.2, 31.0] | -8.2 | 113.8 | 170.0 | 11 | 21 | 39 |  |  |
| constant bias shift | 2009 | 28.6 | [26.8, 31.2] | -0.0 | 122.9 | 194.1 | 12 | 23 | 39 | -0.5 [-1.3, +1.0] | +9.1 [+7.8, +10.5] |
| sum of corrected items | 2009 | 19.7 | [18.4, 20.9] | -0.3 | 30.7 | 65.7 | 15 | 28 | 51 | -9.4 [-10.9, -7.7] | -83.1 [-97.0, -69.9] |
| class model | 2009 | 21.0 | [19.6, 23.1] | 0.2 | 35.6 | 76.0 | 16 | 29 | 48 | -8.1 [-9.6, -6.5] | -78.2 [-92.1, -64.9] |
| class model, no name | 2009 | 24.0 | [22.1, 25.9] | -0.4 | 115.8 | 127.8 | 15 | 28 | 45 | -5.1 [-6.5, -3.7] | +2.0 [-0.5, +4.5] |

Interval coverage (nominal 80 %), out-of-fold:

```
{
 "coverage_oof": {
  "raw_q10_q90": {
   "n": 2453,
   "cover": 0.701182225845903,
   "below_lo": 0.1361598043212393,
   "above_hi": 0.1626579698328577,
   "median_width_log": 0.7199808904722556
  },
  "calibrated_oof(in-sample Q)": {
   "n": 2453,
   "cover": 0.7965756216877293,
   "below_lo": 0.09253974724826743,
   "above_hi": 0.11088463106400326,
   "median_width_log": 0.865665090480539
  },
  "calibrate_on_half_the_scenes_test_on_the_other(20 splits)": {
   "mean": 0.8008439432301936,
   "min": 0.7705047318611987,
   "max": 0.8220958570268074
  },
  "subsets_calibrated": {
   "kind=leaf": {
    "n": 146,
    "cover": 0.7534246575342466,
    "below_lo": 0.23972602739726026,
    "above_hi": 0.00684931506849315,
    "median_width_log": 1.2889575425755968
   },
   "kind=liquid": {
    "n": 457,
    "cover": 0.8818380743982495,
    "below_lo": 0.08315098468271334,
    "above_hi": 0.0350109409190372,
    "median_width_log": 0.9001757047975821
   },
   "kind=pieces": {
    "n": 99,
    "cover": 0.7676767676767676,
    "below_lo": 0.020202020202020204,
    "above_hi": 0.21212121212121213,
    "median_width_log": 0.7864584687746984
   },
   "kind=pile": {
    "n": 1062,
    "cover": 0.8135593220338984,
    "below_lo": 0.060263653483992465,
    "above_hi": 0.12617702448210924,
    "median_width_log": 0.7560451230740175
   },
   "kind=puree": {
    "n": 273,
    "cover": 0.7252747252747253,
    "below_lo": 0.13186813186813187,
    "above_hi": 0.14285714285714285,
    "median_width_log": 1.0931570450410684
   },
   "kind=single": {
    "n": 25,
    "cover": 0.52,
    "below_lo": 0.0,
    "above_hi": 0.48,
    "median_width_log": 0.7190698553893033
   },
   "kind=solid": {
    "n": 263,
    "cover": 0.7338403041825095,
    "below_lo": 0.11787072243346007,
    "above_hi": 0.1482889733840304,
    "median_width_log": 0.8041318412639424
   },
   "kind=topping": {
    "n": 128,
    "cover": 0.7578125,
    "below_lo": 0.1640625,
    "above_hi": 0.078125,
    "median_width_log": 0.9659382708204315
   },
   "isolated": {
    "n": 519,
    "cover": 0.7803468208092486,
    "below_lo": 0.15028901734104047,
    "above_hi": 0.06936416184971098,
    "median_width_log": 0.8188668047381011
   },
   "stacked": {
    "n": 1934,
    "cover": 0.8009307135470527,
    "below_lo": 0.07704239917269907,
    "above_hi": 0.12202688728024819,
    "median_width_log": 0.8747014423651983
   },
   "bowl": {
    "n": 852,
    "cover": 0.7734741784037559,
    "below_lo": 0.1255868544600939,
    "above_hi": 0.10093896713615023,
    "median_width_log": 1.0270936969275455
   },
   "plate": {
    "n": 1601,
    "cover": 0.8088694565896315,
    "below_lo": 0.07495315427857589,
    "above_hi": 0.11617738913179262,
    "median_width_log": 0.7977382209863842
   }
  }
 },
 "coverage_oof_scene": {
  "n": 659,
  "cover": 0.8012139605462822,
  "below_lo": 0.09256449165402124,
  "above_hi": 0.1062215477996965,
  "median_width_log": 0.5718150122438029
 },
 "coverage_oof_class": {
  "n": 2009,
  "cover": 0.7979094076655052,
  "below_lo": 0.0975609756097561,
  "above_hi": 0.10452961672473868,
  "median_width_log": 1.0024137841415448
 }
}
```

Selective prediction (out-of-fold; items with the smallest uncertainty kept):

| rule | coverage | n | learned median APE % on kept | mean APE % | p90 APE % | run_meal median APE % on the same kept items |
|---|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 2453 | 19.7 | 30.2 | 64.1 | 29.2 |
| calibrated interval width | 0.9 | 2208 | 18.4 | 28.1 | 56.8 | 25.7 |
| calibrated interval width | 0.8 | 1962 | 17.3 | 26.1 | 51.6 | 23.0 |
| calibrated interval width | 0.7 | 1717 | 16.5 | 23.9 | 47.8 | 20.9 |
| calibrated interval width | 0.5 | 1226 | 15.6 | 21.0 | 42.4 | 18.2 |
| oracle (true error) | 1.0 | 2453 | 19.7 | 30.2 | 64.1 | 29.2 |
| oracle (true error) | 0.9 | 2208 | 17.3 | 22.0 | 45.8 | 25.3 |
| oracle (true error) | 0.8 | 1962 | 15.2 | 17.7 | 35.4 | 22.1 |
| oracle (true error) | 0.7 | 1717 | 13.1 | 14.4 | 28.0 | 19.5 |
| oracle (true error) | 0.5 | 1226 | 9.4 | 9.4 | 17.2 | 16.1 |
| random | 1.0 | 2453 | 19.7 | 30.2 | 64.1 | 29.2 |
| random | 0.9 | 2208 | 19.4 | 30.1 | 64.1 | 28.7 |
| random | 0.8 | 1962 | 19.5 | 30.3 | 64.0 | 28.7 |
| random | 0.7 | 1717 | 19.8 | 30.7 | 64.2 | 29.1 |
| random | 0.5 | 1226 | 20.2 | 30.8 | 63.9 | 29.1 |
| flag smallest volumes | 1.0 | 2453 | 19.7 | 30.2 | 64.1 | 29.2 |
| flag smallest volumes | 0.9 | 2208 | 18.5 | 29.0 | 59.7 | 27.2 |
| flag smallest volumes | 0.8 | 1962 | 17.6 | 28.0 | 56.8 | 24.4 |
| flag smallest volumes | 0.7 | 1717 | 17.9 | 28.2 | 56.3 | 24.1 |
| flag smallest volumes | 0.5 | 1226 | 16.4 | 27.4 | 53.4 | 23.0 |

Learning curve (out-of-fold median APE vs share of the training scenes; mean and sd over 3 subsamples):

| share of training scenes | approx. training rows | median APE % | sd pp |
|---|---|---|---|
| 0.1 | 142 | 28.2 | 0.6 |
| 0.2 | 284 | 24.7 | 0.3 |
| 0.35 | 498 | 22.1 | 0.6 |
| 0.5 | 712 | 21.3 | 0.3 |
| 0.75 | 1068 | 20.7 | 0.6 |
| 1.0 | 1424 | 19.7 | 0.0 |

## Transfer between mask sources (out-of-fold, training pool)

| trained on | tested on run_meal with | n | uncorrected median APE % | learned median APE % | learned mean APE % |
|---|---|---|---|---|---|
| sam | sam | 2436 | 29.8 | 19.7 | 30.0 |
| sam | gt | 2449 | 29.2 | 19.0 | 28.4 |
| gt | sam | 2436 | 29.8 | 20.7 | 31.2 |
| gt | gt | 2449 | 29.2 | 19.1 | 28.5 |
| both | sam | 2436 | 29.8 | 19.9 | 30.3 |
| both | gt | 2449 | 29.2 | 19.1 | 28.3 |

## Frozen checkpoints
```
{
 "created": "2026-11-11T23:39:22",
 "protocol": "GATE: scans with >= 2 kept items.  Primary condition: SAM 3 masks when >= 85 % of the training scenes have a clean SAM run, else GT masks.  Selection: min out-of-fold median APE (strict scene+asset folds, seed 0, 5 folds); ties within 0.2 pp -> fewer trees x depth.  Intervals: CQR at 80 % on the out-of-fold predictions.  Flag: calibrated width above the 80 %-keep quantile of the out-of-fold widths.",
 "synth_learn_code_sha256": "c31c5f7a6640d64395b2be3839f73ac9ea10361804c33fca663d47c74fe3c352",
 "git_commit_of_snapshot": "ae3401074514f9a099dc35984e8ddc05a50d4b5e",
 "train_scene_coverage": {
  "sam": 1.0,
  "gt": 1.0
 },
 "primary": "sam",
 "models": {
  "sam": {
   "sha256": "8c96886144cc644afb0b8b9e9c80dd8a02beb6407bf7fb1242cd3396c71c1dd4",
   "path": "/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_rmlearn/out/frozen/model_sam.pkl",
   "n_train_rows": 2436,
   "pipeline_version": "199c925f1654e894dbe8c60ec9222b789a3217604a76c75f111fcf9b32f74412"
  },
  "gt": {
   "sha256": "2154997287e7581b93ac75dc9ec59e767e0ee03e15d0efa12770c32d6d0bf6f1",
   "path": "/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_rmlearn/out/frozen/model_gt.pkl",
   "n_train_rows": 2453,
   "pipeline_version": "199c925f1654e894dbe8c60ec9222b789a3217604a76c75f111fcf9b32f74412"
  }
 }
}
```

## Held-out sets (each scored once; see looks.log)

Look log:
```
{"time": "2026-11-11T23:39:54", "set": "fresh", "look_number": 1, "force": false, "model_sha256": {"sam": "8c96886144cc644afb0b8b9e9c80dd8a02beb6407bf7fb1242cd3396c71c1dd4", "gt": "2154997287e7581b93ac75dc9ec59e767e0ee03e15d0efa12770c32d6d0bf6f1"}}
{"time": "2026-11-11T23:42:35", "set": "v4test", "look_number": 1, "force": false, "model_sha256": {"sam": "8c96886144cc644afb0b8b9e9c80dd8a02beb6407bf7fb1242cd3396c71c1dd4", "gt": "2154997287e7581b93ac75dc9ec59e767e0ee03e15d0efa12770c32d6d0bf6f1"}}
{"time": "2026-11-11T23:43:44", "set": "v4novel", "look_number": 1, "force": false, "model_sha256": {"sam": "8c96886144cc644afb0b8b9e9c80dd8a02beb6407bf7fb1242cd3396c71c1dd4", "gt": "2154997287e7581b93ac75dc9ec59e767e0ee03e15d0efa12770c32d6d0bf6f1"}}
```


### fresh: model_gt__runmeal_gt

Counts: n_scenes = 89, n_kept_items = 251, n_scored_items = 248, n_orphan_items = 3, n_merged_items = 15, n_gt_scored = 266, unmatched_gt = {'matched': 263, 'dropped': 2, 'no lifted points': 1}, n_classes_present = 226, n_classes_missing = 2


Per item, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 248 | 25.9 | [19.8, 31.1] | -9.8 | 98.9 | 133.5 | 12 | 22 | 43 |  |  |
| run_meal + learned | 248 | 15.6 | [13.6, 19.8] | 2.4 | 29.6 | 59.8 | 21 | 35 | 56 | -10.3 [-14.5, -5.4] | -69.3 [-106.7, -37.6] |
| learned, no name info | 248 | 17.0 | [13.8, 21.2] | 1.8 | 82.6 | 85.5 | 22 | 34 | 56 | -8.8 [-12.6, -5.0] | -16.3 [-32.3, +0.7] |
| run_meal, scene total set to GT (diagnostic) | 248 | 18.3 | [11.9, 22.8] | 0.0 | 98.8 | 135.9 | 28 | 40 | 52 | -7.6 [-13.7, -3.2] | -0.1 [-12.8, +13.6] |
| learned, scene total set to GT (diagnostic) | 248 | 13.5 | [8.5, 16.1] | 0.9 | 26.5 | 64.2 | 30 | 45 | 65 | -12.4 [-17.7, -8.2] | -72.4 [-109.3, -41.2] |

Per item, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 251 | 26.4 | [21.5, 31.1] | -11.1 | 98.9 | 129.0 | 12 | 22 | 43 |  |  |
| run_meal + learned | 251 | 15.8 | [13.8, 20.0] | 1.9 | 30.4 | 66.1 | 20 | 34 | 56 | -10.6 [-14.6, -5.7] | -68.5 [-105.6, -37.1] |
| learned, no name info | 251 | 17.1 | [13.9, 21.7] | 1.6 | 82.8 | 100.0 | 22 | 33 | 55 | -9.3 [-12.8, -5.4] | -16.1 [-31.9, +0.7] |
| run_meal, scene total set to GT (diagnostic) | 251 | 19.3 | [12.1, 23.2] | 0.0 | 98.8 | 132.8 | 28 | 39 | 51 | -7.1 [-13.7, -3.2] | -0.1 [-12.6, +13.5] |
| learned, scene total set to GT (diagnostic) | 251 | 14.0 | [9.1, 16.4] | 0.6 | 27.3 | 71.6 | 30 | 44 | 64 | -12.4 [-17.8, -8.4] | -71.6 [-107.9, -40.5] |

Subsets (median APE %; bias = median signed %):

| subset | n | run_meal | run_meal bias | learned | learned bias |
|---|---|---|---|---|---|
| bowl | 122 | 30.1 | -10.5 | 18.9 | 3.8 |
| isolated | 76 | 17.7 | 4.9 | 12.6 | 6.0 |
| kind=leaf | 14 | 984.6 | 984.6 | 22.9 | 22.5 |
| kind=liquid | 23 | 26.7 | -8.7 | 20.9 | 9.2 |
| kind=pieces | 13 | 19.8 | -2.6 | 13.1 | 5.9 |
| kind=pile | 101 | 22.2 | -11.1 | 13.9 | 3.5 |
| kind=puree | 38 | 30.1 | -15.7 | 12.8 | -2.4 |
| kind=single | 30 | 21.4 | -18.0 | 19.7 | 12.3 |
| kind=solid | 11 | 25.7 | -6.8 | 20.0 | -7.5 |
| kind=topping | 18 | 58.5 | 3.9 | 21.0 | 6.9 |
| merged (>=2 GT items) | 15 | 28.8 | -15.4 | 23.9 | 15.5 |
| plate | 126 | 21.4 | -9.6 | 14.1 | 1.6 |
| single GT item | 233 | 25.7 | -9.8 | 14.8 | 1.9 |
| size large | 83 | 15.2 | -12.6 | 7.2 | -4.3 |
| size mid | 81 | 24.9 | -11.1 | 14.9 | 6.0 |
| size small | 84 | 40.9 | 7.5 | 26.6 | 20.9 |
| stacked | 172 | 27.3 | -17.4 | 16.5 | 0.3 |

Per food class on the dish, classes present in the pipeline:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 226 | 26.1 | [19.3, 32.0] | -9.5 | 105.1 | 164.2 | 12 | 23 | 43 |  |  |
| sum of corrected items | 226 | 15.5 | [13.3, 19.9] | 1.1 | 29.0 | 55.1 | 23 | 36 | 56 | -10.6 [-15.3, -5.3] | -76.1 [-116.4, -41.5] |
| class model | 226 | 21.6 | [18.0, 25.6] | 0.2 | 35.1 | 67.5 | 17 | 32 | 46 | -4.5 [-8.1, +0.1] | -70.0 [-110.1, -35.0] |
| class model, no name | 226 | 22.4 | [17.6, 26.6] | -1.5 | 108.2 | 116.3 | 15 | 28 | 46 | -3.8 [-7.4, +0.6] | +3.0 [-3.8, +10.1] |

Per food class on the dish, all GT classes (missing = 100 % error):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 228 | 26.5 | [19.5, 32.6] | -9.8 | 105.1 | 161.3 | 12 | 23 | 43 |  |  |
| sum of corrected items | 228 | 15.7 | [13.4, 20.2] | 0.6 | 29.6 | 59.1 | 23 | 36 | 55 | -10.9 [-15.4, -5.5] | -75.5 [-115.3, -41.1] |
| class model | 228 | 21.8 | [18.3, 25.7] | 0.0 | 35.7 | 80.7 | 17 | 32 | 46 | -4.7 [-8.3, -0.1] | -69.4 [-109.2, -34.7] |
| class model, no name | 228 | 22.5 | [18.1, 26.7] | -1.6 | 108.1 | 116.2 | 15 | 28 | 46 | -4.0 [-7.4, +0.5] | +3.0 [-3.7, +10.0] |

Dish-total volume:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 89 | 11.9 | [9.2, 15.5] | -4.9 | 17.9 | 37.9 | 24 | 45 | 66 |  |  |
| sum of corrected items | 89 | 7.9 | [5.9, 11.2] | -0.6 | 13.2 | 25.9 | 37 | 55 | 79 | -3.9 [-6.8, -0.5] | -4.7 [-7.3, -2.3] |
| scene model | 89 | 9.8 | [6.5, 14.4] | 1.5 | 15.9 | 37.1 | 34 | 51 | 72 | -2.1 [-5.9, +1.4] | -2.0 [-4.1, -0.0] |
| scene model, no name | 89 | 8.9 | [6.5, 13.5] | 1.8 | 16.1 | 38.6 | 34 | 53 | 74 | -3.0 [-5.8, +1.1] | -1.8 [-3.7, +0.2] |

Coverage / flag rule:
```
{
 "coverage_item": {
  "calibrated_q10_q90": {
   "n": 228,
   "cover": 0.868421052631579,
   "below_lo": 0.08333333333333333,
   "above_hi": 0.04824561403508772,
   "median_width_log": 0.844978150662031
  },
  "flagged_fraction_applied": 0.17982456140350878,
  "subsets": {
   "kind=leaf": {
    "n": 14,
    "cover": 0.5714285714285714,
    "below_lo": 0.42857142857142855,
    "above_hi": 0.0,
    "median_width_log": 0.8931136882850519
   },
   "kind=liquid": {
    "n": 18,
    "cover": 0.9444444444444444,
    "below_lo": 0.05555555555555555,
    "above_hi": 0.0,
    "median_width_log": 0.7999610571885962
   },
   "kind=pieces": {
    "n": 12,
    "cover": 0.9166666666666666,
    "below_lo": 0.0,
    "above_hi": 0.08333333333333333,
    "median_width_log": 0.6387764839888785
   },
   "kind=pile": {
    "n": 95,
    "cover": 0.8631578947368421,
    "below_lo": 0.07368421052631578,
    "above_hi": 0.06315789473684211,
    "median_width_log": 0.7913108779142355
   },
   "kind=puree": {
    "n": 30,
    "cover": 0.9333333333333333,
    "below_lo": 0.03333333333333333,
    "above_hi": 0.03333333333333333,
    "median_width_log": 0.9603953842659783
   },
   "kind=single": {
    "n": 30,
    "cover": 0.9333333333333333,
    "below_lo": 0.03333333333333333,
    "above_hi": 0.03333333333333333,
    "median_width_log": 0.993836461258343
   },
   "kind=solid": {
    "n": 11,
    "cover": 0.9090909090909091,
    "below_lo": 0.0,
    "above_hi": 0.09090909090909091,
    "median_width_log": 0.7787750938041584
   },
   "kind=topping": {
    "n": 18,
    "cover": 0.7777777777777778,
    "below_lo": 0.16666666666666666,
    "above_hi": 0.05555555555555555,
    "median_width_log": 0.8435991947759991
   }
  }
 },
 "frozen_flag_rule": {
  "threshold_log_width": 1.2860542248936533,
  "kept_fraction": 0.8201754385964912,
  "kept_n": 187,
  "kept_med_ape": 0.15464171329887955,
  "kept_bias": 0.02991292679343105,
  "kept_mean_ape": 0.2176947104911631,
  "kept_p90_ape": 0.4792407532662562,
  "kept_f5": 0.20320855614973263,
  "kept_f10": 0.3422459893048128,
  "kept_f20": 0.5828877005347594,
  "uncorrected_on_kept_med_ape": 0.22763974263484865
 },
 "coverage_class": {
  "n": 206,
  "cover": 0.8058252427184466,
  "below_lo": 0.0970873786407767,
  "above_hi": 0.0970873786407767,
  "median_width_log": 1.0176752492237915
 },
 "coverage_scene": {
  "n": 69,
  "cover": 0.8985507246376812,
  "below_lo": 0.043478260869565216,
  "above_hi": 0.057971014492753624,
  "median_width_log": 0.5807918958862378
 }
}
```

Selective prediction (rank within this set):

| rule | coverage | n | learned median APE % on kept | mean APE % | run_meal on same kept |
|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 228 | 17.0 | 30.9 | 27.5 |
| calibrated interval width | 0.9 | 205 | 15.6 | 25.5 | 25.7 |
| calibrated interval width | 0.8 | 182 | 15.5 | 21.8 | 22.5 |
| calibrated interval width | 0.7 | 160 | 14.0 | 19.8 | 18.9 |
| calibrated interval width | 0.5 | 114 | 11.9 | 15.9 | 16.8 |
| oracle (true error) | 1.0 | 228 | 17.0 | 30.9 | 27.5 |
| oracle (true error) | 0.9 | 205 | 14.4 | 19.2 | 25.7 |
| oracle (true error) | 0.8 | 182 | 13.5 | 15.1 | 22.8 |
| oracle (true error) | 0.7 | 160 | 11.6 | 12.4 | 19.6 |
| oracle (true error) | 0.5 | 114 | 7.2 | 7.8 | 17.4 |
| random | 1.0 | 228 | 17.0 | 30.9 | 27.5 |
| random | 0.9 | 205 | 17.0 | 30.8 | 26.9 |
| random | 0.8 | 182 | 18.2 | 31.9 | 27.5 |
| random | 0.7 | 160 | 18.9 | 33.8 | 29.3 |
| random | 0.5 | 114 | 19.4 | 34.7 | 29.3 |

### fresh: model_gt__runmeal_sam

Counts: n_scenes = 89, n_kept_items = 250, n_scored_items = 245, n_orphan_items = 5, n_merged_items = 20, n_gt_scored = 266, unmatched_gt = {'matched': 265, 'no lifted points': 1}, n_classes_present = 225, n_classes_missing = 3


Per item, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 245 | 25.2 | [20.4, 31.9] | -11.1 | 106.1 | 137.9 | 12 | 20 | 42 |  |  |
| run_meal + learned | 245 | 17.9 | [14.4, 21.9] | 1.5 | 32.8 | 69.2 | 22 | 33 | 53 | -7.3 [-14.2, -1.8] | -73.3 [-115.6, -36.9] |
| learned, no name info | 245 | 17.0 | [13.8, 22.8] | 0.2 | 85.3 | 97.2 | 18 | 36 | 53 | -8.2 [-13.7, -2.1] | -20.7 [-38.2, -4.4] |
| run_meal, scene total set to GT (diagnostic) | 245 | 20.4 | [13.0, 26.1] | 0.0 | 103.0 | 149.5 | 27 | 38 | 49 | -4.8 [-12.0, +0.8] | -3.0 [-22.1, +12.7] |
| learned, scene total set to GT (diagnostic) | 245 | 12.8 | [9.2, 16.5] | 0.8 | 30.2 | 63.1 | 32 | 46 | 60 | -12.4 [-18.9, -7.6] | -75.9 [-118.0, -39.6] |

Per item, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 246 | 25.9 | [20.4, 32.5] | -11.2 | 106.0 | 137.8 | 12 | 20 | 41 |  |  |
| run_meal + learned | 246 | 18.2 | [14.4, 21.9] | 1.5 | 33.1 | 69.8 | 22 | 33 | 53 | -7.6 [-14.2, -1.9] | -73.0 [-115.1, -36.7] |
| learned, no name info | 246 | 17.0 | [13.8, 22.8] | -0.1 | 85.4 | 102.3 | 17 | 35 | 52 | -8.9 [-13.7, -2.1] | -20.6 [-38.0, -4.3] |
| run_meal, scene total set to GT (diagnostic) | 246 | 20.6 | [13.0, 26.4] | 0.0 | 103.0 | 148.4 | 27 | 38 | 49 | -5.3 [-12.0, +0.7] | -3.0 [-22.0, +12.6] |
| learned, scene total set to GT (diagnostic) | 246 | 12.9 | [9.2, 16.9] | 0.8 | 30.5 | 63.6 | 32 | 46 | 59 | -12.9 [-19.0, -7.5] | -75.6 [-117.6, -39.4] |

Subsets (median APE %; bias = median signed %):

| subset | n | run_meal | run_meal bias | learned | learned bias |
|---|---|---|---|---|---|
| bowl | 119 | 32.6 | -11.1 | 23.2 | 2.4 |
| isolated | 75 | 19.3 | 3.6 | 13.6 | 3.4 |
| kind=leaf | 14 | 1054.9 | 1054.9 | 27.8 | 27.0 |
| kind=liquid | 23 | 30.7 | -10.8 | 25.1 | 1.9 |
| kind=pieces | 13 | 20.0 | -3.5 | 12.2 | 6.1 |
| kind=pile | 99 | 21.0 | -7.2 | 14.2 | 1.5 |
| kind=puree | 38 | 25.6 | -16.3 | 15.2 | -4.1 |
| kind=single | 30 | 21.7 | -17.1 | 19.7 | 10.1 |
| kind=solid | 11 | 27.0 | -13.5 | 20.7 | -7.5 |
| kind=topping | 17 | 44.0 | 11.9 | 22.0 | 3.5 |
| merged (>=2 GT items) | 20 | 30.2 | -15.0 | 27.1 | 10.0 |
| plate | 126 | 22.1 | -10.7 | 15.3 | 0.3 |
| single GT item | 225 | 24.7 | -9.5 | 16.2 | 1.2 |
| size large | 82 | 15.7 | -13.1 | 9.5 | -6.2 |
| size mid | 81 | 23.2 | -10.8 | 16.2 | 3.6 |
| size small | 82 | 47.0 | 8.3 | 28.5 | 22.3 |
| stacked | 170 | 29.3 | -16.9 | 19.1 | 0.2 |

Per food class on the dish, classes present in the pipeline:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 225 | 27.0 | [19.5, 32.8] | -9.5 | 114.0 | 164.9 | 12 | 23 | 44 |  |  |
| sum of corrected items | 225 | 16.7 | [14.2, 21.6] | 0.6 | 33.5 | 70.7 | 23 | 36 | 53 | -10.3 [-15.3, -2.1] | -80.5 [-125.8, -41.1] |
| class model | 225 | 23.7 | [18.8, 26.1] | -0.6 | 38.2 | 77.7 | 16 | 29 | 45 | -3.2 [-8.5, +3.2] | -75.8 [-122.0, -36.2] |
| class model, no name | 225 | 22.0 | [17.8, 25.5] | -2.2 | 117.3 | 123.9 | 15 | 31 | 46 | -5.0 [-9.5, +1.6] | +3.3 [-3.5, +10.0] |

Per food class on the dish, all GT classes (missing = 100 % error):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 228 | 27.5 | [20.0, 33.4] | -11.0 | 113.8 | 164.5 | 12 | 22 | 43 |  |  |
| sum of corrected items | 228 | 17.9 | [14.3, 21.9] | 0.3 | 34.4 | 73.2 | 22 | 35 | 53 | -9.6 [-15.3, -2.1] | -79.4 [-124.3, -40.6] |
| class model | 228 | 24.1 | [19.2, 26.9] | -1.2 | 39.0 | 83.9 | 16 | 29 | 45 | -3.4 [-8.7, +3.1] | -74.8 [-120.5, -35.6] |
| class model, no name | 228 | 22.5 | [18.0, 25.6] | -2.5 | 117.0 | 121.8 | 15 | 30 | 45 | -5.0 [-9.5, +1.5] | +3.2 [-3.4, +9.9] |

Dish-total volume:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 89 | 11.4 | [8.9, 15.5] | -5.7 | 19.1 | 38.9 | 24 | 46 | 66 |  |  |
| sum of corrected items | 89 | 9.7 | [7.1, 13.6] | 0.0 | 15.4 | 31.4 | 33 | 53 | 73 | -1.6 [-5.8, +1.4] | -3.7 [-6.9, -0.8] |
| scene model | 89 | 10.5 | [8.7, 13.6] | 1.0 | 17.8 | 40.9 | 26 | 45 | 71 | -0.9 [-4.2, +2.1] | -1.3 [-3.4, +0.7] |
| scene model, no name | 89 | 10.3 | [7.3, 14.0] | 0.4 | 17.9 | 48.5 | 27 | 49 | 71 | -1.1 [-5.1, +2.2] | -1.2 [-3.1, +0.8] |

Coverage / flag rule:
```
{
 "coverage_item": {
  "calibrated_q10_q90": {
   "n": 225,
   "cover": 0.8266666666666667,
   "below_lo": 0.1111111111111111,
   "above_hi": 0.06222222222222222,
   "median_width_log": 0.8336851327359759
  },
  "flagged_fraction_applied": 0.17333333333333334,
  "subsets": {
   "kind=leaf": {
    "n": 14,
    "cover": 0.42857142857142855,
    "below_lo": 0.5714285714285714,
    "above_hi": 0.0,
    "median_width_log": 0.9137285442052764
   },
   "kind=liquid": {
    "n": 18,
    "cover": 0.8333333333333334,
    "below_lo": 0.1111111111111111,
    "above_hi": 0.05555555555555555,
    "median_width_log": 0.9737629659804421
   },
   "kind=pieces": {
    "n": 12,
    "cover": 0.9166666666666666,
    "below_lo": 0.0,
    "above_hi": 0.08333333333333333,
    "median_width_log": 0.662115295635243
   },
   "kind=pile": {
    "n": 93,
    "cover": 0.8279569892473119,
    "below_lo": 0.0967741935483871,
    "above_hi": 0.07526881720430108,
    "median_width_log": 0.8121878467090466
   },
   "kind=puree": {
    "n": 30,
    "cover": 0.9666666666666667,
    "below_lo": 0.0,
    "above_hi": 0.03333333333333333,
    "median_width_log": 0.9851730794944586
   },
   "kind=single": {
    "n": 30,
    "cover": 0.8666666666666667,
    "below_lo": 0.06666666666666667,
    "above_hi": 0.06666666666666667,
    "median_width_log": 0.9622009796869329
   },
   "kind=solid": {
    "n": 11,
    "cover": 0.7272727272727273,
    "below_lo": 0.09090909090909091,
    "above_hi": 0.18181818181818182,
    "median_width_log": 0.7664007186516195
   },
   "kind=topping": {
    "n": 17,
    "cover": 0.8235294117647058,
    "below_lo": 0.17647058823529413,
    "above_hi": 0.0,
    "median_width_log": 0.8377879940443722
   }
  }
 },
 "frozen_flag_rule": {
  "threshold_log_width": 1.2860542248936533,
  "kept_fraction": 0.8266666666666667,
  "kept_n": 186,
  "kept_med_ape": 0.1612148046904543,
  "kept_bias": 0.023461164358163367,
  "kept_mean_ape": 0.26052988927275855,
  "kept_p90_ape": 0.5422380842372809,
  "kept_f5": 0.23118279569892472,
  "kept_f10": 0.3548387096774194,
  "kept_f20": 0.5591397849462365,
  "uncorrected_on_kept_med_ape": 0.2093210015063866
 },
 "coverage_class": {
  "n": 205,
  "cover": 0.7853658536585366,
  "below_lo": 0.11707317073170732,
  "above_hi": 0.0975609756097561,
  "median_width_log": 1.032418476824047
 },
 "coverage_scene": {
  "n": 69,
  "cover": 0.8405797101449275,
  "below_lo": 0.057971014492753624,
  "above_hi": 0.10144927536231885,
  "median_width_log": 0.5712955797030144
 }
}
```

Selective prediction (rank within this set):

| rule | coverage | n | learned median APE % on kept | mean APE % | run_meal on same kept |
|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 225 | 19.8 | 34.4 | 28.7 |
| calibrated interval width | 0.9 | 202 | 17.6 | 30.3 | 23.7 |
| calibrated interval width | 0.8 | 180 | 15.4 | 25.6 | 20.7 |
| calibrated interval width | 0.7 | 158 | 14.8 | 22.5 | 19.6 |
| calibrated interval width | 0.5 | 112 | 14.5 | 19.6 | 17.3 |
| oracle (true error) | 1.0 | 225 | 19.8 | 34.4 | 28.7 |
| oracle (true error) | 0.9 | 202 | 15.8 | 21.1 | 23.4 |
| oracle (true error) | 0.8 | 180 | 14.3 | 16.4 | 20.7 |
| oracle (true error) | 0.7 | 158 | 11.6 | 13.4 | 20.1 |
| oracle (true error) | 0.5 | 112 | 7.5 | 8.0 | 17.7 |
| random | 1.0 | 225 | 19.8 | 34.4 | 28.7 |
| random | 0.9 | 202 | 19.7 | 32.8 | 30.0 |
| random | 0.8 | 180 | 19.9 | 31.9 | 30.0 |
| random | 0.7 | 158 | 18.6 | 30.2 | 28.7 |
| random | 0.5 | 112 | 18.0 | 29.3 | 26.6 |

### fresh: model_sam__runmeal_gt

Counts: n_scenes = 89, n_kept_items = 251, n_scored_items = 248, n_orphan_items = 3, n_merged_items = 15, n_gt_scored = 266, unmatched_gt = {'matched': 263, 'dropped': 2, 'no lifted points': 1}, n_classes_present = 226, n_classes_missing = 2


Per item, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 248 | 25.9 | [19.8, 31.1] | -9.8 | 98.9 | 133.5 | 12 | 22 | 43 |  |  |
| run_meal + learned | 248 | 17.4 | [14.8, 20.3] | 1.0 | 28.0 | 53.8 | 20 | 34 | 56 | -8.5 [-13.2, -3.5] | -70.8 [-108.4, -38.9] |
| learned, no name info | 248 | 22.1 | [18.6, 25.9] | -2.3 | 50.9 | 73.4 | 16 | 26 | 46 | -3.7 [-7.9, +0.4] | -48.0 [-76.8, -22.9] |
| run_meal, scene total set to GT (diagnostic) | 248 | 18.3 | [11.9, 22.8] | 0.0 | 98.8 | 135.9 | 28 | 40 | 52 | -7.6 [-13.7, -3.2] | -0.1 [-12.8, +13.6] |
| learned, scene total set to GT (diagnostic) | 248 | 13.5 | [11.4, 17.0] | 1.2 | 26.7 | 71.2 | 30 | 41 | 62 | -12.4 [-16.8, -7.4] | -72.2 [-109.0, -41.2] |

Per item, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 251 | 26.4 | [21.5, 31.1] | -11.1 | 98.9 | 129.0 | 12 | 22 | 43 |  |  |
| run_meal + learned | 251 | 17.6 | [15.3, 20.3] | 0.7 | 28.9 | 57.5 | 20 | 33 | 56 | -8.8 [-13.5, -3.9] | -70.0 [-107.3, -38.4] |
| learned, no name info | 251 | 22.3 | [18.9, 26.4] | -2.4 | 51.5 | 82.3 | 16 | 26 | 46 | -4.0 [-8.1, +0.1] | -47.4 [-76.0, -22.6] |
| run_meal, scene total set to GT (diagnostic) | 251 | 19.3 | [12.1, 23.2] | 0.0 | 98.8 | 132.8 | 28 | 39 | 51 | -7.1 [-13.7, -3.2] | -0.1 [-12.6, +13.5] |
| learned, scene total set to GT (diagnostic) | 251 | 13.7 | [11.4, 17.7] | 1.0 | 27.6 | 73.8 | 30 | 41 | 61 | -12.7 [-17.1, -7.7] | -71.3 [-107.6, -40.7] |

Subsets (median APE %; bias = median signed %):

| subset | n | run_meal | run_meal bias | learned | learned bias |
|---|---|---|---|---|---|
| bowl | 122 | 30.1 | -10.5 | 18.0 | 1.9 |
| isolated | 76 | 17.7 | 4.9 | 13.1 | 4.2 |
| kind=leaf | 14 | 984.6 | 984.6 | 26.7 | 26.7 |
| kind=liquid | 23 | 26.7 | -8.7 | 17.2 | 10.3 |
| kind=pieces | 13 | 19.8 | -2.6 | 5.9 | 1.6 |
| kind=pile | 101 | 22.2 | -11.1 | 15.9 | 1.5 |
| kind=puree | 38 | 30.1 | -15.7 | 20.8 | -1.0 |
| kind=single | 30 | 21.4 | -18.0 | 17.7 | 6.3 |
| kind=solid | 11 | 25.7 | -6.8 | 19.9 | -8.7 |
| kind=topping | 18 | 58.5 | 3.9 | 22.7 | -6.8 |
| merged (>=2 GT items) | 15 | 28.8 | -15.4 | 20.8 | 10.3 |
| plate | 126 | 21.4 | -9.6 | 17.2 | -0.0 |
| single GT item | 233 | 25.7 | -9.8 | 17.0 | 1.0 |
| size large | 83 | 15.2 | -12.6 | 9.6 | -6.0 |
| size mid | 81 | 24.9 | -11.1 | 17.2 | 1.9 |
| size small | 84 | 40.9 | 7.5 | 32.4 | 22.2 |
| stacked | 172 | 27.3 | -17.4 | 18.8 | -0.1 |

Per food class on the dish, classes present in the pipeline:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 226 | 26.1 | [19.3, 32.0] | -9.5 | 105.1 | 164.2 | 12 | 23 | 43 |  |  |
| sum of corrected items | 226 | 17.1 | [13.8, 19.7] | 0.1 | 27.5 | 53.8 | 18 | 34 | 58 | -9.0 [-14.3, -3.5] | -77.6 [-117.8, -42.8] |
| class model | 226 | 21.5 | [17.1, 25.0] | -2.1 | 35.4 | 66.2 | 19 | 28 | 48 | -4.6 [-8.8, -0.5] | -69.7 [-109.4, -35.7] |
| class model, no name | 226 | 21.6 | [17.8, 25.5] | -2.5 | 104.7 | 112.8 | 15 | 27 | 46 | -4.5 [-7.8, -0.3] | -0.5 [-6.2, +5.4] |

Per food class on the dish, all GT classes (missing = 100 % error):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 228 | 26.5 | [19.5, 32.6] | -9.8 | 105.1 | 161.3 | 12 | 23 | 43 |  |  |
| sum of corrected items | 228 | 17.2 | [13.8, 19.7] | -0.1 | 28.1 | 55.5 | 18 | 34 | 57 | -9.4 [-14.6, -4.0] | -77.0 [-116.8, -42.5] |
| class model | 228 | 21.9 | [17.5, 25.1] | -2.3 | 36.0 | 83.0 | 18 | 28 | 47 | -4.7 [-8.8, -0.7] | -69.1 [-108.6, -35.3] |
| class model, no name | 228 | 22.3 | [18.1, 25.8] | -2.6 | 104.7 | 111.6 | 15 | 27 | 45 | -4.2 [-7.9, -0.5] | -0.4 [-6.2, +5.4] |

Dish-total volume:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 89 | 11.9 | [9.2, 15.5] | -4.9 | 17.9 | 37.9 | 24 | 45 | 66 |  |  |
| sum of corrected items | 89 | 8.5 | [6.1, 10.5] | -3.0 | 13.3 | 26.2 | 35 | 57 | 79 | -3.3 [-7.1, -0.5] | -4.6 [-7.2, -2.2] |
| scene model | 89 | 9.1 | [6.7, 11.9] | 0.4 | 16.1 | 38.6 | 27 | 52 | 76 | -2.7 [-5.7, +0.5] | -1.8 [-3.6, +0.1] |
| scene model, no name | 89 | 9.6 | [7.4, 12.6] | 0.4 | 16.5 | 41.0 | 29 | 51 | 74 | -2.3 [-5.3, +1.1] | -1.4 [-3.3, +0.5] |

Coverage / flag rule:
```
{
 "coverage_item": {
  "calibrated_q10_q90": {
   "n": 228,
   "cover": 0.8903508771929824,
   "below_lo": 0.05701754385964912,
   "above_hi": 0.05263157894736842,
   "median_width_log": 0.9371514417804109
  },
  "flagged_fraction_applied": 0.2149122807017544,
  "subsets": {
   "kind=leaf": {
    "n": 14,
    "cover": 0.7857142857142857,
    "below_lo": 0.21428571428571427,
    "above_hi": 0.0,
    "median_width_log": 1.1213321680566053
   },
   "kind=liquid": {
    "n": 18,
    "cover": 0.8888888888888888,
    "below_lo": 0.1111111111111111,
    "above_hi": 0.0,
    "median_width_log": 1.0038430198297688
   },
   "kind=pieces": {
    "n": 12,
    "cover": 0.8333333333333334,
    "below_lo": 0.0,
    "above_hi": 0.16666666666666666,
    "median_width_log": 0.6655622997938694
   },
   "kind=pile": {
    "n": 95,
    "cover": 0.9052631578947369,
    "below_lo": 0.042105263157894736,
    "above_hi": 0.05263157894736842,
    "median_width_log": 0.832114508480235
   },
   "kind=puree": {
    "n": 30,
    "cover": 0.9333333333333333,
    "below_lo": 0.06666666666666667,
    "above_hi": 0.0,
    "median_width_log": 1.1053935904648724
   },
   "kind=single": {
    "n": 30,
    "cover": 0.9333333333333333,
    "below_lo": 0.03333333333333333,
    "above_hi": 0.03333333333333333,
    "median_width_log": 0.9891819098434194
   },
   "kind=solid": {
    "n": 11,
    "cover": 0.7272727272727273,
    "below_lo": 0.09090909090909091,
    "above_hi": 0.18181818181818182,
    "median_width_log": 0.8297838303968061
   },
   "kind=topping": {
    "n": 18,
    "cover": 0.8888888888888888,
    "below_lo": 0.0,
    "above_hi": 0.1111111111111111,
    "median_width_log": 1.040556087016915
   }
  }
 },
 "frozen_flag_rule": {
  "threshold_log_width": 1.3591684738957566,
  "kept_fraction": 0.7850877192982456,
  "kept_n": 179,
  "kept_med_ape": 0.1700687620047503,
  "kept_bias": 0.004982875293173095,
  "kept_mean_ape": 0.24125854223820653,
  "kept_p90_ape": 0.460705643680375,
  "kept_f5": 0.1787709497206704,
  "kept_f10": 0.329608938547486,
  "kept_f20": 0.5921787709497207,
  "uncorrected_on_kept_med_ape": 0.22757787625917003
 },
 "coverage_class": {
  "n": 206,
  "cover": 0.8155339805825242,
  "below_lo": 0.10194174757281553,
  "above_hi": 0.0825242718446602,
  "median_width_log": 1.0849348028113237
 },
 "coverage_scene": {
  "n": 69,
  "cover": 0.855072463768116,
  "below_lo": 0.043478260869565216,
  "above_hi": 0.10144927536231885,
  "median_width_log": 0.6214477462220879
 }
}
```

Selective prediction (rank within this set):

| rule | coverage | n | learned median APE % on kept | mean APE % | run_meal on same kept |
|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 228 | 18.8 | 29.3 | 27.5 |
| calibrated interval width | 0.9 | 205 | 18.6 | 26.7 | 25.7 |
| calibrated interval width | 0.8 | 182 | 17.1 | 24.3 | 22.8 |
| calibrated interval width | 0.7 | 160 | 16.2 | 22.0 | 19.0 |
| calibrated interval width | 0.5 | 114 | 13.6 | 15.6 | 16.9 |
| oracle (true error) | 1.0 | 228 | 18.8 | 29.3 | 27.5 |
| oracle (true error) | 0.9 | 205 | 16.8 | 19.1 | 25.7 |
| oracle (true error) | 0.8 | 182 | 13.8 | 15.7 | 23.2 |
| oracle (true error) | 0.7 | 160 | 11.4 | 12.8 | 20.6 |
| oracle (true error) | 0.5 | 114 | 8.0 | 8.3 | 17.8 |
| random | 1.0 | 228 | 18.8 | 29.3 | 27.5 |
| random | 0.9 | 205 | 18.3 | 28.5 | 26.9 |
| random | 0.8 | 182 | 18.5 | 29.4 | 27.5 |
| random | 0.7 | 160 | 18.9 | 30.8 | 29.3 |
| random | 0.5 | 114 | 17.6 | 30.9 | 29.3 |

### fresh: model_sam__runmeal_sam

Counts: n_scenes = 89, n_kept_items = 250, n_scored_items = 245, n_orphan_items = 5, n_merged_items = 20, n_gt_scored = 266, unmatched_gt = {'matched': 265, 'no lifted points': 1}, n_classes_present = 225, n_classes_missing = 3


Per item, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 245 | 25.2 | [20.4, 31.9] | -11.1 | 106.1 | 137.9 | 12 | 20 | 42 |  |  |
| run_meal + learned | 245 | 17.2 | [14.2, 20.9] | 1.6 | 29.6 | 55.1 | 16 | 33 | 55 | -8.0 [-14.6, -3.0] | -76.5 [-119.3, -40.3] |
| learned, no name info | 245 | 23.9 | [19.8, 27.7] | -3.5 | 49.8 | 74.1 | 13 | 27 | 43 | -1.4 [-7.9, +3.6] | -56.3 [-91.9, -25.5] |
| run_meal, scene total set to GT (diagnostic) | 245 | 20.4 | [13.0, 26.1] | 0.0 | 103.0 | 149.5 | 27 | 38 | 49 | -4.8 [-12.0, +0.8] | -3.0 [-22.1, +12.7] |
| learned, scene total set to GT (diagnostic) | 245 | 11.6 | [10.0, 16.8] | 1.2 | 29.1 | 59.9 | 29 | 43 | 64 | -13.6 [-19.4, -7.9] | -77.0 [-118.6, -41.3] |

Per item, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 246 | 25.9 | [20.4, 32.5] | -11.2 | 106.0 | 137.8 | 12 | 20 | 41 |  |  |
| run_meal + learned | 246 | 17.2 | [14.4, 20.9] | 1.4 | 29.9 | 56.3 | 15 | 33 | 55 | -8.6 [-14.7, -3.0] | -76.2 [-119.1, -40.0] |
| learned, no name info | 246 | 23.9 | [20.0, 27.8] | -3.7 | 50.0 | 76.2 | 13 | 27 | 43 | -2.0 [-8.0, +3.7] | -56.1 [-91.5, -25.3] |
| run_meal, scene total set to GT (diagnostic) | 246 | 20.6 | [13.0, 26.4] | 0.0 | 103.0 | 148.4 | 27 | 38 | 49 | -5.3 [-12.0, +0.7] | -3.0 [-22.0, +12.6] |
| learned, scene total set to GT (diagnostic) | 246 | 11.7 | [10.1, 16.8] | 1.0 | 29.4 | 62.2 | 28 | 43 | 64 | -14.1 [-19.5, -7.9] | -76.7 [-118.2, -41.2] |

Subsets (median APE %; bias = median signed %):

| subset | n | run_meal | run_meal bias | learned | learned bias |
|---|---|---|---|---|---|
| bowl | 119 | 32.6 | -11.1 | 20.9 | 2.7 |
| isolated | 75 | 19.3 | 3.6 | 13.2 | -0.7 |
| kind=leaf | 14 | 1054.9 | 1054.9 | 22.0 | 22.0 |
| kind=liquid | 23 | 30.7 | -10.8 | 13.6 | 2.7 |
| kind=pieces | 13 | 20.0 | -3.5 | 11.3 | 5.7 |
| kind=pile | 99 | 21.0 | -7.2 | 17.4 | 1.9 |
| kind=puree | 38 | 25.6 | -16.3 | 18.2 | -4.2 |
| kind=single | 30 | 21.7 | -17.1 | 19.4 | 8.8 |
| kind=solid | 11 | 27.0 | -13.5 | 25.6 | -8.5 |
| kind=topping | 17 | 44.0 | 11.9 | 17.2 | 3.0 |
| merged (>=2 GT items) | 20 | 30.2 | -15.0 | 25.8 | 2.8 |
| plate | 126 | 22.1 | -10.7 | 15.5 | -2.7 |
| single GT item | 225 | 24.7 | -9.5 | 16.3 | 1.6 |
| size large | 82 | 15.7 | -13.1 | 11.1 | -7.2 |
| size mid | 81 | 23.2 | -10.8 | 17.4 | 3.6 |
| size small | 82 | 47.0 | 8.3 | 25.1 | 21.1 |
| stacked | 170 | 29.3 | -16.9 | 19.5 | 2.7 |

Per food class on the dish, classes present in the pipeline:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 225 | 27.0 | [19.5, 32.8] | -9.5 | 114.0 | 164.9 | 12 | 23 | 44 |  |  |
| sum of corrected items | 225 | 16.3 | [13.9, 20.6] | 1.2 | 29.8 | 57.5 | 17 | 35 | 55 | -10.7 [-16.3, -3.3] | -84.2 [-129.9, -45.0] |
| class model | 225 | 22.6 | [18.8, 25.2] | -2.0 | 38.3 | 84.9 | 16 | 27 | 45 | -4.4 [-9.0, +2.3] | -75.7 [-121.5, -36.7] |
| class model, no name | 225 | 22.7 | [18.4, 25.9] | -3.5 | 113.6 | 111.8 | 14 | 28 | 44 | -4.3 [-8.1, +1.7] | -0.4 [-6.4, +5.8] |

Per food class on the dish, all GT classes (missing = 100 % error):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 228 | 27.5 | [20.0, 33.4] | -11.0 | 113.8 | 164.5 | 12 | 22 | 43 |  |  |
| sum of corrected items | 228 | 16.4 | [13.9, 20.9] | 0.8 | 30.7 | 60.9 | 17 | 34 | 54 | -11.2 [-16.5, -3.4] | -83.1 [-128.3, -44.4] |
| class model | 228 | 22.9 | [19.3, 25.5] | -2.7 | 39.1 | 92.5 | 16 | 26 | 45 | -4.6 [-9.2, +2.2] | -74.7 [-119.9, -36.1] |
| class model, no name | 228 | 22.9 | [19.0, 26.8] | -3.7 | 113.5 | 109.6 | 14 | 27 | 44 | -4.7 [-8.3, +1.6] | -0.4 [-6.4, +5.7] |

Dish-total volume:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 89 | 11.4 | [8.9, 15.5] | -5.7 | 19.1 | 38.9 | 24 | 46 | 66 |  |  |
| sum of corrected items | 89 | 9.6 | [7.2, 13.5] | -3.9 | 14.4 | 30.4 | 31 | 52 | 76 | -1.8 [-5.9, +1.3] | -4.7 [-7.8, -2.0] |
| scene model | 89 | 10.4 | [7.8, 13.4] | 0.3 | 17.9 | 47.3 | 25 | 49 | 71 | -1.0 [-5.0, +1.3] | -1.2 [-3.1, +0.7] |
| scene model, no name | 89 | 10.5 | [7.8, 13.6] | -0.0 | 18.2 | 48.7 | 28 | 48 | 69 | -0.9 [-5.1, +2.2] | -0.9 [-3.0, +1.1] |

Coverage / flag rule:
```
{
 "coverage_item": {
  "calibrated_q10_q90": {
   "n": 225,
   "cover": 0.8622222222222222,
   "below_lo": 0.06666666666666667,
   "above_hi": 0.07111111111111111,
   "median_width_log": 0.9593234569698128
  },
  "flagged_fraction_applied": 0.21777777777777776,
  "subsets": {
   "kind=leaf": {
    "n": 14,
    "cover": 0.6428571428571429,
    "below_lo": 0.35714285714285715,
    "above_hi": 0.0,
    "median_width_log": 1.1765689038363198
   },
   "kind=liquid": {
    "n": 18,
    "cover": 0.8333333333333334,
    "below_lo": 0.1111111111111111,
    "above_hi": 0.05555555555555555,
    "median_width_log": 1.0496328573390181
   },
   "kind=pieces": {
    "n": 12,
    "cover": 0.9166666666666666,
    "below_lo": 0.0,
    "above_hi": 0.08333333333333333,
    "median_width_log": 0.6250528805087804
   },
   "kind=pile": {
    "n": 93,
    "cover": 0.8494623655913979,
    "below_lo": 0.06451612903225806,
    "above_hi": 0.08602150537634409,
    "median_width_log": 0.8712087381178888
   },
   "kind=puree": {
    "n": 30,
    "cover": 0.9666666666666667,
    "below_lo": 0.0,
    "above_hi": 0.03333333333333333,
    "median_width_log": 1.0467436658425684
   },
   "kind=single": {
    "n": 30,
    "cover": 0.9,
    "below_lo": 0.03333333333333333,
    "above_hi": 0.06666666666666667,
    "median_width_log": 1.0067248026445867
   },
   "kind=solid": {
    "n": 11,
    "cover": 0.7272727272727273,
    "below_lo": 0.09090909090909091,
    "above_hi": 0.18181818181818182,
    "median_width_log": 0.825177498963015
   },
   "kind=topping": {
    "n": 17,
    "cover": 0.9411764705882353,
    "below_lo": 0.0,
    "above_hi": 0.058823529411764705,
    "median_width_log": 1.0422148120088393
   }
  }
 },
 "frozen_flag_rule": {
  "threshold_log_width": 1.3591684738957566,
  "kept_fraction": 0.7822222222222223,
  "kept_n": 176,
  "kept_med_ape": 0.16386446921872339,
  "kept_bias": -0.0036445311954287907,
  "kept_mean_ape": 0.2355663563208247,
  "kept_p90_ape": 0.4557336969015995,
  "kept_f5": 0.13636363636363635,
  "kept_f10": 0.3125,
  "kept_f20": 0.5738636363636364,
  "uncorrected_on_kept_med_ape": 0.20711744855971387
 },
 "coverage_class": {
  "n": 205,
  "cover": 0.7853658536585366,
  "below_lo": 0.11707317073170732,
  "above_hi": 0.0975609756097561,
  "median_width_log": 1.1059830746147885
 },
 "coverage_scene": {
  "n": 69,
  "cover": 0.8115942028985508,
  "below_lo": 0.07246376811594203,
  "above_hi": 0.11594202898550725,
  "median_width_log": 0.6291489856927139
 }
}
```

Selective prediction (rank within this set):

| rule | coverage | n | learned median APE % on kept | mean APE % | run_meal on same kept |
|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 225 | 18.7 | 30.9 | 28.7 |
| calibrated interval width | 0.9 | 202 | 17.5 | 25.2 | 23.7 |
| calibrated interval width | 0.8 | 180 | 16.6 | 23.6 | 20.9 |
| calibrated interval width | 0.7 | 158 | 16.0 | 21.2 | 20.1 |
| calibrated interval width | 0.5 | 112 | 13.5 | 17.3 | 17.0 |
| oracle (true error) | 1.0 | 225 | 18.7 | 30.9 | 28.7 |
| oracle (true error) | 0.9 | 202 | 16.2 | 19.9 | 23.7 |
| oracle (true error) | 0.8 | 180 | 14.2 | 16.2 | 20.8 |
| oracle (true error) | 0.7 | 158 | 11.9 | 13.5 | 20.1 |
| oracle (true error) | 0.5 | 112 | 8.2 | 8.9 | 17.4 |
| random | 1.0 | 225 | 18.7 | 30.9 | 28.7 |
| random | 0.9 | 202 | 19.5 | 29.0 | 30.0 |
| random | 0.8 | 180 | 19.6 | 28.8 | 30.0 |
| random | 0.7 | 158 | 17.9 | 28.2 | 28.7 |
| random | 0.5 | 112 | 17.9 | 27.4 | 26.6 |

### v4novel: model_gt__runmeal_gt

Counts: n_scenes = 30, n_kept_items = 98, n_scored_items = 96, n_orphan_items = 2, n_merged_items = 5, n_gt_scored = 101, unmatched_gt = {'matched': 101}, n_classes_present = 83, n_classes_missing = 0


Per item, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 96 | 28.7 | [20.6, 44.3] | -9.2 | 145.3 | 341.9 | 8 | 21 | 36 |  |  |
| run_meal + learned | 96 | 15.0 | [12.2, 19.9] | -0.7 | 25.6 | 59.7 | 15 | 33 | 59 | -13.7 [-27.0, -6.6] | -119.7 [-191.0, -57.2] |
| learned, no name info | 96 | 19.3 | [12.9, 23.7] | -2.9 | 103.6 | 177.6 | 15 | 32 | 51 | -9.4 [-21.5, -3.0] | -41.7 [-69.9, -17.2] |
| run_meal, scene total set to GT (diagnostic) | 96 | 21.2 | [13.6, 35.6] | -1.1 | 167.3 | 337.4 | 20 | 30 | 49 | -7.5 [-17.3, +1.5] | +22.0 [-10.7, +59.1] |
| learned, scene total set to GT (diagnostic) | 96 | 12.5 | [7.3, 20.1] | 0.0 | 29.3 | 77.8 | 30 | 46 | 61 | -16.2 [-29.5, -8.6] | -116.0 [-183.5, -58.6] |

Per item, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 96 | 28.7 | [20.6, 44.3] | -9.2 | 145.3 | 341.9 | 8 | 21 | 36 |  |  |
| run_meal + learned | 96 | 15.0 | [12.2, 19.9] | -0.7 | 25.6 | 59.7 | 15 | 33 | 59 | -13.7 [-27.0, -6.6] | -119.7 [-191.0, -57.2] |
| learned, no name info | 96 | 19.3 | [12.9, 23.7] | -2.9 | 103.6 | 177.6 | 15 | 32 | 51 | -9.4 [-21.5, -3.0] | -41.7 [-69.9, -17.2] |
| run_meal, scene total set to GT (diagnostic) | 96 | 21.2 | [13.6, 35.6] | -1.1 | 167.3 | 337.4 | 20 | 30 | 49 | -7.5 [-17.3, +1.5] | +22.0 [-10.7, +59.1] |
| learned, scene total set to GT (diagnostic) | 96 | 12.5 | [7.3, 20.1] | 0.0 | 29.3 | 77.8 | 30 | 46 | 61 | -16.2 [-29.5, -8.6] | -116.0 [-183.5, -58.6] |

Subsets (median APE %; bias = median signed %):

| subset | n | run_meal | run_meal bias | learned | learned bias |
|---|---|---|---|---|---|
| bowl | 30 | 29.2 | -7.5 | 13.3 | 1.7 |
| isolated | 32 | 26.2 | 6.5 | 12.3 | 0.9 |
| kind=leaf | 10 | 1142.3 | 1142.3 | 13.9 | 11.5 |
| kind=pieces | 7 | 32.7 | -32.7 | 16.6 | -16.6 |
| kind=pile | 54 | 19.1 | -7.5 | 13.9 | -0.2 |
| kind=puree | 17 | 47.8 | -26.6 | 22.0 | -13.6 |
| merged (>=2 GT items) | 5 | 13.7 | 6.0 | 23.5 | 19.9 |
| plate | 66 | 28.7 | -11.9 | 15.6 | -0.8 |
| single GT item | 91 | 28.7 | -9.9 | 14.7 | -0.7 |
| size large | 32 | 25.5 | -12.5 | 13.9 | -6.2 |
| size mid | 25 | 28.2 | -25.7 | 22.0 | -10.5 |
| size small | 39 | 29.1 | 13.7 | 13.9 | 7.0 |
| stacked | 64 | 28.9 | -19.9 | 16.2 | -1.5 |

Per food class on the dish, classes present in the pipeline:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 83 | 28.9 | [20.6, 49.0] | -7.2 | 163.8 | 527.3 | 7 | 22 | 37 |  |  |
| sum of corrected items | 83 | 14.0 | [11.6, 19.8] | 1.6 | 26.6 | 60.3 | 18 | 34 | 63 | -14.9 [-33.3, -6.9] | -137.2 [-213.8, -65.9] |
| class model | 83 | 18.7 | [12.5, 26.6] | -0.6 | 30.8 | 73.8 | 16 | 28 | 52 | -10.2 [-27.5, -1.4] | -133.0 [-210.4, -61.5] |
| class model, no name | 83 | 25.7 | [18.5, 36.3] | -0.6 | 173.7 | 545.5 | 12 | 22 | 41 | -3.2 [-16.4, +3.3] | +9.8 [-3.9, +24.4] |

Per food class on the dish, all GT classes (missing = 100 % error):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 83 | 28.9 | [20.6, 49.0] | -7.2 | 163.8 | 527.3 | 7 | 22 | 37 |  |  |
| sum of corrected items | 83 | 14.0 | [11.6, 19.8] | 1.6 | 26.6 | 60.3 | 18 | 34 | 63 | -14.9 [-33.3, -6.9] | -137.2 [-213.8, -65.9] |
| class model | 83 | 18.7 | [12.5, 26.6] | -0.6 | 30.8 | 73.8 | 16 | 28 | 52 | -10.2 [-27.5, -1.4] | -133.0 [-210.4, -61.5] |
| class model, no name | 83 | 25.7 | [18.5, 36.3] | -0.6 | 173.7 | 545.5 | 12 | 22 | 41 | -3.2 [-16.4, +3.3] | +9.8 [-3.9, +24.4] |

Dish-total volume:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 30 | 15.0 | [11.9, 24.9] | -7.4 | 21.5 | 49.0 | 13 | 27 | 57 |  |  |
| sum of corrected items | 30 | 12.8 | [8.2, 19.4] | -3.9 | 17.5 | 45.8 | 17 | 40 | 70 | -2.2 [-11.4, +2.5] | -4.0 [-7.8, -0.6] |
| scene model | 30 | 12.1 | [7.1, 22.6] | -1.9 | 19.0 | 38.1 | 17 | 40 | 60 | -2.9 [-9.7, +4.9] | -2.5 [-6.3, +1.3] |
| scene model, no name | 30 | 10.1 | [6.2, 22.7] | -1.1 | 19.1 | 46.6 | 27 | 43 | 67 | -4.9 [-9.9, +2.7] | -2.4 [-5.6, +1.0] |

Coverage / flag rule:
```
{
 "coverage_item": {
  "calibrated_q10_q90": {
   "n": 90,
   "cover": 0.8111111111111111,
   "below_lo": 0.08888888888888889,
   "above_hi": 0.1,
   "median_width_log": 0.8421617381144402
  },
  "flagged_fraction_applied": 0.13333333333333333,
  "subsets": {
   "kind=leaf": {
    "n": 10,
    "cover": 0.8,
    "below_lo": 0.2,
    "above_hi": 0.0,
    "median_width_log": 1.0892519024694232
   },
   "kind=pile": {
    "n": 52,
    "cover": 0.8846153846153846,
    "below_lo": 0.038461538461538464,
    "above_hi": 0.07692307692307693,
    "median_width_log": 0.7976070967535318
   },
   "kind=puree": {
    "n": 13,
    "cover": 0.6923076923076923,
    "below_lo": 0.15384615384615385,
    "above_hi": 0.15384615384615385,
    "median_width_log": 0.9251752769846778
   }
  }
 },
 "frozen_flag_rule": {
  "threshold_log_width": 1.2860542248936533,
  "kept_fraction": 0.8666666666666667,
  "kept_n": 78,
  "kept_med_ape": 0.1469707868102254,
  "kept_bias": 0.032546170618460546,
  "kept_mean_ape": 0.2235902766963146,
  "kept_p90_ape": 0.526439909049678,
  "kept_f5": 0.1282051282051282,
  "kept_f10": 0.3333333333333333,
  "kept_f20": 0.6153846153846154,
  "uncorrected_on_kept_med_ape": 0.25050409771979554
 },
 "coverage_class": {
  "n": 77,
  "cover": 0.7532467532467533,
  "below_lo": 0.09090909090909091,
  "above_hi": 0.15584415584415584,
  "median_width_log": 0.9360500784948373
 },
 "coverage_scene": {
  "n": 24,
  "cover": 0.6666666666666666,
  "below_lo": 0.16666666666666666,
  "above_hi": 0.16666666666666666,
  "median_width_log": 0.5894459562827568
 }
}
```

Selective prediction (rank within this set):

| rule | coverage | n | learned median APE % on kept | mean APE % | run_meal on same kept |
|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 90 | 15.6 | 26.6 | 29.8 |
| calibrated interval width | 0.9 | 81 | 15.3 | 24.4 | 28.2 |
| calibrated interval width | 0.8 | 72 | 14.3 | 21.0 | 23.5 |
| calibrated interval width | 0.7 | 63 | 13.9 | 20.3 | 20.7 |
| calibrated interval width | 0.5 | 45 | 11.0 | 16.1 | 18.7 |
| oracle (true error) | 1.0 | 90 | 15.6 | 26.6 | 29.8 |
| oracle (true error) | 0.9 | 81 | 13.9 | 19.0 | 28.2 |
| oracle (true error) | 0.8 | 72 | 12.3 | 14.8 | 23.5 |
| oracle (true error) | 0.7 | 63 | 11.0 | 11.5 | 23.2 |
| oracle (true error) | 0.5 | 45 | 6.8 | 7.8 | 20.2 |
| random | 1.0 | 90 | 15.6 | 26.6 | 29.8 |
| random | 0.9 | 81 | 16.2 | 26.0 | 32.2 |
| random | 0.8 | 72 | 16.4 | 27.3 | 36.1 |
| random | 0.7 | 63 | 15.4 | 27.0 | 32.7 |
| random | 0.5 | 45 | 15.3 | 24.8 | 30.1 |

### v4novel: model_gt__runmeal_sam

Counts: n_scenes = 30, n_kept_items = 98, n_scored_items = 96, n_orphan_items = 2, n_merged_items = 5, n_gt_scored = 101, unmatched_gt = {'matched': 101}, n_classes_present = 83, n_classes_missing = 0


Per item, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 96 | 27.4 | [19.1, 49.3] | -7.0 | 155.8 | 403.1 | 10 | 19 | 42 |  |  |
| run_meal + learned | 96 | 19.4 | [15.7, 24.2] | 3.5 | 28.6 | 56.6 | 12 | 23 | 51 | -8.0 [-27.2, +0.4] | -127.2 [-201.7, -62.4] |
| learned, no name info | 96 | 23.4 | [15.3, 31.3] | 1.4 | 111.1 | 200.9 | 15 | 26 | 46 | -3.9 [-21.1, +2.5] | -44.7 [-74.7, -20.5] |
| run_meal, scene total set to GT (diagnostic) | 96 | 27.6 | [15.7, 36.5] | -0.4 | 174.7 | 337.3 | 17 | 29 | 43 | +0.2 [-16.3, +7.0] | +18.9 [-13.9, +55.1] |
| learned, scene total set to GT (diagnostic) | 96 | 13.0 | [8.2, 23.8] | 0.0 | 29.9 | 70.4 | 23 | 43 | 60 | -14.4 [-32.8, -5.0] | -125.9 [-196.6, -66.4] |

Per item, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 96 | 27.4 | [19.1, 49.3] | -7.0 | 155.8 | 403.1 | 10 | 19 | 42 |  |  |
| run_meal + learned | 96 | 19.4 | [15.7, 24.2] | 3.5 | 28.6 | 56.6 | 12 | 23 | 51 | -8.0 [-27.2, +0.4] | -127.2 [-201.7, -62.4] |
| learned, no name info | 96 | 23.4 | [15.3, 31.3] | 1.4 | 111.1 | 200.9 | 15 | 26 | 46 | -3.9 [-21.1, +2.5] | -44.7 [-74.7, -20.5] |
| run_meal, scene total set to GT (diagnostic) | 96 | 27.6 | [15.7, 36.5] | -0.4 | 174.7 | 337.3 | 17 | 29 | 43 | +0.2 [-16.3, +7.0] | +18.9 [-13.9, +55.1] |
| learned, scene total set to GT (diagnostic) | 96 | 13.0 | [8.2, 23.8] | 0.0 | 29.9 | 70.4 | 23 | 43 | 60 | -14.4 [-32.8, -5.0] | -125.9 [-196.6, -66.4] |

Subsets (median APE %; bias = median signed %):

| subset | n | run_meal | run_meal bias | learned | learned bias |
|---|---|---|---|---|---|
| bowl | 30 | 28.3 | -8.8 | 19.4 | 7.7 |
| isolated | 32 | 26.8 | 9.7 | 17.7 | 1.9 |
| kind=leaf | 10 | 1160.8 | 1160.8 | 17.5 | 16.4 |
| kind=pieces | 7 | 30.3 | -30.3 | 24.4 | -24.4 |
| kind=pile | 54 | 16.8 | -5.5 | 17.2 | 8.3 |
| kind=puree | 17 | 46.6 | -27.1 | 21.6 | -17.0 |
| merged (>=2 GT items) | 5 | 14.8 | 5.5 | 23.7 | 21.1 |
| plate | 66 | 26.8 | -5.5 | 19.8 | 2.6 |
| single GT item | 91 | 27.6 | -7.3 | 18.4 | 2.1 |
| size large | 32 | 24.9 | -13.2 | 21.5 | -6.2 |
| size mid | 25 | 20.6 | -14.7 | 21.1 | 0.7 |
| size small | 39 | 30.9 | 13.9 | 17.3 | 11.3 |
| stacked | 64 | 28.3 | -14.5 | 21.0 | 4.1 |

Per food class on the dish, classes present in the pipeline:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 83 | 30.3 | [19.2, 52.2] | -6.6 | 175.9 | 692.6 | 8 | 23 | 41 |  |  |
| sum of corrected items | 83 | 21.1 | [16.3, 25.3] | 3.9 | 29.4 | 60.8 | 12 | 25 | 48 | -9.3 [-30.4, +1.3] | -146.5 [-225.8, -73.3] |
| class model | 83 | 21.9 | [15.6, 33.1] | 2.9 | 33.8 | 70.8 | 12 | 25 | 47 | -8.5 [-27.0, +1.3] | -142.1 [-221.7, -68.4] |
| class model, no name | 83 | 29.5 | [16.6, 44.3] | 1.6 | 183.3 | 604.5 | 8 | 19 | 42 | -0.8 [-13.1, +12.3] | +7.5 [-9.6, +22.8] |

Per food class on the dish, all GT classes (missing = 100 % error):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 83 | 30.3 | [19.2, 52.2] | -6.6 | 175.9 | 692.6 | 8 | 23 | 41 |  |  |
| sum of corrected items | 83 | 21.1 | [16.3, 25.3] | 3.9 | 29.4 | 60.8 | 12 | 25 | 48 | -9.3 [-30.4, +1.3] | -146.5 [-225.8, -73.3] |
| class model | 83 | 21.9 | [15.6, 33.1] | 2.9 | 33.8 | 70.8 | 12 | 25 | 47 | -8.5 [-27.0, +1.3] | -142.1 [-221.7, -68.4] |
| class model, no name | 83 | 29.5 | [16.6, 44.3] | 1.6 | 183.3 | 604.5 | 8 | 19 | 42 | -0.8 [-13.1, +12.3] | +7.5 [-9.6, +22.8] |

Dish-total volume:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 30 | 16.6 | [12.6, 24.8] | -5.8 | 23.5 | 55.8 | 13 | 20 | 60 |  |  |
| sum of corrected items | 30 | 16.9 | [9.7, 23.7] | -4.2 | 19.6 | 42.2 | 20 | 33 | 57 | +0.3 [-7.3, +5.4] | -3.9 [-9.0, +0.5] |
| scene model | 30 | 18.2 | [7.9, 27.3] | 0.1 | 21.9 | 46.1 | 23 | 37 | 53 | +1.6 [-6.8, +9.6] | -1.6 [-5.6, +2.4] |
| scene model, no name | 30 | 16.2 | [8.7, 24.9] | 3.2 | 22.4 | 51.0 | 23 | 37 | 53 | -0.4 [-7.2, +5.5] | -1.1 [-4.7, +2.4] |

Coverage / flag rule:
```
{
 "coverage_item": {
  "calibrated_q10_q90": {
   "n": 90,
   "cover": 0.7666666666666667,
   "below_lo": 0.13333333333333333,
   "above_hi": 0.1,
   "median_width_log": 0.7878057677896521
  },
  "flagged_fraction_applied": 0.16666666666666666,
  "subsets": {
   "kind=leaf": {
    "n": 10,
    "cover": 0.8,
    "below_lo": 0.2,
    "above_hi": 0.0,
    "median_width_log": 1.0369759299368368
   },
   "kind=pile": {
    "n": 52,
    "cover": 0.8269230769230769,
    "below_lo": 0.09615384615384616,
    "above_hi": 0.07692307692307693,
    "median_width_log": 0.7503996428262701
   },
   "kind=puree": {
    "n": 13,
    "cover": 0.7692307692307693,
    "below_lo": 0.15384615384615385,
    "above_hi": 0.07692307692307693,
    "median_width_log": 0.9491683710348878
   }
  }
 },
 "frozen_flag_rule": {
  "threshold_log_width": 1.2860542248936533,
  "kept_fraction": 0.8333333333333334,
  "kept_n": 75,
  "kept_med_ape": 0.17952370762005287,
  "kept_bias": 0.07313338243807199,
  "kept_mean_ape": 0.24636180301362282,
  "kept_p90_ape": 0.533128134277808,
  "kept_f5": 0.14666666666666667,
  "kept_f10": 0.24,
  "kept_f20": 0.5466666666666666,
  "uncorrected_on_kept_med_ape": 0.2266503318946217
 },
 "coverage_class": {
  "n": 77,
  "cover": 0.7532467532467533,
  "below_lo": 0.11688311688311688,
  "above_hi": 0.12987012987012986,
  "median_width_log": 1.022708824544242
 },
 "coverage_scene": {
  "n": 24,
  "cover": 0.6666666666666666,
  "below_lo": 0.16666666666666666,
  "above_hi": 0.16666666666666666,
  "median_width_log": 0.5762248528173609
 }
}
```

Selective prediction (rank within this set):

| rule | coverage | n | learned median APE % on kept | mean APE % | run_meal on same kept |
|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 90 | 21.0 | 29.6 | 29.3 |
| calibrated interval width | 0.9 | 81 | 18.4 | 26.2 | 23.8 |
| calibrated interval width | 0.8 | 72 | 17.6 | 24.1 | 21.5 |
| calibrated interval width | 0.7 | 63 | 16.3 | 21.3 | 19.1 |
| calibrated interval width | 0.5 | 45 | 14.4 | 18.8 | 17.9 |
| oracle (true error) | 1.0 | 90 | 21.0 | 29.6 | 29.3 |
| oracle (true error) | 0.9 | 81 | 18.4 | 21.7 | 23.8 |
| oracle (true error) | 0.8 | 72 | 16.7 | 17.5 | 20.7 |
| oracle (true error) | 0.7 | 63 | 14.4 | 15.0 | 18.2 |
| oracle (true error) | 0.5 | 45 | 11.2 | 10.7 | 17.3 |
| random | 1.0 | 90 | 21.0 | 29.6 | 29.3 |
| random | 0.9 | 81 | 21.0 | 30.3 | 28.3 |
| random | 0.8 | 72 | 21.0 | 31.1 | 29.3 |
| random | 0.7 | 63 | 21.1 | 31.9 | 30.9 |
| random | 0.5 | 45 | 19.2 | 32.7 | 28.3 |

### v4novel: model_sam__runmeal_gt

Counts: n_scenes = 30, n_kept_items = 98, n_scored_items = 96, n_orphan_items = 2, n_merged_items = 5, n_gt_scored = 101, unmatched_gt = {'matched': 101}, n_classes_present = 83, n_classes_missing = 0


Per item, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 96 | 28.7 | [20.6, 44.3] | -9.2 | 145.3 | 341.9 | 8 | 21 | 36 |  |  |
| run_meal + learned | 96 | 16.1 | [10.8, 21.7] | -0.5 | 23.9 | 58.4 | 25 | 39 | 59 | -12.7 [-25.2, -5.6] | -121.3 [-193.1, -58.8] |
| learned, no name info | 96 | 20.6 | [13.6, 36.6] | -1.8 | 53.1 | 96.6 | 16 | 29 | 50 | -8.1 [-14.9, +3.8] | -92.1 [-149.2, -43.4] |
| run_meal, scene total set to GT (diagnostic) | 96 | 21.2 | [13.6, 35.6] | -1.1 | 167.3 | 337.4 | 20 | 30 | 49 | -7.5 [-17.3, +1.5] | +22.0 [-10.7, +59.1] |
| learned, scene total set to GT (diagnostic) | 96 | 12.4 | [6.8, 20.1] | 0.0 | 26.8 | 72.3 | 32 | 44 | 64 | -16.4 [-27.6, -9.2] | -118.5 [-186.3, -60.8] |

Per item, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 96 | 28.7 | [20.6, 44.3] | -9.2 | 145.3 | 341.9 | 8 | 21 | 36 |  |  |
| run_meal + learned | 96 | 16.1 | [10.8, 21.7] | -0.5 | 23.9 | 58.4 | 25 | 39 | 59 | -12.7 [-25.2, -5.6] | -121.3 [-193.1, -58.8] |
| learned, no name info | 96 | 20.6 | [13.6, 36.6] | -1.8 | 53.1 | 96.6 | 16 | 29 | 50 | -8.1 [-14.9, +3.8] | -92.1 [-149.2, -43.4] |
| run_meal, scene total set to GT (diagnostic) | 96 | 21.2 | [13.6, 35.6] | -1.1 | 167.3 | 337.4 | 20 | 30 | 49 | -7.5 [-17.3, +1.5] | +22.0 [-10.7, +59.1] |
| learned, scene total set to GT (diagnostic) | 96 | 12.4 | [6.8, 20.1] | 0.0 | 26.8 | 72.3 | 32 | 44 | 64 | -16.4 [-27.6, -9.2] | -118.5 [-186.3, -60.8] |

Subsets (median APE %; bias = median signed %):

| subset | n | run_meal | run_meal bias | learned | learned bias |
|---|---|---|---|---|---|
| bowl | 30 | 29.2 | -7.5 | 18.1 | -3.9 |
| isolated | 32 | 26.2 | 6.5 | 10.8 | -0.1 |
| kind=leaf | 10 | 1142.3 | 1142.3 | 13.1 | 6.3 |
| kind=pieces | 7 | 32.7 | -32.7 | 22.8 | -22.8 |
| kind=pile | 54 | 19.1 | -7.5 | 13.7 | 0.4 |
| kind=puree | 17 | 47.8 | -26.6 | 24.0 | -8.4 |
| merged (>=2 GT items) | 5 | 13.7 | 6.0 | 35.6 | 14.9 |
| plate | 66 | 28.7 | -11.9 | 13.9 | 0.1 |
| single GT item | 91 | 28.7 | -9.9 | 15.8 | -1.3 |
| size large | 32 | 25.5 | -12.5 | 9.8 | -4.6 |
| size mid | 25 | 28.2 | -25.7 | 19.7 | -2.3 |
| size small | 39 | 29.1 | 13.7 | 14.2 | 7.0 |
| stacked | 64 | 28.9 | -19.9 | 18.5 | -0.8 |

Per food class on the dish, classes present in the pipeline:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 83 | 28.9 | [20.6, 49.0] | -7.2 | 163.8 | 527.3 | 7 | 22 | 37 |  |  |
| sum of corrected items | 83 | 14.9 | [9.2, 22.2] | 0.8 | 25.0 | 58.9 | 22 | 40 | 60 | -14.0 [-31.2, -6.2] | -138.8 [-215.7, -68.0] |
| class model | 83 | 20.0 | [15.0, 27.1] | -0.5 | 32.1 | 70.1 | 18 | 27 | 49 | -8.9 [-25.7, -1.5] | -131.8 [-208.1, -61.2] |
| class model, no name | 83 | 26.0 | [18.8, 39.2] | -1.0 | 173.4 | 543.9 | 16 | 28 | 40 | -2.9 [-15.6, +3.8] | +9.6 [-5.3, +25.7] |

Per food class on the dish, all GT classes (missing = 100 % error):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 83 | 28.9 | [20.6, 49.0] | -7.2 | 163.8 | 527.3 | 7 | 22 | 37 |  |  |
| sum of corrected items | 83 | 14.9 | [9.2, 22.2] | 0.8 | 25.0 | 58.9 | 22 | 40 | 60 | -14.0 [-31.2, -6.2] | -138.8 [-215.7, -68.0] |
| class model | 83 | 20.0 | [15.0, 27.1] | -0.5 | 32.1 | 70.1 | 18 | 27 | 49 | -8.9 [-25.7, -1.5] | -131.8 [-208.1, -61.2] |
| class model, no name | 83 | 26.0 | [18.8, 39.2] | -1.0 | 173.4 | 543.9 | 16 | 28 | 40 | -2.9 [-15.6, +3.8] | +9.6 [-5.3, +25.7] |

Dish-total volume:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 30 | 15.0 | [11.9, 24.9] | -7.4 | 21.5 | 49.0 | 13 | 27 | 57 |  |  |
| sum of corrected items | 30 | 13.5 | [7.7, 17.9] | -2.4 | 16.5 | 38.0 | 17 | 40 | 67 | -1.5 [-11.2, +2.0] | -5.0 [-9.1, -1.2] |
| scene model | 30 | 13.0 | [7.0, 25.1] | -0.5 | 20.0 | 43.7 | 23 | 43 | 57 | -2.0 [-9.3, +6.3] | -1.5 [-4.6, +1.8] |
| scene model, no name | 30 | 12.1 | [6.9, 23.2] | -0.8 | 19.3 | 48.3 | 27 | 43 | 67 | -2.9 [-9.6, +3.5] | -2.2 [-5.3, +1.0] |

Coverage / flag rule:
```
{
 "coverage_item": {
  "calibrated_q10_q90": {
   "n": 90,
   "cover": 0.8111111111111111,
   "below_lo": 0.08888888888888889,
   "above_hi": 0.1,
   "median_width_log": 0.877194463771982
  },
  "flagged_fraction_applied": 0.18888888888888888,
  "subsets": {
   "kind=leaf": {
    "n": 10,
    "cover": 0.8,
    "below_lo": 0.2,
    "above_hi": 0.0,
    "median_width_log": 1.0585116519048845
   },
   "kind=pile": {
    "n": 52,
    "cover": 0.8653846153846154,
    "below_lo": 0.057692307692307696,
    "above_hi": 0.07692307692307693,
    "median_width_log": 0.7915468087760575
   },
   "kind=puree": {
    "n": 13,
    "cover": 0.7692307692307693,
    "below_lo": 0.07692307692307693,
    "above_hi": 0.15384615384615385,
    "median_width_log": 1.1124936796937428
   }
  }
 },
 "frozen_flag_rule": {
  "threshold_log_width": 1.3591684738957566,
  "kept_fraction": 0.8111111111111111,
  "kept_n": 73,
  "kept_med_ape": 0.14898472320367584,
  "kept_bias": 0.004317545585716287,
  "kept_mean_ape": 0.20931489056280134,
  "kept_p90_ape": 0.47948892218101974,
  "kept_f5": 0.273972602739726,
  "kept_f10": 0.410958904109589,
  "kept_f20": 0.6301369863013698,
  "uncorrected_on_kept_med_ape": 0.23657717688284163
 },
 "coverage_class": {
  "n": 77,
  "cover": 0.7662337662337663,
  "below_lo": 0.09090909090909091,
  "above_hi": 0.14285714285714285,
  "median_width_log": 1.0412826332337484
 },
 "coverage_scene": {
  "n": 24,
  "cover": 0.75,
  "below_lo": 0.125,
  "above_hi": 0.125,
  "median_width_log": 0.6260743552110731
 }
}
```

Selective prediction (rank within this set):

| rule | coverage | n | learned median APE % on kept | mean APE % | run_meal on same kept |
|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 90 | 17.2 | 24.9 | 29.8 |
| calibrated interval width | 0.9 | 81 | 16.3 | 22.6 | 28.7 |
| calibrated interval width | 0.8 | 72 | 15.4 | 21.2 | 23.5 |
| calibrated interval width | 0.7 | 63 | 14.9 | 20.6 | 22.5 |
| calibrated interval width | 0.5 | 45 | 11.2 | 14.2 | 14.7 |
| oracle (true error) | 1.0 | 90 | 17.2 | 24.9 | 29.8 |
| oracle (true error) | 0.9 | 81 | 14.9 | 19.0 | 28.2 |
| oracle (true error) | 0.8 | 72 | 11.6 | 14.5 | 23.5 |
| oracle (true error) | 0.7 | 63 | 8.6 | 11.0 | 23.4 |
| oracle (true error) | 0.5 | 45 | 5.2 | 6.6 | 20.2 |
| random | 1.0 | 90 | 17.2 | 24.9 | 29.8 |
| random | 0.9 | 81 | 18.1 | 25.1 | 32.2 |
| random | 0.8 | 72 | 18.8 | 25.7 | 36.1 |
| random | 0.7 | 63 | 18.0 | 24.6 | 32.7 |
| random | 0.5 | 45 | 18.0 | 22.3 | 30.1 |

### v4novel: model_sam__runmeal_sam

Counts: n_scenes = 30, n_kept_items = 98, n_scored_items = 96, n_orphan_items = 2, n_merged_items = 5, n_gt_scored = 101, unmatched_gt = {'matched': 101}, n_classes_present = 83, n_classes_missing = 0


Per item, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 96 | 27.4 | [19.1, 49.3] | -7.0 | 155.8 | 403.1 | 10 | 19 | 42 |  |  |
| run_meal + learned | 96 | 17.1 | [14.5, 19.0] | 0.0 | 25.9 | 54.8 | 15 | 27 | 60 | -10.3 [-30.8, -2.5] | -129.9 [-204.5, -65.6] |
| learned, no name info | 96 | 28.0 | [18.7, 37.6] | 1.9 | 54.4 | 86.3 | 15 | 24 | 43 | +0.7 [-16.3, +8.5] | -101.4 [-163.0, -49.8] |
| run_meal, scene total set to GT (diagnostic) | 96 | 27.6 | [15.7, 36.5] | -0.4 | 174.7 | 337.3 | 17 | 29 | 43 | +0.2 [-16.3, +7.0] | +18.9 [-13.9, +55.1] |
| learned, scene total set to GT (diagnostic) | 96 | 14.8 | [9.6, 22.2] | 0.0 | 27.6 | 71.9 | 23 | 39 | 60 | -12.6 [-31.4, -4.1] | -128.2 [-200.1, -67.9] |

Per item, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 96 | 27.4 | [19.1, 49.3] | -7.0 | 155.8 | 403.1 | 10 | 19 | 42 |  |  |
| run_meal + learned | 96 | 17.1 | [14.5, 19.0] | 0.0 | 25.9 | 54.8 | 15 | 27 | 60 | -10.3 [-30.8, -2.5] | -129.9 [-204.5, -65.6] |
| learned, no name info | 96 | 28.0 | [18.7, 37.6] | 1.9 | 54.4 | 86.3 | 15 | 24 | 43 | +0.7 [-16.3, +8.5] | -101.4 [-163.0, -49.8] |
| run_meal, scene total set to GT (diagnostic) | 96 | 27.6 | [15.7, 36.5] | -0.4 | 174.7 | 337.3 | 17 | 29 | 43 | +0.2 [-16.3, +7.0] | +18.9 [-13.9, +55.1] |
| learned, scene total set to GT (diagnostic) | 96 | 14.8 | [9.6, 22.2] | 0.0 | 27.6 | 71.9 | 23 | 39 | 60 | -12.6 [-31.4, -4.1] | -128.2 [-200.1, -67.9] |

Subsets (median APE %; bias = median signed %):

| subset | n | run_meal | run_meal bias | learned | learned bias |
|---|---|---|---|---|---|
| bowl | 30 | 28.3 | -8.8 | 16.7 | 0.3 |
| isolated | 32 | 26.8 | 9.7 | 16.5 | 3.6 |
| kind=leaf | 10 | 1160.8 | 1160.8 | 13.7 | 12.2 |
| kind=pieces | 7 | 30.3 | -30.3 | 31.0 | -31.0 |
| kind=pile | 54 | 16.8 | -5.5 | 15.9 | 1.0 |
| kind=puree | 17 | 46.6 | -27.1 | 17.2 | -16.2 |
| merged (>=2 GT items) | 5 | 14.8 | 5.5 | 36.5 | 12.5 |
| plate | 66 | 26.8 | -5.5 | 17.2 | 0.0 |
| single GT item | 91 | 27.6 | -7.3 | 16.9 | -0.1 |
| size large | 32 | 24.9 | -13.2 | 16.2 | -9.6 |
| size mid | 25 | 20.6 | -14.7 | 20.7 | -0.7 |
| size small | 39 | 30.9 | 13.9 | 15.6 | 9.0 |
| stacked | 64 | 28.3 | -14.5 | 18.3 | -1.3 |

Per food class on the dish, classes present in the pipeline:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 83 | 30.3 | [19.2, 52.2] | -6.6 | 175.9 | 692.6 | 8 | 23 | 41 |  |  |
| sum of corrected items | 83 | 17.2 | [14.1, 22.4] | 1.0 | 26.8 | 56.8 | 11 | 25 | 57 | -13.2 [-33.2, -2.1] | -149.1 [-228.2, -76.9] |
| class model | 83 | 21.8 | [16.5, 31.7] | 1.7 | 35.1 | 73.4 | 10 | 22 | 48 | -8.5 [-26.8, +1.4] | -140.8 [-219.2, -68.0] |
| class model, no name | 83 | 27.1 | [17.1, 45.0] | 0.7 | 185.9 | 672.8 | 12 | 22 | 42 | -3.2 [-17.3, +8.4] | +10.1 [-6.6, +27.1] |

Per food class on the dish, all GT classes (missing = 100 % error):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 83 | 30.3 | [19.2, 52.2] | -6.6 | 175.9 | 692.6 | 8 | 23 | 41 |  |  |
| sum of corrected items | 83 | 17.2 | [14.1, 22.4] | 1.0 | 26.8 | 56.8 | 11 | 25 | 57 | -13.2 [-33.2, -2.1] | -149.1 [-228.2, -76.9] |
| class model | 83 | 21.8 | [16.5, 31.7] | 1.7 | 35.1 | 73.4 | 10 | 22 | 48 | -8.5 [-26.8, +1.4] | -140.8 [-219.2, -68.0] |
| class model, no name | 83 | 27.1 | [17.1, 45.0] | 0.7 | 185.9 | 672.8 | 12 | 22 | 42 | -3.2 [-17.3, +8.4] | +10.1 [-6.6, +27.1] |

Dish-total volume:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 30 | 16.6 | [12.6, 24.8] | -5.8 | 23.5 | 55.8 | 13 | 20 | 60 |  |  |
| sum of corrected items | 30 | 16.8 | [10.5, 19.0] | -5.7 | 19.0 | 40.2 | 10 | 30 | 67 | +0.2 [-8.1, +3.3] | -4.5 [-8.3, -1.1] |
| scene model | 30 | 19.8 | [8.3, 28.0] | 2.6 | 23.3 | 52.9 | 20 | 37 | 50 | +3.2 [-6.8, +8.7] | -0.3 [-3.7, +3.2] |
| scene model, no name | 30 | 17.2 | [7.8, 26.4] | 1.5 | 22.6 | 53.0 | 23 | 40 | 57 | +0.6 [-7.0, +5.8] | -0.9 [-4.3, +2.6] |

Coverage / flag rule:
```
{
 "coverage_item": {
  "calibrated_q10_q90": {
   "n": 90,
   "cover": 0.7888888888888889,
   "below_lo": 0.1111111111111111,
   "above_hi": 0.1,
   "median_width_log": 0.8713991525795399
  },
  "flagged_fraction_applied": 0.17777777777777778,
  "subsets": {
   "kind=leaf": {
    "n": 10,
    "cover": 0.8,
    "below_lo": 0.2,
    "above_hi": 0.0,
    "median_width_log": 1.0851872960483742
   },
   "kind=pile": {
    "n": 52,
    "cover": 0.8461538461538461,
    "below_lo": 0.057692307692307696,
    "above_hi": 0.09615384615384616,
    "median_width_log": 0.7838905359087309
   },
   "kind=puree": {
    "n": 13,
    "cover": 0.7692307692307693,
    "below_lo": 0.15384615384615385,
    "above_hi": 0.07692307692307693,
    "median_width_log": 1.0254441896002902
   }
  }
 },
 "frozen_flag_rule": {
  "threshold_log_width": 1.3591684738957566,
  "kept_fraction": 0.8222222222222222,
  "kept_n": 74,
  "kept_med_ape": 0.16590502391854312,
  "kept_bias": 0.013544044860149373,
  "kept_mean_ape": 0.23006971479251126,
  "kept_p90_ape": 0.495482333055511,
  "kept_f5": 0.17567567567567569,
  "kept_f10": 0.2972972972972973,
  "kept_f20": 0.6351351351351351,
  "uncorrected_on_kept_med_ape": 0.22412206993274875
 },
 "coverage_class": {
  "n": 77,
  "cover": 0.7532467532467533,
  "below_lo": 0.1038961038961039,
  "above_hi": 0.14285714285714285,
  "median_width_log": 1.084008123479968
 },
 "coverage_scene": {
  "n": 24,
  "cover": 0.75,
  "below_lo": 0.125,
  "above_hi": 0.125,
  "median_width_log": 0.6235169092392466
 }
}
```

Selective prediction (rank within this set):

| rule | coverage | n | learned median APE % on kept | mean APE % | run_meal on same kept |
|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 90 | 17.5 | 26.8 | 29.3 |
| calibrated interval width | 0.9 | 81 | 16.3 | 23.3 | 26.5 |
| calibrated interval width | 0.8 | 72 | 16.6 | 22.6 | 21.5 |
| calibrated interval width | 0.7 | 63 | 16.3 | 20.0 | 18.2 |
| calibrated interval width | 0.5 | 45 | 15.4 | 19.4 | 18.0 |
| oracle (true error) | 1.0 | 90 | 17.5 | 26.8 | 29.3 |
| oracle (true error) | 0.9 | 81 | 16.2 | 21.4 | 23.8 |
| oracle (true error) | 0.8 | 72 | 15.4 | 16.8 | 22.4 |
| oracle (true error) | 0.7 | 63 | 12.9 | 13.9 | 19.1 |
| oracle (true error) | 0.5 | 45 | 9.8 | 9.5 | 16.2 |
| random | 1.0 | 90 | 17.5 | 26.8 | 29.3 |
| random | 0.9 | 81 | 17.2 | 26.4 | 28.3 |
| random | 0.8 | 72 | 17.5 | 27.3 | 29.3 |
| random | 0.7 | 63 | 17.2 | 27.4 | 30.9 |
| random | 0.5 | 45 | 17.5 | 28.9 | 28.3 |

### v4test: model_gt__runmeal_gt

Counts: n_scenes = 50, n_kept_items = 164, n_scored_items = 162, n_orphan_items = 2, n_merged_items = 12, n_gt_scored = 182, unmatched_gt = {'matched': 174, 'dropped': 5, 'no lifted points': 3}, n_classes_present = 150, n_classes_missing = 5


Per item, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 162 | 35.2 | [22.8, 44.1] | -12.6 | 120.8 | 159.5 | 8 | 16 | 38 |  |  |
| run_meal + learned | 162 | 17.5 | [15.4, 19.8] | -3.7 | 34.3 | 57.6 | 14 | 28 | 59 | -17.7 [-25.9, -5.8] | -86.5 [-128.2, -47.8] |
| learned, no name info | 162 | 19.3 | [15.7, 25.5] | -6.1 | 92.6 | 131.1 | 14 | 28 | 52 | -16.0 [-23.6, -4.5] | -28.2 [-50.0, -8.1] |
| run_meal, scene total set to GT (diagnostic) | 162 | 21.3 | [13.9, 30.6] | 0.0 | 125.3 | 208.6 | 20 | 30 | 48 | -13.9 [-20.2, -5.0] | +4.4 [-21.6, +27.8] |
| learned, scene total set to GT (diagnostic) | 162 | 11.6 | [7.4, 18.8] | 1.1 | 24.0 | 56.2 | 33 | 45 | 64 | -23.6 [-31.8, -10.4] | -96.8 [-140.9, -57.7] |

Per item, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 170 | 38.9 | [26.1, 47.8] | -13.8 | 119.9 | 148.4 | 8 | 15 | 36 |  |  |
| run_meal + learned | 170 | 18.3 | [16.3, 21.3] | -5.3 | 37.4 | 75.7 | 13 | 26 | 56 | -20.6 [-29.1, -7.8] | -82.4 [-122.9, -45.2] |
| learned, no name info | 170 | 20.1 | [17.3, 26.2] | -7.9 | 93.0 | 109.1 | 13 | 27 | 50 | -18.8 [-25.6, -5.9] | -26.9 [-47.9, -7.6] |
| run_meal, scene total set to GT (diagnostic) | 170 | 23.1 | [15.6, 37.4] | 0.0 | 124.1 | 203.2 | 19 | 29 | 45 | -15.8 [-20.6, -5.4] | +4.2 [-20.5, +26.9] |
| learned, scene total set to GT (diagnostic) | 170 | 13.0 | [7.6, 19.2] | 0.8 | 27.6 | 76.6 | 32 | 43 | 61 | -25.9 [-33.4, -11.5] | -92.3 [-135.0, -54.9] |

Subsets (median APE %; bias = median signed %):

| subset | n | run_meal | run_meal bias | learned | learned bias |
|---|---|---|---|---|---|
| bowl | 76 | 36.9 | -12.6 | 18.2 | -5.1 |
| isolated | 46 | 24.6 | -1.4 | 18.6 | 2.3 |
| kind=leaf | 14 | 946.4 | 946.4 | 18.8 | 14.5 |
| kind=liquid | 10 | 28.7 | -28.7 | 22.0 | -9.0 |
| kind=pieces | 9 | 19.5 | -14.3 | 20.2 | 4.9 |
| kind=pile | 54 | 19.3 | -13.5 | 13.5 | -2.2 |
| kind=puree | 25 | 49.5 | -26.4 | 19.2 | -15.3 |
| kind=single | 27 | 33.8 | -22.8 | 17.0 | -0.8 |
| kind=solid | 9 | 26.6 | -16.7 | 19.6 | -14.9 |
| kind=topping | 14 | 55.8 | 47.6 | 24.5 | -14.6 |
| merged (>=2 GT items) | 12 | 21.2 | -14.0 | 20.6 | 15.2 |
| plate | 86 | 33.4 | -12.4 | 17.2 | -3.0 |
| single GT item | 150 | 36.8 | -12.6 | 17.5 | -5.0 |
| size large | 54 | 28.9 | -27.3 | 17.9 | -14.3 |
| size mid | 54 | 15.3 | -8.3 | 16.3 | 2.8 |
| size small | 54 | 87.6 | 47.6 | 19.6 | 5.4 |
| stacked | 116 | 37.1 | -17.3 | 17.3 | -5.6 |

Per food class on the dish, classes present in the pipeline:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 150 | 35.2 | [22.8, 47.7] | -11.7 | 125.6 | 164.5 | 9 | 17 | 38 |  |  |
| sum of corrected items | 150 | 17.6 | [14.7, 19.7] | -5.2 | 34.7 | 57.5 | 12 | 29 | 59 | -17.7 [-28.9, -6.6] | -91.0 [-136.7, -49.2] |
| class model | 150 | 22.8 | [17.6, 27.0] | -5.5 | 41.4 | 73.4 | 9 | 23 | 46 | -12.4 [-21.0, -3.7] | -84.3 [-128.3, -44.3] |
| class model, no name | 150 | 23.5 | [18.1, 29.9] | -5.8 | 130.3 | 159.8 | 14 | 27 | 44 | -11.7 [-18.6, -2.8] | +4.7 [-6.8, +16.2] |

Per food class on the dish, all GT classes (missing = 100 % error):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 155 | 37.1 | [26.1, 48.4] | -13.3 | 124.8 | 155.4 | 8 | 16 | 37 |  |  |
| sum of corrected items | 155 | 18.2 | [15.3, 20.9] | -5.4 | 36.8 | 70.6 | 12 | 28 | 57 | -18.9 [-29.9, -8.1] | -88.0 [-132.6, -47.5] |
| class model | 155 | 24.1 | [18.2, 28.5] | -6.6 | 43.3 | 79.1 | 8 | 23 | 45 | -13.0 [-22.0, -4.0] | -81.5 [-124.3, -42.7] |
| class model, no name | 155 | 25.1 | [19.1, 30.6] | -6.7 | 129.4 | 153.4 | 14 | 26 | 43 | -12.0 [-19.9, -3.3] | +4.5 [-6.5, +15.7] |

Dish-total volume:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 50 | 19.0 | [15.2, 23.2] | -11.1 | 49.1 | 48.8 | 16 | 26 | 58 |  |  |
| sum of corrected items | 50 | 14.8 | [9.7, 18.7] | -6.3 | 43.8 | 34.0 | 20 | 38 | 70 | -4.2 [-8.4, +0.5] | -5.3 [-8.3, -2.6] |
| scene model | 50 | 13.6 | [10.5, 19.1] | -5.2 | 45.0 | 44.6 | 22 | 34 | 66 | -5.4 [-8.3, -0.2] | -4.1 [-6.9, -1.6] |
| scene model, no name | 50 | 16.6 | [10.6, 19.2] | -5.0 | 45.1 | 42.2 | 22 | 36 | 68 | -2.4 [-6.9, +0.1] | -3.9 [-6.4, -1.6] |

Coverage / flag rule:
```
{
 "coverage_item": {
  "calibrated_q10_q90": {
   "n": 149,
   "cover": 0.8657718120805369,
   "below_lo": 0.06040268456375839,
   "above_hi": 0.0738255033557047,
   "median_width_log": 0.9324320445469445
  },
  "flagged_fraction_applied": 0.26174496644295303,
  "subsets": {
   "kind=leaf": {
    "n": 12,
    "cover": 0.75,
    "below_lo": 0.25,
    "above_hi": 0.0,
    "median_width_log": 1.2053191877808862
   },
   "kind=liquid": {
    "n": 8,
    "cover": 1.0,
    "below_lo": 0.0,
    "above_hi": 0.0,
    "median_width_log": 1.3096070780051883
   },
   "kind=pieces": {
    "n": 9,
    "cover": 0.7777777777777778,
    "below_lo": 0.0,
    "above_hi": 0.2222222222222222,
    "median_width_log": 0.8173325903718476
   },
   "kind=pile": {
    "n": 50,
    "cover": 0.88,
    "below_lo": 0.06,
    "above_hi": 0.06,
    "median_width_log": 0.8292352866589636
   },
   "kind=puree": {
    "n": 20,
    "cover": 0.8,
    "below_lo": 0.05,
    "above_hi": 0.15,
    "median_width_log": 1.207751785662063
   },
   "kind=single": {
    "n": 27,
    "cover": 0.9259259259259259,
    "below_lo": 0.037037037037037035,
    "above_hi": 0.037037037037037035,
    "median_width_log": 0.9225682135222502
   },
   "kind=solid": {
    "n": 9,
    "cover": 0.8888888888888888,
    "below_lo": 0.0,
    "above_hi": 0.1111111111111111,
    "median_width_log": 0.9856406842320522
   },
   "kind=topping": {
    "n": 14,
    "cover": 0.8571428571428571,
    "below_lo": 0.07142857142857142,
    "above_hi": 0.07142857142857142,
    "median_width_log": 0.8340751654664744
   }
  }
 },
 "frozen_flag_rule": {
  "threshold_log_width": 1.2860542248936533,
  "kept_fraction": 0.738255033557047,
  "kept_n": 110,
  "kept_med_ape": 0.16087113734737502,
  "kept_bias": -0.043265960374173795,
  "kept_mean_ape": 0.1963616025563669,
  "kept_p90_ape": 0.3716141195304545,
  "kept_f5": 0.14545454545454545,
  "kept_f10": 0.3181818181818182,
  "kept_f20": 0.7,
  "uncorrected_on_kept_med_ape": 0.22834447703246785
 },
 "coverage_class": {
  "n": 137,
  "cover": 0.8175182481751825,
  "below_lo": 0.06569343065693431,
  "above_hi": 0.11678832116788321,
  "median_width_log": 1.0981731643764459
 },
 "coverage_scene": {
  "n": 37,
  "cover": 0.8378378378378378,
  "below_lo": 0.02702702702702703,
  "above_hi": 0.13513513513513514,
  "median_width_log": 0.6189793557347995
 }
}
```

Selective prediction (rank within this set):

| rule | coverage | n | learned median APE % on kept | mean APE % | run_meal on same kept |
|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 149 | 17.3 | 26.3 | 38.5 |
| calibrated interval width | 0.9 | 134 | 16.3 | 24.6 | 29.8 |
| calibrated interval width | 0.8 | 119 | 16.1 | 20.4 | 28.2 |
| calibrated interval width | 0.7 | 104 | 15.8 | 17.7 | 23.8 |
| calibrated interval width | 0.5 | 74 | 13.2 | 15.7 | 19.7 |
| oracle (true error) | 1.0 | 149 | 17.3 | 26.3 | 38.5 |
| oracle (true error) | 0.9 | 134 | 16.3 | 18.3 | 29.8 |
| oracle (true error) | 0.8 | 119 | 14.7 | 14.8 | 28.2 |
| oracle (true error) | 0.7 | 104 | 12.9 | 12.3 | 21.9 |
| oracle (true error) | 0.5 | 74 | 7.5 | 9.0 | 19.3 |
| random | 1.0 | 149 | 17.3 | 26.3 | 38.5 |
| random | 0.9 | 134 | 16.7 | 25.2 | 37.8 |
| random | 0.8 | 119 | 16.6 | 25.7 | 37.1 |
| random | 0.7 | 104 | 16.3 | 25.6 | 37.8 |
| random | 0.5 | 74 | 16.3 | 27.0 | 40.3 |

### v4test: model_gt__runmeal_sam

Counts: n_scenes = 50, n_kept_items = 164, n_scored_items = 160, n_orphan_items = 4, n_merged_items = 13, n_gt_scored = 182, unmatched_gt = {'matched': 173, 'no lifted points': 7, 'dropped': 2}, n_classes_present = 150, n_classes_missing = 5


Per item, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 160 | 34.5 | [22.8, 42.4] | -8.5 | 132.2 | 224.0 | 12 | 22 | 38 |  |  |
| run_meal + learned | 160 | 17.9 | [15.7, 22.4] | 0.2 | 42.2 | 72.6 | 16 | 27 | 55 | -16.6 [-23.1, -5.6] | -90.0 [-139.3, -44.7] |
| learned, no name info | 160 | 22.7 | [18.2, 28.3] | -2.7 | 105.6 | 206.5 | 14 | 25 | 46 | -11.8 [-18.5, -3.0] | -26.6 [-44.7, -10.6] |
| run_meal, scene total set to GT (diagnostic) | 160 | 22.3 | [13.4, 32.9] | 0.0 | 136.5 | 199.1 | 22 | 34 | 48 | -12.2 [-17.4, -5.0] | +4.2 [-22.2, +28.5] |
| learned, scene total set to GT (diagnostic) | 160 | 13.8 | [8.5, 21.1] | 0.4 | 31.8 | 64.4 | 30 | 42 | 59 | -20.7 [-27.8, -10.7] | -100.4 [-151.0, -55.8] |

Per item, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 169 | 37.3 | [24.4, 44.8] | -10.7 | 130.5 | 160.1 | 12 | 21 | 36 |  |  |
| run_meal + learned | 169 | 18.5 | [16.5, 25.2] | -1.5 | 45.3 | 100.0 | 15 | 25 | 52 | -18.8 [-25.0, -6.7] | -85.2 [-134.1, -41.6] |
| learned, no name info | 169 | 23.6 | [18.7, 31.1] | -4.0 | 105.3 | 156.3 | 13 | 24 | 44 | -13.7 [-19.3, -4.4] | -25.2 [-42.9, -9.9] |
| run_meal, scene total set to GT (diagnostic) | 169 | 25.1 | [14.7, 38.7] | 0.0 | 134.5 | 178.7 | 21 | 33 | 45 | -12.2 [-17.4, -3.7] | +4.0 [-20.9, +27.2] |
| learned, scene total set to GT (diagnostic) | 169 | 15.5 | [8.7, 22.3] | 0.0 | 35.4 | 100.0 | 28 | 40 | 56 | -21.7 [-29.2, -11.9] | -95.1 [-145.0, -52.4] |

Subsets (median APE %; bias = median signed %):

| subset | n | run_meal | run_meal bias | learned | learned bias |
|---|---|---|---|---|---|
| bowl | 74 | 36.6 | -8.5 | 18.9 | 0.2 |
| isolated | 46 | 32.5 | 4.2 | 21.1 | 9.0 |
| kind=leaf | 14 | 942.1 | 942.1 | 22.1 | 19.5 |
| kind=liquid | 10 | 31.9 | -31.9 | 22.0 | 1.3 |
| kind=pieces | 9 | 23.5 | -5.7 | 17.8 | 5.9 |
| kind=pile | 54 | 19.0 | -11.4 | 15.1 | -0.9 |
| kind=puree | 25 | 48.4 | -18.2 | 17.1 | -3.3 |
| kind=single | 25 | 18.8 | -10.8 | 17.1 | 9.1 |
| kind=solid | 9 | 16.2 | -13.7 | 18.4 | -14.7 |
| kind=topping | 14 | 76.9 | 48.0 | 28.2 | -16.1 |
| merged (>=2 GT items) | 13 | 13.4 | -1.6 | 17.1 | 14.4 |
| plate | 86 | 32.1 | -8.5 | 17.1 | -0.1 |
| single GT item | 147 | 37.2 | -9.5 | 18.1 | -1.3 |
| size large | 53 | 28.2 | -26.2 | 14.9 | -11.1 |
| size mid | 46 | 13.2 | -5.8 | 15.9 | 2.7 |
| size small | 61 | 78.3 | 31.3 | 30.6 | 17.1 |
| stacked | 114 | 35.8 | -12.3 | 17.6 | -2.6 |

Per food class on the dish, classes present in the pipeline:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 150 | 35.0 | [23.5, 46.5] | -9.5 | 137.8 | 224.0 | 14 | 21 | 37 |  |  |
| sum of corrected items | 150 | 17.9 | [15.7, 22.7] | -1.5 | 39.1 | 72.6 | 16 | 27 | 54 | -17.1 [-26.4, -6.6] | -98.7 [-151.5, -50.8] |
| class model | 150 | 23.4 | [18.2, 30.2] | -1.7 | 44.1 | 79.4 | 14 | 23 | 46 | -11.5 [-19.2, -4.8] | -93.7 [-144.7, -47.7] |
| class model, no name | 150 | 26.3 | [18.4, 32.9] | -5.0 | 142.2 | 171.5 | 15 | 26 | 43 | -8.7 [-15.8, -2.9] | +4.4 [-7.0, +16.7] |

Per food class on the dish, all GT classes (missing = 100 % error):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 155 | 37.0 | [27.2, 49.0] | -10.8 | 136.6 | 190.8 | 14 | 20 | 35 |  |  |
| sum of corrected items | 155 | 18.4 | [16.2, 23.5] | -1.8 | 41.1 | 81.7 | 15 | 26 | 52 | -18.6 [-28.6, -8.5] | -95.5 [-147.0, -49.1] |
| class model | 155 | 24.0 | [18.9, 31.3] | -3.1 | 45.9 | 86.9 | 14 | 22 | 45 | -12.9 [-20.3, -6.1] | -90.7 [-140.2, -45.9] |
| class model, no name | 155 | 27.2 | [19.4, 35.8] | -6.4 | 140.8 | 159.8 | 14 | 25 | 42 | -9.8 [-17.4, -3.6] | +4.2 [-6.8, +16.2] |

Dish-total volume:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 50 | 16.2 | [13.1, 22.6] | -9.0 | 49.7 | 60.1 | 16 | 28 | 58 |  |  |
| sum of corrected items | 50 | 15.1 | [9.7, 19.4] | -2.0 | 46.1 | 40.9 | 28 | 40 | 66 | -1.1 [-7.4, +2.4] | -3.5 [-6.3, -0.9] |
| scene model | 50 | 13.0 | [8.2, 18.0] | -2.6 | 46.7 | 45.6 | 22 | 38 | 66 | -3.2 [-7.5, +0.7] | -3.0 [-5.7, -0.4] |
| scene model, no name | 50 | 13.0 | [7.5, 23.2] | -3.7 | 46.5 | 43.7 | 22 | 48 | 62 | -3.2 [-9.3, +2.2] | -3.1 [-5.7, -0.7] |

Coverage / flag rule:
```
{
 "coverage_item": {
  "calibrated_q10_q90": {
   "n": 147,
   "cover": 0.8231292517006803,
   "below_lo": 0.10884353741496598,
   "above_hi": 0.06802721088435375,
   "median_width_log": 0.880747364141142
  },
  "flagged_fraction_applied": 0.25170068027210885,
  "subsets": {
   "kind=leaf": {
    "n": 12,
    "cover": 0.8333333333333334,
    "below_lo": 0.16666666666666666,
    "above_hi": 0.0,
    "median_width_log": 1.2739249274636562
   },
   "kind=liquid": {
    "n": 8,
    "cover": 1.0,
    "below_lo": 0.0,
    "above_hi": 0.0,
    "median_width_log": 1.1063116949478347
   },
   "kind=pieces": {
    "n": 9,
    "cover": 0.6666666666666666,
    "below_lo": 0.1111111111111111,
    "above_hi": 0.2222222222222222,
    "median_width_log": 0.7588765118059378
   },
   "kind=pile": {
    "n": 50,
    "cover": 0.82,
    "below_lo": 0.12,
    "above_hi": 0.06,
    "median_width_log": 0.8160879573121449
   },
   "kind=puree": {
    "n": 20,
    "cover": 0.85,
    "below_lo": 0.05,
    "above_hi": 0.1,
    "median_width_log": 1.2900978762663997
   },
   "kind=single": {
    "n": 25,
    "cover": 0.88,
    "below_lo": 0.08,
    "above_hi": 0.04,
    "median_width_log": 0.861636332482028
   },
   "kind=solid": {
    "n": 9,
    "cover": 0.8888888888888888,
    "below_lo": 0.0,
    "above_hi": 0.1111111111111111,
    "median_width_log": 0.9458767352554531
   },
   "kind=topping": {
    "n": 14,
    "cover": 0.6428571428571429,
    "below_lo": 0.2857142857142857,
    "above_hi": 0.07142857142857142,
    "median_width_log": 0.8612576301391082
   }
  }
 },
 "frozen_flag_rule": {
  "threshold_log_width": 1.2860542248936533,
  "kept_fraction": 0.7482993197278912,
  "kept_n": 110,
  "kept_med_ape": 0.16171072769362183,
  "kept_bias": -0.011897908624415532,
  "kept_mean_ape": 0.24592837619795532,
  "kept_p90_ape": 0.5067341458434905,
  "kept_f5": 0.16363636363636364,
  "kept_f10": 0.3090909090909091,
  "kept_f20": 0.6454545454545455,
  "uncorrected_on_kept_med_ape": 0.23146742864983372
 },
 "coverage_class": {
  "n": 137,
  "cover": 0.8467153284671532,
  "below_lo": 0.072992700729927,
  "above_hi": 0.08029197080291971,
  "median_width_log": 1.0890688301867073
 },
 "coverage_scene": {
  "n": 37,
  "cover": 0.8918918918918919,
  "below_lo": 0.02702702702702703,
  "above_hi": 0.08108108108108109,
  "median_width_log": 0.6728366075354185
 }
}
```

Selective prediction (rank within this set):

| rule | coverage | n | learned median APE % on kept | mean APE % | run_meal on same kept |
|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 147 | 17.8 | 34.6 | 37.2 |
| calibrated interval width | 0.9 | 132 | 17.1 | 27.8 | 31.8 |
| calibrated interval width | 0.8 | 118 | 16.2 | 24.8 | 26.3 |
| calibrated interval width | 0.7 | 103 | 15.6 | 21.8 | 20.1 |
| calibrated interval width | 0.5 | 74 | 15.1 | 18.8 | 18.4 |
| oracle (true error) | 1.0 | 147 | 17.8 | 34.6 | 37.2 |
| oracle (true error) | 0.9 | 132 | 17.0 | 21.8 | 32.1 |
| oracle (true error) | 0.8 | 118 | 15.5 | 18.0 | 26.3 |
| oracle (true error) | 0.7 | 103 | 14.4 | 13.8 | 20.1 |
| oracle (true error) | 0.5 | 74 | 9.7 | 9.5 | 18.4 |
| random | 1.0 | 147 | 17.8 | 34.6 | 37.2 |
| random | 0.9 | 132 | 17.8 | 32.1 | 38.3 |
| random | 0.8 | 118 | 17.9 | 33.1 | 40.6 |
| random | 0.7 | 103 | 17.7 | 31.4 | 38.8 |
| random | 0.5 | 74 | 17.0 | 26.6 | 37.2 |

### v4test: model_sam__runmeal_gt

Counts: n_scenes = 50, n_kept_items = 164, n_scored_items = 162, n_orphan_items = 2, n_merged_items = 12, n_gt_scored = 182, unmatched_gt = {'matched': 174, 'dropped': 5, 'no lifted points': 3}, n_classes_present = 150, n_classes_missing = 5


Per item, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 162 | 35.2 | [22.8, 44.1] | -12.6 | 120.8 | 159.5 | 8 | 16 | 38 |  |  |
| run_meal + learned | 162 | 18.8 | [15.9, 21.6] | -3.5 | 36.9 | 57.3 | 15 | 31 | 55 | -16.4 [-25.2, -4.3] | -83.9 [-126.6, -45.4] |
| learned, no name info | 162 | 24.8 | [20.7, 31.7] | -12.3 | 67.8 | 86.9 | 12 | 22 | 38 | -10.4 [-18.3, +0.9] | -53.1 [-85.0, -23.5] |
| run_meal, scene total set to GT (diagnostic) | 162 | 21.3 | [13.9, 30.6] | 0.0 | 125.3 | 208.6 | 20 | 30 | 48 | -13.9 [-20.2, -5.0] | +4.4 [-21.6, +27.8] |
| learned, scene total set to GT (diagnostic) | 162 | 11.6 | [8.8, 17.5] | 2.8 | 27.7 | 63.1 | 27 | 47 | 64 | -23.6 [-32.1, -11.1] | -93.1 [-138.1, -53.6] |

Per item, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 170 | 38.9 | [26.1, 47.8] | -13.8 | 119.9 | 148.4 | 8 | 15 | 36 |  |  |
| run_meal + learned | 170 | 19.2 | [16.7, 22.2] | -5.5 | 39.9 | 78.1 | 15 | 29 | 52 | -19.7 [-28.0, -6.3] | -80.0 [-121.1, -42.9] |
| learned, no name info | 170 | 26.4 | [22.7, 33.6] | -16.8 | 69.3 | 100.0 | 12 | 21 | 36 | -12.5 [-20.5, +0.2] | -50.6 [-81.6, -22.4] |
| run_meal, scene total set to GT (diagnostic) | 170 | 23.1 | [15.6, 37.4] | 0.0 | 124.1 | 203.2 | 19 | 29 | 45 | -15.8 [-20.6, -5.4] | +4.2 [-20.5, +26.9] |
| learned, scene total set to GT (diagnostic) | 170 | 14.0 | [9.1, 18.9] | 2.1 | 31.1 | 85.4 | 25 | 45 | 61 | -24.9 [-33.8, -12.5] | -88.7 [-132.4, -51.0] |

Subsets (median APE %; bias = median signed %):

| subset | n | run_meal | run_meal bias | learned | learned bias |
|---|---|---|---|---|---|
| bowl | 76 | 36.9 | -12.6 | 19.0 | -6.3 |
| isolated | 46 | 24.6 | -1.4 | 18.1 | 0.3 |
| kind=leaf | 14 | 946.4 | 946.4 | 12.4 | 2.5 |
| kind=liquid | 10 | 28.7 | -28.7 | 11.9 | -0.1 |
| kind=pieces | 9 | 19.5 | -14.3 | 12.2 | -0.4 |
| kind=pile | 54 | 19.3 | -13.5 | 17.5 | -6.6 |
| kind=puree | 25 | 49.5 | -26.4 | 19.5 | -10.0 |
| kind=single | 27 | 33.8 | -22.8 | 21.4 | 9.4 |
| kind=solid | 9 | 26.6 | -16.7 | 21.7 | -21.7 |
| kind=topping | 14 | 55.8 | 47.6 | 23.0 | -4.3 |
| merged (>=2 GT items) | 12 | 21.2 | -14.0 | 16.8 | 16.6 |
| plate | 86 | 33.4 | -12.4 | 18.7 | -2.3 |
| single GT item | 150 | 36.8 | -12.6 | 18.8 | -4.3 |
| size large | 54 | 28.9 | -27.3 | 19.4 | -18.1 |
| size mid | 54 | 15.3 | -8.3 | 14.3 | -2.9 |
| size small | 54 | 87.6 | 47.6 | 25.0 | 17.6 |
| stacked | 116 | 37.1 | -17.3 | 18.8 | -7.3 |

Per food class on the dish, classes present in the pipeline:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 150 | 35.2 | [22.8, 47.7] | -11.7 | 125.6 | 164.5 | 9 | 17 | 38 |  |  |
| sum of corrected items | 150 | 18.8 | [15.9, 21.6] | -3.2 | 37.6 | 54.8 | 17 | 30 | 55 | -16.4 [-28.0, -4.9] | -88.0 [-134.3, -46.3] |
| class model | 150 | 22.1 | [18.6, 27.5] | -2.7 | 42.2 | 79.1 | 13 | 26 | 46 | -13.1 [-21.6, -3.3] | -83.4 [-128.4, -42.9] |
| class model, no name | 150 | 22.6 | [17.3, 30.8] | -6.5 | 130.1 | 159.7 | 11 | 24 | 46 | -12.6 [-19.3, -4.0] | +4.4 [-5.2, +14.0] |

Per food class on the dish, all GT classes (missing = 100 % error):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 155 | 37.1 | [26.1, 48.4] | -13.3 | 124.8 | 155.4 | 8 | 16 | 37 |  |  |
| sum of corrected items | 155 | 19.1 | [16.4, 21.9] | -3.5 | 39.6 | 74.6 | 16 | 29 | 54 | -18.0 [-29.3, -6.3] | -85.2 [-130.5, -44.7] |
| class model | 155 | 23.1 | [19.2, 28.1] | -3.7 | 44.1 | 94.0 | 12 | 25 | 45 | -14.1 [-23.6, -4.1] | -80.7 [-124.4, -41.2] |
| class model, no name | 155 | 22.8 | [18.8, 31.4] | -7.1 | 129.1 | 139.6 | 11 | 23 | 45 | -14.3 [-21.2, -4.8] | +4.3 [-5.0, +13.6] |

Dish-total volume:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 50 | 19.0 | [15.2, 23.2] | -11.1 | 49.1 | 48.8 | 16 | 26 | 58 |  |  |
| sum of corrected items | 50 | 14.3 | [9.8, 20.2] | -6.9 | 44.0 | 34.5 | 22 | 38 | 62 | -4.7 [-9.8, +1.7] | -5.1 [-9.0, -1.5] |
| scene model | 50 | 15.5 | [10.6, 21.9] | -4.9 | 45.8 | 44.3 | 26 | 34 | 62 | -3.5 [-7.0, +1.5] | -3.3 [-5.5, -1.0] |
| scene model, no name | 50 | 15.9 | [11.0, 21.8] | -5.3 | 45.9 | 42.4 | 26 | 32 | 62 | -3.1 [-6.7, +1.4] | -3.2 [-5.6, -0.7] |

Coverage / flag rule:
```
{
 "coverage_item": {
  "calibrated_q10_q90": {
   "n": 149,
   "cover": 0.8523489932885906,
   "below_lo": 0.06040268456375839,
   "above_hi": 0.087248322147651,
   "median_width_log": 0.9960609457558649
  },
  "flagged_fraction_applied": 0.2684563758389262,
  "subsets": {
   "kind=leaf": {
    "n": 12,
    "cover": 0.8333333333333334,
    "below_lo": 0.16666666666666666,
    "above_hi": 0.0,
    "median_width_log": 1.272252642885205
   },
   "kind=liquid": {
    "n": 8,
    "cover": 1.0,
    "below_lo": 0.0,
    "above_hi": 0.0,
    "median_width_log": 1.2805356924277502
   },
   "kind=pieces": {
    "n": 9,
    "cover": 0.7777777777777778,
    "below_lo": 0.0,
    "above_hi": 0.2222222222222222,
    "median_width_log": 0.8975130727429961
   },
   "kind=pile": {
    "n": 50,
    "cover": 0.86,
    "below_lo": 0.06,
    "above_hi": 0.08,
    "median_width_log": 0.9239756546165523
   },
   "kind=puree": {
    "n": 20,
    "cover": 0.85,
    "below_lo": 0.05,
    "above_hi": 0.1,
    "median_width_log": 1.2364763769792346
   },
   "kind=single": {
    "n": 27,
    "cover": 0.9259259259259259,
    "below_lo": 0.037037037037037035,
    "above_hi": 0.037037037037037035,
    "median_width_log": 0.9543758243172836
   },
   "kind=solid": {
    "n": 9,
    "cover": 0.8888888888888888,
    "below_lo": 0.0,
    "above_hi": 0.1111111111111111,
    "median_width_log": 0.8530327702116168
   },
   "kind=topping": {
    "n": 14,
    "cover": 0.6428571428571429,
    "below_lo": 0.14285714285714285,
    "above_hi": 0.21428571428571427,
    "median_width_log": 0.8475909068703675
   }
  }
 },
 "frozen_flag_rule": {
  "threshold_log_width": 1.3591684738957566,
  "kept_fraction": 0.7315436241610739,
  "kept_n": 109,
  "kept_med_ape": 0.16654458405165729,
  "kept_bias": -0.049602871484693445,
  "kept_mean_ape": 0.20003244853724833,
  "kept_p90_ape": 0.4271019896551699,
  "kept_f5": 0.1743119266055046,
  "kept_f10": 0.3577981651376147,
  "kept_f20": 0.6055045871559633,
  "uncorrected_on_kept_med_ape": 0.20970951262850757
 },
 "coverage_class": {
  "n": 137,
  "cover": 0.8394160583941606,
  "below_lo": 0.043795620437956206,
  "above_hi": 0.11678832116788321,
  "median_width_log": 1.130650150997217
 },
 "coverage_scene": {
  "n": 37,
  "cover": 0.8378378378378378,
  "below_lo": 0.0,
  "above_hi": 0.16216216216216217,
  "median_width_log": 0.6600884648763694
 }
}
```

Selective prediction (rank within this set):

| rule | coverage | n | learned median APE % on kept | mean APE % | run_meal on same kept |
|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 149 | 18.6 | 29.2 | 38.5 |
| calibrated interval width | 0.9 | 134 | 18.5 | 26.7 | 29.3 |
| calibrated interval width | 0.8 | 119 | 16.7 | 23.1 | 26.6 |
| calibrated interval width | 0.7 | 104 | 16.7 | 19.5 | 21.9 |
| calibrated interval width | 0.5 | 74 | 16.0 | 18.5 | 18.8 |
| oracle (true error) | 1.0 | 149 | 18.6 | 29.2 | 38.5 |
| oracle (true error) | 0.9 | 134 | 16.8 | 19.7 | 29.8 |
| oracle (true error) | 0.8 | 119 | 15.1 | 15.4 | 29.2 |
| oracle (true error) | 0.7 | 104 | 12.0 | 12.7 | 27.4 |
| oracle (true error) | 0.5 | 74 | 7.8 | 8.8 | 28.4 |
| random | 1.0 | 149 | 18.6 | 29.2 | 38.5 |
| random | 0.9 | 134 | 17.0 | 26.5 | 37.8 |
| random | 0.8 | 119 | 16.9 | 26.6 | 37.1 |
| random | 0.7 | 104 | 16.4 | 27.3 | 37.8 |
| random | 0.5 | 74 | 16.4 | 28.7 | 40.3 |

### v4test: model_sam__runmeal_sam

Counts: n_scenes = 50, n_kept_items = 164, n_scored_items = 160, n_orphan_items = 4, n_merged_items = 13, n_gt_scored = 182, unmatched_gt = {'matched': 173, 'no lifted points': 7, 'dropped': 2}, n_classes_present = 150, n_classes_missing = 5


Per item, dropped (matched items only):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 160 | 34.5 | [22.8, 42.4] | -8.5 | 132.2 | 224.0 | 12 | 22 | 38 |  |  |
| run_meal + learned | 160 | 19.0 | [13.4, 21.2] | -0.9 | 41.7 | 61.2 | 20 | 32 | 55 | -15.5 [-23.4, -4.8] | -90.5 [-140.7, -45.5] |
| learned, no name info | 160 | 27.4 | [23.1, 33.3] | -9.0 | 72.9 | 195.1 | 14 | 21 | 36 | -7.1 [-14.1, +3.4] | -59.3 [-101.7, -21.0] |
| run_meal, scene total set to GT (diagnostic) | 160 | 22.3 | [13.4, 32.9] | 0.0 | 136.5 | 199.1 | 22 | 34 | 48 | -12.2 [-17.4, -5.0] | +4.2 [-22.2, +28.5] |
| learned, scene total set to GT (diagnostic) | 160 | 12.5 | [9.9, 18.1] | 3.1 | 32.7 | 55.6 | 28 | 40 | 62 | -22.1 [-27.9, -10.7] | -99.5 [-151.6, -54.0] |

Per item, unmatched counted as 100 % error:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 169 | 37.3 | [24.4, 44.8] | -10.7 | 130.5 | 160.1 | 12 | 21 | 36 |  |  |
| run_meal + learned | 169 | 19.5 | [15.4, 22.0] | -2.8 | 44.8 | 100.0 | 19 | 31 | 52 | -17.8 [-25.2, -6.7] | -85.7 [-135.1, -42.3] |
| learned, no name info | 169 | 29.5 | [23.7, 34.9] | -13.0 | 74.4 | 171.1 | 14 | 20 | 34 | -7.7 [-15.2, +1.5] | -56.2 [-97.9, -19.7] |
| run_meal, scene total set to GT (diagnostic) | 169 | 25.1 | [14.7, 38.7] | 0.0 | 134.5 | 178.7 | 21 | 33 | 45 | -12.2 [-17.4, -3.7] | +4.0 [-20.9, +27.2] |
| learned, scene total set to GT (diagnostic) | 169 | 14.3 | [10.8, 20.9] | 0.7 | 36.3 | 100.0 | 26 | 38 | 59 | -22.9 [-29.5, -12.1] | -94.2 [-145.6, -50.4] |

Subsets (median APE %; bias = median signed %):

| subset | n | run_meal | run_meal bias | learned | learned bias |
|---|---|---|---|---|---|
| bowl | 74 | 36.6 | -8.5 | 18.4 | -0.1 |
| isolated | 46 | 32.5 | 4.2 | 16.1 | 3.6 |
| kind=leaf | 14 | 942.1 | 942.1 | 9.8 | 7.0 |
| kind=liquid | 10 | 31.9 | -31.9 | 13.7 | 1.1 |
| kind=pieces | 9 | 23.5 | -5.7 | 15.4 | -0.9 |
| kind=pile | 54 | 19.0 | -11.4 | 18.9 | -2.3 |
| kind=puree | 25 | 48.4 | -18.2 | 19.0 | -11.3 |
| kind=single | 25 | 18.8 | -10.8 | 19.5 | 6.8 |
| kind=solid | 9 | 16.2 | -13.7 | 22.0 | -22.0 |
| kind=topping | 14 | 76.9 | 48.0 | 23.9 | 5.4 |
| merged (>=2 GT items) | 13 | 13.4 | -1.6 | 17.3 | 1.7 |
| plate | 86 | 32.1 | -8.5 | 19.0 | -2.1 |
| single GT item | 147 | 37.2 | -9.5 | 19.0 | -1.5 |
| size large | 53 | 28.2 | -26.2 | 19.7 | -19.5 |
| size mid | 46 | 13.2 | -5.8 | 11.3 | -0.6 |
| size small | 61 | 78.3 | 31.3 | 20.5 | 16.1 |
| stacked | 114 | 35.8 | -12.3 | 19.2 | -3.9 |

Per food class on the dish, classes present in the pipeline:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 150 | 35.0 | [23.5, 46.5] | -9.5 | 137.8 | 224.0 | 14 | 21 | 37 |  |  |
| sum of corrected items | 150 | 19.0 | [13.4, 20.9] | -1.2 | 37.4 | 61.2 | 19 | 33 | 55 | -16.0 [-27.3, -6.0] | -100.4 [-153.1, -52.6] |
| class model | 150 | 22.6 | [18.0, 29.7] | -1.4 | 45.4 | 85.5 | 14 | 23 | 45 | -12.4 [-20.0, -4.8] | -92.4 [-143.9, -45.7] |
| class model, no name | 150 | 24.7 | [17.0, 32.7] | -3.4 | 141.4 | 150.5 | 15 | 25 | 45 | -10.3 [-17.0, -4.7] | +3.6 [-5.1, +12.6] |

Per food class on the dish, all GT classes (missing = 100 % error):

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 155 | 37.0 | [27.2, 49.0] | -10.8 | 136.6 | 190.8 | 14 | 20 | 35 |  |  |
| sum of corrected items | 155 | 19.2 | [16.1, 21.4] | -2.7 | 39.4 | 79.6 | 19 | 32 | 53 | -17.8 [-29.7, -8.5] | -97.2 [-149.2, -50.7] |
| class model | 155 | 23.5 | [18.7, 31.1] | -2.0 | 47.1 | 100.0 | 14 | 22 | 44 | -13.5 [-21.7, -5.7] | -89.5 [-139.7, -44.2] |
| class model, no name | 155 | 25.4 | [18.7, 36.0] | -4.0 | 140.1 | 138.8 | 14 | 25 | 44 | -11.6 [-18.0, -5.4] | +3.4 [-4.9, +12.3] |

Dish-total volume:

| estimator | n | median APE % | 95% CI | signed bias % | mean APE % | p90 APE % | <5% | <10% | <20% | paired change in median APE vs uncorrected, pp [95% CI] | paired change in mean APE, pp [95% CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| run_meal (uncorrected) | 50 | 16.2 | [13.1, 22.6] | -9.0 | 49.7 | 60.1 | 16 | 28 | 58 |  |  |
| sum of corrected items | 50 | 16.2 | [9.3, 21.5] | -8.9 | 45.9 | 39.1 | 24 | 38 | 60 | +0.0 [-6.9, +4.5] | -3.7 [-7.1, -0.5] |
| scene model | 50 | 12.2 | [9.1, 21.3] | -2.5 | 46.9 | 45.8 | 28 | 38 | 64 | -4.1 [-7.8, +1.7] | -2.7 [-5.1, -0.4] |
| scene model, no name | 50 | 12.2 | [7.6, 21.1] | -3.4 | 46.8 | 51.0 | 28 | 44 | 62 | -4.0 [-7.9, +1.3] | -2.8 [-5.3, -0.2] |

Coverage / flag rule:
```
{
 "coverage_item": {
  "calibrated_q10_q90": {
   "n": 147,
   "cover": 0.8435374149659864,
   "below_lo": 0.07482993197278912,
   "above_hi": 0.08163265306122448,
   "median_width_log": 0.9791886062962403
  },
  "flagged_fraction_applied": 0.2585034013605442,
  "subsets": {
   "kind=leaf": {
    "n": 12,
    "cover": 0.8333333333333334,
    "below_lo": 0.16666666666666666,
    "above_hi": 0.0,
    "median_width_log": 1.411719443378502
   },
   "kind=liquid": {
    "n": 8,
    "cover": 1.0,
    "below_lo": 0.0,
    "above_hi": 0.0,
    "median_width_log": 1.3006993932856767
   },
   "kind=pieces": {
    "n": 9,
    "cover": 0.8888888888888888,
    "below_lo": 0.0,
    "above_hi": 0.1111111111111111,
    "median_width_log": 0.8694486508126722
   },
   "kind=pile": {
    "n": 50,
    "cover": 0.84,
    "below_lo": 0.08,
    "above_hi": 0.08,
    "median_width_log": 0.8849701357999069
   },
   "kind=puree": {
    "n": 20,
    "cover": 0.85,
    "below_lo": 0.05,
    "above_hi": 0.1,
    "median_width_log": 1.2278370857464127
   },
   "kind=single": {
    "n": 25,
    "cover": 0.96,
    "below_lo": 0.0,
    "above_hi": 0.04,
    "median_width_log": 0.8910481394062942
   },
   "kind=solid": {
    "n": 9,
    "cover": 0.8888888888888888,
    "below_lo": 0.0,
    "above_hi": 0.1111111111111111,
    "median_width_log": 0.8487408044997203
   },
   "kind=topping": {
    "n": 14,
    "cover": 0.5,
    "below_lo": 0.2857142857142857,
    "above_hi": 0.21428571428571427,
    "median_width_log": 0.9484610595691608
   }
  }
 },
 "frozen_flag_rule": {
  "threshold_log_width": 1.3591684738957566,
  "kept_fraction": 0.7414965986394558,
  "kept_n": 109,
  "kept_med_ape": 0.17848962508097888,
  "kept_bias": -0.008606256098860676,
  "kept_mean_ape": 0.23712292603200258,
  "kept_p90_ape": 0.45770111125136087,
  "kept_f5": 0.23853211009174313,
  "kept_f10": 0.3394495412844037,
  "kept_f20": 0.5779816513761468,
  "uncorrected_on_kept_med_ape": 0.22355716895947708
 },
 "coverage_class": {
  "n": 137,
  "cover": 0.8467153284671532,
  "below_lo": 0.072992700729927,
  "above_hi": 0.08029197080291971,
  "median_width_log": 1.1608368999833363
 },
 "coverage_scene": {
  "n": 37,
  "cover": 0.8648648648648649,
  "below_lo": 0.02702702702702703,
  "above_hi": 0.10810810810810811,
  "median_width_log": 0.6925437204946603
 }
}
```

Selective prediction (rank within this set):

| rule | coverage | n | learned median APE % on kept | mean APE % | run_meal on same kept |
|---|---|---|---|---|---|
| calibrated interval width | 1.0 | 147 | 19.0 | 34.1 | 37.2 |
| calibrated interval width | 0.9 | 132 | 17.6 | 27.0 | 31.8 |
| calibrated interval width | 0.8 | 118 | 17.3 | 23.4 | 23.9 |
| calibrated interval width | 0.7 | 103 | 17.8 | 23.7 | 20.1 |
| calibrated interval width | 0.5 | 74 | 14.6 | 17.0 | 15.3 |
| oracle (true error) | 1.0 | 147 | 19.0 | 34.1 | 37.2 |
| oracle (true error) | 0.9 | 132 | 16.2 | 18.8 | 32.1 |
| oracle (true error) | 0.8 | 118 | 13.0 | 14.9 | 26.3 |
| oracle (true error) | 0.7 | 103 | 11.3 | 12.0 | 23.5 |
| oracle (true error) | 0.5 | 74 | 7.1 | 7.8 | 23.1 |
| random | 1.0 | 147 | 19.0 | 34.1 | 37.2 |
| random | 0.9 | 132 | 19.0 | 33.0 | 38.3 |
| random | 0.8 | 118 | 19.0 | 33.4 | 40.6 |
| random | 0.7 | 103 | 19.3 | 33.9 | 38.8 |
| random | 0.5 | 74 | 19.6 | 24.0 | 37.2 |

## Single-item safety (correction enabled, gate = >= 2 kept items)

| set | scans | scans_with_>=2_items | scans_changed | median_APE_run_meal_% | median_APE_with_correction_% |
|---|---|---|---|---|---|
| mf3d_heldout63 | 63 | 0 | 0 | 3.368498834121514 | 3.368498834121514 |
| nvc99 | 99 | 0 | 0 | 2.1734963418371334 | 2.1734963418371334 |
| nvd_test41 | 41 | 0 | 0 | 4.807699450217939 | 4.807699450217939 |
