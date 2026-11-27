B non-bowl, same scans and VLM names before / after. 'food' = top item (largest envelope) is named food; match = synonym-aware matcher of mf3d_e2e_report; items = items per object (MF3D: 1 object per scan); kcal_predname = mass x leave-one-out category kcal/g of the predicted name.

| set / run | scans | failed | top = food | name match (syn) | items / object | items == 1 / >= 4 | mass APE med / mean | kcal_predname APE med / mean |
|---|---|---|---|---|---|---|---|---|
| all non-bowl: robust_v1 | 580 | 12 | 21.5% | 51.2% | 1.69 | 86% / 7% | 27.8 / 44.5 | 33.3 / 65.6 |
| all non-bowl: labels_v1_resim_norename | 580 | 12 | 19.9% | 51.8% | 1.07 | 96% / 1% | 28.1 / 44.1 | 33.8 / 65.3 |
| all non-bowl: paired (568) change | | | | | | | median +0.0, >10 pts worse 2 / better 5 | median +0.0, worse 5 / better 2 |
| all orbit: robust_v1 | 290 | 4 | 13.3% | 59.4% | 1.82 | 87% / 7% | 28.1 / 44.8 | 33.9 / 65.0 |
| all orbit: labels_v1_resim_norename | 290 | 4 | 12.6% | 59.4% | 1.06 | 97% / 1% | 28.1 / 44.5 | 33.7 / 65.1 |
| all orbit: paired (286) change | | | | | | | median +0.0, >10 pts worse 0 / better 1 | median +0.0, worse 1 / better 0 |
| all top1: robust_v1 | 290 | 8 | 29.8% | 42.9% | 1.56 | 85% / 6% | 27.5 / 44.2 | 33.1 / 66.3 |
| all top1: labels_v1_resim_norename | 290 | 8 | 27.3% | 44.0% | 1.07 | 95% / 0% | 27.9 / 43.6 | 33.8 / 65.6 |
| all top1: paired (282) change | | | | | | | median +0.0, >10 pts worse 2 / better 4 | median +0.0, worse 4 / better 2 |

failures: robust_v1 12 -> labels_v1_resim_norename 12; recovered 0, new 0: []
