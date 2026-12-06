# DEV rows scored by the scorer of the second TEST event (gate G-dev): T arms and the component read-outs of A4 on the 46 DEV items

Label: **second TEST event (SAM 3D arms)**, separate from the registered result of docs/VOL_DIAL.md A7. Bootstrap B = 10000, seed 20261206, the food category as cluster, one set of draws per context; every interval is a 95 % percentile interval; score = the larger of the two sensors' median APE (%); `X - Y` = score(X) - score(Y) on the same items with the same draws (negative = X better); `*` marks an interval that excludes 0.

## Statements (A3 item 3, A4.w 3)

* T1 (S_mid|w0.75), gt masks, population all: "T_k is better than the owner's blend on held-out foods": T_k - C1 = -1.1 [-4.8, +0.6]: **does not hold: the interval of T_k - C1 includes 0**
* T2 (S_hid), gt masks, population all: "T_k is better than the owner's blend on held-out foods": T_k - C1 = +0.2 [-6.4, +4.6]: **does not hold: the interval of T_k - C1 includes 0**
* T3 (S_mid), gt masks, population all: "T_k is better than the owner's blend on held-out foods": T_k - C1 = +3.5 [-2.3, +7.3]: **does not hold: the interval of T_k - C1 includes 0**
* T1 (S_mid|w0.75), sam masks, population all (read-out, does not decide): "T_k is better than the owner's blend on held-out foods": T_k - C1 = -0.5 [-4.9, +1.3]: **does not hold: the interval of T_k - C1 includes 0**
* T2 (S_hid), sam masks, population all (read-out, does not decide): "T_k is better than the owner's blend on held-out foods": T_k - C1 = +0.7 [-6.0, +5.5]: **does not hold: the interval of T_k - C1 includes 0**
* T3 (S_mid), sam masks, population all (read-out, does not decide): "T_k is better than the owner's blend on held-out foods": T_k - C1 = +3.7 [-3.0, +6.6]: **does not hold: the interval of T_k - C1 includes 0**

## The event: 28 TEST objects

### gt masks, population all (all items): 46 items, 46 scenes, 21 categories

| arm | label | role | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b |
|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75, the owner's blend | reference | 7.0 [4.9, 14.8] | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | +3.6 / +2.3 | 34.5 / 32.8 | 12.3 / 10.5 |
| C2 | plane/stock | reference | 7.7 [4.1, 12.1] | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | +0.7 / -0.1 | 30.0 / 27.1 | 11.5 / 9.4 |
| R0 | stock/stock, the shipped gate | reference | 16.1 [10.9, 22.7] | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | +12.7 / +10.5 | 43.4 / 49.5 | 19.2 / 18.0 |
| T1 | S_mid/w0.75 | T | 5.8 [3.9, 11.1] | 5.8 [3.0, 11.1] | 5.3 [3.8, 7.2] | +1.2 / +0.1 | 26.2 / 26.0 | 10.4 / 9.2 |
| T2 | S_hid | T | 7.2 [5.9, 11.4] | 7.2 [3.9, 11.3] | 6.7 [4.8, 11.4] | +0.7 / -4.3 | 24.6 / 28.0 | 10.6 / 11.6 |
| T3 | S_mid | T | 10.4 [8.6, 14.3] | 10.4 [6.9, 14.1] | 10.2 [7.6, 13.0] | +6.3 / +2.7 | 28.0 / 23.1 | 13.2 / 12.4 |
| RO_f | f alone | readout | 23.7 [17.1, 30.1] | 23.7 [17.1, 30.1] | 17.7 [14.6, 24.5] | +23.7 / +17.7 | 50.5 / 44.1 | 26.7 / 22.1 |
| RO_fuse | S_fuse alone | readout | 22.0 [11.3, 32.6] | 14.1 [9.3, 23.4] | 22.0 [11.3, 32.6] | -10.9 / -21.8 | 49.5 / 55.9 | 21.6 / 25.5 |
| RO_f075 | f blended with plane closing, w 0.75 | readout | 7.9 [5.0, 15.8] | 7.9 [4.9, 15.8] | 6.7 [4.0, 10.2] | +5.5 / +4.4 | 33.9 / 29.0 | 13.0 / 10.5 |
| RO_fuse075 | S_fuse blended with plane closing, w 0.75 | readout | 9.2 [5.8, 13.2] | 7.8 [4.9, 13.2] | 9.2 [5.6, 12.2] | -2.7 / -5.8 | 24.8 / 24.4 | 11.0 / 10.8 |

