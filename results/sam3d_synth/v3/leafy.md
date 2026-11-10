# Leafy greens and porous foods in the synthetic eval (nvpilot_v3 val+test, B2 rows)

n = 145 items (true volume > 1 mL, on the container); leafy = 13 (source procedural_leaves or `infer_kind(name) == 'leaf'`; the earlier name-substring list also caught 5-7 nv3d sushi-roll / beef-strip 'salad' items). Train rows for the detector: 752. GT mass here is the CORRECTED mass (section 0).

## Summary (numbers from the tables below)

- GT leaf mass was ~6x too small (solid x bulk density); fixed in synth and patched in all existing nvpilot_v3 gt.json. Leafy mass APE (auto carve x bulk): +475 % median before, 48 % after (signed -48 %: the carve under-measures the envelope); all-items mean APE 90 % -> 50 %.
- Mass APE after the fix: all 37.0 median / 49.8 mean, leafy 48.1 / 48.6, non-leafy 36.2 / 49.9 (auto carve); plane volume is slightly better (leafy 43.0, all 34.8). The mf3d estimate_mass leaf rule is worse on leafy here (70.7, signed -70.7).
- Packing fraction: leafy greens median 0.095 (0.04-0.12 per category), procedural piles/liquids ~1.0, nv3d scans 0.4-0.8, thin sauces/toppings 0.16-0.33.
- Non-GT scan detector is weak (single-feature AUC <= ~0.72, logistic precision/recall ~0.3 on val+test); the name signal (`infer_kind == 'leaf'`) is 1.00/1.00 here. Use the name.
- Headline: mass APE plus envelope-volume APE (leafy 39 % vs 540 % for solid volume); solid-volume APE only for non-porous items.
- bulk_density.csv leafy rows are sensible (lettuce 0.199, mixed greens 0.118, spinach 0.127, kale 0.089; USDA cup weights); no row proposed.

## 0. GT mass bug (fixed)

Procedural leaves are 0.6 mm cloth sheets with `density_g_ml = density_for(name, 'leaves')` (as-served bulk density, air included). The generator stored `mass_g = solid sheet volume x bulk density`, about 1/6 of the physical value. Fixed in `synth/itemstats.py` (`density.bulk_envelope_mass`: leaf stacks get `mass_g = volume_envelope_ml x density`, `mass_source = density_envelope`); kale's generator density 0.20 (unsourced) is now 0.089 (USDA SR 168421, = data/density/bulk_density.csv). Existing nvpilot_v3 gt.json were patched in place by `synth/patch_leaf_mass.py` (backup `gt.json.bak_mass`, log `leafy/patch_leaf_mass.jsonl`): 62 items. On the 13 val+test leaf items median mass went 1.3 g -> 9.7 g (median GT envelope 68 mL). assets.py is not involved: `density_outlier` only covers the nv3d scans (dataset weight scaled by s^3). Toppings and sauces keep solid x density (their GT envelope also counts the dish bowl under a thin layer, so envelope x density would inflate them).

## 1. Mass APE (predicted volume x bulk density from `density_table.lookup(name, infer_kind(name))`)

Volume source: auto carve (`auto1.0_ml`, plane envelope fallback when missing). `plane` = plane envelope (`env_ml`). `mf3d estimate_mass` = the mf3d mass step as shipped (leaf kind: solid-material rule) on the auto-carve volume. Columns are APE vs the GT named in each heading.

### vs corrected GT mass

