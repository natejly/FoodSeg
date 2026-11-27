B non-bowl, same scans and VLM names before / after. 'food' = top item (largest envelope) is named food; match = synonym-aware matcher of mf3d_e2e_report; items = items per object (MF3D: 1 object per scan); kcal_predname = mass x leave-one-out category kcal/g of the predicted name.

| set / run | scans | failed | top = food | name match (syn) | items / object | items == 1 / >= 4 | mass APE med / mean | kcal_predname APE med / mean |
|---|---|---|---|---|---|---|---|---|
| all non-bowl (run subset): robust_v1 | 251 | 0 | 48.6% | 34.7% | 2.57 | 69% / 16% | 29.3 / 44.9 | 33.8 / 70.6 |
| all non-bowl (run subset): labels_v1 | 251 | 0 | 0.0% | 45.4% | 1.16 | 91% / 1% | 34.1 / 48.4 | 38.0 / 68.7 |
| all non-bowl (run subset): paired (251) change | | | | | | | median +0.0, >10 pts worse 47 / better 32 | median +0.0, worse 50 / better 33 |
| affected: robust_v1 | 191 | 0 | 63.9% | 27.7% | 3.06 | 59% / 20% | 32.0 / 49.1 | 38.4 / 75.8 |
| affected: labels_v1 | 191 | 0 | 0.0% | 41.9% | 1.20 | 88% / 2% | 37.3 / 53.7 | 45.2 / 73.3 |
| affected: paired (191) change | | | | | | | median +0.0, >10 pts worse 47 / better 32 | median +0.0, worse 50 / better 33 |
| control: robust_v1 | 60 | 0 | 0.0% | 56.7% | 1.00 | 100% / 0% | 21.8 / 31.6 | 27.5 / 54.0 |
| control: labels_v1 | 60 | 0 | 0.0% | 56.7% | 1.00 | 100% / 0% | 21.8 / 31.6 | 27.5 / 54.0 |
| control: paired (60) change | | | | | | | median +0.0, >10 pts worse 0 / better 0 | median +0.0, worse 0 / better 0 |
| all orbit: robust_v1 | 103 | 0 | 36.9% | 44.7% | 3.28 | 64% / 20% | 32.4 / 46.1 | 35.0 / 69.2 |
| all orbit: labels_v1 | 103 | 0 | 0.0% | 54.4% | 1.17 | 90% / 2% | 34.8 / 49.2 | 32.6 / 60.7 |
| all orbit: paired (103) change | | | | | | | median +0.0, >10 pts worse 14 / better 7 | median +0.0, worse 14 / better 10 |
| all top1: robust_v1 | 148 | 0 | 56.8% | 27.7% | 2.07 | 72% / 12% | 29.0 / 44.1 | 33.3 / 71.5 |
| all top1: labels_v1 | 148 | 0 | 0.0% | 39.2% | 1.14 | 91% / 1% | 33.4 / 47.9 | 40.0 / 74.3 |
| all top1: paired (148) change | | | | | | | median +0.0, >10 pts worse 33 / better 25 | median +0.0, worse 36 / better 23 |

failures: robust_v1 0 -> labels_v1 0; recovered 0, new 0: []