| paired difference | kind | score difference [95 %] | ip median difference | v3b median difference |
|---|---|---|---|---|
| C1-R0 | first | -9.1 [-11.3, -4.4]* | -9.1 [-11.4, -4.3] | -6.2 [-10.1, -3.8] |
| C1-C2 | first | -0.7 [-2.5, +3.3] | -0.7 [-2.5, +3.3] | +0.2 [-1.4, +1.8] |
| C2-R0 | first | -8.4 [-12.1, -3.5]* | -8.4 [-12.6, -3.4] | -6.4 [-10.4, -3.1] |
| T1-C1 | T | -1.1 [-4.8, +0.6] | -1.1 [-4.9, +0.6] | -0.7 [-2.3, +1.0] |
| T1-C2 | T | -1.8 [-3.2, +1.0] | -1.8 [-3.3, +1.3] | -0.5 [-2.0, +1.2] |
| T1-R0 | T | -10.3 [-13.4, -5.1]* | -10.3 [-13.9, -5.2] | -7.0 [-10.9, -3.8] |
| T2-C1 | T | +0.2 [-6.4, +4.6] | +0.2 [-6.5, +4.7] | +0.7 [-2.4, +4.6] |
| T2-C2 | T | -0.5 [-4.4, +4.5] | -0.5 [-4.6, +4.7] | +0.9 [-2.2, +4.9] |
| T2-R0 | T | -8.9 [-13.9, -1.9]* | -8.9 [-14.4, -1.9] | -5.6 [-9.6, -1.1] |
| T3-C1 | T | +3.5 [-2.3, +7.3] | +3.5 [-2.6, +7.4] | +4.1 [+1.2, +6.2] |
| T3-C2 | T | +2.8 [-1.0, +7.5] | +2.8 [-1.7, +8.2] | +4.3 [+1.2, +7.1] |
| T3-R0 | T | -5.7 [-9.9, +0.2] | -5.7 [-10.5, +0.6] | -2.1 [-5.3, +0.5] |
| RO_f-C1 | component read-out (A4) | +16.7 [+9.7, +19.9]* | +16.7 [+9.6, +20.1] | +11.7 [+8.3, +17.0] |
| RO_f-C2 | component read-out (A4) | +16.0 [+8.3, +20.7]* | +16.0 [+8.3, +21.4] | +11.9 [+7.9, +17.5] |
| RO_f-T1 | component read-out (A4) | +17.9 [+10.8, +21.7]* | +17.9 [+10.9, +22.3] | +12.4 [+8.4, +18.0] |
| RO_fuse-C1 | component read-out (A4) | +15.1 [+3.8, +26.5]* | +7.1 [-1.9, +15.3] | +16.0 [+6.1, +26.7] |
| RO_fuse-C2 | component read-out (A4) | +14.4 [+3.2, +26.7]* | +6.4 [-0.8, +16.4] | +16.2 [+5.9, +27.2] |
| RO_fuse-T1 | component read-out (A4) | +16.2 [+5.4, +26.9]* | +8.2 [+1.4, +17.5] | +16.7 [+6.6, +27.2] |
| RO_f075-C1 | component read-out (A4) | +0.9 [-1.1, +2.3] | +0.9 [-1.2, +2.5] | +0.6 [-1.1, +2.4] |
| RO_f075-C2 | component read-out (A4) | +0.2 [-2.3, +4.3] | +0.2 [-2.4, +4.6] | +0.8 [-1.3, +3.1] |
| RO_f075-T1 | component read-out (A4) | +2.0 [-0.4, +5.9] | +2.0 [-0.3, +6.1] | +1.4 [-0.9, +3.3] |
| RO_fuse075-C1 | component read-out (A4) | +2.2 [-3.7, +5.4] | +0.8 [-4.2, +4.3] | +3.1 [-0.4, +5.9] |
| RO_fuse075-C2 | component read-out (A4) | +1.5 [-2.1, +5.6] | +0.1 [-2.6, +4.1] | +3.4 [-0.2, +6.2] |
| RO_fuse075-T1 | component read-out (A4) | +3.4 [-0.3, +5.9] | +1.9 [-1.0, +5.5] | +3.9 [+0.2, +6.2] |

### gt masks, population ge20 (true volume of 20 mL and above): 37 items, 37 scenes, 18 categories

