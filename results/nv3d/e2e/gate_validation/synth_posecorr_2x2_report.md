items v3 142, v4 175; scenes v3 50, v4 50; stacked 172, soft 166, leaf 27; items with a SAM 3D ext value: v3 137, v4 0. stack_fracs vs leakage.json on v3: class agrees on 98.6 % of 142 items.

Gate N=1000: pose correction kept in 96 of 100 scenes (flipped to uncorrected: 4).

Gate N=500: pose correction kept in 97 of 100 scenes (flipped to uncorrected: 3).

### v3: shell x pose_correct, plane

| subset | n (scenes) | estimator | median APE | mean APE | median signed |
|---|---|---|---|---|---|
| all | 142 (50) | A shell 0.7 / pose off (shipped auto) | 30.7 | 98.5 | -14.7 |
| all | 142 (50) | B shell 0 / pose off | 30.3 | 99.5 | -14.0 |
| all | 142 (50) | C shell 0.7 / pose on | 27.2 | 93.8 | -11.6 |
| all | 142 (50) | D shell 0 / pose on | 22.8 | 97.3 | -7.4 |
| all | 142 (50) | P0 plane + underside-v1 / pose off (shipped plane) | 40.4 | 101.6 | -21.1 |
| all | 142 (50) | P1 plane + underside-v1 / pose on | 34.5 | 104.8 | -16.0 |
| all | 142 (50) | G1000a pose gate N=1000, shell 0.7 | 27.2 | 95.6 | -11.6 |
| all | 142 (50) | G1000b pose gate N=1000, shell 0 | 22.8 | 99.1 | -7.4 |
| all | 142 (50) | G1000p pose gate N=1000, plane | 34.5 | 104.5 | -16.0 |
| all | 142 (50) | G500a pose gate N=500, shell 0.7 | 27.2 | 93.8 | -11.6 |
| all | 142 (50) | G500b pose gate N=500, shell 0 | 22.8 | 97.3 | -7.4 |
| all | 142 (50) | G500p pose gate N=500, plane | 34.5 | 104.8 | -16.0 |
| stacked | 74 (34) | A shell 0.7 / pose off (shipped auto) | 38.1 | 64.3 | -35.5 |
| stacked | 74 (34) | B shell 0 / pose off | 37.9 | 65.0 | -31.7 |
| stacked | 74 (34) | C shell 0.7 / pose on | 34.8 | 56.8 | -30.5 |
| stacked | 74 (34) | D shell 0 / pose on | 31.7 | 57.1 | -22.7 |
| stacked | 74 (34) | P0 plane + underside-v1 / pose off (shipped plane) | 51.6 | 72.6 | -44.9 |
| stacked | 74 (34) | P1 plane + underside-v1 / pose on | 43.4 | 68.2 | -36.4 |
| stacked | 74 (34) | G1000a pose gate N=1000, shell 0.7 | 34.8 | 60.4 | -30.5 |
| stacked | 74 (34) | G1000b pose gate N=1000, shell 0 | 31.7 | 60.7 | -22.7 |
| stacked | 74 (34) | G1000p pose gate N=1000, plane | 43.4 | 67.7 | -36.4 |
| stacked | 74 (34) | G500a pose gate N=500, shell 0.7 | 34.8 | 56.8 | -30.5 |
| stacked | 74 (34) | G500b pose gate N=500, shell 0 | 31.7 | 57.1 | -22.7 |
| stacked | 74 (34) | G500p pose gate N=500, plane | 43.4 | 68.2 | -36.4 |
| isolated | 68 (46) | A shell 0.7 / pose off (shipped auto) | 23.0 | 135.7 | -5.1 |
| isolated | 68 (46) | B shell 0 / pose off | 23.1 | 137.0 | -2.6 |
| isolated | 68 (46) | C shell 0.7 / pose on | 19.2 | 134.0 | -2.8 |
| isolated | 68 (46) | D shell 0 / pose on | 16.4 | 141.0 | +2.0 |
| isolated | 68 (46) | P0 plane + underside-v1 / pose off (shipped plane) | 19.5 | 133.2 | -6.1 |
| isolated | 68 (46) | P1 plane + underside-v1 / pose on | 20.8 | 144.6 | -0.2 |
| isolated | 68 (46) | G1000a pose gate N=1000, shell 0.7 | 19.2 | 134.0 | -2.8 |
| isolated | 68 (46) | G1000b pose gate N=1000, shell 0 | 16.4 | 141.0 | +2.0 |
| isolated | 68 (46) | G1000p pose gate N=1000, plane | 20.8 | 144.6 | -0.2 |
| isolated | 68 (46) | G500a pose gate N=500, shell 0.7 | 19.2 | 134.0 | -2.8 |
| isolated | 68 (46) | G500b pose gate N=500, shell 0 | 16.4 | 141.0 | +2.0 |
| isolated | 68 (46) | G500p pose gate N=500, plane | 20.8 | 144.6 | -0.2 |
| isolated non-leaf | 60 (43) | A shell 0.7 / pose off (shipped auto) | 17.0 | 45.4 | -7.0 |
| isolated non-leaf | 60 (43) | B shell 0 / pose off | 16.5 | 46.9 | -6.2 |
| isolated non-leaf | 60 (43) | C shell 0.7 / pose on | 16.1 | 40.7 | -4.0 |
| isolated non-leaf | 60 (43) | D shell 0 / pose on | 13.6 | 43.7 | +1.0 |
| isolated non-leaf | 60 (43) | P0 plane + underside-v1 / pose off (shipped plane) | 18.1 | 55.2 | -8.8 |
| isolated non-leaf | 60 (43) | P1 plane + underside-v1 / pose on | 16.6 | 52.6 | -5.9 |
| isolated non-leaf | 60 (43) | G1000a pose gate N=1000, shell 0.7 | 16.1 | 40.7 | -4.0 |
| isolated non-leaf | 60 (43) | G1000b pose gate N=1000, shell 0 | 13.6 | 43.7 | +1.0 |
| isolated non-leaf | 60 (43) | G1000p pose gate N=1000, plane | 16.6 | 52.6 | -5.9 |
| isolated non-leaf | 60 (43) | G500a pose gate N=500, shell 0.7 | 16.1 | 40.7 | -4.0 |
| isolated non-leaf | 60 (43) | G500b pose gate N=500, shell 0 | 13.6 | 43.7 | +1.0 |
| isolated non-leaf | 60 (43) | G500p pose gate N=500, plane | 16.6 | 52.6 | -5.9 |
| soft | 80 (43) | A shell 0.7 / pose off (shipped auto) | 30.2 | 50.6 | -20.7 |
| soft | 80 (43) | B shell 0 / pose off | 28.0 | 51.4 | -19.2 |
| soft | 80 (43) | C shell 0.7 / pose on | 24.2 | 46.2 | -12.0 |
| soft | 80 (43) | D shell 0 / pose on | 21.3 | 48.3 | -7.8 |
| soft | 80 (43) | P0 plane + underside-v1 / pose off (shipped plane) | 38.0 | 60.6 | -24.9 |
| soft | 80 (43) | P1 plane + underside-v1 / pose on | 31.6 | 55.5 | -19.3 |
| soft | 80 (43) | G1000a pose gate N=1000, shell 0.7 | 24.2 | 46.2 | -12.0 |
| soft | 80 (43) | G1000b pose gate N=1000, shell 0 | 21.3 | 48.3 | -7.8 |
| soft | 80 (43) | G1000p pose gate N=1000, plane | 31.6 | 55.5 | -19.3 |
| soft | 80 (43) | G500a pose gate N=500, shell 0.7 | 24.2 | 46.2 | -12.0 |
| soft | 80 (43) | G500b pose gate N=500, shell 0 | 21.3 | 48.3 | -7.8 |
| soft | 80 (43) | G500p pose gate N=500, plane | 31.6 | 55.5 | -19.3 |
| rigid | 62 (24) | A shell 0.7 / pose off (shipped auto) | 35.9 | 160.4 | -6.7 |
| rigid | 62 (24) | B shell 0 / pose off | 35.9 | 161.5 | -6.7 |
| rigid | 62 (24) | C shell 0.7 / pose on | 30.3 | 155.2 | -11.6 |
| rigid | 62 (24) | D shell 0 / pose on | 23.2 | 160.4 | -5.7 |
| rigid | 62 (24) | P0 plane + underside-v1 / pose off (shipped plane) | 42.7 | 154.6 | -16.4 |
| rigid | 62 (24) | P1 plane + underside-v1 / pose on | 36.4 | 168.4 | -11.4 |
| rigid | 62 (24) | G1000a pose gate N=1000, shell 0.7 | 30.3 | 159.5 | -11.6 |
| rigid | 62 (24) | G1000b pose gate N=1000, shell 0 | 23.2 | 164.7 | -5.7 |
| rigid | 62 (24) | G1000p pose gate N=1000, plane | 36.4 | 167.8 | -11.4 |
| rigid | 62 (24) | G500a pose gate N=500, shell 0.7 | 30.3 | 155.2 | -11.6 |
| rigid | 62 (24) | G500b pose gate N=500, shell 0 | 23.2 | 160.4 | -5.7 |
| rigid | 62 (24) | G500p pose gate N=500, plane | 36.4 | 168.4 | -11.4 |

