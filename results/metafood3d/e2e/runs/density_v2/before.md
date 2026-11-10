## before: median / mean APE %

| metric | dev | held-out |
|---|---|---|
| oracle_vol_oracle_name | 20.4 / 31.9 (n=139) | 15.9 / 23.5 (n=151) |
| oracle_vol_pred_name | 27.5 / 37.6 (n=139) | 18.0 / 27.2 (n=150) |
| pipeline_A_oracle_name | 25.3 / 40.7 (n=139) | 19.5 / 33.5 (n=151) |
| pipeline_B_pred_name | 27.3 / 40.4 (n=139) | 23.1 / 31.4 (n=150) |
| floor, per-category oracle density (leave-one-object-out) | 14.6 / 29.4 | 8.1 / 24.3 |

### dev decomposition (oracle volume, oracle name)

| bucket | objects (cats) | APE med / mean | floor part med / mean | share of excess APE |
|---|---|---|---|---|
| correct food, cited cup/volume row | 46 (16) | 11.7 / 16.9 | 5.8 / 16.8 | 19 % |
| correct food, uncited estimate row | 39 (13) | 14.6 / 42.2 | 20.0 / 51.5 | 17 % |
| lookup miss (wrong/proxy row or kind fallback) | 52 (18) | 33.5 / 36.3 | 18.6 / 23.9 | 64 % |

median d_true/d_used by kind, dev: {'leaf': (8.95, 3), 'pieces': (0.94, 57), 'pile': (1.44, 38), 'puree': (1.11, 12), 'single': (0.97, 15), 'solid': (0.94, 14)}
held-out: {'liquid': (0.89, 3), 'pieces': (1.14, 55), 'pile': (1.03, 21), 'puree': (1.03, 12), 'single': (1.0, 27), 'solid': (1.02, 33)}