| subset | n | predictor | median APE % | mean APE % | median signed % | mean signed % | total bias % |
|---|---|---|---|---|---|---|---|
| all | 145 | auto carve x bulk | 37.0 | 49.8 | -32.0 | -16.8 | -18.8 |
| all | 145 | plane x bulk | 34.8 | 56.3 | -22.9 | -4.0 | -12.5 |
| all | 145 | mf3d estimate_mass | 36.8 | 48.0 | -33.6 | -27.3 | -23.1 |
| leafy | 13 | auto carve x bulk | 48.1 | 48.6 | -48.1 | -43.8 | -51.0 |
| leafy | 13 | plane x bulk | 43.0 | 41.8 | -43.0 | -39.4 | -45.3 |
| leafy | 13 | mf3d estimate_mass | 70.7 | 70.7 | -70.7 | -70.7 | -73.4 |
| non-leafy | 132 | auto carve x bulk | 36.2 | 49.9 | -27.4 | -14.1 | -18.4 |
| non-leafy | 132 | plane x bulk | 33.8 | 57.7 | -20.7 | -0.4 | -12.0 |
| non-leafy | 132 | mf3d estimate_mass | 33.3 | 45.7 | -30.6 | -22.9 | -22.4 |

### vs OLD (pre-fix) GT mass, for reference

| subset | n | predictor | median APE % | mean APE % | median signed % | mean signed % | total bias % |
|---|---|---|---|---|---|---|---|
| all | 145 | auto carve x bulk | 39.1 | 90.0 | -24.3 | +31.0 | -17.9 |
| all | 145 | plane x bulk | 39.3 | 101.1 | -17.2 | +48.3 | -11.4 |
| all | 145 | mf3d estimate_mass | 36.1 | 60.4 | -25.9 | -3.0 | -22.1 |
| leafy | 13 | auto carve x bulk | 474.6 | 487.4 | +474.6 | +478.3 | +470.7 |
| leafy | 13 | plane x bulk | 550.2 | 531.2 | +550.2 | +531.2 | +536.4 |
| leafy | 13 | mf3d estimate_mass | 117.1 | 206.1 | +117.1 | +194.3 | +209.1 |
| non-leafy | 132 | auto carve x bulk | 36.2 | 49.9 | -27.4 | -14.1 | -18.4 |
| non-leafy | 132 | plane x bulk | 33.8 | 57.7 | -20.7 | -0.4 | -12.0 |
| non-leafy | 132 | mf3d estimate_mass | 33.3 | 45.7 | -30.6 | -22.9 | -22.4 |

## 4. Volume APE: solid vs envelope target

| subset | n | metric | median APE % | mean APE % | median signed % | mean signed % | total bias % |
|---|---|---|---|---|---|---|---|
| all | 145 | solid vol (auto carve) vs gt_ml | 28.1 | 99.9 | -13.3 | +52.7 | -14.3 |
| all | 145 | envelope vol (auto carve) vs gt_env_ml | 37.6 | 39.2 | -37.6 | -36.6 | -29.1 |
| all | 145 | solid vol (plane) vs gt_ml | 36.8 | 117.9 | -5.1 | +75.0 | -7.2 |
| all | 145 | envelope vol (plane) vs gt_env_ml | 28.2 | 34.7 | -28.2 | -31.3 | -23.1 |
| leafy | 13 | solid vol (auto carve) vs gt_ml | 539.5 | 667.6 | +539.5 | +661.8 | +710.6 |
| leafy | 13 | envelope vol (auto carve) vs gt_env_ml | 39.2 | 38.4 | -39.2 | -34.3 | -34.2 |
| leafy | 13 | solid vol (plane) vs gt_ml | 606.1 | 745.9 | +606.1 | +745.9 | +810.3 |
| leafy | 13 | envelope vol (plane) vs gt_env_ml | 28.0 | 29.8 | -28.0 | -28.1 | -26.2 |
| non-leafy | 132 | solid vol (auto carve) vs gt_ml | 25.7 | 42.6 | -17.4 | -8.7 | -18.5 |
| non-leafy | 132 | envelope vol (auto carve) vs gt_env_ml | 37.6 | 39.3 | -37.6 | -36.9 | -28.8 |
| non-leafy | 132 | solid vol (plane) vs gt_ml | 29.7 | 54.6 | -11.4 | +7.4 | -11.9 |
| non-leafy | 132 | envelope vol (plane) vs gt_env_ml | 28.3 | 35.2 | -28.3 | -31.6 | -22.9 |

## 1b. Bulk density entries for the leafy names (read-only check of data/density/bulk_density.csv)

