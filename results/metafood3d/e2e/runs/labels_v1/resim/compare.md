B non-bowl, same scans and VLM names before / after. 'food' = top item (largest envelope) is named food; match = synonym-aware matcher of mf3d_e2e_report; items = items per object (MF3D: 1 object per scan); kcal_predname = mass x leave-one-out category kcal/g of the predicted name.

| set / run | scans | failed | top = food | name match (syn) | items / object | items == 1 / >= 4 | mass APE med / mean | kcal_predname APE med / mean |
|---|---|---|---|---|---|---|---|---|
| all non-bowl (run subset): robust_v1 | 580 | 12 | 21.5% | 51.2% | 1.69 | 86% / 7% | 27.8 / 44.5 | 33.3 / 65.6 |
| all non-bowl (run subset): resim | 580 | 12 | 0.0% | 56.0% | 1.07 | 96% / 1% | 29.3 / 46.1 | 34.5 / 64.8 |
| all non-bowl (run subset): paired (568) change | | | | | | | median +0.0, >10 pts worse 47 / better 32 | median +0.0, worse 50 / better 33 |
| affected: robust_v1 | 191 | 0 | 63.9% | 27.7% | 3.06 | 59% / 20% | 32.0 / 49.1 | 38.4 / 75.8 |
| affected: resim | 191 | 0 | 0.0% | 41.9% | 1.20 | 88% / 2% | 37.3 / 53.7 | 45.2 / 73.3 |
| affected: paired (191) change | | | | | | | median +0.0, >10 pts worse 47 / better 32 | median +0.0, worse 50 / better 33 |
| control: robust_v1 | 60 | 0 | 0.0% | 56.7% | 1.00 | 100% / 0% | 21.8 / 31.6 | 27.5 / 54.0 |
| control: resim | 60 | 0 | 0.0% | 56.7% | 1.00 | 100% / 0% | 21.8 / 31.6 | 27.5 / 54.0 |
| control: paired (60) change | | | | | | | median +0.0, >10 pts worse 0 / better 0 | median +0.0, worse 0 / better 0 |
| all orbit: robust_v1 | 290 | 4 | 13.3% | 59.4% | 1.82 | 87% / 7% | 28.1 / 44.8 | 33.9 / 65.0 |
| all orbit: resim | 290 | 4 | 0.0% | 62.9% | 1.06 | 97% / 1% | 29.6 / 46.0 | 32.6 / 61.9 |
| all orbit: paired (286) change | | | | | | | median +0.0, >10 pts worse 14 / better 7 | median +0.0, worse 14 / better 10 |
| all top1: robust_v1 | 290 | 8 | 29.8% | 42.9% | 1.56 | 85% / 6% | 27.5 / 44.2 | 33.1 / 66.3 |
| all top1: resim | 290 | 8 | 0.0% | 48.9% | 1.07 | 95% / 0% | 29.0 / 46.1 | 34.9 / 67.7 |
| all top1: paired (282) change | | | | | | | median +0.0, >10 pts worse 33 / better 25 | median +0.0, worse 36 / better 23 |

failures: robust_v1 12 -> resim 12; recovered 0, new 0: []
