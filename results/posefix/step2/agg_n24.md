N scans: {'real': 2, 'D': 25, 'G': 25, 'Dc': 25, 'Gc': 25}  (nsub=24)

| statistic | real | synth D (drift, noisy) | synth G (GT poses, noisy) | synth Dc | synth Gc | real/D [95% CI] | real/G [95% CI] | D/G |
|---|---|---|---|---|---|---|---|---|
| ICP translation correction (mm) | 3.41 | 3.01 | 1.19 | 2.32 | 0.951 | 1.13 [0.93, 1.41] | 2.86 [2.35, 3.50] | 2.53 |
| ICP rotation correction (deg) | 0.224 | 0.462 | 0.0889 | 0.396 | 0.0153 | 0.48 [0.26, 0.94] | 2.52 [1.29, 4.80] | 5.20 |
| residual to LOO model before ICP (mm) | 0.541 | 0.759 | 0.511 | 0.719 | 0.157 | 0.71 [0.57, 0.97] | 1.06 [0.87, 1.44] | 1.48 |
| residual after ICP (mm) | 0.468 | 0.645 | 0.495 | 0.415 | 0.128 | 0.73 [0.62, 0.94] | 0.95 [0.81, 1.22] | 1.30 |
| correction along table normal (mm) | 0.546 | 1.14 | 0.15 | 0.944 | 0.078 | 0.48 [0.34, 0.77] | 3.64 [2.56, 5.83] | 7.62 |
| lateral correction (mm) | 3.38 | 2.4 | 1.16 | 1.82 | 0.934 | 1.41 [1.08, 1.76] | 2.90 [2.25, 3.54] | 2.06 |
| table-normal spread RMS (deg) | 0.789 | 1.89 | 0.516 | 1.71 | 0.536 | 0.42 [0.33, 0.51] | 1.53 [0.54, 2.87] | 3.67 |
| table-height spread std (mm) | 4.12 | 4.32 | 1.38 | 3.52 | 1.14 | 0.95 [0.19, 2.67] | 2.99 [0.38, 12.40] | 3.13 |
| table-height spread MAD (mm) | 2.72 | 3.66 | 0.499 | 3.51 | 0.147 | 0.74 [0.16, 1.73] | 5.46 [1.17, 11.02] | 7.34 |
| first-vs-last gap t (mm) | 4.91 | 7.24 | 2.45 | 5.04 | 1.94 | 0.68 [0.51, 0.98] | 2.00 [1.39, 2.62] | 2.95 |
| first-vs-last gap r (deg) | 0.847 | 0.702 | 0.114 | 0.412 | 0.021 | 1.21 [0.72, 1.66] | 7.45 [4.46, 15.04] | 6.17 |
| growth slope (mm / orbit) | -2.42 | 0.378 | 0.0609 | 0.683 | 0.131 | n/a | n/a | n/a |
| pose step t median (mm) | 3.94 | 58.6 | 58.8 | 58.6 | 58.8 | n/a | n/a | n/a |
| pose step r median (deg) | 1.19 | 19.8 | 19.4 | 19.8 | 19.4 | n/a | n/a | n/a |
| pose 2nd diff t median (mm) | 1.54 | 54 | 53.2 | 54 | 53.2 | n/a | n/a | n/a |
| pose 2nd diff r median (deg) | 0.444 | 15.8 | 15.9 | 15.8 | 15.9 | n/a | n/a | n/a |
| share of 2nd diff t > 4 mm | 0.0297 | 1 | 1 | 1 | 1 | n/a | n/a | n/a |