Median-APE difference first minus second, scene-clustered bootstrap 95 % CI:

| subset | contrast | diff pp [CI] |
|---|---|---|
| all | B vs A | -0.4 [-4.8, +0.2] |
| all | C vs A | -3.5 [-12.1, +1.9] |
| all | D vs A | -7.9 [-14.7, -1.7] |
| all | D vs C | -4.3 [-7.2, +0.0] |
| all | P0 vs A | +9.7 [-0.8, +18.9] |
| all | P1 vs P0 | -5.9 [-15.1, +3.8] |
| all | G1000a vs A | -3.5 [-12.1, +1.9] |
| all | G1000a vs C | +0.0 [+0.0, +0.0] |
| all | G1000b vs B | -7.5 [-14.1, -1.4] |
| all | G1000b vs D | +0.0 [+0.0, +0.0] |
| all | G1000p vs P0 | -5.9 [-15.1, +3.8] |
| all | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| all | G500a vs A | -3.5 [-12.1, +1.9] |
| all | G500a vs C | +0.0 [+0.0, +0.0] |
| all | G500b vs B | -7.5 [-14.1, -1.4] |
| all | G500b vs D | +0.0 [+0.0, +0.0] |
| all | G500p vs P0 | -5.9 [-15.1, +3.8] |
| all | G500p vs P1 | +0.0 [+0.0, +0.0] |
| stacked | B vs A | -0.2 [-5.1, +0.0] |
| stacked | C vs A | -3.3 [-14.1, +5.0] |
| stacked | D vs A | -6.4 [-18.0, +4.6] |
| stacked | D vs C | -3.1 [-9.6, +1.4] |
| stacked | P0 vs A | +13.5 [+4.7, +20.8] |
| stacked | P1 vs P0 | -8.2 [-20.8, +2.3] |
| stacked | G1000a vs A | -3.3 [-14.1, +5.0] |
| stacked | G1000a vs C | +0.0 [+0.0, +0.0] |
| stacked | G1000b vs B | -6.2 [-17.4, +4.6] |
| stacked | G1000b vs D | +0.0 [+0.0, +0.0] |
| stacked | G1000p vs P0 | -8.2 [-20.8, +2.3] |
| stacked | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| stacked | G500a vs A | -3.3 [-14.1, +5.0] |
| stacked | G500a vs C | +0.0 [+0.0, +0.0] |
| stacked | G500b vs B | -6.2 [-17.4, +4.6] |
| stacked | G500b vs D | +0.0 [+0.0, +0.0] |
| stacked | G500p vs P0 | -8.2 [-20.8, +2.3] |
| stacked | G500p vs P1 | +0.0 [+0.0, +0.0] |
| isolated | B vs A | +0.1 [-4.9, +4.0] |
| isolated | C vs A | -3.8 [-11.3, +3.9] |
| isolated | D vs A | -6.6 [-14.5, +3.2] |
| isolated | D vs C | -2.8 [-6.5, +2.5] |
| isolated | P0 vs A | -3.5 [-11.8, +8.5] |
| isolated | P1 vs P0 | +1.3 [-5.8, +6.2] |
| isolated | G1000a vs A | -3.8 [-11.3, +3.9] |
| isolated | G1000a vs C | +0.0 [+0.0, +0.0] |
| isolated | G1000b vs B | -6.7 [-13.1, +3.2] |
| isolated | G1000b vs D | +0.0 [+0.0, +0.0] |
| isolated | G1000p vs P0 | +1.3 [-5.8, +6.2] |
| isolated | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| isolated | G500a vs A | -3.8 [-11.3, +3.9] |
| isolated | G500a vs C | +0.0 [+0.0, +0.0] |
| isolated | G500b vs B | -6.7 [-13.1, +3.2] |
| isolated | G500b vs D | +0.0 [+0.0, +0.0] |
| isolated | G500p vs P0 | +1.3 [-5.8, +6.2] |
| isolated | G500p vs P1 | +0.0 [+0.0, +0.0] |
| isolated non-leaf | B vs A | -0.4 [-2.9, +4.2] |
| isolated non-leaf | C vs A | -0.9 [-9.7, +3.2] |
| isolated non-leaf | D vs A | -3.3 [-13.3, +2.9] |
| isolated non-leaf | D vs C | -2.5 [-6.8, +3.8] |
| isolated non-leaf | P0 vs A | +1.2 [-9.9, +6.7] |
| isolated non-leaf | P1 vs P0 | -1.5 [-5.1, +4.6] |
| isolated non-leaf | G1000a vs A | -0.9 [-9.7, +3.2] |
| isolated non-leaf | G1000a vs C | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G1000b vs B | -2.9 [-12.1, +3.3] |
| isolated non-leaf | G1000b vs D | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G1000p vs P0 | -1.5 [-5.1, +4.6] |
| isolated non-leaf | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500a vs A | -0.9 [-9.7, +3.2] |
| isolated non-leaf | G500a vs C | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500b vs B | -2.9 [-12.1, +3.3] |
| isolated non-leaf | G500b vs D | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500p vs P0 | -1.5 [-5.1, +4.6] |
| isolated non-leaf | G500p vs P1 | +0.0 [+0.0, +0.0] |
| soft | B vs A | -2.2 [-5.1, +0.0] |
| soft | C vs A | -5.9 [-15.1, +1.7] |
| soft | D vs A | -8.9 [-16.6, +0.6] |
| soft | D vs C | -2.9 [-6.1, +3.0] |
| soft | P0 vs A | +7.9 [-2.0, +17.8] |
| soft | P1 vs P0 | -6.4 [-16.4, +0.9] |
| soft | G1000a vs A | -5.9 [-15.1, +1.7] |
| soft | G1000a vs C | +0.0 [+0.0, +0.0] |
| soft | G1000b vs B | -6.7 [-15.2, +2.5] |
| soft | G1000b vs D | +0.0 [+0.0, +0.0] |
| soft | G1000p vs P0 | -6.4 [-16.4, +0.9] |
| soft | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| soft | G500a vs A | -5.9 [-15.1, +1.7] |
| soft | G500a vs C | +0.0 [+0.0, +0.0] |
| soft | G500b vs B | -6.7 [-15.2, +2.5] |
| soft | G500b vs D | +0.0 [+0.0, +0.0] |
| soft | G500p vs P0 | -6.4 [-16.4, +0.9] |
| soft | G500p vs P1 | +0.0 [+0.0, +0.0] |
| rigid | B vs A | +0.0 [-3.9, +1.5] |
| rigid | C vs A | -5.6 [-11.1, +6.6] |
| rigid | D vs A | -12.7 [-14.9, +4.4] |
| rigid | D vs C | -7.1 [-9.7, +0.0] |
| rigid | P0 vs A | +6.8 [-8.7, +27.9] |
| rigid | P1 vs P0 | -6.4 [-16.9, +10.5] |
| rigid | G1000a vs A | -5.6 [-11.1, +6.6] |
| rigid | G1000a vs C | +0.0 [+0.0, +0.0] |
| rigid | G1000b vs B | -12.7 [-14.8, +2.8] |
| rigid | G1000b vs D | +0.0 [+0.0, +0.0] |
| rigid | G1000p vs P0 | -6.4 [-16.9, +10.5] |
| rigid | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| rigid | G500a vs A | -5.6 [-11.1, +6.6] |
| rigid | G500a vs C | +0.0 [+0.0, +0.0] |
| rigid | G500b vs B | -12.7 [-14.8, +2.8] |
| rigid | G500b vs D | +0.0 [+0.0, +0.0] |
| rigid | G500p vs P0 | -6.4 [-16.9, +10.5] |
| rigid | G500p vs P1 | +0.0 [+0.0, +0.0] |

