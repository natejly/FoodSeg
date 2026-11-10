B non-bowl, same scans and VLM names before / after. 'food' = top item (largest envelope) is named food; match = synonym-aware matcher of mf3d_e2e_report; items = items per object (MF3D: 1 object per scan); kcal_predname = mass x leave-one-out category kcal/g of the predicted name.

| set / run | scans | failed | top = food | name match (syn) | items / object | items == 1 / >= 4 | mass APE med / mean | kcal_predname APE med / mean |
|---|---|---|---|---|---|---|---|---|
| all non-bowl (run subset): labels_v1 | 580 | 12 | 0.0% | 56.0% | 1.07 | 96% / 1% | 29.3 / 46.1 | 34.5 / 64.8 |
| all non-bowl (run subset): new_rule | 580 | 12 | 18.7% | 50.7% | 1.07 | 96% / 1% | 26.9 / 41.6 | 33.1 / 63.9 |
| all non-bowl (run subset): paired (568) change | | | | | | | median +0.0, >10 pts worse 27 / better 73 | median +0.0, worse 40 / better 69 |
| affected: labels_v1 | 191 | 0 | 0.0% | 41.9% | 1.20 | 88% / 2% | 37.3 / 53.7 | 45.2 / 73.3 |
| affected: new_rule | 191 | 0 | 55.5% | 30.4% | 1.21 | 88% / 2% | 32.4 / 46.7 | 41.5 / 75.2 |
| affected: paired (191) change | | | | | | | median +0.0, >10 pts worse 25 / better 47 | median +0.0, worse 30 / better 45 |
| control: labels_v1 | 60 | 0 | 0.0% | 56.7% | 1.00 | 100% / 0% | 21.8 / 31.6 | 27.5 / 54.0 |
| control: new_rule | 60 | 0 | 0.0% | 56.7% | 1.00 | 100% / 0% | 22.2 / 31.2 | 27.5 / 53.8 |
| control: paired (60) change | | | | | | | median +0.0, >10 pts worse 1 / better 1 | median +0.0, worse 1 / better 1 |
| all orbit: labels_v1 | 290 | 4 | 0.0% | 62.9% | 1.06 | 97% / 1% | 29.6 / 46.0 | 32.6 / 61.9 |
| all orbit: new_rule | 290 | 4 | 10.5% | 58.7% | 1.07 | 97% / 1% | 26.6 / 41.7 | 33.6 / 63.5 |
| all orbit: paired (286) change | | | | | | | median +0.0, >10 pts worse 6 / better 32 | median +0.0, worse 15 / better 28 |
| all top1: labels_v1 | 290 | 8 | 0.0% | 48.9% | 1.07 | 95% / 0% | 29.0 / 46.1 | 34.9 / 67.7 |
| all top1: new_rule | 290 | 8 | 27.0% | 42.6% | 1.07 | 95% / 0% | 27.0 / 41.5 | 33.1 / 64.4 |
| all top1: paired (282) change | | | | | | | median +0.0, >10 pts worse 21 / better 41 | median +0.0, worse 25 / better 41 |

failures: labels_v1 12 -> new_rule 12; recovered 0, new 0: []
