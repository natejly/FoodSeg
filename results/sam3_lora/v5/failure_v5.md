Descriptive, post hoc (computed after the v5 verdict was recorded); cannot change the decision.

| stratum | n | stock median APE | lora median APE | median gap (lora-stock) [95% CI] | median of per-item diffs | worse by >10 pts | better by >10 pts |
|---|---|---|---|---|---|---|---|
| all | 509 | 33.6 | 36.1 | +2.5 [-3.0, +5.8] | +0.3 | 24 % | 12 % |
| container: bowl | 138 | 54.5 | 53.1 | -1.4 [-13.6, +4.9] | +0.3 | 30 % | 22 % |
| container: plate | 371 | 27.9 | 31.6 | +3.7 [-0.8, +7.1] | +0.2 | 22 % | 9 % |
| stacked on another item | 325 | 38.5 | 38.9 | +0.4 [-7.3, +6.7] | +0.1 | 22 % | 17 % |
| stock status matched -> lora status matched | 408 | 27.3 | 27.7 | +0.4 [-2.2, +3.6] | +0.3 | 20 % | 9 % |
| stock status matched -> lora status merged | 14 | 51.2 | 100.0 | +48.8 [+19.9, +262.1] | +77.6 | 71 % | 29 % |
| stock status merged -> lora status dropped | 1 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |
| stock status merged -> lora status matched | 54 | 100.0 | 63.9 | -36.1 [-53.8, -21.8] | +5.4 | 44 % | 35 % |
| stock status merged -> lora status merged | 30 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 20 % | 7 % |
| stock status no lifted points -> lora status matched | 1 | 100.0 | 40.5 | -59.5 [-59.5, -59.5] | -59.5 | 0 % | 100 % |
| stock status no lifted points -> lora status no lifted points | 1 | 100.0 | 100.0 | +0.0 [+0.0, +0.0] | +0.0 | 0 % | 0 % |
| stock status: clean | 422 | 27.7 | 28.7 | +1.0 [-1.8, +4.8] | +0.3 | 22 % | 10 % |
| stock status: merged | 85 | 100.0 | 86.8 | -13.2 [-32.5, +0.0] | +0.0 | 35 % | 25 % |
| stock status: missed | 2 | 100.0 | 70.3 | -29.7 [-59.5, +0.0] | -29.7 | 0 % | 50 % |

| arm | kept items | kept items owning no GT item (orphans) | GT items flagged split | GT status counts |
|---|---|---|---|---|
| stock | 705 | 243 | 0 | {'matched': 422, 'merged': 85, 'no lifted points': 2} |
| lora | 519 | 34 | 0 | {'matched': 463, 'merged': 44, 'dropped': 1, 'no lifted points': 1} |