### v3: SAM 3D ext vs shipped auto / plane, only the 137 items with SAM 3D output

| subset | n (scenes) | estimator | median APE | mean APE | median signed |
|---|---|---|---|---|---|
| all | 137 (49) | A shell 0.7 / pose off (shipped auto) | 29.7 | 89.4 | -14.1 |
| all | 137 (49) | P0 plane + underside-v1 / pose off (shipped plane) | 36.6 | 92.8 | -20.6 |
| all | 137 (49) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 49.5 | 59.4 | -37.1 |
| stacked | 72 (33) | A shell 0.7 / pose off (shipped auto) | 36.6 | 63.9 | -33.8 |
| stacked | 72 (33) | P0 plane + underside-v1 / pose off (shipped plane) | 51.2 | 72.3 | -44.1 |
| stacked | 72 (33) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 54.0 | 55.3 | -42.9 |
| isolated | 65 (44) | A shell 0.7 / pose off (shipped auto) | 19.0 | 117.6 | -4.7 |
| isolated | 65 (44) | P0 plane + underside-v1 / pose off (shipped plane) | 19.2 | 115.6 | -6.4 |
| isolated | 65 (44) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 43.3 | 64.0 | -17.0 |
| isolated non-leaf | 59 (43) | A shell 0.7 / pose off (shipped auto) | 16.7 | 44.7 | -6.4 |
| isolated non-leaf | 59 (43) | P0 plane + underside-v1 / pose off (shipped plane) | 17.9 | 54.4 | -8.7 |
| isolated non-leaf | 59 (43) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 40.3 | 49.8 | -28.1 |
| soft | 78 (42) | A shell 0.7 / pose off (shipped auto) | 29.2 | 49.9 | -19.2 |
| soft | 78 (42) | P0 plane + underside-v1 / pose off (shipped plane) | 36.3 | 59.9 | -22.9 |
| soft | 78 (42) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 46.2 | 55.0 | -40.3 |
| rigid | 59 (22) | A shell 0.7 / pose off (shipped auto) | 31.0 | 141.7 | -6.4 |
| rigid | 59 (22) | P0 plane + underside-v1 / pose off (shipped plane) | 37.7 | 136.3 | -17.4 |
| rigid | 59 (22) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 53.3 | 65.2 | -14.6 |

Median-APE difference first minus second, scene-clustered bootstrap 95 % CI:

| subset | contrast | diff pp [CI] |
|---|---|---|
| all | S vs A | +19.8 [+9.4, +29.7] |
| all | P0 vs A | +6.9 [-1.3, +19.6] |
| all | S vs P0 | +12.9 [-0.9, +24.3] |
| stacked | S vs A | +17.4 [+2.3, +29.8] |
| stacked | P0 vs A | +14.7 [+4.8, +21.1] |
| stacked | S vs P0 | +2.8 [-9.8, +17.7] |
| isolated | S vs A | +24.3 [+10.3, +35.5] |
| isolated | P0 vs A | +0.3 [-11.4, +7.7] |
| isolated | S vs P0 | +24.1 [+15.0, +35.7] |
| isolated non-leaf | S vs A | +23.6 [+9.0, +33.0] |
| isolated non-leaf | P0 vs A | +1.2 [-9.1, +6.9] |
| isolated non-leaf | S vs P0 | +22.4 [+12.2, +31.7] |
| soft | S vs A | +17.0 [+6.3, +29.4] |
| soft | P0 vs A | +7.1 [-2.3, +17.4] |
| soft | S vs P0 | +9.9 [-3.6, +24.9] |
| rigid | S vs A | +22.3 [+6.9, +45.3] |
| rigid | P0 vs A | +6.7 [-9.5, +29.1] |
| rigid | S vs P0 | +15.6 [-7.8, +42.6] |

### v4: shell x pose_correct, plane

