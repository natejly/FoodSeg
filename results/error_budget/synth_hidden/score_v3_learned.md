# Hidden-volume scoring, synth v3 (n matched = 142, scenes = 50)

Median APE % / median signed % / within 5 %. Delta = median APE(candidate) - median APE(shipped default), pp, paired scene-cluster bootstrap 95 % CI (10000). better/worse = items whose APE is lower/higher than the shipped default's (|diff| > 0.5 pp).

| subset | n | candidate | med APE | med signed | within 5 % | delta vs default [95 % CI] | better / worse |
|---|---|---|---|---|---|---|---|
| all | 142 | default | 30.7 | -14.6 | 8 % | | |
| all | 142 | default+added | 21.7 | -5.8 | 10 % | -9.0 [-14.7, -1.8] | 77 / 46 |
| all | 142 | default+added (class gate) | 21.0 | -5.8 | 11 % | -9.7 [-14.7, -2.9] | 75 / 28 |
| all | 142 | Don_sh0 (pose-correct, shell 0) | 22.8 | -7.4 | 13 % | -7.9 [-14.2, -2.1] | 78 / 58 |
| all | 142 | Don_sh0 + added (class gate) | 20.4 | +1.4 | 16 % | -10.3 [-19.1, -1.7] | 86 / 52 |
| all | 142 | B2 auto | 28.1 | -13.3 | 9 % | -2.6 [-5.2, +0.7] | 44 / 24 |
| all | 142 | hybrid (B2 auto + added) | 21.8 | -5.2 | 12 % | -8.9 [-14.9, -2.0] | 81 / 50 |
| all | 142 | GT poses+clean depth (GN) | 16.7 | +1.4 | 20 % | -14.0 [-23.0, -6.7] | 95 / 40 |
| all | 142 | GN + added | 19.8 | +10.2 | 17 % | -10.9 [-18.0, -3.9] | 81 / 59 |
| all | 142 | GN + added (class gate) | 19.3 | +9.5 | 18 % | -11.4 [-18.8, -4.5] | 85 / 55 |
| all | 142 | ALL oracles (GN + GT hidden) | 15.1 | +12.0 | 15 % | -15.6 [-23.0, -5.7] | 87 / 52 |
| all, leafy excluded | 129 | default | 27.3 | -19.1 | 9 % | | |
| all, leafy excluded | 129 | default+added | 19.3 | -8.2 | 11 % | -8.0 [-13.9, -1.8] | 76 / 34 |
| all, leafy excluded | 129 | default+added (class gate) | 19.1 | -8.2 | 12 % | -8.2 [-13.9, -2.8] | 75 / 28 |
| all, leafy excluded | 129 | Don_sh0 (pose-correct, shell 0) | 21.2 | -12.3 | 15 % | -6.1 [-13.6, -0.8] | 72 / 51 |
| all, leafy excluded | 129 | Don_sh0 + added (class gate) | 16.9 | -1.5 | 18 % | -10.4 [-18.3, -1.3] | 80 / 45 |
| all, leafy excluded | 129 | B2 auto | 25.7 | -17.4 | 10 % | -1.6 [-5.0, +1.5] | 39 / 16 |
| all, leafy excluded | 129 | hybrid (B2 auto + added) | 19.6 | -6.6 | 13 % | -7.7 [-14.3, -1.3] | 79 / 39 |
| all, leafy excluded | 129 | GT poses+clean depth (GN) | 13.2 | -0.2 | 22 % | -14.1 [-21.2, -5.6] | 90 / 32 |
| all, leafy excluded | 129 | GN + added | 17.9 | +8.4 | 19 % | -9.4 [-17.4, -2.9] | 78 / 49 |
| all, leafy excluded | 129 | GN + added (class gate) | 17.0 | +7.3 | 19 % | -10.3 [-18.2, -3.4] | 80 / 47 |
| all, leafy excluded | 129 | ALL oracles (GN + GT hidden) | 14.1 | +10.7 | 16 % | -13.2 [-21.5, -5.3] | 84 / 42 |
| stacked | 74 | default | 37.2 | -35.3 | 8 % | | |
| stacked | 74 | default+added | 32.8 | -11.2 | 7 % | -4.4 [-20.7, +0.3] | 56 / 18 |
| stacked | 74 | default+added (class gate) | 27.9 | -11.3 | 8 % | -9.4 [-21.4, -2.8] | 55 / 10 |
| stacked | 74 | Don_sh0 (pose-correct, shell 0) | 31.7 | -22.7 | 4 % | -5.6 [-18.3, +4.8] | 41 / 30 |
| stacked | 74 | Don_sh0 + added (class gate) | 26.7 | -6.9 | 12 % | -10.5 [-29.7, -3.6] | 52 / 21 |
| stacked | 74 | B2 auto | 36.2 | -30.7 | 7 % | -1.1 [-6.2, +1.7] | 23 / 9 |
| stacked | 74 | hybrid (B2 auto + added) | 32.1 | -10.2 | 9 % | -5.2 [-21.3, +0.1] | 56 / 18 |
| stacked | 74 | GT poses+clean depth (GN) | 19.4 | -8.9 | 18 % | -17.9 [-31.7, -6.7] | 54 / 17 |
| stacked | 74 | GN + added | 23.0 | +6.9 | 12 % | -14.2 [-29.3, -3.2] | 48 / 25 |
| stacked | 74 | GN + added (class gate) | 21.7 | +5.9 | 14 % | -15.5 [-29.7, -5.6] | 50 / 23 |
| stacked | 74 | ALL oracles (GN + GT hidden) | 21.2 | +14.5 | 8 % | -16.0 [-32.8, -6.3] | 49 / 25 |
| isolated | 68 | default | 23.0 | -5.2 | 9 % | | |
| isolated | 68 | default+added | 20.2 | +1.2 | 13 % | -2.8 [-8.8, +3.6] | 21 / 28 |
| isolated | 68 | default+added (class gate) | 20.2 | +1.2 | 13 % | -2.8 [-8.8, +3.6] | 20 / 18 |
| isolated | 68 | Don_sh0 (pose-correct, shell 0) | 16.4 | +2.0 | 24 % | -6.6 [-14.5, +3.2] | 37 / 28 |
| isolated | 68 | Don_sh0 + added (class gate) | 19.4 | +8.9 | 21 % | -3.6 [-16.7, +6.1] | 34 / 31 |
| isolated | 68 | B2 auto | 23.1 | -1.5 | 12 % | +0.2 [-4.8, +4.0] | 21 / 15 |
| isolated | 68 | hybrid (B2 auto + added) | 20.3 | +1.1 | 15 % | -2.6 [-9.6, +4.1] | 25 / 32 |
| isolated | 68 | GT poses+clean depth (GN) | 12.3 | +8.1 | 24 % | -10.7 [-19.0, -0.5] | 41 / 23 |
| isolated | 68 | GN + added | 16.0 | +14.1 | 22 % | -6.9 [-16.3, +3.8] | 33 / 34 |
| isolated | 68 | GN + added (class gate) | 16.0 | +14.1 | 22 % | -6.9 [-16.3, +3.8] | 35 / 32 |
| isolated | 68 | ALL oracles (GN + GT hidden) | 12.4 | +10.0 | 22 % | -10.6 [-18.7, -0.8] | 38 / 27 |
| soft | 80 | default | 30.1 | -20.6 | 6 % | | |
| soft | 80 | default+added | 19.6 | -7.5 | 14 % | -10.5 [-17.8, +0.0] | 50 / 18 |
| soft | 80 | default+added (class gate) | 19.2 | -7.5 | 15 % | -10.9 [-18.7, -4.1] | 49 / 12 |
| soft | 80 | Don_sh0 (pose-correct, shell 0) | 21.3 | -7.8 | 15 % | -8.8 [-16.6, +0.8] | 45 / 31 |
| soft | 80 | Don_sh0 + added (class gate) | 18.5 | +1.1 | 16 % | -11.6 [-22.7, -1.7] | 51 / 26 |
| soft | 80 | B2 auto | 27.3 | -19.1 | 9 % | -2.8 [-6.3, +1.2] | 28 / 13 |
| soft | 80 | hybrid (B2 auto + added) | 19.3 | -6.0 | 16 % | -10.8 [-18.8, -1.2] | 52 / 22 |
| soft | 80 | GT poses+clean depth (GN) | 12.7 | +3.6 | 25 % | -17.4 [-27.6, -6.8] | 61 / 16 |
| soft | 80 | GN + added | 20.5 | +12.5 | 12 % | -9.6 [-22.1, +0.4] | 46 / 32 |
| soft | 80 | GN + added (class gate) | 20.3 | +12.1 | 14 % | -9.8 [-23.6, -0.2] | 48 / 30 |
| soft | 80 | ALL oracles (GN + GT hidden) | 14.7 | +12.1 | 10 % | -15.4 [-25.2, -2.4] | 52 / 27 |
| rigid (nv3d) | 49 | default | 21.9 | -17.7 | 14 % | | |
| rigid (nv3d) | 49 | default+added | 19.1 | -8.4 | 6 % | -2.9 [-11.8, +4.8] | 26 / 16 |
| rigid (nv3d) | 49 | default+added (class gate) | 19.1 | -8.4 | 6 % | -2.9 [-11.8, +4.8] | 26 / 16 |
| rigid (nv3d) | 49 | Don_sh0 (pose-correct, shell 0) | 21.1 | -13.7 | 14 % | -0.8 [-12.6, +6.9] | 27 / 20 |
| rigid (nv3d) | 49 | Don_sh0 + added (class gate) | 16.7 | -5.3 | 20 % | -5.3 [-19.3, +10.1] | 29 / 19 |
| rigid (nv3d) | 49 | B2 auto | 22.4 | -13.9 | 12 % | +0.4 [-3.8, +6.3] | 11 / 3 |
| rigid (nv3d) | 49 | hybrid (B2 auto + added) | 19.7 | -6.7 | 8 % | -2.3 [-12.1, +5.9] | 27 / 17 |
| rigid (nv3d) | 49 | GT poses+clean depth (GN) | 14.3 | -12.1 | 18 % | -7.7 [-18.0, +2.9] | 29 / 16 |
| rigid (nv3d) | 49 | GN + added | 13.8 | -2.8 | 29 % | -8.2 [-21.7, +2.1] | 32 / 17 |
| rigid (nv3d) | 49 | GN + added (class gate) | 13.8 | -2.8 | 29 % | -8.2 [-21.7, +2.1] | 32 / 17 |
| rigid (nv3d) | 49 | ALL oracles (GN + GT hidden) | 12.4 | +2.9 | 27 % | -9.6 [-20.1, +0.7] | 32 / 15 |
| leafy | 13 | default | 541.8 | +541.8 | 0 % | | |
| leafy | 13 | default+added | 626.7 | +626.7 | 0 % | +84.8 [+33.7, +175.3] | 1 / 12 |
| leafy | 13 | default+added (class gate) | 541.8 | +541.8 | 0 % | +0.0 [+0.0, +0.0] | 0 / 0 |
| leafy | 13 | Don_sh0 (pose-correct, shell 0) | 579.4 | +579.4 | 0 % | +37.5 [-159.6, +95.9] | 6 / 7 |
| leafy | 13 | Don_sh0 + added (class gate) | 579.4 | +579.4 | 0 % | +37.5 [-159.6, +95.9] | 6 / 7 |
| leafy | 13 | B2 auto | 539.5 | +539.5 | 0 % | -2.3 [-35.9, +46.4] | 5 / 8 |
| leafy | 13 | hybrid (B2 auto + added) | 626.1 | +626.1 | 0 % | +84.2 [-2.2, +175.8] | 2 / 11 |
| leafy | 13 | GT poses+clean depth (GN) | 648.9 | +648.9 | 0 % | +107.1 [-138.0, +219.4] | 5 / 8 |
| leafy | 13 | GN + added | 699.9 | +699.9 | 0 % | +158.1 [-36.8, +310.8] | 3 / 10 |
| leafy | 13 | GN + added (class gate) | 648.9 | +648.9 | 0 % | +107.1 [-138.0, +219.4] | 5 / 8 |
| leafy | 13 | ALL oracles (GN + GT hidden) | 671.9 | +671.9 | 0 % | +130.1 [-57.3, +337.8] | 3 / 10 |
| topping/sauce | 9 | default | 96.4 | +96.4 | 11 % | | |
| topping/sauce | 9 | default+added | 130.3 | +130.3 | 0 % | +33.9 [+22.4, +106.2] | 1 / 8 |
| topping/sauce | 9 | default+added (class gate) | 96.4 | +96.4 | 11 % | +0.0 [+0.0, +75.0] | 0 / 3 |
| topping/sauce | 9 | Don_sh0 (pose-correct, shell 0) | 85.7 | +85.7 | 0 % | -10.7 [-23.0, +81.3] | 2 / 7 |
| topping/sauce | 9 | Don_sh0 + added (class gate) | 85.7 | +85.7 | 0 % | -10.7 [-23.0, +155.2] | 2 / 7 |
| topping/sauce | 9 | B2 auto | 96.7 | +96.7 | 11 % | +0.3 [-0.4, +35.3] | 2 / 2 |
| topping/sauce | 9 | hybrid (B2 auto + added) | 130.3 | +130.3 | 0 % | +33.9 [+22.7, +109.3] | 1 / 8 |
| topping/sauce | 9 | GT poses+clean depth (GN) | 53.8 | +53.8 | 11 % | -42.6 [-69.5, +18.4] | 6 / 3 |
| topping/sauce | 9 | GN + added | 127.7 | +127.7 | 0 % | +31.3 [-9.2, +127.6] | 3 / 6 |
| topping/sauce | 9 | GN + added (class gate) | 64.8 | +64.8 | 11 % | -31.6 [-31.6, +46.7] | 5 / 4 |
| topping/sauce | 9 | ALL oracles (GN + GT hidden) | 147.1 | +147.1 | 0 % | +50.7 [-39.6, +129.3] | 2 / 7 |
| bowl | 53 | default | 30.7 | -17.7 | 6 % | | |
| bowl | 53 | default+added | 16.6 | -8.2 | 8 % | -14.1 [-25.2, -5.2] | 30 / 15 |
| bowl | 53 | default+added (class gate) | 16.6 | -8.2 | 8 % | -14.1 [-25.2, -5.2] | 30 / 12 |
| bowl | 53 | Don_sh0 (pose-correct, shell 0) | 23.1 | -7.4 | 13 % | -7.6 [-15.8, +2.2] | 27 / 24 |
| bowl | 53 | Don_sh0 + added (class gate) | 16.7 | +2.0 | 15 % | -14.1 [-25.0, -5.7] | 31 / 19 |
| bowl | 53 | B2 auto | 27.4 | -14.3 | 8 % | -3.3 [-7.1, +0.5] | 19 / 13 |
| bowl | 53 | hybrid (B2 auto + added) | 15.8 | -6.7 | 13 % | -14.9 [-29.5, -5.9] | 32 / 18 |
| bowl | 53 | GT poses+clean depth (GN) | 16.6 | -0.2 | 19 % | -14.2 [-24.3, +0.1] | 36 / 14 |
| bowl | 53 | GN + added | 22.3 | +12.0 | 11 % | -8.5 [-24.2, +1.7] | 30 / 23 |
| bowl | 53 | GN + added (class gate) | 22.3 | +12.0 | 11 % | -8.5 [-24.2, +1.7] | 30 / 23 |
| bowl | 53 | ALL oracles (GN + GT hidden) | 15.3 | +12.4 | 9 % | -15.4 [-30.8, -4.4] | 31 / 20 |
| plate | 89 | default | 30.6 | -12.9 | 10 % | | |
| plate | 89 | default+added | 25.6 | -5.2 | 11 % | -5.1 [-10.4, +5.4] | 47 / 31 |
| plate | 89 | default+added (class gate) | 24.1 | -5.2 | 12 % | -6.5 [-11.5, +1.9] | 45 / 16 |
| plate | 89 | Don_sh0 (pose-correct, shell 0) | 22.3 | -7.4 | 13 % | -8.3 [-19.1, +0.3] | 51 / 34 |
| plate | 89 | Don_sh0 + added (class gate) | 24.9 | +0.4 | 17 % | -5.7 [-20.3, +4.9] | 55 / 33 |
| plate | 89 | B2 auto | 28.8 | -9.0 | 10 % | -1.9 [-5.2, +2.1] | 25 / 11 |
| plate | 89 | hybrid (B2 auto + added) | 26.8 | -5.1 | 11 % | -3.9 [-10.9, +5.0] | 49 / 32 |
| plate | 89 | GT poses+clean depth (GN) | 16.9 | +1.7 | 21 % | -13.8 [-26.7, -3.9] | 59 / 26 |
| plate | 89 | GN + added | 18.4 | +8.8 | 20 % | -12.2 [-23.9, -1.7] | 51 / 36 |
| plate | 89 | GN + added (class gate) | 18.0 | +7.4 | 21 % | -12.7 [-25.2, -2.9] | 55 / 32 |
| plate | 89 | ALL oracles (GN + GT hidden) | 14.9 | +11.8 | 18 % | -15.8 [-27.0, -0.1] | 56 / 32 |

