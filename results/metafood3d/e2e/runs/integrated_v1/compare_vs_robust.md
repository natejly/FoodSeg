B non-bowl, same scans and VLM names before / after. 'food' = top item (largest envelope) is named food; match = synonym-aware matcher of mf3d_e2e_report; items = items per object (MF3D: 1 object per scan); kcal_predname = mass x leave-one-out category kcal/g of the predicted name.

| set / run | scans | failed | top = food | name match (syn) | items / object | items == 1 / >= 4 | mass APE med / mean | kcal_predname APE med / mean |
|---|---|---|---|---|---|---|---|---|
| all non-bowl (run subset): robust_v1 | 580 | 12 | 21.5% | 51.2% | 1.69 | 86% / 7% | 27.8 / 44.5 | 33.3 / 65.6 |
| all non-bowl (run subset): new_rule | 580 | 12 | 18.7% | 50.7% | 1.07 | 96% / 1% | 26.9 / 41.6 | 33.1 / 63.9 |
| all non-bowl (run subset): paired (568) change | | | | | | | median +0.0, >10 pts worse 6 / better 36 | median +0.0, worse 17 / better 29 |
| affected: robust_v1 | 191 | 0 | 63.9% | 27.7% | 3.06 | 59% / 20% | 32.0 / 49.1 | 38.4 / 75.8 |
| affected: new_rule | 191 | 0 | 55.5% | 30.4% | 1.21 | 88% / 2% | 32.4 / 46.7 | 41.5 / 75.2 |
| affected: paired (191) change | | | | | | | median +0.0, >10 pts worse 4 / better 10 | median +0.0, worse 7 / better 5 |
| control: robust_v1 | 60 | 0 | 0.0% | 56.7% | 1.00 | 100% / 0% | 21.8 / 31.6 | 27.5 / 54.0 |
| control: new_rule | 60 | 0 | 0.0% | 56.7% | 1.00 | 100% / 0% | 22.2 / 31.2 | 27.5 / 53.8 |
| control: paired (60) change | | | | | | | median +0.0, >10 pts worse 1 / better 1 | median +0.0, worse 1 / better 1 |
| all orbit: robust_v1 | 290 | 4 | 13.3% | 59.4% | 1.82 | 87% / 7% | 28.1 / 44.8 | 33.9 / 65.0 |
| all orbit: new_rule | 290 | 4 | 10.5% | 58.7% | 1.07 | 97% / 1% | 26.6 / 41.7 | 33.6 / 63.5 |
| all orbit: paired (286) change | | | | | | | median +0.0, >10 pts worse 3 / better 21 | median +0.0, worse 8 / better 17 |
| all top1: robust_v1 | 290 | 8 | 29.8% | 42.9% | 1.56 | 85% / 6% | 27.5 / 44.2 | 33.1 / 66.3 |
| all top1: new_rule | 290 | 8 | 27.0% | 42.6% | 1.07 | 95% / 0% | 27.0 / 41.5 | 33.1 / 64.4 |
| all top1: paired (282) change | | | | | | | median +0.0, >10 pts worse 3 / better 15 | median +0.0, worse 9 / better 12 |

failures: robust_v1 12 -> new_rule 12; recovered 0, new 0: []
