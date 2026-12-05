# The calorie ladder and the tool ceilings redone on the 95 validation scenes

Track MAIN/agentdesign-val, 2026-12-04. **DEVELOPMENT data: nothing here is a test result** (VAL is not sealed; `results/confirm/` was not read). Saved rows only (`results/frozen/val/`), no model or cluster. Code `pipeline/tools/agentdesign_val.py` (`selftest` reproduces the table's per-plate numbers of all nine arms); tables `results/agentdesign/{ladder,names,density}_val95.*` and `compare_val95_dev21.*`. Plates; truth = MetaFood3D sheet, whose kcal per gram is the table's row (circular). 95 % scene-clustered bootstrap, B = 10 000, seed 0, as the design study. Per-plate kcal is on the 55 of 95 scenes with complete truth (226 items, the table's population); all 95 scenes give the same picture (FROZEN1 31.1 % [24.9, 37.0], true names 7.9 [6.3, 8.8]). "True names": each item re-priced under its true name on its own instance and volume by the shipped rules (equals the oracle arm ORN_T2 for 374 of 374 items; BASE's 8.9 agrees with the real oracle runs ORN_T0 8.7 and GTM_T0 9.8). Name right = price level.

**Conclusion.** (1) FROZEN1 is at 26.3 % [22.7, 32.4] per plate (signed -22.7 %), BASE at 53.0 % [44.0, 56.2] (-50.5 %); with true names 7.5 % [5.3, 9.0] and 8.9 % [5.7, 9.4]. Names stay the one large reachable part (-18.8 points [-26.0, -14.6]); after them volume and density weigh the same (7.5 and 7.6 %), kcal per gram little (1.3 %). (2) The under-estimate is one food: falafel is 49.3 % of the true kcal, 96 % of its items are misnamed, and it supplies -28.2 [-34.7, -21.1] of FROZEN1's pooled -22.1 [-30.2, -13.5] points; scenes without falafel are at 17.4 % [12.2, 27.1], signed -9.7 [-22.7, +5.4], and there true names no longer lower the median. (3) Two questions to the user reach a ceiling as large as perfect names (-20.4 [-27.8, -15.9] against -18.8), and the design study's triggers work as before for two questions (expected loss -15.4 [-24.0, -10.0], 81 % of the oracle's mean gain) and now for one; expected-value pricing over the shortlist, which lost on 21 plates, gains -11.8 [-18.0, -2.8]. (4) Against the 21 plates volume is no longer the largest remainder, bias is real, and the shortlist ceiling shrinks (section 3).

## 1. The ladder and the signed under-estimate

Table 1. Per-plate kcal APE median % [CI]; signed median %. 55 plates; right column: the 16 scenes without a falafel item.

| state | FROZEN1 | BASE | FROZEN1, no falafel |
|---|---|---|---|
| as built | 26.3 [22.7, 32.4]; -22.7 | 53.0 [44.0, 56.2]; -50.5 | 17.4 [12.2, 27.1]; -9.7 |
| + true names, counts, assignment | 7.5 [5.3, 9.0]; +1.2 | 8.9 [5.7, 9.4]; +4.4 | 17.4 [12.0, 22.3]; +0.8 |
| + true volume | 6.9 [3.5, 9.0]; -1.3 | 3.5 [1.8, 8.4]; -0.0 | 11.6 [8.4, 12.9]; -0.1 |
| + true density | 1.3 [0.7, 1.4]; -1.3 | 1.4 [1.1, 1.9]; -0.7 | 1.8 [0.7, 2.7]; -1.8 |
| all true but one error left: volume / density / kcal per gram | 7.5 / 7.6 / 1.3 | 8.9 / 3.6 / 1.4 | 8.6 / 11.0 / 1.8 |

Table 2. Pooled signed error of the 55 plates split exactly (log-mean Divisia), points of the true kcal [CI]. Price-wrong items: FROZEN1 126 of 226, BASE 152.

| part | FROZEN1 | BASE |
|---|---|---|
| wrong name: kcal per gram | -1.0 [-7.5, +5.8] | -47.3 [-58.7, -33.7] |
| wrong name: density | -18.6 [-21.9, -15.1] | -1.3 [-7.0, +4.3] |
| right name: kcal per gram / density | -0.7 / -2.1 | -0.7 / -0.6 |
| volume, wrong-name / right-name items | +0.5 / -0.3 | +2.6 / -1.0 |
| missed items (0 of 381) / predicted extras | 0 / 0.0 | 0 / +1.2 [+0.5, +2.0] |
| **total** (sum pred / sum true - 1) | **-22.1 [-30.2, -13.5]** | **-47.1 [-57.5, -35.2]** |
| falafel (49.3 % of the kcal) | -28.2 [-34.7, -21.1] | -40.1 [-49.2, -30.6] |
| crab cake / kiwi / tomato / bread | +2.2 / -1.1 / +2.7 / +2.3 | -10.0 / +0.7 / +3.1 / -2.0 |

* BASE's loss is the kcal per gram of misnamed items (falafel priced at 0.61 against 5.14 kcal/g; item mass is unbiased, -1.1 %). FROZEN1 prices falafel as fritter, meatball, cookie, raisin: the kcal-per-gram errors of its misnamed items are two-sided (falafel -31 %, crab cake +41 % of the family's kcal) and cancel, so the net bias is density. Volume adds nothing; no item is missed.
* One right factor alone does little (FROZEN1, from 26.3: volume only 27.8, density only 18.9, kcal per gram only 21.6). Assignment is 1 of 381 items wrong for FROZEN1 (BASE 22; fixing the assignment of BASE's own name set moves 53.0 to 52.9). One global factor gains -1.3 [-12.0, +10.6] points for FROZEN1 (bias 30 % of the mean square) and 16.3 [-1.0, +31.4] for BASE, leaving 36.7 %. Item mass (335 items, FROZEN1): 20.0 % [18.0, 22.4], with true names 13.9, with true volume too 10.6; misnamed items have density error 29.5 %, kcal per gram 56.5 % (right name: 9.7, 4.7).
* Falafel items removed from every plate: FROZEN1 23.6 [14.2, 32.6], signed +5.4 [-6.3, +17.1]; true names 13.0 [8.9, 16.3], then density is the largest remainder (11.3 against 6.1 for volume). At true names the table density leaves crab cake +35.1 %, falafel -5.7, kiwi -11.5, tomato -21.2, bread -11.4 (pooled, per family).

## 2. Ceilings (FROZEN1, 55 plates; oracle rows use the truth)

Table 3. Per-plate APE after (median) and the change against 26.3 (mean 30.4), points [CI]. Shortlist = the A5 SigLIP 2 top-10: true name in it for 52.8 % [48.2, 57.2] of items (exact; kiwi 100, tomato 62.5, falafel 52.6, crab cake 6.4, bread 0.0).

| tool | after | change in median | change in mean |
|---|---|---|---|
| perfect names (ORN_T2) | 7.5 | -18.8 [-26.0, -14.6] | -20.7 [-25.8, -15.6] |
| perfect chooser on the top-10 (exact) | 22.7 | -3.6 [-11.5, -0.0] | -6.2 [-10.4, -2.2] |
| 1 question, truth-chosen | 10.9 | -15.4 [-23.8, -11.4] | -18.1 [-22.1, -14.3] |
| 1 question, lowest chosen rank (random) | 14.6 (23.6) | -11.7 [-19.3, -5.5] (-2.7) | -12.4 [-17.9, -6.8] (-5.4) |
| 2 questions, truth-chosen | 5.9 | -20.4 [-27.8, -15.9] | -21.8 [-26.3, -17.3] |
| 2 questions, expected loss (random) | 10.9 (18.7) | -15.4 [-24.0, -10.0] (-7.6) | -17.6 [-22.7, -12.3] (-10.7) |
| expected value, raw top-5 softmax | 14.4 | -11.8 [-18.0, -2.8] | -10.2 [-15.4, -5.0] |
| scale per item / whole plate | 22.5 / 23.4 | -3.7 [-15.9, +1.2] / -2.9 [-10.0, +3.8] | -8.2 [-13.4, -2.8] / -5.0 [-9.2, -0.5] |

* All triggers of the design study, none added. One question: expected loss -5.7 [-15.6, +0.5], margin -2.9, largest kcal +1.7 (median change); two: lowest rank -14.4, margin -11.7, largest kcal -12.7. Paired mean APE minus random's: -7.0 [-10.6, -3.1] (lowest rank, one question), -6.9 [-9.4, -4.3] and -5.3 [-7.9, -2.5] (expected loss and lowest rank, two); margin and largest kcal do not beat random. AUROC for price-wrong names: margin 0.59, chosen rank 0.80, overrode top-1 0.72, expected loss 0.83. At true names: true density -1.3 [-3.6, +2.1], a perfect per-name row +0.4 [-1.7, +2.5], median over the sources +11.8 [+7.8, +15.6]; scale per item -6.2 [-8.0, -4.2], whole plate -2.8 [-5.7, -0.1].
* BASE has no shortlist or scores (its 8B namer returns a name set with votes), so triggers and expected value exist for FROZEN1 only; A5's scores below rank 10 and the chooser's probabilities are not saved. BASE: two truth-chosen questions -47.0 [-51.6, -37.3]; a perfect chooser over its name set 0.0 [-4.9, +4.6] (the set holds the true name for 8.4 % of falafel and 1.3 % of crab cake items, price level).

## 3. Against the 21 plates (`compare_val95_dev21.md`: every row)

| quantity | 21 plates | VAL (55) | |
|---|---|---|---|
| FROZEN1 per plate; signed | 21.8 [5.7, 31.5]; -2.9 | 26.3 [22.7, 32.4]; -22.7 | bias appears |
| true names: change in median / mean | -12.4 / -6.8 | -18.8 / -20.7 | holds, larger |
| left after true names: volume / density / kcal per gram | 9.4 / 3.3 / 2.9 (16 plates) | 7.5 / 7.6 / 1.3 | **changes** |
| bias share of mean square; one global factor | 6 %; 1.6 gained | 30 %; -1.3 [-12.0, +10.6] | bias real, factor useless |
| assignment errors; true name absent from names; wrong-name cost (median points) | 1 of 66; 26 of 27; +36.0 | 1 of 381; 269 of 270; +53.5 | holds |
| top-10 recall (exact); perfect chooser, change in median / mean | 86.4 %; -8.2 / -2.8 | 52.8 %; -3.6 / -6.2 | **changes** |
| 2 questions: truth-chosen; best rule (share of oracle's mean gain) | -12.4 / -7.6; -10.1 / -5.8 (76 %) | -20.4 / -21.8; -15.4 / -17.6 (81 %) | holds, larger |
| 1 question; AUROC of the chosen-rank trigger | no rule beats random; 0.75 | lowest rank beats random; 0.80 | **changes** |
| density rules; scale per item (mean points) | <= 3.6; -9.5 | -1.4 [-3.5, +0.5]; -8.3 | holds, smaller |
| expected value, raw top-5 against the chosen name | 30.0 against 21.8: worse | 14.4 against 26.3: -11.8 [-18.0, -2.8] | **reverses** |

## 4. Limits

Five families, none fresh: falafel (49 % of the kcal) and crab cake (named right by no arm; top-10 recall 6.4 %) make every per-plate number, so the naming ceiling measures how badly two foods are named; recall, trigger AUROC and expected-value gain are family mixtures (kiwi 100 %, crab cake 6 %), and five family clusters give no interval across foods: the set says little about choosing among many foods. The expected-value gain also reflects a chooser (MiniCPM-V) that adds nothing here (SigLIP top-1 alone: 21.3 against 26.3). Nothing was tuned (variants and triggers are the design study's), but VAL is development data. The sheet's kcal per gram is the table's row, so that error is near zero at right names by construction and a wrong row in both would not show (falafel's 5.14 kcal/g is the sheet's value). Simulated scans, one sensor, 16 scenes without falafel, wide intervals. Not computed: BASE's name set apart from its assignment (no oracle-name arm on its chain; true names by re-pricing), triggers and expected value for arms without a shortlist, kind and count-times-piece ceilings, cross-checks, look-closer, real scans, leave-one-family-out. The sealed test is the only test.
