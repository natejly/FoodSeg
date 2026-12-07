# The simulated dataset: how the scans were generated, the sets, the sensor and capture models

Part of the writeup kit (`docs/writeup/README.md`). Written for a reader who has never seen the project. Every number names the committed file it comes from; numbers in the statistics tables (section 10) are written by a script into marked blocks and checked by a test. Internal labels of the project appear once in brackets next to the reader's name.

**Status: skeleton (outline only).** The sections below are filled in steps; a section that still says "to be written" has no content yet.

**What the evidence is.** Everything in this file describes simulated data: renders of scanned food meshes on a plate with a simulated LiDAR depth channel and simulated camera pose drift. Two weighed real scans of two foods exist but are not part of the dataset described here.

## Contents

1. Overview and table of all sets
2. Assets: food meshes, plates, tables, lighting
3. Scene composition
4. Physics and rendering
5. Capture protocols
6. Sensor simulation
7. Ground truth
8. Quality gates
9. The sets, one by one
10. Dataset statistics (generated tables)
11. Compute
12. What the simulation does not contain
13. Reproduce
14. Open questions and what is not recorded

## 1. Overview and table of all sets

To be written.

## 2. Assets: food meshes, plates, tables, lighting

To be written.

## 3. Scene composition

To be written.

## 4. Physics and rendering

To be written.

## 5. Capture protocols

To be written.

## 6. Sensor simulation

To be written.

## 7. Ground truth

To be written.

## 8. Quality gates

To be written.

## 9. The sets, one by one

To be written.

## 10. Dataset statistics (generated tables)

The tables of this section are written by `pipeline/tools/writeup_dataset_stats.py` from committed files and compared with this text by `pipeline/tests/test_writeup_dataset.py`; each is also stored as `docs/writeup/tables/dataset_<name>.csv` and `.tex`. Nothing in the blocks is typed by hand.

<!-- DSTATS-sets:begin (written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand) -->

**Table 10.1. The sets: scenes, scored items, items per plate, recipe, families, categories**

| set | role | scenes | scored items | items per plate, median | min | max | scenes recipe v1 | scenes recipe v2 | families | categories |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Older development plates [D] | development | 21 | 66 | 3.0 | 2 | 5 | 21 | 0 | 22 | 25 |
| Validation plates [C] | development | 95 | 381 | 4.0 | 2 | 7 | 50 | 45 | 5 | 6 |
| Train development plates [B] | development | 118 | 397 | 3.0 | 2 | 6 | 57 | 61 | 29 | 30 |
| First sealed set [A, CONFIRM-1] | sealed test, scored once; development since | 285 | 1209 | 4.0 | 2 | 7 | 142 | 143 | 27 | 33 |
|   of which the 11 held-out families [HOLD] (scenes with at least one such item; counts only) | never used to fit or select | 243 | 514 | n/r | n/r | n/r | n/r | n/r | 11 | 12 |
| Second sealed set [CONFIRM-2], primary list | sealed, not scored | 200 | 829 | 4.0 | 2 | 7 | 99 | 101 | 27 | n/r |
| Single-food set, development objects [EASY-single DEV] | development | 51 | 51 | 1.0 | 1 | 1 | n/r | n/r | n/r | 22 |
| Single-food set, held-out objects [EASY-single TEST] | held out | 28 | 28 | 1.0 | 1 | 1 | n/r | n/r | n/r | 11 |

Scored items = ground-truth items with volume above 1 mL that stayed on the plate (`docs/CONFIRM_PREREG.md` M0), counted over the cells of the set (a cell in which the pipeline found no row for an item has one row fewer; the union is the published count: 1209 items for the first sealed set). Rows D, C, B, A and the HOLD row come from `results/fullplates/stage3/rows_slim3.csv.gz`. The second sealed set row is the primary list of 200 plates: scenes counted from the list file, items per plate computed from the counts of items per scene in section 4.1 of `docs/CONFIRM2_CAPTURE.md` (the items equal the 829 stated there); its categories are not recorded in the counts. The recipe columns are the recipe of the scene (v1 or v2, section 3 of this document); the single-food scenes use the pose-drift flags of recipe v2 only (`docs/MF3D_SINGLE.md` 0.7). Single-food rows: the category-level split `results/voldial/easy_split_v2.tsv` after the re-draw of 2026-12-05 (the earlier object-level split of `docs/MF3D_SINGLE.md` 0.6 is in section 9 of this document).

Sources (path and last commit of each file): `results/fullplates/stage3/rows_slim3.csv.gz` (`4da10e8d`); `results/frozen2/hold_families.txt` (`4b9329bd`); `results/confirm2cap/lists/confirm2_plates_primary.txt` (`e7c2eebc`); `docs/CONFIRM2_CAPTURE.md` (`e7c2eebc`); `results/voldial/easy_split_v2.tsv` (`7fa7f1a1`). `n/r` = not recorded in a committed file.

