# Nightgen validation scenes (second, larger DEV-like check; GT instances; category-disjoint from the nightgen train split)

127 scenes, gt instances; cell = price / exact (%); d = paired price difference vs the same model's B0 (points [95 % scene-clustered CI]).

| arm | Qwen3-VL-8B |
|---|---|
| `c4.T0.Cj` | 27.2 / 0.0 |
| `n1.T0.Cj` | 26.9 / 0.0 (d -0.3 [-1.4, +0.8]) |
| `n5.T0.Cj` | 26.9 / 0.0 (d -0.3 [-1.3, +0.8]) |
| `c4.T1.Cj` | 27.2 / 0.3 (d +0.0 [-1.1, +1.0]) |
| `c4.T0.Oj` | 37.6 / 9.9 (d +10.4 [+7.8, +13.2]) |
| `n5.T0.Oj` | 37.1 / 10.2 (d +9.9 [+7.0, +12.9]) |
| `C2.R.k5.K10.T0` | 27.9 / 26.4 (d +0.8 [-0.8, +2.4]) |
| `C2.U.k5.K10.T0` | 27.7 / 12.5 (d +0.5 [+0.0, +1.3]) |
| `C2.R.k5.K30.T0` | 27.4 / 24.3 (d +0.3 [-0.8, +1.4]) |
| `S0.open` | 32.6 / 10.2 (d +5.5 [+1.3, +9.5]) |
| `S1.open` | 32.1 / 11.2 (d +5.0 [+0.5, +9.2]) |
| `F3.n5.T0` | 30.3 / 29.2 (d +3.1 [+1.3, +5.1]) |

Retrieval only (no VLM), price / exact:

- `R.siglip2_so400m.c4.V1.top1`: 35.2 / 34.2
- `R.siglip2_so400m.n1.V1.top1`: 35.0 / 33.7
- `R.siglip2_so400m.n5.V1.hit10`: 60.1 / 57.7
- `R.siglip2_so400m.n5.V1.hit30`: 85.4 / 76.0
- `R.siglip2_so400m.n5.V1.top1`: 32.6 / 31.9

Shortlist recall (price-equivalent label on the list @10 / @30; exact @10 / @30):

- Qwen3-VL-8B `L.c4.T0`: price 39.7 / 61.4, exact 11.7 / 14.6
- Qwen3-VL-8B `L.C2.U.k5.K10.T0.list`: price 53.5 / 53.5, exact 52.5 / 52.5
- Qwen3-VL-8B `L.C2.R.k5.K30.T0.list`: price 60.1 / 85.4, exact 57.7 / 76.0