| arm | label | role | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b |
|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75, the owner's blend | reference | 5.9 [4.4, 10.6] | 5.9 [4.3, 10.6] | 4.9 [3.2, 7.2] | +4.3 / +4.2 | 32.7 / 25.9 | 10.9 / 8.7 |
| C2 | plane/stock | reference | 5.9 [3.1, 11.2] | 5.9 [3.0, 11.2] | 4.7 [2.0, 6.6] | +0.7 / +0.5 | 29.1 / 23.8 | 10.2 / 8.2 |
| R0 | stock/stock, the shipped gate | reference | 12.9 [10.5, 19.1] | 12.9 [10.5, 19.1] | 11.3 [8.2, 15.3] | +12.9 / +11.3 | 42.8 / 32.5 | 18.6 / 14.8 |
| T1 | S_mid/w0.75 | T | 5.5 [3.8, 8.6] | 5.5 [1.8, 8.6] | 4.6 [3.5, 6.7] | +1.2 / +1.4 | 25.2 / 20.5 | 9.0 / 7.9 |
| T2 | S_hid | T | 6.3 [4.5, 10.8] | 6.3 [3.8, 10.8] | 6.1 [4.3, 9.8] | +0.7 / -4.3 | 21.2 / 22.9 | 8.9 / 9.3 |
| T3 | S_mid | T | 9.8 [7.7, 13.3] | 9.8 [5.6, 13.3] | 9.3 [7.4, 10.9] | +6.9 / +5.3 | 22.2 / 16.0 | 11.6 / 10.1 |
| RO_f | f alone | readout | 23.4 [17.2, 30.6] | 23.4 [16.9, 30.6] | 19.5 [16.8, 25.6] | +23.4 / +19.5 | 50.5 / 43.1 | 27.3 / 23.9 |
| RO_fuse | S_fuse alone | readout | 20.3 [10.3, 28.9] | 12.9 [8.7, 20.2] | 20.3 [10.3, 28.9] | -8.7 / -19.3 | 39.2 / 38.5 | 18.8 / 21.7 |
| RO_f075 | f blended with plane closing, w 0.75 | readout | 6.7 [4.7, 13.1] | 6.7 [4.7, 13.1] | 5.8 [3.0, 10.2] | +5.5 / +4.7 | 33.9 / 28.4 | 11.9 / 9.8 |
| RO_fuse075 | S_fuse blended with plane closing, w 0.75 | readout | 7.7 [4.9, 11.3] | 7.1 [4.8, 11.3] | 7.7 [2.9, 10.6] | -2.5 / -2.2 | 15.0 / 15.0 | 8.8 / 8.2 |