| subset | n (scenes) | estimator | median APE | mean APE | median signed |
|---|---|---|---|---|---|
| all | 175 (50) | A shell 0.7 / pose off (shipped auto) | 32.5 | 113.5 | -18.5 |
| all | 175 (50) | B shell 0 / pose off | 32.2 | 114.5 | -17.3 |
| all | 175 (50) | C shell 0.7 / pose on | 30.5 | 109.3 | -15.5 |
| all | 175 (50) | D shell 0 / pose on | 29.9 | 116.2 | -10.3 |
| all | 175 (50) | P0 plane + underside-v1 / pose off (shipped plane) | 40.2 | 135.5 | -14.8 |
| all | 175 (50) | P1 plane + underside-v1 / pose on | 41.2 | 135.2 | -14.6 |
| all | 175 (50) | G1000a pose gate N=1000, shell 0.7 | 30.5 | 109.3 | -15.5 |
| all | 175 (50) | G1000b pose gate N=1000, shell 0 | 29.9 | 116.2 | -10.3 |
| all | 175 (50) | G1000p pose gate N=1000, plane | 41.2 | 135.3 | -14.6 |
| all | 175 (50) | G500a pose gate N=500, shell 0.7 | 30.5 | 109.3 | -15.5 |
| all | 175 (50) | G500b pose gate N=500, shell 0 | 29.9 | 116.2 | -10.3 |
| all | 175 (50) | G500p pose gate N=500, plane | 41.2 | 135.3 | -14.6 |
| stacked | 98 (32) | A shell 0.7 / pose off (shipped auto) | 42.4 | 60.1 | -35.1 |
| stacked | 98 (32) | B shell 0 / pose off | 39.1 | 60.7 | -34.1 |
| stacked | 98 (32) | C shell 0.7 / pose on | 44.8 | 62.5 | -34.7 |
| stacked | 98 (32) | D shell 0 / pose on | 39.2 | 63.0 | -31.4 |
| stacked | 98 (32) | P0 plane + underside-v1 / pose off (shipped plane) | 48.7 | 64.4 | -41.7 |
| stacked | 98 (32) | P1 plane + underside-v1 / pose on | 48.6 | 61.6 | -39.9 |
| stacked | 98 (32) | G1000a pose gate N=1000, shell 0.7 | 44.8 | 62.6 | -34.7 |
| stacked | 98 (32) | G1000b pose gate N=1000, shell 0 | 39.2 | 63.1 | -31.8 |
| stacked | 98 (32) | G1000p pose gate N=1000, plane | 48.6 | 61.6 | -39.9 |
| stacked | 98 (32) | G500a pose gate N=500, shell 0.7 | 44.8 | 62.6 | -34.7 |
| stacked | 98 (32) | G500b pose gate N=500, shell 0 | 39.2 | 63.1 | -31.8 |
| stacked | 98 (32) | G500p pose gate N=500, plane | 48.6 | 61.6 | -39.9 |
| isolated | 77 (47) | A shell 0.7 / pose off (shipped auto) | 20.9 | 181.5 | -3.4 |
| isolated | 77 (47) | B shell 0 / pose off | 18.3 | 182.9 | -2.9 |
| isolated | 77 (47) | C shell 0.7 / pose on | 15.5 | 168.8 | -2.8 |
| isolated | 77 (47) | D shell 0 / pose on | 15.3 | 183.8 | +6.4 |
| isolated | 77 (47) | P0 plane + underside-v1 / pose off (shipped plane) | 19.9 | 226.0 | +3.9 |
| isolated | 77 (47) | P1 plane + underside-v1 / pose on | 20.2 | 229.0 | +8.1 |
| isolated | 77 (47) | G1000a pose gate N=1000, shell 0.7 | 15.5 | 168.9 | -2.8 |
| isolated | 77 (47) | G1000b pose gate N=1000, shell 0 | 15.3 | 183.8 | +6.4 |
| isolated | 77 (47) | G1000p pose gate N=1000, plane | 20.2 | 229.0 | +8.1 |
| isolated | 77 (47) | G500a pose gate N=500, shell 0.7 | 15.5 | 168.9 | -2.8 |
| isolated | 77 (47) | G500b pose gate N=500, shell 0 | 15.3 | 183.8 | +6.4 |
| isolated | 77 (47) | G500p pose gate N=500, plane | 20.2 | 229.0 | +8.1 |
| isolated non-leaf | 67 (42) | A shell 0.7 / pose off (shipped auto) | 14.3 | 28.3 | -7.4 |
| isolated non-leaf | 67 (42) | B shell 0 / pose off | 14.3 | 27.7 | -7.0 |
| isolated non-leaf | 67 (42) | C shell 0.7 / pose on | 13.3 | 24.4 | -4.2 |
| isolated non-leaf | 67 (42) | D shell 0 / pose on | 13.4 | 27.6 | +1.2 |
| isolated non-leaf | 67 (42) | P0 plane + underside-v1 / pose off (shipped plane) | 17.5 | 38.1 | -1.8 |
| isolated non-leaf | 67 (42) | P1 plane + underside-v1 / pose on | 17.4 | 39.0 | -2.6 |
| isolated non-leaf | 67 (42) | G1000a pose gate N=1000, shell 0.7 | 13.3 | 24.4 | -4.2 |
| isolated non-leaf | 67 (42) | G1000b pose gate N=1000, shell 0 | 13.4 | 27.6 | +1.2 |
| isolated non-leaf | 67 (42) | G1000p pose gate N=1000, plane | 17.4 | 39.0 | -2.6 |
| isolated non-leaf | 67 (42) | G500a pose gate N=500, shell 0.7 | 13.3 | 24.4 | -4.2 |
| isolated non-leaf | 67 (42) | G500b pose gate N=500, shell 0 | 13.4 | 27.6 | +1.2 |
| isolated non-leaf | 67 (42) | G500p pose gate N=500, plane | 17.4 | 39.0 | -2.6 |
| soft | 86 (42) | A shell 0.7 / pose off (shipped auto) | 33.3 | 40.9 | -24.3 |
| soft | 86 (42) | B shell 0 / pose off | 33.3 | 41.2 | -24.3 |
| soft | 86 (42) | C shell 0.7 / pose on | 30.3 | 42.4 | -20.1 |
| soft | 86 (42) | D shell 0 / pose on | 28.3 | 42.8 | -15.5 |
| soft | 86 (42) | P0 plane + underside-v1 / pose off (shipped plane) | 46.7 | 57.5 | -34.6 |
| soft | 86 (42) | P1 plane + underside-v1 / pose on | 45.6 | 54.7 | -24.8 |
| soft | 86 (42) | G1000a pose gate N=1000, shell 0.7 | 30.3 | 42.4 | -20.1 |
| soft | 86 (42) | G1000b pose gate N=1000, shell 0 | 28.3 | 42.8 | -15.5 |
| soft | 86 (42) | G1000p pose gate N=1000, plane | 45.6 | 54.7 | -24.8 |
| soft | 86 (42) | G500a pose gate N=500, shell 0.7 | 30.3 | 42.4 | -20.1 |
| soft | 86 (42) | G500b pose gate N=500, shell 0 | 28.3 | 42.8 | -15.5 |
| soft | 86 (42) | G500p pose gate N=500, plane | 45.6 | 54.7 | -24.8 |
| rigid | 89 (32) | A shell 0.7 / pose off (shipped auto) | 32.1 | 183.7 | -16.2 |
| rigid | 89 (32) | B shell 0 / pose off | 29.8 | 185.3 | -13.2 |
| rigid | 89 (32) | C shell 0.7 / pose on | 30.5 | 173.9 | -10.4 |
| rigid | 89 (32) | D shell 0 / pose on | 31.0 | 187.1 | -7.0 |
| rigid | 89 (32) | P0 plane + underside-v1 / pose off (shipped plane) | 29.9 | 210.9 | +0.2 |
| rigid | 89 (32) | P1 plane + underside-v1 / pose on | 37.6 | 213.0 | +4.2 |
| rigid | 89 (32) | G1000a pose gate N=1000, shell 0.7 | 30.5 | 174.0 | -10.4 |
| rigid | 89 (32) | G1000b pose gate N=1000, shell 0 | 31.5 | 187.2 | -7.0 |
| rigid | 89 (32) | G1000p pose gate N=1000, plane | 37.6 | 213.1 | +4.2 |
| rigid | 89 (32) | G500a pose gate N=500, shell 0.7 | 30.5 | 174.0 | -10.4 |
| rigid | 89 (32) | G500b pose gate N=500, shell 0 | 31.5 | 187.2 | -7.0 |
| rigid | 89 (32) | G500p pose gate N=500, plane | 37.6 | 213.1 | +4.2 |

