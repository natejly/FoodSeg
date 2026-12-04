# Madima23 real-food bundle (REALVAL track; one real frame per scene; report-only)

20 scenes, gt instances; cell = price / exact (%); d = paired price difference vs the same model's B0 (points [95 % scene-clustered CI]).

| arm | Qwen3-VL-8B | Qwen3-VL-4B | Qwen3-VL-2B | Qwen3.5-2B | MiniCPM-V 4.6 |
|---|---|---|---|---|---|
| `c4.T0.Cj` | 47.1 / 35.3 | 52.9 / 41.2 | 44.1 / 35.3 | 41.2 / 29.4 | 41.2 / 23.5 |
| `n1.T0.Cj` | 47.1 / 35.3 (d +0.0 [+0.0, +0.0]) | 52.9 / 41.2 (d +0.0 [+0.0, +0.0]) | 44.1 / 35.3 (d +0.0 [+0.0, +0.0]) | 41.2 / 29.4 (d +0.0 [+0.0, +0.0]) | 41.2 / 23.5 (d +0.0 [+0.0, +0.0]) |
| `c4.T1.Cj` | 44.1 / 35.3 (d -2.9 [-12.5, +6.2]) | 55.9 / 44.1 (d +2.9 [+0.0, +10.0]) | 52.9 / 47.1 (d +8.8 [-2.9, +23.3]) | 47.1 / 26.5 (d +5.9 [+0.0, +15.2]) | 44.1 / 23.5 (d +2.9 [-6.1, +13.3]) |
| `c4.T0.Oj` | 47.1 / 29.4 (d +0.0 [+0.0, +0.0]) | 52.9 / 41.2 (d +0.0 [+0.0, +0.0]) | 41.2 / 29.4 (d -2.9 [-12.9, +6.2]) | 47.1 / 23.5 (d +5.9 [+0.0, +14.3]) | 38.2 / 26.5 (d -2.9 [-18.8, +10.8]) |
| `C2.R.k5.K10.T0` | 55.9 / 35.3 (d +8.8 [+0.0, +19.4]) | 58.8 / 47.1 (d +5.9 [-8.3, +20.0]) | 58.8 / 38.2 (d +14.7 [-2.6, +32.4]) | 55.9 / 44.1 (d +14.7 [+5.3, +26.5]) | 52.9 / 41.2 (d +11.8 [-7.9, +31.2]) |
| `C2.U.k5.K10.T0` | 47.1 / 35.3 (d +0.0 [-11.1, +11.8]) | 58.8 / 44.1 (d +5.9 [+0.0, +14.3]) | 58.8 / 41.2 (d +14.7 [+0.0, +31.2]) | 55.9 / 41.2 (d +14.7 [+5.3, +26.7]) | 58.8 / 35.3 (d +17.6 [+0.0, +35.5]) |
| `C2.R.k5.K30.T0` | 58.8 / 35.3 (d +11.8 [+2.9, +23.5]) | 58.8 / 44.1 (d +5.9 [-3.3, +18.2]) | 61.8 / 41.2 (d +17.6 [+6.1, +31.2]) | 58.8 / 41.2 (d +17.6 [+6.1, +29.4]) | 58.8 / 38.2 (d +17.6 [-2.9, +37.5]) |

Retrieval only (no VLM), price / exact:

- `R.siglip2_so400m.c4.V1.top1`: 44.1 / 35.3
- `R.siglip2_so400m.n1.V1.top1`: 44.1 / 35.3
- `R.siglip2_so400m.n5.V1.hit10`: 70.6 / 61.8
- `R.siglip2_so400m.n5.V1.hit30`: 85.3 / 67.6
- `R.siglip2_so400m.n5.V1.top1`: 44.1 / 35.3

Shortlist recall (price-equivalent label on the list @10 / @30; exact @10 / @30):

- Qwen3-VL-8B `L.c4.T0`: price 67.6 / 82.4, exact 47.1 / 47.1
- Qwen3-VL-8B `L.C2.U.k5.K10.T0.list`: price 73.5 / 73.5, exact 58.8 / 58.8
- Qwen3-VL-8B `L.C2.R.k5.K30.T0.list`: price 70.6 / 85.3, exact 61.8 / 67.6
- Qwen3-VL-4B `L.c4.T0`: price 58.8 / 70.6, exact 50.0 / 50.0
- Qwen3-VL-4B `L.C2.U.k5.K10.T0.list`: price 70.6 / 70.6, exact 61.8 / 61.8
- Qwen3-VL-4B `L.C2.R.k5.K30.T0.list`: price 70.6 / 85.3, exact 61.8 / 67.6
- Qwen3-VL-2B `L.c4.T0`: price 64.7 / 73.5, exact 47.1 / 47.1
- Qwen3-VL-2B `L.C2.U.k5.K10.T0.list`: price 76.5 / 76.5, exact 58.8 / 58.8
- Qwen3-VL-2B `L.C2.R.k5.K30.T0.list`: price 70.6 / 85.3, exact 61.8 / 67.6
- Qwen3.5-2B `L.c4.T0`: price 70.6 / 76.5, exact 47.1 / 47.1
- Qwen3.5-2B `L.C2.U.k5.K10.T0.list`: price 73.5 / 73.5, exact 58.8 / 58.8
- Qwen3.5-2B `L.C2.R.k5.K30.T0.list`: price 70.6 / 85.3, exact 61.8 / 67.6
- MiniCPM-V 4.6 `L.c4.T0`: price 64.7 / 64.7, exact 44.1 / 44.1
- MiniCPM-V 4.6 `L.C2.U.k5.K10.T0.list`: price 76.5 / 76.5, exact 58.8 / 58.8
- MiniCPM-V 4.6 `L.C2.R.k5.K30.T0.list`: price 70.6 / 85.3, exact 61.8 / 67.6
