## after: median / mean APE %

| metric | dev | held-out |
|---|---|---|
| oracle_vol_oracle_name | 16.9 / 28.9 (n=139) | 14.5 / 23.8 (n=151) |
| oracle_vol_pred_name | 25.5 / 35.6 (n=139) | 16.9 / 27.4 (n=150) |
| pipeline_A_oracle_name | 26.5 / 40.1 (n=139) | 19.1 / 33.7 (n=151) |
| pipeline_B_pred_name | 27.3 / 40.0 (n=139) | 22.2 / 31.6 (n=150) |
| floor, per-category oracle density (leave-one-object-out) | 14.6 / 29.4 | 8.1 / 24.3 |

### dev decomposition (oracle volume, oracle name)

| bucket | objects (cats) | APE med / mean | floor part med / mean | share of excess APE |
|---|---|---|---|---|
| correct food, cited cup/volume row | 46 (16) | 11.7 / 16.9 | 5.8 / 16.8 | 24 % |
| correct food, uncited estimate row | 39 (13) | 14.6 / 42.2 | 20.0 / 51.5 | 22 % |
| lookup miss (wrong/proxy row or kind fallback) | 52 (18) | 25.0 / 28.2 | 18.6 / 23.9 | 54 % |

median d_true/d_used by kind, dev: {'pieces': (0.98, 68), 'pile': (1.28, 30), 'puree': (1.11, 12), 'single': (0.97, 15), 'solid': (0.94, 14)}
held-out: {'liquid': (0.89, 3), 'pieces': (1.14, 55), 'pile': (1.03, 21), 'puree': (1.03, 12), 'single': (1.0, 27), 'solid': (1.02, 33)}