Median-APE difference first minus second, scene-clustered bootstrap 95 % CI:

| subset | contrast | diff pp [CI] |
|---|---|---|
| all | B vs A | -0.3 [-4.5, +0.0] |
| all | C vs A | -2.0 [-8.2, +2.8] |
| all | D vs A | -2.5 [-9.0, +3.1] |
| all | D vs C | -0.5 [-3.8, +4.3] |
| all | P0 vs A | +7.7 [+0.8, +13.5] |
| all | P1 vs P0 | +1.0 [-5.8, +7.9] |
| all | G1000a vs A | -2.0 [-8.2, +2.9] |
| all | G1000a vs C | +0.0 [+0.0, +0.9] |
| all | G1000b vs B | -2.2 [-6.2, +3.9] |
| all | G1000b vs D | +0.0 [+0.0, +0.8] |
| all | G1000p vs P0 | +1.0 [-5.8, +7.9] |
| all | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| all | G500a vs A | -2.0 [-8.2, +2.9] |
| all | G500a vs C | +0.0 [+0.0, +0.9] |
| all | G500b vs B | -2.2 [-6.2, +3.9] |
| all | G500b vs D | +0.0 [+0.0, +0.8] |
| all | G500p vs P0 | +1.0 [-5.8, +7.9] |
| all | G500p vs P1 | +0.0 [+0.0, +0.0] |
| stacked | B vs A | -3.3 [-6.0, +0.0] |
| stacked | C vs A | +2.4 [-4.7, +8.2] |
| stacked | D vs A | -3.2 [-8.5, +4.2] |
| stacked | D vs C | -5.6 [-8.6, -0.2] |
| stacked | P0 vs A | +6.2 [-0.8, +13.2] |
| stacked | P1 vs P0 | -0.1 [-5.2, +6.8] |
| stacked | G1000a vs A | +2.4 [-4.7, +8.2] |
| stacked | G1000a vs C | +0.0 [+0.0, +0.0] |
| stacked | G1000b vs B | +0.1 [-7.1, +6.2] |
| stacked | G1000b vs D | +0.0 [+0.0, +0.4] |
| stacked | G1000p vs P0 | -0.1 [-5.2, +6.8] |
| stacked | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| stacked | G500a vs A | +2.4 [-4.7, +8.2] |
| stacked | G500a vs C | +0.0 [+0.0, +0.0] |
| stacked | G500b vs B | +0.1 [-7.1, +6.2] |
| stacked | G500b vs D | +0.0 [+0.0, +0.4] |
| stacked | G500p vs P0 | -0.1 [-5.2, +6.8] |
| stacked | G500p vs P1 | +0.0 [+0.0, +0.0] |
| isolated | B vs A | -2.6 [-5.9, +0.0] |
| isolated | C vs A | -5.4 [-10.7, +2.0] |
| isolated | D vs A | -5.6 [-11.1, +2.7] |
| isolated | D vs C | -0.2 [-4.6, +5.4] |
| isolated | P0 vs A | -1.0 [-6.6, +10.0] |
| isolated | P1 vs P0 | +0.4 [-7.0, +5.6] |
| isolated | G1000a vs A | -5.4 [-10.7, +2.0] |
| isolated | G1000a vs C | +0.0 [+0.0, +0.0] |
| isolated | G1000b vs B | -3.0 [-9.4, +3.4] |
| isolated | G1000b vs D | +0.0 [+0.0, +0.0] |
| isolated | G1000p vs P0 | +0.4 [-7.0, +5.6] |
| isolated | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| isolated | G500a vs A | -5.4 [-10.7, +2.0] |
| isolated | G500a vs C | +0.0 [+0.0, +0.0] |
| isolated | G500b vs B | -3.0 [-9.4, +3.4] |
| isolated | G500b vs D | +0.0 [+0.0, +0.0] |
| isolated | G500p vs P0 | +0.4 [-7.0, +5.6] |
| isolated | G500p vs P1 | +0.0 [+0.0, +0.0] |
| isolated non-leaf | B vs A | +0.0 [-5.0, +0.1] |
| isolated non-leaf | C vs A | -1.0 [-9.3, +2.1] |
| isolated non-leaf | D vs A | -0.9 [-9.8, +2.4] |
| isolated non-leaf | D vs C | +0.1 [-3.3, +2.8] |
| isolated non-leaf | P0 vs A | +3.2 [-6.0, +7.5] |
| isolated non-leaf | P1 vs P0 | -0.1 [-4.7, +4.6] |
| isolated non-leaf | G1000a vs A | -1.0 [-9.3, +2.1] |
| isolated non-leaf | G1000a vs C | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G1000b vs B | -0.9 [-7.6, +2.5] |
| isolated non-leaf | G1000b vs D | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G1000p vs P0 | -0.1 [-4.7, +4.6] |
| isolated non-leaf | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500a vs A | -1.0 [-9.3, +2.1] |
| isolated non-leaf | G500a vs C | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500b vs B | -0.9 [-7.6, +2.5] |
| isolated non-leaf | G500b vs D | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500p vs P0 | -0.1 [-4.7, +4.6] |
| isolated non-leaf | G500p vs P1 | +0.0 [+0.0, +0.0] |
| soft | B vs A | -0.0 [-3.9, +0.0] |
| soft | C vs A | -2.9 [-11.4, +4.0] |
| soft | D vs A | -5.0 [-14.3, +5.4] |
| soft | D vs C | -2.1 [-6.7, +6.2] |
| soft | P0 vs A | +13.4 [+5.9, +20.5] |
| soft | P1 vs P0 | -1.2 [-10.8, +6.1] |
| soft | G1000a vs A | -2.9 [-11.4, +4.0] |
| soft | G1000a vs C | +0.0 [+0.0, +0.0] |
| soft | G1000b vs B | -5.0 [-13.7, +7.0] |
| soft | G1000b vs D | +0.0 [+0.0, +0.0] |
| soft | G1000p vs P0 | -1.2 [-10.8, +6.1] |
| soft | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| soft | G500a vs A | -2.9 [-11.4, +4.0] |
| soft | G500a vs C | +0.0 [+0.0, +0.0] |
| soft | G500b vs B | -5.0 [-13.7, +7.0] |
| soft | G500b vs D | +0.0 [+0.0, +0.0] |
| soft | G500p vs P0 | -1.2 [-10.8, +6.1] |
| soft | G500p vs P1 | +0.0 [+0.0, +0.0] |
| rigid | B vs A | -2.3 [-7.0, +0.0] |
| rigid | C vs A | -1.6 [-9.8, +5.2] |
| rigid | D vs A | -1.1 [-9.8, +6.4] |
| rigid | D vs C | +0.5 [-4.6, +7.1] |
| rigid | P0 vs A | -2.2 [-14.8, +10.6] |
| rigid | P1 vs P0 | +7.7 [-1.4, +15.3] |
| rigid | G1000a vs A | -1.6 [-9.8, +5.4] |
| rigid | G1000a vs C | +0.0 [+0.0, +1.2] |
| rigid | G1000b vs B | +1.7 [-6.3, +7.0] |
| rigid | G1000b vs D | +0.5 [+0.0, +1.1] |
| rigid | G1000p vs P0 | +7.7 [-0.9, +15.3] |
| rigid | G1000p vs P1 | +0.0 [+0.0, +1.4] |
| rigid | G500a vs A | -1.6 [-9.8, +5.4] |
| rigid | G500a vs C | +0.0 [+0.0, +1.2] |
| rigid | G500b vs B | +1.7 [-6.3, +7.0] |
| rigid | G500b vs D | +0.5 [+0.0, +1.1] |
| rigid | G500p vs P0 | +7.7 [-0.9, +15.3] |
| rigid | G500p vs P1 | +0.0 [+0.0, +1.4] |

