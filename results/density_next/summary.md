# density_next summary (DEVELOPMENT: a further read of the validation rows after S18)

Identity gate: chain's own median per-plate error 26.2865367619 vs 26.2865367619, |diff| = 1.069e-11 (tolerance 1e-06): PASS; 55 plates.
Files equal to the gates' sha256: {'priced_loo_R0.csv': True, 'priced_v2_R0.csv': True, 'items.csv': True}

Median per-plate calorie error, % [95 % scene-bootstrap interval], B = 10000, 55 plates; difference = median(arm) - median(CHAIN), paired.

| arm | median % [95 % CI] | mean % | difference to CHAIN, points [95 % CI] |
|---|---|---|---|
| CHAIN | 26.29 [22.68, 32.43] | 30.36 | - |
| D-plane | 26.29 [23.43, 35.48] | 30.29 | +0.00 [-4.53, +4.76] (includes 0) |
| D-row | 25.81 [21.30, 32.40] | 29.84 | -0.48 [-4.53, +1.76] (includes 0) |
| D-dens | 22.54 [11.60, 26.28] | 22.11 | -3.74 [-15.88, +1.23] (includes 0) |

Found items on these plates: 226; shipped rule 135 (59.7 %); table row 91 (40.3 %); other rule 0.
True category vs other row: not visible in the item/priced files (the rule names the row used, the true category is in the id table, not read here); share row vs shipped rule only.
Plane and shipped rule: 31 items (plane items: 63); rescaled by D-plane: 31.
D-row changed 91 items; D-dens changed 226 items.