## Added columns (class gate) vs the SAME base without them: delta median APE pp [95 % CI], scene-cluster paired

| base | subset | n | base med APE | +added med APE | delta [CI] | better / worse |
|---|---|---|---|---|---|---|
| shipped default | all | 142 | 30.7 | 21.0 | -9.7 [-14.7, -2.9] | 75 / 28 |
| shipped default | all, leafy excluded | 129 | 27.3 | 19.1 | -8.2 [-13.9, -2.8] | 75 / 28 |
| shipped default | stacked | 74 | 37.2 | 27.9 | -9.4 [-21.4, -2.8] | 55 / 10 |
| shipped default | isolated | 68 | 23.0 | 20.2 | -2.8 [-8.8, +3.6] | 20 / 18 |
| shipped default | soft | 80 | 30.1 | 19.2 | -10.9 [-18.7, -4.1] | 49 / 12 |
| shipped default | rigid (nv3d) | 49 | 21.9 | 19.1 | -2.9 [-11.8, +4.8] | 26 / 16 |
| shipped default | bowl | 53 | 30.7 | 16.6 | -14.1 [-25.2, -5.2] | 30 / 12 |
| shipped default | plate | 89 | 30.6 | 24.1 | -6.5 [-11.5, +1.9] | 45 / 16 |
| pose-correct + shell 0 (Don_sh0) | all | 142 | 22.8 | 20.4 | -2.4 [-8.0, +4.2] | 66 / 36 |
| pose-correct + shell 0 (Don_sh0) | all, leafy excluded | 129 | 21.2 | 16.9 | -4.2 [-9.0, +2.2] | 66 / 36 |
| pose-correct + shell 0 (Don_sh0) | stacked | 74 | 31.7 | 26.7 | -5.0 [-21.2, +3.0] | 54 / 11 |
| pose-correct + shell 0 (Don_sh0) | isolated | 68 | 16.4 | 19.4 | +3.0 [-5.1, +7.4] | 12 / 25 |
| pose-correct + shell 0 (Don_sh0) | soft | 80 | 21.3 | 18.5 | -2.8 [-13.1, +2.6] | 39 / 22 |
| pose-correct + shell 0 (Don_sh0) | rigid (nv3d) | 49 | 21.1 | 16.7 | -4.4 [-11.6, +7.1] | 27 / 14 |
| pose-correct + shell 0 (Don_sh0) | bowl | 53 | 23.1 | 16.7 | -6.5 [-19.3, +0.6] | 26 / 16 |
| pose-correct + shell 0 (Don_sh0) | plate | 89 | 22.3 | 24.9 | +2.6 [-5.8, +7.6] | 40 / 20 |
| GT poses + clean depth (GN) | all | 142 | 16.7 | 19.3 | +2.5 [-2.8, +7.9] | 49 / 54 |
| GT poses + clean depth (GN) | all, leafy excluded | 129 | 13.2 | 17.0 | +3.8 [-2.8, +7.4] | 49 / 54 |
| GT poses + clean depth (GN) | stacked | 74 | 19.4 | 21.7 | +2.4 [-8.4, +9.1] | 38 / 27 |
| GT poses + clean depth (GN) | isolated | 68 | 12.3 | 16.0 | +3.7 [-1.9, +9.3] | 11 / 27 |
| GT poses + clean depth (GN) | soft | 80 | 12.7 | 20.3 | +7.6 [-1.4, +13.0] | 22 / 39 |
| GT poses + clean depth (GN) | rigid (nv3d) | 49 | 14.3 | 13.8 | -0.5 [-10.3, +4.9] | 27 / 15 |
| GT poses + clean depth (GN) | bowl | 53 | 16.6 | 22.3 | +5.7 [-11.4, +14.6] | 18 / 24 |
| GT poses + clean depth (GN) | plate | 89 | 16.9 | 18.0 | +1.1 [-4.5, +7.0] | 31 / 30 |

Training-code hybrid (ungated by class) vs B2 auto, all: -6.3 [-11.8, -0.8]