<!-- DSTATS-sets:end -->

<!-- DSTATS-bands:begin (written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand) -->

**Table 10.2. Share of scored items per true-volume band (mL), by set**

| set | items | below 10 | 10 to 20 | 20 to 40 | 40 to 80 | 80 and above | n below 10 | n 10 to 20 | n 20 to 40 | n 40 to 80 | n 80 and above |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Older development plates [D] | 66 | 0.0 % | 6.1 % | 42.4 % | 25.8 % | 25.8 % | 0 | 4 | 28 | 17 | 17 |
| Validation plates [C] | 381 | 0.0 % | 12.1 % | 52.8 % | 18.4 % | 16.8 % | 0 | 46 | 201 | 70 | 64 |
| Train development plates [B] | 397 | 2.3 % | 13.1 % | 22.4 % | 29.7 % | 32.5 % | 9 | 52 | 89 | 118 | 129 |
| First sealed set [A], all items | 1209 | 25.6 % | 27.8 % | 19.4 % | 12.1 % | 15.1 % | 310 | 336 | 234 | 146 | 183 |
|   outside the 11 held-out families | 695 | 11.4 % | 39.3 % | 18.8 % | 12.7 % | 17.8 % | 79 | 273 | 131 | 88 | 124 |
|   inside the 11 held-out families [HOLD] (bands only) | 514 | 44.9 % | 12.3 % | 20.0 % | 11.3 % | 11.5 % | 231 | 63 | 103 | 58 | 59 |
| Second sealed set [CONFIRM-2] | n/r | n/r | n/r | n/r | n/r | n/r | n/r | n/r | n/r | n/r | n/r |
| Single-food set, development objects | 51 | 11.8 % | 7.8 % | 17.6 % | 13.7 % | 49.0 % | 6 | 4 | 9 | 7 | 25 |
| Single-food set, held-out objects (bands only) | 28 | 0.0 % | 14.3 % | 14.3 % | 35.7 % | 35.7 % | 0 | 4 | 4 | 10 | 10 |

True volume = the volume of the item's mesh at its serving scale (`volume_ml` of the scan's ground truth, section 7 of this document). Bands are half-open: a volume of exactly 10 mL is in `10 to 20`. The second sealed set is not tabulated: its per-item volumes are per-scene content of a sealed set and are not read for this kit. The held-out families of the first sealed set and the held-out single-food objects are shown as counts and bands only; no estimate or error is computed on them.

Sources (path and last commit of each file): `results/fullplates/stage3/rows_slim3.csv.gz` (`4da10e8d`); `results/voldial/easy_split_v2.tsv` (`7fa7f1a1`); `results/mf3d/easy_objects.tsv` (`6c136079`). `n/r` = not recorded in a committed file.

<!-- DSTATS-bands:end -->

<!-- DSTATS-convexity:begin (written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand) -->

**Table 10.3. Convex and concave items, where recorded**

| set | items | convex | concave | convex share | median convexity |
|---|---:|---:|---:|---:|---:|
| Older development plates [D] | 66 | n/r | n/r | n/r | n/r |
| Validation plates [C] | 381 | 315 | 66 | 82.7 % | 0.92 |
| Train development plates [B] | 397 | n/r | n/r | n/r | n/r |
| First sealed set [A] | 1209 | 271 | 938 | 22.4 % | 0.70 |
| Second sealed set [CONFIRM-2] | n/r | n/r | n/r | n/r | n/r |
| Single-food sets | n/r | n/r | n/r | n/r | n/r |

Convexity = true volume divided by the volume of the convex hull of the item's ground-truth surface samples; an item is convex when the ratio is at least 0.8411, the median of the 66 older development plate items (`docs/CONFIRM_PREREG.md` M8, which also states that this cut is the median of those 66 items, so the older development plates are half convex by construction and no share is listed for them). The smallest convexity among the convex items of the first sealed set is 0.8417. Convexity is stored in the per-item rows of the first sealed set and of the validation plates only.

Sources (path and last commit of each file): `results/confirm/main/rows_items.csv` (`8e9187b6`); `results/frozen/val/rows_items.csv` (`a8683386`). `n/r` = not recorded in a committed file.

<!-- DSTATS-convexity:end -->

<!-- DSTATS-families:begin (written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand) -->

**Table 10.4. Families, fresh families, meshes of the older pool, mass flags**