| paired difference | kind | score difference [95 %] | ip median difference | v3b median difference |
|---|---|---|---|---|
| C1-R0 | first | -7.1 [-11.8, -4.6]* | -7.1 [-12.0, -4.6] | -6.3 [-10.3, -3.0] |
| C1-C2 | first | -0.0 [-2.3, +2.6] | -0.0 [-2.4, +2.7] | +0.3 [-1.4, +2.3] |
| C2-R0 | first | -7.0 [-12.8, -3.6]* | -7.0 [-13.3, -3.6] | -6.6 [-11.3, -2.9] |
| T1-C1 | T | -0.3 [-3.3, +0.8] | -0.3 [-3.6, +1.1] | -0.3 [-1.5, +1.0] |
| T1-C2 | T | -0.4 [-3.1, +1.4] | -0.4 [-3.1, +1.9] | -0.0 [-1.5, +1.7] |
| T1-R0 | T | -7.4 [-13.4, -5.0]* | -7.4 [-13.6, -5.1] | -6.6 [-11.0, -2.8] |
| T2-C1 | T | +0.4 [-4.5, +4.8] | +0.4 [-4.5, +4.8] | +1.2 [-2.2, +4.8] |
| T2-C2 | T | +0.4 [-3.8, +5.1] | +0.4 [-4.4, +5.1] | +1.5 [-1.6, +5.3] |
| T2-R0 | T | -6.7 [-13.0, -1.8]* | -6.7 [-14.1, -2.0] | -5.1 [-9.6, +0.1] |
| T3-C1 | T | +4.0 [-0.4, +7.4] | +4.0 [-1.6, +7.6] | +4.4 [+1.7, +6.0] |
| T3-C2 | T | +3.9 [-0.9, +8.1] | +3.9 [-1.9, +8.3] | +4.6 [+1.7, +7.5] |
| T3-R0 | T | -3.1 [-9.3, -0.2]* | -3.1 [-10.6, +0.1] | -2.0 [-5.5, +1.8] |
| RO_f-C1 | component read-out (A4) | +17.5 [+11.2, +21.7]* | +17.5 [+11.0, +21.8] | +14.6 [+11.8, +19.7] |
| RO_f-C2 | component read-out (A4) | +17.5 [+10.0, +22.5]* | +17.5 [+9.7, +23.2] | +14.9 [+11.6, +20.0] |
| RO_f-T1 | component read-out (A4) | +17.8 [+11.6, +23.7]* | +17.8 [+11.4, +24.0] | +14.9 [+11.7, +20.1] |
| RO_fuse-C1 | component read-out (A4) | +14.5 [+4.3, +23.2]* | +7.1 [+1.1, +15.3] | +15.4 [+6.1, +24.0] |
| RO_fuse-C2 | component read-out (A4) | +14.4 [+3.3, +24.2]* | +7.0 [-0.2, +16.5] | +15.7 [+6.1, +24.8] |
| RO_fuse-T1 | component read-out (A4) | +14.8 [+5.3, +23.8]* | +7.4 [+2.2, +17.2] | +15.7 [+6.5, +24.3] |
| RO_f075-C1 | component read-out (A4) | +0.8 [-1.0, +2.4] | +0.8 [-1.1, +2.3] | +0.8 [-1.1, +3.1] |
| RO_f075-C2 | component read-out (A4) | +0.8 [-2.4, +4.3] | +0.8 [-2.5, +4.7] | +1.1 [-1.6, +4.1] |
| RO_f075-T1 | component read-out (A4) | +1.1 [-0.6, +5.1] | +1.1 [-0.6, +5.3] | +1.1 [-1.2, +4.1] |
| RO_fuse075-C1 | component read-out (A4) | +1.9 [-2.1, +5.2] | +1.3 [-2.4, +4.4] | +2.8 [-1.6, +5.9] |
| RO_fuse075-C2 | component read-out (A4) | +1.8 [-2.0, +5.7] | +1.2 [-2.2, +4.4] | +3.0 [-1.7, +6.3] |
| RO_fuse075-T1 | component read-out (A4) | +2.2 [-0.4, +5.4] | +1.6 [-0.7, +5.2] | +3.1 [-1.2, +5.8] |

### sam masks, population all (all items): 46 items, 46 scenes, 21 categories

| arm | label | role | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b |
|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75, the owner's blend | reference | 8.1 [5.4, 15.4] | 8.1 [5.2, 15.4] | 5.7 [4.9, 9.3] | +3.0 / +3.2 | 35.0 / 34.3 | 14.2 / 12.2 |
| C2 | plane/stock | reference | 7.9 [3.8, 13.4] | 7.9 [3.5, 13.4] | 5.6 [3.3, 11.8] | -0.2 / +0.4 | 33.1 / 30.4 | 13.3 / 11.5 |
| R0 | stock/stock, the shipped gate | reference | 18.2 [11.2, 23.9] | 18.2 [10.9, 23.9] | 13.6 [10.4, 18.8] | +12.5 / +10.4 | 44.2 / 48.1 | 21.0 / 20.0 |
| T1 | S_mid/w0.75 | T | 7.6 [4.0, 11.8] | 7.6 [3.5, 11.8] | 5.8 [3.3, 10.2] | +0.9 / +0.1 | 30.7 / 25.9 | 12.3 / 10.7 |
| T2 | S_hid | T | 8.7 [7.0, 12.6] | 8.7 [6.4, 12.6] | 7.6 [6.9, 10.7] | +1.3 / -5.2 | 27.0 / 32.0 | 12.8 / 13.4 |
| T3 | S_mid | T | 11.7 [9.5, 14.5] | 11.7 [9.4, 14.3] | 8.9 [6.5, 13.7] | +9.0 / +3.8 | 29.2 / 31.3 | 15.2 / 13.6 |
| RO_f | f alone | readout | 23.5 [16.9, 28.0] | 23.5 [16.4, 28.0] | 18.6 [15.1, 25.2] | +21.6 / +17.5 | 53.6 / 42.6 | 26.6 / 23.2 |
| RO_fuse | S_fuse alone | readout | 18.0 [11.9, 28.0] | 10.6 [6.9, 18.4] | 18.0 [11.9, 28.0] | -7.1 / -18.0 | 51.4 / 57.0 | 20.1 / 25.6 |
| RO_f075 | f blended with plane closing, w 0.75 | readout | 8.1 [5.4, 15.8] | 8.1 [5.4, 15.8] | 7.4 [4.4, 11.4] | +4.4 / +4.9 | 35.1 / 32.0 | 14.5 / 12.7 |
| RO_fuse075 | S_fuse blended with plane closing, w 0.75 | readout | 7.0 [5.3, 14.6] | 7.0 [5.1, 14.6] | 7.0 [4.3, 10.3] | -1.9 / -3.4 | 30.0 / 30.1 | 12.7 / 11.4 |

