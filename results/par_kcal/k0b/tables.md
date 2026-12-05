# K0b tables: mass and kcal of the frozen rule on MAIN's DEV item rows (EASY-single, plates only)

Cells: median APE in % with the 95 % interval of the family bootstrap (10 000 resamples, rng 20261205), then the median signed error in %. Mass and kcal lines use the primary mass population (`mass_prim`: DEV objects whose pool split is train or val, with a sheet weight, not mass_suspect); held-out pool meshes (amendment A1) and open-licence objects have volume lines only, in section A; the volume lines of the same table are on the same items. Volume lines on all scored DEV items (MAIN's population, gate GK2) are in section A. The path `blend` has re-fed lines only: the frozen chain has no such path, so there is no shipped line for it. On the carve path shipped and re-fed are the same number by construction (the reported volume is the carved volume).

Primary mass population: 20 objects in 9 families; with suspect weights included: 22 objects. Rows with the generic name `food` (SAM masks only): 17 of 240 primary rows.

## A. Volume of the four paths on all scored DEV items (MAIN's population)

### T0

| line | gt ip (n) | gt v3b (n) | sam ip (n) | sam v3b (n) |
|---|---|---|---|---|
| vol_stock | 16.1 [10.5, 23.5] (signed 12.7) n=46 | 12.3 [10.4, 16.1] (signed 10.5) n=46 | 18.2 [10.6, 25.1] (signed 12.5) n=46 | 13.6 [10.3, 18.8] (signed 10.4) n=46 |
| vol_carve | 16.5 [10.9, 23.5] (signed 12.9) n=46 | 12.8 [10.4, 16.3] (signed 10.7) n=46 | 18.6 [10.9, 26.1] (signed 13.6) n=46 | 15.4 [10.4, 19.1] (signed 10.5) n=46 |
| vol_plane | 7.7 [3.1, 12.1] (signed 0.7) n=46 | 5.8 [3.2, 8.5] (signed -0.1) n=46 | 7.9 [3.5, 13.5] (signed -0.2) n=46 | 5.6 [3.3, 11.8] (signed 0.4) n=46 |
| vol_blend | 7.0 [4.3, 14.8] (signed 3.6) n=46 | 6.0 [4.2, 9.9] (signed 2.3) n=46 | 8.1 [5.1, 15.5] (signed 3.0) n=46 | 5.7 [4.3, 10.1] (signed 3.2) n=46 |

### T2

| line | gt ip (n) | gt v3b (n) | sam ip (n) | sam v3b (n) |
|---|---|---|---|---|
| vol_stock | 9.4 [6.8, 17.7] (signed 4.5) n=46 | 13.2 [7.4, 21.7] (signed -3.6) n=46 | 13.6 [8.1, 19.6] (signed 4.2) n=46 | 14.5 [7.8, 27.8] (signed -2.9) n=46 |
| vol_carve | 9.4 [6.8, 17.7] (signed 4.5) n=46 | 13.6 [8.4, 21.7] (signed -3.6) n=46 | 13.6 [8.1, 19.6] (signed 4.2) n=46 | 15.0 [7.8, 27.8] (signed -2.9) n=46 |
| vol_plane | 7.7 [4.6, 12.0] (signed -0.6) n=46 | 6.8 [5.9, 9.6] (signed -3.0) n=46 | 8.4 [6.5, 14.3] (signed -3.1) n=46 | 7.4 [5.1, 8.6] (signed -4.4) n=46 |
| vol_blend | 7.4 [4.9, 12.5] (signed 1.0) n=46 | 9.7 [5.7, 12.3] (signed -4.6) n=46 | 10.9 [5.9, 14.0] (signed -1.2) n=46 | 8.6 [6.2, 15.2] (signed -5.5) n=46 |

### T6

| line | gt ip (n) | gt v3b (n) | sam ip (n) | sam v3b (n) |
|---|---|---|---|---|
| vol_stock | 7.0 [4.8, 10.8] (signed -0.1) n=46 | 10.7 [7.9, 19.0] (signed -1.2) n=46 | 9.7 [7.8, 14.2] (signed -3.8) n=46 | 20.0 [9.0, 27.5] (signed -6.9) n=46 |
| vol_carve | 10.4 [6.6, 14.0] (signed 4.2) n=46 | 15.3 [9.8, 21.6] (signed 5.0) n=46 | 13.1 [9.2, 17.5] (signed -1.7) n=46 | 22.2 [13.4, 35.0] (signed -3.2) n=46 |
| vol_plane | 9.5 [5.6, 14.3] (signed -4.8) n=46 | 8.6 [7.9, 12.3] (signed -3.3) n=46 | 13.5 [8.4, 18.3] (signed -10.4) n=46 | 9.2 [8.4, 13.5] (signed -5.6) n=46 |
| vol_blend | 9.1 [6.2, 12.6] (signed -2.0) n=46 | 8.7 [6.6, 12.4] (signed -0.3) n=46 | 12.8 [9.0, 17.3] (signed -9.3) n=46 | 11.1 [10.0, 14.1] (signed -6.7) n=46 |

## B. Mass and kcal lines, primary mass population (one table per capture)

### T0

| line | gt ip | gt v3b | sam ip | sam v3b |
|---|---|---|---|---|
| volume: stock | 11.7 [9.3, 38.3] (signed 11.7) | 10.5 [8.2, 15.7] (signed 10.4) | 13.2 [9.1, 34.2] (signed 10.9) | 10.4 [8.5, 18.8] (signed 8.9) |
| volume: carve | 11.7 [9.3, 38.3] (signed 11.7) | 10.5 [8.2, 15.7] (signed 10.4) | 13.2 [9.1, 34.2] (signed 10.9) | 10.4 [8.5, 18.8] (signed 8.9) |
| volume: plane | 4.2 [1.8, 25.2] (signed -0.3) | 4.6 [2.8, 11.1] (signed -1.9) | 6.7 [2.2, 25.4] (signed -1.7) | 4.3 [3.3, 13.0] (signed -2.0) |
| volume: blend | 5.7 [1.9, 28.4] (signed 1.9) | 4.8 [2.3, 9.3] (signed 1.2) | 6.2 [1.7, 28.4] (signed 1.0) | 5.0 [2.0, 10.8] (signed 1.3) |
| mass shipped: gate | 18.6 [6.3, 44.1] (signed 2.7) | 21.0 [9.5, 27.6] (signed 5.4) | 21.3 [6.0, 43.8] (signed -1.5) | 22.4 [9.6, 30.7] (signed -0.7) |
| mass shipped: carve | 18.6 [6.3, 44.1] (signed 2.7) | 21.0 [9.5, 27.6] (signed 5.4) | 21.3 [6.0, 43.8] (signed -1.5) | 22.4 [9.6, 30.7] (signed -0.7) |
| mass shipped: plane | 13.2 [6.4, 58.4] (signed -4.4) | 12.9 [7.2, 35.4] (signed -6.2) | 16.1 [13.1, 58.5] (signed -7.4) | 19.0 [11.2, 45.6] (signed -7.1) |
| mass re-fed: stock | 18.6 [6.3, 44.1] (signed 2.7) | 21.0 [9.5, 27.6] (signed 5.4) | 21.3 [6.0, 43.8] (signed -1.5) | 22.4 [9.6, 30.7] (signed -0.7) |
| mass re-fed: carve | 18.6 [6.3, 44.1] (signed 2.7) | 21.0 [9.5, 27.6] (signed 5.4) | 21.3 [6.0, 43.8] (signed -1.5) | 22.4 [9.6, 30.7] (signed -0.7) |
| mass re-fed: plane | 16.1 [7.9, 30.7] (signed -8.6) | 18.1 [7.4, 33.8] (signed -8.0) | 30.9 [9.3, 35.7] (signed -12.1) | 25.6 [9.4, 33.0] (signed -12.8) |
| mass re-fed: blend | 14.1 [6.0, 33.8] (signed -5.9) | 16.2 [7.2, 34.5] (signed -5.5) | 28.3 [7.1, 37.1] (signed -9.5) | 25.4 [7.8, 32.4] (signed -9.6) |
| mass density alone: true volume | 6.9 [2.7, 26.0] (signed -1.4) | 6.9 [2.7, 27.5] (signed -1.4) | 9.5 [3.9, 29.6] (signed -2.8) | 9.5 [3.9, 29.6] (signed -2.8) |
| kcal shipped: gate | 25.6 [14.5, 34.3] (signed -1.3) | 19.9 [6.5, 36.1] (signed -1.6) | 25.3 [15.4, 37.7] (signed -2.4) | 23.0 [6.1, 42.0] (signed -1.5) |
| kcal shipped: carve | 25.6 [14.5, 34.3] (signed -1.3) | 19.9 [6.5, 36.1] (signed -1.6) | 25.3 [15.4, 37.7] (signed -2.4) | 23.0 [6.1, 42.0] (signed -1.5) |
| kcal shipped: plane | 21.7 [9.7, 38.1] (signed -6.2) | 20.8 [11.6, 28.1] (signed -6.2) | 25.7 [12.3, 50.5] (signed 4.2) | 26.9 [8.2, 37.2] (signed 5.3) |
| kcal re-fed: stock | 25.6 [14.5, 34.3] (signed -1.3) | 19.9 [6.5, 36.1] (signed -1.6) | 25.3 [15.4, 37.7] (signed -2.4) | 23.0 [6.1, 42.0] (signed -1.5) |
| kcal re-fed: carve | 25.6 [14.5, 34.3] (signed -1.3) | 19.9 [6.5, 36.1] (signed -1.6) | 25.3 [15.4, 37.7] (signed -2.4) | 23.0 [6.1, 42.0] (signed -1.5) |
| kcal re-fed: plane | 22.1 [17.9, 36.5] (signed -17.9) | 21.4 [14.4, 38.2] (signed -16.5) | 23.5 [13.9, 37.8] (signed -9.5) | 20.2 [14.2, 39.3] (signed -9.3) |
| kcal re-fed: blend | 20.9 [17.2, 35.1] (signed -12.6) | 22.0 [11.9, 36.5] (signed -13.1) | 24.4 [14.4, 35.6] (signed -8.4) | 21.9 [11.1, 40.0] (signed -7.6) |
| kcal density alone: true volume | 15.4 [6.7, 34.7] (signed -13.6) | 15.4 [6.7, 34.7] (signed -13.6) | 14.9 [7.9, 36.9] (signed -9.1) | 14.9 [7.9, 36.9] (signed -9.1) |
| kcal lookup alone: true mass | 10.0 [3.3, 13.2] (signed -8.6) | 10.0 [3.3, 13.2] (signed -8.6) | 12.8 [8.6, 14.8] (signed -8.6) | 12.8 [8.6, 14.8] (signed -8.6) |
| volume seen by the shipped rule: gate | 11.7 [9.3, 38.3] (signed 11.7) | 10.5 [8.2, 15.7] (signed 10.4) | 13.2 [9.1, 34.2] (signed 10.9) | 10.4 [8.5, 18.8] (signed 8.9) |
| volume seen by the shipped rule: plane | 18.3 [9.6, 52.0] (signed 18.3) | 13.4 [7.2, 30.2] (signed 13.4) | 19.8 [12.4, 43.0] (signed 17.8) | 17.5 [10.0, 35.1] (signed 15.3) |
| N (mass lines) | 20 items / 9 families | 20 items / 9 families | 20 items / 9 families | 20 items / 9 families |

### T2

| line | gt ip | gt v3b | sam ip | sam v3b |
|---|---|---|---|---|
| volume: stock | 8.5 [4.4, 12.3] (signed 4.2) | 13.6 [5.3, 18.9] (signed -4.3) | 11.3 [6.6, 25.6] (signed 2.5) | 14.5 [4.8, 29.9] (signed -5.6) |
| volume: carve | 8.5 [4.4, 12.3] (signed 4.2) | 13.6 [5.3, 18.9] (signed -4.3) | 11.3 [6.6, 25.6] (signed 2.5) | 14.5 [4.8, 29.9] (signed -5.6) |
| volume: plane | 6.1 [3.6, 15.6] (signed -2.3) | 6.6 [4.2, 10.0] (signed -3.8) | 8.1 [4.2, 18.5] (signed -3.8) | 7.8 [5.1, 10.1] (signed -7.2) |
| volume: blend | 6.7 [2.6, 13.2] (signed -0.4) | 8.4 [4.3, 11.0] (signed -4.6) | 11.6 [4.7, 16.7] (signed -1.6) | 8.6 [4.1, 20.7] (signed -7.9) |
| mass shipped: gate | 11.9 [8.6, 21.7] (signed -6.1) | 15.8 [6.6, 36.4] (signed -13.5) | 19.2 [12.7, 34.2] (signed -13.1) | 24.6 [9.1, 45.7] (signed -23.9) |
| mass shipped: carve | 11.9 [8.6, 21.7] (signed -6.1) | 15.8 [6.6, 36.4] (signed -13.5) | 19.2 [12.7, 34.2] (signed -13.1) | 24.6 [9.1, 45.7] (signed -23.9) |
| mass shipped: plane | 16.8 [11.5, 38.9] (signed -9.7) | 14.8 [8.2, 24.4] (signed -8.6) | 17.8 [12.7, 38.3] (signed -12.7) | 15.7 [8.9, 34.3] (signed -13.5) |
| mass re-fed: stock | 11.9 [8.6, 21.7] (signed -6.1) | 15.8 [6.6, 36.4] (signed -13.5) | 19.2 [12.7, 34.2] (signed -13.1) | 24.6 [9.1, 45.7] (signed -23.9) |
| mass re-fed: carve | 11.9 [8.6, 21.7] (signed -6.1) | 15.8 [6.6, 36.4] (signed -13.5) | 19.2 [12.7, 34.2] (signed -13.1) | 24.6 [9.1, 45.7] (signed -23.9) |
| mass re-fed: plane | 16.6 [11.7, 33.0] (signed -13.1) | 18.2 [8.2, 27.5] (signed -10.8) | 25.5 [13.8, 33.1] (signed -15.6) | 22.0 [7.6, 36.6] (signed -22.0) |
| mass re-fed: blend | 15.8 [9.4, 27.0] (signed -11.3) | 14.6 [7.8, 29.0] (signed -8.4) | 22.9 [16.5, 27.1] (signed -17.6) | 20.6 [7.0, 38.3] (signed -20.6) |
| mass density alone: true volume | 6.9 [2.8, 27.5] (signed -1.4) | 6.9 [3.0, 26.0] (signed -1.4) | 11.0 [4.1, 27.5] (signed -7.6) | 9.5 [3.9, 27.5] (signed -7.6) |
| kcal shipped: gate | 22.1 [10.1, 22.8] (signed -8.1) | 29.2 [12.4, 42.8] (signed -17.6) | 22.0 [10.9, 37.6] (signed -8.5) | 34.6 [13.9, 57.3] (signed -16.6) |
| kcal shipped: carve | 22.1 [10.1, 22.8] (signed -8.1) | 29.2 [12.4, 42.8] (signed -17.6) | 22.0 [10.9, 37.6] (signed -8.5) | 34.6 [13.9, 57.3] (signed -16.6) |
| kcal shipped: plane | 20.9 [10.8, 31.6] (signed -10.7) | 19.3 [6.1, 27.6] (signed -6.1) | 30.8 [14.1, 41.1] (signed -1.3) | 23.6 [6.8, 41.2] (signed -15.2) |
| kcal re-fed: stock | 22.1 [10.1, 22.8] (signed -8.1) | 29.2 [12.4, 42.8] (signed -17.6) | 22.0 [10.9, 37.6] (signed -8.5) | 34.6 [13.9, 57.3] (signed -16.6) |
| kcal re-fed: carve | 22.1 [10.1, 22.8] (signed -8.1) | 29.2 [12.4, 42.8] (signed -17.6) | 22.0 [10.9, 37.6] (signed -8.5) | 34.6 [13.9, 57.3] (signed -16.6) |
| kcal re-fed: plane | 23.2 [11.6, 33.0] (signed -19.7) | 18.8 [8.8, 32.6] (signed -17.9) | 26.0 [11.6, 38.9] (signed -11.8) | 28.1 [17.1, 42.3] (signed -19.2) |
| kcal re-fed: blend | 22.4 [12.2, 33.2] (signed -14.2) | 18.6 [16.4, 35.3] (signed -17.0) | 23.5 [13.4, 37.2] (signed -11.0) | 28.7 [17.3, 46.5] (signed -17.9) |
| kcal density alone: true volume | 15.4 [6.7, 34.7] (signed -13.6) | 15.4 [6.7, 34.7] (signed -13.6) | 15.5 [9.1, 37.0] (signed -9.1) | 15.4 [7.9, 36.9] (signed -9.1) |
| kcal lookup alone: true mass | 10.0 [3.3, 13.2] (signed -8.6) | 10.0 [3.3, 13.2] (signed -8.6) | 12.8 [4.7, 30.3] (signed -8.6) | 10.0 [3.3, 14.8] (signed -8.6) |
| volume seen by the shipped rule: gate | 8.5 [4.4, 12.3] (signed 4.2) | 13.6 [5.3, 18.9] (signed -4.3) | 11.3 [6.6, 25.6] (signed 2.5) | 14.5 [4.8, 29.9] (signed -5.6) |
| volume seen by the shipped rule: plane | 19.1 [12.6, 34.8] (signed 14.2) | 13.9 [10.8, 15.6] (signed 8.7) | 18.2 [8.3, 36.0] (signed 9.8) | 13.7 [11.2, 18.4] (signed 7.2) |
| N (mass lines) | 20 items / 9 families | 20 items / 9 families | 20 items / 9 families | 20 items / 9 families |

### T6

| line | gt ip | gt v3b | sam ip | sam v3b |
|---|---|---|---|---|
| volume: stock | 6.5 [3.7, 12.2] (signed 1.2) | 9.3 [6.8, 13.6] (signed -1.2) | 9.0 [4.6, 13.9] (signed -2.5) | 19.1 [8.2, 36.9] (signed -10.5) |
| volume: carve | 7.0 [3.7, 12.2] (signed 2.5) | 9.3 [7.0, 30.8] (signed 1.5) | 9.8 [5.9, 21.0] (signed -2.5) | 23.0 [8.2, 43.7] (signed -7.1) |
| volume: plane | 11.1 [4.4, 17.5] (signed -6.7) | 11.0 [8.4, 12.8] (signed -9.3) | 15.6 [7.0, 19.4] (signed -12.7) | 12.0 [8.9, 15.6] (signed -8.8) |
| volume: blend | 9.5 [5.3, 14.4] (signed -5.2) | 9.5 [7.8, 15.2] (signed -7.4) | 13.5 [9.0, 19.2] (signed -9.3) | 12.6 [10.5, 22.5] (signed -10.5) |
| mass shipped: gate | 11.5 [8.1, 17.2] (signed -6.3) | 25.8 [8.7, 34.6] (signed -15.0) | 17.4 [12.5, 36.8] (signed -14.6) | 31.8 [11.9, 46.3] (signed -25.4) |
| mass shipped: carve | 10.6 [7.8, 17.2] (signed -4.0) | 24.9 [8.7, 34.6] (signed -15.0) | 17.4 [9.3, 36.8] (signed -13.1) | 31.9 [11.9, 46.3] (signed -26.0) |
| mass shipped: plane | 19.6 [14.9, 28.3] (signed -12.9) | 15.6 [12.2, 23.6] (signed -13.0) | 24.6 [18.7, 40.2] (signed -17.2) | 19.3 [8.1, 25.3] (signed -13.8) |
| mass re-fed: stock | 11.5 [8.1, 31.3] (signed -6.3) | 23.0 [8.7, 28.9] (signed -15.0) | 18.1 [12.5, 36.8] (signed -15.5) | 31.8 [11.9, 43.5] (signed -26.0) |
| mass re-fed: carve | 10.6 [7.8, 17.2] (signed -4.0) | 24.9 [8.7, 34.6] (signed -15.0) | 17.4 [9.3, 36.8] (signed -13.1) | 31.9 [11.9, 46.3] (signed -26.0) |
| mass re-fed: plane | 20.8 [13.4, 22.4] (signed -19.3) | 19.1 [14.1, 24.4] (signed -14.9) | 24.2 [19.6, 33.3] (signed -22.4) | 22.4 [13.1, 37.0] (signed -17.6) |
| mass re-fed: blend | 18.2 [10.5, 24.5] (signed -17.7) | 22.0 [11.4, 23.8] (signed -17.4) | 23.0 [17.4, 36.0] (signed -20.7) | 23.4 [9.8, 38.0] (signed -20.1) |
| mass density alone: true volume | 6.9 [2.7, 27.5] (signed -1.4) | 6.9 [2.7, 27.5] (signed -1.4) | 7.4 [3.9, 27.5] (signed -2.8) | 7.4 [3.9, 27.5] (signed -2.8) |
| kcal shipped: gate | 22.3 [11.1, 25.5] (signed -12.5) | 26.8 [18.6, 34.3] (signed -22.6) | 25.7 [19.5, 43.1] (signed -22.7) | 35.9 [25.9, 48.8] (signed -33.6) |
| kcal shipped: carve | 19.8 [9.7, 25.5] (signed -9.7) | 26.8 [18.6, 34.3] (signed -22.6) | 25.7 [15.5, 43.1] (signed -15.5) | 35.9 [25.9, 48.8] (signed -34.8) |
| kcal shipped: plane | 17.9 [10.0, 35.9] (signed -10.0) | 21.3 [12.5, 31.4] (signed -15.0) | 35.2 [12.7, 40.4] (signed -15.3) | 28.6 [5.2, 32.2] (signed -14.1) |
| kcal re-fed: stock | 22.3 [11.1, 35.7] (signed -12.5) | 26.8 [18.6, 35.0] (signed -22.6) | 26.4 [19.5, 43.1] (signed -25.5) | 44.2 [23.4, 48.8] (signed -34.8) |
| kcal re-fed: carve | 19.8 [9.7, 25.5] (signed -9.7) | 26.8 [18.6, 34.3] (signed -22.6) | 25.7 [15.5, 43.1] (signed -15.5) | 35.9 [25.9, 48.8] (signed -34.8) |
| kcal re-fed: plane | 20.7 [9.0, 34.4] (signed -19.6) | 24.2 [20.0, 31.9] (signed -22.1) | 33.5 [12.7, 47.5] (signed -27.6) | 30.7 [19.6, 42.9] (signed -24.0) |
| kcal re-fed: blend | 19.4 [11.0, 30.7] (signed -17.9) | 24.5 [21.0, 31.0] (signed -22.8) | 30.8 [15.6, 45.6] (signed -27.2) | 32.6 [19.9, 44.8] (signed -23.1) |
| kcal density alone: true volume | 15.4 [6.7, 34.7] (signed -13.6) | 15.4 [6.7, 34.7] (signed -13.6) | 15.5 [7.9, 35.2] (signed -13.6) | 15.5 [7.9, 35.2] (signed -13.6) |
| kcal lookup alone: true mass | 10.0 [3.3, 13.2] (signed -8.6) | 10.0 [3.3, 13.2] (signed -8.6) | 10.0 [3.3, 13.2] (signed -8.6) | 10.0 [3.3, 13.2] (signed -8.6) |
| volume seen by the shipped rule: gate | 7.0 [3.7, 12.2] (signed 2.5) | 9.3 [5.8, 27.9] (signed 1.5) | 9.8 [5.9, 21.0] (signed -2.5) | 23.0 [8.2, 40.3] (signed -7.1) |
| volume seen by the shipped rule: plane | 20.3 [15.7, 26.0] (signed 12.5) | 13.6 [7.4, 20.6] (signed 5.5) | 21.7 [16.2, 29.9] (signed -0.3) | 12.1 [6.5, 20.1] (signed 5.4) |
| N (mass lines) | 20 items / 9 families | 20 items / 9 families | 20 items / 9 families | 20 items / 9 families |

## C. Paired differences, re-fed minus shipped (primary mass population)

dM = difference of the medians of APE (re-fed minus shipped), dD = median of the per-item APE differences, both with the family-bootstrap interval; DISAGREE when their signs differ (no better / worse word is printed then). `kind` = shipped kind of the name: `single` against all others. Path `carve` is identical by construction (see gates.json); `blend_vs_gate` compares the blend re-fed with the shipped gate path (the blend has no shipped line).

### mass

| masks | cap | sensor | kind | path | n/fam | shipped | re-fed | dM [95 %] | dD [95 %] | flag |
|---|---|---|---|---|---|---|---|---|---|---|
| gt | T0 | ip | all | blend_vs_gate | 20/9 | 18.6 | 14.1 | -4.5 [-11.0, 5.2] | 0.4 [-10.7, 4.9] | DISAGREE |
| gt | T0 | ip | all | gate | 20/9 | 18.6 | 18.6 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T0 | ip | all | plane | 20/9 | 13.2 | 16.1 | 2.9 [-19.2, 17.2] | -1.8 [-21.4, 12.4] | DISAGREE |
| gt | T0 | ip | other | blend_vs_gate | 14/6 | 24.6 | 29.6 | 5.0 [-10.3, 5.2] | 2.6 [-10.3, 4.9] |  |
| gt | T0 | ip | other | gate | 14/6 | 24.6 | 24.6 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T0 | ip | other | plane | 14/6 | 15.8 | 30.5 | 14.8 [-27.8, 17.5] | 10.1 [-27.9, 12.5] |  |
| gt | T0 | ip | single | blend_vs_gate | 6/3 | 11.1 | 5.7 | -5.4 [-14.1, 5.0] | -5.8 [-13.0, 5.0] |  |
| gt | T0 | ip | single | gate | 6/3 | 11.1 | 11.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T0 | ip | single | plane | 6/3 | 9.8 | 5.8 | -4.0 [-5.2, -2.9] | -4.7 [-4.7, -2.9] |  |
| gt | T0 | v3b | all | blend_vs_gate | 20/9 | 21.0 | 16.2 | -4.8 [-11.6, 10.6] | -0.9 [-9.1, 2.0] |  |
| gt | T0 | v3b | all | gate | 20/9 | 21.0 | 21.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T0 | v3b | all | plane | 20/9 | 12.9 | 18.1 | 5.2 [-12.3, 12.5] | 1.9 [-15.9, 12.2] |  |
| gt | T0 | v3b | other | blend_vs_gate | 14/6 | 23.9 | 26.3 | 2.4 [-1.0, 10.7] | 0.8 [-1.5, 3.8] |  |
| gt | T0 | v3b | other | gate | 14/6 | 23.9 | 23.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T0 | v3b | other | plane | 14/6 | 21.5 | 26.8 | 5.3 [-18.5, 13.6] | 11.2 [-25.6, 12.5] |  |
| gt | T0 | v3b | single | blend_vs_gate | 6/3 | 11.0 | 4.0 | -7.0 [-13.7, -4.9] | -9.9 [-13.0, -6.3] |  |
| gt | T0 | v3b | single | gate | 6/3 | 11.0 | 11.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T0 | v3b | single | plane | 6/3 | 7.2 | 2.9 | -4.3 [-5.8, 1.9] | -4.5 [-5.4, 1.9] |  |
| gt | T2 | ip | all | blend_vs_gate | 20/9 | 11.9 | 15.8 | 3.9 [-0.5, 14.7] | 0.2 [-1.6, 1.8] |  |
| gt | T2 | ip | all | gate | 20/9 | 11.9 | 11.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T2 | ip | all | plane | 20/9 | 16.8 | 16.6 | -0.1 [-13.3, 13.4] | -6.6 [-16.5, 13.1] |  |
| gt | T2 | ip | other | blend_vs_gate | 14/6 | 17.4 | 25.5 | 8.1 [-1.8, 13.3] | 0.6 [-1.3, 2.6] |  |
| gt | T2 | ip | other | gate | 14/6 | 17.4 | 17.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T2 | ip | other | plane | 14/6 | 16.8 | 26.5 | 9.7 [-21.5, 16.3] | 10.3 [-22.4, 13.9] |  |
| gt | T2 | ip | single | blend_vs_gate | 6/3 | 8.5 | 7.1 | -1.4 [-7.8, 3.5] | -1.5 [-6.9, 2.3] |  |
| gt | T2 | ip | single | gate | 6/3 | 8.5 | 8.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T2 | ip | single | plane | 6/3 | 15.7 | 6.5 | -9.1 [-10.5, -7.2] | -7.5 [-9.1, -7.2] |  |
| gt | T2 | v3b | all | blend_vs_gate | 20/9 | 15.8 | 14.6 | -1.1 [-10.4, 4.1] | -1.7 [-8.6, 0.7] |  |
| gt | T2 | v3b | all | gate | 20/9 | 15.8 | 15.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T2 | v3b | all | plane | 20/9 | 14.8 | 18.2 | 3.5 [-10.6, 12.0] | 6.3 [-17.4, 11.9] |  |
| gt | T2 | v3b | other | blend_vs_gate | 14/6 | 25.3 | 19.2 | -6.1 [-17.0, 4.1] | -3.0 [-7.8, 2.7] |  |
| gt | T2 | v3b | other | gate | 14/6 | 25.3 | 25.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T2 | v3b | other | plane | 14/6 | 21.7 | 20.9 | -0.8 [-19.3, 14.9] | 11.2 [-17.6, 12.4] | DISAGREE |
| gt | T2 | v3b | single | blend_vs_gate | 6/3 | 6.1 | 4.2 | -1.9 [-10.2, 0.7] | -0.4 [-10.1, 1.1] |  |
| gt | T2 | v3b | single | gate | 6/3 | 6.1 | 6.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T2 | v3b | single | plane | 6/3 | 13.6 | 5.3 | -8.3 [-9.7, -0.9] | -8.8 [-9.3, -0.9] |  |
| gt | T6 | ip | all | blend_vs_gate | 20/9 | 11.5 | 18.2 | 6.7 [1.6, 9.8] | 4.3 [0.5, 7.1] |  |
| gt | T6 | ip | all | gate | 20/9 | 11.5 | 11.5 | 0.0 [0.0, 14.2] | 0.0 [0.0, 0.0] |  |
| gt | T6 | ip | all | plane | 20/9 | 19.6 | 20.8 | 1.2 [-10.7, 6.5] | -4.4 [-19.3, 13.2] | DISAGREE |
| gt | T6 | ip | other | blend_vs_gate | 14/6 | 16.6 | 20.0 | 3.5 [-10.0, 8.5] | 3.3 [-1.7, 5.7] |  |
| gt | T6 | ip | other | gate | 14/6 | 16.6 | 17.2 | 0.6 [0.0, 15.4] | 0.0 [0.0, 0.0] |  |
| gt | T6 | ip | other | plane | 14/6 | 19.0 | 21.5 | 2.4 [-17.1, 15.4] | 10.7 [-21.4, 13.8] |  |
| gt | T6 | ip | single | blend_vs_gate | 6/3 | 7.0 | 12.8 | 5.8 [-2.2, 14.9] | 5.8 [-2.2, 10.0] |  |
| gt | T6 | ip | single | gate | 6/3 | 7.0 | 7.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T6 | ip | single | plane | 6/3 | 22.9 | 16.2 | -6.7 [-8.4, -5.5] | -6.8 [-8.4, -5.5] |  |
| gt | T6 | v3b | all | blend_vs_gate | 20/9 | 25.8 | 22.0 | -3.8 [-12.6, 6.7] | -1.0 [-7.7, 4.9] |  |
| gt | T6 | v3b | all | gate | 20/9 | 25.8 | 23.0 | -2.8 [-11.0, 1.1] | 0.0 [0.0, 0.0] |  |
| gt | T6 | v3b | all | plane | 20/9 | 15.6 | 19.1 | 3.6 [-6.8, 11.0] | 9.0 [-8.0, 13.4] |  |
| gt | T6 | v3b | other | blend_vs_gate | 14/6 | 28.0 | 23.1 | -4.9 [-12.7, -0.6] | -1.7 [-4.4, 0.2] |  |
| gt | T6 | v3b | other | gate | 14/6 | 28.0 | 28.0 | 0.0 [-6.8, 1.8] | 0.0 [0.0, 0.0] |  |
| gt | T6 | v3b | other | plane | 14/6 | 14.0 | 23.1 | 9.1 [-13.7, 15.0] | 12.0 [0.5, 13.5] |  |
| gt | T6 | v3b | single | blend_vs_gate | 6/3 | 6.7 | 9.7 | 3.0 [-18.7, 6.3] | 2.3 [-18.7, 6.3] |  |
| gt | T6 | v3b | single | gate | 6/3 | 6.7 | 6.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T6 | v3b | single | plane | 6/3 | 18.1 | 12.5 | -5.6 [-8.5, 1.8] | -8.2 [-8.3, -0.6] |  |
| sam | T0 | ip | all | blend_vs_gate | 20/9 | 21.3 | 28.3 | 7.0 [-9.9, 16.1] | 3.3 [-6.0, 5.0] |  |
| sam | T0 | ip | all | gate | 20/9 | 21.3 | 21.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T0 | ip | all | plane | 20/9 | 16.1 | 30.9 | 14.7 [-22.8, 17.4] | -2.5 [-21.6, 12.4] | DISAGREE |
| sam | T0 | ip | other | blend_vs_gate | 15/7 | 28.7 | 30.5 | 1.8 [-9.9, 15.1] | 3.4 [-9.9, 5.7] |  |
| sam | T0 | ip | other | gate | 15/7 | 28.7 | 28.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T0 | ip | other | plane | 15/7 | 18.7 | 31.1 | 12.4 [-26.6, 18.0] | 11.1 [-27.8, 14.0] |  |
| sam | T0 | ip | single | blend_vs_gate | 5/3 | 6.0 | 6.6 | 0.6 [-14.9, 4.8] | 3.1 [-14.9, 4.8] |  |
| sam | T0 | ip | single | gate | 5/3 | 6.0 | 6.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T0 | ip | single | plane | 5/3 | 13.3 | 9.1 | -4.2 [-6.1, -1.1] | -4.4 [-6.1, -1.1] |  |
| sam | T0 | v3b | all | blend_vs_gate | 20/9 | 22.4 | 25.4 | 2.9 [-4.1, 9.9] | 1.5 [-2.2, 4.4] |  |
| sam | T0 | v3b | all | gate | 20/9 | 22.4 | 22.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T0 | v3b | all | plane | 20/9 | 19.0 | 25.6 | 6.6 [-17.0, 15.0] | -0.9 [-19.5, 12.4] | DISAGREE |
| sam | T0 | v3b | other | blend_vs_gate | 15/7 | 26.4 | 29.0 | 2.7 [-1.6, 10.5] | 2.5 [-1.2, 6.3] |  |
| sam | T0 | v3b | other | gate | 15/7 | 26.4 | 26.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T0 | v3b | other | plane | 15/7 | 21.4 | 32.3 | 11.0 [-19.0, 15.0] | 10.9 [-24.7, 13.0] |  |
| sam | T0 | v3b | single | blend_vs_gate | 5/3 | 10.2 | 6.1 | -4.1 [-13.2, 1.7] | -8.4 [-13.2, 1.7] |  |
| sam | T0 | v3b | single | gate | 5/3 | 10.2 | 10.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T0 | v3b | single | plane | 5/3 | 7.8 | 3.7 | -4.1 [-5.4, -0.7] | -4.3 [-4.8, -0.7] |  |
| sam | T2 | ip | all | blend_vs_gate | 20/9 | 19.2 | 22.9 | 3.6 [-10.2, 10.9] | 0.9 [-2.2, 2.0] |  |
| sam | T2 | ip | all | gate | 20/9 | 19.2 | 19.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T2 | ip | all | plane | 20/9 | 17.8 | 25.5 | 7.8 [-10.6, 14.1] | 5.4 [-10.3, 14.1] |  |
| sam | T2 | ip | other | blend_vs_gate | 15/7 | 23.2 | 24.9 | 1.7 [-9.7, 11.9] | 0.9 [0.3, 3.4] |  |
| sam | T2 | ip | other | gate | 15/7 | 23.2 | 23.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T2 | ip | other | plane | 15/7 | 16.0 | 26.3 | 10.3 [-22.4, 16.2] | 9.5 [-22.9, 14.2] |  |
| sam | T2 | ip | single | blend_vs_gate | 5/3 | 12.7 | 15.1 | 2.4 [-15.5, 3.2] | -2.4 [-8.6, 2.4] | DISAGREE |
| sam | T2 | ip | single | gate | 5/3 | 12.7 | 12.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T2 | ip | single | plane | 5/3 | 20.7 | 13.1 | -7.5 [-10.3, -4.6] | -5.7 [-10.3, -4.6] |  |
| sam | T2 | v3b | all | blend_vs_gate | 20/9 | 24.6 | 20.6 | -4.0 [-19.9, 4.9] | -0.7 [-5.0, 1.1] |  |
| sam | T2 | v3b | all | gate | 20/9 | 24.6 | 24.6 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T2 | v3b | all | plane | 20/9 | 15.7 | 22.0 | 6.2 [-8.6, 19.3] | 10.5 [-8.8, 12.8] |  |
| sam | T2 | v3b | other | blend_vs_gate | 15/7 | 39.7 | 23.9 | -15.9 [-24.2, 3.9] | -0.3 [-7.6, 3.3] |  |
| sam | T2 | v3b | other | gate | 15/7 | 39.7 | 39.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T2 | v3b | other | plane | 15/7 | 16.2 | 23.9 | 7.7 [-5.3, 20.1] | 11.7 [10.1, 13.9] |  |
| sam | T2 | v3b | single | blend_vs_gate | 5/3 | 5.4 | 6.6 | 1.2 [-10.3, 1.6] | -1.1 [-10.3, 0.6] | DISAGREE |
| sam | T2 | v3b | single | gate | 5/3 | 5.4 | 5.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T2 | v3b | single | plane | 5/3 | 14.0 | 5.2 | -8.8 [-9.7, -1.8] | -8.8 [-9.6, -1.8] |  |
| sam | T6 | ip | all | blend_vs_gate | 20/9 | 17.4 | 23.0 | 5.6 [-2.6, 9.3] | 4.2 [0.2, 7.1] |  |
| sam | T6 | ip | all | gate | 20/9 | 17.4 | 18.1 | 0.7 [0.0, 12.8] | 0.0 [0.0, 0.0] |  |
| sam | T6 | ip | all | plane | 20/9 | 24.6 | 24.2 | -0.4 [-12.5, 11.5] | 2.6 [-7.9, 10.6] | DISAGREE |
| sam | T6 | ip | other | blend_vs_gate | 14/6 | 22.3 | 24.1 | 1.8 [-3.6, 6.4] | 2.9 [-2.0, 5.0] |  |
| sam | T6 | ip | other | gate | 14/6 | 22.3 | 28.3 | 6.0 [0.0, 12.1] | 0.0 [0.0, 0.0] |  |
| sam | T6 | ip | other | plane | 14/6 | 20.7 | 26.6 | 5.9 [-15.8, 16.2] | 10.4 [-16.5, 13.7] |  |
| sam | T6 | ip | single | blend_vs_gate | 6/3 | 9.4 | 18.6 | 9.2 [-0.5, 10.4] | 6.8 [-0.5, 10.4] |  |
| sam | T6 | ip | single | gate | 6/3 | 9.4 | 9.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T6 | ip | single | plane | 6/3 | 27.3 | 21.8 | -5.5 [-8.3, 0.4] | -5.5 [-8.3, 0.4] |  |
| sam | T6 | v3b | all | blend_vs_gate | 20/9 | 31.8 | 23.4 | -8.3 [-19.3, 6.3] | -3.5 [-13.3, 3.1] |  |
| sam | T6 | v3b | all | gate | 20/9 | 31.8 | 31.8 | 0.0 [-10.7, 9.2] | 0.0 [0.0, 0.0] |  |
| sam | T6 | v3b | all | plane | 20/9 | 19.3 | 22.4 | 3.1 [-7.1, 14.1] | 10.1 [-7.1, 13.6] |  |
| sam | T6 | v3b | other | blend_vs_gate | 14/6 | 36.4 | 28.1 | -8.3 [-21.8, 9.3] | -5.6 [-16.2, -1.1] |  |
| sam | T6 | v3b | other | gate | 14/6 | 36.4 | 36.4 | 0.0 [-10.7, 9.2] | 0.0 [0.0, 0.0] |  |
| sam | T6 | v3b | other | plane | 14/6 | 18.0 | 23.9 | 6.0 [-5.5, 16.6] | 12.4 [3.5, 14.1] |  |
| sam | T6 | v3b | single | blend_vs_gate | 6/3 | 9.2 | 9.7 | 0.6 [-18.3, 6.0] | -0.1 [-18.3, 3.4] | DISAGREE |
| sam | T6 | v3b | single | gate | 6/3 | 9.2 | 9.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T6 | v3b | single | plane | 6/3 | 19.3 | 12.0 | -7.3 [-9.1, 9.7] | -7.8 [-8.4, -0.1] |  |

### kcal

| masks | cap | sensor | kind | path | n/fam | shipped | re-fed | dM [95 %] | dD [95 %] | flag |
|---|---|---|---|---|---|---|---|---|---|---|
| gt | T0 | ip | all | blend_vs_gate | 19/9 | 25.6 | 20.9 | -4.7 [-13.1, 5.3] | 3.4 [-9.8, 4.5] | DISAGREE |
| gt | T0 | ip | all | gate | 19/9 | 25.6 | 25.6 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T0 | ip | all | plane | 19/9 | 21.7 | 22.1 | 0.4 [-15.2, 13.6] | 7.9 [-21.4, 12.4] |  |
| gt | T0 | ip | other | blend_vs_gate | 14/6 | 28.1 | 25.6 | -2.5 [-11.3, 6.4] | 3.6 [-9.2, 4.5] | DISAGREE |
| gt | T0 | ip | other | gate | 14/6 | 28.1 | 28.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T0 | ip | other | plane | 14/6 | 22.2 | 24.3 | 2.1 [-16.0, 14.8] | 10.5 [-24.4, 15.2] |  |
| gt | T0 | ip | single | blend_vs_gate | 5/3 | 15.5 | 19.8 | 4.2 [-16.8, 5.3] | -9.8 [-14.7, 4.8] | DISAGREE |
| gt | T0 | ip | single | gate | 5/3 | 15.5 | 15.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T0 | ip | single | plane | 5/3 | 9.7 | 17.9 | 8.2 [-5.7, 8.8] | -4.0 [-5.7, 8.0] | DISAGREE |
| gt | T0 | v3b | all | blend_vs_gate | 19/9 | 19.9 | 22.0 | 2.2 [-10.3, 7.1] | 3.0 [-3.2, 6.8] |  |
| gt | T0 | v3b | all | gate | 19/9 | 19.9 | 19.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T0 | v3b | all | plane | 19/9 | 20.8 | 21.4 | 0.6 [-10.2, 12.9] | 8.7 [-17.5, 11.8] |  |
| gt | T0 | v3b | other | blend_vs_gate | 14/6 | 21.9 | 23.2 | 1.3 [-1.9, 9.8] | 3.5 [-1.4, 5.3] |  |
| gt | T0 | v3b | other | gate | 14/6 | 21.9 | 21.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T0 | v3b | other | plane | 14/6 | 24.9 | 24.9 | 0.1 [-13.7, 15.1] | 10.8 [-22.3, 15.1] |  |
| gt | T0 | v3b | single | blend_vs_gate | 5/3 | 8.7 | 15.5 | 6.8 [-15.5, 7.5] | -3.2 [-14.7, 7.4] | DISAGREE |
| gt | T0 | v3b | single | gate | 5/3 | 8.7 | 8.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T0 | v3b | single | plane | 5/3 | 12.5 | 16.5 | 4.0 [-5.1, 8.9] | -4.3 [-5.1, 8.9] | DISAGREE |
| gt | T2 | ip | all | blend_vs_gate | 19/9 | 22.1 | 22.4 | 0.2 [-6.2, 10.3] | 2.0 [-1.1, 2.9] |  |
| gt | T2 | ip | all | gate | 19/9 | 22.1 | 22.1 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T2 | ip | all | plane | 19/9 | 20.9 | 23.2 | 2.3 [-14.5, 12.2] | 9.0 [-19.5, 12.5] |  |
| gt | T2 | ip | other | blend_vs_gate | 14/6 | 20.7 | 22.8 | 2.1 [-2.2, 15.7] | 1.9 [-0.6, 2.9] |  |
| gt | T2 | ip | other | gate | 14/6 | 20.7 | 20.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T2 | ip | other | plane | 14/6 | 23.0 | 23.4 | 0.3 [-17.4, 13.7] | 9.4 [-19.7, 12.9] |  |
| gt | T2 | ip | single | blend_vs_gate | 5/3 | 22.7 | 16.6 | -6.1 [-9.2, 3.1] | 2.0 [-7.8, 3.1] | DISAGREE |
| gt | T2 | ip | single | gate | 5/3 | 22.7 | 22.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T2 | ip | single | plane | 5/3 | 15.0 | 14.5 | -0.5 [-8.7, 11.0] | -5.1 [-8.7, 10.2] |  |
| gt | T2 | v3b | all | blend_vs_gate | 19/9 | 29.2 | 18.6 | -10.6 [-13.7, 3.1] | -1.6 [-11.5, 0.6] |  |
| gt | T2 | v3b | all | gate | 19/9 | 29.2 | 29.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T2 | v3b | all | plane | 19/9 | 19.3 | 18.8 | -0.5 [-12.2, 12.6] | 10.7 [-8.8, 12.6] | DISAGREE |
| gt | T2 | v3b | other | blend_vs_gate | 14/6 | 29.2 | 23.6 | -5.7 [-17.5, 2.1] | -2.8 [-11.5, 5.0] |  |
| gt | T2 | v3b | other | gate | 14/6 | 29.2 | 29.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T2 | v3b | other | plane | 14/6 | 21.4 | 22.8 | 1.4 [-14.7, 13.4] | 11.4 [-7.6, 13.4] |  |
| gt | T2 | v3b | single | blend_vs_gate | 5/3 | 17.9 | 18.0 | 0.1 [-11.6, 5.6] | -1.5 [-11.4, 3.1] | DISAGREE |
| gt | T2 | v3b | single | gate | 5/3 | 17.9 | 17.9 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T2 | v3b | single | plane | 5/3 | 16.9 | 18.8 | 1.9 [-8.9, 11.1] | -7.3 [-8.9, 11.1] | DISAGREE |
| gt | T6 | ip | all | blend_vs_gate | 19/9 | 22.3 | 19.4 | -3.0 [-10.1, 7.2] | 4.2 [-2.3, 5.8] | DISAGREE |
| gt | T6 | ip | all | gate | 19/9 | 22.3 | 22.3 | 0.0 [0.0, 11.2] | 0.0 [0.0, 0.0] |  |
| gt | T6 | ip | all | plane | 19/9 | 17.9 | 20.7 | 2.8 [-10.4, 11.8] | 5.0 [-7.9, 11.9] |  |
| gt | T6 | ip | other | blend_vs_gate | 14/6 | 19.2 | 22.0 | 2.8 [-10.7, 9.5] | 2.8 [-0.6, 5.4] |  |
| gt | T6 | ip | other | gate | 14/6 | 19.2 | 20.4 | 1.2 [0.0, 13.2] | 0.0 [0.0, 0.0] |  |
| gt | T6 | ip | other | plane | 14/6 | 17.9 | 20.8 | 3.0 [-11.3, 14.0] | 10.3 [-10.8, 12.5] |  |
| gt | T6 | ip | single | blend_vs_gate | 5/3 | 22.3 | 11.0 | -11.3 [-13.3, 7.3] | 4.2 [-13.3, 7.3] | DISAGREE |
| gt | T6 | ip | single | gate | 5/3 | 22.3 | 22.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T6 | ip | single | plane | 5/3 | 19.9 | 12.0 | -7.9 [-7.9, -1.6] | -4.7 [-7.9, -2.0] |  |
| gt | T6 | v3b | all | blend_vs_gate | 19/9 | 26.8 | 24.5 | -2.4 [-8.4, 5.0] | -1.6 [-9.4, 4.2] |  |
| gt | T6 | v3b | all | gate | 19/9 | 26.8 | 26.8 | 0.0 [-0.4, 1.0] | 0.0 [0.0, 0.0] |  |
| gt | T6 | v3b | all | plane | 19/9 | 21.3 | 24.2 | 2.9 [-7.3, 10.7] | 10.7 [-5.7, 12.2] |  |
| gt | T6 | v3b | other | blend_vs_gate | 14/6 | 31.5 | 28.4 | -3.1 [-9.4, 3.1] | -1.7 [-4.0, 0.2] |  |
| gt | T6 | v3b | other | gate | 14/6 | 31.5 | 31.5 | 0.0 [0.0, 4.7] | 0.0 [0.0, 0.0] |  |
| gt | T6 | v3b | other | plane | 14/6 | 20.4 | 25.5 | 5.1 [-6.1, 14.0] | 12.2 [10.7, 12.9] |  |
| gt | T6 | v3b | single | blend_vs_gate | 5/3 | 18.6 | 22.8 | 4.2 [-21.2, 6.2] | -0.3 [-21.2, 6.0] | DISAGREE |
| gt | T6 | v3b | single | gate | 5/3 | 18.6 | 18.6 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| gt | T6 | v3b | single | plane | 5/3 | 22.1 | 24.2 | 2.1 [-7.9, 9.8] | -5.7 [-7.9, 9.8] | DISAGREE |
| sam | T0 | ip | all | blend_vs_gate | 19/9 | 25.3 | 24.4 | -1.0 [-11.4, 10.0] | 3.0 [-10.7, 4.1] | DISAGREE |
| sam | T0 | ip | all | gate | 19/9 | 25.3 | 25.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T0 | ip | all | plane | 19/9 | 25.7 | 23.5 | -2.2 [-21.6, 12.7] | -3.7 [-24.2, 12.0] |  |
| sam | T0 | ip | other | blend_vs_gate | 15/7 | 25.3 | 26.7 | 1.4 [-10.9, 12.3] | 1.6 [-11.1, 4.6] |  |
| sam | T0 | ip | other | gate | 15/7 | 25.3 | 25.3 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T0 | ip | other | plane | 15/7 | 25.7 | 24.8 | -0.9 [-27.6, 14.4] | -5.3 [-27.3, 12.6] |  |
| sam | T0 | ip | single | blend_vs_gate | 4/3 | 24.2 | 20.6 | -3.6 [-16.9, 4.7] | 3.5 [-16.9, 4.7] | DISAGREE |
| sam | T0 | ip | single | gate | 4/3 | 24.2 | 24.2 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T0 | ip | single | plane | 4/3 | 26.0 | 22.1 | -3.9 [-4.2, 6.9] | -2.4 [-3.9, 6.9] |  |
| sam | T0 | v3b | all | blend_vs_gate | 19/9 | 23.0 | 21.9 | -1.1 [-11.3, 9.9] | 1.5 [-11.9, 5.9] | DISAGREE |
| sam | T0 | v3b | all | gate | 19/9 | 23.0 | 23.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T0 | v3b | all | plane | 19/9 | 26.9 | 20.2 | -6.7 [-16.9, 11.8] | -1.1 [-21.5, 9.8] |  |
| sam | T0 | v3b | other | blend_vs_gate | 15/7 | 23.0 | 22.7 | -0.3 [-11.9, 9.9] | -1.1 [-11.9, 4.9] |  |
| sam | T0 | v3b | other | gate | 15/7 | 23.0 | 23.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T0 | v3b | other | plane | 15/7 | 27.4 | 25.0 | -2.4 [-24.7, 13.8] | 1.8 [-23.1, 11.2] | DISAGREE |
| sam | T0 | v3b | single | blend_vs_gate | 4/3 | 20.5 | 18.1 | -2.4 [-14.9, 7.7] | 4.4 [-14.9, 7.7] | DISAGREE |
| sam | T0 | v3b | single | gate | 4/3 | 20.5 | 20.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T0 | v3b | single | plane | 4/3 | 21.1 | 17.1 | -4.1 [-4.6, 9.1] | -2.6 [-4.5, 9.1] |  |
| sam | T2 | ip | all | blend_vs_gate | 19/9 | 22.0 | 23.5 | 1.5 [-6.6, 11.0] | 1.7 [-2.3, 2.5] |  |
| sam | T2 | ip | all | gate | 19/9 | 22.0 | 22.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T2 | ip | all | plane | 19/9 | 30.8 | 26.0 | -4.9 [-19.4, 11.1] | -4.4 [-21.4, 12.7] |  |
| sam | T2 | ip | other | blend_vs_gate | 15/7 | 20.0 | 23.2 | 3.2 [-3.1, 14.9] | 1.7 [0.2, 5.1] |  |
| sam | T2 | ip | other | gate | 15/7 | 20.0 | 20.0 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T2 | ip | other | plane | 15/7 | 26.0 | 23.8 | -2.2 [-31.4, 12.9] | -3.4 [-31.4, 12.7] |  |
| sam | T2 | ip | single | blend_vs_gate | 4/3 | 24.4 | 26.3 | 2.0 [-9.7, 2.5] | -0.1 [-9.7, 2.5] | DISAGREE |
| sam | T2 | ip | single | gate | 4/3 | 24.4 | 24.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T2 | ip | single | plane | 4/3 | 32.8 | 27.1 | -5.6 [-6.4, 9.1] | -4.6 [-5.6, 9.1] |  |
| sam | T2 | v3b | all | blend_vs_gate | 19/9 | 34.6 | 28.7 | -5.9 [-17.9, 3.7] | -1.8 [-5.7, 0.5] |  |
| sam | T2 | v3b | all | gate | 19/9 | 34.6 | 34.6 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T2 | v3b | all | plane | 19/9 | 23.6 | 28.1 | 4.5 [-7.5, 13.3] | 9.6 [-8.1, 12.4] |  |
| sam | T2 | v3b | other | blend_vs_gate | 15/7 | 45.8 | 30.6 | -15.1 [-24.3, 4.1] | -1.8 [-10.6, 3.0] |  |
| sam | T2 | v3b | other | gate | 15/7 | 45.8 | 45.8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T2 | v3b | other | plane | 15/7 | 23.2 | 31.5 | 8.3 [-10.6, 17.2] | 9.8 [-20.4, 12.5] |  |
| sam | T2 | v3b | single | blend_vs_gate | 4/3 | 24.4 | 19.0 | -5.5 [-11.7, 3.2] | -2.1 [-11.7, 3.2] |  |
| sam | T2 | v3b | single | gate | 4/3 | 24.4 | 24.4 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T2 | v3b | single | plane | 4/3 | 26.3 | 18.2 | -8.1 [-8.7, 11.7] | -4.6 [-8.1, 11.7] |  |
| sam | T6 | ip | all | blend_vs_gate | 19/9 | 25.7 | 30.8 | 5.1 [-12.3, 8.9] | 2.9 [-3.6, 6.1] |  |
| sam | T6 | ip | all | gate | 19/9 | 25.7 | 26.4 | 0.7 [0.0, 11.2] | 0.0 [0.0, 0.0] |  |
| sam | T6 | ip | all | plane | 19/9 | 35.2 | 33.5 | -1.7 [-16.9, 14.1] | 4.3 [-2.3, 9.9] | DISAGREE |
| sam | T6 | ip | other | blend_vs_gate | 14/6 | 31.8 | 29.0 | -2.9 [-17.0, 8.1] | 2.3 [-0.3, 4.2] | DISAGREE |
| sam | T6 | ip | other | gate | 14/6 | 31.8 | 37.4 | 5.6 [0.0, 14.1] | 0.0 [0.0, 0.0] |  |
| sam | T6 | ip | other | plane | 14/6 | 31.4 | 32.2 | 0.9 [-19.0, 14.6] | 8.8 [-6.4, 11.5] |  |
| sam | T6 | ip | single | blend_vs_gate | 5/3 | 25.5 | 31.6 | 6.1 [-12.7, 8.9] | 6.1 [-12.7, 7.5] |  |
| sam | T6 | ip | single | gate | 5/3 | 25.5 | 25.5 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T6 | ip | single | plane | 5/3 | 38.0 | 33.5 | -4.5 [-4.5, 0.4] | -2.3 [-3.4, 0.4] |  |
| sam | T6 | v3b | all | blend_vs_gate | 19/9 | 35.9 | 32.6 | -3.3 [-18.4, 7.5] | -3.3 [-13.7, 5.1] |  |
| sam | T6 | v3b | all | gate | 19/9 | 35.9 | 44.2 | 8.3 [-2.4, 11.6] | 0.0 [0.0, 0.0] |  |
| sam | T6 | v3b | all | plane | 19/9 | 28.6 | 30.7 | 2.0 [-5.9, 14.4] | 11.4 [-6.1, 12.5] |  |
| sam | T6 | v3b | other | blend_vs_gate | 14/6 | 40.0 | 34.2 | -5.8 [-22.8, 7.5] | -5.1 [-14.1, 6.2] |  |
| sam | T6 | v3b | other | gate | 14/6 | 40.0 | 45.0 | 5.0 [-2.4, 11.0] | 0.0 [0.0, 0.0] |  |
| sam | T6 | v3b | other | plane | 14/6 | 25.2 | 31.1 | 5.8 [-3.3, 16.6] | 12.3 [9.4, 12.7] |  |
| sam | T6 | v3b | single | blend_vs_gate | 5/3 | 26.7 | 23.1 | -3.6 [-20.7, 6.1] | -3.2 [-20.7, 6.1] |  |
| sam | T6 | v3b | single | gate | 5/3 | 26.7 | 26.7 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |  |
| sam | T6 | v3b | single | plane | 5/3 | 31.8 | 25.9 | -5.9 [-6.9, 11.2] | -3.5 [-6.9, 11.2] |  |

## D. The same lines split by the shipped kind of the name: `single` and all other kinds (primary mass population)

The row `volume seen by the shipped rule` is the volume the shipped mass rule effectively takes (true volume x shipped mass / density-alone mass); on the plane path it is the raw envelope (divided by 1.28 for `single`). Intervals over 3 families (`single`) or 6 (other) are crude.

### single, T0

| line | gt ip | gt v3b | sam ip | sam v3b |
|---|---|---|---|---|
| volume: stock | 10.9 [1.0, 15.9] (signed 10.9) | 11.1 [8.2, 16.8] (signed 11.1) | 10.6 [2.1, 28.8] (signed -1.7) | 10.3 [9.3, 30.7] (signed 9.3) |
| volume: carve | 10.9 [1.0, 15.9] (signed 10.9) | 11.1 [8.2, 16.8] (signed 11.1) | 10.6 [2.1, 28.8] (signed -1.7) | 10.3 [9.3, 30.7] (signed 9.3) |
| volume: plane | 4.2 [0.7, 7.4] (signed -4.2) | 1.9 [0.4, 4.6] (signed -1.9) | 8.0 [3.4, 32.9] (signed -8.0) | 3.3 [1.6, 33.0] (signed -3.3) |
| volume: blend | 2.9 [1.1, 5.7] (signed -0.4) | 2.7 [1.4, 4.3] (signed 1.2) | 6.5 [1.1, 31.9] (signed -6.5) | 2.0 [0.7, 32.5] (signed -0.7) |
| mass shipped: gate | 11.1 [0.9, 18.6] (signed 11.1) | 11.0 [7.1, 21.9] (signed 11.0) | 6.0 [1.8, 28.7] (signed -0.8) | 10.2 [9.1, 30.7] (signed 9.1) |
| mass shipped: carve | 11.1 [0.9, 18.6] (signed 11.1) | 11.0 [7.1, 21.9] (signed 11.0) | 6.0 [1.8, 28.7] (signed -0.8) | 10.2 [9.1, 30.7] (signed 9.1) |
| mass shipped: plane | 9.8 [5.3, 13.1] (signed -9.8) | 7.2 [3.0, 9.2] (signed -7.2) | 13.3 [7.5, 34.0] (signed -13.3) | 7.8 [4.4, 34.2] (signed -7.8) |
| mass re-fed: stock | 11.1 [0.9, 18.6] (signed 11.1) | 11.0 [7.1, 21.9] (signed 11.0) | 6.0 [1.8, 28.7] (signed -0.8) | 10.2 [9.1, 30.7] (signed 9.1) |
| mass re-fed: carve | 11.1 [0.9, 18.6] (signed 11.1) | 11.0 [7.1, 21.9] (signed 11.0) | 6.0 [1.8, 28.7] (signed -0.8) | 10.2 [9.1, 30.7] (signed 9.1) |
| mass re-fed: plane | 5.8 [0.7, 7.9] (signed -4.3) | 2.9 [1.8, 4.9] (signed -1.9) | 9.1 [1.4, 32.9] (signed -9.1) | 3.7 [2.4, 33.0] (signed -2.4) |
| mass re-fed: blend | 5.7 [4.3, 5.9] (signed -1.0) | 4.0 [0.9, 8.9] (signed 1.1) | 6.6 [3.2, 31.9] (signed -6.6) | 6.1 [0.7, 32.4] (signed 0.6) |
| mass density alone: true volume | 1.7 [0.0, 4.4] (signed 0.7) | 1.7 [0.0, 4.4] (signed 0.7) | 1.3 [0.0, 2.1] (signed 0.0) | 1.3 [0.0, 2.1] (signed 0.0) |
| kcal shipped: gate | 15.5 [10.4, 34.2] (signed 10.4) | 8.7 [6.5, 38.0] (signed 6.5) | 24.2 [15.9, 33.6] (signed -15.9) | 20.5 [6.5, 36.9] (signed -6.5) |
| kcal shipped: carve | 15.5 [10.4, 34.2] (signed 10.4) | 8.7 [6.5, 38.0] (signed 6.5) | 24.2 [15.9, 33.6] (signed -15.9) | 20.5 [6.5, 36.9] (signed -6.5) |
| kcal shipped: plane | 9.7 [6.9, 25.6] (signed -9.7) | 12.5 [9.8, 21.7] (signed -11.6) | 26.0 [4.7, 37.1] (signed -26.0) | 21.1 [8.2, 37.2] (signed -21.1) |
| kcal re-fed: stock | 15.5 [10.4, 34.2] (signed 10.4) | 8.7 [6.5, 38.0] (signed 6.5) | 24.2 [15.9, 33.6] (signed -15.9) | 20.5 [6.5, 36.9] (signed -6.5) |
| kcal re-fed: carve | 15.5 [10.4, 34.2] (signed 10.4) | 8.7 [6.5, 38.0] (signed 6.5) | 24.2 [15.9, 33.6] (signed -15.9) | 20.5 [6.5, 36.9] (signed -6.5) |
| kcal re-fed: plane | 17.9 [4.0, 21.3] (signed -4.0) | 16.5 [6.4, 18.7] (signed -6.4) | 22.1 [11.6, 36.0] (signed -22.1) | 17.1 [16.6, 36.1] (signed -16.6) |
| kcal re-fed: blend | 19.8 [0.6, 19.8] (signed -0.6) | 15.5 [3.4, 23.2] (signed -3.4) | 20.6 [16.8, 35.1] (signed -20.6) | 18.1 [14.2, 35.6] (signed -14.2) |
| kcal density alone: true volume | 14.9 [4.7, 18.1] (signed -4.7) | 14.9 [4.7, 18.1] (signed -4.7) | 14.2 [4.7, 15.5] (signed -9.1) | 14.2 [4.7, 15.5] (signed -9.1) |
| kcal lookup alone: true mass | 13.2 [4.7, 14.8] (signed -4.7) | 13.2 [4.7, 14.8] (signed -4.7) | 14.0 [4.7, 14.8] (signed -9.7) | 14.0 [4.7, 14.8] (signed -9.7) |
| volume seen by the shipped rule: gate | 10.9 [1.0, 15.9] (signed 10.9) | 11.1 [8.2, 16.8] (signed 11.1) | 10.6 [2.1, 28.8] (signed -1.7) | 10.3 [9.3, 30.7] (signed 9.3) |
| volume seen by the shipped rule: plane | 9.6 [5.3, 12.1] (signed -9.6) | 7.2 [7.1, 10.4] (signed -7.2) | 12.4 [9.4, 34.0] (signed -12.4) | 9.0 [6.3, 34.2] (signed -9.0) |
| N (mass lines) | 6 items / 3 families | 6 items / 3 families | 5 items / 3 families | 5 items / 3 families |

### single, T2

| line | gt ip | gt v3b | sam ip | sam v3b |
|---|---|---|---|---|
| volume: stock | 7.3 [2.6, 8.9] (signed -3.3) | 5.3 [2.9, 12.8] (signed 0.2) | 12.6 [6.6, 36.8] (signed -12.6) | 4.2 [3.4, 43.3] (signed -1.3) |
| volume: carve | 7.3 [2.6, 8.9] (signed -3.3) | 5.3 [2.9, 12.8] (signed 0.2) | 12.6 [6.6, 36.8] (signed -12.6) | 4.2 [3.4, 43.3] (signed -1.3) |
| volume: plane | 6.1 [1.7, 13.7] (signed -6.1) | 4.6 [1.4, 6.0] (signed -4.6) | 14.3 [4.4, 33.6] (signed -14.3) | 4.2 [1.3, 36.6] (signed -4.2) |
| volume: blend | 5.4 [0.7, 12.5] (signed -5.4) | 4.2 [3.1, 5.2] (signed -3.9) | 15.0 [1.8, 34.4] (signed -15.0) | 4.0 [3.0, 38.3] (signed -3.0) |
| mass shipped: gate | 8.5 [2.6, 11.6] (signed -2.5) | 6.1 [3.7, 17.8] (signed -0.5) | 12.7 [8.8, 36.8] (signed -12.7) | 5.4 [4.1, 43.3] (signed -2.1) |
| mass shipped: carve | 8.5 [2.6, 11.6] (signed -2.5) | 6.1 [3.7, 17.8] (signed -0.5) | 12.7 [8.8, 36.8] (signed -12.7) | 5.4 [4.1, 43.3] (signed -2.1) |
| mass shipped: plane | 15.7 [10.6, 19.8] (signed -15.7) | 13.6 [5.3, 15.1] (signed -13.6) | 20.7 [12.8, 38.3] (signed -20.7) | 14.0 [7.0, 38.3] (signed -14.0) |
| mass re-fed: stock | 8.5 [2.6, 11.6] (signed -2.5) | 6.1 [3.7, 17.8] (signed -0.5) | 12.7 [8.8, 36.8] (signed -12.7) | 5.4 [4.1, 43.3] (signed -2.1) |
| mass re-fed: carve | 8.5 [2.6, 11.6] (signed -2.5) | 6.1 [3.7, 17.8] (signed -0.5) | 12.7 [8.8, 36.8] (signed -12.7) | 5.4 [4.1, 43.3] (signed -2.1) |
| mass re-fed: plane | 6.5 [1.7, 12.5] (signed -6.5) | 5.3 [3.5, 5.9] (signed -4.1) | 13.1 [2.5, 33.6] (signed -13.1) | 5.2 [3.4, 36.6] (signed -5.2) |
| mass re-fed: blend | 7.1 [0.6, 11.3] (signed -5.9) | 4.2 [4.0, 7.6] (signed -3.9) | 15.1 [0.2, 34.4] (signed -15.1) | 6.6 [3.0, 38.3] (signed -3.0) |
| mass density alone: true volume | 1.7 [0.0, 4.4] (signed 0.7) | 1.7 [0.0, 4.4] (signed 0.7) | 1.3 [0.0, 2.1] (signed 0.0) | 1.3 [0.0, 2.1] (signed 0.0) |
| kcal shipped: gate | 22.7 [2.2, 23.0] (signed -2.2) | 17.9 [10.0, 33.3] (signed -10.0) | 24.4 [23.1, 39.8] (signed -23.8) | 24.4 [13.9, 46.0] (signed -13.9) |
| kcal shipped: carve | 22.7 [2.2, 23.0] (signed -2.2) | 17.9 [10.0, 33.3] (signed -10.0) | 24.4 [23.1, 39.8] (signed -23.8) | 24.4 [13.9, 46.0] (signed -13.9) |
| kcal shipped: plane | 15.0 [2.4, 32.0] (signed -15.0) | 16.9 [7.1, 27.3] (signed -16.9) | 32.8 [1.3, 41.1] (signed -32.8) | 26.3 [5.3, 41.2] (signed -26.3) |
| kcal re-fed: stock | 22.7 [2.2, 23.0] (signed -2.2) | 17.9 [10.0, 33.3] (signed -10.0) | 24.4 [23.1, 39.8] (signed -23.8) | 24.4 [13.9, 46.0] (signed -13.9) |
| kcal re-fed: carve | 22.7 [2.2, 23.0] (signed -2.2) | 17.9 [10.0, 33.3] (signed -10.0) | 24.4 [23.1, 39.8] (signed -23.8) | 24.4 [13.9, 46.0] (signed -13.9) |
| kcal re-fed: plane | 14.5 [6.3, 26.4] (signed -6.3) | 18.8 [8.0, 19.3] (signed -8.0) | 27.1 [10.4, 36.7] (signed -27.1) | 18.2 [17.0, 39.5] (signed -18.2) |
| kcal re-fed: blend | 16.6 [5.3, 25.5] (signed -5.3) | 18.0 [8.5, 21.8] (signed -8.5) | 26.3 [13.4, 37.5] (signed -26.3) | 19.0 [17.2, 41.2] (signed -17.2) |
| kcal density alone: true volume | 14.9 [4.7, 18.1] (signed -4.7) | 14.9 [4.7, 18.1] (signed -4.7) | 14.2 [4.7, 15.5] (signed -9.1) | 14.2 [4.7, 15.5] (signed -9.1) |
| kcal lookup alone: true mass | 13.2 [4.7, 14.8] (signed -4.7) | 13.2 [4.7, 14.8] (signed -4.7) | 14.0 [4.7, 14.8] (signed -9.7) | 14.0 [4.7, 14.8] (signed -9.7) |
| volume seen by the shipped rule: gate | 7.3 [2.6, 8.9] (signed -3.3) | 5.3 [2.9, 12.8] (signed 0.2) | 12.6 [6.6, 36.8] (signed -12.6) | 4.2 [3.4, 43.3] (signed -1.3) |
| volume seen by the shipped rule: plane | 14.8 [10.8, 20.6] (signed -14.8) | 13.6 [9.4, 15.5] (signed -13.6) | 21.5 [14.5, 38.3] (signed -21.5) | 13.9 [8.9, 38.3] (signed -13.9) |
| N (mass lines) | 6 items / 3 families | 6 items / 3 families | 5 items / 3 families | 5 items / 3 families |

### single, T6

| line | gt ip | gt v3b | sam ip | sam v3b |
|---|---|---|---|---|
| volume: stock | 2.7 [1.8, 12.2] (signed -0.3) | 8.4 [5.8, 25.5] (signed 3.0) | 8.5 [2.0, 64.5] (signed -7.1) | 8.9 [7.6, 46.3] (signed 4.8) |
| volume: carve | 2.7 [1.8, 12.2] (signed -0.3) | 8.4 [5.8, 25.5] (signed 3.0) | 8.5 [2.0, 64.5] (signed -7.1) | 8.9 [7.6, 46.3] (signed 4.8) |
| volume: plane | 16.3 [7.6, 21.6] (signed -16.3) | 9.8 [6.8, 12.2] (signed -9.3) | 20.6 [12.7, 72.8] (signed -20.6) | 12.5 [8.8, 41.9] (signed -9.1) |
| volume: blend | 11.9 [6.2, 19.4] (signed -11.9) | 9.6 [8.5, 10.7] (signed -7.2) | 17.3 [9.3, 70.9] (signed -17.3) | 10.3 [9.6, 43.0] (signed -6.2) |
| mass shipped: gate | 7.0 [1.7, 11.2] (signed -2.4) | 6.7 [3.6, 31.4] (signed 0.7) | 9.4 [5.9, 64.5] (signed -7.9) | 9.2 [3.7, 46.3] (signed 2.5) |
| mass shipped: carve | 7.0 [1.7, 11.2] (signed -2.4) | 6.7 [3.6, 31.4] (signed 0.7) | 9.4 [5.9, 64.5] (signed -7.9) | 9.2 [3.7, 46.3] (signed 2.5) |
| mass shipped: plane | 22.9 [16.0, 28.1] (signed -22.9) | 18.1 [10.1, 21.0] (signed -18.1) | 27.3 [17.1, 72.3] (signed -27.3) | 19.3 [11.8, 45.5] (signed -19.3) |
| mass re-fed: stock | 7.0 [1.7, 11.2] (signed -2.4) | 6.7 [3.6, 31.4] (signed 0.7) | 9.4 [5.9, 64.5] (signed -7.9) | 9.2 [3.7, 46.3] (signed 2.5) |
| mass re-fed: carve | 7.0 [1.7, 11.2] (signed -2.4) | 6.7 [3.6, 31.4] (signed 0.7) | 9.4 [5.9, 64.5] (signed -7.9) | 9.2 [3.7, 46.3] (signed 2.5) |
| mass re-fed: plane | 16.2 [7.6, 22.3] (signed -16.2) | 12.5 [8.3, 14.0] (signed -9.7) | 21.8 [8.8, 72.8] (signed -21.8) | 12.0 [10.9, 41.9] (signed -10.5) |
| mass re-fed: blend | 12.8 [4.8, 18.4] (signed -12.8) | 9.7 [8.4, 12.7] (signed -9.0) | 18.6 [5.3, 70.9] (signed -18.6) | 9.7 [9.7, 43.0] (signed -8.3) |
| mass density alone: true volume | 1.7 [0.0, 4.4] (signed 0.7) | 1.7 [0.0, 4.4] (signed 0.7) | 1.7 [0.0, 4.4] (signed 0.7) | 1.7 [0.0, 4.4] (signed 0.7) |
| kcal shipped: gate | 22.3 [6.4, 24.8] (signed -6.4) | 18.6 [13.0, 48.7] (signed -13.0) | 25.5 [19.8, 66.2] (signed -25.5) | 26.7 [16.9, 53.3] (signed -13.7) |
| kcal shipped: carve | 22.3 [6.4, 24.8] (signed -6.4) | 18.6 [13.0, 48.7] (signed -13.0) | 25.5 [19.8, 66.2] (signed -25.5) | 26.7 [16.9, 53.3] (signed -13.7) |
| kcal shipped: plane | 19.9 [5.8, 38.1] (signed -19.9) | 22.1 [11.4, 32.0] (signed -20.6) | 38.0 [6.2, 73.6] (signed -38.0) | 31.8 [15.2, 48.0] (signed -31.8) |
| kcal re-fed: stock | 22.3 [6.4, 24.8] (signed -6.4) | 18.6 [13.0, 48.7] (signed -13.0) | 25.5 [19.8, 66.2] (signed -25.5) | 26.7 [16.9, 53.3] (signed -13.7) |
| kcal re-fed: carve | 22.3 [6.4, 24.8] (signed -6.4) | 18.6 [13.0, 48.7] (signed -13.0) | 25.5 [19.8, 66.2] (signed -25.5) | 26.7 [16.9, 53.3] (signed -13.7) |
| kcal re-fed: plane | 12.0 [3.8, 34.4] (signed -12.0) | 24.2 [12.6, 25.5] (signed -12.6) | 33.5 [3.2, 74.1] (signed -33.5) | 25.9 [25.0, 44.6] (signed -24.0) |
| kcal re-fed: blend | 11.0 [7.7, 32.1] (signed -10.6) | 22.8 [12.7, 27.5] (signed -12.7) | 31.6 [7.1, 72.3] (signed -31.6) | 23.1 [23.1, 45.7] (signed -23.0) |
| kcal density alone: true volume | 14.9 [4.7, 18.1] (signed -4.7) | 14.9 [4.7, 18.1] (signed -4.7) | 14.9 [4.7, 18.1] (signed -4.7) | 14.9 [4.7, 18.1] (signed -4.7) |
| kcal lookup alone: true mass | 13.2 [4.7, 14.8] (signed -4.7) | 13.2 [4.7, 14.8] (signed -4.7) | 13.2 [4.7, 14.8] (signed -4.7) | 13.2 [4.7, 14.8] (signed -4.7) |
| volume seen by the shipped rule: gate | 2.7 [1.8, 12.2] (signed -0.3) | 8.4 [5.8, 25.5] (signed 3.0) | 8.5 [2.0, 64.5] (signed -7.1) | 8.9 [7.6, 46.3] (signed 4.8) |
| volume seen by the shipped rule: plane | 23.1 [16.0, 27.1] (signed -23.1) | 17.7 [7.5, 20.6] (signed -17.7) | 26.2 [20.6, 72.4] (signed -26.2) | 17.6 [9.2, 45.5] (signed -17.6) |
| N (mass lines) | 6 items / 3 families | 6 items / 3 families | 6 items / 3 families | 6 items / 3 families |

### other, T0

| line | gt ip | gt v3b | sam ip | sam v3b |
|---|---|---|---|---|
| volume: stock | 14.6 [9.0, 42.4] (signed 14.6) | 10.4 [6.2, 18.1] (signed 8.3) | 15.3 [9.1, 37.9] (signed 15.3) | 10.4 [7.9, 18.8] (signed 8.5) |
| volume: carve | 14.6 [9.0, 42.4] (signed 14.6) | 10.4 [6.2, 18.1] (signed 8.3) | 15.3 [9.1, 37.9] (signed 15.3) | 10.4 [7.9, 18.8] (signed 8.5) |
| volume: plane | 7.3 [1.3, 28.1] (signed 1.5) | 7.0 [4.1, 16.9] (signed -1.3) | 3.5 [1.2, 25.4] (signed -0.2) | 4.9 [3.2, 13.0] (signed 0.2) |
| volume: blend | 6.2 [2.6, 31.8] (signed 4.3) | 6.3 [4.4, 15.9] (signed 1.0) | 6.0 [1.5, 28.4] (signed 3.8) | 5.2 [2.9, 10.8] (signed 3.0) |
| mass shipped: gate | 24.6 [11.4, 48.2] (signed -2.8) | 23.9 [14.5, 33.9] (signed -4.2) | 28.7 [10.0, 46.4] (signed -1.9) | 26.4 [18.2, 36.5] (signed -3.6) |
| mass shipped: carve | 24.6 [11.4, 48.2] (signed -2.8) | 23.9 [14.5, 33.9] (signed -4.2) | 28.7 [10.0, 46.4] (signed -1.9) | 26.4 [18.2, 36.5] (signed -3.6) |
| mass shipped: plane | 15.8 [8.6, 59.6] (signed 3.7) | 21.5 [11.5, 48.8] (signed 4.0) | 18.7 [13.1, 60.0] (signed 1.8) | 21.4 [11.4, 49.5] (signed 2.9) |
| mass re-fed: stock | 24.6 [11.4, 48.2] (signed -2.8) | 23.9 [14.5, 33.9] (signed -4.2) | 28.7 [10.0, 46.4] (signed -1.9) | 26.4 [18.2, 36.5] (signed -3.6) |
| mass re-fed: carve | 24.6 [11.4, 48.2] (signed -2.8) | 23.9 [14.5, 33.9] (signed -4.2) | 28.7 [10.0, 46.4] (signed -1.9) | 26.4 [18.2, 36.5] (signed -3.6) |
| mass re-fed: plane | 30.5 [16.1, 39.2] (signed -15.3) | 26.8 [19.6, 38.2] (signed -15.7) | 31.1 [20.5, 40.9] (signed -17.1) | 32.3 [22.3, 42.9] (signed -16.7) |
| mass re-fed: blend | 29.6 [14.1, 42.4] (signed -12.3) | 26.3 [18.4, 35.2] (signed -13.0) | 30.5 [17.3, 41.2] (signed -14.1) | 29.0 [22.7, 40.9] (signed -14.1) |
| mass density alone: true volume | 17.1 [5.6, 31.0] (signed -17.1) | 17.1 [5.6, 31.0] (signed -17.1) | 17.3 [7.0, 31.0] (signed -16.9) | 17.3 [7.4, 31.0] (signed -16.9) |
| kcal shipped: gate | 28.1 [11.8, 38.4] (signed -6.6) | 21.9 [7.2, 31.6] (signed -8.6) | 25.3 [5.3, 46.4] (signed 1.7) | 23.0 [2.6, 50.8] (signed -0.9) |
| kcal shipped: carve | 28.1 [11.8, 38.4] (signed -6.6) | 21.9 [7.2, 31.6] (signed -8.6) | 25.3 [5.3, 46.4] (signed 1.7) | 23.0 [2.6, 50.8] (signed -0.9) |
| kcal shipped: plane | 22.2 [12.4, 44.6] (signed -3.3) | 24.9 [10.0, 32.1] (signed -3.6) | 25.7 [12.3, 60.0] (signed 12.3) | 27.4 [7.5, 62.6] (signed 7.5) |
| kcal re-fed: stock | 28.1 [11.8, 38.4] (signed -6.6) | 21.9 [7.2, 31.6] (signed -8.6) | 25.3 [5.3, 46.4] (signed 1.7) | 23.0 [2.6, 50.8] (signed -0.9) |
| kcal re-fed: carve | 28.1 [11.8, 38.4] (signed -6.6) | 21.9 [7.2, 31.6] (signed -8.6) | 25.3 [5.3, 46.4] (signed 1.7) | 23.0 [2.6, 50.8] (signed -0.9) |
| kcal re-fed: plane | 24.3 [20.0, 37.6] (signed -20.0) | 24.9 [13.0, 39.5] (signed -21.3) | 24.8 [13.9, 38.4] (signed -7.0) | 25.0 [9.8, 43.1] (signed -9.2) |
| kcal re-fed: blend | 25.6 [16.8, 36.3] (signed -16.7) | 23.2 [10.7, 40.1] (signed -17.8) | 26.7 [12.2, 40.4] (signed -4.9) | 22.7 [11.0, 45.0] (signed -7.4) |
| kcal density alone: true volume | 19.1 [6.6, 36.6] (signed -19.1) | 19.1 [6.6, 36.6] (signed -19.1) | 15.4 [6.7, 37.0] (signed -9.1) | 15.4 [7.9, 37.0] (signed -9.1) |
| kcal lookup alone: true mass | 8.6 [2.3, 12.8] (signed -8.6) | 8.6 [2.3, 12.8] (signed -8.6) | 10.0 [8.6, 88.2] (signed -8.6) | 10.0 [8.6, 88.2] (signed -8.6) |
| volume seen by the shipped rule: gate | 14.6 [9.0, 42.4] (signed 14.6) | 10.4 [6.2, 18.1] (signed 8.3) | 15.3 [9.1, 37.9] (signed 15.3) | 10.4 [7.9, 18.8] (signed 8.5) |
| volume seen by the shipped rule: plane | 24.1 [13.2, 53.3] (signed 24.1) | 20.3 [13.6, 40.5] (signed 20.3) | 23.1 [13.3, 52.1] (signed 23.1) | 20.0 [14.6, 35.1] (signed 20.0) |
| N (mass lines) | 14 items / 6 families | 14 items / 6 families | 15 items / 7 families | 15 items / 7 families |

### other, T2

| line | gt ip | gt v3b | sam ip | sam v3b |
|---|---|---|---|---|
| volume: stock | 9.9 [4.4, 21.2] (signed 6.5) | 15.9 [13.5, 23.3] (signed -14.5) | 9.9 [3.6, 25.6] (signed 3.9) | 19.5 [7.8, 29.9] (signed -14.4) |
| volume: carve | 9.9 [4.4, 21.2] (signed 6.5) | 15.9 [13.5, 23.3] (signed -14.5) | 9.9 [3.6, 25.6] (signed 3.9) | 19.5 [7.8, 29.9] (signed -14.4) |
| volume: plane | 6.4 [3.3, 19.4] (signed 1.0) | 9.9 [6.2, 11.9] (signed -3.6) | 7.2 [3.2, 18.5] (signed -1.3) | 8.4 [7.0, 10.8] (signed -7.6) |
| volume: blend | 7.1 [2.6, 17.6] (signed 4.0) | 11.0 [9.2, 14.7] (signed -7.3) | 10.3 [3.5, 15.5] (signed -0.6) | 9.2 [6.2, 26.1] (signed -8.9) |
| mass shipped: gate | 17.4 [10.8, 35.6] (signed -7.3) | 25.3 [14.2, 42.3] (signed -19.0) | 23.2 [13.6, 35.9] (signed -13.6) | 39.7 [15.9, 49.6] (signed -39.7) |
| mass shipped: carve | 17.4 [10.8, 35.6] (signed -7.3) | 25.3 [14.2, 42.3] (signed -19.0) | 23.2 [13.6, 35.9] (signed -13.6) | 39.7 [15.9, 49.6] (signed -39.7) |
| mass shipped: plane | 16.8 [8.1, 50.0] (signed 0.5) | 21.7 [7.0, 40.5] (signed -5.7) | 16.0 [9.7, 50.1] (signed -4.1) | 16.2 [8.9, 34.4] (signed -9.2) |
| mass re-fed: stock | 17.4 [10.8, 35.6] (signed -7.3) | 25.3 [14.2, 42.3] (signed -19.0) | 23.2 [13.6, 35.9] (signed -13.6) | 39.7 [15.9, 49.6] (signed -39.7) |
| mass re-fed: carve | 17.4 [10.8, 35.6] (signed -7.3) | 25.3 [14.2, 42.3] (signed -19.0) | 23.2 [13.6, 35.9] (signed -13.6) | 39.7 [15.9, 49.6] (signed -39.7) |
| mass re-fed: plane | 26.5 [16.6, 33.1] (signed -15.2) | 20.9 [18.7, 36.0] (signed -19.3) | 26.3 [15.3, 34.5] (signed -18.5) | 23.9 [19.8, 40.6] (signed -23.9) |
| mass re-fed: blend | 25.5 [15.8, 33.7] (signed -13.7) | 19.2 [13.6, 38.6] (signed -18.5) | 24.9 [17.6, 33.2] (signed -17.9) | 23.9 [19.8, 42.4] (signed -23.9) |
| mass density alone: true volume | 17.1 [5.6, 31.0] (signed -17.1) | 17.1 [5.6, 31.0] (signed -17.1) | 17.3 [7.7, 31.0] (signed -17.3) | 17.3 [7.4, 31.0] (signed -17.3) |
| kcal shipped: gate | 20.7 [9.1, 36.0] (signed -10.4) | 29.2 [14.6, 47.2] (signed -28.3) | 20.0 [8.5, 53.0] (signed -2.9) | 45.8 [13.9, 61.1] (signed -30.5) |
| kcal shipped: carve | 20.7 [9.1, 36.0] (signed -10.4) | 29.2 [14.6, 47.2] (signed -28.3) | 20.0 [8.5, 53.0] (signed -2.9) | 45.8 [13.9, 61.1] (signed -30.5) |
| kcal shipped: plane | 23.0 [12.1, 31.6] (signed -7.0) | 21.4 [6.1, 30.9] (signed -4.1) | 26.0 [13.9, 61.7] (signed 11.1) | 23.2 [6.8, 46.8] (signed -6.8) |
| kcal re-fed: stock | 20.7 [9.1, 36.0] (signed -10.4) | 29.2 [14.6, 47.2] (signed -28.3) | 20.0 [8.5, 53.0] (signed -2.9) | 45.8 [13.9, 61.1] (signed -30.5) |
| kcal re-fed: carve | 20.7 [9.1, 36.0] (signed -10.4) | 29.2 [14.6, 47.2] (signed -28.3) | 20.0 [8.5, 53.0] (signed -2.9) | 45.8 [13.9, 61.1] (signed -30.5) |
| kcal re-fed: plane | 23.4 [11.6, 38.9] (signed -21.5) | 22.8 [8.8, 41.1] (signed -18.3) | 23.8 [11.6, 41.4] (signed -7.7) | 31.5 [14.9, 56.4] (signed -19.2) |
| kcal re-fed: blend | 22.8 [10.8, 33.7] (signed -18.2) | 23.6 [16.3, 43.9] (signed -18.3) | 23.2 [10.1, 44.6] (signed -6.1) | 30.6 [16.3, 55.5] (signed -23.9) |
| kcal density alone: true volume | 19.1 [6.6, 36.6] (signed -19.1) | 19.1 [6.6, 36.6] (signed -19.1) | 25.2 [9.1, 63.4] (signed -9.1) | 22.7 [7.9, 37.0] (signed -9.1) |
| kcal lookup alone: true mass | 8.6 [2.3, 12.8] (signed -8.6) | 8.6 [2.3, 12.8] (signed -8.6) | 10.0 [3.3, 88.2] (signed -8.6) | 10.0 [3.3, 88.2] (signed -8.6) |
| volume seen by the shipped rule: gate | 9.9 [4.4, 21.2] (signed 6.5) | 15.9 [13.5, 23.3] (signed -14.5) | 9.9 [3.6, 25.6] (signed 3.9) | 19.5 [7.8, 29.9] (signed -14.4) |
| volume seen by the shipped rule: plane | 21.2 [10.0, 41.6] (signed 21.2) | 14.2 [11.9, 28.2] (signed 14.2) | 17.5 [7.1, 39.8] (signed 17.5) | 12.7 [11.2, 18.4] (signed 9.5) |
| N (mass lines) | 14 items / 6 families | 14 items / 6 families | 15 items / 7 families | 15 items / 7 families |

### other, T6

| line | gt ip | gt v3b | sam ip | sam v3b |
|---|---|---|---|---|
| volume: stock | 7.0 [4.9, 14.0] (signed 6.1) | 10.7 [5.4, 16.9] (signed -4.6) | 9.0 [5.9, 21.0] (signed -2.0) | 23.0 [13.4, 39.0] (signed -18.1) |
| volume: carve | 7.8 [5.5, 14.4] (signed 7.0) | 10.7 [5.4, 34.2] (signed 1.5) | 9.8 [6.3, 32.9] (signed 0.7) | 24.5 [13.4, 43.7] (signed -17.8) |
| volume: plane | 8.0 [2.6, 14.1] (signed -1.4) | 11.9 [7.9, 14.4] (signed -9.3) | 13.0 [2.1, 17.9] (signed -4.0) | 11.1 [8.7, 15.9] (signed -8.8) |
| volume: blend | 8.8 [4.4, 12.1] (signed 0.8) | 9.5 [7.4, 17.1] (signed -7.4) | 12.4 [3.8, 17.5] (signed -2.9) | 13.2 [11.0, 22.5] (signed -11.6) |
| mass shipped: gate | 16.6 [10.0, 34.7] (signed -9.7) | 28.0 [23.0, 34.6] (signed -27.4) | 22.3 [15.5, 37.4] (signed -17.4) | 36.4 [23.3, 47.3] (signed -31.8) |
| mass shipped: carve | 14.4 [10.0, 34.7] (signed -6.3) | 28.0 [23.0, 34.6] (signed -26.6) | 22.3 [15.0, 37.4] (signed -17.4) | 36.4 [23.3, 49.2] (signed -31.9) |
| mass shipped: plane | 19.0 [10.4, 35.2] (signed -4.3) | 14.0 [7.2, 33.4] (signed -9.9) | 20.7 [14.0, 40.3] (signed -12.2) | 18.0 [7.3, 27.4] (signed -10.3) |
| mass re-fed: stock | 17.2 [10.0, 34.7] (signed -9.7) | 28.0 [21.5, 33.1] (signed -28.0) | 28.3 [17.4, 37.4] (signed -18.1) | 36.4 [23.3, 43.9] (signed -36.4) |
| mass re-fed: carve | 14.4 [10.0, 34.7] (signed -6.3) | 28.0 [23.0, 34.6] (signed -26.6) | 22.3 [15.0, 37.4] (signed -17.4) | 36.4 [23.3, 49.2] (signed -31.9) |
| mass re-fed: plane | 21.5 [17.2, 31.3] (signed -19.3) | 23.1 [18.7, 26.2] (signed -23.1) | 26.6 [21.0, 35.6] (signed -24.2) | 23.9 [14.9, 37.0] (signed -22.6) |
| mass re-fed: blend | 20.0 [15.4, 24.7] (signed -17.7) | 23.1 [21.8, 25.3] (signed -23.1) | 24.1 [21.6, 36.1] (signed -22.7) | 28.1 [19.3, 38.7] (signed -23.4) |
| mass density alone: true volume | 17.1 [5.6, 31.0] (signed -17.1) | 17.1 [5.6, 31.0] (signed -17.1) | 17.1 [7.0, 31.0] (signed -17.1) | 17.1 [7.0, 31.0] (signed -17.1) |
| kcal shipped: gate | 19.2 [9.7, 35.7] (signed -13.5) | 31.5 [22.1, 35.0] (signed -31.5) | 31.8 [15.5, 43.4] (signed -19.1) | 40.0 [25.9, 49.2] (signed -35.3) |
| kcal shipped: carve | 14.8 [9.1, 35.7] (signed -11.1) | 31.5 [22.6, 35.0] (signed -31.5) | 31.8 [13.0, 43.4] (signed -13.0) | 40.0 [25.9, 49.2] (signed -35.5) |
| kcal shipped: plane | 17.9 [12.8, 32.2] (signed -7.4) | 20.4 [8.9, 32.4] (signed -13.7) | 31.4 [14.8, 40.5] (signed -12.9) | 25.2 [5.2, 32.2] (signed -9.9) |
| kcal re-fed: stock | 20.4 [9.7, 37.2] (signed -13.5) | 31.5 [22.1, 39.0] (signed -31.5) | 37.4 [15.5, 43.4] (signed -20.6) | 45.0 [25.9, 49.2] (signed -40.0) |
| kcal re-fed: carve | 14.8 [9.1, 35.7] (signed -11.1) | 31.5 [22.6, 35.0] (signed -31.5) | 31.8 [13.0, 43.4] (signed -13.0) | 40.0 [25.9, 49.2] (signed -35.5) |
| kcal re-fed: plane | 20.8 [10.5, 37.2] (signed -20.1) | 25.5 [20.2, 33.6] (signed -25.5) | 32.2 [16.3, 48.5] (signed -24.4) | 31.1 [12.9, 42.9] (signed -26.8) |
| kcal re-fed: blend | 22.0 [13.5, 31.0] (signed -18.6) | 28.4 [21.3, 32.7] (signed -28.4) | 29.0 [18.7, 46.1] (signed -23.5) | 34.2 [19.9, 44.8] (signed -31.1) |
| kcal density alone: true volume | 19.1 [6.6, 36.6] (signed -19.1) | 19.1 [6.6, 36.6] (signed -19.1) | 24.0 [6.7, 36.9] (signed -19.1) | 24.0 [6.7, 36.9] (signed -19.1) |
| kcal lookup alone: true mass | 8.6 [2.3, 12.8] (signed -8.6) | 8.6 [2.3, 12.8] (signed -8.6) | 9.3 [2.3, 12.8] (signed -8.6) | 9.3 [2.3, 12.8] (signed -8.6) |
| volume seen by the shipped rule: gate | 7.8 [5.5, 14.2] (signed 7.0) | 10.7 [5.4, 28.1] (signed 1.5) | 9.8 [6.3, 21.8] (signed 0.7) | 24.5 [13.4, 40.3] (signed -17.8) |
| volume seen by the shipped rule: plane | 16.9 [3.8, 29.7] (signed 16.9) | 10.3 [6.3, 28.1] (signed 7.4) | 18.5 [8.2, 34.9] (signed 15.1) | 11.7 [6.5, 17.3] (signed 8.7) |
| N (mass lines) | 14 items / 6 families | 14 items / 6 families | 14 items / 6 families | 14 items / 6 families |

