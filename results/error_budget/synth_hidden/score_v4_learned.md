# Hidden-volume scoring, synth v4 (n matched = 175, scenes = 50)

Median APE % / median signed % / within 5 %. Delta = median APE(candidate) - median APE(shipped default), pp, paired scene-cluster bootstrap 95 % CI (10000). better/worse = items whose APE is lower/higher than the shipped default's (|diff| > 0.5 pp).

| subset | n | candidate | med APE | med signed | within 5 % | delta vs default [95 % CI] | better / worse |
|---|---|---|---|---|---|---|---|
| all | 175 | default | 32.5 | -18.5 | 11 % | | |
| all | 175 | default+added | 28.4 | -5.6 | 10 % | -4.0 [-11.0, +0.5] | 100 / 56 |
| all | 175 | default+added (class gate) | 28.4 | -6.0 | 11 % | -4.0 [-11.0, +0.4] | 96 / 34 |
| all | 175 | Don_sh0 (pose-correct, shell 0) | 29.9 | -10.3 | 10 % | -2.5 [-8.8, +3.2] | 103 / 68 |
| all | 175 | Don_sh0 + added (class gate) | 25.3 | +2.0 | 14 % | -7.2 [-15.3, -0.9] | 110 / 64 |
| all | 175 | B2 auto | 32.1 | -16.2 | 10 % | -0.4 [-4.6, +0.6] | 45 / 24 |
| all | 175 | hybrid (B2 auto + added) | 28.3 | -4.4 | 8 % | -4.1 [-11.4, +0.6] | 104 / 63 |
| all | 175 | p10 fill | 28.2 | -6.5 | 11 % | -4.2 [-10.5, +1.2] | 97 / 61 |
| all | 175 | oracle stacked restore (GT) | 20.8 | +1.3 | 19 % | -11.6 [-18.5, -6.0] | 95 / 53 |
| all | 175 | GT poses+clean depth (GN) | 20.2 | -5.1 | 12 % | -12.3 [-19.7, -7.2] | 125 / 44 |
| all | 175 | GN + added | 21.5 | +7.5 | 15 % | -11.0 [-20.7, -2.7] | 109 / 62 |
| all | 175 | GN + added (class gate) | 20.7 | +7.2 | 15 % | -11.8 [-21.4, -4.1] | 115 / 55 |
| all | 175 | ALL oracles (GN + GT hidden) | 15.4 | +11.9 | 18 % | -17.1 [-25.3, -11.1] | 111 / 62 |
| all, leafy excluded | 161 | default | 28.0 | -24.4 | 12 % | | |
| all, leafy excluded | 161 | default+added | 25.4 | -7.1 | 11 % | -2.6 [-10.5, -0.5] | 100 / 44 |
| all, leafy excluded | 161 | default+added (class gate) | 25.4 | -8.1 | 12 % | -2.6 [-10.5, +0.0] | 96 / 34 |
| all, leafy excluded | 161 | Don_sh0 (pose-correct, shell 0) | 27.1 | -14.1 | 11 % | -0.9 [-7.6, +2.7] | 94 / 63 |
| all, leafy excluded | 161 | Don_sh0 + added (class gate) | 21.1 | -2.7 | 16 % | -6.9 [-13.5, -1.6] | 101 / 59 |
| all, leafy excluded | 161 | B2 auto | 28.3 | -23.3 | 11 % | +0.3 [-3.0, +0.7] | 41 / 16 |
| all, leafy excluded | 161 | hybrid (B2 auto + added) | 23.9 | -6.7 | 9 % | -4.1 [-11.1, +0.3] | 103 / 50 |
| all, leafy excluded | 161 | p10 fill | 24.9 | -9.1 | 12 % | -3.2 [-8.4, +0.6] | 96 / 48 |
| all, leafy excluded | 161 | oracle stacked restore (GT) | 19.1 | -1.7 | 20 % | -8.9 [-16.3, -5.7] | 92 / 43 |
| all, leafy excluded | 161 | GT poses+clean depth (GN) | 16.1 | -6.7 | 13 % | -11.9 [-18.1, -6.8] | 115 / 40 |
| all, leafy excluded | 161 | GN + added | 18.9 | +5.7 | 16 % | -9.1 [-19.0, -3.8] | 101 / 56 |
| all, leafy excluded | 161 | GN + added (class gate) | 16.5 | +5.1 | 16 % | -11.6 [-19.2, -4.8] | 105 / 51 |
| all, leafy excluded | 161 | ALL oracles (GN + GT hidden) | 13.6 | +8.6 | 20 % | -14.5 [-22.7, -10.8] | 102 / 57 |
| stacked | 98 | default | 42.4 | -35.1 | 8 % | | |
| stacked | 98 | default+added | 31.7 | -12.5 | 7 % | -10.7 [-15.8, -1.9] | 71 / 26 |
| stacked | 98 | default+added (class gate) | 31.2 | -14.7 | 9 % | -11.2 [-16.1, -2.9] | 67 / 18 |
| stacked | 98 | Don_sh0 (pose-correct, shell 0) | 39.2 | -31.4 | 6 % | -3.2 [-8.4, +4.1] | 59 / 36 |
| stacked | 98 | Don_sh0 + added (class gate) | 29.3 | -10.4 | 7 % | -13.2 [-19.6, -4.5] | 67 / 31 |
| stacked | 98 | B2 auto | 39.2 | -33.9 | 7 % | -3.2 [-6.2, +0.1] | 30 / 10 |
| stacked | 98 | hybrid (B2 auto + added) | 31.1 | -11.1 | 5 % | -11.3 [-15.9, -2.9] | 72 / 26 |
| stacked | 98 | p10 fill | 32.0 | -16.9 | 9 % | -10.4 [-15.5, -2.6] | 69 / 25 |
| stacked | 98 | oracle stacked restore (GT) | 21.7 | +3.2 | 19 % | -20.7 [-27.0, -10.1] | 66 / 31 |
| stacked | 98 | GT poses+clean depth (GN) | 26.3 | -21.0 | 8 % | -16.1 [-20.6, -7.0] | 74 / 22 |
| stacked | 98 | GN + added | 26.2 | +2.8 | 10 % | -16.2 [-23.2, -2.3] | 65 / 31 |
| stacked | 98 | GN + added (class gate) | 25.1 | -2.0 | 10 % | -17.3 [-24.5, -5.1] | 70 / 26 |
| stacked | 98 | ALL oracles (GN + GT hidden) | 19.2 | +15.7 | 14 % | -23.2 [-30.9, -9.0] | 63 / 35 |
| isolated | 77 | default | 20.9 | -3.4 | 16 % | | |
| isolated | 77 | default+added | 20.3 | -0.4 | 14 % | -0.5 [-4.8, +8.8] | 29 / 30 |
| isolated | 77 | default+added (class gate) | 20.3 | -0.4 | 14 % | -0.5 [-4.8, +8.8] | 29 / 16 |
| isolated | 77 | Don_sh0 (pose-correct, shell 0) | 15.3 | +6.4 | 16 % | -5.6 [-11.4, +2.8] | 44 / 32 |
| isolated | 77 | Don_sh0 + added (class gate) | 18.6 | +12.1 | 23 % | -2.2 [-11.3, +8.3] | 43 / 33 |
| isolated | 77 | B2 auto | 20.0 | -2.9 | 13 % | -0.9 [-5.8, +1.7] | 15 / 14 |
| isolated | 77 | hybrid (B2 auto + added) | 20.1 | +0.2 | 12 % | -0.8 [-6.1, +6.8] | 32 / 37 |
| isolated | 77 | p10 fill | 23.8 | +1.8 | 14 % | +2.9 [-4.1, +11.0] | 28 / 36 |
| isolated | 77 | oracle stacked restore (GT) | 20.0 | -1.0 | 18 % | -0.9 [-8.1, +3.5] | 29 / 22 |
| isolated | 77 | GT poses+clean depth (GN) | 9.9 | +5.3 | 17 % | -11.0 [-17.7, -1.6] | 51 / 22 |
| isolated | 77 | GN + added | 12.4 | +9.5 | 21 % | -8.4 [-16.3, +2.2] | 44 / 31 |
| isolated | 77 | GN + added (class gate) | 12.4 | +9.5 | 21 % | -8.4 [-16.3, +2.2] | 45 / 29 |
| isolated | 77 | ALL oracles (GN + GT hidden) | 9.9 | +6.1 | 23 % | -11.0 [-17.7, -1.3] | 48 / 27 |
| soft | 86 | default | 33.3 | -24.3 | 14 % | | |
| soft | 86 | default+added | 19.4 | -5.9 | 12 % | -13.9 [-20.1, -3.5] | 54 / 21 |
| soft | 86 | default+added (class gate) | 19.4 | -6.1 | 14 % | -13.9 [-21.6, -3.0] | 50 / 11 |
| soft | 86 | Don_sh0 (pose-correct, shell 0) | 28.3 | -15.5 | 16 % | -5.0 [-13.6, +5.4] | 52 / 33 |
| soft | 86 | Don_sh0 + added (class gate) | 17.2 | -0.7 | 20 % | -16.1 [-24.4, -8.7] | 58 / 28 |
| soft | 86 | B2 auto | 33.1 | -24.1 | 12 % | -0.2 [-4.1, +0.5] | 22 / 9 |
| soft | 86 | hybrid (B2 auto + added) | 20.3 | -5.6 | 12 % | -13.0 [-19.9, -3.1] | 55 / 25 |
| soft | 86 | p10 fill | 26.0 | -11.5 | 13 % | -7.3 [-12.6, -1.1] | 52 / 24 |
| soft | 86 | oracle stacked restore (GT) | 21.0 | -3.3 | 23 % | -12.3 [-23.5, -4.4] | 51 / 26 |
| soft | 86 | GT poses+clean depth (GN) | 17.3 | +0.9 | 16 % | -16.0 [-25.0, -8.0] | 64 / 20 |
| soft | 86 | GN + added | 20.6 | +11.7 | 14 % | -12.7 [-23.9, -3.1] | 50 / 34 |
| soft | 86 | GN + added (class gate) | 17.0 | +9.7 | 14 % | -16.3 [-25.4, -5.5] | 54 / 29 |
| soft | 86 | ALL oracles (GN + GT hidden) | 15.4 | +13.2 | 21 % | -17.8 [-28.7, -10.0] | 50 / 35 |
| rigid (nv3d) | 75 | default | 26.2 | -24.5 | 11 % | | |
| rigid (nv3d) | 75 | default+added | 25.7 | -13.5 | 11 % | -0.4 [-6.7, +8.9] | 46 / 23 |
| rigid (nv3d) | 75 | default+added (class gate) | 25.7 | -13.5 | 11 % | -0.4 [-6.7, +8.9] | 46 / 23 |
| rigid (nv3d) | 75 | Don_sh0 (pose-correct, shell 0) | 27.0 | -12.8 | 5 % | +0.9 [-7.2, +5.4] | 42 / 30 |
| rigid (nv3d) | 75 | Don_sh0 + added (class gate) | 25.4 | -3.8 | 11 % | -0.7 [-11.0, +6.6] | 43 / 31 |
| rigid (nv3d) | 75 | B2 auto | 25.9 | -21.9 | 9 % | -0.3 [-4.2, +2.2] | 19 / 7 |
| rigid (nv3d) | 75 | hybrid (B2 auto + added) | 25.2 | -10.3 | 5 % | -0.9 [-7.9, +7.7] | 48 / 25 |
| rigid (nv3d) | 75 | p10 fill | 23.8 | -7.2 | 12 % | -2.4 [-9.4, +5.8] | 44 / 24 |
| rigid (nv3d) | 75 | oracle stacked restore (GT) | 18.1 | +2.2 | 17 % | -8.1 [-17.5, -2.2] | 41 / 17 |
| rigid (nv3d) | 75 | GT poses+clean depth (GN) | 16.1 | -9.9 | 9 % | -10.0 [-17.3, -1.7] | 51 / 20 |
| rigid (nv3d) | 75 | GN + added | 15.9 | -2.5 | 19 % | -10.3 [-21.5, +2.0] | 51 / 22 |
| rigid (nv3d) | 75 | GN + added (class gate) | 15.9 | -2.5 | 19 % | -10.3 [-21.5, +2.0] | 51 / 22 |
| rigid (nv3d) | 75 | ALL oracles (GN + GT hidden) | 13.1 | +0.8 | 19 % | -13.1 [-24.0, -5.8] | 52 / 22 |
| leafy | 14 | default | 669.5 | +669.5 | 0 % | | |
| leafy | 14 | default+added | 755.9 | +755.9 | 0 % | +86.4 [+44.2, +180.4] | 0 / 12 |
| leafy | 14 | default+added (class gate) | 669.5 | +669.5 | 0 % | +0.0 [+0.0, +0.0] | 0 / 0 |
| leafy | 14 | Don_sh0 (pose-correct, shell 0) | 817.5 | +817.5 | 0 % | +148.0 [-104.1, +321.6] | 9 / 5 |
| leafy | 14 | Don_sh0 + added (class gate) | 817.5 | +817.5 | 0 % | +148.0 [-104.1, +321.6] | 9 / 5 |
| leafy | 14 | B2 auto | 707.2 | +707.2 | 0 % | +37.7 [-9.3, +98.0] | 4 / 8 |
| leafy | 14 | hybrid (B2 auto + added) | 758.0 | +758.0 | 0 % | +88.5 [+46.7, +191.8] | 1 / 13 |
| leafy | 14 | p10 fill | 884.2 | +884.2 | 0 % | +214.7 [+70.3, +835.6] | 1 / 13 |
| leafy | 14 | oracle stacked restore (GT) | 707.2 | +707.2 | 0 % | +37.7 [-9.3, +115.2] | 3 / 10 |
| leafy | 14 | GT poses+clean depth (GN) | 684.0 | +684.0 | 0 % | +14.5 [-574.2, +166.1] | 10 / 4 |
| leafy | 14 | GN + added | 739.6 | +739.6 | 0 % | +70.1 [-475.0, +264.2] | 8 / 6 |
| leafy | 14 | GN + added (class gate) | 684.0 | +684.0 | 0 % | +14.5 [-574.2, +166.1] | 10 / 4 |
| leafy | 14 | ALL oracles (GN + GT hidden) | 684.0 | +684.0 | 0 % | +14.5 [-574.2, +166.1] | 9 / 5 |
| topping/sauce | 19 | default | 62.4 | +43.1 | 5 % | | |
| topping/sauce | 19 | default+added | 71.9 | +71.9 | 0 % | +9.5 [-6.9, +43.4] | 5 / 14 |
| topping/sauce | 19 | default+added (class gate) | 59.7 | +58.0 | 5 % | -2.7 [-14.7, +26.0] | 3 / 5 |
| topping/sauce | 19 | Don_sh0 (pose-correct, shell 0) | 60.2 | +44.6 | 5 % | -2.2 [-17.2, +61.6] | 9 / 10 |
| topping/sauce | 19 | Don_sh0 + added (class gate) | 58.1 | +44.6 | 0 % | -4.3 [-21.3, +92.4] | 7 / 12 |
| topping/sauce | 19 | B2 auto | 58.7 | +42.7 | 0 % | -3.7 [-15.7, +14.5] | 2 / 4 |
| topping/sauce | 19 | hybrid (B2 auto + added) | 77.2 | +77.2 | 0 % | +14.8 [-5.1, +58.5] | 5 / 14 |
| topping/sauce | 19 | p10 fill | 98.7 | +98.7 | 0 % | +36.3 [+2.1, +91.0] | 6 / 13 |
| topping/sauce | 19 | oracle stacked restore (GT) | 79.6 | +79.6 | 0 % | +17.2 [-13.6, +151.5] | 5 / 13 |
| topping/sauce | 19 | GT poses+clean depth (GN) | 48.7 | +48.2 | 11 % | -13.7 [-30.2, +26.6] | 11 / 7 |
| topping/sauce | 19 | GN + added | 90.8 | +90.8 | 5 % | +28.4 [-18.3, +67.7] | 8 / 11 |
| topping/sauce | 19 | GN + added (class gate) | 56.1 | +51.9 | 5 % | -6.3 [-26.2, +50.2] | 10 / 8 |
| topping/sauce | 19 | ALL oracles (GN + GT hidden) | 198.1 | +198.1 | 0 % | +135.7 [+44.3, +232.2] | 3 / 16 |
| bowl | 80 | default | 39.0 | -28.0 | 10 % | | |
| bowl | 80 | default+added | 33.1 | -14.7 | 8 % | -5.9 [-10.6, +1.8] | 50 / 23 |
| bowl | 80 | default+added (class gate) | 32.2 | -16.3 | 10 % | -6.8 [-11.8, +1.3] | 49 / 15 |
| bowl | 80 | Don_sh0 (pose-correct, shell 0) | 32.5 | -16.1 | 9 % | -6.4 [-12.7, +4.4] | 51 / 29 |
| bowl | 80 | Don_sh0 + added (class gate) | 26.4 | -4.3 | 14 % | -12.5 [-22.2, -1.8] | 55 / 25 |
| bowl | 80 | B2 auto | 35.2 | -28.0 | 8 % | -3.8 [-5.2, +0.1] | 26 / 13 |
| bowl | 80 | hybrid (B2 auto + added) | 31.2 | -11.1 | 6 % | -7.7 [-12.8, +0.4] | 53 / 26 |
| bowl | 80 | p10 fill | 33.1 | -5.1 | 9 % | -5.9 [-11.8, +5.3] | 51 / 28 |
| bowl | 80 | oracle stacked restore (GT) | 23.0 | +1.4 | 14 % | -16.0 [-26.1, -7.6] | 46 / 26 |
| bowl | 80 | GT poses+clean depth (GN) | 21.2 | -6.5 | 14 % | -17.8 [-23.7, -8.3] | 61 / 18 |
| bowl | 80 | GN + added | 22.9 | +3.3 | 19 % | -16.1 [-27.5, -3.8] | 57 / 23 |
| bowl | 80 | GN + added (class gate) | 21.7 | +2.8 | 19 % | -17.2 [-28.1, -5.1] | 58 / 22 |
| bowl | 80 | ALL oracles (GN + GT hidden) | 17.9 | +12.7 | 22 % | -21.1 [-33.8, -7.5] | 51 / 29 |
| plate | 95 | default | 27.2 | -12.9 | 13 % | | |
| plate | 95 | default+added | 20.2 | -0.4 | 13 % | -7.0 [-12.3, +1.5] | 50 / 33 |
| plate | 95 | default+added (class gate) | 20.3 | -0.9 | 13 % | -6.9 [-12.2, +1.2] | 47 / 19 |
| plate | 95 | Don_sh0 (pose-correct, shell 0) | 27.0 | -8.5 | 12 % | -0.2 [-9.0, +5.7] | 52 / 39 |
| plate | 95 | Don_sh0 + added (class gate) | 24.0 | +3.6 | 15 % | -3.2 [-10.3, +3.1] | 55 / 39 |
| plate | 95 | B2 auto | 27.1 | -12.7 | 12 % | -0.0 [-1.0, +1.0] | 19 / 11 |
| plate | 95 | hybrid (B2 auto + added) | 20.0 | -0.4 | 9 % | -7.2 [-12.5, +2.5] | 51 / 37 |
| plate | 95 | p10 fill | 23.8 | -6.8 | 14 % | -3.4 [-8.6, +0.4] | 46 / 33 |
| plate | 95 | oracle stacked restore (GT) | 19.3 | +1.3 | 23 % | -7.9 [-15.8, -3.9] | 49 / 27 |
| plate | 95 | GT poses+clean depth (GN) | 16.1 | +1.1 | 11 % | -11.0 [-16.8, -3.8] | 64 / 26 |
| plate | 95 | GN + added | 20.0 | +9.5 | 12 % | -7.2 [-16.1, +2.4] | 52 / 39 |
| plate | 95 | GN + added (class gate) | 20.0 | +8.6 | 12 % | -7.2 [-16.4, +1.3] | 57 / 33 |
| plate | 95 | ALL oracles (GN + GT hidden) | 13.8 | +11.3 | 15 % | -13.4 [-20.6, -8.9] | 60 / 33 |