| paired difference | kind | score difference [95 %] | ip median difference | v3b median difference |
|---|---|---|---|---|
| C1-R0 | first | -10.1 [-12.8, -4.1]* | -10.1 [-12.9, -3.8] | -7.9 [-12.6, -4.6] |
| C1-C2 | first | +0.2 [-2.5, +3.7] | +0.2 [-2.5, +3.7] | +0.1 [-1.7, +2.2] |
| C2-R0 | first | -10.3 [-14.3, -3.2]* | -10.3 [-14.5, -2.9] | -8.0 [-13.5, -4.8] |
| T1-C1 | T | -0.5 [-4.9, +1.3] | -0.5 [-4.9, +1.3] | +0.2 [-1.9, +2.2] |
| T1-C2 | T | -0.3 [-3.1, +1.5] | -0.3 [-3.1, +1.6] | +0.2 [-1.6, +2.0] |
| T1-R0 | T | -10.6 [-14.3, -4.7]* | -10.6 [-14.5, -4.2] | -7.8 [-12.5, -4.5] |
| T2-C1 | T | +0.7 [-6.0, +5.5] | +0.7 [-6.2, +5.5] | +1.9 [-1.9, +5.3] |
| T2-C2 | T | +0.8 [-4.4, +6.0] | +0.8 [-4.7, +5.8] | +2.0 [-4.0, +6.5] |
| T2-R0 | T | -9.5 [-15.4, -1.9]* | -9.5 [-15.5, -1.2] | -6.0 [-11.1, -1.9] |
| T3-C1 | T | +3.7 [-3.0, +6.6] | +3.7 [-3.2, +6.6] | +3.3 [-0.7, +7.2] |
| T3-C2 | T | +3.8 [-1.3, +7.3] | +3.8 [-1.4, +7.5] | +3.4 [-0.2, +7.8] |
| T3-R0 | T | -6.5 [-11.8, -0.7]* | -6.5 [-11.9, -0.1] | -4.6 [-9.8, -0.8] |
| RO_f-C1 | component read-out (A4) | +15.5 [+8.2, +19.1]* | +15.5 [+7.6, +19.1] | +12.9 [+9.5, +18.7] |
| RO_f-C2 | component read-out (A4) | +15.6 [+7.3, +19.9]* | +15.6 [+6.9, +20.1] | +13.0 [+9.5, +18.9] |
| RO_f-T1 | component read-out (A4) | +15.9 [+9.2, +20.2]* | +15.9 [+8.6, +20.3] | +12.7 [+9.0, +18.8] |
| RO_fuse-C1 | component read-out (A4) | +9.9 [+1.8, +20.5]* | +2.5 [-4.9, +10.3] | +12.3 [+6.3, +22.6] |
| RO_fuse-C2 | component read-out (A4) | +10.1 [+2.3, +21.1]* | +2.7 [-3.6, +10.7] | +12.4 [+7.0, +22.5] |
| RO_fuse-T1 | component read-out (A4) | +10.4 [+4.3, +21.0]* | +3.0 [-2.0, +10.9] | +12.2 [+6.8, +21.8] |
| RO_f075-C1 | component read-out (A4) | +0.0 [-1.8, +2.0] | +0.0 [-1.9, +1.9] | +1.8 [-0.5, +3.8] |
| RO_f075-C2 | component read-out (A4) | +0.2 [-2.5, +4.3] | +0.2 [-2.6, +4.3] | +1.9 [-0.4, +4.3] |
| RO_f075-T1 | component read-out (A4) | +0.5 [-1.1, +4.4] | +0.5 [-1.4, +4.4] | +1.6 [-0.4, +4.4] |
| RO_fuse075-C1 | component read-out (A4) | -1.0 [-5.5, +4.1] | -1.0 [-6.0, +4.1] | +1.4 [-3.0, +4.7] |
| RO_fuse075-C2 | component read-out (A4) | -0.9 [-4.2, +4.7] | -0.9 [-4.4, +4.3] | +1.4 [-2.4, +5.1] |
| RO_fuse075-T1 | component read-out (A4) | -0.6 [-2.9, +4.7] | -0.6 [-3.3, +4.7] | +1.2 [-2.6, +4.4] |

