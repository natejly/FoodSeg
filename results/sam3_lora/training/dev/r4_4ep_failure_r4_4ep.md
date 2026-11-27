| stratum | n | stock median APE | lora median APE | median gap (lora-stock) [95% CI] | median of per-item diffs | worse by >10 pts | better by >10 pts |
|---|---|---|---|---|---|---|---|
| all | 552 | 31.3 | 27.9 | -3.5 [-7.1, -0.5] | -0.0 | 13 % | 15 % |
| container: bowl | 208 | 42.1 | 36.3 | -5.8 [-11.6, +1.2] | -0.0 | 14 % | 16 % |
| container: plate | 344 | 29.7 | 24.1 | -5.7 [-7.9, -0.9] | -0.1 | 13 % | 15 % |
| stacked on another item | 404 | 34.4 | 30.1 | -4.3 [-9.1, -0.6] | -0.1 | 13 % | 19 % |
| stock status dropped -> lora status dropped | 1 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |
| stock status dropped -> lora status merged | 2 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |
| stock status matched -> lora status dropped | 2 | 75.6 | 100.0 | +24.4 [+7.6, +41.2] | +24.4 | 50 % | 0 % |
| stock status matched -> lora status matched | 479 | 26.7 | 24.7 | -2.0 [-4.9, +0.8] | -0.0 | 13 % | 11 % |
| stock status matched -> lora status merged | 6 | 69.6 | 90.5 | +20.9 [-43.2, +48.7] | -1.6 | 33 % | 33 % |
| stock status merged -> lora status dropped | 1 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |
| stock status merged -> lora status matched | 47 | 100.0 | 39.4 | -60.6 [-79.1, -37.1] | -20.5 | 15 % | 60 % |
| stock status merged -> lora status merged | 8 | 100.0 | 100.0 | +0.0 [+0.0, +6.1] | +0.3 | 25 % | 0 % |
| stock status no lifted points -> lora status no lifted points | 6 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |
| stock status: clean | 487 | 27.4 | 24.9 | -2.5 [-5.0, +0.8] | -0.0 | 13 % | 12 % |
| stock status: merged | 56 | 100.0 | 50.1 | -49.9 [-71.3, -33.1] | -10.7 | 16 % | 50 % |
| stock status: missed | 9 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |

| arm | kept items | kept items owning no GT item (orphans) | GT items flagged split | GT status counts |
|---|---|---|---|---|
| stock | 707 | 193 | 0 | {'matched': 487, 'merged': 56, 'no lifted points': 6, 'dropped': 3} |
| lora | 580 | 46 | 0 | {'matched': 526, 'no lifted points': 6, 'dropped': 4, 'merged': 16} |
