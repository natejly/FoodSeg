### dev_v3: 50 scenes scored in all arms (default 50, subtract 50, gtdish 50 ran)

| arm | subset | n items | median strict APE [CI] | signed median | mean APE | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | all | 147 | 26.4 [20.5, 33.5] | -12.3 | 114.4 |  |
| default | bowls | 53 | 25.3 [15.4, 39.5] | -12.6 | 77.8 |  |
| default | plates | 94 | 28.4 [23.9, 35.2] | -9.5 | 135.1 |  |
| default | non-leaf | 132 | 24.2 [18.4, 28.0] | -15.4 | 43.5 |  |
| subtract | all | 147 | 25.7 [20.2, 32.4] | -13.5 | 110.1 | -0.7 [-3.4, 1.7] |
| subtract | bowls | 53 | 24.3 [14.6, 39.5] | -13.5 | 77.7 | -1.1 [-5.3, 1.8] |
| subtract | plates | 94 | 28.1 [21.1, 35.8] | -13.2 | 128.3 | -0.3 [-5.1, 2.2] |
| subtract | non-leaf | 132 | 22.9 [16.9, 28.6] | -15.3 | 43.6 | -1.3 [-3.9, 1.0] |
| gtdish | all | 147 | 27.5 [21.4, 39.5] | -16.5 | 97.6 | 1.1 [-2.9, 7.3] |
| gtdish | bowls | 53 | 25.5 [16.9, 46.9] | -13.6 | 77.5 | 0.2 [-2.6, 16.5] |
| gtdish | plates | 94 | 29.4 [24.9, 40.3] | -17.1 | 108.9 | 0.9 [-5.9, 7.2] |
| gtdish | non-leaf | 132 | 25.4 [19.6, 30.1] | -19.5 | 45.6 | 1.2 [-2.9, 5.5] |

Dish-total APE per scene (|sum of kept items / sum of GT items - 1|, median over scenes) [CI over scenes]:

| arm | all | bowls | plates | change vs default (all) |
|---|---|---|---|---|
| default | 16.0 [12.6, 27.3] | 14.4 | 28.6 |  |
### dev_v4test: 50 scenes scored in all arms (default 50, subtract 50, gtdish 50 ran)

| arm | subset | n items | median strict APE [CI] | signed median | mean APE | change vs default [CI] |
|---|---|---|---|---|---|---|
| default | all | 185 | 36.8 [28.0, 47.5] | -16.8 | 117.1 |  |
| default | bowls | 83 | 40.4 [29.5, 54.0] | -16.9 | 156.5 |  |
| default | plates | 102 | 33.0 [20.9, 43.8] | -16.2 | 85.1 |  |
| default | non-leaf | 170 | 33.0 [24.4, 40.1] | -19.2 | 44.6 |  |
| subtract | all | 185 | 36.8 [26.0, 44.7] | -20.1 | 114.9 | 0.0 [-6.9, 3.8] |
| subtract | bowls | 83 | 40.1 [26.0, 49.7] | -23.3 | 150.1 | -0.2 [-10.4, 6.0] |
| subtract | plates | 102 | 30.5 [22.4, 44.0] | -19.1 | 86.2 | -2.5 [-7.3, 4.0] |
| subtract | non-leaf | 170 | 30.2 [23.5, 40.1] | -22.7 | 44.2 | -2.9 [-7.2, 2.8] |
| gtdish | all | 185 | 35.8 [28.7, 41.0] | -19.4 | 106.9 | -1.0 [-7.4, 3.0] |
| gtdish | bowls | 83 | 40.5 [28.1, 51.0] | -24.5 | 140.7 | 0.1 [-8.7, 6.0] |
| gtdish | plates | 102 | 30.6 [23.5, 39.3] | -14.2 | 79.4 | -2.4 [-9.7, 7.2] |
| gtdish | non-leaf | 170 | 31.2 [24.7, 37.6] | -23.5 | 43.3 | -1.8 [-5.8, 4.1] |

Dish-total APE per scene (|sum of kept items / sum of GT items - 1|, median over scenes) [CI over scenes]:

| arm | all | bowls | plates | change vs default (all) |
|---|---|---|---|---|
| default | 19.0 [16.8, 23.7] | 19.5 | 19.0 |  |