| set | families | categories | fresh families | items in fresh families | share | items with a mesh of the old 51-mesh pool | items with a suspect mass |
|---|---:|---:|---:|---:|---:|---:|---:|
| Older development plates [D] | 22 | 25 | n/r | n/r | n/r | n/r | n/r |
| Validation plates [C] | 5 | 6 | 0 | 0 | 0.0 % | 86 | 46 |
| Train development plates [B] | 29 | 30 | 1 | 4 | 1.0 % | 65 | 91 |
| First sealed set [A] | 27 | 33 | 21 | 952 | 78.7 % | 71 | 320 |
| Second sealed set [CONFIRM-2], primary list | 27 | n/r | 21 | 654 | 78.9 % | n/r | n/r |

A family is a food category with near-identical categories merged (for example `Green_Bean+Green_beans`); it is the unit of the mesh split. A family is fresh when no mesh of it was in the old 51-mesh pool (`docs/POOL_WIDENING.md` section 9). A suspect mass is a sheet weight that is out of line with its category or with the sheet's own energy values (`mass_suspect`; fine for volume, not for calorie truth, `docs/POOL_WIDENING.md` section 5). For the second sealed set the fresh families and their item counts are read from the family table of section 4.1 of `docs/CONFIRM2_CAPTURE.md`. Sets C, A and B: per-item files named below; set D has no such columns in a committed file.

Sources (path and last commit of each file): `results/confirm/main/rows_items.csv` (`8e9187b6`); `results/frozen/val/rows_items.csv` (`a8683386`); `results/traindev/capture/item_table.tsv` (`77801ebf`); `results/fullplates/stage3/rows_slim3.csv.gz` (`4da10e8d`); `docs/CONFIRM2_CAPTURE.md` (`e7c2eebc`). `n/r` = not recorded in a committed file.

<!-- DSTATS-families:end -->

<!-- DSTATS-overlap:begin (written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand) -->

**Table 10.5. Families in common between the plate sets (the diagonal is the number of families of the set)**

| set | Older development [D] | Validation [C] | Train development [B] | First sealed [A] | Second sealed [CONFIRM-2] |
|---|---:|---:|---:|---:|---:|
| Older development [D] | 22 | 4 | 13 | 5 | 5 |
| Validation [C] | 4 | 5 | 0 | 0 | 0 |
| Train development [B] | 13 | 0 | 29 | 0 | 0 |
| First sealed [A] | 5 | 0 | 0 | 27 | 27 |
| Second sealed [CONFIRM-2] | 5 | 0 | 0 | 27 | 27 |

Read from the family names of the rows (sets D, C, B, A) and from the family table of section 4.1 of `docs/CONFIRM2_CAPTURE.md` (second sealed set, primary list). The second sealed set draws from the same held-out meshes and families as the first (`docs/CONFIRM2_CAPTURE.md` section 1.1: the asset file is a byte copy). The older development plates predate the split and mix meshes of all three groups.

Sources (path and last commit of each file): `results/fullplates/stage3/rows_slim3.csv.gz` (`4da10e8d`); `docs/CONFIRM2_CAPTURE.md` (`e7c2eebc`). `n/r` = not recorded in a committed file.

<!-- DSTATS-overlap:end -->

<!-- DSTATS-pools:begin (written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand) -->

**Table 10.6. The widened mesh pool (pool v2) and its split by family**

| split | meshes | usable | usable, down-ranked | categories | families | origin: old pool | origin: extra closed meshes | origin: repaired open meshes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| train | 176 | 122 | 54 | 35 | 34 | 33 | 65 | 78 |
| validation | 34 | 24 | 10 | 7 | 6 | 7 | 11 | 16 |
| held-out (first and second sealed set) | 135 | 111 | 24 | 33 | 27 | 11 | 44 | 80 |
| all | 345 | 257 | 88 | 75 | 67 | 51 | 120 | 174 |

Revised split (`revision` field of the file: 14 fresh families moved to held-out before any scene was generated, 2026-12-03). `usable, down-ranked` meshes are served by the generator but flagged (dull, dark, oversized, tiny or large); `origin`: `v1` = a mesh of the old 51-mesh pool, `v2_extra33` = extra closed meshes (the 33 + 114 of `docs/POOL_WIDENING.md` section 2, as accepted), `v2_repaired` = open meshes closed by repair (`docs/POOL_WIDENING.md` section 3). The category count of the row `all` counts distinct names and the family count is the sum of the three splits.

Sources (path and last commit of each file): `results/poolwide/v2/SPLIT_v2.json` (`b8724122`). `n/r` = not recorded in a committed file.

<!-- DSTATS-pools:end -->

<!-- DSTATS-single:begin (written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand) -->

**Table 10.7. The single-food set: objects (one scene each) by split**

