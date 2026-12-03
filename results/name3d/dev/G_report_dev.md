# Arm G: sequential Bayesian view fusion (DEV)

fitted on 65 even-scene GT items: G1.img tau 0.01, G1.vlm kappa 20.0, G1.both tau 0.01 kappa 10.0

| src | arm | half | n | top-1 price | top-1 exact | hit@10 price | hit@10 exact | NLL | Brier(price) | ECE price (5 eq-mass) | ECE exact |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gt | G1.img | even | 66 | 50.0 | 34.8 | 87.9 | 86.4 | 2.30 | 0.139 | 0.111 | 0.107 |
| gt | G1.img | odd | 56 | 51.8 | 39.3 | 87.5 | 87.5 | 2.60 | 0.163 | 0.073 | 0.127 |
| gt | G1.img | all | 122 | 50.8 | 36.9 | 87.7 | 86.9 | 2.44 | 0.150 | 0.092 | 0.077 |
| gt | G1.vlm | even | 66 | 59.1 | 42.4 | 68.2 | 53.0 | 4.63 | 0.233 | 0.162 | 0.134 |
| gt | G1.vlm | odd | 56 | 58.9 | 37.5 | 67.9 | 55.4 | 5.63 | 0.335 | 0.276 | 0.253 |
| gt | G1.vlm | all | 122 | 59.0 | 40.2 | 68.0 | 54.1 | 5.10 | 0.280 | 0.171 | 0.167 |
| gt | G1.both | even | 66 | 66.7 | 54.5 | 87.9 | 86.4 | 1.76 | 0.142 | 0.084 | 0.114 |
| gt | G1.both | odd | 56 | 60.7 | 44.6 | 80.4 | 80.4 | 2.63 | 0.154 | 0.162 | 0.178 |
| gt | G1.both | all | 122 | 63.9 | 50.0 | 84.4 | 83.6 | 2.17 | 0.148 | 0.099 | 0.100 |
| gt | G1x.both.noDeflation | even | 66 | 69.7 | 59.1 | 87.9 | 86.4 | 2.58 | 0.192 | 0.197 | 0.242 |
| gt | G1x.both.noDeflation | odd | 56 | 60.7 | 44.6 | 82.1 | 82.1 | 4.42 | 0.244 | 0.292 | 0.396 |
| gt | G1x.both.noDeflation | all | 122 | 65.6 | 52.5 | 85.2 | 84.4 | 3.43 | 0.215 | 0.241 | 0.312 |
| gt | G1x.both.noQuality | even | 66 | 66.7 | 53.0 | 87.9 | 86.4 | 1.81 | 0.164 | 0.140 | 0.160 |
| gt | G1x.both.noQuality | odd | 56 | 60.7 | 44.6 | 80.4 | 80.4 | 2.93 | 0.197 | 0.237 | 0.291 |
| gt | G1x.both.noQuality | all | 122 | 63.9 | 49.2 | 84.4 | 83.6 | 2.33 | 0.179 | 0.182 | 0.220 |
| gt | G1x.both.equalWeights | even | 66 | 71.2 | 59.1 | 89.4 | 87.9 | 3.36 | 0.205 | 0.205 | 0.288 |
| gt | G1x.both.equalWeights | odd | 56 | 62.5 | 46.4 | 82.1 | 82.1 | 5.87 | 0.291 | 0.316 | 0.444 |
| gt | G1x.both.equalWeights | all | 122 | 67.2 | 53.3 | 86.1 | 85.2 | 4.52 | 0.245 | 0.256 | 0.360 |
| gt | G1x.both.fixedOrder | even | 66 | 66.7 | 54.5 | 87.9 | 86.4 | 1.79 | 0.143 | 0.081 | 0.087 |
| gt | G1x.both.fixedOrder | odd | 56 | 60.7 | 44.6 | 82.1 | 82.1 | 2.60 | 0.148 | 0.167 | 0.177 |
| gt | G1x.both.fixedOrder | all | 122 | 63.9 | 50.0 | 85.2 | 84.4 | 2.16 | 0.145 | 0.090 | 0.102 |
| sam | G1.img | even | 66 | 50.0 | 33.3 | 89.4 | 87.9 | 2.29 | 0.152 | 0.105 | 0.129 |
| sam | G1.img | odd | 56 | 51.8 | 37.5 | 85.7 | 83.9 | 2.68 | 0.150 | 0.108 | 0.175 |
| sam | G1.img | all | 122 | 50.8 | 35.2 | 87.7 | 86.1 | 2.47 | 0.151 | 0.097 | 0.123 |
| sam | G1.vlm | even | 66 | 62.1 | 45.5 | 71.2 | 56.1 | 4.49 | 0.243 | 0.127 | 0.089 |
| sam | G1.vlm | odd | 56 | 57.1 | 41.1 | 64.3 | 55.4 | 5.57 | 0.324 | 0.214 | 0.249 |
| sam | G1.vlm | all | 122 | 59.8 | 43.4 | 68.0 | 55.7 | 4.99 | 0.280 | 0.207 | 0.187 |
| sam | G1.both | even | 66 | 68.2 | 59.1 | 87.9 | 86.4 | 1.73 | 0.132 | 0.071 | 0.085 |
| sam | G1.both | odd | 56 | 60.7 | 48.2 | 78.6 | 78.6 | 2.69 | 0.132 | 0.137 | 0.137 |
| sam | G1.both | all | 122 | 64.8 | 54.1 | 83.6 | 82.8 | 2.18 | 0.132 | 0.082 | 0.077 |
| sam | G1x.both.noDeflation | even | 66 | 69.7 | 57.6 | 89.4 | 87.9 | 2.50 | 0.188 | 0.192 | 0.262 |
| sam | G1x.both.noDeflation | odd | 56 | 60.7 | 48.2 | 78.6 | 78.6 | 4.44 | 0.246 | 0.296 | 0.378 |
| sam | G1x.both.noDeflation | all | 122 | 65.6 | 53.3 | 84.4 | 83.6 | 3.40 | 0.215 | 0.240 | 0.315 |
| sam | G1x.both.noQuality | even | 66 | 66.7 | 59.1 | 87.9 | 86.4 | 1.74 | 0.143 | 0.134 | 0.112 |
| sam | G1x.both.noQuality | odd | 56 | 60.7 | 48.2 | 78.6 | 78.6 | 3.05 | 0.170 | 0.208 | 0.236 |
| sam | G1x.both.noQuality | all | 122 | 63.9 | 54.1 | 83.6 | 82.8 | 2.35 | 0.155 | 0.166 | 0.165 |
| sam | G1x.both.equalWeights | even | 66 | 68.2 | 57.6 | 89.4 | 87.9 | 3.23 | 0.211 | 0.236 | 0.319 |
| sam | G1x.both.equalWeights | odd | 56 | 62.5 | 50.0 | 78.6 | 78.6 | 5.99 | 0.303 | 0.329 | 0.432 |
| sam | G1x.both.equalWeights | all | 122 | 65.6 | 54.1 | 84.4 | 83.6 | 4.51 | 0.253 | 0.279 | 0.371 |
| sam | G1x.both.fixedOrder | even | 66 | 68.2 | 59.1 | 87.9 | 86.4 | 1.76 | 0.135 | 0.075 | 0.121 |
| sam | G1x.both.fixedOrder | odd | 56 | 60.7 | 48.2 | 76.8 | 76.8 | 2.67 | 0.128 | 0.125 | 0.127 |
| sam | G1x.both.fixedOrder | all | 122 | 64.8 | 54.1 | 82.8 | 82.0 | 2.18 | 0.132 | 0.071 | 0.050 |