### pooled v3+v4: shell x pose_correct, plane

| subset | n (scenes) | estimator | median APE | mean APE | median signed |
|---|---|---|---|---|---|
| all | 317 (100) | A shell 0.7 / pose off (shipped auto) | 32.1 | 106.8 | -17.2 |
| all | 317 (100) | B shell 0 / pose off | 30.7 | 107.8 | -15.9 |
| all | 317 (100) | C shell 0.7 / pose on | 29.2 | 102.4 | -14.0 |
| all | 317 (100) | D shell 0 / pose on | 27.1 | 107.7 | -9.2 |
| all | 317 (100) | P0 plane + underside-v1 / pose off (shipped plane) | 40.2 | 120.3 | -17.5 |
| all | 317 (100) | P1 plane + underside-v1 / pose on | 37.6 | 121.6 | -14.8 |
| all | 317 (100) | G1000a pose gate N=1000, shell 0.7 | 29.2 | 103.2 | -14.0 |
| all | 317 (100) | G1000b pose gate N=1000, shell 0 | 27.4 | 108.6 | -9.2 |
| all | 317 (100) | G1000p pose gate N=1000, plane | 37.6 | 121.5 | -14.8 |
| all | 317 (100) | G500a pose gate N=500, shell 0.7 | 29.2 | 102.4 | -14.0 |
| all | 317 (100) | G500b pose gate N=500, shell 0 | 27.4 | 107.7 | -9.2 |
| all | 317 (100) | G500p pose gate N=500, plane | 37.6 | 121.6 | -14.8 |
| stacked | 172 (66) | A shell 0.7 / pose off (shipped auto) | 39.5 | 61.9 | -35.2 |
| stacked | 172 (66) | B shell 0 / pose off | 38.5 | 62.6 | -33.1 |
| stacked | 172 (66) | C shell 0.7 / pose on | 40.0 | 60.1 | -33.2 |
| stacked | 172 (66) | D shell 0 / pose on | 36.3 | 60.5 | -28.1 |
| stacked | 172 (66) | P0 plane + underside-v1 / pose off (shipped plane) | 49.7 | 67.9 | -43.5 |
| stacked | 172 (66) | P1 plane + underside-v1 / pose on | 47.0 | 64.4 | -37.0 |
| stacked | 172 (66) | G1000a pose gate N=1000, shell 0.7 | 40.0 | 61.6 | -33.2 |
| stacked | 172 (66) | G1000b pose gate N=1000, shell 0 | 36.3 | 62.0 | -28.1 |
| stacked | 172 (66) | G1000p pose gate N=1000, plane | 47.0 | 64.2 | -37.0 |
| stacked | 172 (66) | G500a pose gate N=500, shell 0.7 | 40.0 | 60.1 | -33.2 |
| stacked | 172 (66) | G500b pose gate N=500, shell 0 | 36.3 | 60.5 | -28.1 |
| stacked | 172 (66) | G500p pose gate N=500, plane | 47.0 | 64.4 | -37.0 |
| isolated | 145 (93) | A shell 0.7 / pose off (shipped auto) | 22.0 | 160.0 | -4.7 |
| isolated | 145 (93) | B shell 0 / pose off | 20.9 | 161.4 | -2.9 |
| isolated | 145 (93) | C shell 0.7 / pose on | 16.5 | 152.5 | -2.8 |
| isolated | 145 (93) | D shell 0 / pose on | 15.8 | 163.7 | +2.2 |
| isolated | 145 (93) | P0 plane + underside-v1 / pose off (shipped plane) | 19.6 | 182.5 | -1.7 |
| isolated | 145 (93) | P1 plane + underside-v1 / pose on | 20.2 | 189.4 | +3.3 |
| isolated | 145 (93) | G1000a pose gate N=1000, shell 0.7 | 16.5 | 152.5 | -2.8 |
| isolated | 145 (93) | G1000b pose gate N=1000, shell 0 | 15.8 | 163.7 | +2.2 |
| isolated | 145 (93) | G1000p pose gate N=1000, plane | 20.2 | 189.4 | +3.3 |
| isolated | 145 (93) | G500a pose gate N=500, shell 0.7 | 16.5 | 152.5 | -2.8 |
| isolated | 145 (93) | G500b pose gate N=500, shell 0 | 15.8 | 163.7 | +2.2 |
| isolated | 145 (93) | G500p pose gate N=500, plane | 20.2 | 189.4 | +3.3 |
| isolated non-leaf | 127 (85) | A shell 0.7 / pose off (shipped auto) | 16.2 | 36.4 | -7.4 |
| isolated non-leaf | 127 (85) | B shell 0 / pose off | 15.1 | 36.7 | -6.4 |
| isolated non-leaf | 127 (85) | C shell 0.7 / pose on | 14.7 | 32.1 | -4.1 |
| isolated non-leaf | 127 (85) | D shell 0 / pose on | 13.6 | 35.2 | +1.1 |
| isolated non-leaf | 127 (85) | P0 plane + underside-v1 / pose off (shipped plane) | 17.9 | 46.2 | -5.7 |
| isolated non-leaf | 127 (85) | P1 plane + underside-v1 / pose on | 17.1 | 45.4 | -4.1 |
| isolated non-leaf | 127 (85) | G1000a pose gate N=1000, shell 0.7 | 14.7 | 32.1 | -4.1 |
| isolated non-leaf | 127 (85) | G1000b pose gate N=1000, shell 0 | 13.6 | 35.2 | +1.1 |
| isolated non-leaf | 127 (85) | G1000p pose gate N=1000, plane | 17.1 | 45.4 | -4.1 |
| isolated non-leaf | 127 (85) | G500a pose gate N=500, shell 0.7 | 14.7 | 32.1 | -4.1 |
| isolated non-leaf | 127 (85) | G500b pose gate N=500, shell 0 | 13.6 | 35.2 | +1.1 |
| isolated non-leaf | 127 (85) | G500p pose gate N=500, plane | 17.1 | 45.4 | -4.1 |
| soft | 166 (85) | A shell 0.7 / pose off (shipped auto) | 30.7 | 45.6 | -23.2 |
| soft | 166 (85) | B shell 0 / pose off | 30.4 | 46.1 | -23.2 |
| soft | 166 (85) | C shell 0.7 / pose on | 27.1 | 44.2 | -15.6 |
| soft | 166 (85) | D shell 0 / pose on | 24.3 | 45.5 | -11.6 |
| soft | 166 (85) | P0 plane + underside-v1 / pose off (shipped plane) | 43.5 | 59.0 | -29.0 |
| soft | 166 (85) | P1 plane + underside-v1 / pose on | 39.5 | 55.1 | -21.9 |
| soft | 166 (85) | G1000a pose gate N=1000, shell 0.7 | 27.1 | 44.2 | -15.6 |
| soft | 166 (85) | G1000b pose gate N=1000, shell 0 | 24.3 | 45.5 | -11.6 |
| soft | 166 (85) | G1000p pose gate N=1000, plane | 39.5 | 55.1 | -21.9 |
| soft | 166 (85) | G500a pose gate N=500, shell 0.7 | 27.1 | 44.2 | -15.6 |
| soft | 166 (85) | G500b pose gate N=500, shell 0 | 24.3 | 45.5 | -11.6 |
| soft | 166 (85) | G500p pose gate N=500, plane | 39.5 | 55.1 | -21.9 |
| rigid | 151 (56) | A shell 0.7 / pose off (shipped auto) | 32.5 | 174.1 | -12.7 |
| rigid | 151 (56) | B shell 0 / pose off | 32.1 | 175.5 | -10.2 |
| rigid | 151 (56) | C shell 0.7 / pose on | 30.5 | 166.2 | -11.3 |
| rigid | 151 (56) | D shell 0 / pose on | 29.0 | 176.1 | -6.6 |
| rigid | 151 (56) | P0 plane + underside-v1 / pose off (shipped plane) | 35.3 | 187.8 | -5.7 |
| rigid | 151 (56) | P1 plane + underside-v1 / pose on | 36.4 | 194.7 | -2.4 |
| rigid | 151 (56) | G1000a pose gate N=1000, shell 0.7 | 30.5 | 168.0 | -11.3 |
| rigid | 151 (56) | G1000b pose gate N=1000, shell 0 | 29.0 | 177.9 | -6.6 |
| rigid | 151 (56) | G1000p pose gate N=1000, plane | 36.4 | 194.5 | -2.4 |
| rigid | 151 (56) | G500a pose gate N=500, shell 0.7 | 30.5 | 166.3 | -11.3 |
| rigid | 151 (56) | G500b pose gate N=500, shell 0 | 29.0 | 176.2 | -6.6 |
| rigid | 151 (56) | G500p pose gate N=500, plane | 36.4 | 194.7 | -2.4 |