## Added columns (class gate) vs the SAME base without them: delta median APE pp [95 % CI], scene-cluster paired

| base | subset | n | base med APE | +added med APE | delta [CI] | better / worse |
|---|---|---|---|---|---|---|
| shipped default | all | 175 | 32.5 | 28.4 | -4.0 [-11.0, +0.4] | 96 / 34 |
| shipped default | all, leafy excluded | 161 | 28.0 | 25.4 | -2.6 [-10.5, +0.0] | 96 / 34 |
| shipped default | stacked | 98 | 42.4 | 31.2 | -11.2 [-16.1, -2.9] | 67 / 18 |
| shipped default | isolated | 77 | 20.9 | 20.3 | -0.5 [-4.8, +8.8] | 29 / 16 |
| shipped default | soft | 86 | 33.3 | 19.4 | -13.9 [-21.6, -3.0] | 50 / 11 |
| shipped default | rigid (nv3d) | 75 | 26.2 | 25.7 | -0.4 [-6.7, +8.9] | 46 / 23 |
| shipped default | bowl | 80 | 39.0 | 32.2 | -6.8 [-11.8, +1.3] | 49 / 15 |
| shipped default | plate | 95 | 27.2 | 20.3 | -6.9 [-12.2, +1.2] | 47 / 19 |
| pose-correct + shell 0 (Don_sh0) | all | 175 | 29.9 | 25.3 | -4.6 [-10.8, -0.7] | 83 / 47 |
| pose-correct + shell 0 (Don_sh0) | all, leafy excluded | 161 | 27.1 | 21.1 | -6.0 [-9.6, -0.7] | 83 / 47 |
| pose-correct + shell 0 (Don_sh0) | stacked | 98 | 39.2 | 29.3 | -9.9 [-15.4, -3.0] | 61 / 24 |
| pose-correct + shell 0 (Don_sh0) | isolated | 77 | 15.3 | 18.6 | +3.4 [-1.4, +9.7] | 22 / 23 |
| pose-correct + shell 0 (Don_sh0) | soft | 86 | 28.3 | 17.2 | -11.1 [-22.1, -3.4] | 45 / 16 |
| pose-correct + shell 0 (Don_sh0) | rigid (nv3d) | 75 | 27.0 | 25.4 | -1.6 [-7.4, +6.9] | 38 / 31 |
| pose-correct + shell 0 (Don_sh0) | bowl | 80 | 32.5 | 26.4 | -6.1 [-16.8, +0.1] | 44 / 20 |
| pose-correct + shell 0 (Don_sh0) | plate | 95 | 27.0 | 24.0 | -3.1 [-10.1, +2.7] | 39 / 27 |
| GT poses + clean depth (GN) | all | 175 | 20.2 | 20.7 | +0.5 [-5.2, +7.1] | 73 / 55 |
| GT poses + clean depth (GN) | all, leafy excluded | 161 | 16.1 | 16.5 | +0.3 [-5.1, +6.2] | 73 / 55 |
| GT poses + clean depth (GN) | stacked | 98 | 26.3 | 25.1 | -1.2 [-11.6, +9.0] | 52 / 31 |
| GT poses + clean depth (GN) | isolated | 77 | 9.9 | 12.4 | +2.6 [-1.0, +8.4] | 21 / 24 |
| GT poses + clean depth (GN) | soft | 86 | 17.3 | 17.0 | -0.3 [-5.4, +7.4] | 27 / 33 |
| GT poses + clean depth (GN) | rigid (nv3d) | 75 | 16.1 | 15.9 | -0.3 [-9.3, +9.1] | 46 / 22 |
| GT poses + clean depth (GN) | bowl | 80 | 21.2 | 21.7 | +0.5 [-10.4, +8.0] | 40 / 23 |
| GT poses + clean depth (GN) | plate | 95 | 16.1 | 20.0 | +3.8 [-6.9, +11.0] | 33 / 32 |

Training-code hybrid (ungated by class) vs B2 auto, all: -3.7 [-9.8, +0.8]
