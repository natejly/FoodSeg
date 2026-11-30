### TEST (v3 train, 158 scenes, frozen c0a545c3): 158 scenes scored in all arms (default 158, subtract 158, informed 158, gtdish 158 ran)

| arm | subset | n items | median strict APE [CI] | signed median | mean APE | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | all | 546 | 28.1 [23.9, 31.1] | -12.3 | 67.4 |  |
| default | bowls | 179 | 26.5 [20.1, 35.5] | -1.5 | 84.8 |  |
| default | plates | 367 | 28.5 [24.2, 31.0] | -16.3 | 58.9 |  |
| default | non-leaf | 521 | 26.1 [22.3, 30.0] | -14.5 | 37.3 |  |
| subtract | all | 546 | 27.1 [23.8, 30.4] | -15.3 | 64.4 | -1.0 [-2.7, 1.4] |
| subtract | bowls | 179 | 25.3 [20.3, 36.8] | -9.0 | 80.1 | -1.3 [-6.7, 3.9] |
| subtract | plates | 367 | 27.3 [24.3, 30.8] | -17.3 | 56.8 | -1.2 [-2.5, 1.4] |
| subtract | non-leaf | 521 | 25.8 [22.3, 28.6] | -16.9 | 35.7 | -0.3 [-2.5, 1.6] |
| informed | all | 546 | 27.1 [23.8, 30.4] | -15.3 | 64.4 | -1.0 [-2.7, 1.4] |
| informed | bowls | 179 | 25.3 [20.3, 36.8] | -9.0 | 80.1 | -1.3 [-6.7, 3.9] |
| informed | plates | 367 | 27.3 [24.3, 30.8] | -17.3 | 56.8 | -1.2 [-2.5, 1.4] |
| informed | non-leaf | 521 | 25.8 [22.3, 28.6] | -16.9 | 35.7 | -0.3 [-2.5, 1.6] |
| gtdish | all | 546 | 28.7 [24.0, 32.2] | -17.0 | 61.6 | 0.5 [-3.1, 3.7] |
| gtdish | bowls | 179 | 31.4 [20.5, 36.8] | -12.1 | 78.4 | 4.9 [-5.1, 10.5] |
| gtdish | plates | 367 | 27.5 [24.5, 31.1] | -19.8 | 53.4 | -1.1 [-3.6, 2.7] |
| gtdish | non-leaf | 521 | 25.8 [23.5, 30.1] | -18.4 | 35.7 | -0.3 [-3.2, 3.3] |

Dish-total APE per scene (|sum of kept items / sum of GT items - 1|, median over scenes) [CI over scenes]:

| arm | all | bowls | plates | change vs default (all) |
|---|---|---|---|---|
| default | 19.5 [16.9, 21.3] | 18.1 | 20.9 |  |
| subtract | 19.2 [16.2, 21.6] | 16.0 | 21.6 | -0.3 [-2.4, 1.2] |
| informed | 19.2 [16.2, 21.6] | 16.0 | 21.6 | -0.3 [-2.4, 1.2] |
| gtdish | 19.6 [15.9, 21.0] | 17.1 | 20.2 | 0.1 [-3.6, 2.1] |

Dish-support error under the food (mm vs the GT dish envelope; mean over scenes of the per-scene mean |error|; signed = median of per-scene medians):

| arm | dish | scenes | mean abs err mm | signed med mm | mae r<0.4R | mae 0.4-0.7R | mae >0.7R |
|---|---|---|---|---|---|---|---|
| default | plates | 90 | 2.8 | -0.7 | 2.4 | 2.8 | 6.1 |
| default | bowls | 55 | 3.9 | -1.8 | 3.2 | 3.6 | 5.5 |
| subtract | plates | 91 | 2.6 | -0.9 | 2.2 | 2.7 | 4.9 |
| subtract | bowls | 67 | 4.0 | -1.6 | 3.4 | 3.7 | 5.6 |
| informed | plates | 91 | 2.6 | -0.9 | 2.2 | 2.7 | 4.9 |
| informed | bowls | 67 | 4.0 | -1.6 | 3.4 | 3.7 | 5.6 |
| gtdish | plates | 91 | 0.0 | +0.0 | 0.0 | 0.0 | 0.0 |
| gtdish | bowls | 67 | 0.0 | +0.0 | 0.0 | 0.0 | 0.0 |