### sam masks, population ge20 (true volume of 20 mL and above): 37 items, 37 scenes, 18 categories

| arm | label | role | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b |
|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75, the owner's blend | reference | 7.2 [4.9, 14.5] | 7.2 [4.3, 14.5] | 5.6 [3.2, 8.2] | +2.2 / +3.7 | 33.5 / 33.9 | 13.4 / 11.4 |
| C2 | plane/stock | reference | 7.8 [3.5, 12.5] | 7.8 [3.4, 12.5] | 4.8 [2.8, 7.5] | -0.2 / +0.7 | 31.6 / 32.4 | 12.7 / 10.7 |
| R0 | stock/stock, the shipped gate | reference | 15.3 [10.6, 21.5] | 15.3 [10.6, 21.5] | 12.6 [8.5, 17.0] | +12.7 / +10.6 | 43.8 / 45.8 | 20.4 / 17.4 |
| T1 | S_mid/w0.75 | T | 6.6 [3.5, 11.4] | 6.6 [3.3, 11.4] | 5.2 [2.6, 7.1] | +0.8 / +0.7 | 28.4 / 25.0 | 11.6 / 9.9 |
| T2 | S_hid | T | 7.2 [6.5, 10.7] | 6.8 [4.6, 10.7] | 7.2 [6.2, 9.8] | +0.8 / -5.3 | 22.8 / 24.3 | 11.1 / 12.2 |
| T3 | S_mid | T | 11.0 [9.3, 13.4] | 11.0 [9.3, 12.9] | 7.5 [6.2, 12.6] | +9.4 / +4.7 | 26.1 / 23.6 | 14.4 / 12.2 |
| RO_f | f alone | readout | 23.4 [16.5, 29.7] | 23.4 [16.4, 29.7] | 19.3 [15.9, 25.2] | +21.4 / +17.9 | 53.1 / 41.6 | 27.4 / 23.9 |
| RO_fuse | S_fuse alone | readout | 15.0 [10.7, 20.9] | 10.4 [6.6, 16.0] | 15.0 [10.7, 20.9] | -6.0 / -15.0 | 36.4 / 44.5 | 16.5 / 21.4 |
| RO_f075 | f blended with plane closing, w 0.75 | readout | 7.8 [5.4, 13.5] | 7.8 [4.8, 13.5] | 7.0 [4.1, 10.6] | +4.3 / +4.9 | 34.6 / 31.9 | 14.1 / 12.2 |
| RO_fuse075 | S_fuse blended with plane closing, w 0.75 | readout | 6.4 [5.1, 11.1] | 6.4 [5.1, 10.9] | 5.2 [4.0, 9.4] | -1.6 / -2.7 | 22.2 / 18.7 | 11.0 / 9.8 |

