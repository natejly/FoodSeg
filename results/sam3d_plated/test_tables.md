<!-- scenes: gt 167 (84 TUNE / 83 TEST), sam 167 (84 TUNE / 83 TEST); consensus views exist: {'gt': True, 'sam': False} -->

### TEST, GT masks (frozen config)

| variant | n | median APE [95 % CI] | change vs S0 [CI] | % < 10 | dish-total median APE | bowl | plate | stacked | touching | isolated | small |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | 264 | **27.3** [23.1, 32.5] |  | 21 | 18.3 | 31.0 (103) | 24.1 (161) | 33.0 (146) | 45.9 (96) | 20.6 (79) | 55.8 (88) |
| S1.table.cons | 264 | **39.1** [31.7, 44.9] | +11.8 [+4.9, +18.6] | 15 | 22.9 | 52.7 (103) | 29.5 (161) | 39.7 (146) | 50.7 (96) | 38.3 (79) | 56.6 (88) |
| S2.table.single.0.5 | 264 | **30.9** [23.6, 35.9] | +3.6 [-1.1, +7.4] | 22 | 18.3 | 38.4 (103) | 23.6 (161) | 32.9 (146) | 43.3 (96) | 21.7 (79) | 58.3 (88) |

Allocation, TEST GT masks, mean |share error| pp (n): S0: 9.0 (238); S1.table.cons: 8.9 (238); S2.table.single.0.5: 8.7 (238)

### TEST, SAM masks (frozen config)

| variant | n | median APE [95 % CI] | change vs S0 [CI] | % < 10 | dish-total median APE | bowl | plate | stacked | touching | isolated | small |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | 264 | **30.3** [25.6, 36.3] |  | 20 | 15.1 | 47.9 (103) | 25.7 (161) | 34.9 (146) | 49.8 (96) | 20.2 (79) | 47.2 (88) |
| S1.table.cons | 264 | **41.7** [35.3, 48.4] | +11.4 [+5.4, +18.1] | 11 | 26.1 | 57.9 (103) | 33.7 (161) | 40.9 (146) | 54.7 (96) | 34.1 (79) | 67.5 (88) |
| S2.table.single.0.5 | 264 | **31.8** [25.3, 37.2] | +1.5 [-2.5, +5.7] | 23 | 15.1 | 50.4 (103) | 24.0 (161) | 34.6 (146) | 47.8 (96) | 19.5 (79) | 58.1 (88) |

### TUNE, GT masks (frozen config)

| variant | n | median APE [95 % CI] | change vs S0 [CI] | % < 10 | dish-total median APE | bowl | plate | stacked | touching | isolated | small |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | 257 | **24.9** [20.8, 29.0] |  | 21 | 17.2 | 26.4 (89) | 24.5 (168) | 25.0 (146) | 33.4 (80) | 24.1 (91) | 28.3 (86) |
| S1.table.cons | 257 | **36.9** [32.4, 42.2] | +12.0 [+5.7, +18.2] | 12 | 23.7 | 49.0 (89) | 32.4 (168) | 34.5 (146) | 52.9 (80) | 33.4 (91) | 45.4 (86) |
| S2.table.single.0.5 | 257 | **27.1** [24.2, 31.2] | +2.2 [-0.9, +5.5] | 14 | 17.2 | 29.2 (89) | 25.6 (168) | 26.4 (146) | 39.5 (80) | 26.9 (91) | 31.9 (86) |

Allocation, TUNE GT masks, mean |share error| pp (n): S0: 9.3 (226); S1.table.cons: 9.8 (226); S2.table.single.0.5: 9.4 (226)

### TUNE, SAM masks (frozen config)

| variant | n | median APE [95 % CI] | change vs S0 [CI] | % < 10 | dish-total median APE | bowl | plate | stacked | touching | isolated | small |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | 257 | **33.6** [27.4, 39.4] |  | 16 | 16.6 | 39.7 (89) | 31.5 (168) | 36.9 (146) | 62.6 (80) | 24.1 (91) | 48.9 (86) |
| S1.table.cons | 257 | **42.7** [36.2, 47.5] | +9.1 [+1.6, +16.6] | 11 | 27.4 | 57.4 (89) | 36.6 (168) | 44.4 (146) | 67.0 (80) | 35.4 (91) | 61.1 (86) |
| S2.table.single.0.5 | 257 | **32.9** [29.4, 38.9] | -0.7 [-4.4, +4.7] | 13 | 16.6 | 40.0 (89) | 31.3 (168) | 36.0 (146) | 62.8 (80) | 28.5 (91) | 50.6 (86) |

S1 coverage gt: 514/517 kept items have a SAM 3D volume (the rest keep the S0 volume).

S1 coverage sam: 610/660 kept items have a SAM 3D volume (the rest keep the S0 volume).
