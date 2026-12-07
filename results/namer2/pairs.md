# NAMER2: paid against open arms (descriptive; not part of the selection)

Made by `pipeline/eval/namer2_score.py pairs` from the stored per-plate FIT values of tables.json; B = 10000, seed 20261205, the shared draws of the scorer (differences are paired, plates resampled together). Paid minus open per-plate calorie APE (percentage points; negative = the paid arm has the lower error), medians over the plates both arms cover.

Best open-only arm by pooled median: N1; best paid arm: N2 (medians on their own plates: N1 19.05, N2 21.26, N3 22.66, N4 26.14, N5 25.15, X1 25.13, X2 35.66).

| paid | open | plates | V: paid median, open median, diff [interval] (n) | D: paid median, open median, diff [interval] (n) | S-FIT: paid median, open median, diff [interval] (n) | pooled: paid median, open median, diff [interval] (n) |
|---|---|---|---|---|---|---|
| N2 | N1 | 167 | 20.2, 17.6, +2.7 [-2.1, +7.4] (n 55) | 36.9, 27.6, +9.3 [-17.1, +25.8] (n 21) | 22.2, 19.0, +3.2 [-5.3, +10.1] (n 91) | 21.3, 19.1, +2.2 [-2.2, +5.8] (n 167) |
| N2 | X1 | 167 | 20.2, 19.7, +0.6 [-8.4, +4.7] (n 55) | 36.9, 30.7, +6.2 [-17.6, +17.5] (n 21) | 22.2, 25.1, -2.9 [-10.8, +4.2] (n 91) | 21.3, 25.1, -3.9 [-8.6, +2.0] (n 167) |
| N2 | N5 | 167 | 20.2, 27.5, -7.3 [-17.2, +0.4] (n 55) | 36.9, 23.3, +13.6 [-19.7, +25.2] (n 21) | 22.2, 25.1, -2.9 [-10.0, +5.4] (n 91) | 21.3, 25.1, -3.9 [-9.9, +0.4] (n 167) |
| N2 | X2 | 167 | 20.2, 43.3, -23.1 [-33.5, -10.2] (n 55) | 36.9, 26.5, +10.4 [-18.4, +23.9] (n 21) | 22.2, 33.7, -11.4 [-19.6, -3.8] (n 91) | 21.3, 35.7, -14.4 [-21.3, -8.7] (n 167) |
| N3 | N1 | 167 | 16.9, 17.6, -0.6 [-6.7, +8.5] (n 55) | 15.6, 27.6, -11.9 [-30.5, +0.7] (n 21) | 32.0, 19.0, +13.0 [+2.3, +17.1] (n 91) | 22.7, 19.1, +3.6 [-3.2, +10.9] (n 167) |
| N3 | X1 | 167 | 16.9, 19.7, -2.7 [-12.7, +4.0] (n 55) | 15.6, 30.7, -15.1 [-31.3, -4.2] (n 21) | 32.0, 25.1, +6.9 [-2.8, +12.0] (n 91) | 22.7, 25.1, -2.5 [-9.2, +6.2] (n 167) |
| N3 | N5 | 167 | 16.9, 27.5, -10.6 [-21.4, -0.4] (n 55) | 15.6, 23.3, -7.6 [-38.8, +2.9] (n 21) | 32.0, 25.1, +6.9 [-2.0, +13.5] (n 91) | 22.7, 25.1, -2.5 [-9.6, +4.8] (n 167) |
| N3 | X2 | 167 | 16.9, 43.3, -26.4 [-35.2, -12.5] (n 55) | 15.6, 26.5, -10.9 [-31.1, +2.0] (n 21) | 32.0, 33.7, -1.6 [-12.1, +2.7] (n 91) | 22.7, 35.7, -13.0 [-21.1, -4.6] (n 167) |
| N4 | N1 | 167 | 21.6, 17.6, +4.0 [-5.8, +15.3] (n 55) | 22.9, 27.6, -4.7 [-17.1, +16.2] (n 21) | 32.7, 19.0, +13.7 [+1.0, +19.8] (n 91) | 26.1, 19.1, +7.1 [+0.1, +14.5] (n 167) |
| N4 | X1 | 167 | 21.6, 19.7, +2.0 [-8.5, +11.5] (n 55) | 22.9, 30.7, -7.8 [-20.1, +11.4] (n 21) | 32.7, 25.1, +7.6 [-4.4, +15.0] (n 91) | 26.1, 25.1, +1.0 [-6.1, +10.3] (n 167) |
| N4 | N5 | 167 | 21.6, 27.5, -5.9 [-18.2, +3.8] (n 55) | 22.9, 23.3, -0.4 [-24.0, +14.0] (n 21) | 32.7, 25.1, +7.6 [-2.9, +15.6] (n 91) | 26.1, 25.1, +1.0 [-6.4, +8.5] (n 167) |
| N4 | X2 | 167 | 21.6, 43.3, -21.7 [-33.9, -8.5] (n 55) | 22.9, 26.5, -3.6 [-18.5, +15.6] (n 21) | 32.7, 33.7, -0.9 [-14.5, +6.3] (n 91) | 26.1, 35.7, -9.5 [-19.3, +0.2] (n 167) |

## Cost (from the arms' output files of the FIT sets)

| arm | instances in the arm's files | USD | USD per instance | USD per plate (paid arms: FIT instances only) | prompt tokens per instance | completion tokens per instance |
|---|---|---|---|---|---|---|
| N1 | 1781 | 0.0000 | 0.00000 | n/a | 4051 | 9 |
| N2 | 1142 | 2.2566 | 0.00198 | 0.00585 (386 FIT plates) | 1761 | 43 |
| N3 | 1142 | 2.5503 | 0.00223 | 0.00661 (386 FIT plates) | 1744 | 98 |
| N4 | 1142 | 4.8556 (with N3) | 0.00425 | 0.01258 (386 FIT plates) | 1779 | 48 |
| N5 | 1781 | 0.0000 | 0.00000 | n/a | 4059 | 9 |
| X1 | 1781 | 0.0000 | 0.00000 | n/a | 4113 | 9 |
| X2 | 1781 | 0.0000 | 0.00000 | n/a | 4054 | 31 |

Open arms cost no USD (Qwen3-VL-32B-FP8 on the cluster's GPU: see the job record in docs/NAMER2.md section 2) and their files hold the HOLD instances too (1781 instances in all); the paid arms are gpt-6.1-terra at the prices of docs/NAMER2.md 0.9 and were run on the FIT instances only (1142).
