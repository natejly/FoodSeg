# kcal paths, test bed 2 (plated MF3D scenes, offline re-pricing of the kcalgoal run): 35 scenes finished in all arms (16 dev / 19 test by scene-number rule)

frozen parameters (bed-1 TUNE): alpha 0.75, lam 0.1, tau 0.0; P6 names available: 3 files

per-scan total kcal APE, median [95% CI, scene bootstrap]; delta = paired difference of medians vs P1 per item (no prior) in the same condition

## all finished scenes (n=35)

| condition | path | median [CI] | mean | delta vs P1 item [CI] | n |
|---|---|---|---|---|---|
| truthvol | P1|item|noprior | 14.4 [11.2, 18.9] | 15.7 | +0.0 [+0.0, +0.0] | 35 |
| truthvol | P1|item|prior | 14.6 [10.1, 20.5] | 14.9 | +0.2 [-3.2, +3.5] | 35 |
| truthvol | P1|name|noprior | 14.4 [11.2, 18.9] | 15.7 | +0.0 [+0.0, +0.0] | 35 |
| truthvol | P2|item|noprior | 14.9 [12.2, 19.4] | 17.8 | +0.5 [+0.0, +5.5] | 35 |
| truthvol | P2|item|prior | 15.1 [10.7, 21.5] | 16.6 | +0.7 [-1.7, +6.4] | 35 |
| truthvol | P2|name|noprior | 14.9 [12.2, 19.4] | 17.8 | +0.5 [+0.0, +5.5] | 35 |
| truthvol | P5|item|noprior | 11.1 [7.6, 17.9] | 14.6 | -3.3 [-8.9, +4.4] | 35 |
| truthvol | P5|item|prior | 14.2 [6.9, 19.8] | 16.5 | -0.2 [-7.6, +6.3] | 35 |
| truthvol | P1|item|noprior|p6_nonstrict | 9.7 [7.6, 14.4] | 13.2 | -4.7 [-7.8, -0.2] | 35 |
| truthvol | P1|name|noprior|p6_nonstrict | 9.7 [7.6, 14.4] | 13.2 | -4.7 [-7.8, -0.2] | 35 |
| truthvol | P1|item|noprior|p6_always | 21.3 [11.8, 26.5] | 21.0 | +6.9 [-1.8, +12.1] | 35 |
| truthvol | P1|name|noprior|p6_always | 21.3 [11.8, 26.5] | 21.0 | +6.9 [-1.8, +12.1] | 35 |
| truthvol | P1|item|noprior|p6_composite | 12.1 [8.9, 18.6] | 15.1 | -2.3 [-5.2, +0.7] | 35 |
| truthvol | P1|name|noprior|p6_composite | 12.1 [8.9, 18.6] | 15.1 | -2.3 [-5.2, +0.7] | 35 |
| truthvol | P4a | 14.4 [11.2, 18.9] | 15.7 | +0.0 [-0.0, +0.0] | 35 |
| truthvol | P4b | nan [nan, nan] | nan | +nan [+nan, +nan] | 0 |
| truthvol | P4c | 16.6 [12.2, 26.7] | 21.2 | +2.2 [-2.2, +14.4] | 35 |
| truthvol | P4d | 14.4 [11.2, 18.9] | 15.7 | +0.0 [-0.0, +0.0] | 35 |
| vlm | STORED | 40.9 [31.4, 48.1] | 43.7 | -0.5 [-9.5, +5.7] | 35 |
| vlm | P1|item|noprior | 41.4 [32.4, 50.8] | 45.4 | +0.0 [+0.0, +0.0] | 35 |
| vlm | P1|item|prior | 36.5 [23.7, 47.8] | 43.5 | -4.9 [-12.4, +3.3] | 35 |
| vlm | P1|name|noprior | 41.4 [32.4, 50.8] | 45.4 | +0.0 [-0.0, +0.0] | 35 |
| vlm | P2|item|noprior | 44.2 [27.6, 50.8] | 45.5 | +2.8 [-10.1, +6.9] | 35 |
| vlm | P2|item|prior | 34.4 [23.1, 50.1] | 43.5 | -7.0 [-13.9, +3.6] | 35 |
| vlm | P2|name|noprior | 44.2 [27.6, 50.8] | 45.5 | +2.8 [-10.1, +6.9] | 35 |
| vlm | P5|item|noprior | 34.4 [22.7, 50.9] | 42.1 | -7.0 [-18.7, +7.7] | 35 |
| vlm | P5|item|prior | 34.4 [22.2, 56.7] | 43.4 | -7.0 [-21.2, +12.6] | 35 |
| vlm | P1|item|noprior|p6_nonstrict | 41.4 [30.9, 48.1] | 44.1 | +0.0 [-12.8, +6.7] | 35 |
| vlm | P1|name|noprior|p6_nonstrict | 41.4 [30.9, 48.1] | 44.1 | +0.0 [-12.8, +6.7] | 35 |
| vlm | P1|item|noprior|p6_always | 39.9 [30.6, 47.8] | 45.3 | -1.5 [-12.7, +6.7] | 35 |
| vlm | P1|name|noprior|p6_always | 39.9 [30.6, 47.8] | 45.3 | -1.5 [-12.7, +6.7] | 35 |
| vlm | P1|item|noprior|p6_composite | 41.4 [32.4, 50.8] | 45.5 | +0.0 [+0.0, +1.1] | 35 |
| vlm | P1|name|noprior|p6_composite | 41.4 [32.4, 50.8] | 45.5 | +0.0 [-0.0, +1.1] | 35 |
| vlm | P4a | 41.4 [32.4, 50.8] | 45.4 | +0.0 [-0.0, +0.0] | 35 |
| vlm | P4b | 41.4 [32.4, 48.8] | 45.1 | +0.0 [-5.6, +4.4] | 35 |
| vlm | P4c | 39.4 [29.9, 49.5] | 44.9 | -1.9 [-11.5, +5.3] | 35 |
| gtnames | STORED | 26.0 [12.5, 32.4] | 29.6 | +0.0 [-0.0, +0.0] | 35 |
| gtnames | P1|item|noprior | 26.0 [12.5, 32.4] | 30.0 | +0.0 [+0.0, +0.0] | 35 |
| gtnames | P1|item|prior | 22.4 [13.5, 33.9] | 29.3 | -3.6 [-8.8, +6.9] | 35 |
| gtnames | P1|name|noprior | 26.0 [12.5, 32.4] | 30.0 | +0.0 [-0.0, +0.0] | 35 |
| gtnames | P2|item|noprior | 24.3 [9.8, 33.4] | 28.7 | -1.7 [-13.0, +3.5] | 35 |
| gtnames | P2|item|prior | 20.4 [13.4, 31.0] | 28.5 | -5.6 [-11.9, +5.7] | 35 |
| gtnames | P2|name|noprior | 24.3 [9.8, 33.4] | 28.7 | -1.7 [-13.0, +3.5] | 35 |
| gtnames | P5|item|noprior | 27.8 [13.4, 39.7] | 32.8 | +1.8 [-8.7, +19.0] | 35 |
| gtnames | P5|item|prior | 26.7 [17.9, 44.9] | 36.4 | +0.7 [-7.5, +20.0] | 35 |
| gtnames | P1|item|noprior|p6_nonstrict | 27.7 [14.8, 32.4] | 30.2 | +1.7 [+0.0, +4.9] | 35 |
| gtnames | P1|name|noprior|p6_nonstrict | 27.7 [14.8, 32.4] | 30.2 | +1.7 [-0.0, +4.9] | 35 |
| gtnames | P1|item|noprior|p6_always | 20.0 [11.3, 30.2] | 25.3 | -6.0 [-14.4, +6.3] | 35 |
| gtnames | P1|name|noprior|p6_always | 20.0 [11.3, 30.2] | 25.3 | -6.0 [-14.4, +6.3] | 35 |
| gtnames | P1|item|noprior|p6_composite | 26.0 [12.5, 32.4] | 30.2 | +0.0 [+0.0, +1.1] | 35 |
| gtnames | P1|name|noprior|p6_composite | 26.0 [12.5, 32.4] | 30.2 | +0.0 [-0.0, +1.1] | 35 |
| gtnames | P4a | 26.0 [12.5, 32.4] | 30.0 | +0.0 [-0.0, +0.0] | 35 |
| gtnames | P4b | 24.8 [11.6, 35.1] | 30.0 | -1.2 [-10.2, +5.2] | 35 |
| gtnames | P4c | 24.4 [7.6, 32.4] | 29.3 | -1.6 [-14.3, +8.9] | 35 |
| gtnames | P4d | 9.4 [6.2, 26.6] | 18.0 | -16.6 [-24.1, +1.2] | 35 |
| gtmasks | STORED | 15.2 [6.7, 28.0] | 21.9 | +4.0 [-6.6, +16.0] | 35 |
| gtmasks | P1|item|noprior | 11.3 [6.7, 28.0] | 19.0 | +0.0 [+0.0, +0.0] | 35 |
| gtmasks | P1|item|prior | 15.2 [8.7, 21.7] | 19.1 | +3.9 [-7.3, +8.0] | 35 |
| gtmasks | P1|name|noprior | 11.3 [6.7, 28.0] | 19.0 | +0.0 [-0.0, +0.0] | 35 |
| gtmasks | P2|item|noprior | 12.8 [9.9, 27.6] | 19.2 | +1.6 [-5.0, +7.9] | 35 |
| gtmasks | P2|item|prior | 15.6 [9.9, 22.8] | 18.9 | +4.4 [-6.4, +8.3] | 35 |
| gtmasks | P2|name|noprior | 12.8 [9.9, 27.6] | 19.2 | +1.6 [-5.0, +7.9] | 35 |
| gtmasks | P5|item|noprior | 14.9 [7.5, 25.2] | 20.8 | +3.6 [-12.4, +13.7] | 35 |
| gtmasks | P5|item|prior | 18.0 [8.3, 33.0] | 22.8 | +6.7 [-10.0, +17.6] | 35 |
| gtmasks | P1|item|noprior|p6_nonstrict | 16.2 [6.7, 28.0] | 21.3 | +5.0 [-7.5, +14.8] | 35 |
| gtmasks | P1|name|noprior|p6_nonstrict | 16.2 [6.7, 28.0] | 21.3 | +5.0 [-7.5, +14.8] | 35 |
| gtmasks | P1|item|noprior|p6_always | 24.5 [15.5, 31.1] | 26.6 | +13.2 [+0.7, +19.6] | 35 |
| gtmasks | P1|name|noprior|p6_always | 24.5 [15.5, 31.1] | 26.6 | +13.2 [+0.7, +19.6] | 35 |
| gtmasks | P1|item|noprior|p6_composite | 17.2 [5.6, 28.8] | 21.6 | +5.9 [-3.0, +18.1] | 35 |
| gtmasks | P1|name|noprior|p6_composite | 17.2 [5.6, 28.8] | 21.6 | +5.9 [-3.0, +18.1] | 35 |
| gtmasks | P4a | 11.3 [6.7, 28.0] | 19.0 | +0.0 [-0.0, +0.0] | 35 |
| gtmasks | P4b | 11.4 [9.1, 24.5] | 18.8 | +0.1 [-9.8, +7.7] | 35 |
| gtmasks | P4c | 16.3 [7.2, 30.0] | 24.5 | +5.1 [-5.7, +17.5] | 35 |
| gtmasks | P4d | 13.8 [8.0, 28.5] | 19.1 | +2.5 [-12.6, +5.4] | 35 |

