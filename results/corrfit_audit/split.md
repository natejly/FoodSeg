# corraudit C: split integrity

## Disjointness in results/corrfit/main_items.csv

| split | items | scenes | categories | families | meshes | names |
|---|---|---|---|---|---|---|
| test | 339 | 125 | 9 | 6 | 11 | 9 |
| train | 863 | 298 | 21 | 21 | 22 | 21 |
| val | 383 | 127 | 6 | 5 | 6 | 6 |

Shared values between splits (empty = disjoint): category train&val: 0, train&test: 0, val&test: 0; family train&val: 0, train&test: 0, val&test: 0; mesh train&val: 0, train&test: 0, val&test: 0; name train&val: 0, train&test: 0, val&test: 0; scene train&val: 0, train&test: 0, val&test: 0
Rows whose scene split equals the owned mesh's SPLIT.json split: 1585 of 1585.
Scene-id prefix by split: {"test": {"s91": 0, "s92": 0, "s93": 223, "s95": 0, "s96": 0, "s97": 116}, "train": {"s91": 537, "s92": 0, "s93": 0, "s95": 326, "s96": 0, "s97": 0}, "val": {"s91": 0, "s92": 249, "s93": 0, "s95": 0, "s96": 134, "s97": 0}}

## Held-out composition

| family | category | mesh | n |
|---|---|---|---|
| Avocado | Avocado | metafood3d_Avocado_avocado_3 | 15 |
| Chicken_Nugget | Chicken_Nugget | metafood3d_Chicken_Nugget_nugget_1 | 56 |
| Chicken_Nugget | Chicken_Nugget | metafood3d_Chicken_Nugget_nugget_2 | 49 |
| Chicken_Nugget | Chicken_breast | metafood3d_Chicken_breast_breast_1 | 4 |
| Chicken_Nugget | Chicken_tender | metafood3d_Chicken_tender_tender_2 | 25 |
| Chicken_Nugget | Chicken_wings | metafood3d_Chicken_wings_wings_1 | 16 |
| Gyoza | Gyoza | metafood3d_Gyoza_new_gyoza_3 | 53 |
| Gyoza | Gyoza | metafood3d_Gyoza_new_gyoza_4 | 81 |
| Peach | Peach | metafood3d_Peach_new_peach_3 | 17 |
| Pork_Chop | Pork_Chop | metafood3d_Pork_Chop_pork_chop_2 | 1 |
| Quickbread | Quickbread | metafood3d_Quickbread_quickbread_2 | 22 |

Item share by family: Chicken_Nugget 44 %, Gyoza 40 %, Quickbread 6 %, Peach 5 %, Avocado 4 %, Pork_Chop 0 %
Effective number of families (1 / sum of squared item shares): 2.77; categories: 3.72

True volume within a mesh (meshes with >= 5 items, n = 29): CV min 0.056, median 0.086, max 0.098; all items 17.5 to 266.4 mL. Items of one mesh are near-replicates of one object.

## SPLIT.json

Rule: category (families merged) stratified by shape kind, ~70/15/15; held-out = 'test'; seed 20261256.
Category overlap between splits: {"train&val": [], "train&test": [], "val&test": []}
Merged families straddling splits: none (families: [['Chicken_Nugget', 'Chicken_breast', 'Chicken_tender', 'Chicken_wings'], ['Tomato', 'Tomato_slice'], ['Baked_Potato', 'Sweet Potato']]).
Two local SPLIT.json copies agree on every mesh id / split / shape kind: True.
Rows whose `kind` equals SPLIT.json shape_kind of the owned mesh: 1585 of 1585 (kind is generator metadata, not a pipeline output).

## Near-duplicate meshes (generator assets.jsonl: volume, extent, face count)

Exact duplicates by (face count, volume) among the 39 meshes used: [{'mesh': 'metafood3d_Chicken_Nugget_nugget_1', 'split': 'test', 'n_faces': 149328, 'volume_ml': 22.52415093890564}, {'mesh': 'metafood3d_Chicken_Nugget_nugget_2', 'split': 'test', 'n_faces': 149328, 'volume_ml': 22.52415166383832}]; duplicate file paths: none.
Nearest train/val mesh of each held-out mesh in standardised (log volume, extent ratios, log largest extent) space; median nearest-neighbour distance between different categories of the same split = 1.00:

| heldout_mesh | nearest_trainval_mesh | dist | vol_ml | nn_vol_ml | extent_mm | nn_extent_mm |
|---|---|---|---|---|---|---|
| metafood3d_Peach_new_peach_3 | metafood3d_Apple_apple_2 | 0.35 | 193.10 | 234.01 | [78, 72, 71] | [78, 77, 73] |
| metafood3d_Chicken_wings_wings_1 | metafood3d_Tomato_new_tomato_1 | 0.66 | 81.42 | 87.96 | [74, 73, 61] | [63, 54, 54] |
| metafood3d_Chicken_breast_breast_1 | metafood3d_Pie_new_pie_1 | 0.74 | 116.27 | 130.42 | [120, 100, 32] | [104, 104, 30] |
| metafood3d_Avocado_avocado_3 | metafood3d_Cauliflower_new_cauliflower_3 | 0.82 | 83.42 | 79.19 | [87, 70, 37] | [79, 59, 50] |
| metafood3d_Chicken_Nugget_nugget_2 | metafood3d_Tofu_new_tofu_3 | 1.00 | 22.52 | 20.48 | [58, 37, 21] | [71, 42, 17] |
| metafood3d_Chicken_Nugget_nugget_1 | metafood3d_Tofu_new_tofu_3 | 1.04 | 22.52 | 20.48 | [58, 37, 21] | [71, 42, 17] |
| metafood3d_Quickbread_quickbread_2 | metafood3d_Cake_cake_4 | 1.10 | 106.25 | 148.35 | [88, 46, 34] | [116, 61, 61] |
| metafood3d_Pork_Chop_pork_chop_2 | metafood3d_Croissant_croissant_3 | 1.10 | 187.05 | 176.57 | [133, 94, 28] | [136, 76, 45] |
| metafood3d_Gyoza_new_gyoza_4 | metafood3d_Tofu_new_tofu_3 | 1.44 | 20.45 | 20.48 | [75, 36, 35] | [71, 42, 17] |
| metafood3d_Chicken_tender_tender_2 | metafood3d_Sausages_new_sausage_1 | 1.49 | 45.85 | 90.15 | [110, 41, 29] | [148, 44, 33] |
| metafood3d_Gyoza_new_gyoza_3 | metafood3d_Tofu_new_tofu_3 | 1.50 | 31.13 | 20.48 | [82, 39, 35] | [71, 42, 17] |

Shape descriptors only (the OBJ files are on the cluster): this rules out identical files and gross size/aspect twins, not geometric near-copies.

## Item drops

Scenes ok 550 of 550; n_items_kept 1585, n_scored_rows 1585, n_gt_items 1585, n_gt_scored 1585, n_unmatched 0, n_orphans 0, n_dropped 0
Every GT item of every accepted scene is a scored, matched row (GT masks, identity matching): no item is dropped by the pipeline or by a GT-dependent filter other than the 1 mL floor (which removed none).

## Local manifest sample (partial copy, fetched 2026-12-03 00:31; the run used the full cluster manifest)

192 rows: 176 accepted, 16 rejected. Accepted scenes present in the table: 176; manifest item count != table GT item count: none.
Reject reasons (generator QA, before any volume run): ["B1_item_item_depth", "B1_item_item_overlap"]; ["B1_item_item_depth"]

