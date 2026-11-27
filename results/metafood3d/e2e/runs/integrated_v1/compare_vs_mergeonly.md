B non-bowl, same scans and VLM names before / after. 'food' = top item (largest envelope) is named food; match = synonym-aware matcher of mf3d_e2e_report; items = items per object (MF3D: 1 object per scan); kcal_predname = mass x leave-one-out category kcal/g of the predicted name.

| set / run | scans | failed | top = food | name match (syn) | items / object | items == 1 / >= 4 | mass APE med / mean | kcal_predname APE med / mean |
|---|---|---|---|---|---|---|---|---|
| all non-bowl (run subset): merge_only | 580 | 12 | 19.9% | 51.8% | 1.07 | 96% / 1% | 28.1 / 44.1 | 33.8 / 65.3 |
| all non-bowl (run subset): new_rule | 580 | 12 | 18.7% | 50.7% | 1.07 | 96% / 1% | 26.9 / 41.6 | 33.1 / 63.9 |
| all non-bowl (run subset): paired (568) change | | | | | | | median +0.0, >10 pts worse 4 / better 31 | median +0.0, worse 13 / better 28 |
| affected: merge_only | 191 | 0 | 59.2% | 29.3% | 1.20 | 88% / 2% | 32.4 / 47.7 | 40.6 / 74.9 |
| affected: new_rule | 191 | 0 | 55.5% | 30.4% | 1.21 | 88% / 2% | 32.4 / 46.7 | 41.5 / 75.2 |
| affected: paired (191) change | | | | | | | median +0.0, >10 pts worse 2 / better 5 | median +0.0, worse 3 / better 4 |
| control: merge_only | 60 | 0 | 0.0% | 56.7% | 1.00 | 100% / 0% | 21.8 / 31.6 | 27.5 / 54.0 |
| control: new_rule | 60 | 0 | 0.0% | 56.7% | 1.00 | 100% / 0% | 22.2 / 31.2 | 27.5 / 53.8 |
| control: paired (60) change | | | | | | | median +0.0, >10 pts worse 1 / better 1 | median +0.0, worse 1 / better 1 |
| all orbit: merge_only | 290 | 4 | 12.6% | 59.4% | 1.06 | 97% / 1% | 28.1 / 44.5 | 33.7 / 65.1 |
| all orbit: new_rule | 290 | 4 | 10.5% | 58.7% | 1.07 | 97% / 1% | 26.6 / 41.7 | 33.6 / 63.5 |
| all orbit: paired (286) change | | | | | | | median +0.0, >10 pts worse 3 / better 20 | median +0.0, worse 8 / better 18 |
| all top1: merge_only | 290 | 8 | 27.3% | 44.0% | 1.07 | 95% / 0% | 27.9 / 43.6 | 33.8 / 65.6 |
| all top1: new_rule | 290 | 8 | 27.0% | 42.6% | 1.07 | 95% / 0% | 27.0 / 41.5 | 33.1 / 64.4 |
| all top1: paired (282) change | | | | | | | median +0.0, >10 pts worse 1 / better 11 | median +0.0, worse 5 / better 10 |

failures: merge_only 12 -> new_rule 12; recovered 0, new 0: []