| paired difference | kind | score difference [95 %] | ip median difference | v3b median difference |
|---|---|---|---|---|
| C1-R0 | first | -8.1 [-11.7, -3.1]* | -8.1 [-11.7, -2.9] | -7.0 [-11.3, -2.9] |
| C1-C2 | first | -0.6 [-2.8, +3.0] | -0.6 [-3.1, +3.1] | +0.7 [-0.9, +2.5] |
| C2-R0 | first | -7.5 [-12.9, -2.1]* | -7.5 [-12.8, -1.7] | -7.8 [-13.1, -3.7] |
| T1-C1 | T | -0.5 [-3.0, +1.3] | -0.5 [-3.1, +1.5] | -0.3 [-2.2, +0.6] |
| T1-C2 | T | -1.1 [-3.2, +1.4] | -1.1 [-3.3, +1.4] | +0.4 [-1.5, +1.9] |
| T1-R0 | T | -8.7 [-13.0, -3.6]* | -8.7 [-13.3, -3.5] | -7.4 [-11.8, -3.4] |
| T2-C1 | T | -0.0 [-5.5, +4.7] | -0.4 [-6.6, +4.6] | +1.6 [-1.3, +4.8] |
| T2-C2 | T | -0.6 [-4.7, +5.7] | -1.0 [-5.4, +4.6] | +2.3 [-0.5, +6.2] |
| T2-R0 | T | -8.1 [-13.2, -1.3]* | -8.5 [-14.6, -1.8] | -5.4 [-10.1, -0.2] |
| T3-C1 | T | +3.9 [-1.8, +6.5] | +3.9 [-2.1, +6.7] | +1.9 [-1.2, +6.8] |
| T3-C2 | T | +3.2 [-1.1, +7.5] | +3.2 [-1.3, +7.5] | +2.7 [-0.1, +7.8] |
| T3-R0 | T | -4.3 [-8.9, +0.4] | -4.3 [-9.0, +0.4] | -5.1 [-9.5, +0.7] |
| RO_f-C1 | component read-out (A4) | +16.3 [+9.6, +20.3]* | +16.3 [+9.0, +20.4] | +13.7 [+10.2, +19.0] |
| RO_f-C2 | component read-out (A4) | +15.6 [+8.1, +21.6]* | +15.6 [+7.3, +21.6] | +14.4 [+11.3, +20.4] |
| RO_f-T1 | component read-out (A4) | +16.8 [+9.6, +21.4]* | +16.8 [+9.1, +21.7] | +14.0 [+11.0, +19.9] |
| RO_fuse-C1 | component read-out (A4) | +7.9 [+2.5, +14.3]* | +3.3 [-3.0, +9.7] | +9.5 [+5.4, +15.5] |
| RO_fuse-C2 | component read-out (A4) | +7.2 [+2.1, +15.5]* | +2.7 [-2.2, +9.4] | +10.2 [+7.0, +16.3] |
| RO_fuse-T1 | component read-out (A4) | +8.4 [+4.1, +15.2]* | +3.8 [-0.7, +10.2] | +9.8 [+6.5, +16.0] |
| RO_f075-C1 | component read-out (A4) | +0.6 [-1.3, +2.0] | +0.6 [-1.5, +2.0] | +1.5 [-0.4, +3.3] |
| RO_f075-C2 | component read-out (A4) | -0.0 [-2.7, +4.4] | -0.0 [-3.0, +4.4] | +2.2 [+0.1, +4.3] |
| RO_f075-T1 | component read-out (A4) | +1.1 [-1.2, +4.0] | +1.1 [-1.4, +4.0] | +1.8 [+0.2, +4.5] |
| RO_fuse075-C1 | component read-out (A4) | -0.7 [-4.5, +3.9] | -0.7 [-4.7, +3.7] | -0.4 [-3.3, +4.1] |
| RO_fuse075-C2 | component read-out (A4) | -1.4 [-4.0, +4.0] | -1.4 [-4.0, +3.6] | +0.4 [-2.2, +4.8] |
| RO_fuse075-T1 | component read-out (A4) | -0.2 [-2.9, +4.0] | -0.2 [-3.3, +3.9] | -0.0 [-1.7, +4.5] |

## The references on all items (the first event's numbers; the loss rule does not apply)

### gt masks, population all (all items) (first event, all items: the first event's own numbers): 46 items, 46 scenes, 21 categories

| arm | label | role | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b |
|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75, the owner's blend | reference | 7.0 [4.9, 14.8] | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | +3.6 / +2.3 | 34.5 / 32.8 | 12.3 / 10.5 |
| C2 | plane/stock | reference | 7.7 [4.1, 12.1] | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | +0.7 / -0.1 | 30.0 / 27.1 | 11.5 / 9.4 |
| R0 | stock/stock, the shipped gate | reference | 16.1 [10.9, 22.7] | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | +12.7 / +10.5 | 43.4 / 49.5 | 19.2 / 18.0 |

| paired difference | kind | score difference [95 %] | ip median difference | v3b median difference |
|---|---|---|---|---|
| C1-R0 | first | -9.1 [-11.3, -4.4]* | -9.1 [-11.4, -4.3] | -6.2 [-10.1, -3.8] |
| C1-C2 | first | -0.7 [-2.5, +3.3] | -0.7 [-2.5, +3.3] | +0.2 [-1.4, +1.8] |
| C2-R0 | first | -8.4 [-12.1, -3.5]* | -8.4 [-12.6, -3.4] | -6.4 [-10.4, -3.1] |

### gt masks, population ge20 (true volume of 20 mL and above) (first event, all items: the first event's own numbers): 37 items, 37 scenes, 18 categories

