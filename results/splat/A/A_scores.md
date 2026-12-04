# Stage A: LiDAR-supervised splat, held-out frames 3 / 9 / 15 / 21 (A1 = 2D surfels + LiDAR depth loss), 40 DEV scenes

## Held-out view quality (ROI pixels; median over scenes [scene-clustered 95 % CI])
| set | n | PSNR dB | SSIM | LPIPS | PSNR dB native 1920x1440 | PSNR dB food + dish pixels | PSNR dB food pixels |
|---|---|---|---|---|---|---|---|
| all | 40 | 26.01 [22.57, 27.52] | 0.905 [0.873, 0.916] | 0.217 [0.192, 0.232] | 25.95 [22.51, 27.43] | 27.38 [26.56, 28.81] | 25.71 [24.53, 27.27] |
| even (plates, tune half) | 21 | 27.07 [22.04, 28.54] | 0.881 [0.870, 0.930] | 0.217 [0.184, 0.231] | 26.92 [21.99, 28.45] | 27.40 [26.39, 28.29] | 25.31 [24.40, 27.13] |
| odd (bowls, check half) | 19 | 25.14 [21.54, 27.02] | 0.906 [0.857, 0.922] | 0.217 [0.179, 0.266] | 25.09 [21.52, 26.95] | 27.33 [26.17, 29.97] | 26.10 [23.03, 28.42] |

## Depth error on the held-out frames vs the clean GT depth (median abs mm per scene, then median over scenes; paired = pixels where both splat and LiDAR have a value)
| region | splat | raw LiDAR | paired splat - LiDAR | splat signed bias | LiDAR signed bias | scenes splat better |
|---|---|---|---|---|---|---|
| all | 1.07 [0.92, 1.23] | 1.33 [1.25, 1.49] | -0.33 [-0.36, -0.27] | -0.00 [-0.06, 0.02] | -0.01 [-0.04, 0.02] | 38 / 40 |
| food | 1.00 [0.89, 1.13] | 1.55 [1.34, 1.68] | -0.52 [-0.63, -0.46] | 0.04 [-0.10, 0.31] | 0.38 [0.24, 0.66] | 38 / 40 |
| edge | 2.68 [2.33, 3.02] | 4.22 [3.76, 4.63] | -1.51 [-1.66, -1.33] | -1.54 [-1.83, -1.16] | -0.32 [-1.13, 0.03] | 38 / 40 |
| plate | 0.91 [0.81, 1.04] | 1.19 [1.07, 1.34] | -0.28 [-0.33, -0.24] | 0.12 [0.01, 0.16] | 0.08 [-0.03, 0.19] | 38 / 40 |

Splat depth vs the raw LiDAR on the held-out frames (what the splat never saw): median abs 1.19 [1.07, 1.36] mm.

## Metric scale
|Sim(3) scale of the opaque Gaussian centres vs the fused LiDAR cloud| %: median 0.043 [0.027, 0.066], max 0.140; |median rendered / LiDAR depth - 1| % on the held-out frames: median 0.045 [0.031, 0.076], max 0.276.
Mean nearest distance of the Gaussian centres to the LiDAR cloud: median 1.48 [1.43, 1.53] mm.

## Cost (one H100 or the local RTX 2060 as recorded per run; see the `torch` / device fields)
fit seconds 123 [115, 129], peak GPU MB 793 [785, 802], Gaussians 169283 [162804, 178264], splat file MB n/a.

## Pre-declared decision rule (docs/SPLAT_FUSION.md section 2)
(a) PSNR median 26.01 >= 24 dB and LPIPS median 0.217 <= 0.35: PASS;  (b) splat depth error below the raw LiDAR at plate and food with the paired CI excluding 0, food-edge difference <= +0.5 mm: PASS;  (c) |ratio - 1| <= 0.3 % and |Sim(3) scale| <= 0.5 % on every scene: PASS.

## Pilot arms on 6 scenes (s901000, s901002, s902004, s901001, s901007, s901009): per-scene means; A1 = 2D surfels + depth loss, A2 = 3DGS + depth loss, A3 = 2D surfels without depth loss
| arm | scenes | PSNR | SSIM | LPIPS | depth plate (mm, vs clean) | depth food | depth edge | median depth ratio |max dev| % | fit s |
|---|---|---|---|---|---|---|---|---|---|
| a1 | 6 | 25.34 | 0.894 | 0.203 | 1.05 | 1.10 | 4.58 | 0.108 | 125 |
| a2 | 6 | 25.31 | 0.894 | 0.201 | 1.08 | 1.12 | 4.53 | 0.122 | 88 |
| a3 | 6 | 25.50 | 0.896 | 0.171 | 3.43 | 0.98 | 4.74 | 1.796 | 245 |

Raw LiDAR on the same pilot scenes (paired pixels): plate 1.37, food 1.72, edge 5.66 mm.

## Real scans (held-out frames between the 24 train frames; no GT depth, so depth is vs the raw LiDAR only)
| scan | PSNR | SSIM | LPIPS | PSNR native | splat vs LiDAR (mm, median abs) | median depth ratio | Sim(3) scale % | fit s | Gaussians |
|---|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan__n48 | 21.25 | 0.621 | 0.304 | 21.13 | 0.91 | 1.0007 | -0.001 | 137 | 303432 |
| 20261017_213105_scan__n48 | 21.71 | 0.728 | 0.343 | 21.66 | 0.80 | 1.0006 | -0.016 | 133 | 260315 |