| split | scenes | categories | MetaFood3D objects | open-licence objects | MetaFood3D objects used as an item in an earlier plate set | with a suspect mass | median volume (mL) |
|---|---:|---:|---:|---:|---:|---:|---:|
| development | 51 | 22 | 46 | 5 | 38 | 9 | 72.8 |
| held-out | 28 | 11 | 27 | 1 | 26 | 9 | 55.9 |
| all | 79 | 33 | 73 | 6 | 64 | 18 | 66.7 |

One object alone on a plate per scene, serving scale 1.0 (`docs/MF3D_SINGLE.md` 0.4). The split is by category (`results/voldial/easy_split_v2.tsv`). An earlier plate set here means the older development plates, the validation plates, the train development plan or the first sealed set (`in_dev21`, `in_val95`, `in_train150_plan`, `in_sealed285`). Open-licence objects carry a volume truth only (mass from a default density, no energy value): they are excluded from mass and calorie numbers (`docs/MF3D_SINGLE.md` 0.4).

Sources (path and last commit of each file): `results/voldial/easy_split_v2.tsv` (`7fa7f1a1`); `results/mf3d/easy_objects.tsv` (`6c136079`). `n/r` = not recorded in a committed file.

<!-- DSTATS-single:end -->

<!-- DSTATS-confirm2:begin (written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand) -->

**Table 10.8. Second sealed set: capture acceptance (counts only)**

| stage | scenes (document) | scenes (ids in the list file) |
|---|---:|---:|
| accepted plate scenes (the stock capture passes) | 273 | n/r |
| stock capture and capture 1 pass | 261 | 261 |
| repeat 2 passes | 261 | 261 |
| repeat 3 passes | 265 | 265 |
| all four captures pass | 253 | 253 |
| primary list (the first 200 in queue order) | 200 | 200 |
| spare (all four pass, after the first 200) | 53 | 53 |

Document column: the acceptance table of section 4.1 of `docs/CONFIRM2_CAPTURE.md`. List column: ids counted in the committed list files; the two agree where both exist. The set has not been scored; no per-scene content, scan or estimate was read for this table.

Sources (path and last commit of each file): `docs/CONFIRM2_CAPTURE.md` (`e7c2eebc`); `results/confirm2cap/lists/confirm2_plates_all4.txt` (`e7c2eebc`); `results/confirm2cap/lists/confirm2_plates_primary.txt` (`e7c2eebc`); `results/confirm2cap/lists/confirm2_t2_both.txt` (`e7c2eebc`); `results/confirm2cap/lists/confirm2_rep2_ok.txt` (`e7c2eebc`); `results/confirm2cap/lists/confirm2_rep3_ok.txt` (`e7c2eebc`). `n/r` = not recorded in a committed file.

<!-- DSTATS-confirm2:end -->

<!-- DSTATS-confirm2groups:begin (written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand) -->

**Table 10.9. Second sealed set: scenes by recipe, layout, stratum and items per plate (counts only)**

| group | accepted | all four captures pass | pass rate | primary list | spare |
|---|---:|---:|---:|---:|---:|
| recipe v1 | 136 | 126 | 92.6 % | 99 | 27 |
| recipe v2 | 137 | 127 | 92.7 % | 101 | 26 |
| layout crowded | 205 | 188 | 91.7 % | 148 | 40 |
| layout sparse | 68 | 65 | 95.6 % | 52 | 13 |
| stratum mixed | 69 | 64 | 92.8 % | 51 | 13 |
| stratum sparse | 68 | 65 | 95.6 % | 52 | 13 |
| stratum lookalike | 68 | 62 | 91.2 % | 50 | 12 |
| stratum duplicates | 68 | 62 | 91.2 % | 47 | 15 |
| items per scene 2 | 22 | 21 | 95.5 % | 17 | 4 |
| items per scene 3 | 83 | 76 | 91.6 % | 54 | 22 |
| items per scene 4 | 68 | 63 | 92.6 % | 54 | 9 |
| items per scene 5 | 51 | 47 | 92.2 % | 39 | 8 |
| items per scene 6 | 41 | 38 | 92.7 % | 30 | 8 |
| items per scene 7 | 8 | 8 | 100.0 % | 6 | 2 |
| all | 273 | 253 | 92.7 % | 200 | 53 |

From the table of section 4.1 of `docs/CONFIRM2_CAPTURE.md` (the percentages are computed from its counts). Recipe, layout and stratum are explained in section 3 of this document.

Sources (path and last commit of each file): `docs/CONFIRM2_CAPTURE.md` (`e7c2eebc`). `n/r` = not recorded in a committed file.

<!-- DSTATS-confirm2groups:end -->

## 11. Compute

To be written.

## 12. What the simulation does not contain

To be written.

## 13. Reproduce

To be written.

## 14. Open questions and what is not recorded

To be written.