## Calibration / flagging (G1.both, top-1 price)

| src | half | n | wrong rate | flag rate | precision | recall | AUROC | ECE | Brier |
|---|---|---|---|---|---|---|---|---|---|
| gt | odd | 56 | 39.3 | 21.4 | 91.7 | 50.0 | 0.937 | 0.162 | 0.154 |
| gt | all | 122 | 36.1 | 20.5 | 80.0 | 45.5 | 0.896 | 0.099 | 0.148 |

reliability (price) gt odd: n=12 conf 0.32 acc 0.08; n=11 conf 0.72 acc 0.27; n=11 conf 0.88 acc 0.82; n=11 conf 0.96 acc 0.91; n=11 conf 0.99 acc 1.00

reliability (price) gt all: n=25 conf 0.26 acc 0.20; n=25 conf 0.63 acc 0.32; n=24 conf 0.85 acc 0.75; n=24 conf 0.96 acc 0.96; n=24 conf 0.99 acc 1.00
| sam | odd | 56 | 39.3 | 21.4 | 91.7 | 50.0 | 0.932 | 0.137 | 0.132 |
| sam | all | 122 | 35.2 | 20.5 | 80.0 | 46.5 | 0.903 | 0.082 | 0.132 |

reliability (price) sam odd: n=12 conf 0.25 acc 0.08; n=11 conf 0.65 acc 0.27; n=11 conf 0.89 acc 0.82; n=11 conf 0.97 acc 0.91; n=11 conf 0.99 acc 1.00

