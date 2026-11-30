### TUNE (v3 train, 82 scenes; design set): 82 scenes scored in all arms (default 82, subtract 82, informed 82, surface 82, gtdish 82 ran)

| arm | subset | n items | median strict APE [CI] | signed median | mean APE | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | all | 270 | 27.2 [21.3, 32.1] | -7.3 | 101.1 |  |
| default | bowls | 100 | 30.6 [21.2, 39.2] | -7.1 | 120.8 |  |
| default | plates | 170 | 24.4 [18.8, 31.9] | -7.3 | 89.4 |  |
| default | non-leaf | 251 | 24.2 [19.3, 30.3] | -9.1 | 34.1 |  |
| subtract | all | 270 | 25.0 [21.0, 29.7] | -8.2 | 83.4 | -2.2 [-5.3, 1.0] |
| subtract | bowls | 100 | 25.7 [20.9, 31.7] | -8.6 | 84.5 | -4.9 [-10.8, 0.5] |
| subtract | plates | 170 | 24.4 [18.9, 32.6] | -8.2 | 82.7 | 0.1 [-2.5, 2.9] |
| subtract | non-leaf | 251 | 22.7 [19.0, 26.9] | -11.9 | 32.0 | -1.5 [-5.0, 1.3] |
| informed | all | 270 | 25.0 [21.0, 29.7] | -8.2 | 83.4 | -2.2 [-5.3, 1.0] |
| informed | bowls | 100 | 25.7 [20.9, 31.7] | -8.6 | 84.5 | -4.9 [-10.8, 0.5] |
| informed | plates | 170 | 24.4 [18.9, 32.6] | -8.2 | 82.7 | 0.1 [-2.5, 2.9] |
| informed | non-leaf | 251 | 22.7 [19.0, 26.9] | -11.9 | 32.0 | -1.5 [-5.0, 1.3] |
| surface | all | 270 | 27.3 [21.3, 32.8] | -8.1 | 99.3 | 0.1 [-1.5, 2.2] |
| surface | bowls | 100 | 29.4 [21.2, 38.8] | -7.1 | 120.4 | -1.3 [-4.1, 0.7] |
| surface | plates | 170 | 25.2 [19.1, 33.7] | -8.2 | 86.9 | 0.9 [-0.8, 4.1] |
| surface | non-leaf | 251 | 24.8 [19.6, 30.5] | -10.7 | 34.3 | 0.6 [-1.0, 2.5] |
| gtdish | all | 270 | 23.9 [20.1, 29.6] | -10.1 | 79.4 | -3.3 [-6.5, 1.6] |
| gtdish | bowls | 100 | 29.3 [22.0, 35.1] | -10.9 | 86.8 | -1.3 [-7.5, 5.6] |
| gtdish | plates | 170 | 21.8 [18.1, 28.0] | -9.8 | 75.0 | -2.6 [-7.5, 1.6] |
| gtdish | non-leaf | 251 | 22.1 [18.5, 26.7] | -13.9 | 31.8 | -2.1 [-6.3, 1.7] |

Dish-total APE per scene (|sum of kept items / sum of GT items - 1|, median over scenes) [CI over scenes]:

| arm | all | bowls | plates | change vs default (all) |
|---|---|---|---|---|
| default | 11.9 [7.9, 16.1] | 14.4 | 7.8 |  |
| subtract | 11.3 [8.0, 15.8] | 13.2 | 8.7 | -0.6 [-3.3, 2.1] |
| informed | 11.3 [8.0, 15.8] | 13.2 | 8.7 | -0.6 [-3.3, 2.1] |
| surface | 12.4 [8.0, 16.8] | 14.4 | 8.6 | 0.5 [-0.0, 2.5] |
| gtdish | 11.6 [8.5, 14.9] | 17.6 | 9.2 | -0.3 [-4.6, 6.1] |

Dish-support error under the food (mm vs the GT dish envelope; mean over scenes of the per-scene mean |error|; signed = median of per-scene medians):

| arm | dish | scenes | mean abs err mm | signed med mm | mae r<0.4R | mae 0.4-0.7R | mae >0.7R |
|---|---|---|---|---|---|---|---|
| default | plates | 46 | 2.6 | -0.7 | 2.1 | 2.6 | 5.3 |
| default | bowls | 30 | 6.2 | -0.9 | 5.2 | 5.9 | 7.6 |
| subtract | plates | 47 | 2.5 | -0.7 | 2.2 | 2.5 | 4.3 |
| subtract | bowls | 35 | 5.3 | -0.9 | 4.4 | 5.2 | 6.3 |
| informed | plates | 47 | 2.5 | -0.7 | 2.2 | 2.5 | 4.3 |
| informed | bowls | 35 | 5.3 | -0.9 | 4.4 | 5.2 | 6.3 |
| surface | plates | 46 | 2.6 | -0.7 | 2.1 | 2.6 | 5.3 |
| surface | bowls | 30 | 6.2 | -0.9 | 5.2 | 5.9 | 7.6 |
| gtdish | plates | 47 | 0.0 | +0.0 | 0.0 | 0.0 | 0.0 |
| gtdish | bowls | 35 | 0.0 | +0.0 | 0.0 | 0.0 | 0.0 |
