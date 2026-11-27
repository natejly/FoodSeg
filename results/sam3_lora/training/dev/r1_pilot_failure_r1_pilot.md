| stratum | n | stock median APE | lora median APE | median gap (lora-stock) [95% CI] | median of per-item diffs | worse by >10 pts | better by >10 pts |
|---|---|---|---|---|---|---|---|
| all | 552 | 31.3 | 30.4 | -0.9 [-5.4, +1.7] | -0.0 | 15 % | 13 % |
| container: bowl | 208 | 42.1 | 37.0 | -5.1 [-10.8, +3.0] | -0.0 | 15 % | 14 % |
| container: plate | 344 | 29.7 | 26.5 | -3.2 [-6.1, +1.3] | -0.0 | 15 % | 13 % |
| stacked on another item | 404 | 34.4 | 31.2 | -3.2 [-6.2, +2.3] | -0.0 | 14 % | 16 % |
| stock status dropped -> lora status dropped | 1 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |
| stock status dropped -> lora status matched | 1 | 100.0 | 39.7 | -60.3 [-60.3, -60.3] | -60.3 | 0 % | 100 % |
| stock status dropped -> lora status merged | 1 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |
| stock status matched -> lora status dropped | 2 | 75.6 | 100.0 | +24.4 [+7.6, +41.2] | +24.4 | 50 % | 0 % |
| stock status matched -> lora status matched | 478 | 26.4 | 25.7 | -0.6 [-4.1, +2.4] | +0.0 | 14 % | 10 % |
| stock status matched -> lora status merged | 7 | 143.2 | 100.0 | -43.2 [-194.1, +829.2] | -8.0 | 43 % | 29 % |
| stock status merged -> lora status dropped | 1 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |
| stock status merged -> lora status matched | 41 | 100.0 | 52.1 | -47.9 [-70.8, -30.2] | -15.5 | 17 % | 56 % |
| stock status merged -> lora status merged | 14 | 100.0 | 100.0 | +0.0 [-20.1, +0.0] | +0.0 | 21 % | 14 % |
| stock status no lifted points -> lora status no lifted points | 6 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |
| stock status: clean | 487 | 27.4 | 26.5 | -0.9 [-4.1, +2.7] | +0.0 | 15 % | 10 % |
| stock status: merged | 56 | 100.0 | 57.2 | -42.8 [-66.2, -20.1] | -8.3 | 18 % | 45 % |
| stock status: missed | 9 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 11 % |

| arm | kept items | kept items owning no GT item (orphans) | GT items flagged split | GT status counts |
|---|---|---|---|---|
| stock | 707 | 193 | 0 | {'matched': 487, 'merged': 56, 'no lifted points': 6, 'dropped': 3} |
| lora | 620 | 89 | 0 | {'matched': 520, 'no lifted points': 6, 'dropped': 4, 'merged': 22} |
