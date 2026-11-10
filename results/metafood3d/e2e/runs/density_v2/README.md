# density_v2: cutting the density error floor (MF3D, CPU re-score of saved outputs)

Split: categories (bowl pooled) sorted alphabetically, even index = dev (52 cats), odd = held-out (52 cats); non-bowl objects only (dev 139, held-out 151).
Everything chosen or fitted used dev only. No MF3D density is stored in the table. Script: `pipeline/eval/mf3d_density_v2.py`
(`before.json/.md`, `after.json/.md` here). Oracle-volume density APE = |mass(true mesh volume, name) / weight - 1| (the sheet volume equals the mesh volume).
Floor = APE of the median d_true of the *other* objects of the same category (leave-one-object-out, categories with n >= 2): what a per-category oracle density gets on an unseen object.

## Decomposition (dev, oracle volume, oracle name, before the edit)

Median / mean APE: all dev 20.4 / 31.9; floor 14.6 / 29.4 (held-out: current 15.9 / 23.5, floor 8.1 / 24.3).
Each object's APE is split into its floor part (within-category spread) and the excess over it; "share" = share of the summed excess.

| bucket | objects (cats) | APE med / mean | floor part med / mean | share of excess |
|---|---|---|---|---|
| lookup miss: wrong / proxy row, kind-median fallback (18 hand-listed cats, list in the script) | 52 (18) | 33.5 / 36.3 | 18.6 / 23.9 | 64 % |
| correct food, uncited author-estimate row (bakery, bacon, pizza, shrimp, steak, chicken ...) | 39 (13) | 14.6 / 42.2 | 20.0 / 51.5 | 17 % |
| correct food, cited cup/volume row (USDA SR) | 46 (16) | 11.7 / 16.9 | 5.8 / 16.8 | 19 % |

- Lookup misses dominate (64 % of the excess): doughnut / pie / waffle / pancake / quesadilla / french toast hit the cornbread proxy, every sandwich the pita row, tomato slice / corn stick / mac / gyoza the kind
  median (0.61), nachos (a composite dish) the bare tortilla-chip row (0.11 g/mL vs 0.76 true), pork rib and cereal bars proxies, mixed pasta dishes plain spaghetti, cooked cabbage the raw-leaf row (leaf rule, 0.07 g/mL).
- Wrong table values (uncited estimates) 17 %; envelope-vs-mesh convention is not a stable factor: the median d_true / d_used by kind is pile 1.28 (dev) vs 1.03 (held-out), pieces 0.98 vs 1.14, solid 0.94 vs 1.02, single 0.97 vs 1.00,
  puree 1.11 vs 1.03. A global kind scalar fitted on dev therefore does not transfer (pile 1.27 / pieces 0.96 tried: held-out medians -0.3 points, held-out means +2 to +4 points; NOT shipped).
  USDA cup rows are real heaps' bulk density within noise on average (single, puree, cited rows ~12 % median APE, of which about half is the within-category floor).
- Irreducible within-category spread: floor 14.6 / 29.4 dev, 8.1 / 24.3 held-out. The held-out mean is already near the floor (23.8 vs 24.3 after): it is dominated by sheet-noise objects
  and categories with mixed contents (the density audit flagged 19 noisy objects). The median still has room (14.5 vs 8.1).

## Change (principled, cited; details in data/density/sources.md "density_v2 edits")
- Same-food rows / synonyms: cooked cabbage row (USDA SR 169976, 0.634) with bare "cabbage" mapped to it, nachos and pasta mixed dish as their own rows (INFOODS 0.60 / 0.675), tomato slice, mac, gyoza and dumplings-class, pork rib, corn stick synonyms.
- Values: cornbread 0.50 -> 0.433 and cake 0.50 -> 0.415 (FAO/INFOODS Density DB v2.0, Stumbo & Weiss 2011).
- BULK_KIND_SCALE unchanged (`solid` 0.87). Code: no change to density_table.py.

## Before / after, median / mean APE %

| metric | dev before | dev after | held-out before | held-out after |
|---|---|---|---|---|
| oracle volume, oracle name | 20.4 / 31.9 | 16.9 / 28.9 | 15.9 / 23.5 | **14.5 / 23.8** |
| oracle volume, predicted name (top item of naming_v2 crop_vote B) | 27.5 / 37.6 | 25.5 / 35.6 | 18.0 / 27.2 | **16.9 / 27.4** |
| pipeline A, oracle name, carved volume (integrated_v1 auto orbit) | 25.3 / 40.7 | 26.5 / 40.1 | 19.5 / 33.5 | **19.1 / 33.7** |
| pipeline B, predicted names (naming_v2 crop_vote, auto orbit) | 27.3 / 40.4 | 27.3 / 40.0 | 23.1 / 31.4 | **22.2 / 31.6** |
| floor (per-category oracle density, LOO) | 14.6 / 29.4 | | 8.1 / 24.3 | |

Held-out medians improve in all four rows; held-out means are flat (+0.3 / +0.2 on two rows, within noise). Dev pipeline A gets worse by 1.2 points (median), because some corrected rows (corn stick, quesadilla, pie, mac)
are semantically right but numerically farther from MF3D truth, and the earlier same-food-but-low density values had been compensating the carved-volume bias; that is accepted rather than tuned away.
B reproduces the saved masses for 285 / 289 objects with the working-tree code (4 rows differ from earlier table state); A reproduces 290 / 290 (`--check`).

## Real scans (auto volumes of integrated_v1, rescored with the new table: unchanged, kiwi and sweet potato use the `single` material rule and their rows were not touched)
| scan | kiwi (GT 95 g) | sweet potato (GT 270 g) |
|---|---|---|
| 20261017_212836_scan | 90.5 g (-4.7 %) | 305.8 g (+13.3 %) |
| 20261017_213105_scan | 93.7 g (-1.4 %) | 282.9 g (+4.8 %) |

Nutrition5k sanity check not done (no per-ingredient mass table used here).

## Files changed
- `data/density/bulk_density.csv` (cornbread, cake values; 3 new rows: cabbage cooked, nachos, pasta mixed dish; synonyms on tomato chopped, macaroni and cheese, burrito, steak beef, cabbage shredded, tortilla chips, spaghetti cooked)
- `data/density/sources.md` (density_v2 section)
- `pipeline/eval/mf3d_density_v2.py` (new: decomposition + before/after harness)
- `pipeline/tests/test_density_table.py` (+1 test `test_density_v2_lookups`)
- `results/metafood3d/e2e/runs/density_v2/` (this README, before/after json + md)
Not touched: density_table.py, nutrition.py, volume.py, labels.py, naming.py.