| arm | label | role | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b |
|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75, the owner's blend | reference | 5.9 [4.4, 10.6] | 5.9 [4.3, 10.6] | 4.9 [3.2, 7.2] | +4.3 / +4.2 | 32.7 / 25.9 | 10.9 / 8.7 |
| C2 | plane/stock | reference | 5.9 [3.1, 11.2] | 5.9 [3.0, 11.2] | 4.7 [2.0, 6.6] | +0.7 / +0.5 | 29.1 / 23.8 | 10.2 / 8.2 |
| R0 | stock/stock, the shipped gate | reference | 12.9 [10.5, 19.1] | 12.9 [10.5, 19.1] | 11.3 [8.2, 15.3] | +12.9 / +11.3 | 42.8 / 32.5 | 18.6 / 14.8 |

| paired difference | kind | score difference [95 %] | ip median difference | v3b median difference |
|---|---|---|---|---|
| C1-R0 | first | -7.1 [-11.8, -4.6]* | -7.1 [-12.0, -4.6] | -6.3 [-10.3, -3.0] |
| C1-C2 | first | -0.0 [-2.3, +2.6] | -0.0 [-2.4, +2.7] | +0.3 [-1.4, +2.3] |
| C2-R0 | first | -7.0 [-12.8, -3.6]* | -7.0 [-13.3, -3.6] | -6.6 [-11.3, -2.9] |

### sam masks, population all (all items) (first event, all items: the first event's own numbers): 46 items, 46 scenes, 21 categories

| arm | label | role | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b |
|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75, the owner's blend | reference | 8.1 [5.4, 15.4] | 8.1 [5.2, 15.4] | 5.7 [4.9, 9.3] | +3.0 / +3.2 | 35.0 / 34.3 | 14.2 / 12.2 |
| C2 | plane/stock | reference | 7.9 [3.8, 13.4] | 7.9 [3.5, 13.4] | 5.6 [3.3, 11.8] | -0.2 / +0.4 | 33.1 / 30.4 | 13.3 / 11.5 |
| R0 | stock/stock, the shipped gate | reference | 18.2 [11.2, 23.9] | 18.2 [10.9, 23.9] | 13.6 [10.4, 18.8] | +12.5 / +10.4 | 44.2 / 48.1 | 21.0 / 20.0 |

| paired difference | kind | score difference [95 %] | ip median difference | v3b median difference |
|---|---|---|---|---|
| C1-R0 | first | -10.1 [-12.8, -4.1]* | -10.1 [-12.9, -3.8] | -7.9 [-12.6, -4.6] |
| C1-C2 | first | +0.2 [-2.5, +3.7] | +0.2 [-2.5, +3.7] | +0.1 [-1.7, +2.2] |
| C2-R0 | first | -10.3 [-14.3, -3.2]* | -10.3 [-14.5, -2.9] | -8.0 [-13.5, -4.8] |

### sam masks, population ge20 (true volume of 20 mL and above) (first event, all items: the first event's own numbers): 37 items, 37 scenes, 18 categories

| arm | label | role | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b |
|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75, the owner's blend | reference | 7.2 [4.9, 14.5] | 7.2 [4.3, 14.5] | 5.6 [3.2, 8.2] | +2.2 / +3.7 | 33.5 / 33.9 | 13.4 / 11.4 |
| C2 | plane/stock | reference | 7.8 [3.5, 12.5] | 7.8 [3.4, 12.5] | 4.8 [2.8, 7.5] | -0.2 / +0.7 | 31.6 / 32.4 | 12.7 / 10.7 |
| R0 | stock/stock, the shipped gate | reference | 15.3 [10.6, 21.5] | 15.3 [10.6, 21.5] | 12.6 [8.5, 17.0] | +12.7 / +10.6 | 43.8 / 45.8 | 20.4 / 17.4 |

| paired difference | kind | score difference [95 %] | ip median difference | v3b median difference |
|---|---|---|---|---|
| C1-R0 | first | -8.1 [-11.7, -3.1]* | -8.1 [-11.7, -2.9] | -7.0 [-11.3, -2.9] |
| C1-C2 | first | -0.6 [-2.8, +3.0] | -0.6 [-3.1, +3.1] | +0.7 [-0.9, +2.5] |
| C2-R0 | first | -7.5 [-12.9, -2.1]* | -7.5 [-12.8, -1.7] | -7.8 [-13.1, -3.7] |