## TEST-numbered scenes only (n=19)

| condition | path | median [CI] | mean | delta vs P1 item [CI] | n |
|---|---|---|---|---|---|
| truthvol | P1|item|noprior | 15.1 [9.2, 20.8] | 16.4 | +0.0 [+0.0, +0.0] | 19 |
| truthvol | P1|item|prior | 14.6 [7.9, 21.0] | 14.8 | -0.5 [-6.7, +2.4] | 19 |
| truthvol | P1|name|noprior | 15.1 [9.2, 20.8] | 16.4 | +0.0 [+0.0, +0.0] | 19 |
| truthvol | P2|item|noprior | 15.1 [8.6, 26.9] | 18.2 | +0.0 [-0.6, +8.9] | 19 |
| truthvol | P2|item|prior | 15.1 [7.9, 21.5] | 16.5 | +0.0 [-3.5, +3.6] | 19 |
| truthvol | P2|name|noprior | 15.1 [8.6, 26.9] | 18.2 | +0.0 [-0.6, +8.9] | 19 |
| truthvol | P5|item|noprior | 14.6 [7.6, 18.7] | 14.5 | -0.5 [-10.3, +5.5] | 19 |
| truthvol | P5|item|prior | 15.1 [6.9, 24.7] | 16.9 | +0.0 [-9.5, +8.6] | 19 |
| truthvol | P1|item|noprior|p6_nonstrict | 9.7 [6.5, 19.7] | 13.2 | -5.4 [-11.4, +1.0] | 19 |
| truthvol | P1|name|noprior|p6_nonstrict | 9.7 [6.5, 19.7] | 13.2 | -5.4 [-11.4, +1.0] | 19 |
| truthvol | P1|item|noprior|p6_always | 23.3 [8.9, 28.6] | 20.6 | +8.2 [-9.0, +13.8] | 19 |
| truthvol | P1|name|noprior|p6_always | 23.3 [8.9, 28.6] | 20.6 | +8.2 [-9.0, +13.8] | 19 |
| truthvol | P1|item|noprior|p6_composite | 15.1 [8.9, 20.8] | 16.1 | +0.0 [-4.9, +0.7] | 19 |
| truthvol | P1|name|noprior|p6_composite | 15.1 [8.9, 20.8] | 16.1 | +0.0 [-4.9, +0.7] | 19 |
| truthvol | P4a | 15.1 [9.2, 20.8] | 16.4 | -0.0 [-0.0, +0.0] | 19 |
| truthvol | P4b | nan [nan, nan] | nan | +nan [+nan, +nan] | 0 |
| truthvol | P4c | 21.9 [14.6, 31.2] | 24.7 | +6.8 [-2.4, +19.6] | 19 |
| truthvol | P4d | 15.1 [9.2, 20.8] | 16.4 | -0.0 [-0.0, +0.0] | 19 |
| vlm | STORED | 35.2 [22.5, 50.9] | 44.7 | -4.3 [-16.7, +0.0] | 19 |
| vlm | P1|item|noprior | 39.4 [22.5, 56.2] | 47.0 | +0.0 [+0.0, +0.0] | 19 |
| vlm | P1|item|prior | 36.5 [18.9, 56.7] | 46.2 | -3.0 [-15.4, +5.8] | 19 |
| vlm | P1|name|noprior | 39.4 [22.5, 56.2] | 47.0 | -0.0 [-0.0, +0.0] | 19 |
| vlm | P2|item|noprior | 34.4 [21.5, 56.2] | 47.0 | -5.0 [-16.4, +10.0] | 19 |
| vlm | P2|item|prior | 34.4 [19.7, 56.7] | 46.2 | -5.0 [-17.0, +14.1] | 19 |
| vlm | P2|name|noprior | 34.4 [21.5, 56.2] | 47.0 | -5.0 [-16.4, +10.0] | 19 |
| vlm | P5|item|noprior | 47.2 [22.7, 56.2] | 48.2 | +7.7 [-13.7, +16.5] | 19 |
| vlm | P5|item|prior | 50.9 [22.8, 64.8] | 51.1 | +11.5 [-13.7, +27.1] | 19 |
| vlm | P1|item|noprior|p6_nonstrict | 33.7 [24.8, 48.1] | 41.7 | -5.7 [-22.5, +8.1] | 19 |
| vlm | P1|name|noprior|p6_nonstrict | 33.7 [24.8, 48.1] | 41.7 | -5.7 [-22.5, +8.1] | 19 |
| vlm | P1|item|noprior|p6_always | 34.1 [24.8, 43.1] | 43.7 | -5.4 [-22.1, +8.9] | 19 |
| vlm | P1|name|noprior|p6_always | 34.1 [24.8, 43.1] | 43.7 | -5.4 [-22.1, +8.9] | 19 |
| vlm | P1|item|noprior|p6_composite | 39.4 [22.5, 56.2] | 47.0 | +0.0 [+0.0, +1.1] | 19 |
| vlm | P1|name|noprior|p6_composite | 39.4 [22.5, 56.2] | 47.0 | -0.0 [-0.0, +1.1] | 19 |
| vlm | P4a | 39.4 [22.5, 56.2] | 47.0 | +0.0 [-0.0, +0.0] | 19 |
| vlm | P4b | 39.3 [29.9, 50.8] | 46.6 | -0.1 [-8.0, +7.5] | 19 |
| vlm | P4c | 36.5 [21.0, 54.4] | 45.5 | -2.9 [-19.8, +10.0] | 19 |
| gtnames | STORED | 17.0 [12.5, 31.4] | 26.5 | -0.0 [-0.0, +0.0] | 19 |
| gtnames | P1|item|noprior | 17.0 [12.5, 31.4] | 27.3 | +0.0 [+0.0, +0.0] | 19 |
| gtnames | P1|item|prior | 20.8 [13.1, 29.8] | 27.7 | +3.7 [-8.3, +8.8] | 19 |
| gtnames | P1|name|noprior | 17.0 [12.5, 31.4] | 27.3 | -0.0 [-0.0, +0.0] | 19 |
| gtnames | P2|item|noprior | 14.8 [9.8, 32.1] | 26.1 | -2.3 [-13.8, +5.7] | 19 |
| gtnames | P2|item|prior | 19.4 [12.5, 29.8] | 26.7 | +2.4 [-12.3, +7.4] | 19 |
| gtnames | P2|name|noprior | 14.8 [9.8, 32.1] | 26.1 | -2.3 [-13.8, +5.7] | 19 |
| gtnames | P5|item|noprior | 27.2 [12.5, 40.7] | 33.1 | +10.2 [-12.6, +23.7] | 19 |
| gtnames | P5|item|prior | 26.5 [12.5, 45.8] | 38.0 | +9.4 [-9.9, +30.8] | 19 |
| gtnames | P1|item|noprior|p6_nonstrict | 17.0 [13.7, 32.2] | 27.3 | +0.0 [+0.0, +7.6] | 19 |
| gtnames | P1|name|noprior|p6_nonstrict | 17.0 [13.7, 32.2] | 27.3 | -0.0 [-0.0, +7.6] | 19 |
| gtnames | P1|item|noprior|p6_always | 17.3 [9.8, 31.1] | 22.1 | +0.3 [-16.2, +11.4] | 19 |
| gtnames | P1|name|noprior|p6_always | 17.3 [9.8, 31.1] | 22.1 | +0.3 [-16.2, +11.4] | 19 |
| gtnames | P1|item|noprior|p6_composite | 17.0 [12.5, 31.4] | 27.3 | +0.0 [+0.0, +1.1] | 19 |
| gtnames | P1|name|noprior|p6_composite | 17.0 [12.5, 31.4] | 27.3 | -0.0 [-0.0, +1.1] | 19 |
| gtnames | P4a | 17.0 [12.5, 31.4] | 27.3 | -0.0 [-0.0, +0.0] | 19 |
| gtnames | P4b | 21.2 [11.2, 31.3] | 27.8 | +4.2 [-4.0, +7.5] | 19 |
| gtnames | P4c | 10.9 [6.0, 28.9] | 25.8 | -6.1 [-17.2, +10.7] | 19 |
| gtnames | P4d | 8.3 [6.2, 28.9] | 16.6 | -8.7 [-21.4, +11.8] | 19 |
| gtmasks | STORED | 12.2 [5.6, 25.8] | 19.1 | +2.3 [-13.6, +14.5] | 19 |
| gtmasks | P1|item|noprior | 9.9 [4.3, 28.8] | 16.0 | +0.0 [+0.0, +0.0] | 19 |
| gtmasks | P1|item|prior | 15.1 [4.9, 22.8] | 16.4 | +5.2 [-6.0, +9.5] | 19 |
| gtmasks | P1|name|noprior | 9.9 [4.3, 28.8] | 16.0 | +0.0 [+0.0, +0.0] | 19 |
| gtmasks | P2|item|noprior | 12.2 [5.3, 28.8] | 17.2 | +2.3 [-10.9, +7.9] | 19 |
| gtmasks | P2|item|prior | 13.9 [9.1, 22.8] | 17.1 | +4.0 [-9.8, +8.5] | 19 |
| gtmasks | P2|name|noprior | 12.2 [5.3, 28.8] | 17.2 | +2.3 [-10.9, +7.9] | 19 |
| gtmasks | P5|item|noprior | 20.6 [9.9, 25.2] | 18.9 | +10.7 [-10.4, +17.8] | 19 |
| gtmasks | P5|item|prior | 18.0 [9.9, 33.5] | 20.9 | +8.0 [-10.5, +23.2] | 19 |
| gtmasks | P1|item|noprior|p6_nonstrict | 15.6 [6.7, 25.1] | 18.7 | +5.7 [-12.6, +13.8] | 19 |
| gtmasks | P1|name|noprior|p6_nonstrict | 15.6 [6.7, 25.1] | 18.7 | +5.7 [-12.6, +13.8] | 19 |
| gtmasks | P1|item|noprior|p6_always | 19.2 [11.9, 37.6] | 24.7 | +9.2 [-8.2, +21.4] | 19 |
| gtmasks | P1|name|noprior|p6_always | 19.2 [11.9, 37.6] | 24.7 | +9.2 [-8.2, +21.4] | 19 |
| gtmasks | P1|item|noprior|p6_composite | 12.4 [4.3, 30.3] | 19.0 | +2.4 [+0.0, +17.6] | 19 |
| gtmasks | P1|name|noprior|p6_composite | 12.4 [4.3, 30.3] | 19.0 | +2.4 [+0.0, +17.6] | 19 |
| gtmasks | P4a | 9.9 [4.3, 28.8] | 16.0 | -0.0 [-0.0, +0.0] | 19 |
| gtmasks | P4b | 9.8 [7.7, 24.5] | 16.7 | -0.1 [-12.4, +11.5] | 19 |
| gtmasks | P4c | 12.6 [6.3, 36.8] | 22.2 | +2.7 [-11.2, +23.8] | 19 |
| gtmasks | P4d | 14.9 [4.9, 29.1] | 17.5 | +5.0 [-8.6, +11.4] | 19 |

reprice check: our P1 per-item total equals the stored run total within 1 % for 86 of 105 (scene, arm) pairs (differences = stored LLM kcal fallback / name fusion / generic items the offline re-pricer does not reproduce)

## energy-weighted error view (oracle names; share of true scan kcal)

- gtnames: median gross 61.3 %, net 22.1 %, pure misallocation 18.1 %, cancellation fraction median 0.35 (n=35 scenes)
- gtmasks: median gross 14.0 %, net 12.0 %, pure misallocation 2.9 %, cancellation fraction median 0.03 (n=35 scenes)
