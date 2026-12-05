# Round 1: baseline and component budget (DEV)

counts {"rows_split": 1163, "rows_all": 1163, "rows_unscored_or_dropped": 59}; categories 21; bootstrap B = 10000, seed 20261206; strata results/voldial/easy_strata.tsv


## baseline

| masks | rung | capture | sensor | knob | estimator | n | n_imputed_with_stock | scenes | categories | median_ape | med_lo | med_hi | mean_ape | mean_lo | mean_hi | p90_ape | signed_median | sm_lo | sm_hi | plane_path_share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gt | B | T0 | ip | stock | stock | 46 | 0 | 46 | 21 | 16.09 | 10.70 | 22.74 | 19.23 | 14.08 | 24.91 | 43.44 | 12.68 | 10.07 | 19.11 | 0.02 |
| gt | B | T0 | ip | stock | carve | 46 | 0 | 46 | 21 | 16.45 | 10.92 | 23.49 | 19.72 | 14.60 | 25.35 | 43.44 | 12.86 | 10.19 | 19.83 |  |
| gt | B | T0 | ip | stock | plane | 46 | 0 | 46 | 21 | 7.67 | 3.11 | 12.10 | 11.52 | 7.50 | 15.91 | 30.02 | 0.65 | -2.76 | 7.98 |  |
| gt | B | T0 | v3b | stock | stock | 46 | 0 | 46 | 21 | 12.26 | 10.39 | 16.05 | 17.96 | 13.29 | 23.15 | 49.47 | 10.50 | 5.94 | 13.43 | 0.02 |
| gt | B | T0 | v3b | stock | carve | 46 | 0 | 46 | 21 | 12.76 | 10.46 | 16.26 | 18.45 | 13.84 | 23.62 | 49.47 | 10.72 | 6.18 | 14.77 |  |
| gt | B | T0 | v3b | stock | plane | 46 | 0 | 46 | 21 | 5.83 | 3.07 | 8.94 | 9.41 | 6.21 | 12.95 | 27.08 | -0.12 | -3.03 | 3.41 |  |
| gt | B | T2 | ip | stock | stock | 46 | 0 | 46 | 21 | 9.37 | 6.85 | 17.57 | 13.71 | 10.19 | 17.41 | 30.90 | 4.53 | 1.77 | 13.39 | 0.02 |
| gt | B | T2 | ip | stock | carve | 46 | 0 | 46 | 21 | 9.37 | 6.85 | 17.57 | 14.17 | 10.29 | 18.32 | 30.97 | 4.53 | 1.77 | 13.39 |  |
| gt | B | T2 | ip | stock | plane | 46 | 0 | 46 | 21 | 7.71 | 4.75 | 12.05 | 10.62 | 7.51 | 13.97 | 25.76 | -0.57 | -4.70 | 5.15 |  |
| gt | B | T2 | v3b | stock | stock | 46 | 0 | 46 | 21 | 13.18 | 7.43 | 21.66 | 20.77 | 13.30 | 29.87 | 56.37 | -3.65 | -15.91 | 3.55 | 0.04 |
| gt | B | T2 | v3b | stock | carve | 46 | 0 | 46 | 21 | 13.59 | 8.43 | 21.66 | 21.68 | 14.27 | 30.54 | 56.37 | -3.65 | -15.91 | 5.66 |  |
| gt | B | T2 | v3b | stock | plane | 46 | 0 | 46 | 21 | 6.76 | 5.81 | 9.50 | 9.25 | 7.34 | 11.48 | 22.44 | -2.95 | -5.98 | 1.47 |  |
| gt | B | T6 | ip | stock | stock | 46 | 0 | 46 | 21 | 6.99 | 4.66 | 11.09 | 10.31 | 7.19 | 13.86 | 26.83 | -0.08 | -4.14 | 4.66 | 0.17 |
| gt | B | T6 | ip | stock | carve | 46 | 0 | 46 | 21 | 10.43 | 6.63 | 14.04 | 13.58 | 10.07 | 17.30 | 31.88 | 4.18 | -0.59 | 13.20 |  |
| gt | B | T6 | ip | stock | plane | 46 | 0 | 46 | 21 | 9.47 | 5.55 | 14.14 | 11.02 | 8.26 | 14.05 | 21.76 | -4.82 | -12.30 | -0.62 |  |
| gt | B | T6 | v3b | stock | stock | 46 | 0 | 46 | 21 | 10.65 | 7.88 | 16.93 | 19.34 | 13.62 | 26.03 | 47.08 | -1.23 | -7.87 | 4.68 | 0.20 |
| gt | B | T6 | v3b | stock | carve | 46 | 0 | 46 | 21 | 15.29 | 9.79 | 21.13 | 21.94 | 16.38 | 28.54 | 47.08 | 5.03 | -5.85 | 11.93 |  |
| gt | B | T6 | v3b | stock | plane | 46 | 0 | 46 | 21 | 8.59 | 7.88 | 12.22 | 14.25 | 9.48 | 20.15 | 31.89 | -3.33 | -8.59 | 1.12 |  |
| gt | NP | T0 | ip | stock | stock | 46 | 0 | 46 | 21 | 9.43 | 6.70 | 17.39 | 13.42 | 9.62 | 17.56 | 35.25 | 9.22 | 6.62 | 17.39 | 0.00 |
| gt | NP | T0 | ip | stock | carve | 46 | 0 | 46 | 21 | 9.43 | 6.70 | 17.39 | 13.42 | 9.62 | 17.56 | 35.25 | 9.22 | 6.62 | 17.39 |  |
| gt | NP | T0 | ip | stock | plane | 46 | 0 | 46 | 21 | 5.66 | 3.31 | 8.78 | 9.54 | 5.94 | 13.83 | 24.48 | 0.42 | -2.26 | 7.23 |  |
| gt | NP | T0 | v3b | stock | stock | 46 | 0 | 46 | 21 | 9.43 | 6.70 | 17.39 | 13.42 | 9.62 | 17.56 | 35.25 | 9.22 | 6.62 | 17.39 | 0.00 |
| gt | NP | T0 | v3b | stock | carve | 46 | 0 | 46 | 21 | 9.43 | 6.70 | 17.39 | 13.42 | 9.62 | 17.56 | 35.25 | 9.22 | 6.62 | 17.39 |  |
| gt | NP | T0 | v3b | stock | plane | 46 | 0 | 46 | 21 | 5.66 | 3.31 | 8.78 | 9.54 | 5.94 | 13.83 | 24.48 | 0.42 | -2.26 | 7.23 |  |
| gt | NP | T2 | ip | stock | stock | 46 | 0 | 46 | 21 | 6.58 | 5.20 | 7.85 | 8.49 | 6.18 | 11.25 | 19.22 | -2.31 | -5.66 | 2.40 | 0.00 |
| gt | NP | T2 | ip | stock | carve | 46 | 0 | 46 | 21 | 6.58 | 5.20 | 7.85 | 8.49 | 6.18 | 11.25 | 19.22 | -2.31 | -5.66 | 2.40 |  |
| gt | NP | T2 | ip | stock | plane | 46 | 0 | 46 | 21 | 6.26 | 4.71 | 8.73 | 9.08 | 6.15 | 12.82 | 21.19 | -0.61 | -4.82 | 6.22 |  |
| gt | NP | T2 | v3b | stock | stock | 46 | 0 | 46 | 21 | 6.58 | 5.20 | 7.85 | 8.49 | 6.18 | 11.25 | 19.22 | -2.31 | -5.66 | 2.40 | 0.00 |
| gt | NP | T2 | v3b | stock | carve | 46 | 0 | 46 | 21 | 6.58 | 5.20 | 7.85 | 8.49 | 6.18 | 11.25 | 19.22 | -2.31 | -5.66 | 2.40 |  |
| gt | NP | T2 | v3b | stock | plane | 46 | 0 | 46 | 21 | 6.26 | 4.71 | 8.73 | 9.08 | 6.15 | 12.82 | 21.19 | -0.61 | -4.82 | 6.22 |  |
| gt | NP | T6 | ip | stock | stock | 46 | 0 | 46 | 21 | 6.58 | 5.44 | 8.25 | 8.54 | 6.12 | 11.59 | 20.99 | -3.51 | -6.66 | 0.52 | 0.00 |
| gt | NP | T6 | ip | stock | carve | 46 | 0 | 46 | 21 | 6.58 | 5.44 | 8.25 | 8.54 | 6.12 | 11.59 | 20.99 | -3.51 | -6.66 | 0.52 |  |
| gt | NP | T6 | ip | stock | plane | 46 | 0 | 46 | 21 | 9.96 | 4.82 | 14.03 | 10.63 | 7.43 | 14.77 | 17.01 | -2.52 | -11.45 | 2.11 |  |
| gt | NP | T6 | v3b | stock | stock | 46 | 0 | 46 | 21 | 6.58 | 5.44 | 8.25 | 8.54 | 6.12 | 11.59 | 20.99 | -3.51 | -6.66 | 0.52 | 0.00 |
| gt | NP | T6 | v3b | stock | carve | 46 | 0 | 46 | 21 | 6.58 | 5.44 | 8.25 | 8.54 | 6.12 | 11.59 | 20.99 | -3.51 | -6.66 | 0.52 |  |
| gt | NP | T6 | v3b | stock | plane | 46 | 0 | 46 | 21 | 9.96 | 4.82 | 14.03 | 10.63 | 7.43 | 14.77 | 17.01 | -2.52 | -11.45 | 2.11 |  |
| gt | P | T0 | ip | stock | stock | 46 | 0 | 46 | 21 | 13.08 | 9.64 | 18.39 | 16.82 | 12.25 | 21.92 | 39.61 | 12.55 | 9.25 | 18.16 | 0.02 |
| gt | P | T0 | ip | stock | carve | 46 | 0 | 46 | 21 | 13.26 | 10.04 | 18.66 | 17.34 | 12.77 | 22.46 | 39.61 | 13.08 | 9.65 | 18.41 |  |
| gt | P | T0 | ip | stock | plane | 46 | 0 | 46 | 21 | 7.47 | 3.86 | 12.00 | 10.70 | 7.32 | 14.32 | 26.36 | -0.29 | -2.85 | 7.80 |  |
| gt | P | T0 | v3b | stock | stock | 46 | 0 | 46 | 21 | 8.03 | 6.26 | 12.37 | 14.48 | 10.22 | 19.58 | 43.23 | 5.49 | 1.98 | 7.66 | 0.02 |
| gt | P | T0 | v3b | stock | carve | 46 | 0 | 46 | 21 | 8.65 | 6.57 | 12.46 | 14.90 | 10.66 | 20.03 | 43.23 | 5.80 | 2.53 | 9.26 |  |
| gt | P | T0 | v3b | stock | plane | 46 | 0 | 46 | 21 | 5.60 | 4.11 | 7.82 | 8.06 | 6.02 | 10.52 | 20.26 | -2.25 | -5.78 | 0.57 |  |
| gt | P | T2 | ip | stock | stock | 46 | 0 | 46 | 21 | 8.88 | 4.42 | 11.65 | 10.70 | 8.36 | 13.15 | 22.68 | 2.89 | -2.42 | 6.76 | 0.00 |
| gt | P | T2 | ip | stock | carve | 46 | 0 | 46 | 21 | 8.88 | 4.42 | 11.65 | 10.70 | 8.36 | 13.15 | 22.68 | 2.89 | -2.42 | 6.76 |  |
| gt | P | T2 | ip | stock | plane | 46 | 0 | 46 | 21 | 8.65 | 5.94 | 11.55 | 10.46 | 7.81 | 13.25 | 21.97 | -0.91 | -4.98 | 7.59 |  |
| gt | P | T2 | v3b | stock | stock | 46 | 0 | 46 | 21 | 10.71 | 5.60 | 15.20 | 18.50 | 11.04 | 27.34 | 59.93 | -4.38 | -13.38 | -2.28 | 0.00 |
| gt | P | T2 | v3b | stock | carve | 46 | 0 | 46 | 21 | 10.71 | 5.60 | 15.20 | 18.50 | 11.04 | 27.34 | 59.93 | -4.38 | -13.38 | -2.28 |  |
| gt | P | T2 | v3b | stock | plane | 46 | 0 | 46 | 21 | 6.96 | 5.12 | 9.08 | 8.67 | 6.93 | 10.79 | 15.97 | -4.42 | -6.41 | -1.58 |  |
| gt | P | T6 | ip | stock | stock | 46 | 0 | 46 | 21 | 8.46 | 6.44 | 12.78 | 12.06 | 8.23 | 16.72 | 25.66 | -1.71 | -6.72 | 5.20 | 0.00 |
| gt | P | T6 | ip | stock | carve | 46 | 0 | 46 | 21 | 8.46 | 6.44 | 12.78 | 12.06 | 8.23 | 16.72 | 25.66 | -1.71 | -6.72 | 5.20 |  |
| gt | P | T6 | ip | stock | plane | 46 | 0 | 46 | 21 | 10.76 | 6.02 | 14.83 | 11.47 | 8.85 | 14.19 | 19.83 | -6.25 | -14.83 | -4.15 |  |
| gt | P | T6 | v3b | stock | stock | 46 | 0 | 46 | 21 | 14.87 | 8.97 | 24.34 | 22.25 | 15.19 | 30.27 | 51.19 | -13.47 | -22.99 | -6.21 | 0.00 |
| gt | P | T6 | v3b | stock | carve | 46 | 0 | 46 | 21 | 14.87 | 8.97 | 24.34 | 22.25 | 15.19 | 30.27 | 51.19 | -13.47 | -22.99 | -6.21 |  |
| gt | P | T6 | v3b | stock | plane | 46 | 0 | 46 | 21 | 10.15 | 7.82 | 12.27 | 10.59 | 8.79 | 12.37 | 19.60 | -8.75 | -11.76 | -3.07 |  |
| sam | B | T0 | ip | stock | stock | 46 | 0 | 46 | 21 | 18.22 | 10.87 | 23.90 | 21.03 | 15.84 | 26.65 | 44.20 | 12.55 | 9.35 | 19.89 | 0.02 |
| sam | B | T0 | ip | stock | carve | 46 | 0 | 46 | 21 | 18.62 | 11.16 | 25.90 | 21.54 | 16.47 | 27.07 | 44.20 | 13.64 | 10.03 | 20.25 |  |
| sam | B | T0 | ip | stock | plane | 46 | 0 | 46 | 21 | 7.90 | 3.55 | 13.41 | 13.28 | 8.96 | 18.09 | 33.06 | -0.17 | -3.55 | 6.57 |  |
| sam | B | T0 | v3b | stock | stock | 46 | 0 | 46 | 21 | 13.59 | 10.41 | 18.76 | 19.98 | 15.44 | 24.98 | 48.11 | 10.39 | 6.63 | 13.84 | 0.02 |
| sam | B | T0 | v3b | stock | carve | 46 | 0 | 46 | 21 | 15.36 | 10.48 | 19.14 | 20.50 | 16.07 | 25.45 | 48.11 | 10.52 | 7.17 | 16.87 |  |
| sam | B | T0 | v3b | stock | plane | 46 | 0 | 46 | 21 | 5.59 | 3.30 | 11.83 | 11.52 | 7.69 | 15.91 | 30.41 | 0.43 | -2.26 | 6.26 |  |
| sam | B | T2 | ip | stock | stock | 46 | 0 | 46 | 21 | 13.59 | 8.11 | 19.37 | 17.81 | 12.93 | 23.06 | 39.07 | 4.19 | -6.61 | 9.18 | 0.02 |
| sam | B | T2 | ip | stock | carve | 46 | 0 | 46 | 21 | 13.59 | 8.11 | 19.37 | 18.26 | 13.23 | 23.50 | 41.91 | 4.19 | -6.61 | 9.18 |  |
| sam | B | T2 | ip | stock | plane | 46 | 0 | 46 | 21 | 8.40 | 6.54 | 14.28 | 12.84 | 9.16 | 17.12 | 26.05 | -3.08 | -7.24 | 1.88 |  |
| sam | B | T2 | v3b | stock | stock | 46 | 0 | 46 | 21 | 14.49 | 7.78 | 26.21 | 25.86 | 17.95 | 34.09 | 64.97 | -2.90 | -24.58 | 3.86 | 0.02 |
| sam | B | T2 | v3b | stock | carve | 46 | 0 | 46 | 21 | 14.96 | 8.32 | 26.21 | 26.21 | 18.26 | 34.44 | 64.97 | -2.90 | -24.58 | 4.82 |  |
| sam | B | T2 | v3b | stock | plane | 46 | 0 | 46 | 21 | 7.43 | 5.06 | 8.55 | 13.25 | 9.50 | 17.75 | 30.38 | -4.36 | -7.28 | 0.21 |  |
| sam | B | T6 | ip | stock | stock | 46 | 0 | 46 | 21 | 9.74 | 7.76 | 14.22 | 19.81 | 12.79 | 27.20 | 59.25 | -3.84 | -9.38 | 1.08 | 0.17 |
| sam | B | T6 | ip | stock | carve | 46 | 0 | 46 | 21 | 13.12 | 9.32 | 17.47 | 22.89 | 15.65 | 30.35 | 59.25 | -1.73 | -9.38 | 9.32 |  |
| sam | B | T6 | ip | stock | plane | 46 | 0 | 46 | 21 | 13.49 | 8.37 | 18.25 | 20.35 | 14.10 | 26.57 | 59.16 | -10.39 | -17.92 | -3.23 |  |
| sam | B | T6 | v3b | stock | stock | 46 | 0 | 46 | 21 | 19.97 | 9.67 | 27.42 | 25.71 | 19.10 | 33.34 | 51.17 | -6.91 | -23.72 | -0.72 | 0.20 |
| sam | B | T6 | v3b | stock | carve | 46 | 0 | 46 | 21 | 22.16 | 13.41 | 34.97 | 27.84 | 20.82 | 35.77 | 51.17 | -3.24 | -23.72 | 8.42 |  |
| sam | B | T6 | v3b | stock | plane | 46 | 0 | 46 | 21 | 9.25 | 8.38 | 13.47 | 17.15 | 12.25 | 22.95 | 44.28 | -5.61 | -10.20 | -1.43 |  |


## bands

| masks | rung | capture | sensor | knob | band | n | median_ape | signed_median | median_offset_mm |
|---|---|---|---|---|---|---|---|---|---|
| gt | B | T0 | ip | stock | [0,10) | 6 | 24.35 | -6.65 | -0.08 |
| gt | B | T0 | ip | stock | [10,20) | 3 | 8.71 | 8.71 | 0.19 |
| gt | B | T0 | ip | stock | [20,40) | 8 | 20.84 | 20.84 | 0.54 |
| gt | B | T0 | ip | stock | [40,80) | 6 | 9.91 | 9.91 | 0.33 |
| gt | B | T0 | ip | stock | [80,160) | 6 | 19.03 | 19.03 | 0.65 |
| gt | B | T0 | ip | stock | [160,inf) | 17 | 10.92 | 10.92 | 0.50 |
| gt | B | T0 | v3b | stock | [0,10) | 6 | 43.81 | -43.81 | -0.34 |
| gt | B | T0 | v3b | stock | [10,20) | 3 | 12.83 | 10.53 | 0.22 |
| gt | B | T0 | v3b | stock | [20,40) | 8 | 10.48 | 9.58 | 0.24 |
| gt | B | T0 | v3b | stock | [40,80) | 6 | 4.27 | 4.27 | 0.13 |
| gt | B | T0 | v3b | stock | [80,160) | 6 | 13.60 | 13.60 | 0.46 |
| gt | B | T0 | v3b | stock | [160,inf) | 17 | 14.77 | 14.77 | 0.48 |
| gt | B | T2 | ip | stock | [0,10) | 6 | 22.35 | -15.36 | -0.15 |
| gt | B | T2 | ip | stock | [10,20) | 3 | 30.98 | 30.98 | 0.51 |
| gt | B | T2 | ip | stock | [20,40) | 8 | 7.50 | 4.36 | 0.11 |
| gt | B | T2 | ip | stock | [40,80) | 6 | 5.71 | 3.91 | 0.13 |
| gt | B | T2 | ip | stock | [80,160) | 6 | 6.51 | 6.51 | 0.22 |
| gt | B | T2 | ip | stock | [160,inf) | 17 | 9.84 | 6.93 | 0.33 |
| gt | B | T2 | v3b | stock | [0,10) | 6 | 67.12 | -67.12 | -0.60 |
| gt | B | T2 | v3b | stock | [10,20) | 3 | 16.24 | -16.24 | -0.35 |
| gt | B | T2 | v3b | stock | [20,40) | 8 | 22.61 | -22.61 | -0.66 |
| gt | B | T2 | v3b | stock | [40,80) | 6 | 11.80 | 1.43 | 0.01 |
| gt | B | T2 | v3b | stock | [80,160) | 6 | 6.64 | 3.55 | 0.11 |
| gt | B | T2 | v3b | stock | [160,inf) | 17 | 6.47 | 5.66 | 0.17 |
| gt | B | T6 | ip | stock | [0,10) | 6 | 20.00 | -12.44 | -0.12 |
| gt | B | T6 | ip | stock | [10,20) | 3 | 8.40 | -0.35 | -0.01 |
| gt | B | T6 | ip | stock | [20,40) | 8 | 3.72 | -0.17 | -0.00 |
| gt | B | T6 | ip | stock | [40,80) | 6 | 9.56 | 3.99 | 0.09 |
| gt | B | T6 | ip | stock | [80,160) | 6 | 5.69 | 5.69 | 0.13 |
| gt | B | T6 | ip | stock | [160,inf) | 17 | 6.72 | 0.27 | 0.02 |
| gt | B | T6 | v3b | stock | [0,10) | 6 | 26.75 | -21.94 | -0.19 |
| gt | B | T6 | v3b | stock | [10,20) | 3 | 13.59 | -13.59 | -0.29 |
| gt | B | T6 | v3b | stock | [20,40) | 8 | 29.29 | 3.78 | 0.11 |
| gt | B | T6 | v3b | stock | [40,80) | 6 | 10.65 | -9.50 | -0.33 |
| gt | B | T6 | v3b | stock | [80,160) | 6 | 8.35 | -3.11 | -0.11 |
| gt | B | T6 | v3b | stock | [160,inf) | 17 | 8.09 | 4.68 | 0.26 |
| gt | NP | T0 | ip | stock | [0,10) | 6 | 7.07 | -4.86 | -0.04 |
| gt | NP | T0 | ip | stock | [10,20) | 3 | 1.97 | 0.94 | 0.02 |
| gt | NP | T0 | ip | stock | [20,40) | 8 | 10.69 | 10.69 | 0.32 |
| gt | NP | T0 | ip | stock | [40,80) | 6 | 5.16 | 5.16 | 0.18 |
| gt | NP | T0 | ip | stock | [80,160) | 6 | 15.56 | 15.56 | 0.57 |
| gt | NP | T0 | ip | stock | [160,inf) | 17 | 10.92 | 10.92 | 0.43 |
| gt | NP | T0 | v3b | stock | [0,10) | 6 | 7.07 | -4.86 | -0.04 |
| gt | NP | T0 | v3b | stock | [10,20) | 3 | 1.97 | 0.94 | 0.02 |
| gt | NP | T0 | v3b | stock | [20,40) | 8 | 10.69 | 10.69 | 0.32 |
| gt | NP | T0 | v3b | stock | [40,80) | 6 | 5.16 | 5.16 | 0.18 |
| gt | NP | T0 | v3b | stock | [80,160) | 6 | 15.56 | 15.56 | 0.57 |
| gt | NP | T0 | v3b | stock | [160,inf) | 17 | 10.92 | 10.92 | 0.43 |
| gt | NP | T2 | ip | stock | [0,10) | 6 | 20.05 | -20.05 | -0.19 |
| gt | NP | T2 | ip | stock | [10,20) | 3 | 4.21 | -4.21 | -0.07 |
| gt | NP | T2 | ip | stock | [20,40) | 8 | 6.44 | -6.05 | -0.16 |
| gt | NP | T2 | ip | stock | [40,80) | 6 | 7.00 | -4.95 | -0.15 |
| gt | NP | T2 | ip | stock | [80,160) | 6 | 5.27 | 5.27 | 0.16 |
| gt | NP | T2 | ip | stock | [160,inf) | 17 | 5.82 | 0.30 | 0.01 |
| gt | NP | T2 | v3b | stock | [0,10) | 6 | 20.05 | -20.05 | -0.19 |
| gt | NP | T2 | v3b | stock | [10,20) | 3 | 4.21 | -4.21 | -0.07 |
| gt | NP | T2 | v3b | stock | [20,40) | 8 | 6.44 | -6.05 | -0.16 |
| gt | NP | T2 | v3b | stock | [40,80) | 6 | 7.00 | -4.95 | -0.15 |
| gt | NP | T2 | v3b | stock | [80,160) | 6 | 5.27 | 5.27 | 0.16 |
| gt | NP | T2 | v3b | stock | [160,inf) | 17 | 5.82 | 0.30 | 0.01 |
| gt | NP | T6 | ip | stock | [0,10) | 6 | 23.28 | -23.28 | -0.21 |
| gt | NP | T6 | ip | stock | [10,20) | 3 | 7.45 | -7.45 | -0.12 |
| gt | NP | T6 | ip | stock | [20,40) | 8 | 6.68 | -6.13 | -0.17 |
| gt | NP | T6 | ip | stock | [40,80) | 6 | 7.34 | -4.07 | -0.13 |
| gt | NP | T6 | ip | stock | [80,160) | 6 | 5.17 | 5.17 | 0.13 |
| gt | NP | T6 | ip | stock | [160,inf) | 17 | 5.39 | -0.67 | -0.03 |
| gt | NP | T6 | v3b | stock | [0,10) | 6 | 23.28 | -23.28 | -0.21 |
| gt | NP | T6 | v3b | stock | [10,20) | 3 | 7.45 | -7.45 | -0.12 |
| gt | NP | T6 | v3b | stock | [20,40) | 8 | 6.68 | -6.13 | -0.17 |
| gt | NP | T6 | v3b | stock | [40,80) | 6 | 7.34 | -4.07 | -0.13 |
| gt | NP | T6 | v3b | stock | [80,160) | 6 | 5.17 | 5.17 | 0.13 |
| gt | NP | T6 | v3b | stock | [160,inf) | 17 | 5.39 | -0.67 | -0.03 |
| gt | P | T0 | ip | stock | [0,10) | 6 | 11.66 | 6.13 | 0.05 |
| gt | P | T0 | ip | stock | [10,20) | 3 | 9.03 | 9.03 | 0.19 |
| gt | P | T0 | ip | stock | [20,40) | 8 | 19.86 | 19.86 | 0.52 |
| gt | P | T0 | ip | stock | [40,80) | 6 | 7.72 | 7.72 | 0.26 |
| gt | P | T0 | ip | stock | [80,160) | 6 | 16.08 | 16.08 | 0.59 |
| gt | P | T0 | ip | stock | [160,inf) | 17 | 11.25 | 11.25 | 0.46 |
| gt | P | T0 | v3b | stock | [0,10) | 6 | 42.19 | -42.19 | -0.31 |
| gt | P | T0 | v3b | stock | [10,20) | 3 | 17.54 | -6.89 | -0.13 |
| gt | P | T0 | v3b | stock | [20,40) | 8 | 6.67 | 5.36 | 0.15 |
| gt | P | T0 | v3b | stock | [40,80) | 6 | 5.83 | -0.92 | -0.02 |
| gt | P | T0 | v3b | stock | [80,160) | 6 | 8.58 | 8.58 | 0.24 |
| gt | P | T0 | v3b | stock | [160,inf) | 17 | 9.26 | 9.26 | 0.37 |
| gt | P | T2 | ip | stock | [0,10) | 6 | 14.48 | -7.88 | -0.08 |
| gt | P | T2 | ip | stock | [10,20) | 3 | 3.68 | 3.68 | 0.07 |
| gt | P | T2 | ip | stock | [20,40) | 8 | 5.59 | 3.32 | 0.08 |
| gt | P | T2 | ip | stock | [40,80) | 6 | 7.26 | 0.64 | 0.03 |
| gt | P | T2 | ip | stock | [80,160) | 6 | 3.79 | 2.92 | 0.07 |
| gt | P | T2 | ip | stock | [160,inf) | 17 | 9.25 | 7.38 | 0.21 |
| gt | P | T2 | v3b | stock | [0,10) | 6 | 64.42 | -64.42 | -0.58 |
| gt | P | T2 | v3b | stock | [10,20) | 3 | 33.01 | -33.01 | -0.54 |
| gt | P | T2 | v3b | stock | [20,40) | 8 | 11.51 | -11.51 | -0.27 |
| gt | P | T2 | v3b | stock | [40,80) | 6 | 11.28 | -6.06 | -0.21 |
| gt | P | T2 | v3b | stock | [80,160) | 6 | 3.04 | -3.04 | -0.11 |
| gt | P | T2 | v3b | stock | [160,inf) | 17 | 5.46 | 3.60 | 0.10 |
| gt | P | T6 | ip | stock | [0,10) | 6 | 36.61 | -36.61 | -0.33 |
| gt | P | T6 | ip | stock | [10,20) | 3 | 7.78 | -6.72 | -0.14 |
| gt | P | T6 | ip | stock | [20,40) | 8 | 6.53 | -3.82 | -0.10 |
| gt | P | T6 | ip | stock | [40,80) | 6 | 7.88 | -0.99 | -0.04 |
| gt | P | T6 | ip | stock | [80,160) | 6 | 4.68 | 2.78 | 0.07 |
| gt | P | T6 | ip | stock | [160,inf) | 17 | 9.95 | 2.21 | 0.13 |
| gt | P | T6 | v3b | stock | [0,10) | 6 | 46.80 | -46.80 | -0.43 |
| gt | P | T6 | v3b | stock | [10,20) | 3 | 48.80 | -48.80 | -0.80 |
| gt | P | T6 | v3b | stock | [20,40) | 8 | 27.02 | -27.02 | -0.62 |
| gt | P | T6 | v3b | stock | [40,80) | 6 | 11.31 | -10.92 | -0.31 |
| gt | P | T6 | v3b | stock | [80,160) | 6 | 10.58 | -10.58 | -0.36 |
| gt | P | T6 | v3b | stock | [160,inf) | 17 | 6.83 | -5.15 | -0.20 |
| sam | B | T0 | ip | stock | [0,10) | 6 | 25.01 | -10.52 | -0.11 |
| sam | B | T0 | ip | stock | [10,20) | 3 | 30.57 | 30.57 | 0.65 |
| sam | B | T0 | ip | stock | [20,40) | 8 | 20.93 | 20.93 | 0.54 |
| sam | B | T0 | ip | stock | [40,80) | 6 | 16.33 | 7.23 | 0.24 |
| sam | B | T0 | ip | stock | [80,160) | 6 | 18.62 | 18.62 | 0.62 |
| sam | B | T0 | ip | stock | [160,inf) | 17 | 12.40 | 12.40 | 0.50 |
| sam | B | T0 | v3b | stock | [0,10) | 6 | 33.76 | -33.76 | -0.30 |
| sam | B | T0 | v3b | stock | [10,20) | 3 | 18.76 | 18.76 | 0.40 |
| sam | B | T0 | v3b | stock | [20,40) | 8 | 10.69 | 9.99 | 0.25 |
| sam | B | T0 | v3b | stock | [40,80) | 6 | 7.94 | 3.77 | 0.11 |
| sam | B | T0 | v3b | stock | [80,160) | 6 | 14.78 | 14.78 | 0.50 |
| sam | B | T0 | v3b | stock | [160,inf) | 17 | 13.19 | 13.19 | 0.53 |
| sam | B | T2 | ip | stock | [0,10) | 6 | 31.34 | -31.34 | -0.28 |
| sam | B | T2 | ip | stock | [10,20) | 3 | 28.60 | 28.60 | 0.47 |
| sam | B | T2 | ip | stock | [20,40) | 8 | 10.51 | 4.55 | 0.10 |
| sam | B | T2 | ip | stock | [40,80) | 6 | 14.55 | -3.63 | -0.12 |
| sam | B | T2 | ip | stock | [80,160) | 6 | 6.20 | 5.98 | 0.18 |
| sam | B | T2 | ip | stock | [160,inf) | 17 | 12.61 | 6.59 | 0.19 |
| sam | B | T2 | v3b | stock | [0,10) | 6 | 64.97 | -64.97 | -0.56 |
| sam | B | T2 | v3b | stock | [10,20) | 3 | 24.58 | -24.58 | -0.49 |
| sam | B | T2 | v3b | stock | [20,40) | 8 | 30.18 | -30.18 | -0.89 |
| sam | B | T2 | v3b | stock | [40,80) | 6 | 16.54 | -7.64 | -0.27 |
| sam | B | T2 | v3b | stock | [80,160) | 6 | 6.30 | 1.42 | 0.08 |
| sam | B | T2 | v3b | stock | [160,inf) | 17 | 6.20 | 4.60 | 0.18 |
| sam | B | T6 | ip | stock | [0,10) | 6 | 38.96 | -27.56 | -0.27 |
| sam | B | T6 | ip | stock | [10,20) | 3 | 10.20 | 0.25 | 0.01 |
| sam | B | T6 | ip | stock | [20,40) | 8 | 5.68 | -4.45 | -0.11 |
| sam | B | T6 | ip | stock | [40,80) | 6 | 12.00 | -9.38 | -0.31 |
| sam | B | T6 | ip | stock | [80,160) | 6 | 5.86 | 4.17 | 0.08 |
| sam | B | T6 | ip | stock | [160,inf) | 17 | 9.13 | -0.60 | -0.03 |
| sam | B | T6 | v3b | stock | [0,10) | 6 | 25.67 | -25.21 | -0.21 |
| sam | B | T6 | v3b | stock | [10,20) | 3 | 15.93 | -14.00 | -0.30 |
| sam | B | T6 | v3b | stock | [20,40) | 8 | 38.97 | -30.17 | -0.86 |
| sam | B | T6 | v3b | stock | [40,80) | 6 | 25.87 | -18.86 | -0.62 |
| sam | B | T6 | v3b | stock | [80,160) | 6 | 10.07 | -3.70 | -0.14 |
| sam | B | T6 | v3b | stock | [160,inf) | 17 | 13.25 | 1.41 | 0.04 |


## categories

| capture | sensor | knob | category | n | median_ape | signed_median | stratum |
|---|---|---|---|---|---|---|---|
| T0 | ip | stock | apple | 3 | 1.03 | -0.77 | produce |
| T0 | ip | stock | asparagus | 2 | 17.81 | -7.61 | produce |
| T0 | ip | stock | broccoli | 3 | 48.37 | 48.37 | produce |
| T0 | ip | stock | carrot | 1 | 11.31 | 11.31 | produce |
| T0 | ip | stock | chicken breast | 3 | 33.55 | 33.55 | meat_seafood |
| T0 | ip | stock | chicken thighs | 3 | 27.57 | 27.57 | meat_seafood |
| T0 | ip | stock | cucumber | 2 | 6.55 | 6.55 | produce |
| T0 | ip | stock | edamame | 1 | 21.99 | 21.99 | produce |
| T0 | ip | stock | green bean | 3 | 25.22 | -23.49 | produce |
| T0 | ip | stock | kiwi | 2 | 13.17 | 13.17 | produce |
| T0 | ip | stock | lemon | 1 | 2.93 | 2.93 | produce |
| T0 | ip | stock | lime | 1 | 19.83 | 19.83 | produce |
| T0 | ip | stock | lobster | 1 | 46.55 | 46.55 | meat_seafood |
| T0 | ip | stock | melons | 2 | 10.92 | 1.64 | produce |
| T0 | ip | stock | onion | 2 | 31.09 | 31.09 | produce |
| T0 | ip | stock | peach | 2 | 18.32 | 18.32 | produce |
| T0 | ip | stock | pork chop | 3 | 12.92 | 12.92 | meat_seafood |
| T0 | ip | stock | strawberry | 2 | 9.39 | 9.39 | produce |
| T0 | ip | stock | sweet potato | 3 | 10.92 | 10.92 | produce |
| T0 | ip | stock | tomato slice | 3 | 17.83 | 17.83 | produce |
| T0 | ip | stock | yeast bread | 3 | 7.25 | 7.25 | bread_egg |
| T0 | v3b | stock | apple | 3 | 8.17 | 8.17 | produce |
| T0 | v3b | stock | asparagus | 2 | 43.81 | -43.81 | produce |
| T0 | v3b | stock | broccoli | 3 | 22.63 | 22.63 | produce |
| T0 | v3b | stock | carrot | 1 | 2.26 | -2.26 | produce |
| T0 | v3b | stock | chicken breast | 3 | 16.05 | 16.05 | meat_seafood |
| T0 | v3b | stock | chicken thighs | 3 | 21.61 | 21.61 | meat_seafood |
| T0 | v3b | stock | cucumber | 2 | 2.61 | 0.58 | produce |
| T0 | v3b | stock | edamame | 1 | 61.85 | -61.85 | produce |
| T0 | v3b | stock | green bean | 3 | 11.83 | -11.83 | produce |
| T0 | v3b | stock | kiwi | 2 | 14.05 | 14.05 | produce |
| T0 | v3b | stock | lemon | 1 | 0.53 | -0.53 | produce |
| T0 | v3b | stock | lime | 1 | 17.12 | 17.12 | produce |
| T0 | v3b | stock | lobster | 1 | 50.80 | 50.80 | meat_seafood |
| T0 | v3b | stock | melons | 2 | 8.18 | 8.18 | produce |
| T0 | v3b | stock | onion | 2 | 28.72 | 28.72 | produce |
| T0 | v3b | stock | peach | 2 | 14.85 | 14.85 | produce |
| T0 | v3b | stock | pork chop | 3 | 11.28 | 11.28 | meat_seafood |
| T0 | v3b | stock | strawberry | 2 | 9.28 | 1.25 | produce |
| T0 | v3b | stock | sweet potato | 3 | 15.74 | 15.74 | produce |
| T0 | v3b | stock | tomato slice | 3 | 12.83 | 4.83 | produce |
| T0 | v3b | stock | yeast bread | 3 | 3.70 | 3.70 | bread_egg |
| T2 | ip | stock | apple | 3 | 8.89 | -8.89 | produce |
| T2 | ip | stock | asparagus | 2 | 21.94 | -21.94 | produce |
| T2 | ip | stock | broccoli | 3 | 21.18 | 21.18 | produce |
| T2 | ip | stock | carrot | 1 | 8.32 | 8.32 | produce |
| T2 | ip | stock | chicken breast | 3 | 25.54 | 25.54 | meat_seafood |
| T2 | ip | stock | chicken thighs | 3 | 17.72 | 17.72 | meat_seafood |
| T2 | ip | stock | cucumber | 2 | 5.22 | -1.80 | produce |
| T2 | ip | stock | edamame | 1 | 16.86 | 16.86 | produce |
| T2 | ip | stock | green bean | 3 | 23.87 | -23.87 | produce |
| T2 | ip | stock | kiwi | 2 | 3.11 | -0.49 | produce |
| T2 | ip | stock | lemon | 1 | 6.93 | 6.93 | produce |
| T2 | ip | stock | lime | 1 | 2.75 | -2.75 | produce |
| T2 | ip | stock | lobster | 1 | 30.84 | 30.84 | meat_seafood |
| T2 | ip | stock | melons | 2 | 11.72 | 0.61 | produce |
| T2 | ip | stock | onion | 2 | 20.40 | 10.55 | produce |
| T2 | ip | stock | peach | 2 | 9.56 | 9.56 | produce |
| T2 | ip | stock | pork chop | 3 | 13.40 | 13.40 | meat_seafood |
| T2 | ip | stock | strawberry | 2 | 22.63 | 15.96 | produce |
| T2 | ip | stock | sweet potato | 3 | 6.23 | 1.77 | produce |
| T2 | ip | stock | tomato slice | 3 | 4.05 | 4.05 | produce |
| T2 | ip | stock | yeast bread | 3 | 4.40 | 4.40 | bread_egg |
| T2 | v3b | stock | apple | 3 | 2.90 | -2.57 | produce |
| T2 | v3b | stock | asparagus | 2 | 72.27 | -72.27 | produce |
| T2 | v3b | stock | broccoli | 3 | 22.24 | -22.24 | produce |
| T2 | v3b | stock | carrot | 1 | 2.91 | -2.91 | produce |
| T2 | v3b | stock | chicken breast | 3 | 8.39 | 8.39 | meat_seafood |
| T2 | v3b | stock | chicken thighs | 3 | 12.87 | 12.87 | meat_seafood |
| T2 | v3b | stock | cucumber | 2 | 16.88 | -16.88 | produce |
| T2 | v3b | stock | edamame | 1 | 79.88 | -79.88 | produce |
| T2 | v3b | stock | green bean | 3 | 60.16 | -60.16 | produce |
| T2 | v3b | stock | kiwi | 2 | 5.64 | 0.02 | produce |
| T2 | v3b | stock | lemon | 1 | 12.20 | 12.20 | produce |
| T2 | v3b | stock | lime | 1 | 10.63 | 10.63 | produce |
| T2 | v3b | stock | lobster | 1 | 24.43 | 24.43 | meat_seafood |
| T2 | v3b | stock | melons | 2 | 26.60 | -14.31 | produce |
| T2 | v3b | stock | onion | 2 | 11.70 | 7.91 | produce |
| T2 | v3b | stock | peach | 2 | 24.19 | -18.08 | produce |
| T2 | v3b | stock | pork chop | 3 | 3.34 | 0.69 | meat_seafood |
| T2 | v3b | stock | strawberry | 2 | 18.95 | -18.95 | produce |
| T2 | v3b | stock | sweet potato | 3 | 13.69 | 11.84 | produce |
| T2 | v3b | stock | tomato slice | 3 | 15.58 | -15.58 | produce |
| T2 | v3b | stock | yeast bread | 3 | 13.49 | 4.75 | bread_egg |
| T6 | ip | stock | apple | 3 | 12.20 | -12.20 | produce |
| T6 | ip | stock | asparagus | 2 | 20.00 | -20.00 | produce |
| T6 | ip | stock | broccoli | 3 | 5.49 | 5.49 | produce |
| T6 | ip | stock | carrot | 1 | 1.37 | -1.37 | produce |
| T6 | ip | stock | chicken breast | 3 | 4.14 | -4.14 | meat_seafood |
| T6 | ip | stock | chicken thighs | 3 | 13.20 | 13.20 | meat_seafood |
| T6 | ip | stock | cucumber | 2 | 9.57 | 0.20 | produce |
| T6 | ip | stock | edamame | 1 | 47.03 | 47.03 | produce |
| T6 | ip | stock | green bean | 3 | 11.82 | -11.82 | produce |
| T6 | ip | stock | kiwi | 2 | 4.74 | -4.74 | produce |
| T6 | ip | stock | lemon | 1 | 0.27 | 0.27 | produce |
| T6 | ip | stock | lime | 1 | 11.09 | 11.09 | produce |
| T6 | ip | stock | lobster | 1 | 31.29 | 31.29 | meat_seafood |
| T6 | ip | stock | melons | 2 | 3.27 | -3.08 | produce |
| T6 | ip | stock | onion | 2 | 20.12 | 6.59 | produce |
| T6 | ip | stock | peach | 2 | 1.43 | 0.90 | produce |
| T6 | ip | stock | pork chop | 3 | 2.21 | -0.51 | meat_seafood |
| T6 | ip | stock | strawberry | 2 | 2.64 | -2.64 | produce |
| T6 | ip | stock | sweet potato | 3 | 3.70 | 1.27 | produce |
| T6 | ip | stock | tomato slice | 3 | 14.04 | 14.04 | produce |
| T6 | ip | stock | yeast bread | 3 | 7.25 | 7.25 | bread_egg |
| T6 | v3b | stock | apple | 3 | 5.82 | -2.02 | produce |
| T6 | v3b | stock | asparagus | 2 | 38.43 | -38.43 | produce |
| T6 | v3b | stock | broccoli | 3 | 39.31 | -39.31 | produce |
| T6 | v3b | stock | carrot | 1 | 19.26 | 19.26 | produce |
| T6 | v3b | stock | chicken breast | 3 | 3.25 | -2.70 | meat_seafood |
| T6 | v3b | stock | chicken thighs | 3 | 14.59 | 14.59 | meat_seafood |
| T6 | v3b | stock | cucumber | 2 | 19.93 | -19.93 | produce |
| T6 | v3b | stock | edamame | 1 | 83.28 | -83.28 | produce |
| T6 | v3b | stock | green bean | 3 | 7.02 | 0.77 | produce |
| T6 | v3b | stock | kiwi | 2 | 30.81 | -30.81 | produce |
| T6 | v3b | stock | lemon | 1 | 19.03 | 19.03 | produce |
| T6 | v3b | stock | lime | 1 | 21.13 | 21.13 | produce |
| T6 | v3b | stock | lobster | 1 | 16.93 | 16.93 | meat_seafood |
| T6 | v3b | stock | melons | 2 | 7.80 | -2.43 | produce |
| T6 | v3b | stock | onion | 2 | 36.43 | 31.75 | produce |
| T6 | v3b | stock | peach | 2 | 26.36 | -14.94 | produce |
| T6 | v3b | stock | pork chop | 3 | 2.40 | 1.47 | meat_seafood |
| T6 | v3b | stock | strawberry | 2 | 8.84 | -4.75 | produce |
| T6 | v3b | stock | sweet potato | 3 | 9.79 | 9.79 | produce |
| T6 | v3b | stock | tomato slice | 3 | 3.48 | -0.45 | produce |
| T6 | v3b | stock | yeast bread | 3 | 11.07 | -8.72 | bread_egg |


## worst_categories

| capture | sensor | knob | rank | category | n | median_ape | signed_median | stratum |
|---|---|---|---|---|---|---|---|---|
| T0 | ip | stock | 1 | broccoli | 3 | 48.37 | 48.37 | produce |
| T0 | ip | stock | 2 | lobster | 1 | 46.55 | 46.55 | meat_seafood |
| T0 | ip | stock | 3 | chicken breast | 3 | 33.55 | 33.55 | meat_seafood |
| T0 | ip | stock | 4 | onion | 2 | 31.09 | 31.09 | produce |
| T0 | ip | stock | 5 | chicken thighs | 3 | 27.57 | 27.57 | meat_seafood |
| T0 | v3b | stock | 1 | edamame | 1 | 61.85 | -61.85 | produce |
| T0 | v3b | stock | 2 | lobster | 1 | 50.80 | 50.80 | meat_seafood |
| T0 | v3b | stock | 3 | asparagus | 2 | 43.81 | -43.81 | produce |
| T0 | v3b | stock | 4 | onion | 2 | 28.72 | 28.72 | produce |
| T0 | v3b | stock | 5 | broccoli | 3 | 22.63 | 22.63 | produce |
| T2 | ip | stock | 1 | lobster | 1 | 30.84 | 30.84 | meat_seafood |
| T2 | ip | stock | 2 | chicken breast | 3 | 25.54 | 25.54 | meat_seafood |
| T2 | ip | stock | 3 | green bean | 3 | 23.87 | -23.87 | produce |
| T2 | ip | stock | 4 | strawberry | 2 | 22.63 | 15.96 | produce |
| T2 | ip | stock | 5 | asparagus | 2 | 21.94 | -21.94 | produce |
| T2 | v3b | stock | 1 | edamame | 1 | 79.88 | -79.88 | produce |
| T2 | v3b | stock | 2 | asparagus | 2 | 72.27 | -72.27 | produce |
| T2 | v3b | stock | 3 | green bean | 3 | 60.16 | -60.16 | produce |
| T2 | v3b | stock | 4 | melons | 2 | 26.60 | -14.31 | produce |
| T2 | v3b | stock | 5 | lobster | 1 | 24.43 | 24.43 | meat_seafood |
| T6 | ip | stock | 1 | edamame | 1 | 47.03 | 47.03 | produce |
| T6 | ip | stock | 2 | lobster | 1 | 31.29 | 31.29 | meat_seafood |
| T6 | ip | stock | 3 | onion | 2 | 20.12 | 6.59 | produce |
| T6 | ip | stock | 4 | asparagus | 2 | 20.00 | -20.00 | produce |
| T6 | ip | stock | 5 | tomato slice | 3 | 14.04 | 14.04 | produce |
| T6 | v3b | stock | 1 | edamame | 1 | 83.28 | -83.28 | produce |
| T6 | v3b | stock | 2 | broccoli | 3 | 39.31 | -39.31 | produce |
| T6 | v3b | stock | 3 | asparagus | 2 | 38.43 | -38.43 | produce |
| T6 | v3b | stock | 4 | onion | 2 | 36.43 | 31.75 | produce |
| T6 | v3b | stock | 5 | kiwi | 2 | 30.81 | -30.81 | produce |


## strata

| subset | masks | rung | capture | sensor | knob | estimator | n | n_imputed_with_stock | scenes | categories | median_ape | med_lo | med_hi | mean_ape | mean_lo | mean_hi | p90_ape | signed_median | sm_lo | sm_hi | plane_path_share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | gt | B | T0 | ip | stock | stock | 46 | 0 | 46 | 21 | 16.09 | 10.70 | 22.74 | 19.23 | 14.08 | 24.91 | 43.44 | 12.68 | 10.07 | 19.11 | 0.02 |
| all | gt | B | T0 | ip | stock | carve | 46 | 0 | 46 | 21 | 16.45 | 10.92 | 23.49 | 19.72 | 14.60 | 25.35 | 43.44 | 12.86 | 10.19 | 19.83 |  |
| all | gt | B | T0 | ip | stock | plane | 46 | 0 | 46 | 21 | 7.67 | 3.11 | 12.10 | 11.52 | 7.50 | 15.91 | 30.02 | 0.65 | -2.76 | 7.98 |  |
| all | gt | B | T0 | v3b | stock | stock | 46 | 0 | 46 | 21 | 12.26 | 10.39 | 16.05 | 17.96 | 13.29 | 23.15 | 49.47 | 10.50 | 5.94 | 13.43 | 0.02 |
| all | gt | B | T0 | v3b | stock | carve | 46 | 0 | 46 | 21 | 12.76 | 10.46 | 16.26 | 18.45 | 13.84 | 23.62 | 49.47 | 10.72 | 6.18 | 14.77 |  |
| all | gt | B | T0 | v3b | stock | plane | 46 | 0 | 46 | 21 | 5.83 | 3.07 | 8.94 | 9.41 | 6.21 | 12.95 | 27.08 | -0.12 | -3.03 | 3.41 |  |
| all | gt | B | T2 | ip | stock | stock | 46 | 0 | 46 | 21 | 9.37 | 6.85 | 17.57 | 13.71 | 10.19 | 17.41 | 30.90 | 4.53 | 1.77 | 13.39 | 0.02 |
| all | gt | B | T2 | ip | stock | carve | 46 | 0 | 46 | 21 | 9.37 | 6.85 | 17.57 | 14.17 | 10.29 | 18.32 | 30.97 | 4.53 | 1.77 | 13.39 |  |
| all | gt | B | T2 | ip | stock | plane | 46 | 0 | 46 | 21 | 7.71 | 4.75 | 12.05 | 10.62 | 7.51 | 13.97 | 25.76 | -0.57 | -4.70 | 5.15 |  |
| all | gt | B | T2 | v3b | stock | stock | 46 | 0 | 46 | 21 | 13.18 | 7.43 | 21.66 | 20.77 | 13.30 | 29.87 | 56.37 | -3.65 | -15.91 | 3.55 | 0.04 |
| all | gt | B | T2 | v3b | stock | carve | 46 | 0 | 46 | 21 | 13.59 | 8.43 | 21.66 | 21.68 | 14.27 | 30.54 | 56.37 | -3.65 | -15.91 | 5.66 |  |
| all | gt | B | T2 | v3b | stock | plane | 46 | 0 | 46 | 21 | 6.76 | 5.81 | 9.50 | 9.25 | 7.34 | 11.48 | 22.44 | -2.95 | -5.98 | 1.47 |  |
| all | gt | B | T6 | ip | stock | stock | 46 | 0 | 46 | 21 | 6.99 | 4.66 | 11.09 | 10.31 | 7.19 | 13.86 | 26.83 | -0.08 | -4.14 | 4.66 | 0.17 |
| all | gt | B | T6 | ip | stock | carve | 46 | 0 | 46 | 21 | 10.43 | 6.63 | 14.04 | 13.58 | 10.07 | 17.30 | 31.88 | 4.18 | -0.59 | 13.20 |  |
| all | gt | B | T6 | ip | stock | plane | 46 | 0 | 46 | 21 | 9.47 | 5.55 | 14.14 | 11.02 | 8.26 | 14.05 | 21.76 | -4.82 | -12.30 | -0.62 |  |
| all | gt | B | T6 | v3b | stock | stock | 46 | 0 | 46 | 21 | 10.65 | 7.88 | 16.93 | 19.34 | 13.62 | 26.03 | 47.08 | -1.23 | -7.87 | 4.68 | 0.20 |
| all | gt | B | T6 | v3b | stock | carve | 46 | 0 | 46 | 21 | 15.29 | 9.79 | 21.13 | 21.94 | 16.38 | 28.54 | 47.08 | 5.03 | -5.85 | 11.93 |  |
| all | gt | B | T6 | v3b | stock | plane | 46 | 0 | 46 | 21 | 8.59 | 7.88 | 12.22 | 14.25 | 9.48 | 20.15 | 31.89 | -3.33 | -8.59 | 1.12 |  |
| all | gt | NP | T0 | ip | stock | stock | 46 | 0 | 46 | 21 | 9.43 | 6.70 | 17.39 | 13.42 | 9.62 | 17.56 | 35.25 | 9.22 | 6.62 | 17.39 | 0.00 |
| all | gt | NP | T0 | ip | stock | carve | 46 | 0 | 46 | 21 | 9.43 | 6.70 | 17.39 | 13.42 | 9.62 | 17.56 | 35.25 | 9.22 | 6.62 | 17.39 |  |
| all | gt | NP | T0 | ip | stock | plane | 46 | 0 | 46 | 21 | 5.66 | 3.31 | 8.78 | 9.54 | 5.94 | 13.83 | 24.48 | 0.42 | -2.26 | 7.23 |  |
| all | gt | NP | T0 | v3b | stock | stock | 46 | 0 | 46 | 21 | 9.43 | 6.70 | 17.39 | 13.42 | 9.62 | 17.56 | 35.25 | 9.22 | 6.62 | 17.39 | 0.00 |
| all | gt | NP | T0 | v3b | stock | carve | 46 | 0 | 46 | 21 | 9.43 | 6.70 | 17.39 | 13.42 | 9.62 | 17.56 | 35.25 | 9.22 | 6.62 | 17.39 |  |
| all | gt | NP | T0 | v3b | stock | plane | 46 | 0 | 46 | 21 | 5.66 | 3.31 | 8.78 | 9.54 | 5.94 | 13.83 | 24.48 | 0.42 | -2.26 | 7.23 |  |
| all | gt | NP | T2 | ip | stock | stock | 46 | 0 | 46 | 21 | 6.58 | 5.20 | 7.85 | 8.49 | 6.18 | 11.25 | 19.22 | -2.31 | -5.66 | 2.40 | 0.00 |
| all | gt | NP | T2 | ip | stock | carve | 46 | 0 | 46 | 21 | 6.58 | 5.20 | 7.85 | 8.49 | 6.18 | 11.25 | 19.22 | -2.31 | -5.66 | 2.40 |  |
| all | gt | NP | T2 | ip | stock | plane | 46 | 0 | 46 | 21 | 6.26 | 4.71 | 8.73 | 9.08 | 6.15 | 12.82 | 21.19 | -0.61 | -4.82 | 6.22 |  |
| all | gt | NP | T2 | v3b | stock | stock | 46 | 0 | 46 | 21 | 6.58 | 5.20 | 7.85 | 8.49 | 6.18 | 11.25 | 19.22 | -2.31 | -5.66 | 2.40 | 0.00 |
| all | gt | NP | T2 | v3b | stock | carve | 46 | 0 | 46 | 21 | 6.58 | 5.20 | 7.85 | 8.49 | 6.18 | 11.25 | 19.22 | -2.31 | -5.66 | 2.40 |  |
| all | gt | NP | T2 | v3b | stock | plane | 46 | 0 | 46 | 21 | 6.26 | 4.71 | 8.73 | 9.08 | 6.15 | 12.82 | 21.19 | -0.61 | -4.82 | 6.22 |  |
| all | gt | NP | T6 | ip | stock | stock | 46 | 0 | 46 | 21 | 6.58 | 5.44 | 8.25 | 8.54 | 6.12 | 11.59 | 20.99 | -3.51 | -6.66 | 0.52 | 0.00 |
| all | gt | NP | T6 | ip | stock | carve | 46 | 0 | 46 | 21 | 6.58 | 5.44 | 8.25 | 8.54 | 6.12 | 11.59 | 20.99 | -3.51 | -6.66 | 0.52 |  |
| all | gt | NP | T6 | ip | stock | plane | 46 | 0 | 46 | 21 | 9.96 | 4.82 | 14.03 | 10.63 | 7.43 | 14.77 | 17.01 | -2.52 | -11.45 | 2.11 |  |
| all | gt | NP | T6 | v3b | stock | stock | 46 | 0 | 46 | 21 | 6.58 | 5.44 | 8.25 | 8.54 | 6.12 | 11.59 | 20.99 | -3.51 | -6.66 | 0.52 | 0.00 |
| all | gt | NP | T6 | v3b | stock | carve | 46 | 0 | 46 | 21 | 6.58 | 5.44 | 8.25 | 8.54 | 6.12 | 11.59 | 20.99 | -3.51 | -6.66 | 0.52 |  |
| all | gt | NP | T6 | v3b | stock | plane | 46 | 0 | 46 | 21 | 9.96 | 4.82 | 14.03 | 10.63 | 7.43 | 14.77 | 17.01 | -2.52 | -11.45 | 2.11 |  |
| all | gt | P | T0 | ip | stock | stock | 46 | 0 | 46 | 21 | 13.08 | 9.64 | 18.39 | 16.82 | 12.25 | 21.92 | 39.61 | 12.55 | 9.25 | 18.16 | 0.02 |
| all | gt | P | T0 | ip | stock | carve | 46 | 0 | 46 | 21 | 13.26 | 10.04 | 18.66 | 17.34 | 12.77 | 22.46 | 39.61 | 13.08 | 9.65 | 18.41 |  |
| all | gt | P | T0 | ip | stock | plane | 46 | 0 | 46 | 21 | 7.47 | 3.86 | 12.00 | 10.70 | 7.32 | 14.32 | 26.36 | -0.29 | -2.85 | 7.80 |  |
| all | gt | P | T0 | v3b | stock | stock | 46 | 0 | 46 | 21 | 8.03 | 6.26 | 12.37 | 14.48 | 10.22 | 19.58 | 43.23 | 5.49 | 1.98 | 7.66 | 0.02 |
| all | gt | P | T0 | v3b | stock | carve | 46 | 0 | 46 | 21 | 8.65 | 6.57 | 12.46 | 14.90 | 10.66 | 20.03 | 43.23 | 5.80 | 2.53 | 9.26 |  |
| all | gt | P | T0 | v3b | stock | plane | 46 | 0 | 46 | 21 | 5.60 | 4.11 | 7.82 | 8.06 | 6.02 | 10.52 | 20.26 | -2.25 | -5.78 | 0.57 |  |
| all | gt | P | T2 | ip | stock | stock | 46 | 0 | 46 | 21 | 8.88 | 4.42 | 11.65 | 10.70 | 8.36 | 13.15 | 22.68 | 2.89 | -2.42 | 6.76 | 0.00 |
| all | gt | P | T2 | ip | stock | carve | 46 | 0 | 46 | 21 | 8.88 | 4.42 | 11.65 | 10.70 | 8.36 | 13.15 | 22.68 | 2.89 | -2.42 | 6.76 |  |
| all | gt | P | T2 | ip | stock | plane | 46 | 0 | 46 | 21 | 8.65 | 5.94 | 11.55 | 10.46 | 7.81 | 13.25 | 21.97 | -0.91 | -4.98 | 7.59 |  |
| all | gt | P | T2 | v3b | stock | stock | 46 | 0 | 46 | 21 | 10.71 | 5.60 | 15.20 | 18.50 | 11.04 | 27.34 | 59.93 | -4.38 | -13.38 | -2.28 | 0.00 |
| all | gt | P | T2 | v3b | stock | carve | 46 | 0 | 46 | 21 | 10.71 | 5.60 | 15.20 | 18.50 | 11.04 | 27.34 | 59.93 | -4.38 | -13.38 | -2.28 |  |
| all | gt | P | T2 | v3b | stock | plane | 46 | 0 | 46 | 21 | 6.96 | 5.12 | 9.08 | 8.67 | 6.93 | 10.79 | 15.97 | -4.42 | -6.41 | -1.58 |  |
| all | gt | P | T6 | ip | stock | stock | 46 | 0 | 46 | 21 | 8.46 | 6.44 | 12.78 | 12.06 | 8.23 | 16.72 | 25.66 | -1.71 | -6.72 | 5.20 | 0.00 |
| all | gt | P | T6 | ip | stock | carve | 46 | 0 | 46 | 21 | 8.46 | 6.44 | 12.78 | 12.06 | 8.23 | 16.72 | 25.66 | -1.71 | -6.72 | 5.20 |  |
| all | gt | P | T6 | ip | stock | plane | 46 | 0 | 46 | 21 | 10.76 | 6.02 | 14.83 | 11.47 | 8.85 | 14.19 | 19.83 | -6.25 | -14.83 | -4.15 |  |
| all | gt | P | T6 | v3b | stock | stock | 46 | 0 | 46 | 21 | 14.87 | 8.97 | 24.34 | 22.25 | 15.19 | 30.27 | 51.19 | -13.47 | -22.99 | -6.21 | 0.00 |
| all | gt | P | T6 | v3b | stock | carve | 46 | 0 | 46 | 21 | 14.87 | 8.97 | 24.34 | 22.25 | 15.19 | 30.27 | 51.19 | -13.47 | -22.99 | -6.21 |  |
| all | gt | P | T6 | v3b | stock | plane | 46 | 0 | 46 | 21 | 10.15 | 7.82 | 12.27 | 10.59 | 8.79 | 12.37 | 19.60 | -8.75 | -11.76 | -3.07 |  |
| all | sam | B | T0 | ip | stock | stock | 46 | 0 | 46 | 21 | 18.22 | 10.87 | 23.90 | 21.03 | 15.84 | 26.65 | 44.20 | 12.55 | 9.35 | 19.89 | 0.02 |
| all | sam | B | T0 | ip | stock | carve | 46 | 0 | 46 | 21 | 18.62 | 11.16 | 25.90 | 21.54 | 16.47 | 27.07 | 44.20 | 13.64 | 10.03 | 20.25 |  |
| all | sam | B | T0 | ip | stock | plane | 46 | 0 | 46 | 21 | 7.90 | 3.55 | 13.41 | 13.28 | 8.96 | 18.09 | 33.06 | -0.17 | -3.55 | 6.57 |  |
| all | sam | B | T0 | v3b | stock | stock | 46 | 0 | 46 | 21 | 13.59 | 10.41 | 18.76 | 19.98 | 15.44 | 24.98 | 48.11 | 10.39 | 6.63 | 13.84 | 0.02 |
| all | sam | B | T0 | v3b | stock | carve | 46 | 0 | 46 | 21 | 15.36 | 10.48 | 19.14 | 20.50 | 16.07 | 25.45 | 48.11 | 10.52 | 7.17 | 16.87 |  |
| all | sam | B | T0 | v3b | stock | plane | 46 | 0 | 46 | 21 | 5.59 | 3.30 | 11.83 | 11.52 | 7.69 | 15.91 | 30.41 | 0.43 | -2.26 | 6.26 |  |
| all | sam | B | T2 | ip | stock | stock | 46 | 0 | 46 | 21 | 13.59 | 8.11 | 19.37 | 17.81 | 12.93 | 23.06 | 39.07 | 4.19 | -6.61 | 9.18 | 0.02 |
| all | sam | B | T2 | ip | stock | carve | 46 | 0 | 46 | 21 | 13.59 | 8.11 | 19.37 | 18.26 | 13.23 | 23.50 | 41.91 | 4.19 | -6.61 | 9.18 |  |
| all | sam | B | T2 | ip | stock | plane | 46 | 0 | 46 | 21 | 8.40 | 6.54 | 14.28 | 12.84 | 9.16 | 17.12 | 26.05 | -3.08 | -7.24 | 1.88 |  |
| all | sam | B | T2 | v3b | stock | stock | 46 | 0 | 46 | 21 | 14.49 | 7.78 | 26.21 | 25.86 | 17.95 | 34.09 | 64.97 | -2.90 | -24.58 | 3.86 | 0.02 |
| all | sam | B | T2 | v3b | stock | carve | 46 | 0 | 46 | 21 | 14.96 | 8.32 | 26.21 | 26.21 | 18.26 | 34.44 | 64.97 | -2.90 | -24.58 | 4.82 |  |
| all | sam | B | T2 | v3b | stock | plane | 46 | 0 | 46 | 21 | 7.43 | 5.06 | 8.55 | 13.25 | 9.50 | 17.75 | 30.38 | -4.36 | -7.28 | 0.21 |  |
| all | sam | B | T6 | ip | stock | stock | 46 | 0 | 46 | 21 | 9.74 | 7.76 | 14.22 | 19.81 | 12.79 | 27.20 | 59.25 | -3.84 | -9.38 | 1.08 | 0.17 |
| all | sam | B | T6 | ip | stock | carve | 46 | 0 | 46 | 21 | 13.12 | 9.32 | 17.47 | 22.89 | 15.65 | 30.35 | 59.25 | -1.73 | -9.38 | 9.32 |  |
| all | sam | B | T6 | ip | stock | plane | 46 | 0 | 46 | 21 | 13.49 | 8.37 | 18.25 | 20.35 | 14.10 | 26.57 | 59.16 | -10.39 | -17.92 | -3.23 |  |
| all | sam | B | T6 | v3b | stock | stock | 46 | 0 | 46 | 21 | 19.97 | 9.67 | 27.42 | 25.71 | 19.10 | 33.34 | 51.17 | -6.91 | -23.72 | -0.72 | 0.20 |
| all | sam | B | T6 | v3b | stock | carve | 46 | 0 | 46 | 21 | 22.16 | 13.41 | 34.97 | 27.84 | 20.82 | 35.77 | 51.17 | -3.24 | -23.72 | 8.42 |  |
| all | sam | B | T6 | v3b | stock | plane | 46 | 0 | 46 | 21 | 9.25 | 8.38 | 13.47 | 17.15 | 12.25 | 22.95 | 44.28 | -5.61 | -10.20 | -1.43 |  |
| ge20 | gt | B | T0 | ip | stock | stock | 37 | 0 | 37 | 18 | 12.92 | 10.48 | 19.47 | 18.61 | 13.20 | 24.60 | 42.82 | 12.92 | 10.48 | 19.47 | 0.03 |
| ge20 | gt | B | T0 | ip | stock | carve | 37 | 0 | 37 | 18 | 15.86 | 10.92 | 20.67 | 19.23 | 13.92 | 25.16 | 42.82 | 15.86 | 10.92 | 20.67 |  |
| ge20 | gt | B | T0 | ip | stock | plane | 37 | 0 | 37 | 18 | 5.90 | 3.04 | 11.16 | 10.21 | 6.51 | 14.32 | 29.12 | 0.66 | -3.04 | 7.98 |  |
| ge20 | gt | B | T0 | v3b | stock | stock | 37 | 0 | 37 | 18 | 11.28 | 8.17 | 15.26 | 14.78 | 10.56 | 19.37 | 32.53 | 11.28 | 8.17 | 15.26 | 0.03 |
| ge20 | gt | B | T0 | v3b | stock | carve | 37 | 0 | 37 | 18 | 11.77 | 8.19 | 15.90 | 15.39 | 11.29 | 19.99 | 32.89 | 11.77 | 8.19 | 15.90 |  |
| ge20 | gt | B | T0 | v3b | stock | plane | 37 | 0 | 37 | 18 | 4.67 | 1.99 | 6.66 | 8.17 | 4.94 | 12.03 | 23.81 | 0.49 | -1.99 | 5.61 |  |
| ge20 | gt | B | T2 | ip | stock | stock | 37 | 0 | 37 | 18 | 8.65 | 6.67 | 13.40 | 11.14 | 8.21 | 14.42 | 22.93 | 4.66 | 2.62 | 13.40 | 0.03 |
| ge20 | gt | B | T2 | ip | stock | carve | 37 | 0 | 37 | 18 | 8.65 | 6.67 | 13.40 | 11.70 | 8.24 | 15.92 | 22.93 | 4.66 | 2.62 | 13.40 |  |
| ge20 | gt | B | T2 | ip | stock | plane | 37 | 0 | 37 | 18 | 6.90 | 4.42 | 12.00 | 9.42 | 6.69 | 12.32 | 23.32 | -0.63 | -5.18 | 4.75 |  |
| ge20 | gt | B | T2 | v3b | stock | stock | 37 | 0 | 37 | 18 | 11.31 | 5.66 | 13.49 | 13.39 | 10.08 | 17.00 | 24.80 | 2.35 | -3.50 | 8.39 | 0.05 |
| ge20 | gt | B | T2 | v3b | stock | carve | 37 | 0 | 37 | 18 | 11.84 | 5.66 | 13.69 | 14.52 | 10.77 | 18.45 | 31.57 | 2.90 | -3.50 | 8.48 |  |
| ge20 | gt | B | T2 | v3b | stock | plane | 37 | 0 | 37 | 18 | 6.04 | 3.89 | 8.21 | 8.20 | 6.21 | 10.53 | 22.28 | -2.92 | -5.81 | 1.47 |  |
| ge20 | gt | B | T6 | ip | stock | stock | 37 | 0 | 37 | 18 | 6.63 | 3.70 | 9.75 | 7.59 | 5.22 | 10.43 | 14.03 | 1.19 | -1.56 | 6.72 | 0.16 |
| ge20 | gt | B | T6 | ip | stock | carve | 37 | 0 | 37 | 18 | 9.37 | 5.49 | 14.03 | 10.36 | 6.87 | 14.05 | 21.84 | 4.66 | 0.19 | 14.03 |  |
| ge20 | gt | B | T6 | ip | stock | plane | 37 | 0 | 37 | 18 | 8.84 | 5.25 | 14.61 | 10.30 | 7.23 | 13.78 | 20.05 | -6.13 | -13.93 | -1.14 |  |
| ge20 | gt | B | T6 | v3b | stock | stock | 37 | 0 | 37 | 18 | 9.79 | 4.68 | 16.93 | 17.73 | 11.56 | 24.83 | 45.93 | 1.47 | -4.68 | 7.24 | 0.16 |
| ge20 | gt | B | T6 | v3b | stock | carve | 37 | 0 | 37 | 18 | 12.74 | 8.94 | 19.26 | 20.18 | 14.87 | 26.45 | 45.93 | 5.37 | -4.68 | 13.66 |  |
| ge20 | gt | B | T6 | v3b | stock | plane | 37 | 0 | 37 | 18 | 8.29 | 5.97 | 10.77 | 13.12 | 8.01 | 19.63 | 25.14 | -3.41 | -8.83 | 1.47 |  |
| ge20 | gt | NP | T0 | ip | stock | stock | 37 | 0 | 37 | 18 | 10.92 | 6.97 | 19.14 | 14.13 | 9.98 | 18.78 | 35.80 | 10.92 | 6.97 | 19.14 | 0.00 |
| ge20 | gt | NP | T0 | ip | stock | carve | 37 | 0 | 37 | 18 | 10.92 | 6.97 | 19.14 | 14.13 | 9.98 | 18.78 | 35.80 | 10.92 | 6.97 | 19.14 |  |
| ge20 | gt | NP | T0 | ip | stock | plane | 37 | 0 | 37 | 18 | 5.12 | 2.73 | 8.78 | 8.50 | 5.39 | 12.08 | 24.24 | 0.11 | -3.31 | 5.12 |  |
| ge20 | gt | NP | T0 | v3b | stock | stock | 37 | 0 | 37 | 18 | 10.92 | 6.97 | 19.14 | 14.13 | 9.98 | 18.78 | 35.80 | 10.92 | 6.97 | 19.14 | 0.00 |
| ge20 | gt | NP | T0 | v3b | stock | carve | 37 | 0 | 37 | 18 | 10.92 | 6.97 | 19.14 | 14.13 | 9.98 | 18.78 | 35.80 | 10.92 | 6.97 | 19.14 |  |
| ge20 | gt | NP | T0 | v3b | stock | plane | 37 | 0 | 37 | 18 | 5.12 | 2.73 | 8.78 | 8.50 | 5.39 | 12.08 | 24.24 | 0.11 | -3.31 | 5.12 |  |
| ge20 | gt | NP | T2 | ip | stock | stock | 37 | 0 | 37 | 18 | 5.91 | 4.89 | 6.84 | 6.77 | 5.16 | 8.72 | 14.24 | 0.30 | -4.62 | 5.82 | 0.00 |
| ge20 | gt | NP | T2 | ip | stock | carve | 37 | 0 | 37 | 18 | 5.91 | 4.89 | 6.84 | 6.77 | 5.16 | 8.72 | 14.24 | 0.30 | -4.62 | 5.82 |  |
| ge20 | gt | NP | T2 | ip | stock | plane | 37 | 0 | 37 | 18 | 6.29 | 4.58 | 8.77 | 8.09 | 5.77 | 10.78 | 15.69 | -1.40 | -6.12 | 6.22 |  |
| ge20 | gt | NP | T2 | v3b | stock | stock | 37 | 0 | 37 | 18 | 5.91 | 4.89 | 6.84 | 6.77 | 5.16 | 8.72 | 14.24 | 0.30 | -4.62 | 5.82 | 0.00 |
| ge20 | gt | NP | T2 | v3b | stock | carve | 37 | 0 | 37 | 18 | 5.91 | 4.89 | 6.84 | 6.77 | 5.16 | 8.72 | 14.24 | 0.30 | -4.62 | 5.82 |  |
| ge20 | gt | NP | T2 | v3b | stock | plane | 37 | 0 | 37 | 18 | 6.29 | 4.58 | 8.77 | 8.09 | 5.77 | 10.78 | 15.69 | -1.40 | -6.12 | 6.22 |  |
| ge20 | gt | NP | T6 | ip | stock | stock | 37 | 0 | 37 | 18 | 5.59 | 4.50 | 7.09 | 6.32 | 5.02 | 7.90 | 12.03 | -0.91 | -4.50 | 5.44 | 0.00 |
| ge20 | gt | NP | T6 | ip | stock | carve | 37 | 0 | 37 | 18 | 5.59 | 4.50 | 7.09 | 6.32 | 5.02 | 7.90 | 12.03 | -0.91 | -4.50 | 5.44 |  |
| ge20 | gt | NP | T6 | ip | stock | plane | 37 | 0 | 37 | 18 | 10.47 | 4.82 | 14.25 | 9.42 | 6.78 | 12.23 | 16.83 | -6.91 | -14.12 | 1.12 |  |
| ge20 | gt | NP | T6 | v3b | stock | stock | 37 | 0 | 37 | 18 | 5.59 | 4.50 | 7.09 | 6.32 | 5.02 | 7.90 | 12.03 | -0.91 | -4.50 | 5.44 | 0.00 |
| ge20 | gt | NP | T6 | v3b | stock | carve | 37 | 0 | 37 | 18 | 5.59 | 4.50 | 7.09 | 6.32 | 5.02 | 7.90 | 12.03 | -0.91 | -4.50 | 5.44 |  |
| ge20 | gt | NP | T6 | v3b | stock | plane | 37 | 0 | 37 | 18 | 10.47 | 4.82 | 14.25 | 9.42 | 6.78 | 12.23 | 16.83 | -6.91 | -14.12 | 1.12 |  |
| ge20 | gt | P | T0 | ip | stock | stock | 37 | 0 | 37 | 18 | 13.24 | 9.25 | 18.66 | 17.02 | 12.06 | 22.38 | 40.02 | 13.24 | 9.25 | 18.66 | 0.03 |
| ge20 | gt | P | T0 | ip | stock | carve | 37 | 0 | 37 | 18 | 14.01 | 10.51 | 19.86 | 17.66 | 12.84 | 23.03 | 40.02 | 14.01 | 10.51 | 19.86 |  |
| ge20 | gt | P | T0 | ip | stock | plane | 37 | 0 | 37 | 18 | 6.34 | 3.36 | 11.66 | 9.59 | 6.27 | 13.26 | 25.61 | -0.48 | -3.86 | 6.36 |  |
| ge20 | gt | P | T0 | v3b | stock | stock | 37 | 0 | 37 | 18 | 7.09 | 5.68 | 9.48 | 11.13 | 7.67 | 15.13 | 23.45 | 6.88 | 4.44 | 9.48 | 0.03 |
| ge20 | gt | P | T0 | v3b | stock | carve | 37 | 0 | 37 | 18 | 7.44 | 5.75 | 10.45 | 11.66 | 8.25 | 15.73 | 25.86 | 7.09 | 5.05 | 10.45 |  |
| ge20 | gt | P | T0 | v3b | stock | plane | 37 | 0 | 37 | 18 | 5.78 | 4.15 | 7.58 | 7.54 | 5.47 | 10.28 | 15.00 | -3.00 | -5.83 | 0.47 |  |
| ge20 | gt | P | T2 | ip | stock | stock | 37 | 0 | 37 | 18 | 8.54 | 4.29 | 10.68 | 9.96 | 7.47 | 12.66 | 22.41 | 3.14 | -1.18 | 7.65 | 0.00 |
| ge20 | gt | P | T2 | ip | stock | carve | 37 | 0 | 37 | 18 | 8.54 | 4.29 | 10.68 | 9.96 | 7.47 | 12.66 | 22.41 | 3.14 | -1.18 | 7.65 |  |
| ge20 | gt | P | T2 | ip | stock | plane | 37 | 0 | 37 | 18 | 5.96 | 5.70 | 10.79 | 9.37 | 6.88 | 12.04 | 21.01 | -3.42 | -5.59 | 2.58 |  |
| ge20 | gt | P | T2 | v3b | stock | stock | 37 | 0 | 37 | 18 | 7.28 | 4.93 | 11.23 | 9.89 | 7.57 | 12.85 | 23.07 | -3.61 | -5.73 | 1.77 | 0.00 |
| ge20 | gt | P | T2 | v3b | stock | carve | 37 | 0 | 37 | 18 | 7.28 | 4.93 | 11.23 | 9.89 | 7.57 | 12.85 | 23.07 | -3.61 | -5.73 | 1.77 |  |
| ge20 | gt | P | T2 | v3b | stock | plane | 37 | 0 | 37 | 18 | 6.15 | 4.27 | 9.08 | 7.92 | 6.22 | 9.95 | 14.34 | -4.27 | -6.41 | -1.58 |  |
| ge20 | gt | P | T6 | ip | stock | stock | 37 | 0 | 37 | 18 | 7.20 | 5.20 | 11.16 | 8.93 | 6.74 | 11.36 | 17.99 | -0.15 | -5.47 | 6.12 | 0.00 |
| ge20 | gt | P | T6 | ip | stock | carve | 37 | 0 | 37 | 18 | 7.20 | 5.20 | 11.16 | 8.93 | 6.74 | 11.36 | 17.99 | -0.15 | -5.47 | 6.12 |  |
| ge20 | gt | P | T6 | ip | stock | plane | 37 | 0 | 37 | 18 | 10.39 | 5.27 | 15.50 | 11.17 | 8.20 | 14.46 | 19.76 | -6.02 | -15.50 | -3.62 |  |
| ge20 | gt | P | T6 | v3b | stock | stock | 37 | 0 | 37 | 18 | 10.25 | 6.83 | 16.26 | 15.69 | 11.20 | 20.81 | 33.49 | -9.34 | -15.53 | -4.63 | 0.00 |
| ge20 | gt | P | T6 | v3b | stock | carve | 37 | 0 | 37 | 18 | 10.25 | 6.83 | 16.26 | 15.69 | 11.20 | 20.81 | 33.49 | -9.34 | -15.53 | -4.63 |  |
| ge20 | gt | P | T6 | v3b | stock | plane | 37 | 0 | 37 | 18 | 10.17 | 7.69 | 12.27 | 10.38 | 8.51 | 12.00 | 17.35 | -10.14 | -12.27 | -6.08 |  |
| ge20 | sam | B | T0 | ip | stock | stock | 37 | 0 | 37 | 18 | 15.30 | 10.57 | 21.49 | 20.40 | 14.67 | 26.55 | 43.78 | 12.69 | 10.03 | 19.32 | 0.03 |
| ge20 | sam | B | T0 | ip | stock | carve | 37 | 0 | 37 | 18 | 15.69 | 10.57 | 23.79 | 21.03 | 15.39 | 27.15 | 43.78 | 14.58 | 10.30 | 20.69 |  |
| ge20 | sam | B | T0 | ip | stock | plane | 37 | 0 | 37 | 18 | 7.78 | 3.36 | 12.81 | 12.67 | 8.29 | 17.72 | 31.64 | -0.16 | -5.20 | 7.78 |  |
| ge20 | sam | B | T0 | v3b | stock | stock | 37 | 0 | 37 | 18 | 12.59 | 8.53 | 17.07 | 17.39 | 12.76 | 22.37 | 45.80 | 10.58 | 7.65 | 15.36 | 0.03 |
| ge20 | sam | B | T0 | v3b | stock | carve | 37 | 0 | 37 | 18 | 13.19 | 9.33 | 17.27 | 18.04 | 13.56 | 22.94 | 45.80 | 10.63 | 8.16 | 16.92 |  |
| ge20 | sam | B | T0 | v3b | stock | plane | 37 | 0 | 37 | 18 | 4.82 | 2.81 | 7.55 | 10.75 | 6.51 | 15.91 | 32.37 | 0.65 | -2.26 | 5.97 |  |
| ge20 | sam | B | T2 | ip | stock | stock | 37 | 0 | 37 | 18 | 10.85 | 7.97 | 14.02 | 15.02 | 10.84 | 20.07 | 30.07 | 4.52 | -4.29 | 9.94 | 0.03 |
| ge20 | sam | B | T2 | ip | stock | carve | 37 | 0 | 37 | 18 | 10.85 | 7.97 | 14.02 | 15.58 | 11.09 | 20.80 | 38.33 | 4.52 | -4.29 | 9.94 |  |
| ge20 | sam | B | T2 | ip | stock | plane | 37 | 0 | 37 | 18 | 7.67 | 5.54 | 12.32 | 12.19 | 8.46 | 16.92 | 23.79 | -3.19 | -7.24 | 2.96 |  |
| ge20 | sam | B | T2 | v3b | stock | stock | 37 | 0 | 37 | 18 | 11.41 | 5.90 | 19.48 | 20.85 | 13.90 | 28.62 | 52.87 | 0.92 | -3.41 | 6.20 | 0.03 |
| ge20 | sam | B | T2 | v3b | stock | carve | 37 | 0 | 37 | 18 | 13.26 | 6.20 | 19.48 | 21.29 | 14.16 | 29.06 | 52.87 | 3.86 | -3.41 | 8.32 |  |
| ge20 | sam | B | T2 | v3b | stock | plane | 37 | 0 | 37 | 18 | 6.31 | 4.52 | 8.48 | 13.06 | 8.49 | 18.93 | 32.58 | -4.17 | -7.31 | 1.02 |  |
| ge20 | sam | B | T6 | ip | stock | stock | 37 | 0 | 37 | 18 | 8.63 | 5.91 | 12.13 | 17.25 | 10.18 | 25.46 | 67.62 | -2.49 | -7.87 | 2.52 | 0.16 |
| ge20 | sam | B | T6 | ip | stock | carve | 37 | 0 | 37 | 18 | 10.45 | 8.51 | 14.22 | 20.10 | 12.22 | 29.08 | 69.76 | -0.60 | -6.79 | 9.34 |  |
| ge20 | sam | B | T6 | ip | stock | plane | 37 | 0 | 37 | 18 | 12.81 | 7.76 | 18.25 | 20.69 | 13.27 | 28.93 | 72.47 | -12.50 | -18.25 | -2.24 |  |
| ge20 | sam | B | T6 | v3b | stock | stock | 37 | 0 | 37 | 18 | 21.36 | 9.02 | 29.55 | 25.31 | 18.32 | 33.19 | 51.15 | -4.73 | -23.26 | 0.99 | 0.16 |
| ge20 | sam | B | T6 | v3b | stock | carve | 37 | 0 | 37 | 18 | 22.13 | 13.44 | 29.55 | 27.28 | 20.16 | 35.20 | 51.15 | -1.76 | -23.26 | 9.22 |  |
| ge20 | sam | B | T6 | v3b | stock | plane | 37 | 0 | 37 | 18 | 8.85 | 7.37 | 12.52 | 16.29 | 11.13 | 21.96 | 43.79 | -6.22 | -10.20 | -1.92 |  |
| lt20 | gt | B | T0 | ip | stock | stock | 9 | 0 | 9 | 6 | 23.49 | 8.71 | 31.04 | 21.76 | 10.09 | 32.29 | 34.51 | 8.71 | -23.49 | 28.54 | 0.00 |
| lt20 | gt | B | T0 | ip | stock | carve | 9 | 0 | 9 | 6 | 23.49 | 8.71 | 31.04 | 21.76 | 10.09 | 32.29 | 34.51 | 8.71 | -23.49 | 28.54 |  |
| lt20 | gt | B | T0 | ip | stock | plane | 9 | 0 | 9 | 6 | 12.74 | 1.54 | 29.27 | 16.93 | 5.96 | 25.71 | 35.46 | -1.30 | -12.74 | 22.00 |  |
| lt20 | gt | B | T0 | v3b | stock | stock | 9 | 0 | 9 | 6 | 32.80 | 11.18 | 50.68 | 31.03 | 18.19 | 45.86 | 53.42 | -12.83 | -50.68 | 10.53 | 0.00 |
| lt20 | gt | B | T0 | v3b | stock | carve | 9 | 0 | 9 | 6 | 32.80 | 11.18 | 50.68 | 31.03 | 18.19 | 45.86 | 53.42 | -12.83 | -50.68 | 10.53 |  |
| lt20 | gt | B | T0 | v3b | stock | plane | 9 | 0 | 9 | 6 | 10.41 | 7.85 | 27.04 | 14.48 | 8.72 | 23.66 | 27.66 | -7.32 | -18.93 | 10.41 |  |
| lt20 | gt | B | T2 | ip | stock | stock | 9 | 0 | 9 | 6 | 23.87 | 6.85 | 37.02 | 24.30 | 13.57 | 31.51 | 39.56 | -0.25 | -23.87 | 30.98 | 0.00 |
| lt20 | gt | B | T2 | ip | stock | carve | 9 | 0 | 9 | 6 | 23.87 | 6.85 | 37.02 | 24.30 | 13.57 | 31.51 | 39.56 | -0.25 | -23.87 | 30.98 |  |
| lt20 | gt | B | T2 | ip | stock | plane | 9 | 0 | 9 | 6 | 11.09 | 2.94 | 27.47 | 15.55 | 5.65 | 23.46 | 32.93 | -0.16 | -10.00 | 23.70 |  |
| lt20 | gt | B | T2 | v3b | stock | stock | 9 | 0 | 9 | 6 | 60.16 | 16.24 | 78.92 | 51.09 | 18.60 | 67.63 | 79.11 | -60.16 | -78.92 | -16.24 | 0.00 |
| lt20 | gt | B | T2 | v3b | stock | carve | 9 | 0 | 9 | 6 | 60.16 | 16.24 | 78.92 | 51.09 | 18.60 | 67.63 | 79.11 | -60.16 | -78.92 | -16.24 |  |
| lt20 | gt | B | T2 | v3b | stock | plane | 9 | 0 | 9 | 6 | 11.55 | 8.17 | 23.90 | 13.55 | 9.34 | 21.33 | 24.66 | -7.10 | -23.90 | 9.86 |  |
| lt20 | gt | B | T6 | ip | stock | stock | 9 | 0 | 9 | 6 | 13.05 | 6.43 | 46.77 | 21.47 | 10.84 | 37.24 | 46.82 | -8.40 | -13.05 | 46.77 | 0.22 |
| lt20 | gt | B | T6 | ip | stock | carve | 9 | 0 | 9 | 6 | 26.95 | 10.11 | 46.77 | 26.81 | 17.65 | 46.35 | 46.82 | -8.40 | -13.05 | 46.77 |  |
| lt20 | gt | B | T6 | ip | stock | plane | 9 | 0 | 9 | 6 | 12.10 | 3.16 | 14.31 | 13.95 | 7.10 | 17.67 | 30.80 | -1.86 | -7.18 | 13.84 |  |
| lt20 | gt | B | T6 | v3b | stock | stock | 9 | 0 | 9 | 6 | 16.65 | 7.45 | 48.43 | 25.95 | 9.43 | 51.80 | 48.66 | -13.59 | -48.43 | 4.32 | 0.33 |
| lt20 | gt | B | T6 | v3b | stock | carve | 9 | 0 | 9 | 6 | 27.48 | 8.72 | 58.74 | 29.22 | 13.72 | 54.46 | 48.66 | -7.02 | -40.01 | 16.65 |  |
| lt20 | gt | B | T6 | v3b | stock | plane | 9 | 0 | 9 | 6 | 13.59 | 5.98 | 42.01 | 18.90 | 8.33 | 41.00 | 35.58 | 0.77 | -42.01 | 7.88 |  |
| lt20 | gt | NP | T0 | ip | stock | stock | 9 | 0 | 9 | 6 | 5.39 | 1.97 | 24.04 | 10.47 | 2.56 | 19.03 | 26.50 | -1.97 | -5.39 | 24.04 | 0.00 |
| lt20 | gt | NP | T0 | ip | stock | carve | 9 | 0 | 9 | 6 | 5.39 | 1.97 | 24.04 | 10.47 | 2.56 | 19.03 | 26.50 | -1.97 | -5.39 | 24.04 |  |
| lt20 | gt | NP | T0 | ip | stock | plane | 9 | 0 | 9 | 6 | 7.23 | 1.95 | 22.59 | 13.80 | 3.34 | 29.36 | 29.54 | 7.23 | -1.26 | 22.59 |  |
| lt20 | gt | NP | T0 | v3b | stock | stock | 9 | 0 | 9 | 6 | 5.39 | 1.97 | 24.04 | 10.47 | 2.56 | 19.03 | 26.50 | -1.97 | -5.39 | 24.04 | 0.00 |
| lt20 | gt | NP | T0 | v3b | stock | carve | 9 | 0 | 9 | 6 | 5.39 | 1.97 | 24.04 | 10.47 | 2.56 | 19.03 | 26.50 | -1.97 | -5.39 | 24.04 |  |
| lt20 | gt | NP | T0 | v3b | stock | plane | 9 | 0 | 9 | 6 | 7.23 | 1.95 | 22.59 | 13.80 | 3.34 | 29.36 | 29.54 | 7.23 | -1.26 | 22.59 |  |
| lt20 | gt | NP | T2 | ip | stock | stock | 9 | 0 | 9 | 6 | 18.76 | 4.21 | 23.71 | 15.56 | 5.75 | 20.53 | 23.73 | -18.76 | -23.71 | -4.21 | 0.00 |
| lt20 | gt | NP | T2 | ip | stock | carve | 9 | 0 | 9 | 6 | 18.76 | 4.21 | 23.71 | 15.56 | 5.75 | 20.53 | 23.73 | -18.76 | -23.71 | -4.21 |  |
| lt20 | gt | NP | T2 | ip | stock | plane | 9 | 0 | 9 | 6 | 4.91 | 2.96 | 21.95 | 13.14 | 3.61 | 27.72 | 28.82 | 4.91 | -2.94 | 21.95 |  |
| lt20 | gt | NP | T2 | v3b | stock | stock | 9 | 0 | 9 | 6 | 18.76 | 4.21 | 23.71 | 15.56 | 5.75 | 20.53 | 23.73 | -18.76 | -23.71 | -4.21 | 0.00 |
| lt20 | gt | NP | T2 | v3b | stock | carve | 9 | 0 | 9 | 6 | 18.76 | 4.21 | 23.71 | 15.56 | 5.75 | 20.53 | 23.73 | -18.76 | -23.71 | -4.21 |  |
| lt20 | gt | NP | T2 | v3b | stock | plane | 9 | 0 | 9 | 6 | 4.91 | 2.96 | 21.95 | 13.14 | 3.61 | 27.72 | 28.82 | 4.91 | -2.94 | 21.95 |  |
| lt20 | gt | NP | T6 | ip | stock | stock | 9 | 0 | 9 | 6 | 20.44 | 6.60 | 26.12 | 17.70 | 7.21 | 23.24 | 26.19 | -20.44 | -26.12 | -6.60 | 0.00 |
| lt20 | gt | NP | T6 | ip | stock | carve | 9 | 0 | 9 | 6 | 20.44 | 6.60 | 26.12 | 17.70 | 7.21 | 23.24 | 26.19 | -20.44 | -26.12 | -6.60 |  |
| lt20 | gt | NP | T6 | ip | stock | plane | 9 | 0 | 9 | 6 | 9.45 | 2.79 | 17.01 | 15.63 | 3.49 | 31.03 | 27.94 | 9.45 | -4.19 | 17.01 |  |
| lt20 | gt | NP | T6 | v3b | stock | stock | 9 | 0 | 9 | 6 | 20.44 | 6.60 | 26.12 | 17.70 | 7.21 | 23.24 | 26.19 | -20.44 | -26.12 | -6.60 | 0.00 |
| lt20 | gt | NP | T6 | v3b | stock | carve | 9 | 0 | 9 | 6 | 20.44 | 6.60 | 26.12 | 17.70 | 7.21 | 23.24 | 26.19 | -20.44 | -26.12 | -6.60 |  |
| lt20 | gt | NP | T6 | v3b | stock | plane | 9 | 0 | 9 | 6 | 9.45 | 2.79 | 17.01 | 15.63 | 3.49 | 31.03 | 27.94 | 9.45 | -4.19 | 17.01 |  |
| lt20 | gt | P | T0 | ip | stock | stock | 9 | 0 | 9 | 6 | 10.04 | 5.04 | 35.61 | 16.00 | 6.64 | 29.85 | 36.45 | 9.03 | 2.23 | 35.61 | 0.00 |
| lt20 | gt | P | T0 | ip | stock | carve | 9 | 0 | 9 | 6 | 10.04 | 5.04 | 35.61 | 16.00 | 6.64 | 29.85 | 36.45 | 9.03 | 2.23 | 35.61 |  |
| lt20 | gt | P | T0 | ip | stock | plane | 9 | 0 | 9 | 6 | 14.17 | 1.83 | 24.81 | 15.26 | 6.73 | 21.51 | 28.57 | 9.23 | -1.33 | 23.42 |  |
| lt20 | gt | P | T0 | v3b | stock | stock | 9 | 0 | 9 | 6 | 17.57 | 8.21 | 49.83 | 28.22 | 14.89 | 42.19 | 54.95 | -17.54 | -49.83 | 0.01 | 0.00 |
| lt20 | gt | P | T0 | v3b | stock | carve | 9 | 0 | 9 | 6 | 17.57 | 8.21 | 49.83 | 28.22 | 14.89 | 42.19 | 54.95 | -17.54 | -49.83 | 0.01 |  |
| lt20 | gt | P | T0 | v3b | stock | plane | 9 | 0 | 9 | 6 | 5.41 | 0.74 | 19.85 | 10.20 | 4.78 | 17.67 | 22.57 | -0.17 | -18.77 | 5.41 |  |
| lt20 | gt | P | T2 | ip | stock | stock | 9 | 0 | 9 | 6 | 12.24 | 3.60 | 18.05 | 13.73 | 6.90 | 17.53 | 24.79 | -2.42 | -12.24 | 15.88 | 0.00 |
| lt20 | gt | P | T2 | ip | stock | carve | 9 | 0 | 9 | 6 | 12.24 | 3.60 | 18.05 | 13.73 | 6.90 | 17.53 | 24.79 | -2.42 | -12.24 | 15.88 |  |
| lt20 | gt | P | T2 | ip | stock | plane | 9 | 0 | 9 | 6 | 12.81 | 7.61 | 19.33 | 14.96 | 7.22 | 19.81 | 23.88 | 11.55 | -3.94 | 18.03 |  |
| lt20 | gt | P | T2 | v3b | stock | stock | 9 | 0 | 9 | 6 | 60.85 | 24.38 | 78.06 | 53.92 | 35.65 | 74.84 | 78.68 | -60.85 | -78.06 | -24.38 | 0.00 |
| lt20 | gt | P | T2 | v3b | stock | carve | 9 | 0 | 9 | 6 | 60.85 | 24.38 | 78.06 | 53.92 | 35.65 | 74.84 | 78.68 | -60.85 | -78.06 | -24.38 |  |
| lt20 | gt | P | T2 | v3b | stock | plane | 9 | 0 | 9 | 6 | 7.82 | 4.94 | 22.65 | 11.75 | 7.15 | 20.59 | 23.83 | -4.57 | -22.65 | 7.51 |  |
| lt20 | gt | P | T6 | ip | stock | stock | 9 | 0 | 9 | 6 | 20.40 | 7.78 | 38.48 | 24.91 | 9.11 | 33.82 | 42.84 | -20.40 | -38.48 | 13.23 | 0.00 |
| lt20 | gt | P | T6 | ip | stock | carve | 9 | 0 | 9 | 6 | 20.40 | 7.78 | 38.48 | 24.91 | 9.11 | 33.82 | 42.84 | -20.40 | -38.48 | 13.23 |  |
| lt20 | gt | P | T6 | ip | stock | plane | 9 | 0 | 9 | 6 | 11.39 | 6.47 | 16.12 | 12.67 | 8.55 | 16.43 | 22.09 | -6.47 | -16.12 | 11.39 |  |
| lt20 | gt | P | T6 | v3b | stock | stock | 9 | 0 | 9 | 6 | 48.80 | 27.47 | 86.80 | 49.22 | 32.58 | 69.80 | 87.20 | -48.80 | -86.80 | -27.47 | 0.00 |
| lt20 | gt | P | T6 | v3b | stock | carve | 9 | 0 | 9 | 6 | 48.80 | 27.47 | 86.80 | 49.22 | 32.58 | 69.80 | 87.20 | -48.80 | -86.80 | -27.47 |  |
| lt20 | gt | P | T6 | v3b | stock | plane | 9 | 0 | 9 | 6 | 8.33 | 3.68 | 25.10 | 11.46 | 6.07 | 18.64 | 25.69 | 2.73 | -16.44 | 4.62 |  |
| lt20 | sam | B | T0 | ip | stock | stock | 9 | 0 | 9 | 6 | 26.44 | 5.41 | 33.90 | 23.63 | 13.62 | 33.90 | 33.97 | 5.41 | -26.44 | 33.90 | 0.00 |
| lt20 | sam | B | T0 | ip | stock | carve | 9 | 0 | 9 | 6 | 26.44 | 5.41 | 33.90 | 23.63 | 13.62 | 33.90 | 33.97 | 5.41 | -26.44 | 33.90 |  |
| lt20 | sam | B | T0 | ip | stock | plane | 9 | 0 | 9 | 6 | 12.76 | 2.10 | 27.35 | 15.78 | 4.35 | 25.13 | 34.58 | -1.22 | -11.25 | 20.95 |  |
| lt20 | sam | B | T0 | v3b | stock | stock | 9 | 0 | 9 | 6 | 29.54 | 14.59 | 47.03 | 30.63 | 20.07 | 43.56 | 52.25 | -13.10 | -37.97 | 22.24 | 0.00 |
| lt20 | sam | B | T0 | v3b | stock | carve | 9 | 0 | 9 | 6 | 29.54 | 14.59 | 47.03 | 30.63 | 20.07 | 43.56 | 52.25 | -13.10 | -37.97 | 22.24 |  |
| lt20 | sam | B | T0 | v3b | stock | plane | 9 | 0 | 9 | 6 | 11.83 | 4.13 | 25.18 | 14.72 | 8.37 | 22.23 | 25.92 | -1.79 | -15.81 | 25.18 |  |
| lt20 | sam | B | T2 | ip | stock | stock | 9 | 0 | 9 | 6 | 28.85 | 15.07 | 37.55 | 29.26 | 15.07 | 37.59 | 45.95 | -1.53 | -33.84 | 28.60 | 0.00 |
| lt20 | sam | B | T2 | ip | stock | carve | 9 | 0 | 9 | 6 | 28.85 | 15.07 | 37.55 | 29.26 | 15.07 | 37.59 | 45.95 | -1.53 | -33.84 | 28.60 |  |
| lt20 | sam | B | T2 | ip | stock | plane | 9 | 0 | 9 | 6 | 10.58 | 2.96 | 26.73 | 15.49 | 5.30 | 23.74 | 32.11 | -2.96 | -10.58 | 23.74 |  |
| lt20 | sam | B | T2 | v3b | stock | stock | 9 | 0 | 9 | 6 | 62.85 | 19.50 | 65.39 | 46.41 | 24.58 | 62.41 | 69.64 | -62.85 | -65.39 | -19.50 | 0.00 |
| lt20 | sam | B | T2 | v3b | stock | carve | 9 | 0 | 9 | 6 | 62.85 | 19.50 | 65.39 | 46.41 | 24.58 | 62.41 | 69.64 | -62.85 | -65.39 | -19.50 |  |
| lt20 | sam | B | T2 | v3b | stock | plane | 9 | 0 | 9 | 6 | 13.68 | 7.02 | 23.31 | 14.04 | 9.66 | 21.77 | 24.82 | -7.02 | -21.42 | 8.50 |  |
| lt20 | sam | B | T6 | ip | stock | stock | 9 | 0 | 9 | 6 | 37.64 | 10.20 | 48.27 | 30.32 | 15.60 | 42.94 | 49.41 | -16.96 | -37.64 | 48.27 | 0.22 |
| lt20 | sam | B | T6 | ip | stock | carve | 9 | 0 | 9 | 6 | 40.27 | 17.47 | 49.37 | 34.37 | 24.98 | 48.27 | 49.41 | -16.96 | -29.52 | 49.37 |  |
| lt20 | sam | B | T6 | ip | stock | plane | 9 | 0 | 9 | 6 | 14.16 | 5.71 | 30.42 | 18.98 | 7.48 | 25.70 | 39.33 | -8.57 | -30.42 | 14.16 |  |
| lt20 | sam | B | T6 | v3b | stock | stock | 9 | 0 | 9 | 6 | 15.93 | 7.60 | 52.66 | 27.32 | 9.23 | 56.09 | 52.52 | -14.00 | -51.70 | 3.52 | 0.33 |
| lt20 | sam | B | T6 | v3b | stock | carve | 9 | 0 | 9 | 6 | 23.72 | 7.60 | 66.35 | 30.12 | 10.26 | 58.98 | 53.36 | -7.13 | -43.30 | 10.32 |  |
| lt20 | sam | B | T6 | v3b | stock | plane | 9 | 0 | 9 | 6 | 14.00 | 7.43 | 45.60 | 20.69 | 8.40 | 44.44 | 41.54 | -1.02 | -42.11 | 15.93 |  |
| stratum:bread_egg | gt | B | T0 | ip | stock | stock | 3 | 0 | 3 | 1 | 7.25 | 7.25 | 7.25 | 10.20 | 10.20 | 10.20 | 14.72 | 7.25 | 7.25 | 7.25 | 0.00 |
| stratum:bread_egg | gt | B | T0 | ip | stock | carve | 3 | 0 | 3 | 1 | 7.25 | 7.25 | 7.25 | 10.20 | 10.20 | 10.20 | 14.72 | 7.25 | 7.25 | 7.25 |  |
| stratum:bread_egg | gt | B | T0 | ip | stock | plane | 3 | 0 | 3 | 1 | 2.22 | 2.22 | 2.22 | 1.86 | 1.86 | 1.86 | 2.50 | 0.79 | 0.79 | 0.79 |  |
| stratum:bread_egg | gt | B | T0 | v3b | stock | stock | 3 | 0 | 3 | 1 | 3.70 | 3.70 | 3.70 | 8.35 | 8.35 | 8.35 | 15.23 | 3.70 | 3.70 | 3.70 | 0.00 |
| stratum:bread_egg | gt | B | T0 | v3b | stock | carve | 3 | 0 | 3 | 1 | 3.70 | 3.70 | 3.70 | 8.35 | 8.35 | 8.35 | 15.23 | 3.70 | 3.70 | 3.70 |  |
| stratum:bread_egg | gt | B | T0 | v3b | stock | plane | 3 | 0 | 3 | 1 | 3.03 | 3.03 | 3.03 | 3.32 | 3.32 | 3.32 | 3.89 | -3.03 | -3.03 | -3.03 |  |
| stratum:bread_egg | gt | B | T2 | ip | stock | stock | 3 | 0 | 3 | 1 | 4.40 | 4.40 | 4.40 | 5.81 | 5.81 | 5.81 | 7.80 | 4.40 | 4.40 | 4.40 | 0.00 |
| stratum:bread_egg | gt | B | T2 | ip | stock | carve | 3 | 0 | 3 | 1 | 4.40 | 4.40 | 4.40 | 5.81 | 5.81 | 5.81 | 7.80 | 4.40 | 4.40 | 4.40 |  |
| stratum:bread_egg | gt | B | T2 | ip | stock | plane | 3 | 0 | 3 | 1 | 3.63 | 3.63 | 3.63 | 2.90 | 2.90 | 2.90 | 4.26 | -0.63 | -0.63 | -0.63 |  |
| stratum:bread_egg | gt | B | T2 | v3b | stock | stock | 3 | 0 | 3 | 1 | 13.49 | 13.49 | 13.49 | 10.84 | 10.84 | 10.84 | 14.11 | 4.75 | 4.75 | 4.75 | 0.00 |
| stratum:bread_egg | gt | B | T2 | v3b | stock | carve | 3 | 0 | 3 | 1 | 13.49 | 13.49 | 13.49 | 10.84 | 10.84 | 10.84 | 14.11 | 4.75 | 4.75 | 4.75 |  |
| stratum:bread_egg | gt | B | T2 | v3b | stock | plane | 3 | 0 | 3 | 1 | 5.21 | 5.21 | 5.21 | 6.71 | 6.71 | 6.71 | 10.58 | -2.99 | -2.99 | -2.99 |  |
| stratum:bread_egg | gt | B | T6 | ip | stock | stock | 3 | 0 | 3 | 1 | 7.25 | 7.25 | 7.25 | 7.91 | 7.91 | 7.91 | 9.25 | 7.25 | 7.25 | 7.25 | 0.00 |
| stratum:bread_egg | gt | B | T6 | ip | stock | carve | 3 | 0 | 3 | 1 | 7.25 | 7.25 | 7.25 | 7.91 | 7.91 | 7.91 | 9.25 | 7.25 | 7.25 | 7.25 |  |
| stratum:bread_egg | gt | B | T6 | ip | stock | plane | 3 | 0 | 3 | 1 | 2.38 | 2.38 | 2.38 | 1.71 | 1.71 | 1.71 | 2.58 | -0.11 | -0.11 | -0.11 |  |
| stratum:bread_egg | gt | B | T6 | v3b | stock | stock | 3 | 0 | 3 | 1 | 11.07 | 11.07 | 11.07 | 15.89 | 15.89 | 15.89 | 24.52 | -8.72 | -8.72 | -8.72 | 0.00 |
| stratum:bread_egg | gt | B | T6 | v3b | stock | carve | 3 | 0 | 3 | 1 | 11.07 | 11.07 | 11.07 | 15.89 | 15.89 | 15.89 | 24.52 | -8.72 | -8.72 | -8.72 |  |
| stratum:bread_egg | gt | B | T6 | v3b | stock | plane | 3 | 0 | 3 | 1 | 5.97 | 5.97 | 5.97 | 7.04 | 7.04 | 7.04 | 12.69 | -5.97 | -5.97 | -5.97 |  |
| stratum:bread_egg | gt | NP | T0 | ip | stock | stock | 3 | 0 | 3 | 1 | 11.86 | 11.86 | 11.86 | 11.12 | 11.12 | 11.12 | 11.96 | 11.86 | 11.86 | 11.86 | 0.00 |
| stratum:bread_egg | gt | NP | T0 | ip | stock | carve | 3 | 0 | 3 | 1 | 11.86 | 11.86 | 11.86 | 11.12 | 11.12 | 11.12 | 11.96 | 11.86 | 11.86 | 11.86 |  |
| stratum:bread_egg | gt | NP | T0 | ip | stock | plane | 3 | 0 | 3 | 1 | 2.71 | 2.71 | 2.71 | 2.33 | 2.33 | 2.33 | 2.72 | 1.55 | 1.55 | 1.55 |  |
| stratum:bread_egg | gt | NP | T0 | v3b | stock | stock | 3 | 0 | 3 | 1 | 11.86 | 11.86 | 11.86 | 11.12 | 11.12 | 11.12 | 11.96 | 11.86 | 11.86 | 11.86 | 0.00 |
| stratum:bread_egg | gt | NP | T0 | v3b | stock | carve | 3 | 0 | 3 | 1 | 11.86 | 11.86 | 11.86 | 11.12 | 11.12 | 11.12 | 11.96 | 11.86 | 11.86 | 11.86 |  |
| stratum:bread_egg | gt | NP | T0 | v3b | stock | plane | 3 | 0 | 3 | 1 | 2.71 | 2.71 | 2.71 | 2.33 | 2.33 | 2.33 | 2.72 | 1.55 | 1.55 | 1.55 |  |
| stratum:bread_egg | gt | NP | T2 | ip | stock | stock | 3 | 0 | 3 | 1 | 5.49 | 5.49 | 5.49 | 5.88 | 5.88 | 5.88 | 6.77 | 5.49 | 5.49 | 5.49 | 0.00 |
| stratum:bread_egg | gt | NP | T2 | ip | stock | carve | 3 | 0 | 3 | 1 | 5.49 | 5.49 | 5.49 | 5.88 | 5.88 | 5.88 | 6.77 | 5.49 | 5.49 | 5.49 |  |
| stratum:bread_egg | gt | NP | T2 | ip | stock | plane | 3 | 0 | 3 | 1 | 1.82 | 1.82 | 1.82 | 1.77 | 1.77 | 1.77 | 2.27 | 1.82 | 1.82 | 1.82 |  |
| stratum:bread_egg | gt | NP | T2 | v3b | stock | stock | 3 | 0 | 3 | 1 | 5.49 | 5.49 | 5.49 | 5.88 | 5.88 | 5.88 | 6.77 | 5.49 | 5.49 | 5.49 | 0.00 |
| stratum:bread_egg | gt | NP | T2 | v3b | stock | carve | 3 | 0 | 3 | 1 | 5.49 | 5.49 | 5.49 | 5.88 | 5.88 | 5.88 | 6.77 | 5.49 | 5.49 | 5.49 |  |
| stratum:bread_egg | gt | NP | T2 | v3b | stock | plane | 3 | 0 | 3 | 1 | 1.82 | 1.82 | 1.82 | 1.77 | 1.77 | 1.77 | 2.27 | 1.82 | 1.82 | 1.82 |  |
| stratum:bread_egg | gt | NP | T6 | ip | stock | stock | 3 | 0 | 3 | 1 | 5.46 | 5.46 | 5.46 | 6.44 | 6.44 | 6.44 | 8.27 | 5.46 | 5.46 | 5.46 | 0.00 |
| stratum:bread_egg | gt | NP | T6 | ip | stock | carve | 3 | 0 | 3 | 1 | 5.46 | 5.46 | 5.46 | 6.44 | 6.44 | 6.44 | 8.27 | 5.46 | 5.46 | 5.46 |  |
| stratum:bread_egg | gt | NP | T6 | ip | stock | plane | 3 | 0 | 3 | 1 | 2.03 | 2.03 | 2.03 | 1.87 | 1.87 | 1.87 | 3.02 | 2.03 | 2.03 | 2.03 |  |
| stratum:bread_egg | gt | NP | T6 | v3b | stock | stock | 3 | 0 | 3 | 1 | 5.46 | 5.46 | 5.46 | 6.44 | 6.44 | 6.44 | 8.27 | 5.46 | 5.46 | 5.46 | 0.00 |
| stratum:bread_egg | gt | NP | T6 | v3b | stock | carve | 3 | 0 | 3 | 1 | 5.46 | 5.46 | 5.46 | 6.44 | 6.44 | 6.44 | 8.27 | 5.46 | 5.46 | 5.46 |  |
| stratum:bread_egg | gt | NP | T6 | v3b | stock | plane | 3 | 0 | 3 | 1 | 2.03 | 2.03 | 2.03 | 1.87 | 1.87 | 1.87 | 3.02 | 2.03 | 2.03 | 2.03 |  |
| stratum:bread_egg | gt | P | T0 | ip | stock | stock | 3 | 0 | 3 | 1 | 6.19 | 6.19 | 6.19 | 8.74 | 8.74 | 8.74 | 12.44 | 6.19 | 6.19 | 6.19 | 0.00 |
| stratum:bread_egg | gt | P | T0 | ip | stock | carve | 3 | 0 | 3 | 1 | 6.19 | 6.19 | 6.19 | 8.74 | 8.74 | 8.74 | 12.44 | 6.19 | 6.19 | 6.19 |  |
| stratum:bread_egg | gt | P | T0 | ip | stock | plane | 3 | 0 | 3 | 1 | 0.48 | 0.48 | 0.48 | 1.49 | 1.49 | 1.49 | 3.18 | -0.48 | -0.48 | -0.48 |  |
| stratum:bread_egg | gt | P | T0 | v3b | stock | stock | 3 | 0 | 3 | 1 | 7.09 | 7.09 | 7.09 | 8.11 | 8.11 | 8.11 | 11.66 | 7.09 | 7.09 | 7.09 | 0.00 |
| stratum:bread_egg | gt | P | T0 | v3b | stock | carve | 3 | 0 | 3 | 1 | 7.09 | 7.09 | 7.09 | 8.11 | 8.11 | 8.11 | 11.66 | 7.09 | 7.09 | 7.09 |  |
| stratum:bread_egg | gt | P | T0 | v3b | stock | plane | 3 | 0 | 3 | 1 | 2.15 | 2.15 | 2.15 | 2.85 | 2.85 | 2.85 | 4.03 | -2.15 | -2.15 | -2.15 |  |
| stratum:bread_egg | gt | P | T2 | ip | stock | stock | 3 | 0 | 3 | 1 | 4.42 | 4.42 | 4.42 | 5.15 | 5.15 | 5.15 | 8.27 | 4.42 | 4.42 | 4.42 | 0.00 |
| stratum:bread_egg | gt | P | T2 | ip | stock | carve | 3 | 0 | 3 | 1 | 4.42 | 4.42 | 4.42 | 5.15 | 5.15 | 5.15 | 8.27 | 4.42 | 4.42 | 4.42 |  |
| stratum:bread_egg | gt | P | T2 | ip | stock | plane | 3 | 0 | 3 | 1 | 2.58 | 2.58 | 2.58 | 3.35 | 3.35 | 3.35 | 5.28 | -1.53 | -1.53 | -1.53 |  |
| stratum:bread_egg | gt | P | T2 | v3b | stock | stock | 3 | 0 | 3 | 1 | 12.95 | 12.95 | 12.95 | 10.00 | 10.00 | 10.00 | 14.42 | -2.28 | -2.28 | -2.28 | 0.00 |
| stratum:bread_egg | gt | P | T2 | v3b | stock | carve | 3 | 0 | 3 | 1 | 12.95 | 12.95 | 12.95 | 10.00 | 10.00 | 10.00 | 14.42 | -2.28 | -2.28 | -2.28 |  |
| stratum:bread_egg | gt | P | T2 | v3b | stock | plane | 3 | 0 | 3 | 1 | 6.41 | 6.41 | 6.41 | 8.46 | 8.46 | 8.46 | 13.62 | -6.41 | -6.41 | -6.41 |  |
| stratum:bread_egg | gt | P | T6 | ip | stock | stock | 3 | 0 | 3 | 1 | 5.52 | 5.52 | 5.52 | 4.49 | 4.49 | 4.49 | 6.47 | 5.52 | 5.52 | 5.52 | 0.00 |
| stratum:bread_egg | gt | P | T6 | ip | stock | carve | 3 | 0 | 3 | 1 | 5.52 | 5.52 | 5.52 | 4.49 | 4.49 | 4.49 | 6.47 | 5.52 | 5.52 | 5.52 |  |
| stratum:bread_egg | gt | P | T6 | ip | stock | plane | 3 | 0 | 3 | 1 | 4.61 | 4.61 | 4.61 | 3.64 | 3.64 | 3.64 | 5.74 | -4.61 | -4.61 | -4.61 |  |
| stratum:bread_egg | gt | P | T6 | v3b | stock | stock | 3 | 0 | 3 | 1 | 15.31 | 15.31 | 15.31 | 22.20 | 22.20 | 22.20 | 39.77 | -15.31 | -15.31 | -15.31 | 0.00 |
| stratum:bread_egg | gt | P | T6 | v3b | stock | carve | 3 | 0 | 3 | 1 | 15.31 | 15.31 | 15.31 | 22.20 | 22.20 | 22.20 | 39.77 | -15.31 | -15.31 | -15.31 |  |
| stratum:bread_egg | gt | P | T6 | v3b | stock | plane | 3 | 0 | 3 | 1 | 12.38 | 12.38 | 12.38 | 13.12 | 13.12 | 13.12 | 23.78 | -12.38 | -12.38 | -12.38 |  |
| stratum:bread_egg | sam | B | T0 | ip | stock | stock | 3 | 0 | 3 | 1 | 6.67 | 6.67 | 6.67 | 8.80 | 8.80 | 8.80 | 13.57 | 6.67 | 6.67 | 6.67 | 0.00 |
| stratum:bread_egg | sam | B | T0 | ip | stock | carve | 3 | 0 | 3 | 1 | 6.67 | 6.67 | 6.67 | 8.80 | 8.80 | 8.80 | 13.57 | 6.67 | 6.67 | 6.67 |  |
| stratum:bread_egg | sam | B | T0 | ip | stock | plane | 3 | 0 | 3 | 1 | 0.23 | 0.23 | 0.23 | 0.95 | 0.95 | 0.95 | 2.01 | -0.16 | -0.16 | -0.16 |  |
| stratum:bread_egg | sam | B | T0 | v3b | stock | stock | 3 | 0 | 3 | 1 | 7.36 | 7.36 | 7.36 | 9.27 | 9.27 | 9.27 | 15.16 | 7.36 | 7.36 | 7.36 | 0.00 |
| stratum:bread_egg | sam | B | T0 | v3b | stock | carve | 3 | 0 | 3 | 1 | 7.36 | 7.36 | 7.36 | 9.27 | 9.27 | 9.27 | 15.16 | 7.36 | 7.36 | 7.36 |  |
| stratum:bread_egg | sam | B | T0 | v3b | stock | plane | 3 | 0 | 3 | 1 | 1.44 | 1.44 | 1.44 | 2.16 | 2.16 | 2.16 | 4.19 | 0.15 | 0.15 | 0.15 |  |
| stratum:bread_egg | sam | B | T2 | ip | stock | stock | 3 | 0 | 3 | 1 | 3.86 | 3.86 | 3.86 | 4.55 | 4.55 | 4.55 | 7.26 | 3.86 | 3.86 | 3.86 | 0.00 |
| stratum:bread_egg | sam | B | T2 | ip | stock | carve | 3 | 0 | 3 | 1 | 3.86 | 3.86 | 3.86 | 4.55 | 4.55 | 4.55 | 7.26 | 3.86 | 3.86 | 3.86 |  |
| stratum:bread_egg | sam | B | T2 | ip | stock | plane | 3 | 0 | 3 | 1 | 3.19 | 3.19 | 3.19 | 2.90 | 2.90 | 2.90 | 3.99 | -1.31 | -1.31 | -1.31 |  |
| stratum:bread_egg | sam | B | T2 | v3b | stock | stock | 3 | 0 | 3 | 1 | 7.78 | 7.78 | 7.78 | 8.00 | 8.00 | 8.00 | 10.69 | 4.82 | 4.82 | 4.82 | 0.00 |
| stratum:bread_egg | sam | B | T2 | v3b | stock | carve | 3 | 0 | 3 | 1 | 7.78 | 7.78 | 7.78 | 8.00 | 8.00 | 8.00 | 10.69 | 4.82 | 4.82 | 4.82 |  |
| stratum:bread_egg | sam | B | T2 | v3b | stock | plane | 3 | 0 | 3 | 1 | 4.52 | 4.52 | 4.52 | 5.02 | 5.02 | 5.02 | 6.95 | -2.98 | -2.98 | -2.98 |  |
| stratum:bread_egg | sam | B | T6 | ip | stock | stock | 3 | 0 | 3 | 1 | 5.91 | 5.91 | 5.91 | 7.01 | 7.01 | 7.01 | 8.64 | 5.91 | 5.91 | 5.91 | 0.00 |
| stratum:bread_egg | sam | B | T6 | ip | stock | carve | 3 | 0 | 3 | 1 | 5.91 | 5.91 | 5.91 | 7.01 | 7.01 | 7.01 | 8.64 | 5.91 | 5.91 | 5.91 |  |
| stratum:bread_egg | sam | B | T6 | ip | stock | plane | 3 | 0 | 3 | 1 | 1.06 | 1.06 | 1.06 | 1.30 | 1.30 | 1.30 | 1.87 | -0.77 | -0.77 | -0.77 |  |
| stratum:bread_egg | sam | B | T6 | v3b | stock | stock | 3 | 0 | 3 | 1 | 22.20 | 22.20 | 22.20 | 18.76 | 18.76 | 18.76 | 26.37 | -6.68 | -6.68 | -6.68 | 0.00 |
| stratum:bread_egg | sam | B | T6 | v3b | stock | carve | 3 | 0 | 3 | 1 | 22.20 | 22.20 | 22.20 | 18.76 | 18.76 | 18.76 | 26.37 | -6.68 | -6.68 | -6.68 |  |
| stratum:bread_egg | sam | B | T6 | v3b | stock | plane | 3 | 0 | 3 | 1 | 8.65 | 8.65 | 8.65 | 8.77 | 8.77 | 8.77 | 11.88 | -4.97 | -4.97 | -4.97 |  |
| stratum:meat_seafood | gt | B | T0 | ip | stock | stock | 10 | 0 | 10 | 4 | 25.76 | 12.92 | 46.55 | 28.20 | 15.54 | 41.96 | 46.83 | 25.76 | 12.92 | 46.55 | 0.00 |
| stratum:meat_seafood | gt | B | T0 | ip | stock | carve | 10 | 0 | 10 | 4 | 25.76 | 12.92 | 46.55 | 28.20 | 15.54 | 41.96 | 46.83 | 25.76 | 12.92 | 46.55 |  |
| stratum:meat_seafood | gt | B | T0 | ip | stock | plane | 10 | 0 | 10 | 4 | 11.33 | 4.44 | 33.99 | 15.00 | 5.52 | 27.76 | 29.62 | 11.33 | 3.18 | 33.99 |  |
| stratum:meat_seafood | gt | B | T0 | v3b | stock | stock | 10 | 0 | 10 | 4 | 14.37 | 11.28 | 50.80 | 23.77 | 10.05 | 42.28 | 49.82 | 14.37 | 11.28 | 50.80 | 0.00 |
| stratum:meat_seafood | gt | B | T0 | v3b | stock | carve | 10 | 0 | 10 | 4 | 14.37 | 11.28 | 50.80 | 23.77 | 10.05 | 42.28 | 49.82 | 14.37 | 11.28 | 50.80 |  |
| stratum:meat_seafood | gt | B | T0 | v3b | stock | plane | 10 | 0 | 10 | 4 | 7.43 | 1.99 | 39.26 | 13.84 | 2.86 | 31.23 | 34.47 | 7.43 | -1.30 | 39.26 |  |
| stratum:meat_seafood | gt | B | T2 | ip | stock | stock | 10 | 0 | 10 | 4 | 17.84 | 13.40 | 30.84 | 17.86 | 12.57 | 28.14 | 27.00 | 17.84 | 13.40 | 30.84 | 0.10 |
| stratum:meat_seafood | gt | B | T2 | ip | stock | carve | 10 | 0 | 10 | 4 | 17.84 | 13.40 | 30.84 | 19.95 | 12.57 | 30.70 | 32.51 | 17.84 | 13.40 | 30.84 |  |
| stratum:meat_seafood | gt | B | T2 | ip | stock | plane | 10 | 0 | 10 | 4 | 10.30 | 1.27 | 28.02 | 12.10 | 3.47 | 23.03 | 26.72 | 10.30 | 1.27 | 28.02 |  |
| stratum:meat_seafood | gt | B | T2 | v3b | stock | stock | 10 | 0 | 10 | 4 | 7.43 | 3.34 | 24.43 | 11.12 | 3.50 | 20.75 | 24.52 | 5.86 | 0.69 | 24.43 | 0.20 |
| stratum:meat_seafood | gt | B | T2 | v3b | stock | carve | 10 | 0 | 10 | 4 | 10.63 | 3.34 | 24.43 | 15.29 | 3.50 | 24.96 | 27.39 | 10.63 | 0.69 | 24.43 |  |
| stratum:meat_seafood | gt | B | T2 | v3b | stock | plane | 10 | 0 | 10 | 4 | 7.00 | 5.91 | 25.06 | 11.11 | 5.86 | 20.46 | 25.24 | 6.07 | -3.89 | 25.06 |  |
| stratum:meat_seafood | gt | B | T6 | ip | stock | stock | 10 | 0 | 10 | 4 | 5.69 | 2.21 | 31.29 | 8.74 | 3.39 | 23.74 | 15.75 | 2.70 | -4.14 | 31.29 | 0.60 |
| stratum:meat_seafood | gt | B | T6 | ip | stock | carve | 10 | 0 | 10 | 4 | 17.51 | 13.20 | 31.29 | 18.99 | 10.63 | 28.08 | 31.41 | 17.51 | 13.20 | 31.29 |  |
| stratum:meat_seafood | gt | B | T6 | ip | stock | plane | 10 | 0 | 10 | 4 | 4.85 | 2.21 | 16.42 | 5.79 | 3.39 | 12.52 | 10.74 | 0.85 | -4.14 | 16.42 |  |
| stratum:meat_seafood | gt | B | T6 | v3b | stock | stock | 10 | 0 | 10 | 4 | 3.38 | 2.40 | 16.93 | 11.13 | 2.24 | 24.56 | 20.80 | 1.93 | -2.70 | 16.93 | 0.60 |
| stratum:meat_seafood | gt | B | T6 | v3b | stock | carve | 10 | 0 | 10 | 4 | 16.47 | 14.59 | 20.30 | 20.17 | 17.36 | 24.56 | 30.78 | 16.47 | 14.59 | 20.30 |  |
| stratum:meat_seafood | gt | B | T6 | v3b | stock | plane | 10 | 0 | 10 | 4 | 3.05 | 2.40 | 17.14 | 8.50 | 2.24 | 16.63 | 19.14 | 2.12 | -2.70 | 17.14 |  |
| stratum:meat_seafood | gt | NP | T0 | ip | stock | stock | 10 | 0 | 10 | 4 | 19.16 | 10.92 | 42.29 | 21.54 | 10.90 | 35.66 | 38.66 | 19.16 | 10.92 | 42.29 | 0.00 |
| stratum:meat_seafood | gt | NP | T0 | ip | stock | carve | 10 | 0 | 10 | 4 | 19.16 | 10.92 | 42.29 | 21.54 | 10.90 | 35.66 | 38.66 | 19.16 | 10.92 | 42.29 |  |
| stratum:meat_seafood | gt | NP | T0 | ip | stock | plane | 10 | 0 | 10 | 4 | 9.72 | 3.65 | 36.82 | 13.27 | 4.53 | 29.14 | 28.88 | 9.72 | -2.11 | 36.82 |  |
| stratum:meat_seafood | gt | NP | T0 | v3b | stock | stock | 10 | 0 | 10 | 4 | 19.16 | 10.92 | 42.29 | 21.54 | 10.90 | 35.66 | 38.66 | 19.16 | 10.92 | 42.29 | 0.00 |
| stratum:meat_seafood | gt | NP | T0 | v3b | stock | carve | 10 | 0 | 10 | 4 | 19.16 | 10.92 | 42.29 | 21.54 | 10.90 | 35.66 | 38.66 | 19.16 | 10.92 | 42.29 |  |
| stratum:meat_seafood | gt | NP | T0 | v3b | stock | plane | 10 | 0 | 10 | 4 | 9.72 | 3.65 | 36.82 | 13.27 | 4.53 | 29.14 | 28.88 | 9.72 | -2.11 | 36.82 |  |
| stratum:meat_seafood | gt | NP | T2 | ip | stock | stock | 10 | 0 | 10 | 4 | 7.36 | 6.75 | 26.03 | 9.41 | 4.62 | 20.06 | 15.62 | 7.36 | 6.75 | 26.03 | 0.00 |
| stratum:meat_seafood | gt | NP | T2 | ip | stock | carve | 10 | 0 | 10 | 4 | 7.36 | 6.75 | 26.03 | 9.41 | 4.62 | 20.06 | 15.62 | 7.36 | 6.75 | 26.03 |  |
| stratum:meat_seafood | gt | NP | T2 | ip | stock | plane | 10 | 0 | 10 | 4 | 8.93 | 3.46 | 33.50 | 11.77 | 2.71 | 26.56 | 26.25 | 8.93 | -0.11 | 33.50 |  |
| stratum:meat_seafood | gt | NP | T2 | v3b | stock | stock | 10 | 0 | 10 | 4 | 7.36 | 6.75 | 26.03 | 9.41 | 4.62 | 20.06 | 15.62 | 7.36 | 6.75 | 26.03 | 0.00 |
| stratum:meat_seafood | gt | NP | T2 | v3b | stock | carve | 10 | 0 | 10 | 4 | 7.36 | 6.75 | 26.03 | 9.41 | 4.62 | 20.06 | 15.62 | 7.36 | 6.75 | 26.03 |  |
| stratum:meat_seafood | gt | NP | T2 | v3b | stock | plane | 10 | 0 | 10 | 4 | 8.93 | 3.46 | 33.50 | 11.77 | 2.71 | 26.56 | 26.25 | 8.93 | -0.11 | 33.50 |  |
| stratum:meat_seafood | gt | NP | T6 | ip | stock | stock | 10 | 0 | 10 | 4 | 6.83 | 5.44 | 21.55 | 7.93 | 4.21 | 16.46 | 13.54 | 6.83 | 5.44 | 21.55 | 0.00 |
| stratum:meat_seafood | gt | NP | T6 | ip | stock | carve | 10 | 0 | 10 | 4 | 6.83 | 5.44 | 21.55 | 7.93 | 4.21 | 16.46 | 13.54 | 6.83 | 5.44 | 21.55 |  |
| stratum:meat_seafood | gt | NP | T6 | ip | stock | plane | 10 | 0 | 10 | 4 | 4.57 | 1.12 | 18.99 | 5.54 | 2.00 | 14.15 | 12.09 | 2.95 | -0.06 | 18.99 |  |
| stratum:meat_seafood | gt | NP | T6 | v3b | stock | stock | 10 | 0 | 10 | 4 | 6.83 | 5.44 | 21.55 | 7.93 | 4.21 | 16.46 | 13.54 | 6.83 | 5.44 | 21.55 | 0.00 |
| stratum:meat_seafood | gt | NP | T6 | v3b | stock | carve | 10 | 0 | 10 | 4 | 6.83 | 5.44 | 21.55 | 7.93 | 4.21 | 16.46 | 13.54 | 6.83 | 5.44 | 21.55 |  |
| stratum:meat_seafood | gt | NP | T6 | v3b | stock | plane | 10 | 0 | 10 | 4 | 4.57 | 1.12 | 18.99 | 5.54 | 2.00 | 14.15 | 12.09 | 2.95 | -0.06 | 18.99 |  |
| stratum:meat_seafood | gt | P | T0 | ip | stock | stock | 10 | 0 | 10 | 4 | 24.37 | 13.24 | 42.57 | 25.36 | 14.85 | 37.26 | 42.82 | 24.37 | 13.24 | 42.57 | 0.00 |
| stratum:meat_seafood | gt | P | T0 | ip | stock | carve | 10 | 0 | 10 | 4 | 24.37 | 13.24 | 42.57 | 25.36 | 14.85 | 37.26 | 42.82 | 24.37 | 13.24 | 42.57 |  |
| stratum:meat_seafood | gt | P | T0 | ip | stock | plane | 10 | 0 | 10 | 4 | 9.58 | 6.34 | 30.54 | 13.31 | 5.36 | 24.80 | 27.22 | 9.58 | 2.24 | 30.54 |  |
| stratum:meat_seafood | gt | P | T0 | v3b | stock | stock | 10 | 0 | 10 | 4 | 8.58 | 5.30 | 48.10 | 17.93 | 4.79 | 37.82 | 43.33 | 8.58 | 5.30 | 48.10 | 0.00 |
| stratum:meat_seafood | gt | P | T0 | v3b | stock | carve | 10 | 0 | 10 | 4 | 8.58 | 5.30 | 48.10 | 17.93 | 4.79 | 37.82 | 43.33 | 8.58 | 5.30 | 48.10 |  |
| stratum:meat_seafood | gt | P | T0 | v3b | stock | plane | 10 | 0 | 10 | 4 | 6.35 | 0.57 | 36.15 | 10.40 | 4.74 | 26.46 | 25.05 | 1.59 | -4.86 | 36.15 |  |
| stratum:meat_seafood | gt | P | T2 | ip | stock | stock | 10 | 0 | 10 | 4 | 16.18 | 9.24 | 26.96 | 15.28 | 10.89 | 24.08 | 27.26 | 16.18 | 9.24 | 26.96 | 0.00 |
| stratum:meat_seafood | gt | P | T2 | ip | stock | carve | 10 | 0 | 10 | 4 | 16.18 | 9.24 | 26.96 | 15.28 | 10.89 | 24.08 | 27.26 | 16.18 | 9.24 | 26.96 |  |
| stratum:meat_seafood | gt | P | T2 | ip | stock | plane | 10 | 0 | 10 | 4 | 8.07 | 5.72 | 26.26 | 11.45 | 4.21 | 21.32 | 23.96 | 8.07 | 0.50 | 26.26 |  |
| stratum:meat_seafood | gt | P | T2 | v3b | stock | stock | 10 | 0 | 10 | 4 | 7.39 | 3.81 | 23.64 | 9.97 | 5.99 | 18.94 | 24.12 | -0.89 | -5.85 | 23.64 | 0.00 |
| stratum:meat_seafood | gt | P | T2 | v3b | stock | carve | 10 | 0 | 10 | 4 | 7.39 | 3.81 | 23.64 | 9.97 | 5.99 | 18.94 | 24.12 | -0.89 | -5.85 | 23.64 |  |
| stratum:meat_seafood | gt | P | T2 | v3b | stock | plane | 10 | 0 | 10 | 4 | 6.49 | 4.22 | 29.82 | 9.72 | 6.39 | 22.26 | 20.06 | -1.30 | -8.71 | 29.82 |  |
| stratum:meat_seafood | gt | P | T6 | ip | stock | stock | 10 | 0 | 10 | 4 | 12.16 | 8.37 | 24.43 | 13.18 | 9.14 | 21.72 | 24.67 | 12.16 | 8.37 | 24.43 | 0.00 |
| stratum:meat_seafood | gt | P | T6 | ip | stock | carve | 10 | 0 | 10 | 4 | 12.16 | 8.37 | 24.43 | 13.18 | 9.14 | 21.72 | 24.67 | 12.16 | 8.37 | 24.43 |  |
| stratum:meat_seafood | gt | P | T6 | ip | stock | plane | 10 | 0 | 10 | 4 | 4.39 | 1.11 | 14.26 | 5.58 | 2.48 | 11.17 | 9.73 | 2.70 | -1.11 | 14.26 |  |
| stratum:meat_seafood | gt | P | T6 | v3b | stock | stock | 10 | 0 | 10 | 4 | 10.58 | 2.12 | 14.44 | 14.86 | 4.40 | 24.48 | 24.25 | -9.80 | -14.44 | -2.12 | 0.00 |
| stratum:meat_seafood | gt | P | T6 | v3b | stock | carve | 10 | 0 | 10 | 4 | 10.58 | 2.12 | 14.44 | 14.86 | 4.40 | 24.48 | 24.25 | -9.80 | -14.44 | -2.12 |  |
| stratum:meat_seafood | gt | P | T6 | v3b | stock | plane | 10 | 0 | 10 | 4 | 7.53 | 3.16 | 14.17 | 9.72 | 4.36 | 14.29 | 15.53 | -4.12 | -14.17 | 7.69 |  |
| stratum:meat_seafood | sam | B | T0 | ip | stock | stock | 10 | 0 | 10 | 4 | 24.97 | 14.58 | 40.85 | 27.27 | 16.99 | 37.71 | 41.59 | 24.97 | 14.58 | 40.85 | 0.00 |
| stratum:meat_seafood | sam | B | T0 | ip | stock | carve | 10 | 0 | 10 | 4 | 24.97 | 14.58 | 40.85 | 27.27 | 16.99 | 37.71 | 41.59 | 24.97 | 14.58 | 40.85 |  |
| stratum:meat_seafood | sam | B | T0 | ip | stock | plane | 10 | 0 | 10 | 4 | 10.20 | 2.69 | 33.20 | 13.74 | 4.21 | 26.86 | 28.25 | 10.20 | 2.69 | 33.20 |  |
| stratum:meat_seafood | sam | B | T0 | v3b | stock | stock | 10 | 0 | 10 | 4 | 15.08 | 10.58 | 45.10 | 23.55 | 10.25 | 39.01 | 47.23 | 15.08 | 10.58 | 45.10 | 0.00 |
| stratum:meat_seafood | sam | B | T0 | v3b | stock | carve | 10 | 0 | 10 | 4 | 15.08 | 10.58 | 45.10 | 23.55 | 10.25 | 39.01 | 47.23 | 15.08 | 10.58 | 45.10 |  |
| stratum:meat_seafood | sam | B | T0 | v3b | stock | plane | 10 | 0 | 10 | 4 | 7.13 | 2.43 | 37.76 | 13.75 | 3.27 | 30.51 | 34.80 | 7.13 | -1.74 | 37.76 |  |
| stratum:meat_seafood | sam | B | T2 | ip | stock | stock | 10 | 0 | 10 | 4 | 14.33 | 12.79 | 40.58 | 16.46 | 10.37 | 32.69 | 26.80 | 13.85 | -40.58 | 17.73 | 0.10 |
| stratum:meat_seafood | sam | B | T2 | ip | stock | carve | 10 | 0 | 10 | 4 | 14.33 | 12.79 | 40.58 | 18.53 | 10.37 | 35.22 | 41.13 | 13.85 | -40.58 | 17.73 |  |
| stratum:meat_seafood | sam | B | T2 | ip | stock | plane | 10 | 0 | 10 | 4 | 8.31 | 1.77 | 20.27 | 10.40 | 3.46 | 17.44 | 23.06 | 5.86 | -20.27 | 12.29 |  |
| stratum:meat_seafood | sam | B | T2 | v3b | stock | stock | 10 | 0 | 10 | 4 | 9.58 | 4.60 | 19.48 | 15.21 | 4.79 | 22.66 | 34.08 | 8.93 | 3.86 | 19.48 | 0.10 |
| stratum:meat_seafood | sam | B | T2 | v3b | stock | carve | 10 | 0 | 10 | 4 | 14.30 | 4.60 | 19.48 | 16.84 | 4.79 | 28.08 | 34.08 | 14.30 | 3.86 | 19.48 |  |
| stratum:meat_seafood | sam | B | T2 | v3b | stock | plane | 10 | 0 | 10 | 4 | 8.27 | 4.07 | 37.77 | 13.59 | 6.96 | 29.22 | 30.70 | 2.71 | -37.77 | 11.92 |  |
| stratum:meat_seafood | sam | B | T6 | ip | stock | stock | 10 | 0 | 10 | 4 | 7.81 | 1.08 | 20.97 | 13.77 | 3.09 | 26.89 | 26.10 | 0.81 | -7.87 | 20.97 | 0.60 |
| stratum:meat_seafood | sam | B | T6 | ip | stock | carve | 10 | 0 | 10 | 4 | 16.88 | 11.57 | 29.44 | 24.32 | 8.92 | 46.54 | 36.44 | 13.47 | 10.73 | 20.97 |  |
| stratum:meat_seafood | sam | B | T6 | ip | stock | plane | 10 | 0 | 10 | 4 | 6.00 | 1.08 | 16.42 | 12.34 | 3.09 | 26.89 | 22.01 | 0.05 | -7.87 | 16.42 |  |
| stratum:meat_seafood | sam | B | T6 | v3b | stock | stock | 10 | 0 | 10 | 4 | 10.92 | 6.36 | 51.08 | 19.67 | 5.64 | 43.05 | 53.33 | -1.44 | -51.08 | 18.58 | 0.60 |
| stratum:meat_seafood | sam | B | T6 | v3b | stock | carve | 10 | 0 | 10 | 4 | 17.90 | 13.44 | 51.08 | 26.96 | 13.81 | 48.33 | 55.88 | 11.11 | -51.08 | 18.58 |  |
| stratum:meat_seafood | sam | B | T6 | v3b | stock | plane | 10 | 0 | 10 | 4 | 8.43 | 6.36 | 33.29 | 15.51 | 5.64 | 31.76 | 37.31 | -1.21 | -33.29 | 8.49 |  |
| stratum:produce | gt | B | T0 | ip | stock | stock | 33 | 0 | 33 | 16 | 12.56 | 10.07 | 22.74 | 17.33 | 11.51 | 24.28 | 36.84 | 10.92 | 7.25 | 17.07 | 0.03 |
| stratum:produce | gt | B | T0 | ip | stock | carve | 33 | 0 | 33 | 16 | 12.80 | 10.19 | 23.49 | 18.02 | 12.31 | 24.92 | 36.84 | 10.92 | 8.71 | 19.67 |  |
| stratum:produce | gt | B | T0 | ip | stock | plane | 33 | 0 | 33 | 16 | 7.35 | 3.04 | 12.42 | 11.35 | 6.42 | 16.77 | 29.77 | -2.43 | -5.30 | 2.14 |  |
| stratum:produce | gt | B | T0 | v3b | stock | stock | 33 | 0 | 33 | 16 | 11.83 | 8.19 | 16.04 | 17.07 | 11.54 | 23.33 | 46.78 | 8.19 | 1.33 | 13.43 | 0.03 |
| stratum:produce | gt | B | T0 | v3b | stock | carve | 33 | 0 | 33 | 16 | 12.83 | 10.32 | 16.33 | 17.75 | 12.42 | 24.00 | 46.78 | 10.32 | 3.18 | 14.77 |  |
| stratum:produce | gt | B | T0 | v3b | stock | plane | 33 | 0 | 33 | 16 | 6.08 | 1.92 | 10.41 | 8.61 | 5.26 | 12.44 | 25.57 | -1.85 | -4.67 | 0.86 |  |
| stratum:produce | gt | B | T2 | ip | stock | stock | 33 | 0 | 33 | 16 | 8.37 | 6.67 | 14.60 | 13.17 | 8.92 | 17.68 | 30.98 | 2.62 | -6.85 | 6.23 | 0.00 |
| stratum:produce | gt | B | T2 | ip | stock | carve | 33 | 0 | 33 | 16 | 8.37 | 6.67 | 14.60 | 13.17 | 8.92 | 17.68 | 30.98 | 2.62 | -6.85 | 6.23 |  |
| stratum:produce | gt | B | T2 | ip | stock | plane | 33 | 0 | 33 | 16 | 8.41 | 5.18 | 13.38 | 10.87 | 7.19 | 14.77 | 23.41 | -4.21 | -7.02 | 0.99 |  |
| stratum:produce | gt | B | T2 | v3b | stock | stock | 33 | 0 | 33 | 16 | 15.58 | 8.48 | 23.56 | 24.60 | 14.60 | 36.41 | 64.53 | -11.31 | -23.56 | -2.91 | 0.00 |
| stratum:produce | gt | B | T2 | v3b | stock | carve | 33 | 0 | 33 | 16 | 15.58 | 8.48 | 23.56 | 24.60 | 14.60 | 36.41 | 64.53 | -11.31 | -23.56 | -2.91 |  |
| stratum:produce | gt | B | T2 | v3b | stock | plane | 33 | 0 | 33 | 16 | 7.10 | 4.19 | 9.98 | 8.91 | 6.60 | 11.65 | 21.07 | -4.19 | -7.10 | -0.69 |  |
| stratum:produce | gt | B | T6 | ip | stock | stock | 33 | 0 | 33 | 16 | 7.71 | 3.70 | 12.20 | 11.00 | 6.96 | 15.31 | 26.90 | -1.37 | -6.34 | 1.23 | 0.06 |
| stratum:produce | gt | B | T6 | ip | stock | carve | 33 | 0 | 33 | 16 | 8.40 | 4.92 | 12.44 | 12.46 | 8.22 | 16.99 | 32.93 | -0.53 | -6.34 | 2.33 |  |
| stratum:produce | gt | B | T6 | ip | stock | plane | 33 | 0 | 33 | 16 | 13.84 | 8.70 | 16.90 | 13.44 | 10.68 | 16.24 | 21.87 | -8.56 | -16.90 | -4.56 |  |
| stratum:produce | gt | B | T6 | v3b | stock | stock | 33 | 0 | 33 | 16 | 12.69 | 8.09 | 23.22 | 22.14 | 15.02 | 30.59 | 50.56 | -2.02 | -12.69 | 4.68 | 0.09 |
| stratum:produce | gt | B | T6 | v3b | stock | carve | 33 | 0 | 33 | 16 | 12.69 | 8.38 | 34.21 | 23.03 | 15.32 | 32.24 | 50.56 | -0.45 | -11.46 | 8.24 |  |
| stratum:produce | gt | B | T6 | v3b | stock | plane | 33 | 0 | 33 | 16 | 10.30 | 8.29 | 12.60 | 16.64 | 10.50 | 24.21 | 39.57 | -8.04 | -10.77 | -0.87 |  |
| stratum:produce | gt | NP | T0 | ip | stock | stock | 33 | 0 | 33 | 16 | 8.57 | 4.86 | 11.21 | 11.16 | 7.05 | 15.90 | 23.29 | 6.70 | 0.94 | 11.21 | 0.00 |
| stratum:produce | gt | NP | T0 | ip | stock | carve | 33 | 0 | 33 | 16 | 8.57 | 4.86 | 11.21 | 11.16 | 7.05 | 15.90 | 23.29 | 6.70 | 0.94 | 11.21 |  |
| stratum:produce | gt | NP | T0 | ip | stock | plane | 33 | 0 | 33 | 16 | 5.12 | 3.31 | 9.55 | 9.06 | 4.72 | 14.56 | 21.95 | -0.80 | -3.31 | 5.12 |  |
| stratum:produce | gt | NP | T0 | v3b | stock | stock | 33 | 0 | 33 | 16 | 8.57 | 4.86 | 11.21 | 11.16 | 7.05 | 15.90 | 23.29 | 6.70 | 0.94 | 11.21 | 0.00 |
| stratum:produce | gt | NP | T0 | v3b | stock | carve | 33 | 0 | 33 | 16 | 8.57 | 4.86 | 11.21 | 11.16 | 7.05 | 15.90 | 23.29 | 6.70 | 0.94 | 11.21 |  |
| stratum:produce | gt | NP | T0 | v3b | stock | plane | 33 | 0 | 33 | 16 | 5.12 | 3.31 | 9.55 | 9.06 | 4.72 | 14.56 | 21.95 | -0.80 | -3.31 | 5.12 |  |
| stratum:produce | gt | NP | T2 | ip | stock | stock | 33 | 0 | 33 | 16 | 5.91 | 4.49 | 11.11 | 8.45 | 5.44 | 12.06 | 19.50 | -5.28 | -7.46 | -3.53 | 0.00 |
| stratum:produce | gt | NP | T2 | ip | stock | carve | 33 | 0 | 33 | 16 | 5.91 | 4.49 | 11.11 | 8.45 | 5.44 | 12.06 | 19.50 | -5.28 | -7.46 | -3.53 |  |
| stratum:produce | gt | NP | T2 | ip | stock | plane | 33 | 0 | 33 | 16 | 6.29 | 5.56 | 8.74 | 8.93 | 5.85 | 13.76 | 15.41 | -2.98 | -6.22 | 4.91 |  |
| stratum:produce | gt | NP | T2 | v3b | stock | stock | 33 | 0 | 33 | 16 | 5.91 | 4.49 | 11.11 | 8.45 | 5.44 | 12.06 | 19.50 | -5.28 | -7.46 | -3.53 | 0.00 |
| stratum:produce | gt | NP | T2 | v3b | stock | carve | 33 | 0 | 33 | 16 | 5.91 | 4.49 | 11.11 | 8.45 | 5.44 | 12.06 | 19.50 | -5.28 | -7.46 | -3.53 |  |
| stratum:produce | gt | NP | T2 | v3b | stock | plane | 33 | 0 | 33 | 16 | 6.29 | 5.56 | 8.74 | 8.93 | 5.85 | 13.76 | 15.41 | -2.98 | -6.22 | 4.91 |  |
| stratum:produce | gt | NP | T6 | ip | stock | stock | 33 | 0 | 33 | 16 | 6.66 | 4.50 | 11.60 | 8.92 | 5.64 | 13.04 | 22.14 | -5.59 | -9.60 | -4.37 | 0.00 |
| stratum:produce | gt | NP | T6 | ip | stock | carve | 33 | 0 | 33 | 16 | 6.66 | 4.50 | 11.60 | 8.92 | 5.64 | 13.04 | 22.14 | -5.59 | -9.60 | -4.37 |  |
| stratum:produce | gt | NP | T6 | ip | stock | plane | 33 | 0 | 33 | 16 | 12.24 | 8.96 | 14.69 | 12.97 | 9.33 | 17.90 | 17.01 | -8.96 | -14.25 | 1.19 |  |
| stratum:produce | gt | NP | T6 | v3b | stock | stock | 33 | 0 | 33 | 16 | 6.66 | 4.50 | 11.60 | 8.92 | 5.64 | 13.04 | 22.14 | -5.59 | -9.60 | -4.37 | 0.00 |
| stratum:produce | gt | NP | T6 | v3b | stock | carve | 33 | 0 | 33 | 16 | 6.66 | 4.50 | 11.60 | 8.92 | 5.64 | 13.04 | 22.14 | -5.59 | -9.60 | -4.37 |  |
| stratum:produce | gt | NP | T6 | v3b | stock | plane | 33 | 0 | 33 | 16 | 12.24 | 8.96 | 14.69 | 12.97 | 9.33 | 17.90 | 17.01 | -8.96 | -14.25 | 1.19 |  |
| stratum:produce | gt | P | T0 | ip | stock | stock | 33 | 0 | 33 | 16 | 11.25 | 9.03 | 17.33 | 14.96 | 9.89 | 21.18 | 37.92 | 10.89 | 2.90 | 16.27 | 0.03 |
| stratum:produce | gt | P | T0 | ip | stock | carve | 33 | 0 | 33 | 16 | 12.17 | 9.25 | 18.66 | 15.69 | 10.66 | 21.96 | 37.92 | 11.25 | 9.03 | 18.39 |  |
| stratum:produce | gt | P | T0 | ip | stock | plane | 33 | 0 | 33 | 16 | 8.06 | 2.85 | 14.05 | 10.75 | 6.68 | 15.06 | 24.87 | -1.35 | -4.28 | 8.41 |  |
| stratum:produce | gt | P | T0 | v3b | stock | stock | 33 | 0 | 33 | 16 | 8.40 | 5.75 | 12.46 | 14.01 | 8.95 | 20.41 | 41.84 | 2.89 | -6.19 | 7.66 | 0.03 |
| stratum:produce | gt | P | T0 | v3b | stock | carve | 33 | 0 | 33 | 16 | 8.91 | 5.92 | 13.05 | 14.60 | 9.50 | 20.98 | 41.84 | 3.35 | -6.19 | 9.26 |  |
| stratum:produce | gt | P | T0 | v3b | stock | plane | 33 | 0 | 33 | 16 | 5.83 | 4.11 | 7.84 | 7.82 | 5.65 | 10.27 | 17.22 | -4.15 | -7.35 | -0.50 |  |
| stratum:produce | gt | P | T2 | ip | stock | stock | 33 | 0 | 33 | 16 | 7.50 | 3.69 | 11.26 | 9.81 | 7.23 | 12.45 | 20.03 | -1.18 | -7.50 | 3.32 | 0.00 |
| stratum:produce | gt | P | T2 | ip | stock | carve | 33 | 0 | 33 | 16 | 7.50 | 3.69 | 11.26 | 9.81 | 7.23 | 12.45 | 20.03 | -1.18 | -7.50 | 3.32 |  |
| stratum:produce | gt | P | T2 | ip | stock | plane | 33 | 0 | 33 | 16 | 8.91 | 5.94 | 13.20 | 10.81 | 7.71 | 13.93 | 19.46 | -3.54 | -5.96 | 8.79 |  |
| stratum:produce | gt | P | T2 | v3b | stock | stock | 33 | 0 | 33 | 16 | 11.23 | 5.14 | 22.70 | 21.86 | 11.60 | 33.44 | 66.56 | -8.52 | -22.70 | -3.25 | 0.00 |
| stratum:produce | gt | P | T2 | v3b | stock | carve | 33 | 0 | 33 | 16 | 11.23 | 5.14 | 22.70 | 21.86 | 11.60 | 33.44 | 66.56 | -8.52 | -22.70 | -3.25 |  |
| stratum:produce | gt | P | T2 | v3b | stock | plane | 33 | 0 | 33 | 16 | 7.51 | 5.12 | 9.12 | 8.37 | 6.26 | 10.87 | 13.34 | -5.12 | -8.17 | -2.66 |  |
| stratum:produce | gt | P | T6 | ip | stock | stock | 33 | 0 | 33 | 16 | 8.55 | 5.82 | 13.96 | 12.41 | 7.31 | 18.74 | 31.87 | -6.33 | -11.36 | -3.72 | 0.00 |
| stratum:produce | gt | P | T6 | ip | stock | carve | 33 | 0 | 33 | 16 | 8.55 | 5.82 | 13.96 | 12.41 | 7.31 | 18.74 | 31.87 | -6.33 | -11.36 | -3.72 |  |
| stratum:produce | gt | P | T6 | ip | stock | plane | 33 | 0 | 33 | 16 | 13.23 | 11.27 | 16.77 | 13.96 | 11.73 | 16.20 | 22.29 | -13.23 | -16.77 | -7.85 |  |
| stratum:produce | gt | P | T6 | v3b | stock | stock | 33 | 0 | 33 | 16 | 17.29 | 7.54 | 30.11 | 24.49 | 15.11 | 35.31 | 51.41 | -17.29 | -30.11 | -5.60 | 0.00 |
| stratum:produce | gt | P | T6 | v3b | stock | carve | 33 | 0 | 33 | 16 | 17.29 | 7.54 | 30.11 | 24.49 | 15.11 | 35.31 | 51.41 | -17.29 | -30.11 | -5.60 |  |
| stratum:produce | gt | P | T6 | v3b | stock | plane | 33 | 0 | 33 | 16 | 10.36 | 8.32 | 12.45 | 10.63 | 8.51 | 12.82 | 17.65 | -10.14 | -12.27 | -0.47 |  |
| stratum:produce | sam | B | T0 | ip | stock | stock | 33 | 0 | 33 | 16 | 15.69 | 10.47 | 25.01 | 20.25 | 13.95 | 27.24 | 45.62 | 10.37 | 5.41 | 17.95 | 0.03 |
| stratum:produce | sam | B | T0 | ip | stock | carve | 33 | 0 | 33 | 16 | 17.95 | 10.57 | 25.90 | 20.96 | 14.87 | 27.95 | 45.62 | 10.57 | 5.41 | 19.89 |  |
| stratum:produce | sam | B | T0 | ip | stock | plane | 33 | 0 | 33 | 16 | 8.01 | 4.45 | 16.56 | 14.26 | 8.97 | 20.01 | 33.58 | -3.36 | -6.91 | 2.30 |  |
| stratum:produce | sam | B | T0 | v3b | stock | stock | 33 | 0 | 33 | 16 | 13.84 | 9.33 | 19.14 | 19.87 | 14.49 | 25.91 | 47.10 | 8.16 | -0.29 | 13.59 | 0.03 |
| stratum:produce | sam | B | T0 | v3b | stock | carve | 33 | 0 | 33 | 16 | 16.87 | 10.33 | 21.26 | 20.60 | 15.42 | 26.71 | 47.10 | 8.53 | 2.65 | 13.84 |  |
| stratum:produce | sam | B | T0 | v3b | stock | plane | 33 | 0 | 33 | 16 | 5.54 | 3.30 | 12.21 | 11.70 | 7.16 | 17.05 | 28.14 | -1.79 | -3.24 | 2.81 |  |
| stratum:produce | sam | B | T2 | ip | stock | stock | 33 | 0 | 33 | 16 | 13.50 | 7.97 | 24.11 | 19.42 | 13.15 | 25.68 | 42.09 | -1.53 | -10.85 | 6.90 | 0.00 |
| stratum:produce | sam | B | T2 | ip | stock | carve | 33 | 0 | 33 | 16 | 13.50 | 7.97 | 24.11 | 19.42 | 13.15 | 25.68 | 42.09 | -1.53 | -10.85 | 6.90 |  |
| stratum:produce | sam | B | T2 | ip | stock | plane | 33 | 0 | 33 | 16 | 10.58 | 7.11 | 16.61 | 14.48 | 9.88 | 19.59 | 29.14 | -7.06 | -9.05 | -0.13 |  |
| stratum:produce | sam | B | T2 | v3b | stock | stock | 33 | 0 | 33 | 16 | 21.66 | 10.32 | 42.62 | 30.70 | 20.83 | 40.44 | 66.97 | -21.66 | -42.62 | -2.08 | 0.00 |
| stratum:produce | sam | B | T2 | v3b | stock | carve | 33 | 0 | 33 | 16 | 21.66 | 10.32 | 42.62 | 30.70 | 20.83 | 40.44 | 66.97 | -21.66 | -42.62 | -2.08 |  |
| stratum:produce | sam | B | T2 | v3b | stock | plane | 33 | 0 | 33 | 16 | 7.31 | 5.06 | 10.14 | 13.90 | 9.20 | 19.56 | 29.57 | -6.02 | -8.29 | -2.83 |  |
| stratum:produce | sam | B | T6 | ip | stock | stock | 33 | 0 | 33 | 16 | 10.45 | 8.38 | 17.47 | 22.80 | 13.87 | 31.61 | 62.42 | -8.38 | -13.98 | -2.49 | 0.06 |
| stratum:produce | sam | B | T6 | ip | stock | carve | 33 | 0 | 33 | 16 | 13.54 | 8.63 | 17.47 | 23.90 | 15.42 | 32.29 | 62.42 | -8.38 | -13.98 | -2.49 |  |
| stratum:produce | sam | B | T6 | ip | stock | plane | 33 | 0 | 33 | 16 | 17.59 | 14.16 | 19.76 | 24.51 | 18.05 | 30.48 | 67.44 | -16.08 | -19.76 | -11.17 |  |
| stratum:produce | sam | B | T6 | v3b | stock | stock | 33 | 0 | 33 | 16 | 23.72 | 9.67 | 40.90 | 28.16 | 19.53 | 37.64 | 50.80 | -7.62 | -33.13 | 0.58 | 0.09 |
| stratum:produce | sam | B | T6 | v3b | stock | carve | 33 | 0 | 33 | 16 | 23.85 | 8.84 | 42.96 | 28.93 | 20.06 | 38.79 | 50.80 | -7.13 | -33.13 | 4.74 |  |
| stratum:produce | sam | B | T6 | v3b | stock | plane | 33 | 0 | 33 | 16 | 12.01 | 8.67 | 15.93 | 18.40 | 12.58 | 25.46 | 45.72 | -6.44 | -12.01 | -1.85 |  |


## target

| subset | masks | rung | capture | estimator | n_ip | n_v3b | median_ape_ip | median_ape_v3b | worst_median_ape | worst_upper | gap_to_5 | gap_to_3 | signed_ip | signed_v3b | max_abs_signed | meets_target | meets_with_confidence | meets_stretch | rank |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | gt | B | T0 | plane | 46 | 46 | 7.67 | 5.83 | 7.67 | 12.10 | 2.67 | 4.67 | 0.65 | -0.12 | 0.65 | False | False | False | 1 |
| all | gt | B | T2 | plane | 46 | 46 | 7.71 | 6.76 | 7.71 | 12.05 | 2.71 | 4.71 | -0.57 | -2.95 | 2.95 | False | False | False | 2 |
| all | gt | B | T6 | plane | 46 | 46 | 9.47 | 8.59 | 9.47 | 14.14 | 4.47 | 6.47 | -4.82 | -3.33 | 4.82 | False | False | False | 3 |
| all | gt | B | T6 | stock | 46 | 46 | 6.99 | 10.65 | 10.65 | 16.93 | 5.65 | 7.65 | -0.08 | -1.23 | 1.23 | False | False | False | 4 |
| all | gt | B | T2 | stock | 46 | 46 | 9.37 | 13.18 | 13.18 | 21.66 | 8.18 | 10.18 | 4.53 | -3.65 | 4.53 | False | False | False | 5 |
| all | gt | B | T2 | carve | 46 | 46 | 9.37 | 13.59 | 13.59 | 21.66 | 8.59 | 10.59 | 4.53 | -3.65 | 4.53 | False | False | False | 6 |
| all | gt | B | T6 | carve | 46 | 46 | 10.43 | 15.29 | 15.29 | 21.13 | 10.29 | 12.29 | 4.18 | 5.03 | 5.03 | False | False | False | 7 |
| all | gt | B | T0 | stock | 46 | 46 | 16.09 | 12.26 | 16.09 | 22.74 | 11.09 | 13.09 | 12.68 | 10.50 | 12.68 | False | False | False | 8 |
| all | gt | B | T0 | carve | 46 | 46 | 16.45 | 12.76 | 16.45 | 23.49 | 11.45 | 13.45 | 12.86 | 10.72 | 12.86 | False | False | False | 9 |
| all | gt | NP | T0 | plane | 46 | 46 | 5.66 | 5.66 | 5.66 | 8.78 | 0.66 | 2.66 | 0.42 | 0.42 | 0.42 | False | False | False | 1 |
| all | gt | NP | T2 | plane | 46 | 46 | 6.26 | 6.26 | 6.26 | 8.73 | 1.26 | 3.26 | -0.61 | -0.61 | 0.61 | False | False | False | 2 |
| all | gt | NP | T2 | carve | 46 | 46 | 6.58 | 6.58 | 6.58 | 7.85 | 1.58 | 3.58 | -2.31 | -2.31 | 2.31 | False | False | False | 3 |
| all | gt | NP | T2 | stock | 46 | 46 | 6.58 | 6.58 | 6.58 | 7.85 | 1.58 | 3.58 | -2.31 | -2.31 | 2.31 | False | False | False | 4 |
| all | gt | NP | T6 | carve | 46 | 46 | 6.58 | 6.58 | 6.58 | 8.25 | 1.58 | 3.58 | -3.51 | -3.51 | 3.51 | False | False | False | 5 |
| all | gt | NP | T6 | stock | 46 | 46 | 6.58 | 6.58 | 6.58 | 8.25 | 1.58 | 3.58 | -3.51 | -3.51 | 3.51 | False | False | False | 6 |
| all | gt | NP | T0 | carve | 46 | 46 | 9.43 | 9.43 | 9.43 | 17.39 | 4.43 | 6.43 | 9.22 | 9.22 | 9.22 | False | False | False | 7 |
| all | gt | NP | T0 | stock | 46 | 46 | 9.43 | 9.43 | 9.43 | 17.39 | 4.43 | 6.43 | 9.22 | 9.22 | 9.22 | False | False | False | 8 |
| all | gt | NP | T6 | plane | 46 | 46 | 9.96 | 9.96 | 9.96 | 14.03 | 4.96 | 6.96 | -2.52 | -2.52 | 2.52 | False | False | False | 9 |
| all | gt | P | T0 | plane | 46 | 46 | 7.47 | 5.60 | 7.47 | 12.00 | 2.47 | 4.47 | -0.29 | -2.25 | 2.25 | False | False | False | 1 |
| all | gt | P | T2 | plane | 46 | 46 | 8.65 | 6.96 | 8.65 | 11.55 | 3.65 | 5.65 | -0.91 | -4.42 | 4.42 | False | False | False | 2 |
| all | gt | P | T2 | carve | 46 | 46 | 8.88 | 10.71 | 10.71 | 15.20 | 5.71 | 7.71 | 2.89 | -4.38 | 4.38 | False | False | False | 3 |
| all | gt | P | T2 | stock | 46 | 46 | 8.88 | 10.71 | 10.71 | 15.20 | 5.71 | 7.71 | 2.89 | -4.38 | 4.38 | False | False | False | 4 |
| all | gt | P | T6 | plane | 46 | 46 | 10.76 | 10.15 | 10.76 | 14.83 | 5.76 | 7.76 | -6.25 | -8.75 | 8.75 | False | False | False | 5 |
| all | gt | P | T0 | stock | 46 | 46 | 13.08 | 8.03 | 13.08 | 18.39 | 8.08 | 10.08 | 12.55 | 5.49 | 12.55 | False | False | False | 6 |
| all | gt | P | T0 | carve | 46 | 46 | 13.26 | 8.65 | 13.26 | 18.66 | 8.26 | 10.26 | 13.08 | 5.80 | 13.08 | False | False | False | 7 |
| all | gt | P | T6 | carve | 46 | 46 | 8.46 | 14.87 | 14.87 | 24.34 | 9.87 | 11.87 | -1.71 | -13.47 | 13.47 | False | False | False | 8 |
| all | gt | P | T6 | stock | 46 | 46 | 8.46 | 14.87 | 14.87 | 24.34 | 9.87 | 11.87 | -1.71 | -13.47 | 13.47 | False | False | False | 9 |
| all | sam | B | T0 | plane | 46 | 46 | 7.90 | 5.59 | 7.90 | 13.41 | 2.90 | 4.90 | -0.17 | 0.43 | 0.43 | False | False | False | 1 |
| all | sam | B | T2 | plane | 46 | 46 | 8.40 | 7.43 | 8.40 | 14.28 | 3.40 | 5.40 | -3.08 | -4.36 | 4.36 | False | False | False | 2 |
| all | sam | B | T6 | plane | 46 | 46 | 13.49 | 9.25 | 13.49 | 18.25 | 8.49 | 10.49 | -10.39 | -5.61 | 10.39 | False | False | False | 3 |
| all | sam | B | T2 | stock | 46 | 46 | 13.59 | 14.49 | 14.49 | 26.21 | 9.49 | 11.49 | 4.19 | -2.90 | 4.19 | False | False | False | 4 |
| all | sam | B | T2 | carve | 46 | 46 | 13.59 | 14.96 | 14.96 | 26.21 | 9.96 | 11.96 | 4.19 | -2.90 | 4.19 | False | False | False | 5 |
| all | sam | B | T0 | stock | 46 | 46 | 18.22 | 13.59 | 18.22 | 23.90 | 13.22 | 15.22 | 12.55 | 10.39 | 12.55 | False | False | False | 6 |
| all | sam | B | T0 | carve | 46 | 46 | 18.62 | 15.36 | 18.62 | 25.90 | 13.62 | 15.62 | 13.64 | 10.52 | 13.64 | False | False | False | 7 |
| all | sam | B | T6 | stock | 46 | 46 | 9.74 | 19.97 | 19.97 | 27.42 | 14.97 | 16.97 | -3.84 | -6.91 | 6.91 | False | False | False | 8 |
| all | sam | B | T6 | carve | 46 | 46 | 13.12 | 22.16 | 22.16 | 34.97 | 17.16 | 19.16 | -1.73 | -3.24 | 3.24 | False | False | False | 9 |
| ge20 | gt | B | T0 | plane | 37 | 37 | 5.90 | 4.67 | 5.90 | 11.16 | 0.90 | 2.90 | 0.66 | 0.49 | 0.66 | False | False | False | 1 |
| ge20 | gt | B | T2 | plane | 37 | 37 | 6.90 | 6.04 | 6.90 | 12.00 | 1.90 | 3.90 | -0.63 | -2.92 | 2.92 | False | False | False | 2 |
| ge20 | gt | B | T6 | plane | 37 | 37 | 8.84 | 8.29 | 8.84 | 14.61 | 3.84 | 5.84 | -6.13 | -3.41 | 6.13 | False | False | False | 3 |
| ge20 | gt | B | T6 | stock | 37 | 37 | 6.63 | 9.79 | 9.79 | 16.93 | 4.79 | 6.79 | 1.19 | 1.47 | 1.47 | False | False | False | 4 |
| ge20 | gt | B | T2 | stock | 37 | 37 | 8.65 | 11.31 | 11.31 | 13.49 | 6.31 | 8.31 | 4.66 | 2.35 | 4.66 | False | False | False | 5 |
| ge20 | gt | B | T2 | carve | 37 | 37 | 8.65 | 11.84 | 11.84 | 13.69 | 6.84 | 8.84 | 4.66 | 2.90 | 4.66 | False | False | False | 6 |
| ge20 | gt | B | T6 | carve | 37 | 37 | 9.37 | 12.74 | 12.74 | 19.26 | 7.74 | 9.74 | 4.66 | 5.37 | 5.37 | False | False | False | 7 |
| ge20 | gt | B | T0 | stock | 37 | 37 | 12.92 | 11.28 | 12.92 | 19.47 | 7.92 | 9.92 | 12.92 | 11.28 | 12.92 | False | False | False | 8 |
| ge20 | gt | B | T0 | carve | 37 | 37 | 15.86 | 11.77 | 15.86 | 20.67 | 10.86 | 12.86 | 15.86 | 11.77 | 15.86 | False | False | False | 9 |
| ge20 | gt | NP | T0 | plane | 37 | 37 | 5.12 | 5.12 | 5.12 | 8.78 | 0.12 | 2.12 | 0.11 | 0.11 | 0.11 | False | False | False | 1 |
| ge20 | gt | NP | T6 | carve | 37 | 37 | 5.59 | 5.59 | 5.59 | 7.09 | 0.59 | 2.59 | -0.91 | -0.91 | 0.91 | False | False | False | 2 |
| ge20 | gt | NP | T6 | stock | 37 | 37 | 5.59 | 5.59 | 5.59 | 7.09 | 0.59 | 2.59 | -0.91 | -0.91 | 0.91 | False | False | False | 3 |
| ge20 | gt | NP | T2 | carve | 37 | 37 | 5.91 | 5.91 | 5.91 | 6.84 | 0.91 | 2.91 | 0.30 | 0.30 | 0.30 | False | False | False | 4 |
| ge20 | gt | NP | T2 | stock | 37 | 37 | 5.91 | 5.91 | 5.91 | 6.84 | 0.91 | 2.91 | 0.30 | 0.30 | 0.30 | False | False | False | 5 |
| ge20 | gt | NP | T2 | plane | 37 | 37 | 6.29 | 6.29 | 6.29 | 8.77 | 1.29 | 3.29 | -1.40 | -1.40 | 1.40 | False | False | False | 6 |
| ge20 | gt | NP | T6 | plane | 37 | 37 | 10.47 | 10.47 | 10.47 | 14.25 | 5.47 | 7.47 | -6.91 | -6.91 | 6.91 | False | False | False | 7 |
| ge20 | gt | NP | T0 | carve | 37 | 37 | 10.92 | 10.92 | 10.92 | 19.14 | 5.92 | 7.92 | 10.92 | 10.92 | 10.92 | False | False | False | 8 |
| ge20 | gt | NP | T0 | stock | 37 | 37 | 10.92 | 10.92 | 10.92 | 19.14 | 5.92 | 7.92 | 10.92 | 10.92 | 10.92 | False | False | False | 9 |
| ge20 | gt | P | T2 | plane | 37 | 37 | 5.96 | 6.15 | 6.15 | 10.79 | 1.15 | 3.15 | -3.42 | -4.27 | 4.27 | False | False | False | 1 |
| ge20 | gt | P | T0 | plane | 37 | 37 | 6.34 | 5.78 | 6.34 | 11.66 | 1.34 | 3.34 | -0.48 | -3.00 | 3.00 | False | False | False | 2 |
| ge20 | gt | P | T2 | carve | 37 | 37 | 8.54 | 7.28 | 8.54 | 11.23 | 3.54 | 5.54 | 3.14 | -3.61 | 3.61 | False | False | False | 3 |
| ge20 | gt | P | T2 | stock | 37 | 37 | 8.54 | 7.28 | 8.54 | 11.23 | 3.54 | 5.54 | 3.14 | -3.61 | 3.61 | False | False | False | 4 |
| ge20 | gt | P | T6 | carve | 37 | 37 | 7.20 | 10.25 | 10.25 | 16.26 | 5.25 | 7.25 | -0.15 | -9.34 | 9.34 | False | False | False | 5 |
| ge20 | gt | P | T6 | stock | 37 | 37 | 7.20 | 10.25 | 10.25 | 16.26 | 5.25 | 7.25 | -0.15 | -9.34 | 9.34 | False | False | False | 6 |
| ge20 | gt | P | T6 | plane | 37 | 37 | 10.39 | 10.17 | 10.39 | 15.50 | 5.39 | 7.39 | -6.02 | -10.14 | 10.14 | False | False | False | 7 |
| ge20 | gt | P | T0 | stock | 37 | 37 | 13.24 | 7.09 | 13.24 | 18.66 | 8.24 | 10.24 | 13.24 | 6.88 | 13.24 | False | False | False | 8 |
| ge20 | gt | P | T0 | carve | 37 | 37 | 14.01 | 7.44 | 14.01 | 19.86 | 9.01 | 11.01 | 14.01 | 7.09 | 14.01 | False | False | False | 9 |
| ge20 | sam | B | T2 | plane | 37 | 37 | 7.67 | 6.31 | 7.67 | 12.32 | 2.67 | 4.67 | -3.19 | -4.17 | 4.17 | False | False | False | 1 |
| ge20 | sam | B | T0 | plane | 37 | 37 | 7.78 | 4.82 | 7.78 | 12.81 | 2.78 | 4.78 | -0.16 | 0.65 | 0.65 | False | False | False | 2 |
| ge20 | sam | B | T2 | stock | 37 | 37 | 10.85 | 11.41 | 11.41 | 19.48 | 6.41 | 8.41 | 4.52 | 0.92 | 4.52 | False | False | False | 3 |
| ge20 | sam | B | T6 | plane | 37 | 37 | 12.81 | 8.85 | 12.81 | 18.25 | 7.81 | 9.81 | -12.50 | -6.22 | 12.50 | False | False | False | 4 |
| ge20 | sam | B | T2 | carve | 37 | 37 | 10.85 | 13.26 | 13.26 | 19.48 | 8.26 | 10.26 | 4.52 | 3.86 | 4.52 | False | False | False | 5 |
| ge20 | sam | B | T0 | stock | 37 | 37 | 15.30 | 12.59 | 15.30 | 21.49 | 10.30 | 12.30 | 12.69 | 10.58 | 12.69 | False | False | False | 6 |
| ge20 | sam | B | T0 | carve | 37 | 37 | 15.69 | 13.19 | 15.69 | 23.79 | 10.69 | 12.69 | 14.58 | 10.63 | 14.58 | False | False | False | 7 |
| ge20 | sam | B | T6 | stock | 37 | 37 | 8.63 | 21.36 | 21.36 | 29.55 | 16.36 | 18.36 | -2.49 | -4.73 | 4.73 | False | False | False | 8 |
| ge20 | sam | B | T6 | carve | 37 | 37 | 10.45 | 22.13 | 22.13 | 29.55 | 17.13 | 19.13 | -0.60 | -1.76 | 1.76 | False | False | False | 9 |


## paths

| masks | rung | capture | sensor | n_items | n_plane_path | n_carve_path | plane_share | n_scenes | n_scenes_with_plane_item |
|---|---|---|---|---|---|---|---|---|---|
| gt | B | T0 | ip | 46 | 1 | 45 | 0.02 | 46 | 1 |
| gt | B | T0 | v3b | 46 | 1 | 45 | 0.02 | 46 | 1 |
| gt | B | T2 | ip | 46 | 1 | 45 | 0.02 | 46 | 1 |
| gt | B | T2 | v3b | 46 | 2 | 44 | 0.04 | 46 | 2 |
| gt | B | T6 | ip | 46 | 8 | 38 | 0.17 | 46 | 8 |
| gt | B | T6 | v3b | 46 | 9 | 37 | 0.20 | 46 | 9 |
| gt | NP | T0 | ip | 46 | 0 | 46 | 0.00 | 46 | 0 |
| gt | NP | T0 | v3b | 46 | 0 | 46 | 0.00 | 46 | 0 |
| gt | NP | T2 | ip | 46 | 0 | 46 | 0.00 | 46 | 0 |
| gt | NP | T2 | v3b | 46 | 0 | 46 | 0.00 | 46 | 0 |
| gt | NP | T6 | ip | 46 | 0 | 46 | 0.00 | 46 | 0 |
| gt | NP | T6 | v3b | 46 | 0 | 46 | 0.00 | 46 | 0 |
| gt | P | T0 | ip | 46 | 1 | 45 | 0.02 | 46 | 1 |
| gt | P | T0 | v3b | 46 | 1 | 45 | 0.02 | 46 | 1 |
| gt | P | T2 | ip | 46 | 0 | 46 | 0.00 | 46 | 0 |
| gt | P | T2 | v3b | 46 | 0 | 46 | 0.00 | 46 | 0 |
| gt | P | T6 | ip | 46 | 0 | 46 | 0.00 | 46 | 0 |
| gt | P | T6 | v3b | 46 | 0 | 46 | 0.00 | 46 | 0 |
| sam | B | T0 | ip | 46 | 1 | 45 | 0.02 | 46 | 1 |
| sam | B | T0 | v3b | 46 | 1 | 45 | 0.02 | 46 | 1 |
| sam | B | T2 | ip | 46 | 1 | 45 | 0.02 | 46 | 1 |
| sam | B | T2 | v3b | 46 | 1 | 45 | 0.02 | 46 | 1 |
| sam | B | T6 | ip | 46 | 8 | 38 | 0.17 | 46 | 8 |
| sam | B | T6 | v3b | 46 | 9 | 37 | 0.20 | 46 | 9 |


## items

(1104 rows: see round1_items.csv)


## budget

| masks | rung | capture | sensor | knob | component | n | median_pct | lo | hi | median_abs_pct | mse_share | median_offset_mm | off_lo | off_hi | median_abs_offset_mm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gt | B | T0 | ip | stock | support | 46 | 0.00 | -0.03 | 0.18 | 0.44 | -0.01 | 0.00 | -0.00 | 0.01 | 0.01 |
| gt | B | T0 | ip | stock | top | 46 | -1.39 | -2.30 | 0.13 | 2.67 | 0.07 | -0.04 | -0.06 | 0.00 | 0.08 |
| gt | B | T0 | ip | stock | side | 46 | -2.92 | -4.08 | -1.54 | 3.67 | 0.02 | -0.08 | -0.15 | -0.05 | 0.11 |
| gt | B | T0 | ip | stock | bottom_vis | 46 | 0.16 | 0.00 | 0.32 | 0.33 | 0.00 | 0.00 | 0.00 | 0.01 | 0.01 |
| gt | B | T0 | ip | stock | hidden | 46 | 11.53 | 8.44 | 15.71 | 11.53 | 0.52 | 0.38 | 0.20 | 0.48 | 0.38 |
| gt | B | T0 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T0 | ip | stock | far | 46 | 5.07 | 2.87 | 9.28 | 5.07 | 0.52 | 0.22 | 0.07 | 0.33 | 0.22 |
| gt | B | T0 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.01 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T0 | ip | stock | shell | 46 | 2.58 | 1.94 | 4.43 | 2.58 | 0.07 | 0.09 | 0.08 | 0.12 | 0.09 |
| gt | B | T0 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T0 | ip | stock | hidden_model | 46 | -6.45 | -8.22 | -4.75 | 6.45 | -0.17 | -0.17 | -0.19 | -0.16 | 0.17 |
| gt | B | T0 | ip | stock | residual | 46 | -0.00 | -0.09 | 0.03 | 0.14 | 0.00 | -0.00 | -0.00 | 0.00 | 0.00 |
| gt | B | T0 | ip | stock | total | 46 | 12.68 | 10.07 | 19.11 | 16.09 | 1.00 | 0.37 | 0.24 | 0.62 | 0.37 |
| gt | B | T0 | v3b | stock | support | 46 | -0.04 | -0.42 | 0.16 | 1.44 | 0.01 | -0.00 | -0.01 | 0.01 | 0.05 |
| gt | B | T0 | v3b | stock | top | 46 | -5.19 | -8.90 | -3.23 | 5.90 | 0.12 | -0.16 | -0.19 | -0.08 | 0.16 |
| gt | B | T0 | v3b | stock | side | 46 | -2.53 | -3.06 | -0.47 | 3.01 | 0.19 | -0.06 | -0.11 | -0.02 | 0.10 |
| gt | B | T0 | v3b | stock | bottom_vis | 46 | 0.13 | 0.01 | 0.41 | 0.46 | 0.01 | 0.01 | 0.00 | 0.01 | 0.01 |
| gt | B | T0 | v3b | stock | hidden | 46 | 9.59 | 7.65 | 12.44 | 9.59 | 0.30 | 0.38 | 0.18 | 0.51 | 0.38 |
| gt | B | T0 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T0 | v3b | stock | far | 46 | 6.02 | 3.36 | 9.06 | 6.02 | 0.43 | 0.24 | 0.08 | 0.33 | 0.24 |
| gt | B | T0 | v3b | stock | deep | 46 | -0.02 | -0.20 | 0.00 | 0.02 | -0.02 | -0.00 | -0.01 | 0.00 | 0.00 |
| gt | B | T0 | v3b | stock | shell | 46 | 3.79 | 2.85 | 5.07 | 3.79 | -0.03 | 0.12 | 0.09 | 0.14 | 0.12 |
| gt | B | T0 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T0 | v3b | stock | hidden_model | 46 | -6.47 | -8.57 | -5.08 | 6.47 | -0.01 | -0.18 | -0.19 | -0.16 | 0.18 |
| gt | B | T0 | v3b | stock | residual | 46 | -0.04 | -0.12 | 0.07 | 0.22 | 0.01 | -0.00 | -0.00 | 0.00 | 0.01 |
| gt | B | T0 | v3b | stock | total | 46 | 10.50 | 5.94 | 13.43 | 12.26 | 1.00 | 0.33 | 0.13 | 0.45 | 0.38 |
| gt | B | T2 | ip | stock | support | 46 | -0.00 | -0.23 | 0.06 | 0.65 | -0.05 | -0.00 | -0.01 | 0.00 | 0.02 |
| gt | B | T2 | ip | stock | top | 46 | -3.12 | -4.68 | -0.00 | 3.88 | 0.15 | -0.09 | -0.21 | -0.00 | 0.13 |
| gt | B | T2 | ip | stock | side | 46 | -4.08 | -4.84 | -1.71 | 4.42 | 0.21 | -0.10 | -0.19 | -0.03 | 0.14 |
| gt | B | T2 | ip | stock | bottom_vis | 46 | 0.90 | 0.03 | 2.44 | 2.42 | 0.09 | 0.02 | 0.00 | 0.05 | 0.05 |
| gt | B | T2 | ip | stock | hidden | 46 | 2.80 | 1.64 | 8.08 | 2.80 | 0.24 | 0.10 | 0.06 | 0.12 | 0.10 |
| gt | B | T2 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T2 | ip | stock | far | 46 | 1.51 | 0.74 | 3.30 | 1.51 | 0.43 | 0.05 | 0.02 | 0.10 | 0.05 |
| gt | B | T2 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T2 | ip | stock | shell | 46 | 5.32 | 3.47 | 7.59 | 5.32 | 0.07 | 0.16 | 0.11 | 0.18 | 0.16 |
| gt | B | T2 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.02 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T2 | ip | stock | hidden_model | 46 | -6.15 | -8.36 | -4.47 | 6.15 | -0.13 | -0.17 | -0.18 | -0.16 | 0.17 |
| gt | B | T2 | ip | stock | residual | 46 | 0.00 | -0.12 | 0.08 | 0.17 | 0.00 | -0.00 | -0.00 | 0.00 | 0.01 |
| gt | B | T2 | ip | stock | total | 46 | 4.53 | 1.77 | 13.39 | 9.37 | 1.00 | 0.13 | 0.06 | 0.31 | 0.33 |
| gt | B | T2 | v3b | stock | support | 46 | -0.31 | -1.83 | -0.00 | 2.21 | 0.06 | -0.01 | -0.06 | -0.00 | 0.06 |
| gt | B | T2 | v3b | stock | top | 46 | -9.28 | -13.17 | -6.46 | 9.28 | 0.38 | -0.26 | -0.31 | -0.24 | 0.26 |
| gt | B | T2 | v3b | stock | side | 46 | -4.64 | -9.95 | -3.05 | 6.05 | 0.41 | -0.16 | -0.24 | -0.10 | 0.18 |
| gt | B | T2 | v3b | stock | bottom_vis | 46 | 1.97 | -0.03 | 3.33 | 3.46 | 0.06 | 0.05 | -0.00 | 0.13 | 0.10 |
| gt | B | T2 | v3b | stock | hidden | 46 | 1.22 | 0.19 | 2.14 | 2.06 | 0.12 | 0.04 | 0.00 | 0.09 | 0.06 |
| gt | B | T2 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T2 | v3b | stock | far | 46 | 3.09 | 1.30 | 4.08 | 3.09 | 0.04 | 0.08 | 0.03 | 0.19 | 0.08 |
| gt | B | T2 | v3b | stock | deep | 46 | -0.28 | -1.31 | -0.08 | 0.28 | 0.05 | -0.01 | -0.04 | -0.00 | 0.01 |
| gt | B | T2 | v3b | stock | shell | 46 | 8.11 | 6.91 | 9.40 | 8.11 | -0.22 | 0.23 | 0.19 | 0.26 | 0.23 |
| gt | B | T2 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T2 | v3b | stock | hidden_model | 46 | -6.63 | -7.90 | -4.93 | 6.63 | 0.12 | -0.17 | -0.19 | -0.15 | 0.17 |
| gt | B | T2 | v3b | stock | residual | 46 | 0.01 | -0.06 | 0.06 | 0.16 | 0.01 | 0.00 | -0.00 | 0.00 | 0.00 |
| gt | B | T2 | v3b | stock | total | 46 | -3.65 | -15.91 | 3.55 | 13.18 | 1.00 | -0.14 | -0.32 | 0.13 | 0.41 |
| gt | B | T6 | ip | stock | support | 46 | -0.21 | -1.09 | 0.02 | 2.57 | -0.06 | -0.01 | -0.03 | 0.00 | 0.06 |
| gt | B | T6 | ip | stock | top | 46 | -3.44 | -5.54 | -2.05 | 5.59 | 0.12 | -0.11 | -0.20 | -0.04 | 0.16 |
| gt | B | T6 | ip | stock | side | 46 | -3.32 | -5.37 | -0.61 | 5.45 | 0.23 | -0.08 | -0.17 | -0.01 | 0.15 |
| gt | B | T6 | ip | stock | bottom_vis | 46 | 0.69 | 0.24 | 1.99 | 1.87 | 0.10 | 0.01 | 0.00 | 0.06 | 0.05 |
| gt | B | T6 | ip | stock | hidden | 46 | 1.25 | 1.05 | 3.42 | 2.32 | 0.10 | 0.05 | 0.03 | 0.07 | 0.06 |
| gt | B | T6 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T6 | ip | stock | far | 46 | 1.80 | 1.19 | 8.33 | 1.80 | 0.22 | 0.08 | 0.03 | 0.20 | 0.08 |
| gt | B | T6 | ip | stock | deep | 46 | 0.00 | -0.01 | 0.00 | 0.00 | 0.05 | 0.00 | -0.00 | 0.00 | 0.00 |
| gt | B | T6 | ip | stock | shell | 46 | 5.40 | 3.36 | 7.71 | 5.40 | 0.18 | 0.17 | 0.12 | 0.20 | 0.17 |
| gt | B | T6 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.08 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T6 | ip | stock | hidden_model | 46 | -6.97 | -12.45 | -4.26 | 6.97 | -0.01 | -0.18 | -0.20 | -0.16 | 0.18 |
| gt | B | T6 | ip | stock | residual | 46 | 0.02 | -0.05 | 0.08 | 0.12 | -0.00 | 0.00 | -0.00 | 0.00 | 0.00 |
| gt | B | T6 | ip | stock | total | 46 | -0.08 | -4.14 | 4.66 | 6.99 | 1.00 | -0.00 | -0.07 | 0.11 | 0.20 |
| gt | B | T6 | v3b | stock | support | 46 | -0.87 | -4.11 | -0.01 | 4.96 | 0.07 | -0.04 | -0.10 | -0.00 | 0.13 |
| gt | B | T6 | v3b | stock | top | 46 | -6.95 | -8.31 | -3.84 | 7.80 | 0.25 | -0.20 | -0.24 | -0.11 | 0.23 |
| gt | B | T6 | v3b | stock | side | 46 | -3.00 | -6.67 | 0.41 | 7.31 | 0.29 | -0.08 | -0.21 | 0.02 | 0.21 |
| gt | B | T6 | v3b | stock | bottom_vis | 46 | 1.41 | 0.01 | 3.29 | 3.35 | 0.09 | 0.02 | 0.00 | 0.13 | 0.10 |
| gt | B | T6 | v3b | stock | hidden | 46 | 0.92 | 0.48 | 1.85 | 1.43 | 0.14 | 0.03 | 0.01 | 0.04 | 0.04 |
| gt | B | T6 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T6 | v3b | stock | far | 46 | 4.23 | 2.29 | 7.20 | 4.23 | 0.00 | 0.16 | 0.04 | 0.24 | 0.16 |
| gt | B | T6 | v3b | stock | deep | 46 | -0.15 | -0.33 | -0.00 | 0.15 | 0.16 | -0.00 | -0.01 | -0.00 | 0.00 |
| gt | B | T6 | v3b | stock | shell | 46 | 8.05 | 6.84 | 10.67 | 8.05 | -0.07 | 0.27 | 0.16 | 0.33 | 0.27 |
| gt | B | T6 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T6 | v3b | stock | hidden_model | 46 | -6.96 | -13.98 | -4.76 | 6.96 | 0.06 | -0.19 | -0.25 | -0.17 | 0.19 |
| gt | B | T6 | v3b | stock | residual | 46 | 0.01 | -0.06 | 0.10 | 0.20 | -0.00 | 0.00 | -0.00 | 0.00 | 0.00 |
| gt | B | T6 | v3b | stock | total | 46 | -1.23 | -7.87 | 4.68 | 10.65 | 1.00 | -0.04 | -0.29 | 0.13 | 0.33 |
| gt | NP | T0 | ip | stock | support | 46 | 0.00 | 0.00 | 0.11 | 0.08 | 0.07 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | ip | stock | top | 46 | -0.39 | -0.93 | 0.14 | 0.61 | -0.04 | -0.01 | -0.03 | 0.00 | 0.02 |
| gt | NP | T0 | ip | stock | side | 46 | -2.15 | -3.04 | -1.55 | 2.15 | -0.12 | -0.08 | -0.09 | -0.05 | 0.08 |
| gt | NP | T0 | ip | stock | bottom_vis | 46 | -0.01 | -0.04 | 0.00 | 0.05 | -0.03 | -0.00 | -0.00 | 0.00 | 0.00 |
| gt | NP | T0 | ip | stock | hidden | 46 | 12.34 | 8.39 | 16.74 | 12.34 | 0.74 | 0.38 | 0.24 | 0.45 | 0.38 |
| gt | NP | T0 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | ip | stock | far | 46 | 2.85 | 1.39 | 4.37 | 2.85 | 0.58 | 0.07 | 0.03 | 0.17 | 0.07 |
| gt | NP | T0 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.01 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | ip | stock | shell | 46 | 1.00 | 0.51 | 1.42 | 1.00 | 0.05 | 0.03 | 0.02 | 0.03 | 0.03 |
| gt | NP | T0 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | ip | stock | hidden_model | 46 | -5.63 | -6.59 | -4.18 | 5.63 | -0.23 | -0.15 | -0.17 | -0.14 | 0.15 |
| gt | NP | T0 | ip | stock | residual | 46 | 0.05 | -0.06 | 0.18 | 0.32 | -0.01 | 0.00 | -0.00 | 0.01 | 0.01 |
| gt | NP | T0 | ip | stock | total | 46 | 9.22 | 6.62 | 17.39 | 9.43 | 1.00 | 0.27 | 0.16 | 0.43 | 0.27 |
| gt | NP | T0 | v3b | stock | support | 46 | 0.00 | 0.00 | 0.11 | 0.08 | 0.07 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | v3b | stock | top | 46 | -0.39 | -0.93 | 0.14 | 0.61 | -0.04 | -0.01 | -0.03 | 0.00 | 0.02 |
| gt | NP | T0 | v3b | stock | side | 46 | -2.15 | -3.04 | -1.55 | 2.15 | -0.12 | -0.08 | -0.09 | -0.05 | 0.08 |
| gt | NP | T0 | v3b | stock | bottom_vis | 46 | -0.01 | -0.04 | 0.00 | 0.05 | -0.03 | -0.00 | -0.00 | 0.00 | 0.00 |
| gt | NP | T0 | v3b | stock | hidden | 46 | 12.34 | 8.39 | 16.74 | 12.34 | 0.74 | 0.38 | 0.24 | 0.45 | 0.38 |
| gt | NP | T0 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | v3b | stock | far | 46 | 2.85 | 1.39 | 4.37 | 2.85 | 0.58 | 0.07 | 0.03 | 0.17 | 0.07 |
| gt | NP | T0 | v3b | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.01 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | v3b | stock | shell | 46 | 1.00 | 0.51 | 1.42 | 1.00 | 0.05 | 0.03 | 0.02 | 0.03 | 0.03 |
| gt | NP | T0 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | v3b | stock | hidden_model | 46 | -5.63 | -6.59 | -4.18 | 5.63 | -0.23 | -0.15 | -0.17 | -0.14 | 0.15 |
| gt | NP | T0 | v3b | stock | residual | 46 | 0.05 | -0.06 | 0.18 | 0.32 | -0.01 | 0.00 | -0.00 | 0.01 | 0.01 |
| gt | NP | T0 | v3b | stock | total | 46 | 9.22 | 6.62 | 17.39 | 9.43 | 1.00 | 0.27 | 0.16 | 0.43 | 0.27 |
| gt | NP | T2 | ip | stock | support | 46 | 0.00 | 0.00 | 0.12 | 0.08 | -0.10 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | ip | stock | top | 46 | -1.34 | -3.61 | -0.93 | 1.34 | 0.16 | -0.06 | -0.07 | -0.03 | 0.06 |
| gt | NP | T2 | ip | stock | side | 46 | -2.57 | -4.12 | -1.73 | 2.57 | 0.20 | -0.09 | -0.10 | -0.07 | 0.09 |
| gt | NP | T2 | ip | stock | bottom_vis | 46 | -0.09 | -0.30 | 0.01 | 0.36 | -0.00 | -0.00 | -0.01 | 0.00 | 0.01 |
| gt | NP | T2 | ip | stock | hidden | 46 | 3.18 | 2.12 | 6.72 | 3.18 | 0.10 | 0.08 | 0.06 | 0.11 | 0.08 |
| gt | NP | T2 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | ip | stock | far | 46 | 0.34 | 0.01 | 0.82 | 0.34 | 0.35 | 0.01 | 0.00 | 0.03 | 0.01 |
| gt | NP | T2 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | ip | stock | shell | 46 | -0.08 | -0.31 | 0.36 | 0.68 | -0.05 | -0.00 | -0.01 | 0.01 | 0.02 |
| gt | NP | T2 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | ip | stock | hidden_model | 46 | -5.48 | -6.41 | -4.10 | 5.48 | 0.28 | -0.15 | -0.16 | -0.13 | 0.15 |
| gt | NP | T2 | ip | stock | residual | 46 | 0.02 | -0.16 | 0.14 | 0.43 | 0.04 | 0.00 | -0.01 | 0.01 | 0.01 |
| gt | NP | T2 | ip | stock | total | 46 | -2.31 | -5.66 | 2.40 | 6.58 | 1.00 | -0.06 | -0.17 | 0.07 | 0.18 |
| gt | NP | T2 | v3b | stock | support | 46 | 0.00 | 0.00 | 0.12 | 0.08 | -0.10 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | v3b | stock | top | 46 | -1.34 | -3.61 | -0.93 | 1.34 | 0.16 | -0.06 | -0.07 | -0.03 | 0.06 |
| gt | NP | T2 | v3b | stock | side | 46 | -2.57 | -4.12 | -1.73 | 2.57 | 0.20 | -0.09 | -0.10 | -0.07 | 0.09 |
| gt | NP | T2 | v3b | stock | bottom_vis | 46 | -0.09 | -0.30 | 0.01 | 0.36 | -0.00 | -0.00 | -0.01 | 0.00 | 0.01 |
| gt | NP | T2 | v3b | stock | hidden | 46 | 3.18 | 2.12 | 6.72 | 3.18 | 0.10 | 0.08 | 0.06 | 0.11 | 0.08 |
| gt | NP | T2 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | v3b | stock | far | 46 | 0.34 | 0.01 | 0.82 | 0.34 | 0.35 | 0.01 | 0.00 | 0.03 | 0.01 |
| gt | NP | T2 | v3b | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | v3b | stock | shell | 46 | -0.08 | -0.31 | 0.36 | 0.68 | -0.05 | -0.00 | -0.01 | 0.01 | 0.02 |
| gt | NP | T2 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | v3b | stock | hidden_model | 46 | -5.48 | -6.41 | -4.10 | 5.48 | 0.28 | -0.15 | -0.16 | -0.13 | 0.15 |
| gt | NP | T2 | v3b | stock | residual | 46 | 0.02 | -0.16 | 0.14 | 0.43 | 0.04 | 0.00 | -0.01 | 0.01 | 0.01 |
| gt | NP | T2 | v3b | stock | total | 46 | -2.31 | -5.66 | 2.40 | 6.58 | 1.00 | -0.06 | -0.17 | 0.07 | 0.18 |
| gt | NP | T6 | ip | stock | support | 46 | 0.00 | 0.00 | 0.13 | 0.09 | -0.14 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | ip | stock | top | 46 | -1.58 | -4.41 | -1.30 | 1.58 | 0.24 | -0.07 | -0.08 | -0.04 | 0.07 |
| gt | NP | T6 | ip | stock | side | 46 | -2.48 | -3.41 | -1.79 | 2.48 | 0.26 | -0.08 | -0.10 | -0.06 | 0.08 |
| gt | NP | T6 | ip | stock | bottom_vis | 46 | -0.38 | -0.69 | -0.10 | 0.67 | 0.04 | -0.01 | -0.02 | -0.00 | 0.02 |
| gt | NP | T6 | ip | stock | hidden | 46 | 2.80 | 1.83 | 6.10 | 2.80 | 0.03 | 0.06 | 0.05 | 0.11 | 0.06 |
| gt | NP | T6 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | ip | stock | far | 46 | 0.17 | 0.00 | 0.78 | 0.17 | 0.23 | 0.01 | 0.00 | 0.02 | 0.01 |
| gt | NP | T6 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.03 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | ip | stock | shell | 46 | 0.27 | 0.12 | 0.65 | 0.27 | -0.04 | 0.01 | 0.00 | 0.01 | 0.01 |
| gt | NP | T6 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | ip | stock | hidden_model | 46 | -5.48 | -6.27 | -4.11 | 5.48 | 0.35 | -0.15 | -0.16 | -0.14 | 0.15 |
| gt | NP | T6 | ip | stock | residual | 46 | 0.02 | -0.15 | 0.17 | 0.30 | 0.00 | 0.00 | -0.01 | 0.01 | 0.01 |
| gt | NP | T6 | ip | stock | total | 46 | -3.51 | -6.66 | 0.52 | 6.58 | 1.00 | -0.08 | -0.20 | 0.03 | 0.20 |
| gt | NP | T6 | v3b | stock | support | 46 | 0.00 | 0.00 | 0.13 | 0.09 | -0.14 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | v3b | stock | top | 46 | -1.58 | -4.41 | -1.30 | 1.58 | 0.24 | -0.07 | -0.08 | -0.04 | 0.07 |
| gt | NP | T6 | v3b | stock | side | 46 | -2.48 | -3.41 | -1.79 | 2.48 | 0.26 | -0.08 | -0.10 | -0.06 | 0.08 |
| gt | NP | T6 | v3b | stock | bottom_vis | 46 | -0.38 | -0.69 | -0.10 | 0.67 | 0.04 | -0.01 | -0.02 | -0.00 | 0.02 |
| gt | NP | T6 | v3b | stock | hidden | 46 | 2.80 | 1.83 | 6.10 | 2.80 | 0.03 | 0.06 | 0.05 | 0.11 | 0.06 |
| gt | NP | T6 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | v3b | stock | far | 46 | 0.17 | 0.00 | 0.78 | 0.17 | 0.23 | 0.01 | 0.00 | 0.02 | 0.01 |
| gt | NP | T6 | v3b | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.03 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | v3b | stock | shell | 46 | 0.27 | 0.12 | 0.65 | 0.27 | -0.04 | 0.01 | 0.00 | 0.01 | 0.01 |
| gt | NP | T6 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | v3b | stock | hidden_model | 46 | -5.48 | -6.27 | -4.11 | 5.48 | 0.35 | -0.15 | -0.16 | -0.14 | 0.15 |
| gt | NP | T6 | v3b | stock | residual | 46 | 0.02 | -0.15 | 0.17 | 0.30 | 0.00 | 0.00 | -0.01 | 0.01 | 0.01 |
| gt | NP | T6 | v3b | stock | total | 46 | -3.51 | -6.66 | 0.52 | 6.58 | 1.00 | -0.08 | -0.20 | 0.03 | 0.20 |
| gt | P | T0 | ip | stock | support | 46 | 0.01 | 0.00 | 0.16 | 0.06 | 0.03 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | ip | stock | top | 46 | -2.29 | -3.92 | -1.55 | 2.59 | -0.04 | -0.08 | -0.10 | -0.04 | 0.09 |
| gt | P | T0 | ip | stock | side | 46 | -3.57 | -4.90 | -2.46 | 3.57 | -0.08 | -0.10 | -0.19 | -0.06 | 0.11 |
| gt | P | T0 | ip | stock | bottom_vis | 46 | 0.01 | -0.01 | 0.09 | 0.17 | -0.02 | 0.00 | -0.00 | 0.00 | 0.01 |
| gt | P | T0 | ip | stock | hidden | 46 | 13.33 | 10.31 | 18.51 | 13.33 | 0.69 | 0.42 | 0.32 | 0.52 | 0.42 |
| gt | P | T0 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | ip | stock | far | 46 | 4.87 | 2.97 | 9.37 | 4.87 | 0.55 | 0.19 | 0.07 | 0.32 | 0.19 |
| gt | P | T0 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.01 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | ip | stock | shell | 46 | 2.37 | 1.78 | 4.05 | 2.37 | 0.12 | 0.08 | 0.07 | 0.10 | 0.08 |
| gt | P | T0 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | ip | stock | hidden_model | 46 | -6.23 | -8.18 | -4.66 | 6.23 | -0.23 | -0.17 | -0.18 | -0.16 | 0.17 |
| gt | P | T0 | ip | stock | residual | 46 | 0.01 | -0.13 | 0.18 | 0.22 | -0.01 | 0.00 | -0.00 | 0.00 | 0.01 |
| gt | P | T0 | ip | stock | total | 46 | 12.55 | 9.25 | 18.16 | 13.08 | 1.00 | 0.35 | 0.16 | 0.60 | 0.35 |
| gt | P | T0 | v3b | stock | support | 46 | 0.00 | -0.07 | 0.02 | 0.38 | -0.00 | 0.00 | -0.00 | 0.00 | 0.01 |
| gt | P | T0 | v3b | stock | top | 46 | -7.99 | -11.05 | -3.46 | 7.99 | 0.23 | -0.17 | -0.23 | -0.13 | 0.17 |
| gt | P | T0 | v3b | stock | side | 46 | -4.79 | -8.62 | -2.21 | 4.79 | 0.24 | -0.13 | -0.18 | -0.08 | 0.14 |
| gt | P | T0 | v3b | stock | bottom_vis | 46 | 0.07 | 0.00 | 0.16 | 0.29 | -0.01 | 0.00 | 0.00 | 0.01 | 0.01 |
| gt | P | T0 | v3b | stock | hidden | 46 | 10.78 | 9.49 | 14.63 | 10.78 | 0.22 | 0.37 | 0.25 | 0.45 | 0.37 |
| gt | P | T0 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | v3b | stock | far | 46 | 4.53 | 2.52 | 7.60 | 4.53 | 0.38 | 0.18 | 0.05 | 0.26 | 0.18 |
| gt | P | T0 | v3b | stock | deep | 46 | -0.10 | -0.42 | 0.00 | 0.10 | -0.01 | -0.00 | -0.01 | 0.00 | 0.00 |
| gt | P | T0 | v3b | stock | shell | 46 | 3.84 | 2.60 | 5.79 | 3.84 | -0.10 | 0.11 | 0.09 | 0.13 | 0.11 |
| gt | P | T0 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | v3b | stock | hidden_model | 46 | -6.16 | -8.22 | -4.74 | 6.16 | 0.07 | -0.18 | -0.18 | -0.16 | 0.18 |
| gt | P | T0 | v3b | stock | residual | 46 | -0.02 | -0.18 | 0.10 | 0.27 | -0.03 | -0.00 | -0.00 | 0.00 | 0.01 |
| gt | P | T0 | v3b | stock | total | 46 | 5.49 | 1.98 | 7.66 | 8.03 | 1.00 | 0.16 | 0.04 | 0.25 | 0.25 |
| gt | P | T2 | ip | stock | support | 46 | 0.00 | 0.00 | 0.13 | 0.05 | -0.09 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | ip | stock | top | 46 | -5.68 | -8.70 | -5.06 | 5.68 | 0.13 | -0.18 | -0.25 | -0.14 | 0.18 |
| gt | P | T2 | ip | stock | side | 46 | -5.75 | -6.93 | -3.82 | 5.75 | 0.16 | -0.16 | -0.23 | -0.09 | 0.16 |
| gt | P | T2 | ip | stock | bottom_vis | 46 | 0.57 | 0.00 | 1.40 | 1.58 | 0.04 | 0.03 | 0.00 | 0.04 | 0.05 |
| gt | P | T2 | ip | stock | hidden | 46 | 5.86 | 3.39 | 10.79 | 5.86 | 0.35 | 0.12 | 0.10 | 0.21 | 0.12 |
| gt | P | T2 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | ip | stock | far | 46 | 1.85 | 0.81 | 4.23 | 1.85 | 0.42 | 0.06 | 0.02 | 0.10 | 0.06 |
| gt | P | T2 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | ip | stock | shell | 46 | 4.45 | 3.81 | 6.07 | 4.45 | 0.04 | 0.15 | 0.11 | 0.18 | 0.15 |
| gt | P | T2 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | ip | stock | hidden_model | 46 | -5.85 | -7.24 | -4.34 | 5.85 | -0.08 | -0.16 | -0.18 | -0.15 | 0.16 |
| gt | P | T2 | ip | stock | residual | 46 | -0.04 | -0.09 | 0.13 | 0.26 | 0.01 | -0.00 | -0.00 | 0.01 | 0.01 |
| gt | P | T2 | ip | stock | total | 46 | 2.89 | -2.42 | 6.76 | 8.88 | 1.00 | 0.07 | -0.05 | 0.15 | 0.24 |
| gt | P | T2 | v3b | stock | support | 46 | 0.00 | -0.02 | 0.04 | 0.48 | -0.00 | 0.00 | -0.00 | 0.00 | 0.01 |
| gt | P | T2 | v3b | stock | top | 46 | -11.21 | -15.77 | -7.23 | 11.21 | 0.39 | -0.29 | -0.33 | -0.26 | 0.29 |
| gt | P | T2 | v3b | stock | side | 46 | -7.57 | -13.04 | -4.50 | 7.57 | 0.45 | -0.24 | -0.28 | -0.15 | 0.24 |
| gt | P | T2 | v3b | stock | bottom_vis | 46 | 1.54 | 0.03 | 3.09 | 3.38 | 0.05 | 0.06 | 0.00 | 0.11 | 0.11 |
| gt | P | T2 | v3b | stock | hidden | 46 | 2.19 | 1.29 | 5.83 | 4.36 | 0.06 | 0.10 | 0.03 | 0.18 | 0.11 |
| gt | P | T2 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | v3b | stock | far | 46 | 2.55 | 1.16 | 4.15 | 2.55 | -0.00 | 0.09 | 0.03 | 0.16 | 0.09 |
| gt | P | T2 | v3b | stock | deep | 46 | -0.46 | -2.09 | -0.16 | 0.46 | 0.09 | -0.01 | -0.06 | -0.00 | 0.01 |
| gt | P | T2 | v3b | stock | shell | 46 | 7.66 | 6.06 | 9.85 | 7.66 | -0.21 | 0.20 | 0.16 | 0.23 | 0.20 |
| gt | P | T2 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | v3b | stock | hidden_model | 46 | -6.09 | -7.48 | -4.44 | 6.09 | 0.14 | -0.16 | -0.18 | -0.14 | 0.16 |
| gt | P | T2 | v3b | stock | residual | 46 | -0.05 | -0.47 | 0.08 | 0.42 | 0.03 | -0.00 | -0.01 | 0.00 | 0.01 |
| gt | P | T2 | v3b | stock | total | 46 | -4.38 | -13.38 | -2.28 | 10.71 | 1.00 | -0.15 | -0.30 | -0.09 | 0.30 |
| gt | P | T6 | ip | stock | support | 46 | 0.00 | 0.00 | 0.07 | 0.04 | -0.09 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | ip | stock | top | 46 | -6.88 | -9.86 | -5.45 | 6.88 | 0.38 | -0.20 | -0.25 | -0.17 | 0.20 |
| gt | P | T6 | ip | stock | side | 46 | -5.58 | -6.89 | -4.38 | 5.58 | 0.36 | -0.17 | -0.24 | -0.10 | 0.17 |
| gt | P | T6 | ip | stock | bottom_vis | 46 | 0.48 | -0.19 | 0.92 | 1.78 | 0.06 | 0.01 | -0.01 | 0.05 | 0.06 |
| gt | P | T6 | ip | stock | hidden | 46 | 6.01 | 3.07 | 8.47 | 6.01 | 0.05 | 0.11 | 0.08 | 0.17 | 0.11 |
| gt | P | T6 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | ip | stock | far | 46 | 1.08 | 0.54 | 2.56 | 1.08 | 0.19 | 0.04 | 0.02 | 0.07 | 0.04 |
| gt | P | T6 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.03 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | ip | stock | shell | 46 | 4.47 | 3.24 | 5.90 | 4.47 | -0.13 | 0.13 | 0.12 | 0.13 | 0.13 |
| gt | P | T6 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | ip | stock | hidden_model | 46 | -5.68 | -6.97 | -4.19 | 5.68 | 0.15 | -0.15 | -0.16 | -0.14 | 0.15 |
| gt | P | T6 | ip | stock | residual | 46 | -0.07 | -0.11 | 0.02 | 0.21 | 0.01 | -0.00 | -0.01 | 0.00 | 0.01 |
| gt | P | T6 | ip | stock | total | 46 | -1.71 | -6.72 | 5.20 | 8.46 | 1.00 | -0.07 | -0.22 | 0.13 | 0.27 |
| gt | P | T6 | v3b | stock | support | 46 | 0.00 | -0.40 | 0.02 | 0.67 | 0.05 | 0.00 | -0.01 | 0.00 | 0.02 |
| gt | P | T6 | v3b | stock | top | 46 | -13.97 | -17.39 | -10.93 | 13.97 | 0.45 | -0.34 | -0.38 | -0.31 | 0.34 |
| gt | P | T6 | v3b | stock | side | 46 | -10.70 | -14.87 | -5.43 | 10.70 | 0.46 | -0.26 | -0.35 | -0.19 | 0.26 |
| gt | P | T6 | v3b | stock | bottom_vis | 46 | 1.24 | 0.13 | 2.52 | 3.40 | 0.07 | 0.04 | 0.00 | 0.10 | 0.10 |
| gt | P | T6 | v3b | stock | hidden | 46 | 2.38 | 0.99 | 4.80 | 3.18 | 0.00 | 0.08 | 0.03 | 0.14 | 0.09 |
| gt | P | T6 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | v3b | stock | far | 46 | 1.68 | 0.58 | 2.93 | 1.68 | -0.08 | 0.05 | 0.03 | 0.10 | 0.05 |
| gt | P | T6 | v3b | stock | deep | 46 | -0.88 | -2.60 | -0.16 | 0.88 | 0.08 | -0.02 | -0.06 | -0.00 | 0.02 |
| gt | P | T6 | v3b | stock | shell | 46 | 6.41 | 5.12 | 7.39 | 6.41 | -0.20 | 0.17 | 0.14 | 0.20 | 0.17 |
| gt | P | T6 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | v3b | stock | hidden_model | 46 | -5.73 | -6.54 | -4.05 | 5.73 | 0.16 | -0.16 | -0.18 | -0.13 | 0.16 |
| gt | P | T6 | v3b | stock | residual | 46 | 0.06 | -0.07 | 0.25 | 0.34 | -0.01 | 0.00 | -0.00 | 0.01 | 0.01 |
| gt | P | T6 | v3b | stock | total | 46 | -13.47 | -22.99 | -6.21 | 14.87 | 1.00 | -0.36 | -0.45 | -0.25 | 0.39 |
| sam | B | T0 | ip | stock | support | 46 | 0.00 | -0.07 | 0.13 | 0.56 | -0.01 | 0.00 | -0.00 | 0.00 | 0.01 |
| sam | B | T0 | ip | stock | top | 46 | -1.73 | -2.66 | 0.07 | 2.84 | 0.10 | -0.04 | -0.11 | 0.00 | 0.10 |
| sam | B | T0 | ip | stock | side | 46 | -3.75 | -4.73 | -1.80 | 4.54 | 0.05 | -0.11 | -0.18 | -0.06 | 0.14 |
| sam | B | T0 | ip | stock | bottom_vis | 46 | 0.09 | 0.00 | 0.28 | 0.29 | 0.00 | 0.00 | 0.00 | 0.01 | 0.01 |
| sam | B | T0 | ip | stock | hidden | 46 | 10.71 | 7.50 | 15.05 | 11.26 | 0.46 | 0.37 | 0.17 | 0.51 | 0.38 |
| sam | B | T0 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T0 | ip | stock | far | 46 | 4.07 | 2.56 | 9.10 | 4.07 | 0.39 | 0.20 | 0.08 | 0.32 | 0.20 |
| sam | B | T0 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.07 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T0 | ip | stock | shell | 46 | 2.63 | 1.76 | 4.07 | 2.63 | 0.06 | 0.09 | 0.08 | 0.11 | 0.09 |
| sam | B | T0 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T0 | ip | stock | hidden_model | 46 | -6.28 | -8.12 | -4.49 | 6.28 | -0.13 | -0.17 | -0.18 | -0.15 | 0.17 |
| sam | B | T0 | ip | stock | residual | 46 | 0.00 | -0.13 | 0.08 | 0.20 | 0.00 | 0.00 | -0.00 | 0.00 | 0.01 |
| sam | B | T0 | ip | stock | total | 46 | 12.55 | 9.35 | 19.89 | 18.22 | 1.00 | 0.35 | 0.22 | 0.62 | 0.47 |
| sam | B | T0 | v3b | stock | support | 46 | -0.02 | -0.20 | 0.15 | 1.46 | 0.00 | -0.00 | -0.01 | 0.01 | 0.05 |
| sam | B | T0 | v3b | stock | top | 46 | -5.79 | -9.29 | -3.22 | 5.84 | 0.15 | -0.17 | -0.20 | -0.08 | 0.17 |
| sam | B | T0 | v3b | stock | side | 46 | -2.70 | -5.09 | -0.31 | 3.22 | 0.18 | -0.07 | -0.11 | -0.02 | 0.11 |
| sam | B | T0 | v3b | stock | bottom_vis | 46 | 0.14 | 0.02 | 0.35 | 0.52 | 0.01 | 0.01 | 0.00 | 0.01 | 0.01 |
| sam | B | T0 | v3b | stock | hidden | 46 | 9.69 | 8.19 | 12.57 | 9.92 | 0.29 | 0.37 | 0.15 | 0.49 | 0.39 |
| sam | B | T0 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T0 | v3b | stock | far | 46 | 6.14 | 3.56 | 9.43 | 6.14 | 0.35 | 0.23 | 0.07 | 0.33 | 0.23 |
| sam | B | T0 | v3b | stock | deep | 46 | -0.06 | -0.35 | 0.00 | 0.06 | 0.05 | -0.00 | -0.01 | 0.00 | 0.00 |
| sam | B | T0 | v3b | stock | shell | 46 | 3.61 | 2.58 | 5.28 | 3.61 | -0.02 | 0.10 | 0.08 | 0.14 | 0.10 |
| sam | B | T0 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T0 | v3b | stock | hidden_model | 46 | -6.35 | -8.38 | -4.93 | 6.35 | -0.02 | -0.18 | -0.19 | -0.17 | 0.18 |
| sam | B | T0 | v3b | stock | residual | 46 | -0.03 | -0.11 | 0.03 | 0.16 | 0.00 | -0.00 | -0.00 | 0.00 | 0.00 |
| sam | B | T0 | v3b | stock | total | 46 | 10.39 | 6.63 | 13.84 | 13.59 | 1.00 | 0.32 | 0.16 | 0.46 | 0.41 |
| sam | B | T2 | ip | stock | support | 46 | -0.00 | -0.16 | 0.06 | 0.56 | -0.03 | -0.00 | -0.01 | 0.00 | 0.02 |
| sam | B | T2 | ip | stock | top | 46 | -3.37 | -4.68 | -0.62 | 3.81 | 0.24 | -0.10 | -0.22 | -0.02 | 0.13 |
| sam | B | T2 | ip | stock | side | 46 | -4.73 | -6.88 | -2.63 | 5.57 | 0.29 | -0.15 | -0.26 | -0.07 | 0.18 |
| sam | B | T2 | ip | stock | bottom_vis | 46 | 0.39 | -0.27 | 0.90 | 2.34 | 0.09 | 0.01 | -0.01 | 0.03 | 0.05 |
| sam | B | T2 | ip | stock | hidden | 46 | 2.37 | 1.47 | 6.77 | 3.20 | 0.20 | 0.08 | 0.03 | 0.12 | 0.09 |
| sam | B | T2 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T2 | ip | stock | far | 46 | 1.67 | 0.69 | 3.82 | 1.67 | 0.10 | 0.05 | 0.02 | 0.10 | 0.05 |
| sam | B | T2 | ip | stock | deep | 46 | 0.00 | -0.02 | 0.00 | 0.00 | 0.15 | 0.00 | -0.00 | 0.00 | 0.00 |
| sam | B | T2 | ip | stock | shell | 46 | 4.49 | 3.24 | 7.03 | 4.49 | -0.04 | 0.14 | 0.12 | 0.19 | 0.14 |
| sam | B | T2 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.01 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T2 | ip | stock | hidden_model | 46 | -5.88 | -7.76 | -3.71 | 5.88 | 0.00 | -0.16 | -0.17 | -0.15 | 0.16 |
| sam | B | T2 | ip | stock | residual | 46 | -0.02 | -0.09 | 0.02 | 0.17 | 0.01 | -0.00 | -0.00 | 0.00 | 0.00 |
| sam | B | T2 | ip | stock | total | 46 | 4.19 | -6.61 | 9.18 | 13.59 | 1.00 | 0.09 | -0.26 | 0.30 | 0.37 |
| sam | B | T2 | v3b | stock | support | 46 | -0.35 | -2.18 | -0.03 | 2.26 | 0.04 | -0.01 | -0.06 | -0.00 | 0.07 |
| sam | B | T2 | v3b | stock | top | 46 | -9.09 | -13.62 | -6.48 | 9.09 | 0.30 | -0.26 | -0.32 | -0.23 | 0.26 |
| sam | B | T2 | v3b | stock | side | 46 | -5.45 | -12.04 | -2.79 | 5.60 | 0.31 | -0.16 | -0.30 | -0.09 | 0.16 |
| sam | B | T2 | v3b | stock | bottom_vis | 46 | 0.87 | -0.54 | 2.62 | 3.50 | 0.05 | 0.03 | -0.01 | 0.09 | 0.10 |
| sam | B | T2 | v3b | stock | hidden | 46 | 0.65 | -0.28 | 2.05 | 2.17 | 0.10 | 0.02 | -0.01 | 0.08 | 0.07 |
| sam | B | T2 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T2 | v3b | stock | far | 46 | 2.25 | 1.17 | 3.67 | 2.25 | 0.03 | 0.06 | 0.03 | 0.18 | 0.06 |
| sam | B | T2 | v3b | stock | deep | 46 | -0.35 | -4.32 | -0.12 | 0.35 | 0.21 | -0.01 | -0.09 | -0.00 | 0.01 |
| sam | B | T2 | v3b | stock | shell | 46 | 8.54 | 7.28 | 10.99 | 8.54 | -0.14 | 0.23 | 0.17 | 0.26 | 0.23 |
| sam | B | T2 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T2 | v3b | stock | hidden_model | 46 | -6.51 | -7.83 | -4.47 | 6.51 | 0.09 | -0.17 | -0.19 | -0.14 | 0.17 |
| sam | B | T2 | v3b | stock | residual | 46 | -0.01 | -0.11 | 0.10 | 0.13 | 0.01 | -0.00 | -0.00 | 0.00 | 0.01 |
| sam | B | T2 | v3b | stock | total | 46 | -2.90 | -24.58 | 3.86 | 14.49 | 1.00 | -0.11 | -0.49 | 0.09 | 0.46 |
| sam | B | T6 | ip | stock | support | 46 | -0.04 | -0.87 | 0.04 | 1.82 | 0.00 | -0.00 | -0.02 | 0.00 | 0.05 |
| sam | B | T6 | ip | stock | top | 46 | -4.74 | -6.09 | -2.63 | 5.67 | 0.15 | -0.14 | -0.26 | -0.06 | 0.20 |
| sam | B | T6 | ip | stock | side | 46 | -4.34 | -6.16 | -2.38 | 6.17 | 0.21 | -0.10 | -0.23 | -0.08 | 0.19 |
| sam | B | T6 | ip | stock | bottom_vis | 46 | 0.23 | -1.08 | 0.73 | 2.09 | 0.06 | 0.00 | -0.02 | 0.04 | 0.06 |
| sam | B | T6 | ip | stock | hidden | 46 | 1.40 | 0.80 | 2.76 | 2.42 | 0.07 | 0.04 | 0.02 | 0.07 | 0.06 |
| sam | B | T6 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T6 | ip | stock | far | 46 | 2.97 | 1.22 | 5.34 | 2.97 | -0.08 | 0.10 | 0.03 | 0.18 | 0.10 |
| sam | B | T6 | ip | stock | deep | 46 | -0.01 | -0.37 | 0.00 | 0.01 | 0.24 | -0.00 | -0.01 | 0.00 | 0.00 |
| sam | B | T6 | ip | stock | shell | 46 | 4.18 | 2.60 | 7.65 | 4.18 | -0.02 | 0.16 | 0.10 | 0.19 | 0.16 |
| sam | B | T6 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.27 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T6 | ip | stock | hidden_model | 46 | -5.90 | -11.99 | -3.78 | 5.90 | 0.09 | -0.17 | -0.19 | -0.15 | 0.17 |
| sam | B | T6 | ip | stock | residual | 46 | -0.01 | -0.07 | 0.08 | 0.15 | -0.01 | -0.00 | -0.00 | 0.00 | 0.00 |
| sam | B | T6 | ip | stock | total | 46 | -3.84 | -9.38 | 1.08 | 9.74 | 1.00 | -0.09 | -0.19 | 0.05 | 0.30 |
| sam | B | T6 | v3b | stock | support | 46 | -1.97 | -6.15 | -0.84 | 6.08 | 0.09 | -0.06 | -0.18 | -0.01 | 0.18 |
| sam | B | T6 | v3b | stock | top | 46 | -4.79 | -7.93 | -2.75 | 6.70 | 0.24 | -0.17 | -0.26 | -0.05 | 0.22 |
| sam | B | T6 | v3b | stock | side | 46 | -3.42 | -10.35 | 0.51 | 10.06 | 0.25 | -0.09 | -0.24 | 0.02 | 0.23 |
| sam | B | T6 | v3b | stock | bottom_vis | 46 | 0.32 | -0.32 | 1.67 | 2.95 | 0.07 | 0.01 | -0.01 | 0.08 | 0.07 |
| sam | B | T6 | v3b | stock | hidden | 46 | 0.60 | 0.06 | 1.37 | 1.36 | 0.07 | 0.02 | 0.00 | 0.04 | 0.03 |
| sam | B | T6 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T6 | v3b | stock | far | 46 | 4.02 | 0.99 | 5.83 | 4.02 | -0.13 | 0.13 | 0.03 | 0.22 | 0.13 |
| sam | B | T6 | v3b | stock | deep | 46 | -0.14 | -0.33 | 0.00 | 0.14 | 0.14 | -0.00 | -0.01 | 0.00 | 0.00 |
| sam | B | T6 | v3b | stock | shell | 46 | 8.36 | 5.42 | 10.55 | 8.36 | -0.03 | 0.22 | 0.14 | 0.35 | 0.22 |
| sam | B | T6 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.22 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T6 | v3b | stock | hidden_model | 46 | -6.97 | -13.05 | -4.29 | 6.97 | 0.08 | -0.20 | -0.24 | -0.16 | 0.20 |
| sam | B | T6 | v3b | stock | residual | 46 | 0.06 | -0.04 | 0.14 | 0.17 | -0.01 | 0.00 | -0.00 | 0.00 | 0.00 |
| sam | B | T6 | v3b | stock | total | 46 | -6.91 | -23.72 | -0.72 | 19.97 | 1.00 | -0.21 | -0.44 | -0.01 | 0.47 |


## budget_bands

| rung | capture | sensor | band | n | support_pct | support_mm | top_pct | top_mm | side_pct | side_mm | bottom_vis_pct | bottom_vis_mm | hidden_pct | hidden_mm | neighbour_pct | neighbour_mm | far_pct | far_mm | deep_pct | deep_mm | shell_pct | shell_mm | mesh_closing_pct | mesh_closing_mm | hidden_model_pct | hidden_model_mm | residual_pct | residual_mm | total_pct | total_mm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | T0 | ip | [0,10) | 6 | 0.53 | 0.01 | -19.88 | -0.20 | -18.24 | -0.16 | 0.47 | 0.00 | 12.71 | 0.10 | 0.00 | 0.00 | 1.51 | 0.02 | 0.00 | 0.00 | 14.25 | 0.14 | 0.00 | 0.00 | -17.53 | -0.18 | -0.09 | -0.00 | -6.65 | -0.08 |
| B | T0 | ip | [10,20) | 3 | -0.02 | -0.00 | 0.04 | 0.00 | -3.57 | -0.06 | 1.99 | 0.04 | 8.04 | 0.16 | 0.00 | 0.00 | 1.12 | 0.02 | 0.00 | 0.00 | 8.01 | 0.17 | 0.00 | 0.00 | -11.20 | -0.18 | 0.91 | 0.02 | 8.71 | 0.19 |
| B | T0 | ip | [20,40) | 8 | -0.22 | -0.00 | -1.00 | -0.02 | -1.50 | -0.04 | 0.37 | 0.01 | 17.13 | 0.42 | 0.00 | 0.00 | 5.18 | 0.15 | 0.00 | 0.00 | 4.96 | 0.12 | 0.00 | 0.00 | -7.20 | -0.18 | 0.08 | 0.00 | 20.84 | 0.54 |
| B | T0 | ip | [40,80) | 6 | -0.01 | -0.00 | 0.99 | 0.03 | -1.73 | -0.06 | 0.30 | 0.01 | 12.24 | 0.43 | 0.00 | 0.00 | 1.12 | 0.03 | 0.00 | 0.00 | 3.23 | 0.11 | 0.00 | 0.00 | -6.25 | -0.21 | -0.02 | -0.00 | 9.91 | 0.33 |
| B | T0 | ip | [80,160) | 6 | 0.03 | 0.00 | -2.78 | -0.12 | -2.62 | -0.06 | 0.08 | 0.00 | 16.04 | 0.65 | 0.00 | 0.00 | 10.45 | 0.34 | 0.00 | 0.00 | 1.43 | 0.07 | 0.00 | 0.00 | -6.54 | -0.18 | -0.09 | -0.00 | 19.03 | 0.65 |
| B | T0 | ip | [160,inf) | 17 | 0.14 | 0.01 | -0.76 | -0.05 | -3.67 | -0.17 | -0.01 | -0.00 | 7.74 | 0.39 | 0.00 | 0.00 | 8.78 | 0.47 | 0.00 | 0.00 | 1.88 | 0.07 | 0.00 | 0.00 | -3.68 | -0.16 | 0.01 | 0.00 | 10.92 | 0.50 |
| B | T0 | v3b | [0,10) | 6 | 1.20 | 0.01 | -27.05 | -0.20 | -26.09 | -0.19 | 1.22 | 0.01 | 4.11 | 0.03 | 0.00 | 0.00 | 0.57 | 0.00 | 0.00 | 0.00 | 13.01 | 0.12 | 0.00 | 0.00 | -16.81 | -0.15 | -0.74 | -0.01 | -43.81 | -0.34 |
| B | T0 | v3b | [10,20) | 3 | -0.42 | -0.01 | -8.90 | -0.16 | -2.59 | -0.05 | 2.75 | 0.05 | 8.90 | 0.19 | 0.00 | 0.00 | 2.95 | 0.06 | -0.35 | -0.01 | 8.23 | 0.16 | 0.00 | 0.00 | -12.00 | -0.20 | -0.35 | -0.01 | 10.53 | 0.22 |
| B | T0 | v3b | [20,40) | 8 | -0.02 | -0.00 | -9.58 | -0.21 | -2.95 | -0.07 | 0.02 | 0.00 | 17.22 | 0.40 | 0.00 | 0.00 | 7.40 | 0.20 | -0.81 | -0.02 | 5.50 | 0.14 | 0.00 | 0.00 | -7.74 | -0.18 | 0.01 | -0.00 | 9.58 | 0.24 |
| B | T0 | v3b | [40,80) | 6 | -0.08 | -0.00 | -4.12 | -0.13 | -1.37 | -0.05 | 0.36 | 0.01 | 10.31 | 0.38 | 0.00 | 0.00 | 1.18 | 0.04 | -0.09 | -0.00 | 4.00 | 0.14 | 0.00 | 0.00 | -6.47 | -0.22 | -0.14 | -0.00 | 4.27 | 0.13 |
| B | T0 | v3b | [80,160) | 6 | -0.09 | -0.00 | -4.65 | -0.13 | -3.04 | -0.10 | 0.11 | 0.00 | 15.01 | 0.53 | 0.00 | 0.00 | 8.37 | 0.31 | -0.12 | -0.00 | 3.18 | 0.10 | 0.00 | 0.00 | -6.62 | -0.18 | 0.10 | 0.00 | 13.60 | 0.46 |
| B | T0 | v3b | [160,inf) | 17 | 0.09 | 0.00 | -3.05 | -0.15 | -0.47 | -0.03 | 0.02 | 0.00 | 9.90 | 0.46 | 0.00 | 0.00 | 9.06 | 0.55 | -0.01 | -0.00 | 2.06 | 0.08 | 0.00 | 0.00 | -3.73 | -0.17 | -0.02 | -0.00 | 14.77 | 0.48 |
| B | T2 | ip | [0,10) | 6 | -2.85 | -0.01 | -20.69 | -0.21 | -17.51 | -0.17 | 1.20 | 0.01 | 7.67 | 0.06 | 0.00 | 0.00 | 0.49 | 0.00 | 0.00 | 0.00 | 23.64 | 0.19 | 0.00 | 0.00 | -18.64 | -0.17 | 0.40 | 0.00 | -15.36 | -0.15 |
| B | T2 | ip | [10,20) | 3 | 0.00 | 0.00 | -0.00 | -0.00 | -1.82 | -0.03 | 10.36 | 0.18 | 6.48 | 0.12 | 0.00 | 0.00 | 2.36 | 0.05 | 0.00 | 0.00 | 16.34 | 0.27 | 0.00 | 0.00 | -11.09 | -0.19 | -0.22 | -0.00 | 30.98 | 0.51 |
| B | T2 | ip | [20,40) | 8 | -1.12 | -0.03 | 0.52 | 0.01 | -1.26 | -0.03 | 2.92 | 0.07 | 1.43 | 0.03 | 0.00 | 0.00 | 1.72 | 0.04 | 0.00 | 0.00 | 7.57 | 0.18 | 0.00 | 0.00 | -7.37 | -0.17 | 0.13 | 0.00 | 4.36 | 0.11 |
| B | T2 | ip | [40,80) | 6 | -0.05 | -0.00 | 0.72 | 0.02 | -1.72 | -0.06 | 0.98 | 0.03 | 3.18 | 0.09 | 0.00 | 0.00 | 0.49 | 0.02 | 0.00 | 0.00 | 5.36 | 0.17 | 0.00 | 0.00 | -6.08 | -0.20 | -0.06 | -0.00 | 3.91 | 0.13 |
| B | T2 | ip | [80,160) | 6 | 0.01 | 0.00 | -3.69 | -0.09 | -2.79 | -0.06 | 0.72 | 0.02 | 9.74 | 0.27 | 0.00 | 0.00 | 4.68 | 0.16 | -0.01 | -0.00 | 2.33 | 0.06 | 0.00 | 0.00 | -6.49 | -0.17 | -0.09 | -0.00 | 6.51 | 0.22 |
| B | T2 | ip | [160,inf) | 17 | 0.00 | 0.00 | -4.68 | -0.21 | -5.32 | -0.25 | 0.32 | 0.02 | 2.31 | 0.10 | 0.00 | 0.00 | 3.62 | 0.17 | -0.00 | -0.00 | 3.04 | 0.11 | 0.00 | 0.00 | -3.57 | -0.15 | -0.04 | -0.00 | 6.93 | 0.33 |
| B | T2 | v3b | [0,10) | 6 | -1.66 | -0.02 | -29.77 | -0.29 | -30.96 | -0.28 | -2.70 | -0.03 | -7.01 | -0.07 | 0.00 | 0.00 | 0.11 | 0.00 | 0.00 | 0.00 | 18.72 | 0.18 | 0.00 | 0.00 | -9.86 | -0.09 | -0.77 | -0.00 | -67.12 | -0.60 |
| B | T2 | v3b | [10,20) | 3 | -2.44 | -0.05 | -16.35 | -0.31 | -10.38 | -0.22 | 4.07 | 0.09 | 0.19 | 0.00 | 0.00 | 0.00 | 0.71 | 0.02 | -4.60 | -0.08 | 16.75 | 0.27 | 0.00 | 0.00 | -9.84 | -0.21 | -0.07 | -0.00 | -16.24 | -0.35 |
| B | T2 | v3b | [20,40) | 8 | -0.77 | -0.02 | -12.52 | -0.27 | -9.04 | -0.24 | 1.09 | 0.03 | 1.27 | 0.03 | 0.00 | 0.00 | 3.12 | 0.07 | -3.59 | -0.10 | 8.30 | 0.22 | 0.00 | 0.00 | -7.85 | -0.18 | 0.11 | 0.00 | -22.61 | -0.66 |
| B | T2 | v3b | [40,80) | 6 | -0.10 | -0.00 | -5.80 | -0.19 | -2.59 | -0.07 | 1.13 | 0.03 | 1.77 | 0.06 | 0.00 | 0.00 | 0.85 | 0.03 | -0.25 | -0.01 | 7.86 | 0.25 | 0.00 | 0.00 | -6.81 | -0.23 | 0.01 | 0.00 | 1.43 | 0.01 |
| B | T2 | v3b | [80,160) | 6 | -0.74 | -0.03 | -6.90 | -0.21 | -3.61 | -0.10 | 2.54 | 0.06 | 4.70 | 0.13 | 0.00 | 0.00 | 6.19 | 0.25 | -0.30 | -0.01 | 7.85 | 0.29 | 0.00 | 0.00 | -7.19 | -0.22 | -0.01 | -0.00 | 3.55 | 0.11 |
| B | T2 | v3b | [160,inf) | 17 | -0.05 | -0.00 | -6.47 | -0.28 | -2.64 | -0.14 | 3.29 | 0.15 | 1.71 | 0.07 | 0.00 | 0.00 | 4.10 | 0.25 | -0.30 | -0.01 | 6.33 | 0.19 | 0.00 | 0.00 | -3.86 | -0.15 | -0.01 | -0.00 | 5.66 | 0.17 |
| B | T6 | ip | [0,10) | 6 | -7.79 | -0.06 | -13.47 | -0.13 | -2.62 | -0.03 | 0.88 | 0.01 | 2.94 | 0.03 | 0.00 | 0.00 | 2.57 | 0.02 | 0.00 | 0.00 | 20.37 | 0.20 | 0.00 | 0.00 | -21.38 | -0.19 | -0.96 | -0.01 | -12.44 | -0.12 |
| B | T6 | ip | [10,20) | 3 | -1.09 | -0.02 | 5.93 | 0.10 | 14.57 | 0.24 | 10.83 | 0.23 | 1.18 | 0.03 | 0.00 | 0.00 | 1.70 | 0.03 | 0.00 | 0.00 | 8.46 | 0.16 | 0.00 | 0.00 | -12.44 | -0.24 | 0.17 | 0.00 | -0.35 | -0.01 |
| B | T6 | ip | [20,40) | 8 | -0.51 | -0.01 | -3.84 | -0.09 | -1.47 | -0.03 | 2.35 | 0.06 | 0.32 | 0.01 | 0.00 | 0.00 | 1.23 | 0.03 | 0.00 | 0.00 | 9.77 | 0.22 | 0.00 | 0.00 | -7.28 | -0.18 | 0.16 | 0.00 | -0.17 | -0.00 |
| B | T6 | ip | [40,80) | 6 | -0.33 | -0.01 | -1.50 | -0.05 | 0.12 | 0.00 | 0.25 | 0.01 | 1.16 | 0.04 | 0.00 | 0.00 | 0.75 | 0.03 | 0.00 | 0.00 | 5.41 | 0.18 | 0.00 | 0.00 | -6.16 | -0.21 | -0.11 | -0.00 | 3.99 | 0.09 |
| B | T6 | ip | [80,160) | 6 | -0.02 | -0.00 | -2.56 | -0.09 | -2.98 | -0.08 | 1.31 | 0.05 | 7.06 | 0.19 | 0.00 | 0.00 | 7.87 | 0.29 | 0.00 | 0.00 | 3.20 | 0.08 | 0.00 | 0.00 | -8.14 | -0.20 | 0.06 | 0.00 | 5.69 | 0.13 |
| B | T6 | ip | [160,inf) | 17 | -0.01 | -0.00 | -5.41 | -0.26 | -5.96 | -0.21 | 0.29 | 0.02 | 1.28 | 0.06 | 0.00 | 0.00 | 3.16 | 0.12 | -0.02 | -0.00 | 2.93 | 0.14 | 0.00 | 0.00 | -3.52 | -0.16 | 0.00 | 0.00 | 0.27 | 0.02 |
| B | T6 | v3b | [0,10) | 6 | -5.10 | -0.05 | -22.90 | -0.18 | -9.59 | -0.04 | -1.20 | -0.01 | -2.12 | -0.02 | 0.00 | 0.00 | 4.85 | 0.04 | 0.00 | 0.00 | 28.05 | 0.26 | 0.00 | 0.00 | -21.56 | -0.21 | 0.27 | 0.00 | -21.94 | -0.19 |
| B | T6 | v3b | [10,20) | 3 | -6.01 | -0.10 | -5.79 | -0.11 | 9.84 | 0.21 | 4.52 | 0.07 | 0.23 | 0.00 | 0.00 | 0.00 | 1.12 | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 | -4.96 | -0.11 | -19.42 | -0.33 | 0.36 | 0.01 | -13.59 | -0.29 |
| B | T6 | v3b | [20,40) | 8 | -0.18 | -0.00 | -9.74 | -0.29 | -8.61 | -0.22 | 0.25 | 0.00 | 0.29 | 0.01 | 0.00 | 0.00 | 4.60 | 0.12 | -3.39 | -0.09 | 15.39 | 0.35 | 0.00 | 0.00 | -7.19 | -0.18 | -0.05 | -0.00 | 3.78 | 0.11 |
| B | T6 | v3b | [40,80) | 6 | -0.16 | -0.00 | -9.26 | -0.27 | -4.76 | -0.15 | 0.42 | 0.01 | 0.81 | 0.03 | 0.00 | 0.00 | 0.52 | 0.02 | -0.40 | -0.01 | 9.10 | 0.29 | 0.00 | 0.00 | -7.02 | -0.23 | 0.17 | 0.01 | -9.50 | -0.33 |
| B | T6 | v3b | [80,160) | 6 | -3.33 | -0.13 | -7.80 | -0.20 | -1.60 | -0.05 | 2.44 | 0.07 | 1.69 | 0.03 | 0.00 | 0.00 | 9.27 | 0.30 | -0.12 | -0.00 | 8.46 | 0.29 | 0.00 | 0.00 | -10.13 | -0.22 | -0.02 | -0.00 | -3.11 | -0.11 |
| B | T6 | v3b | [160,inf) | 17 | -0.86 | -0.05 | -3.84 | -0.14 | -2.78 | -0.12 | 3.12 | 0.13 | 1.32 | 0.05 | 0.00 | 0.00 | 6.58 | 0.33 | -0.19 | -0.01 | 7.04 | 0.19 | 0.00 | 0.00 | -3.90 | -0.18 | 0.00 | 0.00 | 4.68 | 0.26 |
| NP | T0 | ip | [0,10) | 6 | 2.98 | 0.03 | -4.36 | -0.03 | -8.52 | -0.08 | -0.23 | -0.00 | 19.85 | 0.20 | 0.00 | 0.00 | 0.66 | 0.01 | 0.00 | 0.00 | 3.35 | 0.03 | 0.00 | 0.00 | -15.00 | -0.16 | -4.23 | -0.04 | -4.86 | -0.04 |
| NP | T0 | ip | [10,20) | 3 | 0.00 | 0.00 | 0.33 | 0.01 | -2.30 | -0.04 | -0.03 | -0.00 | 12.11 | 0.23 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.50 | 0.03 | 0.00 | 0.00 | -7.87 | -0.14 | 0.68 | 0.01 | 0.94 | 0.02 |
| NP | T0 | ip | [20,40) | 8 | 0.00 | 0.00 | -0.17 | -0.00 | -2.32 | -0.06 | 0.00 | 0.00 | 17.95 | 0.41 | 0.00 | 0.00 | 1.86 | 0.05 | 0.00 | 0.00 | 1.45 | 0.03 | 0.00 | 0.00 | -6.15 | -0.15 | 0.25 | 0.00 | 10.69 | 0.32 |
| NP | T0 | ip | [40,80) | 6 | 0.00 | 0.00 | 0.12 | 0.00 | -2.29 | -0.07 | -0.02 | -0.00 | 9.72 | 0.34 | 0.00 | 0.00 | 0.41 | 0.01 | 0.00 | 0.00 | 0.88 | 0.03 | 0.00 | 0.00 | -5.91 | -0.20 | 0.12 | 0.00 | 5.16 | 0.18 |
| NP | T0 | ip | [80,160) | 6 | 0.02 | 0.00 | 0.04 | 0.00 | -1.29 | -0.06 | 0.00 | 0.00 | 13.59 | 0.59 | 0.00 | 0.00 | 4.66 | 0.20 | 0.00 | 0.00 | 0.56 | 0.02 | 0.00 | 0.00 | -5.90 | -0.17 | 0.11 | 0.00 | 15.56 | 0.57 |
| NP | T0 | ip | [160,inf) | 17 | 0.08 | 0.00 | -0.46 | -0.02 | -1.67 | -0.09 | -0.01 | -0.00 | 8.16 | 0.41 | 0.00 | 0.00 | 4.40 | 0.24 | 0.00 | 0.00 | 0.40 | 0.02 | 0.00 | 0.00 | -3.44 | -0.15 | 0.01 | 0.00 | 10.92 | 0.43 |
| NP | T0 | v3b | [0,10) | 6 | 2.98 | 0.03 | -4.36 | -0.03 | -8.52 | -0.08 | -0.23 | -0.00 | 19.85 | 0.20 | 0.00 | 0.00 | 0.66 | 0.01 | 0.00 | 0.00 | 3.35 | 0.03 | 0.00 | 0.00 | -15.00 | -0.16 | -4.23 | -0.04 | -4.86 | -0.04 |
| NP | T0 | v3b | [10,20) | 3 | 0.00 | 0.00 | 0.33 | 0.01 | -2.30 | -0.04 | -0.03 | -0.00 | 12.11 | 0.23 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.50 | 0.03 | 0.00 | 0.00 | -7.87 | -0.14 | 0.68 | 0.01 | 0.94 | 0.02 |
| NP | T0 | v3b | [20,40) | 8 | 0.00 | 0.00 | -0.17 | -0.00 | -2.32 | -0.06 | 0.00 | 0.00 | 17.95 | 0.41 | 0.00 | 0.00 | 1.86 | 0.05 | 0.00 | 0.00 | 1.45 | 0.03 | 0.00 | 0.00 | -6.15 | -0.15 | 0.25 | 0.00 | 10.69 | 0.32 |
| NP | T0 | v3b | [40,80) | 6 | 0.00 | 0.00 | 0.12 | 0.00 | -2.29 | -0.07 | -0.02 | -0.00 | 9.72 | 0.34 | 0.00 | 0.00 | 0.41 | 0.01 | 0.00 | 0.00 | 0.88 | 0.03 | 0.00 | 0.00 | -5.91 | -0.20 | 0.12 | 0.00 | 5.16 | 0.18 |
| NP | T0 | v3b | [80,160) | 6 | 0.02 | 0.00 | 0.04 | 0.00 | -1.29 | -0.06 | 0.00 | 0.00 | 13.59 | 0.59 | 0.00 | 0.00 | 4.66 | 0.20 | 0.00 | 0.00 | 0.56 | 0.02 | 0.00 | 0.00 | -5.90 | -0.17 | 0.11 | 0.00 | 15.56 | 0.57 |
| NP | T0 | v3b | [160,inf) | 17 | 0.08 | 0.00 | -0.46 | -0.02 | -1.67 | -0.09 | -0.01 | -0.00 | 8.16 | 0.41 | 0.00 | 0.00 | 4.40 | 0.24 | 0.00 | 0.00 | 0.40 | 0.02 | 0.00 | 0.00 | -3.44 | -0.15 | 0.01 | 0.00 | 10.92 | 0.43 |
| NP | T2 | ip | [0,10) | 6 | 3.19 | 0.03 | -8.01 | -0.07 | -9.71 | -0.09 | -0.92 | -0.01 | 5.89 | 0.06 | 0.00 | 0.00 | 0.38 | 0.00 | 0.00 | 0.00 | 2.63 | 0.02 | 0.00 | 0.00 | -14.57 | -0.15 | -1.63 | -0.01 | -20.05 | -0.19 |
| NP | T2 | ip | [10,20) | 3 | 0.00 | 0.00 | -1.50 | -0.02 | -3.75 | -0.07 | -0.05 | -0.00 | 4.95 | 0.08 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.08 | 0.02 | 0.00 | 0.00 | -7.33 | -0.14 | 0.84 | 0.02 | -4.21 | -0.07 |
| NP | T2 | ip | [20,40) | 8 | 0.00 | 0.00 | -1.09 | -0.03 | -2.65 | -0.07 | 0.01 | 0.00 | 3.14 | 0.09 | 0.00 | 0.00 | 0.04 | 0.00 | 0.00 | 0.00 | -0.73 | -0.01 | 0.00 | 0.00 | -5.86 | -0.15 | 0.26 | 0.01 | -6.05 | -0.16 |
| NP | T2 | ip | [40,80) | 6 | 0.00 | 0.00 | -1.13 | -0.04 | -2.57 | -0.08 | -0.05 | -0.00 | 2.15 | 0.06 | 0.00 | 0.00 | 0.01 | 0.00 | 0.00 | 0.00 | 0.76 | 0.02 | 0.00 | 0.00 | -5.75 | -0.19 | 0.18 | 0.01 | -4.95 | -0.15 |
| NP | T2 | ip | [80,160) | 6 | 0.02 | 0.00 | -0.55 | -0.03 | -1.30 | -0.06 | -0.02 | -0.00 | 8.88 | 0.23 | 0.00 | 0.00 | 1.49 | 0.05 | 0.00 | 0.00 | -0.20 | -0.00 | 0.00 | 0.00 | -5.74 | -0.16 | -0.16 | -0.01 | 5.27 | 0.16 |
| NP | T2 | ip | [160,inf) | 17 | 0.08 | 0.00 | -1.28 | -0.07 | -1.91 | -0.10 | -0.15 | -0.01 | 1.85 | 0.08 | 0.00 | 0.00 | 0.47 | 0.03 | 0.00 | 0.00 | -0.20 | -0.01 | 0.00 | 0.00 | -3.24 | -0.14 | -0.02 | -0.00 | 0.30 | 0.01 |
| NP | T2 | v3b | [0,10) | 6 | 3.19 | 0.03 | -8.01 | -0.07 | -9.71 | -0.09 | -0.92 | -0.01 | 5.89 | 0.06 | 0.00 | 0.00 | 0.38 | 0.00 | 0.00 | 0.00 | 2.63 | 0.02 | 0.00 | 0.00 | -14.57 | -0.15 | -1.63 | -0.01 | -20.05 | -0.19 |
| NP | T2 | v3b | [10,20) | 3 | 0.00 | 0.00 | -1.50 | -0.02 | -3.75 | -0.07 | -0.05 | -0.00 | 4.95 | 0.08 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.08 | 0.02 | 0.00 | 0.00 | -7.33 | -0.14 | 0.84 | 0.02 | -4.21 | -0.07 |
| NP | T2 | v3b | [20,40) | 8 | 0.00 | 0.00 | -1.09 | -0.03 | -2.65 | -0.07 | 0.01 | 0.00 | 3.14 | 0.09 | 0.00 | 0.00 | 0.04 | 0.00 | 0.00 | 0.00 | -0.73 | -0.01 | 0.00 | 0.00 | -5.86 | -0.15 | 0.26 | 0.01 | -6.05 | -0.16 |
| NP | T2 | v3b | [40,80) | 6 | 0.00 | 0.00 | -1.13 | -0.04 | -2.57 | -0.08 | -0.05 | -0.00 | 2.15 | 0.06 | 0.00 | 0.00 | 0.01 | 0.00 | 0.00 | 0.00 | 0.76 | 0.02 | 0.00 | 0.00 | -5.75 | -0.19 | 0.18 | 0.01 | -4.95 | -0.15 |
| NP | T2 | v3b | [80,160) | 6 | 0.02 | 0.00 | -0.55 | -0.03 | -1.30 | -0.06 | -0.02 | -0.00 | 8.88 | 0.23 | 0.00 | 0.00 | 1.49 | 0.05 | 0.00 | 0.00 | -0.20 | -0.00 | 0.00 | 0.00 | -5.74 | -0.16 | -0.16 | -0.01 | 5.27 | 0.16 |
| NP | T2 | v3b | [160,inf) | 17 | 0.08 | 0.00 | -1.28 | -0.07 | -1.91 | -0.10 | -0.15 | -0.01 | 1.85 | 0.08 | 0.00 | 0.00 | 0.47 | 0.03 | 0.00 | 0.00 | -0.20 | -0.01 | 0.00 | 0.00 | -3.24 | -0.14 | -0.02 | -0.00 | 0.30 | 0.01 |
| NP | T6 | ip | [0,10) | 6 | 3.38 | 0.03 | -10.43 | -0.10 | -9.70 | -0.10 | -1.25 | -0.01 | 4.65 | 0.05 | 0.00 | 0.00 | 0.38 | 0.00 | 0.00 | 0.00 | 1.85 | 0.02 | 0.00 | 0.00 | -14.42 | -0.14 | -1.18 | -0.01 | -23.28 | -0.21 |
| NP | T6 | ip | [10,20) | 3 | 0.00 | 0.00 | -2.14 | -0.04 | -3.16 | -0.06 | -0.02 | -0.00 | 2.88 | 0.05 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.75 | 0.02 | 0.00 | 0.00 | -7.32 | -0.13 | 1.06 | 0.02 | -7.45 | -0.12 |
| NP | T6 | ip | [20,40) | 8 | 0.00 | 0.00 | -1.53 | -0.04 | -2.85 | -0.08 | -0.46 | -0.01 | 2.80 | 0.07 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.24 | 0.01 | 0.00 | 0.00 | -5.84 | -0.15 | 0.29 | 0.01 | -6.13 | -0.17 |
| NP | T6 | ip | [40,80) | 6 | 0.00 | 0.00 | -1.28 | -0.05 | -2.37 | -0.07 | -0.01 | -0.00 | 3.95 | 0.11 | 0.00 | 0.00 | 0.06 | 0.00 | 0.00 | 0.00 | 0.47 | 0.01 | 0.00 | 0.00 | -5.80 | -0.19 | -0.29 | -0.01 | -4.07 | -0.13 |
| NP | T6 | ip | [80,160) | 6 | 0.01 | 0.00 | -1.19 | -0.06 | -1.71 | -0.07 | -0.17 | -0.01 | 8.58 | 0.21 | 0.00 | 0.00 | 1.38 | 0.05 | 0.00 | 0.00 | 0.22 | 0.00 | 0.00 | 0.00 | -5.74 | -0.16 | -0.14 | -0.01 | 5.17 | 0.13 |
| NP | T6 | ip | [160,inf) | 17 | 0.09 | 0.00 | -1.47 | -0.08 | -1.93 | -0.12 | -0.43 | -0.03 | 1.44 | 0.06 | 0.00 | 0.00 | 0.30 | 0.01 | 0.00 | 0.00 | 0.11 | 0.00 | 0.00 | 0.00 | -3.25 | -0.15 | -0.08 | -0.00 | -0.67 | -0.03 |
| NP | T6 | v3b | [0,10) | 6 | 3.38 | 0.03 | -10.43 | -0.10 | -9.70 | -0.10 | -1.25 | -0.01 | 4.65 | 0.05 | 0.00 | 0.00 | 0.38 | 0.00 | 0.00 | 0.00 | 1.85 | 0.02 | 0.00 | 0.00 | -14.42 | -0.14 | -1.18 | -0.01 | -23.28 | -0.21 |
| NP | T6 | v3b | [10,20) | 3 | 0.00 | 0.00 | -2.14 | -0.04 | -3.16 | -0.06 | -0.02 | -0.00 | 2.88 | 0.05 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.75 | 0.02 | 0.00 | 0.00 | -7.32 | -0.13 | 1.06 | 0.02 | -7.45 | -0.12 |
| NP | T6 | v3b | [20,40) | 8 | 0.00 | 0.00 | -1.53 | -0.04 | -2.85 | -0.08 | -0.46 | -0.01 | 2.80 | 0.07 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.24 | 0.01 | 0.00 | 0.00 | -5.84 | -0.15 | 0.29 | 0.01 | -6.13 | -0.17 |
| NP | T6 | v3b | [40,80) | 6 | 0.00 | 0.00 | -1.28 | -0.05 | -2.37 | -0.07 | -0.01 | -0.00 | 3.95 | 0.11 | 0.00 | 0.00 | 0.06 | 0.00 | 0.00 | 0.00 | 0.47 | 0.01 | 0.00 | 0.00 | -5.80 | -0.19 | -0.29 | -0.01 | -4.07 | -0.13 |
| NP | T6 | v3b | [80,160) | 6 | 0.01 | 0.00 | -1.19 | -0.06 | -1.71 | -0.07 | -0.17 | -0.01 | 8.58 | 0.21 | 0.00 | 0.00 | 1.38 | 0.05 | 0.00 | 0.00 | 0.22 | 0.00 | 0.00 | 0.00 | -5.74 | -0.16 | -0.14 | -0.01 | 5.17 | 0.13 |
| NP | T6 | v3b | [160,inf) | 17 | 0.09 | 0.00 | -1.47 | -0.08 | -1.93 | -0.12 | -0.43 | -0.03 | 1.44 | 0.06 | 0.00 | 0.00 | 0.30 | 0.01 | 0.00 | 0.00 | 0.11 | 0.00 | 0.00 | 0.00 | -3.25 | -0.15 | -0.08 | -0.00 | -0.67 | -0.03 |
| P | T0 | ip | [0,10) | 6 | 8.90 | 0.07 | -20.34 | -0.20 | -18.10 | -0.16 | -0.39 | -0.00 | 25.60 | 0.19 | 0.00 | 0.00 | 1.04 | 0.01 | 0.00 | 0.00 | 11.41 | 0.12 | 0.00 | 0.00 | -18.37 | -0.18 | -0.12 | 0.00 | 6.13 | 0.05 |
| P | T0 | ip | [10,20) | 3 | 0.00 | 0.00 | -3.91 | -0.08 | -3.01 | -0.06 | 1.33 | 0.02 | 21.44 | 0.41 | 0.00 | 0.00 | 2.18 | 0.05 | 0.00 | 0.00 | 7.27 | 0.14 | 0.00 | 0.00 | -10.36 | -0.17 | -0.19 | -0.00 | 9.03 | 0.19 |
| P | T0 | ip | [20,40) | 8 | 0.00 | 0.00 | -0.56 | -0.01 | -3.02 | -0.06 | 0.08 | 0.00 | 22.40 | 0.52 | 0.00 | 0.00 | 5.82 | 0.17 | 0.00 | 0.00 | 4.10 | 0.10 | 0.00 | 0.00 | -7.39 | -0.18 | -0.32 | -0.01 | 19.86 | 0.52 |
| P | T0 | ip | [40,80) | 6 | 0.00 | 0.00 | -1.08 | -0.03 | -3.01 | -0.09 | 0.11 | 0.00 | 12.12 | 0.43 | 0.00 | 0.00 | 1.61 | 0.04 | 0.00 | 0.00 | 2.51 | 0.08 | 0.00 | 0.00 | -6.13 | -0.21 | 0.53 | 0.02 | 7.72 | 0.26 |
| P | T0 | ip | [80,160) | 6 | 0.02 | 0.00 | -2.01 | -0.08 | -2.82 | -0.08 | 0.04 | 0.00 | 15.86 | 0.59 | 0.00 | 0.00 | 8.60 | 0.32 | 0.00 | 0.00 | 1.59 | 0.06 | 0.00 | 0.00 | -6.51 | -0.17 | 0.19 | 0.01 | 16.08 | 0.59 |
| P | T0 | ip | [160,inf) | 17 | 0.06 | 0.00 | -1.60 | -0.10 | -3.44 | -0.20 | -0.01 | -0.00 | 8.20 | 0.41 | 0.00 | 0.00 | 8.56 | 0.42 | 0.00 | 0.00 | 1.61 | 0.06 | 0.00 | 0.00 | -3.57 | -0.16 | 0.06 | 0.00 | 11.25 | 0.46 |
| P | T0 | v3b | [0,10) | 6 | 1.09 | 0.01 | -26.29 | -0.22 | -27.97 | -0.21 | 0.51 | 0.01 | 8.92 | 0.06 | 0.00 | 0.00 | 0.32 | 0.00 | 0.00 | 0.00 | 14.70 | 0.13 | 0.00 | 0.00 | -16.72 | -0.15 | 1.15 | 0.01 | -42.19 | -0.31 |
| P | T0 | v3b | [10,20) | 3 | 0.00 | 0.00 | -13.10 | -0.22 | -12.36 | -0.20 | 0.72 | 0.01 | 15.68 | 0.31 | 0.00 | 0.00 | 4.42 | 0.09 | -1.15 | -0.02 | 8.83 | 0.17 | 0.00 | 0.00 | -10.79 | -0.18 | 0.85 | 0.02 | -6.89 | -0.13 |
| P | T0 | v3b | [20,40) | 8 | 0.00 | 0.00 | -11.08 | -0.28 | -6.17 | -0.13 | -0.01 | -0.00 | 19.85 | 0.47 | 0.00 | 0.00 | 5.68 | 0.16 | -0.89 | -0.02 | 4.98 | 0.13 | 0.00 | 0.00 | -7.44 | -0.18 | -0.18 | -0.00 | 5.36 | 0.15 |
| P | T0 | v3b | [40,80) | 6 | -0.01 | -0.00 | -6.66 | -0.22 | -4.83 | -0.16 | 0.22 | 0.01 | 11.68 | 0.41 | 0.00 | 0.00 | 0.46 | 0.01 | -0.43 | -0.01 | 4.11 | 0.14 | 0.00 | 0.00 | -6.32 | -0.21 | 0.10 | 0.00 | -0.92 | -0.02 |
| P | T0 | v3b | [80,160) | 6 | -0.40 | -0.01 | -6.94 | -0.14 | -3.65 | -0.11 | 0.08 | 0.00 | 12.91 | 0.47 | 0.00 | 0.00 | 7.03 | 0.29 | -0.26 | -0.01 | 2.89 | 0.09 | 0.00 | 0.00 | -6.28 | -0.18 | 0.16 | 0.01 | 8.58 | 0.24 |
| P | T0 | v3b | [160,inf) | 17 | -0.13 | -0.00 | -2.75 | -0.13 | -1.81 | -0.11 | 0.01 | 0.00 | 8.94 | 0.41 | 0.00 | 0.00 | 8.03 | 0.43 | -0.02 | -0.00 | 1.85 | 0.08 | 0.00 | 0.00 | -3.66 | -0.16 | -0.03 | -0.00 | 9.26 | 0.37 |
| P | T2 | ip | [0,10) | 6 | 7.60 | 0.07 | -24.21 | -0.24 | -21.01 | -0.20 | -1.18 | -0.01 | 19.35 | 0.15 | 0.00 | 0.00 | 0.39 | 0.00 | 0.00 | 0.00 | 20.25 | 0.18 | 0.00 | 0.00 | -18.87 | -0.17 | 0.87 | 0.01 | -7.88 | -0.08 |
| P | T2 | ip | [10,20) | 3 | 0.00 | 0.00 | -7.27 | -0.15 | -6.08 | -0.12 | 2.06 | 0.04 | 12.57 | 0.21 | 0.00 | 0.00 | 0.35 | 0.01 | 0.00 | 0.00 | 10.29 | 0.22 | 0.00 | 0.00 | -9.79 | -0.16 | -0.17 | -0.00 | 3.68 | 0.07 |
| P | T2 | ip | [20,40) | 8 | 0.00 | 0.00 | -5.20 | -0.12 | -4.41 | -0.09 | 3.30 | 0.08 | 6.01 | 0.18 | 0.00 | 0.00 | 2.79 | 0.07 | 0.00 | 0.00 | 7.53 | 0.17 | 0.00 | 0.00 | -6.77 | -0.16 | 0.01 | 0.00 | 3.32 | 0.08 |
| P | T2 | ip | [40,80) | 6 | 0.00 | 0.00 | -4.26 | -0.15 | -3.84 | -0.14 | 0.33 | 0.01 | 3.93 | 0.11 | 0.00 | 0.00 | 0.29 | 0.01 | 0.00 | 0.00 | 4.35 | 0.13 | 0.00 | 0.00 | -5.90 | -0.20 | 0.16 | 0.00 | 0.64 | 0.03 |
| P | T2 | ip | [80,160) | 6 | 0.03 | 0.00 | -5.22 | -0.16 | -4.00 | -0.10 | 0.09 | 0.00 | 10.57 | 0.26 | 0.00 | 0.00 | 4.30 | 0.14 | 0.00 | 0.00 | 2.07 | 0.06 | 0.00 | 0.00 | -6.41 | -0.16 | 0.18 | 0.01 | 2.92 | 0.07 |
| P | T2 | ip | [160,inf) | 17 | 0.07 | 0.00 | -5.06 | -0.27 | -4.99 | -0.25 | 0.62 | 0.03 | 1.89 | 0.10 | 0.00 | 0.00 | 4.02 | 0.18 | 0.00 | 0.00 | 3.48 | 0.11 | 0.00 | 0.00 | -3.55 | -0.16 | -0.08 | -0.00 | 7.38 | 0.21 |
| P | T2 | v3b | [0,10) | 6 | 1.88 | 0.02 | -27.69 | -0.25 | -31.99 | -0.29 | -1.14 | -0.01 | -6.37 | -0.05 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 17.99 | 0.17 | 0.00 | 0.00 | -10.67 | -0.10 | -3.42 | -0.03 | -64.42 | -0.58 |
| P | T2 | v3b | [10,20) | 3 | 0.00 | 0.00 | -19.38 | -0.32 | -23.80 | -0.39 | -1.35 | -0.02 | 1.62 | 0.03 | 0.00 | 0.00 | 0.47 | 0.01 | -3.61 | -0.06 | 13.55 | 0.26 | 0.00 | 0.00 | -9.34 | -0.15 | -0.48 | -0.01 | -33.01 | -0.54 |
| P | T2 | v3b | [20,40) | 8 | 0.00 | 0.00 | -13.80 | -0.36 | -12.52 | -0.26 | 3.48 | 0.09 | 6.60 | 0.16 | 0.00 | 0.00 | 3.66 | 0.10 | -3.21 | -0.07 | 7.76 | 0.19 | 0.00 | 0.00 | -7.51 | -0.18 | 0.17 | 0.01 | -11.51 | -0.27 |
| P | T2 | v3b | [40,80) | 6 | 0.00 | 0.00 | -7.04 | -0.24 | -7.23 | -0.25 | 1.89 | 0.06 | 4.34 | 0.14 | 0.00 | 0.00 | 0.92 | 0.03 | -0.61 | -0.02 | 6.47 | 0.20 | 0.00 | 0.00 | -6.45 | -0.22 | -0.28 | -0.01 | -6.06 | -0.21 |
| P | T2 | v3b | [80,160) | 6 | -0.45 | -0.02 | -11.57 | -0.31 | -5.54 | -0.17 | 1.46 | 0.05 | 5.34 | 0.17 | 0.00 | 0.00 | 3.70 | 0.14 | -1.62 | -0.07 | 8.84 | 0.24 | 0.00 | 0.00 | -6.61 | -0.17 | -0.83 | -0.02 | -3.04 | -0.11 |
| P | T2 | v3b | [160,inf) | 17 | 0.00 | 0.00 | -5.57 | -0.29 | -3.44 | -0.19 | 2.58 | 0.12 | 1.64 | 0.09 | 0.00 | 0.00 | 4.15 | 0.23 | -0.23 | -0.01 | 5.62 | 0.16 | 0.00 | 0.00 | -3.66 | -0.15 | 0.02 | 0.00 | 3.60 | 0.10 |
| P | T6 | ip | [0,10) | 6 | 2.60 | 0.03 | -23.84 | -0.25 | -20.45 | -0.21 | -1.26 | -0.01 | 8.78 | 0.09 | 0.00 | 0.00 | 0.23 | 0.00 | 0.00 | 0.00 | 12.70 | 0.12 | 0.00 | 0.00 | -15.66 | -0.13 | 0.05 | 0.00 | -36.61 | -0.33 |
| P | T6 | ip | [10,20) | 3 | 0.00 | 0.00 | -8.55 | -0.18 | -5.58 | -0.11 | 1.51 | 0.03 | 10.58 | 0.17 | 0.00 | 0.00 | 0.24 | 0.01 | 0.00 | 0.00 | 7.49 | 0.16 | 0.00 | 0.00 | -9.38 | -0.15 | 0.11 | 0.00 | -6.72 | -0.14 |
| P | T6 | ip | [20,40) | 8 | 0.00 | 0.00 | -6.88 | -0.16 | -5.16 | -0.11 | 3.55 | 0.08 | 5.98 | 0.14 | 0.00 | 0.00 | 1.74 | 0.05 | 0.00 | 0.00 | 6.12 | 0.14 | 0.00 | 0.00 | -6.45 | -0.15 | 0.06 | 0.00 | -3.82 | -0.10 |
| P | T6 | ip | [40,80) | 6 | 0.00 | 0.00 | -4.95 | -0.17 | -3.95 | -0.13 | 0.48 | 0.01 | 5.85 | 0.17 | 0.00 | 0.00 | 0.55 | 0.02 | 0.00 | 0.00 | 3.82 | 0.12 | 0.00 | 0.00 | -5.89 | -0.20 | -0.47 | -0.01 | -0.99 | -0.04 |
| P | T6 | ip | [80,160) | 6 | 0.01 | 0.00 | -5.64 | -0.19 | -4.54 | -0.09 | 0.11 | 0.00 | 10.03 | 0.24 | 0.00 | 0.00 | 4.10 | 0.14 | 0.00 | 0.00 | 2.13 | 0.08 | 0.00 | 0.00 | -6.13 | -0.16 | -0.13 | -0.00 | 2.78 | 0.07 |
| P | T6 | ip | [160,inf) | 17 | 0.03 | 0.00 | -5.45 | -0.28 | -5.46 | -0.29 | 0.63 | 0.04 | 1.50 | 0.08 | 0.00 | 0.00 | 2.56 | 0.10 | 0.00 | 0.00 | 3.05 | 0.12 | 0.00 | 0.00 | -3.44 | -0.15 | -0.06 | -0.00 | 2.21 | 0.13 |
| P | T6 | v3b | [0,10) | 6 | 1.73 | 0.02 | -31.33 | -0.30 | -32.36 | -0.29 | -3.17 | -0.03 | 5.55 | 0.06 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 19.41 | 0.18 | 0.00 | 0.00 | -15.96 | -0.15 | 1.79 | 0.02 | -46.80 | -0.43 |
| P | T6 | v3b | [10,20) | 3 | 0.00 | 0.00 | -19.12 | -0.33 | -26.58 | -0.50 | -0.84 | -0.02 | 7.30 | 0.16 | 0.00 | 0.00 | 1.77 | 0.04 | -3.83 | -0.06 | 10.52 | 0.18 | 0.00 | 0.00 | -7.38 | -0.15 | -1.11 | -0.02 | -48.80 | -0.80 |
| P | T6 | v3b | [20,40) | 8 | 0.00 | 0.00 | -16.28 | -0.38 | -14.49 | -0.34 | 0.45 | 0.01 | 2.60 | 0.07 | 0.00 | 0.00 | 1.68 | 0.04 | -5.52 | -0.11 | 6.29 | 0.15 | 0.00 | 0.00 | -5.80 | -0.16 | 0.09 | 0.00 | -27.02 | -0.62 |
| P | T6 | v3b | [40,80) | 6 | 0.00 | 0.00 | -10.12 | -0.29 | -8.20 | -0.28 | 1.79 | 0.05 | 3.11 | 0.11 | 0.00 | 0.00 | 0.33 | 0.01 | -0.88 | -0.02 | 5.97 | 0.20 | 0.00 | 0.00 | -6.41 | -0.22 | 0.78 | 0.02 | -10.92 | -0.31 |
| P | T6 | v3b | [80,160) | 6 | -0.52 | -0.02 | -15.09 | -0.41 | -6.17 | -0.19 | 1.74 | 0.06 | 4.53 | 0.14 | 0.00 | 0.00 | 2.84 | 0.11 | -2.08 | -0.08 | 7.17 | 0.21 | 0.00 | 0.00 | -6.41 | -0.17 | -0.38 | -0.01 | -10.58 | -0.36 |
| P | T6 | v3b | [160,inf) | 17 | -0.36 | -0.01 | -7.68 | -0.32 | -4.40 | -0.23 | 2.47 | 0.13 | 1.19 | 0.06 | 0.00 | 0.00 | 3.57 | 0.14 | -0.25 | -0.01 | 4.60 | 0.17 | 0.00 | 0.00 | -3.55 | -0.15 | 0.04 | 0.00 | -5.15 | -0.20 |


## carriers

| capture | sensor | rank | component | mse_share | median_pct | median_abs_pct | median_offset_mm | points_to |
|---|---|---|---|---|---|---|---|---|
| T0 | ip | 1 | hidden | 0.52 | 11.53 | 11.53 | 0.38 | F1 capture, F3 hidden scale, F7 |
| T0 | ip | 2 | far | 0.52 | 5.07 | 5.07 | 0.22 | F5 votes, F7 silhouette carving |
| T0 | ip | 3 | top | 0.07 | -1.39 | 2.67 | -0.04 | F4 shell, F5 margin / votes |
| T0 | ip | 4 | shell | 0.07 | 2.58 | 2.58 | 0.09 | F4 shell scale |
| T0 | ip | 5 | side | 0.02 | -2.92 | 3.67 | -0.08 | F5 margin / votes, F7 silhouette carving |
| T0 | ip | 6 | residual | 0.00 | -0.00 | 0.14 | -0.00 | none (truth discretisation, clamps) |
| T0 | ip | 7 | bottom_vis | 0.00 | 0.16 | 0.33 | 0.00 | F1 capture, F5 |
| T0 | ip | 8 | neighbour | 0.00 | 0.00 | 0.00 | 0.00 | none (no neighbour on a single-food plate) |
| T0 | ip | 9 | mesh_closing | -0.00 | 0.00 | 0.00 | 0.00 | F2 estimator (plane-closing path only) |
| T0 | ip | 10 | deep | -0.01 | 0.00 | 0.00 | 0.00 | F5 margin |
| T0 | ip | 11 | support | -0.01 | 0.00 | 0.44 | 0.00 | none of F1-F8 (the support height: a new family would be needed) |
| T0 | ip | 12 | hidden_model | -0.17 | -6.45 | 6.45 | -0.17 | F3 hidden scale |
| T0 | v3b | 1 | far | 0.43 | 6.02 | 6.02 | 0.24 | F5 votes, F7 silhouette carving |
| T0 | v3b | 2 | hidden | 0.30 | 9.59 | 9.59 | 0.38 | F1 capture, F3 hidden scale, F7 |
| T0 | v3b | 3 | side | 0.19 | -2.53 | 3.01 | -0.06 | F5 margin / votes, F7 silhouette carving |
| T0 | v3b | 4 | top | 0.12 | -5.19 | 5.90 | -0.16 | F4 shell, F5 margin / votes |
| T0 | v3b | 5 | residual | 0.01 | -0.04 | 0.22 | -0.00 | none (truth discretisation, clamps) |
| T0 | v3b | 6 | support | 0.01 | -0.04 | 1.44 | -0.00 | none of F1-F8 (the support height: a new family would be needed) |
| T0 | v3b | 7 | bottom_vis | 0.01 | 0.13 | 0.46 | 0.01 | F1 capture, F5 |
| T0 | v3b | 8 | mesh_closing | 0.00 | 0.00 | 0.00 | 0.00 | F2 estimator (plane-closing path only) |
| T0 | v3b | 9 | neighbour | 0.00 | 0.00 | 0.00 | 0.00 | none (no neighbour on a single-food plate) |
| T0 | v3b | 10 | hidden_model | -0.01 | -6.47 | 6.47 | -0.18 | F3 hidden scale |
| T0 | v3b | 11 | deep | -0.02 | -0.02 | 0.02 | -0.00 | F5 margin |
| T0 | v3b | 12 | shell | -0.03 | 3.79 | 3.79 | 0.12 | F4 shell scale |
| T2 | ip | 1 | far | 0.43 | 1.51 | 1.51 | 0.05 | F5 votes, F7 silhouette carving |
| T2 | ip | 2 | hidden | 0.24 | 2.80 | 2.80 | 0.10 | F1 capture, F3 hidden scale, F7 |
| T2 | ip | 3 | side | 0.21 | -4.08 | 4.42 | -0.10 | F5 margin / votes, F7 silhouette carving |
| T2 | ip | 4 | top | 0.15 | -3.12 | 3.88 | -0.09 | F4 shell, F5 margin / votes |
| T2 | ip | 5 | bottom_vis | 0.09 | 0.90 | 2.42 | 0.02 | F1 capture, F5 |
| T2 | ip | 6 | shell | 0.07 | 5.32 | 5.32 | 0.16 | F4 shell scale |
| T2 | ip | 7 | residual | 0.00 | 0.00 | 0.17 | -0.00 | none (truth discretisation, clamps) |
| T2 | ip | 8 | neighbour | 0.00 | 0.00 | 0.00 | 0.00 | none (no neighbour on a single-food plate) |
| T2 | ip | 9 | deep | -0.00 | 0.00 | 0.00 | 0.00 | F5 margin |
| T2 | ip | 10 | mesh_closing | -0.02 | 0.00 | 0.00 | 0.00 | F2 estimator (plane-closing path only) |
| T2 | ip | 11 | support | -0.05 | -0.00 | 0.65 | -0.00 | none of F1-F8 (the support height: a new family would be needed) |
| T2 | ip | 12 | hidden_model | -0.13 | -6.15 | 6.15 | -0.17 | F3 hidden scale |
| T2 | v3b | 1 | side | 0.41 | -4.64 | 6.05 | -0.16 | F5 margin / votes, F7 silhouette carving |
| T2 | v3b | 2 | top | 0.38 | -9.28 | 9.28 | -0.26 | F4 shell, F5 margin / votes |
| T2 | v3b | 3 | hidden_model | 0.12 | -6.63 | 6.63 | -0.17 | F3 hidden scale |
| T2 | v3b | 4 | hidden | 0.12 | 1.22 | 2.06 | 0.04 | F1 capture, F3 hidden scale, F7 |
| T2 | v3b | 5 | support | 0.06 | -0.31 | 2.21 | -0.01 | none of F1-F8 (the support height: a new family would be needed) |
| T2 | v3b | 6 | bottom_vis | 0.06 | 1.97 | 3.46 | 0.05 | F1 capture, F5 |
| T2 | v3b | 7 | deep | 0.05 | -0.28 | 0.28 | -0.01 | F5 margin |
| T2 | v3b | 8 | far | 0.04 | 3.09 | 3.09 | 0.08 | F5 votes, F7 silhouette carving |
| T2 | v3b | 9 | residual | 0.01 | 0.01 | 0.16 | 0.00 | none (truth discretisation, clamps) |
| T2 | v3b | 10 | neighbour | 0.00 | 0.00 | 0.00 | 0.00 | none (no neighbour on a single-food plate) |
| T2 | v3b | 11 | mesh_closing | -0.00 | 0.00 | 0.00 | 0.00 | F2 estimator (plane-closing path only) |
| T2 | v3b | 12 | shell | -0.22 | 8.11 | 8.11 | 0.23 | F4 shell scale |
| T6 | ip | 1 | side | 0.23 | -3.32 | 5.45 | -0.08 | F5 margin / votes, F7 silhouette carving |
| T6 | ip | 2 | far | 0.22 | 1.80 | 1.80 | 0.08 | F5 votes, F7 silhouette carving |
| T6 | ip | 3 | shell | 0.18 | 5.40 | 5.40 | 0.17 | F4 shell scale |
| T6 | ip | 4 | top | 0.12 | -3.44 | 5.59 | -0.11 | F4 shell, F5 margin / votes |
| T6 | ip | 5 | hidden | 0.10 | 1.25 | 2.32 | 0.05 | F1 capture, F3 hidden scale, F7 |
| T6 | ip | 6 | bottom_vis | 0.10 | 0.69 | 1.87 | 0.01 | F1 capture, F5 |
| T6 | ip | 7 | mesh_closing | 0.08 | 0.00 | 0.00 | 0.00 | F2 estimator (plane-closing path only) |
| T6 | ip | 8 | deep | 0.05 | 0.00 | 0.00 | 0.00 | F5 margin |
| T6 | ip | 9 | neighbour | 0.00 | 0.00 | 0.00 | 0.00 | none (no neighbour on a single-food plate) |
| T6 | ip | 10 | residual | -0.00 | 0.02 | 0.12 | 0.00 | none (truth discretisation, clamps) |
| T6 | ip | 11 | hidden_model | -0.01 | -6.97 | 6.97 | -0.18 | F3 hidden scale |
| T6 | ip | 12 | support | -0.06 | -0.21 | 2.57 | -0.01 | none of F1-F8 (the support height: a new family would be needed) |
| T6 | v3b | 1 | side | 0.29 | -3.00 | 7.31 | -0.08 | F5 margin / votes, F7 silhouette carving |
| T6 | v3b | 2 | top | 0.25 | -6.95 | 7.80 | -0.20 | F4 shell, F5 margin / votes |
| T6 | v3b | 3 | deep | 0.16 | -0.15 | 0.15 | -0.00 | F5 margin |
| T6 | v3b | 4 | hidden | 0.14 | 0.92 | 1.43 | 0.03 | F1 capture, F3 hidden scale, F7 |
| T6 | v3b | 5 | bottom_vis | 0.09 | 1.41 | 3.35 | 0.02 | F1 capture, F5 |
| T6 | v3b | 6 | support | 0.07 | -0.87 | 4.96 | -0.04 | none of F1-F8 (the support height: a new family would be needed) |
| T6 | v3b | 7 | hidden_model | 0.06 | -6.96 | 6.96 | -0.19 | F3 hidden scale |
| T6 | v3b | 8 | mesh_closing | 0.01 | 0.00 | 0.00 | 0.00 | F2 estimator (plane-closing path only) |
| T6 | v3b | 9 | far | 0.00 | 4.23 | 4.23 | 0.16 | F5 votes, F7 silhouette carving |
| T6 | v3b | 10 | neighbour | 0.00 | 0.00 | 0.00 | 0.00 | none (no neighbour on a single-food plate) |
| T6 | v3b | 11 | residual | -0.00 | 0.01 | 0.20 | 0.00 | none (truth discretisation, clamps) |
| T6 | v3b | 12 | shell | -0.07 | 8.05 | 8.05 | 0.27 | F4 shell scale |


## f7_trigger

| capture | sensor | n | median_abs_side_pct | median_abs_hidden_net_pct | trigger |
|---|---|---|---|---|---|
| T2 | ip | 46 | 4.42 | 3.84 | True |
| T2 | v3b | 46 | 6.05 | 5.02 | True |
| T6 | ip | 46 | 5.45 | 4.67 | True |
| T6 | v3b | 46 | 7.31 | 5.97 | True |


## offset_law

| masks | rung | capture | sensor | knob | n | d_star_mm | d_lo | d_hi | r2_offset_law | r2_const_bias | loglog_slope | median_r_eq_mm | d_required_mm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gt | B | T0 | ip | stock | 46 | 0.81 | 0.27 | 1.63 | 0.25 | 0.41 | 0.82 | 27.80 | 0.46 |
| gt | B | T0 | v3b | stock | 46 | 0.05 | -0.58 | 1.01 | 0.00 | 0.10 | 0.82 | 27.80 | 0.46 |
| gt | B | T2 | ip | stock | 46 | 0.23 | -0.19 | 0.83 | 0.04 | 0.10 | 0.86 | 27.80 | 0.46 |
| gt | B | T2 | v3b | stock | 46 | -1.35 | -1.87 | -0.45 | 0.45 | 0.14 | 0.44 | 27.80 | 0.46 |
| gt | B | T6 | ip | stock | 46 | 0.08 | -0.33 | 0.64 | 0.01 | 0.01 | 0.81 | 27.80 | 0.46 |
| gt | B | T6 | v3b | stock | 46 | -0.56 | -1.23 | 0.16 | 0.09 | 0.02 | 0.76 | 27.80 | 0.46 |
| gt | NP | T0 | ip | stock | 46 | 0.63 | 0.29 | 1.14 | 0.27 | 0.44 | 1.15 | 27.80 | 0.46 |
| gt | NP | T0 | v3b | stock | 46 | 0.63 | 0.29 | 1.14 | 0.27 | 0.44 | 1.15 | 27.80 | 0.46 |
| gt | NP | T2 | ip | stock | 46 | -0.33 | -0.55 | 0.03 | 0.21 | 0.03 | 0.62 | 27.80 | 0.46 |
| gt | NP | T2 | v3b | stock | 46 | -0.33 | -0.55 | 0.03 | 0.21 | 0.03 | 0.62 | 27.80 | 0.46 |
| gt | NP | T6 | ip | stock | 46 | -0.43 | -0.64 | -0.07 | 0.33 | 0.08 | 0.53 | 27.80 | 0.46 |
| gt | NP | T6 | v3b | stock | 46 | -0.43 | -0.64 | -0.07 | 0.33 | 0.08 | 0.53 | 27.80 | 0.46 |
| gt | P | T0 | ip | stock | 46 | 0.88 | 0.41 | 1.54 | 0.35 | 0.48 | 0.96 | 27.80 | 0.46 |
| gt | P | T0 | v3b | stock | 46 | -0.23 | -0.74 | 0.58 | 0.03 | 0.02 | 0.78 | 27.80 | 0.46 |
| gt | P | T2 | ip | stock | 46 | 0.08 | -0.24 | 0.54 | 0.01 | 0.05 | 0.94 | 27.80 | 0.46 |
| gt | P | T2 | v3b | stock | 46 | -1.38 | -1.86 | -0.64 | 0.50 | 0.19 | 0.35 | 27.80 | 0.46 |
| gt | P | T6 | ip | stock | 46 | -0.39 | -0.84 | 0.25 | 0.13 | 0.02 | 0.76 | 27.80 | 0.46 |
| gt | P | T6 | v3b | stock | 46 | -1.62 | -2.08 | -1.06 | 0.61 | 0.34 | 0.46 | 27.80 | 0.46 |
| sam | B | T0 | ip | stock | 46 | 0.64 | 0.07 | 1.47 | 0.13 | 0.21 | 0.83 | 27.80 | 0.46 |
| sam | B | T0 | v3b | stock | 46 | 0.01 | -0.58 | 0.86 | 0.00 | 0.05 | 0.81 | 27.80 | 0.46 |
| sam | B | T2 | ip | stock | 46 | -0.22 | -0.78 | 0.42 | 0.02 | 0.01 | 0.77 | 27.80 | 0.46 |
| sam | B | T2 | v3b | stock | 46 | -1.53 | -2.00 | -0.78 | 0.39 | 0.17 | 0.47 | 27.80 | 0.46 |
| sam | B | T6 | ip | stock | 46 | -0.68 | -1.19 | 0.01 | 0.10 | 0.09 | 0.59 | 27.80 | 0.46 |
| sam | B | T6 | v3b | stock | 46 | -0.90 | -1.66 | -0.14 | 0.15 | 0.09 | 0.85 | 27.80 | 0.46 |


## captures

| masks | rung | sensor | pairing | T0_median_ape | T0_n | T2_median_ape | T2_n | T6_median_ape | T6_n | T2-T0 | T2-T0_lo | T2-T0_hi | T2-T0_n | T6-T0 | T6-T0_lo | T6-T0_hi | T6-T0_n | T6-T2 | T6-T2_lo | T6-T2_hi | T6-T2_n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gt | B | ip | object | 16.09 | 46 | 9.37 | 46 | 6.99 | 46 | -6.72 | -10.27 | -0.95 | 46 | -9.10 | -15.64 | -1.94 | 46 | -2.38 | -10.23 | 1.98 | 46 |
| gt | B | v3b | object | 12.26 | 46 | 13.18 | 46 | 10.65 | 46 | 0.92 | -4.54 | 8.73 | 46 | -1.61 | -5.63 | 4.24 | 46 | -2.53 | -9.55 | 4.12 | 46 |
| gt | NP | ip | object | 9.43 | 46 | 6.58 | 46 | 6.58 | 46 | -2.85 | -10.68 | 0.05 | 46 | -2.84 | -10.81 | 0.06 | 46 | 0.01 | -0.85 | 1.00 | 46 |
| gt | NP | v3b | object | 9.43 | 46 | 6.58 | 46 | 6.58 | 46 | -2.85 | -10.68 | 0.05 | 46 | -2.84 | -10.81 | 0.06 | 46 | 0.01 | -0.85 | 1.00 | 46 |
| gt | P | ip | object | 13.08 | 46 | 8.88 | 46 | 8.46 | 46 | -4.20 | -10.52 | 0.06 | 46 | -4.62 | -10.02 | 1.50 | 46 | -0.42 | -2.03 | 3.87 | 46 |
| gt | P | v3b | object | 8.03 | 46 | 10.71 | 46 | 14.87 | 46 | 2.68 | -2.94 | 6.74 | 46 | 6.84 | -0.84 | 15.33 | 46 | 4.17 | -0.81 | 11.44 | 46 |


## rung_gaps

| masks | capture | sensor | pairing | B_median_ape | B_signed_median | B_n | P_median_ape | P_signed_median | P_n | NP_median_ape | NP_signed_median | NP_n | B-P | B-P_lo | B-P_hi | B-P_n | P-NP | P-NP_lo | P-NP_hi | P-NP_n | B-NP | B-NP_lo | B-NP_hi | B-NP_n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gt | T0 | ip | object | 16.09 | 12.68 | 46 | 13.08 | 12.55 | 46 | 9.43 | 9.22 | 46 | 3.01 | -1.08 | 7.86 | 46 | 3.65 | -0.61 | 7.24 | 46 | 6.66 | 0.70 | 12.41 | 46 |
| gt | T0 | v3b | object | 12.26 | 10.50 | 46 | 8.03 | 5.49 | 46 | 9.43 | 9.22 | 46 | 4.23 | 1.99 | 5.95 | 46 | -1.40 | -6.89 | 1.69 | 46 | 2.83 | -2.70 | 6.09 | 46 |
| gt | T2 | ip | object | 9.37 | 4.53 | 46 | 8.88 | 2.89 | 46 | 6.58 | -2.31 | 46 | 0.49 | -2.22 | 8.04 | 46 | 2.30 | -2.15 | 4.81 | 46 | 2.79 | 0.38 | 9.97 | 46 |
| gt | T2 | v3b | object | 13.18 | -3.65 | 46 | 10.71 | -4.38 | 46 | 6.58 | -2.31 | 46 | 2.47 | -0.96 | 8.28 | 46 | 4.13 | -0.98 | 8.45 | 46 | 6.60 | 1.30 | 14.55 | 46 |
| gt | T6 | ip | object | 6.99 | -0.08 | 46 | 8.46 | -1.71 | 46 | 6.58 | -3.51 | 46 | -1.47 | -5.75 | 1.69 | 46 | 1.88 | -0.35 | 5.61 | 46 | 0.40 | -2.12 | 4.23 | 46 |
| gt | T6 | v3b | object | 10.65 | -1.23 | 46 | 14.87 | -13.47 | 46 | 6.58 | -3.51 | 46 | -4.22 | -12.91 | 4.63 | 46 | 8.29 | 2.84 | 17.04 | 46 | 4.07 | 0.52 | 10.66 | 46 |


## estimators

| masks | rung | capture | sensor | estimator | n | median_ape | minus_stock | lo | hi |
|---|---|---|---|---|---|---|---|---|---|
| gt | B | T0 | ip | carve | 46 | 16.45 | 0.36 | 0.00 | 4.14 |
| gt | B | T0 | ip | plane | 46 | 7.67 | -8.42 | -12.59 | -3.41 |
| gt | B | T0 | v3b | carve | 46 | 12.76 | 0.50 | 0.00 | 2.61 |
| gt | B | T0 | v3b | plane | 46 | 5.83 | -6.43 | -10.38 | -3.12 |
| gt | B | T2 | ip | carve | 46 | 9.37 | 0.00 | 0.00 | 0.00 |
| gt | B | T2 | ip | plane | 46 | 7.71 | -1.66 | -7.83 | 1.51 |
| gt | B | T2 | v3b | carve | 46 | 13.59 | 0.41 | 0.00 | 4.48 |
| gt | B | T2 | v3b | plane | 46 | 6.76 | -6.41 | -13.19 | -1.29 |
| gt | B | T6 | ip | carve | 46 | 10.43 | 3.44 | 0.00 | 7.71 |
| gt | B | T6 | ip | plane | 46 | 9.47 | 2.49 | -2.19 | 8.04 |
| gt | B | T6 | v3b | carve | 46 | 15.29 | 4.64 | -0.45 | 10.51 |
| gt | B | T6 | v3b | plane | 46 | 8.59 | -2.06 | -8.30 | 2.34 |
| gt | NP | T0 | ip | carve | 46 | 9.43 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | ip | plane | 46 | 5.66 | -3.77 | -8.61 | -0.01 |
| gt | NP | T0 | v3b | carve | 46 | 9.43 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | v3b | plane | 46 | 5.66 | -3.77 | -8.61 | -0.01 |
| gt | NP | T2 | ip | carve | 46 | 6.58 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | ip | plane | 46 | 6.26 | -0.32 | -2.18 | 2.28 |
| gt | NP | T2 | v3b | carve | 46 | 6.58 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | v3b | plane | 46 | 6.26 | -0.32 | -2.18 | 2.28 |
| gt | NP | T6 | ip | carve | 46 | 6.58 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | ip | plane | 46 | 9.96 | 3.38 | -1.57 | 8.06 |
| gt | NP | T6 | v3b | carve | 46 | 6.58 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | v3b | plane | 46 | 9.96 | 3.38 | -1.57 | 8.06 |
| gt | P | T0 | ip | carve | 46 | 13.26 | 0.18 | 0.00 | 3.24 |
| gt | P | T0 | ip | plane | 46 | 7.47 | -5.61 | -10.58 | -0.75 |
| gt | P | T0 | v3b | carve | 46 | 8.65 | 0.63 | 0.00 | 2.52 |
| gt | P | T0 | v3b | plane | 46 | 5.60 | -2.43 | -6.59 | 0.73 |
| gt | P | T2 | ip | carve | 46 | 8.88 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | ip | plane | 46 | 8.65 | -0.23 | -3.27 | 3.40 |
| gt | P | T2 | v3b | carve | 46 | 10.71 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | v3b | plane | 46 | 6.96 | -3.75 | -8.32 | 2.51 |
| gt | P | T6 | ip | carve | 46 | 8.46 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | ip | plane | 46 | 10.76 | 2.30 | -3.76 | 6.50 |
| gt | P | T6 | v3b | carve | 46 | 14.87 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | v3b | plane | 46 | 10.15 | -4.72 | -14.65 | 1.44 |
| sam | B | T0 | ip | carve | 46 | 18.62 | 0.40 | 0.00 | 4.56 |
| sam | B | T0 | ip | plane | 46 | 7.90 | -10.32 | -14.55 | -2.91 |
| sam | B | T0 | v3b | carve | 46 | 15.36 | 1.77 | 0.00 | 3.77 |
| sam | B | T0 | v3b | plane | 46 | 5.59 | -8.00 | -13.47 | -4.83 |
| sam | B | T2 | ip | carve | 46 | 13.59 | 0.00 | 0.00 | 0.00 |
| sam | B | T2 | ip | plane | 46 | 8.40 | -5.19 | -9.89 | 0.53 |
| sam | B | T2 | v3b | carve | 46 | 14.96 | 0.47 | 0.00 | 3.75 |
| sam | B | T2 | v3b | plane | 46 | 7.43 | -7.06 | -18.45 | -1.23 |
| sam | B | T6 | ip | carve | 46 | 13.12 | 3.38 | 0.00 | 7.59 |
| sam | B | T6 | ip | plane | 46 | 13.49 | 3.75 | -1.96 | 8.12 |
| sam | B | T6 | v3b | carve | 46 | 22.16 | 2.20 | 0.00 | 8.84 |
| sam | B | T6 | v3b | plane | 46 | 9.25 | -10.72 | -15.57 | 0.00 |


## groups

| masks | rung | capture | sensor | knob | group | n | median_pct | lo | hi | median_abs_pct | median_offset_mm | off_lo | off_hi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gt | B | T0 | ip | stock | surface | 46 | -0.27 | -1.78 | 1.85 | 5.40 | -0.01 | -0.09 | 0.08 |
| gt | B | T0 | ip | stock | hidden_net | 46 | 4.98 | -0.28 | 8.32 | 6.25 | 0.16 | -0.01 | 0.31 |
| gt | B | T0 | ip | stock | contamination | 46 | 5.07 | 2.87 | 9.28 | 5.07 | 0.21 | 0.07 | 0.33 |
| gt | B | T0 | ip | stock | unseen | 46 | 19.25 | 15.00 | 27.14 | 19.25 | 0.65 | 0.47 | 0.86 |
| gt | B | T0 | ip | stock | support | 46 | 0.00 | -0.03 | 0.18 | 0.44 | 0.00 | -0.00 | 0.01 |
| gt | B | T0 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T0 | v3b | stock | surface | 46 | -2.05 | -5.48 | -0.66 | 5.27 | -0.10 | -0.15 | -0.03 |
| gt | B | T0 | v3b | stock | hidden_net | 46 | 4.13 | -2.03 | 7.56 | 7.51 | 0.17 | -0.03 | 0.29 |
| gt | B | T0 | v3b | stock | contamination | 46 | 5.91 | 2.46 | 8.35 | 5.91 | 0.23 | 0.06 | 0.29 |
| gt | B | T0 | v3b | stock | unseen | 46 | 18.60 | 12.10 | 28.34 | 18.60 | 0.71 | 0.49 | 0.79 |
| gt | B | T0 | v3b | stock | support | 46 | -0.04 | -0.42 | 0.16 | 1.44 | -0.00 | -0.01 | 0.01 |
| gt | B | T0 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T2 | ip | stock | surface | 46 | 1.76 | -6.61 | 5.44 | 8.96 | 0.06 | -0.18 | 0.15 |
| gt | B | T2 | ip | stock | hidden_net | 46 | -2.46 | -4.21 | -0.83 | 3.84 | -0.08 | -0.11 | -0.02 |
| gt | B | T2 | ip | stock | contamination | 46 | 1.49 | 0.67 | 3.29 | 1.49 | 0.05 | 0.02 | 0.10 |
| gt | B | T2 | ip | stock | unseen | 46 | 7.28 | 3.50 | 15.24 | 7.28 | 0.16 | 0.13 | 0.38 |
| gt | B | T2 | ip | stock | support | 46 | -0.00 | -0.23 | 0.06 | 0.65 | -0.00 | -0.01 | 0.00 |
| gt | B | T2 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T2 | v3b | stock | surface | 46 | -2.64 | -14.86 | 2.05 | 9.21 | -0.09 | -0.25 | 0.03 |
| gt | B | T2 | v3b | stock | hidden_net | 46 | -3.82 | -7.53 | -2.31 | 5.02 | -0.13 | -0.17 | -0.08 |
| gt | B | T2 | v3b | stock | contamination | 46 | 1.14 | 0.00 | 3.05 | 3.03 | 0.03 | 0.00 | 0.10 |
| gt | B | T2 | v3b | stock | unseen | 46 | 5.38 | 1.65 | 7.88 | 5.85 | 0.19 | 0.07 | 0.32 |
| gt | B | T2 | v3b | stock | support | 46 | -0.31 | -1.83 | -0.00 | 2.21 | -0.01 | -0.06 | -0.00 |
| gt | B | T2 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T6 | ip | stock | surface | 46 | 0.21 | -3.08 | 4.12 | 10.68 | 0.01 | -0.14 | 0.19 |
| gt | B | T6 | ip | stock | hidden_net | 46 | -4.07 | -8.37 | -2.44 | 4.67 | -0.12 | -0.18 | -0.09 |
| gt | B | T6 | ip | stock | contamination | 46 | 1.80 | 1.19 | 3.76 | 1.80 | 0.07 | 0.03 | 0.17 |
| gt | B | T6 | ip | stock | unseen | 46 | 5.23 | 2.89 | 12.49 | 5.23 | 0.16 | 0.11 | 0.33 |
| gt | B | T6 | ip | stock | support | 46 | -0.21 | -1.09 | 0.02 | 2.57 | -0.01 | -0.03 | 0.00 |
| gt | B | T6 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T6 | v3b | stock | surface | 46 | 1.01 | -4.99 | 10.79 | 14.86 | 0.03 | -0.18 | 0.23 |
| gt | B | T6 | v3b | stock | hidden_net | 46 | -5.97 | -13.99 | -3.10 | 5.97 | -0.18 | -0.24 | -0.12 |
| gt | B | T6 | v3b | stock | contamination | 46 | 2.76 | 0.76 | 5.76 | 4.22 | 0.06 | 0.02 | 0.20 |
| gt | B | T6 | v3b | stock | unseen | 46 | 4.59 | 3.37 | 7.68 | 4.94 | 0.19 | 0.07 | 0.31 |
| gt | B | T6 | v3b | stock | support | 46 | -0.87 | -4.11 | -0.01 | 4.96 | -0.04 | -0.10 | -0.00 |
| gt | B | T6 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | ip | stock | surface | 46 | -1.81 | -2.94 | -0.89 | 2.05 | -0.06 | -0.09 | -0.03 |
| gt | NP | T0 | ip | stock | hidden_net | 46 | 5.23 | 3.93 | 8.72 | 6.13 | 0.20 | 0.09 | 0.30 |
| gt | NP | T0 | ip | stock | contamination | 46 | 2.85 | 1.39 | 4.37 | 2.85 | 0.07 | 0.03 | 0.17 |
| gt | NP | T0 | ip | stock | unseen | 46 | 18.38 | 12.77 | 24.06 | 18.38 | 0.51 | 0.40 | 0.77 |
| gt | NP | T0 | ip | stock | support | 46 | 0.00 | 0.00 | 0.11 | 0.08 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | v3b | stock | surface | 46 | -1.81 | -2.94 | -0.89 | 2.05 | -0.06 | -0.09 | -0.03 |
| gt | NP | T0 | v3b | stock | hidden_net | 46 | 5.23 | 3.93 | 8.72 | 6.13 | 0.20 | 0.09 | 0.30 |
| gt | NP | T0 | v3b | stock | contamination | 46 | 2.85 | 1.39 | 4.37 | 2.85 | 0.07 | 0.03 | 0.17 |
| gt | NP | T0 | v3b | stock | unseen | 46 | 18.38 | 12.77 | 24.06 | 18.38 | 0.51 | 0.40 | 0.77 |
| gt | NP | T0 | v3b | stock | support | 46 | 0.00 | 0.00 | 0.11 | 0.08 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | ip | stock | surface | 46 | -4.08 | -8.85 | -2.72 | 4.08 | -0.16 | -0.19 | -0.12 |
| gt | NP | T2 | ip | stock | hidden_net | 46 | -1.88 | -2.72 | -0.82 | 2.98 | -0.06 | -0.08 | -0.02 |
| gt | NP | T2 | ip | stock | contamination | 46 | 0.34 | 0.01 | 0.82 | 0.34 | 0.01 | 0.00 | 0.03 |
| gt | NP | T2 | ip | stock | unseen | 46 | 6.15 | 2.85 | 11.97 | 6.15 | 0.12 | 0.08 | 0.38 |
| gt | NP | T2 | ip | stock | support | 46 | 0.00 | 0.00 | 0.12 | 0.08 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | v3b | stock | surface | 46 | -4.08 | -8.85 | -2.72 | 4.08 | -0.16 | -0.19 | -0.12 |
| gt | NP | T2 | v3b | stock | hidden_net | 46 | -1.88 | -2.72 | -0.82 | 2.98 | -0.06 | -0.08 | -0.02 |
| gt | NP | T2 | v3b | stock | contamination | 46 | 0.34 | 0.01 | 0.82 | 0.34 | 0.01 | 0.00 | 0.03 |
| gt | NP | T2 | v3b | stock | unseen | 46 | 6.15 | 2.85 | 11.97 | 6.15 | 0.12 | 0.08 | 0.38 |
| gt | NP | T2 | v3b | stock | support | 46 | 0.00 | 0.00 | 0.12 | 0.08 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | ip | stock | surface | 46 | -3.97 | -9.03 | -3.31 | 4.27 | -0.17 | -0.21 | -0.09 |
| gt | NP | T6 | ip | stock | hidden_net | 46 | -2.23 | -3.09 | -1.54 | 3.09 | -0.07 | -0.09 | -0.05 |
| gt | NP | T6 | ip | stock | contamination | 46 | 0.17 | 0.00 | 0.78 | 0.17 | 0.01 | 0.00 | 0.02 |
| gt | NP | T6 | ip | stock | unseen | 46 | 5.77 | 2.65 | 10.39 | 5.77 | 0.09 | 0.06 | 0.28 |
| gt | NP | T6 | ip | stock | support | 46 | 0.00 | 0.00 | 0.13 | 0.09 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | v3b | stock | surface | 46 | -3.97 | -9.03 | -3.31 | 4.27 | -0.17 | -0.21 | -0.09 |
| gt | NP | T6 | v3b | stock | hidden_net | 46 | -2.23 | -3.09 | -1.54 | 3.09 | -0.07 | -0.09 | -0.05 |
| gt | NP | T6 | v3b | stock | contamination | 46 | 0.17 | 0.00 | 0.78 | 0.17 | 0.01 | 0.00 | 0.02 |
| gt | NP | T6 | v3b | stock | unseen | 46 | 5.77 | 2.65 | 10.39 | 5.77 | 0.09 | 0.06 | 0.28 |
| gt | NP | T6 | v3b | stock | support | 46 | 0.00 | 0.00 | 0.13 | 0.09 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | ip | stock | surface | 46 | -2.99 | -5.72 | -0.24 | 5.32 | -0.09 | -0.20 | -0.01 |
| gt | P | T0 | ip | stock | hidden_net | 46 | 6.77 | 4.98 | 12.64 | 7.20 | 0.23 | 0.14 | 0.33 |
| gt | P | T0 | ip | stock | contamination | 46 | 4.87 | 2.97 | 9.37 | 4.87 | 0.19 | 0.07 | 0.32 |
| gt | P | T0 | ip | stock | unseen | 46 | 22.61 | 16.23 | 33.38 | 22.61 | 0.68 | 0.53 | 0.85 |
| gt | P | T0 | ip | stock | support | 46 | 0.01 | 0.00 | 0.16 | 0.06 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | v3b | stock | surface | 46 | -9.01 | -13.36 | -3.60 | 9.01 | -0.22 | -0.28 | -0.14 |
| gt | P | T0 | v3b | stock | hidden_net | 46 | 5.45 | 3.20 | 6.46 | 6.50 | 0.19 | 0.06 | 0.26 |
| gt | P | T0 | v3b | stock | contamination | 46 | 4.38 | 1.19 | 5.72 | 4.38 | 0.17 | 0.03 | 0.24 |
| gt | P | T0 | v3b | stock | unseen | 46 | 17.81 | 14.54 | 25.85 | 17.81 | 0.61 | 0.50 | 0.72 |
| gt | P | T0 | v3b | stock | support | 46 | 0.00 | -0.07 | 0.02 | 0.38 | 0.00 | -0.00 | 0.00 |
| gt | P | T0 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | ip | stock | surface | 46 | -4.82 | -9.85 | -1.25 | 7.94 | -0.20 | -0.29 | -0.03 |
| gt | P | T2 | ip | stock | hidden_net | 46 | -0.28 | -1.42 | 2.78 | 3.40 | -0.01 | -0.06 | 0.06 |
| gt | P | T2 | ip | stock | contamination | 46 | 1.84 | 0.81 | 4.23 | 1.84 | 0.06 | 0.02 | 0.10 |
| gt | P | T2 | ip | stock | unseen | 46 | 13.58 | 5.91 | 19.17 | 13.58 | 0.28 | 0.19 | 0.47 |
| gt | P | T2 | ip | stock | support | 46 | 0.00 | 0.00 | 0.13 | 0.05 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | v3b | stock | surface | 46 | -9.39 | -15.52 | -4.97 | 11.23 | -0.26 | -0.40 | -0.17 |
| gt | P | T2 | v3b | stock | hidden_net | 46 | -1.92 | -3.62 | -0.57 | 2.87 | -0.07 | -0.09 | -0.02 |
| gt | P | T2 | v3b | stock | contamination | 46 | 1.20 | 0.00 | 2.43 | 2.15 | 0.03 | 0.00 | 0.09 |
| gt | P | T2 | v3b | stock | unseen | 46 | 6.53 | 5.01 | 11.83 | 7.25 | 0.24 | 0.15 | 0.34 |
| gt | P | T2 | v3b | stock | support | 46 | 0.00 | -0.02 | 0.04 | 0.48 | 0.00 | -0.00 | 0.00 |
| gt | P | T2 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | ip | stock | surface | 46 | -6.77 | -12.22 | -5.24 | 9.13 | -0.25 | -0.37 | -0.13 |
| gt | P | T6 | ip | stock | hidden_net | 46 | -0.70 | -1.71 | 0.87 | 2.22 | -0.02 | -0.07 | 0.02 |
| gt | P | T6 | ip | stock | contamination | 46 | 1.08 | 0.54 | 2.56 | 1.08 | 0.04 | 0.02 | 0.07 |
| gt | P | T6 | ip | stock | unseen | 46 | 10.17 | 5.34 | 14.35 | 10.17 | 0.23 | 0.13 | 0.41 |
| gt | P | T6 | ip | stock | support | 46 | 0.00 | 0.00 | 0.07 | 0.04 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | v3b | stock | surface | 46 | -14.84 | -26.14 | -8.07 | 14.84 | -0.41 | -0.50 | -0.33 |
| gt | P | T6 | v3b | stock | hidden_net | 46 | -2.13 | -3.32 | -1.47 | 2.34 | -0.08 | -0.10 | -0.03 |
| gt | P | T6 | v3b | stock | contamination | 46 | 0.00 | -0.52 | 0.95 | 2.16 | 0.00 | -0.01 | 0.03 |
| gt | P | T6 | v3b | stock | unseen | 46 | 5.58 | 3.99 | 10.94 | 7.07 | 0.19 | 0.13 | 0.28 |
| gt | P | T6 | v3b | stock | support | 46 | 0.00 | -0.40 | 0.02 | 0.67 | 0.00 | -0.01 | 0.00 |
| gt | P | T6 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T0 | ip | stock | surface | 46 | -1.34 | -4.80 | 1.35 | 6.03 | -0.05 | -0.17 | 0.03 |
| sam | B | T0 | ip | stock | hidden_net | 46 | 4.42 | -1.08 | 8.22 | 6.56 | 0.15 | -0.03 | 0.29 |
| sam | B | T0 | ip | stock | contamination | 46 | 4.07 | 2.51 | 9.10 | 5.45 | 0.20 | 0.04 | 0.32 |
| sam | B | T0 | ip | stock | unseen | 46 | 18.74 | 12.45 | 26.34 | 20.05 | 0.62 | 0.46 | 0.84 |
| sam | B | T0 | ip | stock | support | 46 | 0.00 | -0.07 | 0.13 | 0.56 | 0.00 | -0.00 | 0.00 |
| sam | B | T0 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T0 | v3b | stock | surface | 46 | -2.41 | -8.60 | -0.86 | 6.60 | -0.11 | -0.16 | -0.03 |
| sam | B | T0 | v3b | stock | hidden_net | 46 | 3.94 | -2.04 | 7.64 | 7.67 | 0.15 | -0.04 | 0.30 |
| sam | B | T0 | v3b | stock | contamination | 46 | 6.13 | 2.51 | 8.50 | 6.52 | 0.20 | 0.07 | 0.33 |
| sam | B | T0 | v3b | stock | unseen | 46 | 18.78 | 13.45 | 28.27 | 18.91 | 0.70 | 0.45 | 0.80 |
| sam | B | T0 | v3b | stock | support | 46 | -0.02 | -0.20 | 0.15 | 1.46 | -0.00 | -0.01 | 0.01 |
| sam | B | T0 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T2 | ip | stock | surface | 46 | -2.87 | -9.38 | 3.80 | 10.21 | -0.09 | -0.31 | 0.12 |
| sam | B | T2 | ip | stock | hidden_net | 46 | -3.22 | -4.43 | -0.86 | 4.21 | -0.08 | -0.12 | -0.05 |
| sam | B | T2 | ip | stock | contamination | 46 | 1.56 | 0.66 | 3.48 | 2.27 | 0.05 | 0.02 | 0.10 |
| sam | B | T2 | ip | stock | unseen | 46 | 7.35 | 2.58 | 10.96 | 7.69 | 0.16 | 0.09 | 0.37 |
| sam | B | T2 | ip | stock | support | 46 | -0.00 | -0.16 | 0.06 | 0.56 | -0.00 | -0.01 | 0.00 |
| sam | B | T2 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T2 | v3b | stock | surface | 46 | -2.50 | -21.47 | 1.14 | 13.14 | -0.11 | -0.35 | 0.03 |
| sam | B | T2 | v3b | stock | hidden_net | 46 | -4.06 | -7.76 | -2.32 | 5.03 | -0.14 | -0.16 | -0.08 |
| sam | B | T2 | v3b | stock | contamination | 46 | 0.56 | -0.08 | 2.32 | 3.99 | 0.01 | -0.00 | 0.08 |
| sam | B | T2 | v3b | stock | unseen | 46 | 4.81 | 0.88 | 7.38 | 6.40 | 0.16 | 0.02 | 0.33 |
| sam | B | T2 | v3b | stock | support | 46 | -0.35 | -2.18 | -0.03 | 2.26 | -0.01 | -0.06 | -0.00 |
| sam | B | T2 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T6 | ip | stock | surface | 46 | -2.99 | -8.34 | 0.36 | 13.18 | -0.07 | -0.28 | 0.01 |
| sam | B | T6 | ip | stock | hidden_net | 46 | -4.64 | -9.71 | -2.43 | 4.96 | -0.13 | -0.19 | -0.09 |
| sam | B | T6 | ip | stock | contamination | 46 | 1.81 | 1.00 | 4.26 | 3.14 | 0.06 | 0.02 | 0.16 |
| sam | B | T6 | ip | stock | unseen | 46 | 4.44 | 2.37 | 11.02 | 6.03 | 0.15 | 0.11 | 0.32 |
| sam | B | T6 | ip | stock | support | 46 | -0.04 | -0.87 | 0.04 | 1.82 | -0.00 | -0.02 | 0.00 |
| sam | B | T6 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T6 | v3b | stock | surface | 46 | -1.55 | -14.96 | 10.37 | 20.68 | -0.05 | -0.41 | 0.30 |
| sam | B | T6 | v3b | stock | hidden_net | 46 | -5.61 | -11.58 | -3.71 | 5.61 | -0.16 | -0.20 | -0.14 |
| sam | B | T6 | v3b | stock | contamination | 46 | 1.05 | 0.09 | 5.24 | 5.96 | 0.03 | 0.00 | 0.19 |
| sam | B | T6 | v3b | stock | unseen | 46 | 4.17 | 1.90 | 8.12 | 4.32 | 0.16 | 0.04 | 0.36 |
| sam | B | T6 | v3b | stock | support | 46 | -1.97 | -6.15 | -0.84 | 6.08 | -0.06 | -0.18 | -0.01 |
| sam | B | T6 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |


## required_offset

| band | n_items | median_r_eq_mm | d_required_mm |
|---|---|---|---|
| [0,10) | 144 | 11.63 | 0.19 |
| [10,20) | 72 | 15.17 | 0.25 |
| [20,40) | 192 | 18.83 | 0.31 |
| [40,80) | 144 | 24.93 | 0.42 |
| [80,160) | 144 | 30.73 | 0.51 |
| [160,inf) | 408 | 36.19 | 0.60 |


## sam_recall

| capture | sensor | gt_items | gt_items_found | recall | sam_scored_items | sam_items_per_found_gt_item | scenes_gt | scenes_sam |
|---|---|---|---|---|---|---|---|---|
| T0 | ip | 46 | 46 | 1.00 | 46 | 1.00 | 46 | 46 |
| T0 | v3b | 46 | 46 | 1.00 | 46 | 1.00 | 46 | 46 |
| T2 | ip | 46 | 46 | 1.00 | 46 | 1.00 | 46 | 46 |
| T2 | v3b | 46 | 46 | 1.00 | 46 | 1.00 | 46 | 46 |
| T6 | ip | 46 | 46 | 1.00 | 46 | 1.00 | 46 | 46 |
| T6 | v3b | 46 | 46 | 1.00 | 46 | 1.00 | 46 | 46 |


## budget_forced_carve

| masks | rung | capture | sensor | knob | component | n | median_pct | lo | hi | median_abs_pct | mse_share | median_offset_mm | off_lo | off_hi | median_abs_offset_mm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gt | B | T0 | ip | stock | support | 46 | 0.00 | -0.03 | 0.18 | 0.44 | -0.00 | 0.00 | -0.00 | 0.01 | 0.01 |
| gt | B | T0 | ip | stock | top | 46 | -1.39 | -2.30 | 0.07 | 2.67 | 0.07 | -0.04 | -0.06 | 0.00 | 0.08 |
| gt | B | T0 | ip | stock | side | 46 | -2.95 | -4.08 | -1.82 | 3.67 | 0.01 | -0.09 | -0.16 | -0.05 | 0.12 |
| gt | B | T0 | ip | stock | bottom_vis | 46 | 0.16 | 0.00 | 0.32 | 0.33 | 0.00 | 0.00 | 0.00 | 0.01 | 0.01 |
| gt | B | T0 | ip | stock | hidden | 46 | 10.87 | 8.44 | 15.71 | 10.87 | 0.52 | 0.38 | 0.20 | 0.48 | 0.38 |
| gt | B | T0 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T0 | ip | stock | far | 46 | 5.07 | 2.87 | 8.36 | 5.07 | 0.51 | 0.22 | 0.07 | 0.33 | 0.22 |
| gt | B | T0 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.01 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T0 | ip | stock | shell | 46 | 2.58 | 1.94 | 4.43 | 2.58 | 0.07 | 0.09 | 0.08 | 0.12 | 0.09 |
| gt | B | T0 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T0 | ip | stock | hidden_model | 46 | -6.30 | -7.85 | -4.60 | 6.30 | -0.17 | -0.17 | -0.18 | -0.16 | 0.17 |
| gt | B | T0 | ip | stock | residual | 46 | -0.00 | -0.09 | 0.03 | 0.14 | 0.00 | -0.00 | -0.00 | 0.00 | 0.00 |
| gt | B | T0 | ip | stock | total | 46 | 12.86 | 10.19 | 19.83 | 16.45 | 1.00 | 0.40 | 0.25 | 0.64 | 0.40 |
| gt | B | T0 | v3b | stock | support | 46 | -0.04 | -0.42 | 0.16 | 1.44 | 0.02 | -0.00 | -0.01 | 0.01 | 0.05 |
| gt | B | T0 | v3b | stock | top | 46 | -5.19 | -8.90 | -3.23 | 5.90 | 0.12 | -0.16 | -0.19 | -0.08 | 0.16 |
| gt | B | T0 | v3b | stock | side | 46 | -2.53 | -3.06 | -0.73 | 3.01 | 0.18 | -0.07 | -0.11 | -0.03 | 0.10 |
| gt | B | T0 | v3b | stock | bottom_vis | 46 | 0.13 | 0.01 | 0.41 | 0.46 | 0.01 | 0.01 | 0.00 | 0.01 | 0.01 |
| gt | B | T0 | v3b | stock | hidden | 46 | 9.59 | 7.65 | 12.44 | 9.59 | 0.31 | 0.38 | 0.18 | 0.51 | 0.38 |
| gt | B | T0 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T0 | v3b | stock | far | 46 | 6.02 | 3.36 | 8.74 | 6.02 | 0.43 | 0.24 | 0.08 | 0.33 | 0.24 |
| gt | B | T0 | v3b | stock | deep | 46 | -0.02 | -0.20 | 0.00 | 0.02 | -0.02 | -0.00 | -0.01 | 0.00 | 0.00 |
| gt | B | T0 | v3b | stock | shell | 46 | 3.79 | 2.85 | 5.07 | 3.79 | -0.03 | 0.12 | 0.09 | 0.14 | 0.12 |
| gt | B | T0 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T0 | v3b | stock | hidden_model | 46 | -6.40 | -8.28 | -4.84 | 6.40 | -0.01 | -0.18 | -0.19 | -0.16 | 0.18 |
| gt | B | T0 | v3b | stock | residual | 46 | -0.04 | -0.12 | 0.07 | 0.22 | 0.01 | -0.00 | -0.00 | 0.00 | 0.01 |
| gt | B | T0 | v3b | stock | total | 46 | 10.72 | 6.18 | 14.77 | 12.76 | 1.00 | 0.34 | 0.13 | 0.47 | 0.39 |
| gt | B | T2 | ip | stock | support | 46 | -0.00 | -0.23 | 0.06 | 0.65 | -0.04 | -0.00 | -0.01 | 0.00 | 0.02 |
| gt | B | T2 | ip | stock | top | 46 | -3.12 | -4.68 | -0.00 | 3.88 | 0.13 | -0.09 | -0.21 | -0.00 | 0.13 |
| gt | B | T2 | ip | stock | side | 46 | -4.08 | -4.84 | -1.71 | 4.42 | 0.19 | -0.10 | -0.19 | -0.03 | 0.14 |
| gt | B | T2 | ip | stock | bottom_vis | 46 | 0.90 | 0.03 | 2.44 | 2.42 | 0.09 | 0.02 | 0.00 | 0.05 | 0.05 |
| gt | B | T2 | ip | stock | hidden | 46 | 2.80 | 1.64 | 8.08 | 2.80 | 0.23 | 0.10 | 0.06 | 0.12 | 0.10 |
| gt | B | T2 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T2 | ip | stock | far | 46 | 1.51 | 0.74 | 3.30 | 1.51 | 0.40 | 0.05 | 0.02 | 0.10 | 0.05 |
| gt | B | T2 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T2 | ip | stock | shell | 46 | 5.36 | 3.70 | 8.73 | 5.36 | 0.10 | 0.16 | 0.12 | 0.19 | 0.16 |
| gt | B | T2 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T2 | ip | stock | hidden_model | 46 | -5.94 | -7.77 | -4.47 | 5.94 | -0.10 | -0.17 | -0.18 | -0.16 | 0.17 |
| gt | B | T2 | ip | stock | residual | 46 | 0.00 | -0.12 | 0.08 | 0.17 | 0.00 | -0.00 | -0.00 | 0.00 | 0.01 |
| gt | B | T2 | ip | stock | total | 46 | 4.53 | 1.77 | 13.39 | 9.37 | 1.00 | 0.13 | 0.06 | 0.31 | 0.33 |
| gt | B | T2 | v3b | stock | support | 46 | -0.31 | -1.83 | -0.00 | 2.21 | 0.04 | -0.01 | -0.06 | -0.00 | 0.06 |
| gt | B | T2 | v3b | stock | top | 46 | -9.28 | -13.17 | -6.46 | 9.28 | 0.36 | -0.26 | -0.31 | -0.24 | 0.26 |
| gt | B | T2 | v3b | stock | side | 46 | -4.64 | -9.95 | -3.05 | 5.85 | 0.39 | -0.16 | -0.24 | -0.10 | 0.17 |
| gt | B | T2 | v3b | stock | bottom_vis | 46 | 1.70 | -0.03 | 3.33 | 3.46 | 0.06 | 0.04 | -0.00 | 0.13 | 0.10 |
| gt | B | T2 | v3b | stock | hidden | 46 | 1.22 | 0.19 | 2.14 | 2.06 | 0.12 | 0.04 | 0.00 | 0.09 | 0.06 |
| gt | B | T2 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T2 | v3b | stock | far | 46 | 3.09 | 1.30 | 4.08 | 3.09 | 0.06 | 0.08 | 0.03 | 0.19 | 0.08 |
| gt | B | T2 | v3b | stock | deep | 46 | -0.28 | -1.31 | -0.09 | 0.28 | 0.05 | -0.01 | -0.04 | -0.00 | 0.01 |
| gt | B | T2 | v3b | stock | shell | 46 | 8.59 | 6.93 | 12.39 | 8.59 | -0.19 | 0.24 | 0.19 | 0.26 | 0.24 |
| gt | B | T2 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T2 | v3b | stock | hidden_model | 46 | -6.43 | -7.59 | -4.93 | 6.43 | 0.11 | -0.17 | -0.19 | -0.15 | 0.17 |
| gt | B | T2 | v3b | stock | residual | 46 | 0.01 | -0.06 | 0.06 | 0.16 | 0.01 | 0.00 | -0.00 | 0.00 | 0.00 |
| gt | B | T2 | v3b | stock | total | 46 | -3.65 | -15.91 | 5.66 | 13.59 | 1.00 | -0.14 | -0.32 | 0.18 | 0.41 |
| gt | B | T6 | ip | stock | support | 46 | -0.21 | -1.09 | 0.02 | 2.57 | -0.07 | -0.01 | -0.03 | 0.00 | 0.06 |
| gt | B | T6 | ip | stock | top | 46 | -4.00 | -5.56 | -2.23 | 5.59 | 0.10 | -0.12 | -0.22 | -0.06 | 0.17 |
| gt | B | T6 | ip | stock | side | 46 | -3.43 | -5.86 | -0.61 | 5.57 | 0.20 | -0.09 | -0.18 | -0.01 | 0.16 |
| gt | B | T6 | ip | stock | bottom_vis | 46 | 0.69 | 0.24 | 1.99 | 1.93 | 0.11 | 0.01 | 0.00 | 0.06 | 0.05 |
| gt | B | T6 | ip | stock | hidden | 46 | 1.25 | 1.05 | 3.13 | 2.32 | 0.12 | 0.05 | 0.03 | 0.07 | 0.06 |
| gt | B | T6 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T6 | ip | stock | far | 46 | 1.80 | 1.19 | 7.67 | 1.80 | 0.42 | 0.08 | 0.03 | 0.20 | 0.08 |
| gt | B | T6 | ip | stock | deep | 46 | 0.00 | -0.01 | 0.00 | 0.00 | -0.02 | 0.00 | -0.00 | 0.00 | 0.00 |
| gt | B | T6 | ip | stock | shell | 46 | 6.49 | 4.71 | 8.46 | 6.49 | 0.27 | 0.19 | 0.17 | 0.21 | 0.19 |
| gt | B | T6 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T6 | ip | stock | hidden_model | 46 | -6.26 | -7.51 | -4.26 | 6.26 | -0.13 | -0.17 | -0.18 | -0.15 | 0.17 |
| gt | B | T6 | ip | stock | residual | 46 | 0.02 | -0.05 | 0.08 | 0.12 | -0.00 | 0.00 | -0.00 | 0.00 | 0.00 |
| gt | B | T6 | ip | stock | total | 46 | 4.18 | -0.59 | 13.20 | 10.43 | 1.00 | 0.09 | -0.01 | 0.29 | 0.27 |
| gt | B | T6 | v3b | stock | support | 46 | -0.87 | -4.11 | -0.01 | 4.96 | 0.05 | -0.04 | -0.10 | -0.00 | 0.13 |
| gt | B | T6 | v3b | stock | top | 46 | -7.36 | -8.87 | -5.69 | 7.80 | 0.20 | -0.20 | -0.24 | -0.14 | 0.22 |
| gt | B | T6 | v3b | stock | side | 46 | -3.33 | -7.13 | -1.31 | 6.82 | 0.27 | -0.10 | -0.21 | -0.03 | 0.20 |
| gt | B | T6 | v3b | stock | bottom_vis | 46 | 0.69 | 0.00 | 3.17 | 3.28 | 0.09 | 0.01 | 0.00 | 0.12 | 0.10 |
| gt | B | T6 | v3b | stock | hidden | 46 | 0.71 | 0.48 | 1.72 | 1.43 | 0.14 | 0.03 | 0.01 | 0.04 | 0.04 |
| gt | B | T6 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T6 | v3b | stock | far | 46 | 4.23 | 2.29 | 7.20 | 4.23 | 0.09 | 0.15 | 0.04 | 0.24 | 0.15 |
| gt | B | T6 | v3b | stock | deep | 46 | -0.20 | -0.53 | -0.01 | 0.20 | 0.14 | -0.01 | -0.01 | -0.00 | 0.01 |
| gt | B | T6 | v3b | stock | shell | 46 | 10.76 | 8.29 | 17.92 | 10.76 | 0.02 | 0.34 | 0.29 | 0.40 | 0.34 |
| gt | B | T6 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | B | T6 | v3b | stock | hidden_model | 46 | -6.64 | -8.01 | -4.76 | 6.64 | 0.01 | -0.19 | -0.21 | -0.16 | 0.19 |
| gt | B | T6 | v3b | stock | residual | 46 | 0.01 | -0.06 | 0.10 | 0.20 | -0.00 | 0.00 | -0.00 | 0.00 | 0.00 |
| gt | B | T6 | v3b | stock | total | 46 | 5.03 | -5.85 | 11.93 | 15.29 | 1.00 | 0.13 | -0.25 | 0.37 | 0.38 |
| gt | NP | T0 | ip | stock | support | 46 | 0.00 | 0.00 | 0.11 | 0.08 | 0.07 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | ip | stock | top | 46 | -0.39 | -0.93 | 0.14 | 0.61 | -0.04 | -0.01 | -0.03 | 0.00 | 0.02 |
| gt | NP | T0 | ip | stock | side | 46 | -2.15 | -3.04 | -1.55 | 2.15 | -0.12 | -0.08 | -0.09 | -0.05 | 0.08 |
| gt | NP | T0 | ip | stock | bottom_vis | 46 | -0.01 | -0.04 | 0.00 | 0.05 | -0.03 | -0.00 | -0.00 | 0.00 | 0.00 |
| gt | NP | T0 | ip | stock | hidden | 46 | 12.34 | 8.39 | 16.74 | 12.34 | 0.74 | 0.38 | 0.24 | 0.45 | 0.38 |
| gt | NP | T0 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | ip | stock | far | 46 | 2.85 | 1.39 | 4.37 | 2.85 | 0.58 | 0.07 | 0.03 | 0.17 | 0.07 |
| gt | NP | T0 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.01 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | ip | stock | shell | 46 | 1.00 | 0.51 | 1.42 | 1.00 | 0.05 | 0.03 | 0.02 | 0.03 | 0.03 |
| gt | NP | T0 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | ip | stock | hidden_model | 46 | -5.63 | -6.59 | -4.18 | 5.63 | -0.23 | -0.15 | -0.17 | -0.14 | 0.15 |
| gt | NP | T0 | ip | stock | residual | 46 | 0.05 | -0.06 | 0.18 | 0.32 | -0.01 | 0.00 | -0.00 | 0.01 | 0.01 |
| gt | NP | T0 | ip | stock | total | 46 | 9.22 | 6.62 | 17.39 | 9.43 | 1.00 | 0.27 | 0.16 | 0.43 | 0.27 |
| gt | NP | T0 | v3b | stock | support | 46 | 0.00 | 0.00 | 0.11 | 0.08 | 0.07 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | v3b | stock | top | 46 | -0.39 | -0.93 | 0.14 | 0.61 | -0.04 | -0.01 | -0.03 | 0.00 | 0.02 |
| gt | NP | T0 | v3b | stock | side | 46 | -2.15 | -3.04 | -1.55 | 2.15 | -0.12 | -0.08 | -0.09 | -0.05 | 0.08 |
| gt | NP | T0 | v3b | stock | bottom_vis | 46 | -0.01 | -0.04 | 0.00 | 0.05 | -0.03 | -0.00 | -0.00 | 0.00 | 0.00 |
| gt | NP | T0 | v3b | stock | hidden | 46 | 12.34 | 8.39 | 16.74 | 12.34 | 0.74 | 0.38 | 0.24 | 0.45 | 0.38 |
| gt | NP | T0 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | v3b | stock | far | 46 | 2.85 | 1.39 | 4.37 | 2.85 | 0.58 | 0.07 | 0.03 | 0.17 | 0.07 |
| gt | NP | T0 | v3b | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.01 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | v3b | stock | shell | 46 | 1.00 | 0.51 | 1.42 | 1.00 | 0.05 | 0.03 | 0.02 | 0.03 | 0.03 |
| gt | NP | T0 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T0 | v3b | stock | hidden_model | 46 | -5.63 | -6.59 | -4.18 | 5.63 | -0.23 | -0.15 | -0.17 | -0.14 | 0.15 |
| gt | NP | T0 | v3b | stock | residual | 46 | 0.05 | -0.06 | 0.18 | 0.32 | -0.01 | 0.00 | -0.00 | 0.01 | 0.01 |
| gt | NP | T0 | v3b | stock | total | 46 | 9.22 | 6.62 | 17.39 | 9.43 | 1.00 | 0.27 | 0.16 | 0.43 | 0.27 |
| gt | NP | T2 | ip | stock | support | 46 | 0.00 | 0.00 | 0.12 | 0.08 | -0.10 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | ip | stock | top | 46 | -1.34 | -3.61 | -0.93 | 1.34 | 0.16 | -0.06 | -0.07 | -0.03 | 0.06 |
| gt | NP | T2 | ip | stock | side | 46 | -2.57 | -4.12 | -1.73 | 2.57 | 0.20 | -0.09 | -0.10 | -0.07 | 0.09 |
| gt | NP | T2 | ip | stock | bottom_vis | 46 | -0.09 | -0.30 | 0.01 | 0.36 | -0.00 | -0.00 | -0.01 | 0.00 | 0.01 |
| gt | NP | T2 | ip | stock | hidden | 46 | 3.18 | 2.12 | 6.72 | 3.18 | 0.10 | 0.08 | 0.06 | 0.11 | 0.08 |
| gt | NP | T2 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | ip | stock | far | 46 | 0.34 | 0.01 | 0.82 | 0.34 | 0.35 | 0.01 | 0.00 | 0.03 | 0.01 |
| gt | NP | T2 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | ip | stock | shell | 46 | -0.08 | -0.31 | 0.36 | 0.68 | -0.05 | -0.00 | -0.01 | 0.01 | 0.02 |
| gt | NP | T2 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | ip | stock | hidden_model | 46 | -5.48 | -6.41 | -4.10 | 5.48 | 0.28 | -0.15 | -0.16 | -0.13 | 0.15 |
| gt | NP | T2 | ip | stock | residual | 46 | 0.02 | -0.16 | 0.14 | 0.43 | 0.04 | 0.00 | -0.01 | 0.01 | 0.01 |
| gt | NP | T2 | ip | stock | total | 46 | -2.31 | -5.66 | 2.40 | 6.58 | 1.00 | -0.06 | -0.17 | 0.07 | 0.18 |
| gt | NP | T2 | v3b | stock | support | 46 | 0.00 | 0.00 | 0.12 | 0.08 | -0.10 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | v3b | stock | top | 46 | -1.34 | -3.61 | -0.93 | 1.34 | 0.16 | -0.06 | -0.07 | -0.03 | 0.06 |
| gt | NP | T2 | v3b | stock | side | 46 | -2.57 | -4.12 | -1.73 | 2.57 | 0.20 | -0.09 | -0.10 | -0.07 | 0.09 |
| gt | NP | T2 | v3b | stock | bottom_vis | 46 | -0.09 | -0.30 | 0.01 | 0.36 | -0.00 | -0.00 | -0.01 | 0.00 | 0.01 |
| gt | NP | T2 | v3b | stock | hidden | 46 | 3.18 | 2.12 | 6.72 | 3.18 | 0.10 | 0.08 | 0.06 | 0.11 | 0.08 |
| gt | NP | T2 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | v3b | stock | far | 46 | 0.34 | 0.01 | 0.82 | 0.34 | 0.35 | 0.01 | 0.00 | 0.03 | 0.01 |
| gt | NP | T2 | v3b | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | v3b | stock | shell | 46 | -0.08 | -0.31 | 0.36 | 0.68 | -0.05 | -0.00 | -0.01 | 0.01 | 0.02 |
| gt | NP | T2 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T2 | v3b | stock | hidden_model | 46 | -5.48 | -6.41 | -4.10 | 5.48 | 0.28 | -0.15 | -0.16 | -0.13 | 0.15 |
| gt | NP | T2 | v3b | stock | residual | 46 | 0.02 | -0.16 | 0.14 | 0.43 | 0.04 | 0.00 | -0.01 | 0.01 | 0.01 |
| gt | NP | T2 | v3b | stock | total | 46 | -2.31 | -5.66 | 2.40 | 6.58 | 1.00 | -0.06 | -0.17 | 0.07 | 0.18 |
| gt | NP | T6 | ip | stock | support | 46 | 0.00 | 0.00 | 0.13 | 0.09 | -0.14 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | ip | stock | top | 46 | -1.58 | -4.41 | -1.30 | 1.58 | 0.24 | -0.07 | -0.08 | -0.04 | 0.07 |
| gt | NP | T6 | ip | stock | side | 46 | -2.48 | -3.41 | -1.79 | 2.48 | 0.26 | -0.08 | -0.10 | -0.06 | 0.08 |
| gt | NP | T6 | ip | stock | bottom_vis | 46 | -0.38 | -0.69 | -0.10 | 0.67 | 0.04 | -0.01 | -0.02 | -0.00 | 0.02 |
| gt | NP | T6 | ip | stock | hidden | 46 | 2.80 | 1.83 | 6.10 | 2.80 | 0.03 | 0.06 | 0.05 | 0.11 | 0.06 |
| gt | NP | T6 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | ip | stock | far | 46 | 0.17 | 0.00 | 0.78 | 0.17 | 0.23 | 0.01 | 0.00 | 0.02 | 0.01 |
| gt | NP | T6 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.03 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | ip | stock | shell | 46 | 0.27 | 0.12 | 0.65 | 0.27 | -0.04 | 0.01 | 0.00 | 0.01 | 0.01 |
| gt | NP | T6 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | ip | stock | hidden_model | 46 | -5.48 | -6.27 | -4.11 | 5.48 | 0.35 | -0.15 | -0.16 | -0.14 | 0.15 |
| gt | NP | T6 | ip | stock | residual | 46 | 0.02 | -0.15 | 0.17 | 0.30 | 0.00 | 0.00 | -0.01 | 0.01 | 0.01 |
| gt | NP | T6 | ip | stock | total | 46 | -3.51 | -6.66 | 0.52 | 6.58 | 1.00 | -0.08 | -0.20 | 0.03 | 0.20 |
| gt | NP | T6 | v3b | stock | support | 46 | 0.00 | 0.00 | 0.13 | 0.09 | -0.14 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | v3b | stock | top | 46 | -1.58 | -4.41 | -1.30 | 1.58 | 0.24 | -0.07 | -0.08 | -0.04 | 0.07 |
| gt | NP | T6 | v3b | stock | side | 46 | -2.48 | -3.41 | -1.79 | 2.48 | 0.26 | -0.08 | -0.10 | -0.06 | 0.08 |
| gt | NP | T6 | v3b | stock | bottom_vis | 46 | -0.38 | -0.69 | -0.10 | 0.67 | 0.04 | -0.01 | -0.02 | -0.00 | 0.02 |
| gt | NP | T6 | v3b | stock | hidden | 46 | 2.80 | 1.83 | 6.10 | 2.80 | 0.03 | 0.06 | 0.05 | 0.11 | 0.06 |
| gt | NP | T6 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | v3b | stock | far | 46 | 0.17 | 0.00 | 0.78 | 0.17 | 0.23 | 0.01 | 0.00 | 0.02 | 0.01 |
| gt | NP | T6 | v3b | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.03 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | v3b | stock | shell | 46 | 0.27 | 0.12 | 0.65 | 0.27 | -0.04 | 0.01 | 0.00 | 0.01 | 0.01 |
| gt | NP | T6 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | NP | T6 | v3b | stock | hidden_model | 46 | -5.48 | -6.27 | -4.11 | 5.48 | 0.35 | -0.15 | -0.16 | -0.14 | 0.15 |
| gt | NP | T6 | v3b | stock | residual | 46 | 0.02 | -0.15 | 0.17 | 0.30 | 0.00 | 0.00 | -0.01 | 0.01 | 0.01 |
| gt | NP | T6 | v3b | stock | total | 46 | -3.51 | -6.66 | 0.52 | 6.58 | 1.00 | -0.08 | -0.20 | 0.03 | 0.20 |
| gt | P | T0 | ip | stock | support | 46 | 0.01 | 0.00 | 0.16 | 0.06 | 0.04 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | ip | stock | top | 46 | -2.29 | -3.92 | -1.55 | 2.59 | -0.04 | -0.08 | -0.10 | -0.04 | 0.09 |
| gt | P | T0 | ip | stock | side | 46 | -3.57 | -4.90 | -2.46 | 3.57 | -0.08 | -0.11 | -0.19 | -0.06 | 0.11 |
| gt | P | T0 | ip | stock | bottom_vis | 46 | 0.01 | -0.01 | 0.09 | 0.17 | -0.02 | 0.00 | -0.00 | 0.00 | 0.01 |
| gt | P | T0 | ip | stock | hidden | 46 | 13.33 | 9.89 | 18.51 | 13.33 | 0.68 | 0.42 | 0.32 | 0.52 | 0.42 |
| gt | P | T0 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | ip | stock | far | 46 | 4.87 | 2.97 | 8.29 | 4.87 | 0.54 | 0.19 | 0.07 | 0.32 | 0.19 |
| gt | P | T0 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | -0.01 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | ip | stock | shell | 46 | 2.37 | 1.78 | 4.05 | 2.37 | 0.12 | 0.08 | 0.07 | 0.10 | 0.08 |
| gt | P | T0 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | ip | stock | hidden_model | 46 | -6.19 | -7.89 | -4.55 | 6.19 | -0.22 | -0.17 | -0.18 | -0.16 | 0.17 |
| gt | P | T0 | ip | stock | residual | 46 | 0.01 | -0.13 | 0.18 | 0.22 | -0.01 | 0.00 | -0.00 | 0.00 | 0.01 |
| gt | P | T0 | ip | stock | total | 46 | 13.08 | 9.65 | 18.41 | 13.26 | 1.00 | 0.41 | 0.19 | 0.64 | 0.41 |
| gt | P | T0 | v3b | stock | support | 46 | 0.00 | -0.07 | 0.02 | 0.38 | 0.01 | 0.00 | -0.00 | 0.00 | 0.01 |
| gt | P | T0 | v3b | stock | top | 46 | -7.99 | -11.05 | -3.46 | 7.99 | 0.23 | -0.17 | -0.23 | -0.13 | 0.17 |
| gt | P | T0 | v3b | stock | side | 46 | -4.79 | -8.62 | -2.21 | 4.79 | 0.23 | -0.13 | -0.18 | -0.08 | 0.13 |
| gt | P | T0 | v3b | stock | bottom_vis | 46 | 0.07 | 0.00 | 0.16 | 0.29 | -0.01 | 0.00 | 0.00 | 0.01 | 0.01 |
| gt | P | T0 | v3b | stock | hidden | 46 | 10.78 | 9.40 | 14.63 | 10.78 | 0.23 | 0.37 | 0.25 | 0.45 | 0.37 |
| gt | P | T0 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | v3b | stock | far | 46 | 4.53 | 2.52 | 7.37 | 4.53 | 0.38 | 0.18 | 0.05 | 0.26 | 0.18 |
| gt | P | T0 | v3b | stock | deep | 46 | -0.10 | -0.42 | -0.01 | 0.10 | -0.01 | -0.00 | -0.01 | -0.00 | 0.00 |
| gt | P | T0 | v3b | stock | shell | 46 | 3.84 | 2.60 | 5.79 | 3.84 | -0.10 | 0.11 | 0.09 | 0.13 | 0.11 |
| gt | P | T0 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T0 | v3b | stock | hidden_model | 46 | -6.14 | -7.83 | -4.68 | 6.14 | 0.06 | -0.17 | -0.18 | -0.15 | 0.17 |
| gt | P | T0 | v3b | stock | residual | 46 | -0.02 | -0.18 | 0.10 | 0.27 | -0.03 | -0.00 | -0.00 | 0.00 | 0.01 |
| gt | P | T0 | v3b | stock | total | 46 | 5.80 | 2.53 | 9.26 | 8.65 | 1.00 | 0.17 | 0.06 | 0.26 | 0.26 |
| gt | P | T2 | ip | stock | support | 46 | 0.00 | 0.00 | 0.13 | 0.05 | -0.09 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | ip | stock | top | 46 | -5.68 | -8.70 | -5.06 | 5.68 | 0.13 | -0.18 | -0.25 | -0.14 | 0.18 |
| gt | P | T2 | ip | stock | side | 46 | -5.75 | -6.93 | -3.82 | 5.75 | 0.16 | -0.16 | -0.23 | -0.09 | 0.16 |
| gt | P | T2 | ip | stock | bottom_vis | 46 | 0.57 | 0.00 | 1.40 | 1.58 | 0.04 | 0.03 | 0.00 | 0.04 | 0.05 |
| gt | P | T2 | ip | stock | hidden | 46 | 5.86 | 3.39 | 10.79 | 5.86 | 0.35 | 0.12 | 0.10 | 0.21 | 0.12 |
| gt | P | T2 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | ip | stock | far | 46 | 1.85 | 0.81 | 4.23 | 1.85 | 0.42 | 0.06 | 0.02 | 0.10 | 0.06 |
| gt | P | T2 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | ip | stock | shell | 46 | 4.45 | 3.81 | 6.07 | 4.45 | 0.04 | 0.15 | 0.11 | 0.18 | 0.15 |
| gt | P | T2 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | ip | stock | hidden_model | 46 | -5.85 | -7.24 | -4.34 | 5.85 | -0.08 | -0.16 | -0.18 | -0.15 | 0.16 |
| gt | P | T2 | ip | stock | residual | 46 | -0.04 | -0.09 | 0.13 | 0.26 | 0.01 | -0.00 | -0.00 | 0.01 | 0.01 |
| gt | P | T2 | ip | stock | total | 46 | 2.89 | -2.42 | 6.76 | 8.88 | 1.00 | 0.07 | -0.05 | 0.15 | 0.24 |
| gt | P | T2 | v3b | stock | support | 46 | 0.00 | -0.02 | 0.04 | 0.48 | -0.00 | 0.00 | -0.00 | 0.00 | 0.01 |
| gt | P | T2 | v3b | stock | top | 46 | -11.21 | -15.77 | -7.23 | 11.21 | 0.39 | -0.29 | -0.33 | -0.26 | 0.29 |
| gt | P | T2 | v3b | stock | side | 46 | -7.57 | -13.04 | -4.50 | 7.57 | 0.45 | -0.24 | -0.28 | -0.15 | 0.24 |
| gt | P | T2 | v3b | stock | bottom_vis | 46 | 1.54 | 0.03 | 3.09 | 3.38 | 0.05 | 0.06 | 0.00 | 0.11 | 0.11 |
| gt | P | T2 | v3b | stock | hidden | 46 | 2.19 | 1.29 | 5.83 | 4.36 | 0.06 | 0.10 | 0.03 | 0.18 | 0.11 |
| gt | P | T2 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | v3b | stock | far | 46 | 2.55 | 1.16 | 4.15 | 2.55 | -0.00 | 0.09 | 0.03 | 0.16 | 0.09 |
| gt | P | T2 | v3b | stock | deep | 46 | -0.46 | -2.09 | -0.16 | 0.46 | 0.09 | -0.01 | -0.06 | -0.00 | 0.01 |
| gt | P | T2 | v3b | stock | shell | 46 | 7.66 | 6.06 | 9.85 | 7.66 | -0.21 | 0.20 | 0.16 | 0.23 | 0.20 |
| gt | P | T2 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T2 | v3b | stock | hidden_model | 46 | -6.09 | -7.48 | -4.44 | 6.09 | 0.14 | -0.16 | -0.18 | -0.14 | 0.16 |
| gt | P | T2 | v3b | stock | residual | 46 | -0.05 | -0.47 | 0.08 | 0.42 | 0.03 | -0.00 | -0.01 | 0.00 | 0.01 |
| gt | P | T2 | v3b | stock | total | 46 | -4.38 | -13.38 | -2.28 | 10.71 | 1.00 | -0.15 | -0.30 | -0.09 | 0.30 |
| gt | P | T6 | ip | stock | support | 46 | 0.00 | 0.00 | 0.07 | 0.04 | -0.09 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | ip | stock | top | 46 | -6.88 | -9.86 | -5.45 | 6.88 | 0.38 | -0.20 | -0.25 | -0.17 | 0.20 |
| gt | P | T6 | ip | stock | side | 46 | -5.58 | -6.89 | -4.38 | 5.58 | 0.36 | -0.17 | -0.24 | -0.10 | 0.17 |
| gt | P | T6 | ip | stock | bottom_vis | 46 | 0.48 | -0.19 | 0.92 | 1.78 | 0.06 | 0.01 | -0.01 | 0.05 | 0.06 |
| gt | P | T6 | ip | stock | hidden | 46 | 6.01 | 3.07 | 8.47 | 6.01 | 0.05 | 0.11 | 0.08 | 0.17 | 0.11 |
| gt | P | T6 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | ip | stock | far | 46 | 1.08 | 0.54 | 2.56 | 1.08 | 0.19 | 0.04 | 0.02 | 0.07 | 0.04 |
| gt | P | T6 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.03 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | ip | stock | shell | 46 | 4.47 | 3.24 | 5.90 | 4.47 | -0.13 | 0.13 | 0.12 | 0.13 | 0.13 |
| gt | P | T6 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | ip | stock | hidden_model | 46 | -5.68 | -6.97 | -4.19 | 5.68 | 0.15 | -0.15 | -0.16 | -0.14 | 0.15 |
| gt | P | T6 | ip | stock | residual | 46 | -0.07 | -0.11 | 0.02 | 0.21 | 0.01 | -0.00 | -0.01 | 0.00 | 0.01 |
| gt | P | T6 | ip | stock | total | 46 | -1.71 | -6.72 | 5.20 | 8.46 | 1.00 | -0.07 | -0.22 | 0.13 | 0.27 |
| gt | P | T6 | v3b | stock | support | 46 | 0.00 | -0.40 | 0.02 | 0.67 | 0.05 | 0.00 | -0.01 | 0.00 | 0.02 |
| gt | P | T6 | v3b | stock | top | 46 | -13.97 | -17.39 | -10.93 | 13.97 | 0.45 | -0.34 | -0.38 | -0.31 | 0.34 |
| gt | P | T6 | v3b | stock | side | 46 | -10.70 | -14.87 | -5.43 | 10.70 | 0.46 | -0.26 | -0.35 | -0.19 | 0.26 |
| gt | P | T6 | v3b | stock | bottom_vis | 46 | 1.24 | 0.13 | 2.52 | 3.40 | 0.07 | 0.04 | 0.00 | 0.10 | 0.10 |
| gt | P | T6 | v3b | stock | hidden | 46 | 2.38 | 0.99 | 4.80 | 3.18 | 0.00 | 0.08 | 0.03 | 0.14 | 0.09 |
| gt | P | T6 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | v3b | stock | far | 46 | 1.68 | 0.58 | 2.93 | 1.68 | -0.08 | 0.05 | 0.03 | 0.10 | 0.05 |
| gt | P | T6 | v3b | stock | deep | 46 | -0.88 | -2.60 | -0.16 | 0.88 | 0.08 | -0.02 | -0.06 | -0.00 | 0.02 |
| gt | P | T6 | v3b | stock | shell | 46 | 6.41 | 5.12 | 7.39 | 6.41 | -0.20 | 0.17 | 0.14 | 0.20 | 0.17 |
| gt | P | T6 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| gt | P | T6 | v3b | stock | hidden_model | 46 | -5.73 | -6.54 | -4.05 | 5.73 | 0.16 | -0.16 | -0.18 | -0.13 | 0.16 |
| gt | P | T6 | v3b | stock | residual | 46 | 0.06 | -0.07 | 0.25 | 0.34 | -0.01 | 0.00 | -0.00 | 0.01 | 0.01 |
| gt | P | T6 | v3b | stock | total | 46 | -13.47 | -22.99 | -6.21 | 14.87 | 1.00 | -0.36 | -0.45 | -0.25 | 0.39 |
| sam | B | T0 | ip | stock | support | 46 | 0.00 | -0.07 | 0.13 | 0.56 | -0.00 | 0.00 | -0.00 | 0.00 | 0.01 |
| sam | B | T0 | ip | stock | top | 46 | -1.73 | -2.66 | 0.07 | 2.84 | 0.10 | -0.04 | -0.11 | 0.00 | 0.10 |
| sam | B | T0 | ip | stock | side | 46 | -3.75 | -4.73 | -2.40 | 4.54 | 0.05 | -0.13 | -0.18 | -0.06 | 0.15 |
| sam | B | T0 | ip | stock | bottom_vis | 46 | 0.09 | 0.00 | 0.28 | 0.29 | 0.00 | 0.00 | 0.00 | 0.01 | 0.01 |
| sam | B | T0 | ip | stock | hidden | 46 | 10.22 | 7.50 | 15.05 | 10.75 | 0.45 | 0.37 | 0.17 | 0.51 | 0.38 |
| sam | B | T0 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T0 | ip | stock | far | 46 | 4.07 | 2.56 | 8.12 | 4.07 | 0.39 | 0.20 | 0.08 | 0.32 | 0.20 |
| sam | B | T0 | ip | stock | deep | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.07 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T0 | ip | stock | shell | 46 | 2.63 | 1.76 | 4.07 | 2.63 | 0.06 | 0.09 | 0.08 | 0.11 | 0.09 |
| sam | B | T0 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T0 | ip | stock | hidden_model | 46 | -6.15 | -7.59 | -4.39 | 6.15 | -0.12 | -0.17 | -0.18 | -0.15 | 0.17 |
| sam | B | T0 | ip | stock | residual | 46 | 0.00 | -0.13 | 0.08 | 0.20 | 0.00 | 0.00 | -0.00 | 0.00 | 0.01 |
| sam | B | T0 | ip | stock | total | 46 | 13.64 | 10.03 | 20.25 | 18.62 | 1.00 | 0.41 | 0.25 | 0.64 | 0.50 |
| sam | B | T0 | v3b | stock | support | 46 | -0.02 | -0.20 | 0.15 | 1.46 | 0.01 | -0.00 | -0.01 | 0.01 | 0.05 |
| sam | B | T0 | v3b | stock | top | 46 | -5.79 | -9.29 | -3.22 | 5.84 | 0.15 | -0.17 | -0.20 | -0.08 | 0.17 |
| sam | B | T0 | v3b | stock | side | 46 | -2.70 | -5.09 | -1.49 | 3.17 | 0.17 | -0.08 | -0.11 | -0.02 | 0.11 |
| sam | B | T0 | v3b | stock | bottom_vis | 46 | 0.14 | 0.02 | 0.35 | 0.52 | 0.01 | 0.01 | 0.00 | 0.01 | 0.01 |
| sam | B | T0 | v3b | stock | hidden | 46 | 9.69 | 8.19 | 12.57 | 9.92 | 0.30 | 0.37 | 0.15 | 0.49 | 0.39 |
| sam | B | T0 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T0 | v3b | stock | far | 46 | 6.14 | 3.56 | 9.08 | 6.14 | 0.35 | 0.23 | 0.07 | 0.33 | 0.23 |
| sam | B | T0 | v3b | stock | deep | 46 | -0.06 | -0.35 | -0.01 | 0.06 | 0.05 | -0.00 | -0.01 | -0.00 | 0.00 |
| sam | B | T0 | v3b | stock | shell | 46 | 3.61 | 2.58 | 5.28 | 3.61 | -0.02 | 0.11 | 0.09 | 0.14 | 0.11 |
| sam | B | T0 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T0 | v3b | stock | hidden_model | 46 | -6.32 | -7.99 | -4.62 | 6.32 | -0.02 | -0.18 | -0.19 | -0.16 | 0.18 |
| sam | B | T0 | v3b | stock | residual | 46 | -0.03 | -0.11 | 0.03 | 0.16 | 0.00 | -0.00 | -0.00 | 0.00 | 0.00 |
| sam | B | T0 | v3b | stock | total | 46 | 10.52 | 7.17 | 16.87 | 15.36 | 1.00 | 0.35 | 0.17 | 0.47 | 0.43 |
| sam | B | T2 | ip | stock | support | 46 | -0.00 | -0.16 | 0.06 | 0.56 | -0.03 | -0.00 | -0.01 | 0.00 | 0.02 |
| sam | B | T2 | ip | stock | top | 46 | -3.37 | -4.68 | -0.62 | 3.81 | 0.23 | -0.10 | -0.22 | -0.02 | 0.13 |
| sam | B | T2 | ip | stock | side | 46 | -4.73 | -6.88 | -2.63 | 5.57 | 0.28 | -0.15 | -0.26 | -0.07 | 0.18 |
| sam | B | T2 | ip | stock | bottom_vis | 46 | 0.39 | -0.27 | 0.90 | 2.34 | 0.09 | 0.01 | -0.01 | 0.03 | 0.05 |
| sam | B | T2 | ip | stock | hidden | 46 | 2.37 | 1.47 | 6.77 | 3.20 | 0.20 | 0.08 | 0.03 | 0.12 | 0.09 |
| sam | B | T2 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T2 | ip | stock | far | 46 | 1.67 | 0.69 | 3.82 | 1.67 | 0.10 | 0.05 | 0.02 | 0.10 | 0.05 |
| sam | B | T2 | ip | stock | deep | 46 | 0.00 | -0.02 | 0.00 | 0.00 | 0.14 | 0.00 | -0.00 | 0.00 | 0.00 |
| sam | B | T2 | ip | stock | shell | 46 | 4.63 | 3.26 | 8.02 | 4.63 | -0.02 | 0.15 | 0.12 | 0.20 | 0.15 |
| sam | B | T2 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T2 | ip | stock | hidden_model | 46 | -5.86 | -7.59 | -3.71 | 5.86 | 0.01 | -0.16 | -0.17 | -0.15 | 0.16 |
| sam | B | T2 | ip | stock | residual | 46 | -0.02 | -0.09 | 0.02 | 0.17 | 0.01 | -0.00 | -0.00 | 0.00 | 0.00 |
| sam | B | T2 | ip | stock | total | 46 | 4.19 | -6.61 | 9.18 | 13.59 | 1.00 | 0.09 | -0.26 | 0.30 | 0.37 |
| sam | B | T2 | v3b | stock | support | 46 | -0.35 | -2.18 | -0.03 | 2.26 | 0.03 | -0.01 | -0.06 | -0.00 | 0.07 |
| sam | B | T2 | v3b | stock | top | 46 | -9.09 | -13.62 | -6.48 | 9.09 | 0.29 | -0.26 | -0.32 | -0.23 | 0.26 |
| sam | B | T2 | v3b | stock | side | 46 | -5.45 | -12.04 | -2.79 | 5.60 | 0.31 | -0.16 | -0.30 | -0.09 | 0.16 |
| sam | B | T2 | v3b | stock | bottom_vis | 46 | 0.84 | -0.54 | 2.62 | 3.50 | 0.05 | 0.02 | -0.01 | 0.09 | 0.10 |
| sam | B | T2 | v3b | stock | hidden | 46 | 0.65 | -0.28 | 2.05 | 2.17 | 0.10 | 0.02 | -0.01 | 0.08 | 0.07 |
| sam | B | T2 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T2 | v3b | stock | far | 46 | 2.25 | 1.17 | 3.67 | 2.25 | 0.05 | 0.06 | 0.03 | 0.18 | 0.06 |
| sam | B | T2 | v3b | stock | deep | 46 | -0.35 | -4.32 | -0.12 | 0.35 | 0.20 | -0.01 | -0.09 | -0.00 | 0.01 |
| sam | B | T2 | v3b | stock | shell | 46 | 8.66 | 7.42 | 14.47 | 8.66 | -0.13 | 0.24 | 0.18 | 0.26 | 0.24 |
| sam | B | T2 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T2 | v3b | stock | hidden_model | 46 | -6.51 | -7.83 | -4.47 | 6.51 | 0.09 | -0.17 | -0.19 | -0.14 | 0.17 |
| sam | B | T2 | v3b | stock | residual | 46 | -0.01 | -0.11 | 0.10 | 0.13 | 0.01 | -0.00 | -0.00 | 0.00 | 0.01 |
| sam | B | T2 | v3b | stock | total | 46 | -2.90 | -24.58 | 4.82 | 14.96 | 1.00 | -0.11 | -0.49 | 0.18 | 0.46 |
| sam | B | T6 | ip | stock | support | 46 | -0.04 | -0.87 | 0.00 | 1.63 | 0.02 | -0.00 | -0.02 | 0.00 | 0.04 |
| sam | B | T6 | ip | stock | top | 46 | -5.11 | -6.24 | -2.99 | 5.74 | 0.17 | -0.15 | -0.26 | -0.10 | 0.20 |
| sam | B | T6 | ip | stock | side | 46 | -5.00 | -6.50 | -2.53 | 6.16 | 0.23 | -0.12 | -0.23 | -0.09 | 0.19 |
| sam | B | T6 | ip | stock | bottom_vis | 46 | 0.11 | -1.17 | 0.56 | 2.19 | 0.08 | 0.00 | -0.02 | 0.03 | 0.06 |
| sam | B | T6 | ip | stock | hidden | 46 | 1.35 | 0.66 | 2.37 | 2.42 | 0.11 | 0.04 | 0.02 | 0.06 | 0.06 |
| sam | B | T6 | ip | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T6 | ip | stock | far | 46 | 2.41 | 1.22 | 4.11 | 2.41 | 0.08 | 0.08 | 0.03 | 0.13 | 0.08 |
| sam | B | T6 | ip | stock | deep | 46 | -0.01 | -0.37 | 0.00 | 0.01 | 0.29 | -0.00 | -0.01 | 0.00 | 0.00 |
| sam | B | T6 | ip | stock | shell | 46 | 5.83 | 3.99 | 7.85 | 5.83 | 0.01 | 0.18 | 0.15 | 0.21 | 0.18 |
| sam | B | T6 | ip | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T6 | ip | stock | hidden_model | 46 | -5.59 | -7.38 | -3.73 | 5.59 | 0.01 | -0.16 | -0.18 | -0.14 | 0.16 |
| sam | B | T6 | ip | stock | residual | 46 | -0.01 | -0.07 | 0.08 | 0.15 | -0.00 | -0.00 | -0.00 | 0.00 | 0.00 |
| sam | B | T6 | ip | stock | total | 46 | -1.73 | -9.38 | 9.32 | 13.12 | 1.00 | -0.06 | -0.19 | 0.20 | 0.36 |
| sam | B | T6 | v3b | stock | support | 46 | -1.97 | -6.15 | -0.84 | 5.46 | 0.09 | -0.06 | -0.18 | -0.01 | 0.17 |
| sam | B | T6 | v3b | stock | top | 46 | -5.56 | -12.87 | -3.92 | 6.59 | 0.23 | -0.20 | -0.27 | -0.10 | 0.22 |
| sam | B | T6 | v3b | stock | side | 46 | -3.99 | -10.51 | -1.08 | 10.35 | 0.25 | -0.11 | -0.26 | -0.04 | 0.24 |
| sam | B | T6 | v3b | stock | bottom_vis | 46 | 0.22 | -1.37 | 1.38 | 3.08 | 0.08 | 0.01 | -0.03 | 0.06 | 0.07 |
| sam | B | T6 | v3b | stock | hidden | 46 | 0.49 | -0.02 | 1.13 | 1.32 | 0.10 | 0.02 | -0.00 | 0.03 | 0.03 |
| sam | B | T6 | v3b | stock | neighbour | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T6 | v3b | stock | far | 46 | 3.68 | 0.95 | 5.34 | 3.68 | 0.01 | 0.09 | 0.03 | 0.20 | 0.09 |
| sam | B | T6 | v3b | stock | deep | 46 | -0.20 | -3.25 | -0.01 | 0.20 | 0.20 | -0.00 | -0.07 | -0.00 | 0.00 |
| sam | B | T6 | v3b | stock | shell | 46 | 10.51 | 8.20 | 12.66 | 10.51 | 0.02 | 0.30 | 0.23 | 0.44 | 0.30 |
| sam | B | T6 | v3b | stock | mesh_closing | 46 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sam | B | T6 | v3b | stock | hidden_model | 46 | -6.46 | -8.58 | -4.04 | 6.46 | 0.02 | -0.18 | -0.21 | -0.16 | 0.18 |
| sam | B | T6 | v3b | stock | residual | 46 | 0.06 | -0.04 | 0.14 | 0.17 | -0.00 | 0.00 | -0.00 | 0.00 | 0.00 |
| sam | B | T6 | v3b | stock | total | 46 | -3.24 | -23.72 | 8.42 | 22.16 | 1.00 | -0.06 | -0.45 | 0.14 | 0.54 |