Median-APE difference first minus second, scene-clustered bootstrap 95 % CI:

| subset | contrast | diff pp [CI] |
|---|---|---|
| all | B vs A | -1.4 [-3.5, +0.0] |
| all | C vs A | -2.9 [-7.5, +1.1] |
| all | D vs A | -5.0 [-9.6, -1.0] |
| all | D vs C | -2.1 [-5.1, +0.9] |
| all | P0 vs A | +8.1 [+2.1, +13.4] |
| all | P1 vs P0 | -2.6 [-7.7, +3.5] |
| all | G1000a vs A | -2.9 [-7.5, +1.1] |
| all | G1000a vs C | +0.0 [+0.0, +0.8] |
| all | G1000b vs B | -3.2 [-8.0, +0.0] |
| all | G1000b vs D | +0.3 [+0.0, +0.6] |
| all | G1000p vs P0 | -2.6 [-7.7, +3.5] |
| all | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| all | G500a vs A | -2.9 [-7.5, +1.1] |
| all | G500a vs C | +0.0 [+0.0, +0.8] |
| all | G500b vs B | -3.2 [-8.0, +0.0] |
| all | G500b vs D | +0.3 [+0.0, +0.6] |
| all | G500p vs P0 | -2.6 [-7.7, +3.5] |
| all | G500p vs P1 | +0.0 [+0.0, +0.0] |
| stacked | B vs A | -1.0 [-4.0, +0.0] |
| stacked | C vs A | +0.5 [-6.6, +6.1] |
| stacked | D vs A | -3.2 [-9.4, +2.9] |
| stacked | D vs C | -3.7 [-6.9, +0.0] |
| stacked | P0 vs A | +10.2 [+4.0, +14.0] |
| stacked | P1 vs P0 | -2.7 [-8.7, +3.1] |
| stacked | G1000a vs A | +0.5 [-6.6, +6.1] |
| stacked | G1000a vs C | +0.0 [+0.0, +0.0] |
| stacked | G1000b vs B | -2.1 [-8.1, +4.6] |
| stacked | G1000b vs D | +0.0 [+0.0, +0.4] |
| stacked | G1000p vs P0 | -2.7 [-8.7, +3.1] |
| stacked | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| stacked | G500a vs A | +0.5 [-6.6, +6.1] |
| stacked | G500a vs C | +0.0 [+0.0, +0.0] |
| stacked | G500b vs B | -2.1 [-8.1, +4.6] |
| stacked | G500b vs D | +0.0 [+0.0, +0.4] |
| stacked | G500p vs P0 | -2.7 [-8.7, +3.1] |
| stacked | G500p vs P1 | +0.0 [+0.0, +0.0] |
| isolated | B vs A | -1.1 [-3.9, +1.3] |
| isolated | C vs A | -5.5 [-9.0, +0.7] |
| isolated | D vs A | -6.1 [-11.0, +0.7] |
| isolated | D vs C | -0.6 [-4.3, +2.4] |
| isolated | P0 vs A | -2.3 [-6.9, +5.5] |
| isolated | P1 vs P0 | +0.6 [-3.7, +3.6] |
| isolated | G1000a vs A | -5.5 [-9.0, +0.7] |
| isolated | G1000a vs C | +0.0 [+0.0, +0.0] |
| isolated | G1000b vs B | -5.0 [-9.5, +1.2] |
| isolated | G1000b vs D | +0.0 [+0.0, +0.0] |
| isolated | G1000p vs P0 | +0.6 [-3.7, +3.6] |
| isolated | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| isolated | G500a vs A | -5.5 [-9.0, +0.7] |
| isolated | G500a vs C | +0.0 [+0.0, +0.0] |
| isolated | G500b vs B | -5.0 [-9.5, +1.2] |
| isolated | G500b vs D | +0.0 [+0.0, +0.0] |
| isolated | G500p vs P0 | +0.6 [-3.7, +3.6] |
| isolated | G500p vs P1 | +0.0 [+0.0, +0.0] |
| isolated non-leaf | B vs A | -1.1 [-3.1, +0.6] |
| isolated non-leaf | C vs A | -1.5 [-7.6, +1.1] |
| isolated non-leaf | D vs A | -2.6 [-9.6, +0.7] |
| isolated non-leaf | D vs C | -1.1 [-3.4, +2.0] |
| isolated non-leaf | P0 vs A | +1.7 [-5.2, +5.3] |
| isolated non-leaf | P1 vs P0 | -0.8 [-3.9, +2.7] |
| isolated non-leaf | G1000a vs A | -1.5 [-7.6, +1.1] |
| isolated non-leaf | G1000a vs C | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G1000b vs B | -1.5 [-8.1, +1.0] |
| isolated non-leaf | G1000b vs D | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G1000p vs P0 | -0.8 [-3.9, +2.7] |
| isolated non-leaf | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500a vs A | -1.5 [-7.6, +1.1] |
| isolated non-leaf | G500a vs C | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500b vs B | -1.5 [-8.1, +1.0] |
| isolated non-leaf | G500b vs D | +0.0 [+0.0, +0.0] |
| isolated non-leaf | G500p vs P0 | -0.8 [-3.9, +2.7] |
| isolated non-leaf | G500p vs P1 | +0.0 [+0.0, +0.0] |
| soft | B vs A | -0.3 [-3.5, +0.0] |
| soft | C vs A | -3.5 [-10.2, +1.0] |
| soft | D vs A | -6.4 [-12.7, +0.2] |
| soft | D vs C | -2.8 [-5.9, +1.6] |
| soft | P0 vs A | +12.8 [+6.2, +17.8] |
| soft | P1 vs P0 | -4.0 [-11.4, +1.5] |
| soft | G1000a vs A | -3.5 [-10.2, +1.0] |
| soft | G1000a vs C | +0.0 [+0.0, +0.0] |
| soft | G1000b vs B | -6.1 [-11.4, +1.1] |
| soft | G1000b vs D | +0.0 [+0.0, +0.0] |
| soft | G1000p vs P0 | -4.0 [-11.4, +1.5] |
| soft | G1000p vs P1 | +0.0 [+0.0, +0.0] |
| soft | G500a vs A | -3.5 [-10.2, +1.0] |
| soft | G500a vs C | +0.0 [+0.0, +0.0] |
| soft | G500b vs B | -6.1 [-11.4, +1.1] |
| soft | G500b vs D | +0.0 [+0.0, +0.0] |
| soft | G500p vs P0 | -4.0 [-11.4, +1.5] |
| soft | G500p vs P1 | +0.0 [+0.0, +0.0] |
| rigid | B vs A | -0.4 [-4.5, +0.0] |
| rigid | C vs A | -2.0 [-8.2, +3.9] |
| rigid | D vs A | -3.4 [-9.8, +2.3] |
| rigid | D vs C | -1.4 [-5.5, +3.0] |
| rigid | P0 vs A | +2.8 [-8.8, +13.4] |
| rigid | P1 vs P0 | +1.1 [-5.9, +9.9] |
| rigid | G1000a vs A | -2.0 [-8.1, +3.9] |
| rigid | G1000a vs C | +0.0 [+0.0, +0.8] |
| rigid | G1000b vs B | -3.1 [-7.8, +3.0] |
| rigid | G1000b vs D | +0.0 [+0.0, +0.8] |
| rigid | G1000p vs P0 | +1.1 [-5.9, +9.9] |
| rigid | G1000p vs P1 | +0.0 [+0.0, +0.9] |
| rigid | G500a vs A | -2.0 [-8.1, +3.9] |
| rigid | G500a vs C | +0.0 [+0.0, +0.8] |
| rigid | G500b vs B | -3.1 [-7.8, +3.0] |
| rigid | G500b vs D | +0.0 [+0.0, +0.8] |
| rigid | G500p vs P0 | +1.1 [-5.9, +9.9] |
| rigid | G500p vs P1 | +0.0 [+0.0, +0.9] |