| name | kind | how | table bulk g/mL | generator g/mL | conf | source |
|---|---|---|---|---|---|---|
| kale | leaf | table:synonym | 0.089 | 0.09 | 0.90 | USDA FoodData Central SR Legacy (2018-04 CSV, food_portion.c |
| lettuce | leaf | table:synonym | 0.199 | 0.15 | 0.90 | USDA FoodData Central SR Legacy (2018-04 CSV, food_portion.c |
| mixed greens | leaf | table:exact | 0.118 | 0.18 | 1.00 | USDA FoodData Central SR Legacy (2018-04 CSV, food_portion.c |
| radicchio | leaf | table:synonym | 0.118 | 0.17 | 0.90 | USDA FoodData Central SR Legacy (2018-04 CSV, food_portion.c |
| spinach (raw) | leaf | table:synonym | 0.127 | 0.15 | 0.90 | USDA FoodData Central SR Legacy (2018-04 CSV, food_portion.c |

## 2. GT packing fraction = solid volume (`volume_ml`) / GT envelope (`volume_envelope_ml`, the height map under the GT top surface to the contact/underside), train+val+test

val+test: leafy median 0.095 (range 0.038-0.183, n=13); non-leafy median 0.93 (p10 0.34, p90 1.12, n=132). Non-leafy items with packing < 0.3: 12.

| category | n | median | p10 | p90 |
|---|---|---|---|---|
| arugula | 2 | 0.06 | 0.02 | 0.10 |
| radicchio | 7 | 0.06 | 0.03 | 0.10 |
| spinach (raw) | 8 | 0.08 | 0.04 | 0.17 |
| lettuce | 16 | 0.09 | 0.06 | 0.16 |
| mixed greens | 14 | 0.10 | 0.04 | 0.16 |
| kale | 5 | 0.12 | 0.06 | 0.14 |
| sour cream | 15 | 0.16 | 0.11 | 0.31 |
| guacamole | 7 | 0.17 | 0.10 | 0.30 |
| tomato sauce | 8 | 0.24 | 0.15 | 0.44 |
| pesto | 8 | 0.24 | 0.17 | 0.58 |
| melted cheese | 11 | 0.26 | 0.22 | 0.41 |
| curry sauce | 6 | 0.28 | 0.23 | 0.44 |
| salsa | 11 | 0.32 | 0.12 | 0.52 |
| gravy | 4 | 0.33 | 0.16 | 0.75 |
| (nv3d) shrimp-salad-roll | 3 | 0.40 | 0.37 | 0.66 |
| granola | 5 | 0.41 | 0.22 | 1.15 |
| (nv3d) rib | 8 | 0.42 | 0.26 | 0.63 |
| (nv3d) steak-piece | 4 | 0.44 | 0.35 | 0.50 |
| (nv3d) lasagna | 3 | 0.46 | 0.42 | 0.59 |
| (nv3d) plain-toast | 3 | 0.47 | 0.31 | 0.72 |
| (nv3d) lamb-shank | 3 | 0.48 | 0.38 | 0.58 |
| (nv3d) salad-beef-strip | 4 | 0.50 | 0.48 | 0.55 |
| (nv3d) steak | 5 | 0.52 | 0.43 | 0.65 |
| (nv3d) nature-valley-granola-bar | 1 | 0.52 | 0.52 | 0.52 |
| (nv3d) costco-salad-sushi-roll-2 | 4 | 0.53 | 0.30 | 0.69 |
| (nv3d) costco-california-sushi-roll-5 | 3 | 0.56 | 0.56 | 0.56 |
| (nv3d) chicken-wing | 20 | 0.56 | 0.37 | 0.69 |
| (nv3d) costco-egg | 1 | 0.57 | 0.57 | 0.57 |
| (nv3d) toast-with-strawberry-jam | 117 | 0.57 | 0.39 | 0.73 |
| (nv3d) half-bread-loaf | 6 | 0.57 | 0.47 | 0.75 |
| (nv3d) costco-shrimp-sushi-roll-1 | 4 | 0.59 | 0.39 | 0.64 |
| (nv3d) costco-shrimp-sushi-roll-3 | 17 | 0.59 | 0.46 | 0.69 |
| (nv3d) chicken-leg | 14 | 0.60 | 0.40 | 0.67 |
| (nv3d) corn | 6 | 0.60 | 0.52 | 0.69 |
| (nv3d) salad-chicken-strip | 10 | 0.60 | 0.44 | 0.77 |
| (nv3d) costco-california-sushi-roll-4 | 5 | 0.60 | 0.59 | 0.76 |
| (nv3d) costco-salad-sushi-roll-3 | 5 | 0.61 | 0.58 | 0.66 |
| (nv3d) near-whole-chicken | 4 | 0.61 | 0.53 | 0.62 |
| (nv3d) costco-california-sushi-roll-2 | 12 | 0.61 | 0.53 | 0.63 |
| (nv3d) costco-california-sushi-roll-1 | 6 | 0.61 | 0.56 | 0.74 |
| (nv3d) crispy-pork-rib | 29 | 0.64 | 0.39 | 0.69 |
| (nv3d) costco-salad-sushi-roll-5 | 11 | 0.64 | 0.60 | 0.74 |
| (nv3d) costco-california-sushi-roll-3 | 6 | 0.65 | 0.54 | 0.74 |
| (nv3d) chocolate-granola-bar | 2 | 0.65 | 0.56 | 0.74 |
| (nv3d) cucumber-piece | 83 | 0.67 | 0.45 | 0.86 |
| (nv3d) costco-salad-sushi-roll-4 | 5 | 0.67 | 0.58 | 0.73 |
| (nv3d) costco-shrimp-sushi-roll-2 | 12 | 0.67 | 0.60 | 0.73 |
| (nv3d) carrot | 4 | 0.67 | 0.60 | 0.74 |
| (nv3d) meatball | 18 | 0.67 | 0.49 | 0.76 |
| (nv3d) costco-shrimp-sushi-roll-4 | 8 | 0.67 | 0.48 | 0.76 |
| (nv3d) half-minced-shrimp | 2 | 0.68 | 0.64 | 0.72 |
| (nv3d) costco-salad-sushi-roll-6 | 4 | 0.68 | 0.61 | 0.74 |
| (nv3d) stack-of-tofu-4pc | 10 | 0.68 | 0.56 | 0.78 |
| mixed vegetables | 2 | 0.71 | 0.41 | 1.00 |
| (nv3d) red-yellow-apple | 2 | 0.75 | 0.74 | 0.75 |
| (nv3d) meatloaf | 23 | 0.75 | 0.63 | 0.93 |
| (nv3d) hamburger | 4 | 0.78 | 0.66 | 0.83 |
| (nv3d) asian-pear | 2 | 0.78 | 0.75 | 0.82 |
| (nv3d) chicken-sandwich | 1 | 0.79 | 0.79 | 0.79 |
| penne in tomato sauce | 4 | 0.98 | 0.38 | 1.03 |
| chicken curry | 6 | 1.01 | 0.91 | 1.05 |
| baked beans | 7 | 1.02 | 0.94 | 1.09 |
| mashed potato | 7 | 1.03 | 0.99 | 1.09 |
| yogurt | 8 | 1.03 | 0.89 | 1.17 |
| black beans | 13 | 1.03 | 0.98 | 1.09 |
| hummus | 23 | 1.03 | 0.99 | 1.09 |
| refried beans | 6 | 1.03 | 0.97 | 1.11 |
| scrambled eggs | 16 | 1.04 | 1.02 | 1.14 |
| chili | 9 | 1.04 | 0.62 | 1.18 |
| lentil stew | 5 | 1.04 | 0.98 | 1.05 |
| brown rice | 11 | 1.05 | 1.03 | 1.09 |
| egg whites | 9 | 1.05 | 1.02 | 1.11 |
| quinoa | 9 | 1.05 | 1.04 | 1.14 |
| mac and cheese | 11 | 1.05 | 1.03 | 1.13 |
| fried rice | 11 | 1.06 | 1.04 | 1.11 |
| corn | 12 | 1.06 | 1.02 | 1.11 |
| dal | 19 | 1.06 | 0.71 | 1.13 |
| green curry | 22 | 1.07 | 0.22 | 1.21 |
| spaghetti | 8 | 1.07 | 1.03 | 1.12 |
| couscous | 14 | 1.07 | 1.05 | 1.14 |
| white rice | 48 | 1.08 | 1.03 | 1.12 |
| oatmeal | 10 | 1.09 | 0.31 | 1.16 |
| risotto | 12 | 1.10 | 1.06 | 1.17 |
| roasted eggplant | 6 | 1.11 | 1.02 | 1.15 |
| polenta | 8 | 1.12 | 1.10 | 1.14 |
| miso soup | 3 | 1.13 | 1.07 | 1.14 |
| congee | 2 | 1.15 | 1.12 | 1.17 |
| cereal with milk | 6 | 1.15 | 1.13 | 1.21 |
| tomato soup | 3 | 1.16 | 1.13 | 1.19 |
| ramen | 3 | 1.17 | 0.63 | 1.17 |
| pumpkin soup | 2 | 1.20 | 1.15 | 1.26 |

## 3. Non-GT porosity detector. Label = item is a procedural leaf stack (GT packing median 0.09; the other packing < 0.3 items are sauces / toppings, not porous) (train 40/741 positive, val+test 10/117).

Single features (threshold maximises F1 on train; AUC oriented):

| feature | train AUC | rule | train F1 | val+test precision | val+test recall | val+test AUC |
|---|---|---|---|---|---|---|
| rough | 0.712 | <= 0.937 | 0.20 | 0.11 | 0.70 | 0.650 |
| ml_spread | 0.645 | <= 0.0328 | 0.16 | 0.09 | 0.70 | 0.587 |
| hstd | 0.668 | <= 4.3 | 0.17 | 0.08 | 0.30 | 0.556 |
| pts_per_cell | 0.601 | <= 11.8 | 0.14 | 0.10 | 0.70 | 0.572 |
| fill | 0.641 | <= 0.391 | 0.17 | 0.07 | 0.10 | 0.458 |
| carve_plane | 0.674 | <= 0.652 | 0.19 | 0.20 | 0.30 | 0.671 |
| occ | 0.715 | <= 0.00526 | 0.21 | 0.14 | 0.30 | 0.717 |
| area_cm2 | 0.666 | >= 45.8 | 0.17 | 0.11 | 0.70 | 0.573 |
| hmean | 0.512 | <= 1.43e+03 | 0.12 | 0.06 | 0.30 | 0.378 |

Logistic regression on all 9 features (standardised, balanced, threshold 0.70 = train-F1 optimum): train AUC 0.845; val+test AUC 0.706, precision 0.21, recall 0.30 (flagged 14, true 10). Coefficients: rough -2.67, ml_spread -0.23, hstd -0.21, pts_per_cell +1.06, fill -0.89, carve_plane -1.12, occ -0.76, area_cm2 +0.12, hmean -0.18.

Name-based signal (`infer_kind(name) == 'leaf'` via the density table): precision 1.00, recall 1.00 on the same val+test items (flagged 10). Name OR scan-logistic: precision 0.48, recall 1.00.

- name-flagged: solid-volume APE with envelope x train-median leaf packing 0.083 on flagged items: median 27.4 / mean 45.7 (unadjusted median 31.0 / mean 107.9).
- scan logistic-flagged: solid-volume APE with envelope x train-median leaf packing 0.083 on flagged items: median 31.5 / mean 87.3 (unadjusted median 31.0 / mean 107.9).
- name OR scan-flagged: solid-volume APE with envelope x train-median leaf packing 0.083 on flagged items: median 30.8 / mean 48.2 (unadjusted median 31.0 / mean 107.9).

