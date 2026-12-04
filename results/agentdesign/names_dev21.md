# Naming ceilings on the 21 development plate scenes (66 items)

## Recall of the true name in the SigLIP 2 So400m shortlist, GT instances, exact / price-equivalent, %, 66 plate items

n1, n3, n5 = views pooled per instance (n5 is the frozen A5 shortlist, V1 vocabulary of 2404 names); c4 = the naming study's four crops.

| pooling | @1 | @5 | @10 | @30 |
|---|---|---|---|---|
| n1 | 33.3 / 48.5 | 74.2 / 81.8 | 81.8 / 83.3 | 87.9 / 90.9 |
| n3 | 33.3 / 50.0 | 77.3 / 83.3 | 84.8 / 86.4 | 89.4 / 92.4 |
| n5 | 34.8 / 51.5 | 77.3 / 80.3 | 86.4 / 87.9 | 90.9 / 93.9 |
| c4 | 33.3 / 51.5 | 71.2 / 80.3 | 87.9 / 90.9 | 95.5 / 97.0 |

## Plate kcal ceilings from naming (per-plate APE median % [CI]; N = 21 plates)

| state | per-plate kcal APE | signed | mean APE |
|---|---|---|---|
| FROZEN1 as built (MiniCPM-V chooser over the top-10) | 21.8 [5.7, 31.5] | -2.9 [-21.8, 1.5] | 20.2 |
| perfect chooser, true name EXACT on the pooled top-10 (items without it keep FROZEN1's name) | 13.6 [5.2, 30.1] | -0.7 [-8.0, 5.2] | 17.3 |
| oracle names and counts (ORN_T2) | 9.4 [5.7, 16.7] | 0.3 [-8.0, 5.7] | 13.4 |

## One or two user questions per plate (the user states the true name of the asked item)

| questions per plate | which item is asked | per-plate kcal APE median % [CI] | mean APE % |
|---|---|---|---|
| 0 | none | 21.8 [5.7, 31.5] | 20.2 |
| 1 | oracle | 10.0 [5.7, 21.8] | 13.8 |
| 1 | largest_pred_kcal | 23.3 [10.0, 29.3] | 20.5 |
| 1 | smallest_margin | 21.9 [8.0, 29.3] | 20.2 |
| 1 | lowest_chosen_rank | 21.9 [12.0, 25.2] | 19.6 |
| 1 | largest_expected_loss | 23.3 [8.0, 30.5] | 21.4 |
| 1 | random | 21.8 [8.0, 30.2] | 19.4 |
| 2 | oracle | 9.4 [5.2, 16.7] | 12.6 |
| 2 | largest_pred_kcal | 21.9 [8.0, 25.2] | 18.9 |
| 2 | smallest_margin | 16.7 [8.0, 23.3] | 17.6 |
| 2 | lowest_chosen_rank | 11.7 [5.7, 21.9] | 14.4 |
| 2 | largest_expected_loss | 13.6 [7.0, 22.1] | 15.4 |
| 2 | random | 17.5 [13.6, 23.6] | 17.7 |

## Do cheap signals flag the wrong names of FROZEN1? (66 items)

| signal | AUROC for the price-wrong names (19 of 66) |
|---|---|
| small SigLIP 2 top-1 minus top-2 margin | 0.70 |
| chosen name sits low in the shortlist | 0.75 |
| chooser overrode the retrieval top-1 | 0.60 |
| expected absolute kcal loss under the shortlist distribution | 0.64 |

(docs/NAME_3D.md D4: the calibrated Bayes view-fusion confidence, DEV-40 incl. bowls, 122 items: AUROC 0.90; precision 80 % / recall 45 % when flagging the 20 % least confident.)

## Expected-value pricing over the shortlist distribution instead of one name (21 plates)

| pricing | per-plate kcal APE median % [CI] | signed median % [CI] | mean APE % |
|---|---|---|---|
| FROZEN1 chosen name (MiniCPM-V over the top-10) | 21.8 [5.7, 31.5] | -2.9 [-21.8, 1.5] | 20.2 |
| SigLIP 2 top-1 name priced alone | 19.3 [6.6, 38.5] | -4.8 [-13.1, 5.7] | 27.6 |
| expected kcal over the raw top-5 distribution (softmax, tau 0.01) | 30.0 [14.0, 39.0] | -1.2 [-21.0, 26.2] | 27.9 |
| anchored: chosen name keeps q = 0.5, rest over the other top-5 | 31.0 [12.0, 38.8] | -3.3 [-17.7, 17.2] | 27.9 |
| anchored: chosen name keeps q = 0.71, rest over the other top-5 | 22.5 [12.4, 35.8] | -2.6 [-16.3, 13.8] | 23.7 |
| anchored: chosen name keeps q = 0.85, rest over the other top-5 | 15.4 [7.4, 31.9] | -0.6 [-15.4, 9.2] | 20.8 |

Paired difference in per-plate APE medians against FROZEN1's chosen name: SigLIP 2 top-1 name priced alone: -2.5 [-16.2, 22.0]; raw expected value: 8.2 [-3.1, 26.2]; anchored 0.5: 9.2 [-5.8, 24.7]; anchored 0.71: 0.7 [-6.8, 14.5]; anchored 0.85: -6.4 [-8.5, 5.4].
No variant is better than the chosen name with a CI excluding 0, and the unanchored ones are worse: a raw retrieval score is not a calibrated name distribution (SigLIP 2 top-1 is exact for 35 % of these items). docs/NAME_3D.md D4 G3 (calibrated Bayes posterior, DEV-40 incl. bowls, SAM instances): per-scan 25.1 -> 17.8 with the top-5 expected kcal, paired -7.3 [-16.8, +3.4].

