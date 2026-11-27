B non-bowl, same scans and VLM names before / after. 'food' = top item (largest envelope) is named food; match = synonym-aware matcher of mf3d_e2e_report; items = items per object (MF3D: 1 object per scan); kcal_predname = mass x leave-one-out category kcal/g of the predicted name.

| set / run | scans | failed | top = food | name match (syn) | items / object | items == 1 / >= 4 | mass APE med / mean | kcal_predname APE med / mean |
|---|---|---|---|---|---|---|---|---|
| all non-bowl: robust_v1 | 580 | 12 | 21.5% | 51.2% | 1.69 | 86% / 7% | 27.8 / 44.5 | 33.3 / 65.6 |
| all non-bowl: labels_v1_resim_nomerge | 580 | 12 | 0.2% | 56.2% | 1.69 | 86% / 7% | 29.3 / 46.0 | 34.5 / 64.7 |
| all non-bowl: paired (568) change | | | | | | | median +0.0, >10 pts worse 47 / better 32 | median +0.0, worse 49 / better 33 |
| all orbit: robust_v1 | 290 | 4 | 13.3% | 59.4% | 1.82 | 87% / 7% | 28.1 / 44.8 | 33.9 / 65.0 |
| all orbit: labels_v1_resim_nomerge | 290 | 4 | 0.3% | 63.3% | 1.82 | 87% / 7% | 29.6 / 45.9 | 32.6 / 61.8 |
| all orbit: paired (286) change | | | | | | | median +0.0, >10 pts worse 14 / better 7 | median +0.0, worse 13 / better 10 |
| all top1: robust_v1 | 290 | 8 | 29.8% | 42.9% | 1.56 | 85% / 6% | 27.5 / 44.2 | 33.1 / 66.3 |
| all top1: labels_v1_resim_nomerge | 290 | 8 | 0.0% | 48.9% | 1.56 | 85% / 6% | 29.0 / 46.1 | 34.7 / 67.7 |
| all top1: paired (282) change | | | | | | | median +0.0, >10 pts worse 33 / better 25 | median +0.0, worse 36 / better 23 |

failures: robust_v1 12 -> labels_v1_resim_nomerge 12; recovered 0, new 0: []