### pooled v3+v4: SAM 3D ext vs shipped auto / plane, only the 137 items with SAM 3D output

| subset | n (scenes) | estimator | median APE | mean APE | median signed |
|---|---|---|---|---|---|
| all | 137 (49) | A shell 0.7 / pose off (shipped auto) | 29.7 | 89.4 | -14.1 |
| all | 137 (49) | P0 plane + underside-v1 / pose off (shipped plane) | 36.6 | 92.8 | -20.6 |
| all | 137 (49) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 49.5 | 59.4 | -37.1 |
| stacked | 72 (33) | A shell 0.7 / pose off (shipped auto) | 36.6 | 63.9 | -33.8 |
| stacked | 72 (33) | P0 plane + underside-v1 / pose off (shipped plane) | 51.2 | 72.3 | -44.1 |
| stacked | 72 (33) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 54.0 | 55.3 | -42.9 |
| isolated | 65 (44) | A shell 0.7 / pose off (shipped auto) | 19.0 | 117.6 | -4.7 |
| isolated | 65 (44) | P0 plane + underside-v1 / pose off (shipped plane) | 19.2 | 115.6 | -6.4 |
| isolated | 65 (44) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 43.3 | 64.0 | -17.0 |
| isolated non-leaf | 59 (43) | A shell 0.7 / pose off (shipped auto) | 16.7 | 44.7 | -6.4 |
| isolated non-leaf | 59 (43) | P0 plane + underside-v1 / pose off (shipped plane) | 17.9 | 54.4 | -8.7 |
| isolated non-leaf | 59 (43) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 40.3 | 49.8 | -28.1 |
| soft | 78 (42) | A shell 0.7 / pose off (shipped auto) | 29.2 | 49.9 | -19.2 |
| soft | 78 (42) | P0 plane + underside-v1 / pose off (shipped plane) | 36.3 | 59.9 | -22.9 |
| soft | 78 (42) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 46.2 | 55.0 | -40.3 |
| rigid | 59 (22) | A shell 0.7 / pose off (shipped auto) | 31.0 | 141.7 | -6.4 |
| rigid | 59 (22) | P0 plane + underside-v1 / pose off (shipped plane) | 37.7 | 136.3 | -17.4 |
| rigid | 59 (22) | S SAM 3D ext (pm mesh, ICP, extent-matched, plane-clipped, voxel-filled, median over views) | 53.3 | 65.2 | -14.6 |

Median-APE difference first minus second, scene-clustered bootstrap 95 % CI:

| subset | contrast | diff pp [CI] |
|---|---|---|
| all | S vs A | +19.8 [+10.0, +29.7] |
| all | P0 vs A | +6.9 [-1.0, +19.0] |
| all | S vs P0 | +12.9 [-0.9, +23.8] |
| stacked | S vs A | +17.4 [+2.2, +29.3] |
| stacked | P0 vs A | +14.7 [+4.3, +21.1] |
| stacked | S vs P0 | +2.8 [-10.4, +17.7] |
| isolated | S vs A | +24.3 [+9.7, +35.3] |
| isolated | P0 vs A | +0.3 [-11.5, +7.3] |
| isolated | S vs P0 | +24.1 [+14.0, +35.7] |
| isolated non-leaf | S vs A | +23.6 [+9.3, +32.9] |
| isolated non-leaf | P0 vs A | +1.2 [-9.6, +6.7] |
| isolated non-leaf | S vs P0 | +22.4 [+13.0, +31.7] |
| soft | S vs A | +17.0 [+6.3, +29.3] |
| soft | P0 vs A | +7.1 [-2.2, +17.4] |
| soft | S vs P0 | +9.9 [-4.0, +25.0] |
| rigid | S vs A | +22.3 [+6.7, +44.7] |
| rigid | P0 vs A | +6.7 [-9.6, +29.9] |
| rigid | S vs P0 | +15.6 [-8.2, +43.1] |

