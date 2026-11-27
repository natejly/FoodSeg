| stratum | n | stock median APE | lora median APE | median gap (lora-stock) [95% CI] | median of per-item diffs | worse by >10 pts | better by >10 pts |
|---|---|---|---|---|---|---|---|
| all | 552 | 31.3 | 31.2 | -0.1 [-3.2, +3.0] | +0.0 | 18 % | 14 % |
| container: bowl | 208 | 42.1 | 37.1 | -4.9 [-10.3, +2.2] | -0.0 | 15 % | 15 % |
| container: plate | 344 | 29.7 | 29.6 | -0.1 [-3.6, +3.8] | +0.0 | 19 % | 12 % |
| stacked on another item | 404 | 34.4 | 32.2 | -2.2 [-5.4, +2.9] | +0.0 | 17 % | 17 % |
| stock status dropped -> lora status dropped | 1 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |
| stock status dropped -> lora status matched | 2 | 100.0 | 89.0 | -11.0 [-14.7, -7.2] | -11.0 | 0 % | 50 % |
| stock status matched -> lora status dropped | 2 | 75.6 | 100.0 | +24.4 [+7.6, +41.2] | +24.4 | 50 % | 0 % |
| stock status matched -> lora status matched | 479 | 26.3 | 28.0 | +1.7 [-1.9, +4.3] | +0.0 | 17 % | 9 % |
| stock status matched -> lora status merged | 6 | 161.8 | 333.4 | +171.6 [+39.3, +915.6] | +297.0 | 67 % | 33 % |
| stock status merged -> lora status dropped | 1 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |
| stock status merged -> lora status matched | 47 | 100.0 | 43.9 | -56.1 [-70.0, -37.2] | -17.0 | 19 % | 60 % |
| stock status merged -> lora status merged | 8 | 100.0 | 100.0 | +0.0 [+0.0, +5.8] | +0.0 | 25 % | 12 % |
| stock status no lifted points -> lora status no lifted points | 6 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |
| stock status: clean | 487 | 27.4 | 29.6 | +2.2 [-1.8, +4.3] | +0.0 | 18 % | 9 % |
| stock status: merged | 56 | 100.0 | 51.1 | -48.9 [-68.8, -29.3] | -11.3 | 20 % | 52 % |
| stock status: missed | 9 | 100.0 | 100.0 | +0.0 [-7.2, +0.0] | +0.0 | 0 % | 11 % |

| arm | kept items | kept items owning no GT item (orphans) | GT items flagged split | GT status counts |
|---|---|---|---|---|
| stock | 707 | 193 | 0 | {'matched': 487, 'merged': 56, 'no lifted points': 6, 'dropped': 3} |
| lora | 659 | 124 | 0 | {'matched': 528, 'no lifted points': 6, 'dropped': 4, 'merged': 14} |
