# VolE v2 on Foodkit (sequential matching, ~250 frames, masked undistortion, scale fitted to locations.txt)

all items with a mesh: N=20: MAPE 900.9 % [12.8, 2670.9], median APE 14.5 [9.2, 22.7], median signed error +12.2 [+2.6, +18.8] %
without the 5 implausible-density items: N=15: MAPE 1195.5 % [12.2, 3554.2], median APE 14.6 [6.6, 29.2], median signed error +14.6 [+3.1, +29.2] %
items where the largest SfM model holds >= 80 % of the frames: N=7: MAPE 2542.5 % [13.5, 7592.1], median APE 19.1 [10.9, 30.6], median signed error +19.1 [+10.9, +30.6] %; without implausible: N=7: MAPE 2542.5 % [13.5, 7592.1], median APE 19.1 [10.9, 30.6], median signed error +19.1 [+10.9, +30.6] %
paper (Table 4, 21 items): MAPE 1.22 %

| scene | GT mL | ours mL | err % | paper err % | registered / frames used | models | scale (SfM->loc) | unit | centre rms (loc units) | closed | s total |
|---|---|---|---|---|---|---|---|---|---|---|---|
| apple | 175 | 173.3 | -1.0 | 0.96 | 98 / 201 | 3 | 6.488 | cm | 0.09 | True | 101 |
| orange | 200 | 171.9 | -14.0 | 1.35 | 64 / 201 | 4 | 9.938 | cm | 0.376 | True | 95 |
| aguacate * | 85 | 46.2 | -45.7 | 2.23 | 69 / 216 | 3 | 13.35 | cm | 0.0898 | True | 88 |
| lemon * | 135 | 111.3 | -17.6 | 1.76 | 68 / 222 | 2 | 10.62 | cm | 0.271 | True | 73 |
| donut | 245 | 261.1 | +6.6 | 1.13 | 173 / 195 | 2 | 6.693 | cm | 0.0246 | True | 1670 |
| durum | 200 | 228.9 | +14.4 | 0.40 | 196 / 202 | 2 | 7.545 | cm | 0.608 | True | 625 |
| pear * | 170 | 182.8 | +7.5 | 1.10 | 71 / 213 | 2 | 9.51 | cm | 0.068 | True | 197 |
| chocolate_cake | 195 | 34683.7 | +17686.5 | 0.38 | 173 / 196 | 2 | 7.086 | cm | 0.15 | True | 380 |
| chocolate_croissant | 275 | 355.2 | +29.2 | 0.95 | 196 / 225 | 3 | 11.52 | cm | 0.15 | True | 108 |
| samosa | 145 | 183.2 | +26.3 | 1.53 | 92 / 212 | 2 | 11.99 | cm | 0.271 | True | 81 |
| apple_pie | 135 | 211.4 | +56.6 | 0.51 | 99 / 241 | 4 | 9.134 | cm | 0.131 | True | 38 |
| chocolate_bomb | 200 | 221.8 | +10.9 | 2.08 | 186 / 223 | 2 | 11.59 | cm | 0.344 | True | 618 |
| empanadilla | 95 | nan | +nan | 0.89 | None / None | None | nan | None | nan | None | 485 RuntimeError('rc=1: apptainer exec --bin |
| falafel * | 48 | 54.5 | +13.6 | 3.96 | 49 / 233 | 3 | 8.624 | cm | 0.0779 | True | 23 |
| french_bread | 163 | 193.2 | +18.5 | 0.78 | 163 / 228 | 2 | 11.43 | cm | 0.0534 | True | 71 |
| paxoco_mini | 150 | 178.7 | +19.1 | 1.40 | 215 / 228 | 2 | 10.79 | cm | 0.132 | True | 65 |
| napolitanas | 233 | 304.4 | +30.6 | 0.41 | 193 / 215 | 3 | 11.24 | cm | 0.12 | True | 68 |
| capsicum | 320 | 317.7 | -0.7 | 0.76 | 114 / 221 | 3 | 11.38 | cm | 0.165 | True | 40 |
| mini_chocolate_panettone | 293 | 335.7 | +14.6 | 0.75 | 188 / 242 | 2 | 10.16 | cm | 0.691 | True | 797 |
| banana * | 150 | 153.2 | +2.1 | 2.02 | 58 / 232 | 3 | 9.356 | cm | 0.234 | True | 96 |
| yellow_cane | 350 | 360.8 | +3.1 | 0.30 | 125 / 239 | 2 | 7.763 | cm | 0.166 | True | 107 |

(* = implausible measured density)