reliability (price) sam all: n=25 conf 0.25 acc 0.20; n=25 conf 0.59 acc 0.36; n=24 conf 0.86 acc 0.75; n=24 conf 0.97 acc 0.96; n=24 conf 0.99 acc 1.00

## Stopping

- G1.both gt (n=122): price by views 1: 61.5, 2: 63.1, 3: 64.8, 4: 64.8, 5: 63.9; views until top-1 final: mean 1.29 dist {'1': 103, '2': 11, '3': 4, '4': 0, '5': 4}; theta 0.5: 2.34 views, price 63.9, exact 46.7; theta 0.7: 2.98 views, price 63.9, exact 50.8; theta 0.9: 3.90 views, price 63.9, exact 50.8
- G1.both sam (n=122): price by views 1: 62.3, 2: 63.1, 3: 63.9, 4: 64.8, 5: 64.8; views until top-1 final: mean 1.25 dist {'1': 103, '2': 12, '3': 2, '4': 5, '5': 0}; theta 0.5: 2.40 views, price 63.9, exact 52.5; theta 0.7: 2.98 views, price 64.8, exact 54.1; theta 0.9: 3.81 views, price 64.8, exact 54.9
- G1.img gt (n=122): price by views 1: 48.4, 2: 50.8, 3: 51.6, 4: 50.8, 5: 50.8; views until top-1 final: mean 1.39 dist {'1': 98, '2': 12, '3': 4, '4': 5, '5': 3}; theta 0.5: 3.34 views, price 50.8, exact 36.1; theta 0.7: 4.03 views, price 50.8, exact 36.1; theta 0.9: 4.76 views, price 50.8, exact 36.9
- G1.img sam (n=122): price by views 1: 48.4, 2: 50.0, 3: 49.2, 4: 50.0, 5: 50.8; views until top-1 final: mean 1.31 dist {'1': 103, '2': 10, '3': 3, '4': 2, '5': 4}; theta 0.5: 3.29 views, price 50.8, exact 36.9; theta 0.7: 4.04 views, price 50.8, exact 35.2; theta 0.9: 4.80 views, price 50.8, exact 35.2
- G1.vlm gt (n=122): price by views 1: 58.2, 2: 59.0, 3: 59.8, 4: 59.8, 5: 59.0; views until top-1 final: mean 1.09 dist {'1': 117, '2': 2, '3': 1, '4': 1, '5': 1}; theta 0.5: 3.85 views, price 59.0, exact 40.2; theta 0.7: 4.58 views, price 59.0, exact 40.2; theta 0.9: 4.94 views, price 59.0, exact 40.2
- G1.vlm sam (n=122): price by views 1: 57.4, 2: 59.8, 3: 59.8, 4: 59.8, 5: 59.8; views until top-1 final: mean 1.02 dist {'1': 119, '2': 3, '3': 0, '4': 0, '5': 0}; theta 0.5: 3.90 views, price 59.8, exact 43.4; theta 0.7: 4.57 views, price 59.8, exact 43.4; theta 0.9: 4.93 views, price 59.8, exact 43.4
