# Widening the scanned-mesh pool (poolwide)

Built 2026-12-03 (Bouchet, CPU only except one 6-scene GPU smoke test). `P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36`, `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`.
Nothing in `pipeline/foodscan/`, `$P/nightgen`, `SPLIT.json`, `$P/mf3dplate` or any deployed generator code was changed. Everything new is additive: `pipeline/eval/poolwide_*.py`,
`pipeline/tests/test_poolwide_*.py`, `scripts/bouchet/poolwide_*`, `results/poolwide/`. Meshes stay on scratch (purged after 30 days, see section 8).

## 0. Result in numbers

| | before (nightgen v1) | after (pool v2) |
|---|---|---|
| usable meshes (incl. down-ranked) | 51 (35 + 16 down-ranked) | **345** (257 + 88 down-ranked) |
| categories | 48 | **75** |
| train | 33 meshes / 32 categories | 216 / 45 |
| val | 7 / 7 | 47 / 11 |
| held-out (test) | 11 / 9 (5 chicken categories, 45 % chicken meshes) | 82 / 19 (5 chicken categories = 26 %, 28 meshes = 34 %; chicken is 1 of 13 split units) |
| `volume_source` | 51 `mesh_weld` | 171 `mesh_weld`, 174 `mesh_repaired_meshfix` |

Origin of the 345: 51 v1 + 120 of the 147 extra closed meshes (27 rejected on preview) + 174 of the 203 repaired open meshes (27 rejected on preview, 2 whose closure was not accepted).
Down-ranked meshes (dull, dark, oversized, tiny, large) are served but flagged `status: usable_downranked`, so a consumer can drop them (`pool_v2.json`).

Three findings that change the picture:

1. **The archive has 637 objects in 108 categories, not 299.** `3D_Mesh.tar.gz` and the sheet (637 rows) agree. The earlier selection (`mf3dplate_select_extract.py`) read the e2e orbit
   `gt.json` files, which exist for only 299 objects (104 categories). 338 objects were never looked at. 154 of them are watertight and 114 pass every candidate filter.
2. **The "173 non-watertight" objects are not hard to repair.** Under the weld rule 355 of the 637 are open (173 inside the 299). The open meshes are nearly closed: median 21 open boundary edges,
   closure adds a median 0.0 % volume (p90 0.04 %, max 1.9 %). 229 are repair candidates and 203 pass the acceptance rule below.
3. **Sheet volumes are largely derived from the mesh** (259 of the 282 closed meshes agree with the sheet to < 0.1 %), so "volume agrees with the sheet" validates reproduction of the authors'
   closed volume, not independent truth (section 5).

## 1. Inventory of all 637 objects (`poolwide_inventory.py`)

Inputs: `census.jsonl` (weld / closedness / volume / extent of every `.obj`, from `poolwide_census.py` on the cluster), the sheet, the orbit `gt.json` (cross-check only), `selection.json`,
`asset_rejects.json`, `SPLIT.json`, collision caches (`$S/nightgen/collision` and `$S/mf3dplate/collision`: all 56 v1 meshes have one).
Outputs: `results/poolwide/inventory.{json,csv}` (one row per object, every failing reason in `reasons`, one `status`), `inventory_by_category.csv`, `inventory_summary.json`,
`repair_candidates.json`. Filters are the original ones (watertight, mesh within 15 % of sheet volume, density 0.25-1.3 g/mL, <= 22 cm, <= 700 mL, not a bowl scan / `(` category,
not in the excluded groups: liquids-piles-purees, piles-tangles, too-big).

| | objects |
|---|---|
| objects / categories | 637 / 108 (299 / 104 in the e2e orbit set) |
| watertight (weld rule) | 282 (128 in orbit, 154 outside) |
| of which sheet volume within 15 % | 278 |
| pass every filter | 203 in 69 categories (89 in orbit, 114 outside) |
| selected in v1 / usable in v1 | 56 / 51 (48 categories) |
| not servable by this generator (excluded group, bowl scan, `(` category) | 138 |
| open, no other blocker (`repair_candidate`) | 229 in 75 categories |
| open but blocked by size or sheet density | 29 |
| passing, never selected (33 in orbit, 114 outside) | 147 |
| colour rejects of v1 | 5 |
| closed but sheet volume disagrees > 15 % | 4 (`Sausages_2`, `Crab cake_2`, `Waffle_2`, `Almonds_new_1`) |

Two objects the orbit `gt.json` calls open are closed under the weld rule (`Egg__boiledegg1`, `Guacamole__guacamole_1`). 14 categories have no watertight object at all, 39 categories have nothing
that passes the filters. 21 categories have a passing closed mesh but no mesh in v1 (the 33 + 114), 11 more come only from repair (section 3): 32 new categories in total before preview
rejects, 27 after (`Asparagus, Bell Pepper, Biscuits, Brownies, Burrito, Cabbage, Cereal bars, Chicken_thighs, Chocolate, Corn dog, Cucumber, Edamame, Frankfurter_Sandwich, French_Fry,
French_toast, Fried mushrooms, Green_Bean, Lasagna, Nutrition bars, Pasta_mixed_dishes, Peanut butter and jelly sandwiches, Quesadilla, Sandwich, Shrimp, Sushi, Taco, Tortilla_Chips`).

## 2. The 147 extra closed meshes (33 + 114)

Same treatment as the 56 (`poolwide_stage.py`, `poolwide_add33.py`, `mf3dplate_index.py`, `synth.collision`, `poolwide_sheet.py` = the texture-statistics script made robust to a missing texture,
CPU Blender thumbnails): extraction with texture case fixes, index rows with the v1 field set (`pool: v2_extra33`, `split: null`), CoACD (147 of 147 pass the hull-volume ratio check 0.8-3), texture stats,
384 px thumbnails. Collision caches use the v1 naming (`<id>.v2.npz`) so `synth.batch` reuses them.

Preview verdict (I looked at every thumbnail sheet; `results/poolwide/rejects_extra.json` holds the reason per mesh):
**27 rejected** (black holes / patches in the preview: Melons x3, Carrot_9, Cucumber_4, Burrito_3, Sausage_4, Tofu_2, Tomato_slice_4; scans of a bowl or a cup: Green_beans_4, Tomato_3, Hashbrown_4;
blue-green / purple casts: Brownies_1, Biscuit_2, Sushi_5, Waffle_5, Nutrition bar_4; blank or 1-4 mL almonds and blueberries: 10; missing texture: Tortilla_Chips_3),
**29 down-ranked** (21 cm carrots / bananas / corn / corn dog, branded wrappers (Snickers, KitKat), tiny 3-4 mL pieces, dull or tinted textures).
Limits of this check: the thumbnails are over-exposed (known from v1), so colour casts were judged on the thumbnail together with `texture_stats` (chroma, grey fraction, blue-green fraction), not on a faithful render.
The generator's own render was not run per mesh except in the smoke test (section 7).

## 3. Repair study (`poolwide_repair.py`, `poolwide_repair_run.py`, `poolwide_repair_report.py`)

Methods (common signature, 1 um weld first): `weld_fill` (what the index step does: trimesh `fill_holes`), `fan_cap` (centroid fan per boundary group, original faces kept),
`meshfix` (pymeshfix), `voxel_table` (voxelise at 1.5 mm with a table slab under the lowest point, flood-fill the exterior), `winding` (generalised winding number on a 56^3 grid of the 4000-face
decimated mesh, level 0.5), `ftetwild` (pytetwild 0.4.2 = fTetWild, MPL-2.0, installed with `pip --target $S/poolwide/pylib`; mesh decimated to 20000 faces, epsilon 1e-3, coarsen; the volume is the sum of tet volumes,
the extracted surface is not manifold so `closed` is false by construction). No other repair method exists in the repo (the `underside` / `lift` code closes undersides of fused scans, not meshes).

**Controls** (48 closed meshes, one per category round-robin, 8 hole types, 2304 method calls, each in its own process with a time limit; no failures). Holes: `capNN` removes faces whose normal
points down by more than NN degrees from vertical (a spherical-cap hole, true volume is lost), `slabNN` removes the lowest NN % of the height, `patches` removes 5 random patches of radius 8 % of the bbox diagonal.
Cell = median signed error % / p90 of |error| % / % of runs that returned a closed mesh (truth = the closed original, `repair_controls.csv`):

| hole | weld_fill | fan_cap | meshfix | voxel_table | winding | ftetwild |
|---|---|---|---|---|---|---|
| cap25 | - / - / 0 | -0.4 / 0.4 / 2 | -0.3 / 8.0 / 98 | -72.3 / 85.7 / 100 | -3.6 / 9.0 / 100 | 0.1 / 14.2 / 0* |
| cap45 | - / - / 0 | - / - / 0 | -4.0 / 38.9 / 98 | -73.9 / 86.7 / 100 | -9.6 / 26.1 / 100 | -0.2 / 18.9 / 0* |
| slab05 | - / - / 0 | -0.2 / 0.9 / 58 | -0.2 / 1.9 / 98 | 7.2 / 26.7 / 100 | -1.3 / 4.9 / 100 | -0.2 / 1.3 / 0* |
| slab10 | - / - / 0 | -1.9 / 4.2 / 54 | -1.6 / 7.3 / 98 | 4.2 / 22.5 / 100 | -3.8 / 8.3 / 100 | -0.7 / 4.3 / 0* |
| slab20 | - / - / 0 | -8.9 / 16.5 / 54 | -9.5 / 21.5 / 98 | -5.6 / 20.8 / 100 | -13.0 / 21.4 / 100 | -3.6 / 11.2 / 0* |
| patches | - / - / 0 | -1.4 / 12.8 / 50 | -1.0 / 9.0 / 98 | -75.9 / 87.4 / 100 | -4.3 / 17.6 / 100 | -1.3 / 10.5 / 0* |
| cap60, cap45+patches | in `repair_controls.csv` (all methods lose 10-24 % median: the missing cap is real volume) | | | | | |

`*` fTetWild volume comes from the tets, its surface is not a manifold mesh. Median seconds: fan 1.0, meshfix 6.4, winding 8.7, fTetWild 21, voxel 0.2.
Reading: the baseline `weld_fill` never closes anything (trimesh only fills 3-4-edge holes); `fan_cap` only closes about half; `meshfix` closes 96-98 % with p90 error 2-9 % on the holes that resemble real scans
(slab05/10, patches, cap25); fTetWild has the smallest median error but a larger tail; `winding` is biased low (-4 to -19 %); **`voxel_table` is broken as built**: the table slab only seals a hole whose rim lies in the table plane,
so for round foods the flood fill enters under the rim (median -72 %). That is a limit of this implementation (a flat-bottom assumption), not a verdict on voxel remeshing in general.
Errors of the larger holes are mostly real lost volume (the original has material there), not method error.

**Open objects** (355, `repair_rejects.csv`): all methods were run on each; the 229 repair candidates give (ratio repaired / sheet volume):

| method | closed | within 5 % | within 15 % | median ratio | p10-p90 |
|---|---|---|---|---|---|
| weld_fill | 8 | 8 | 8 | 1.0000 | |
| fan_cap | 64 | 60 | 61 | 1.0000 | 0.999-1.007 |
| meshfix | 224 | 201 | 205 | 1.0000 | 0.997-1.001 |
| voxel_table | 229 | 63 | 196 | 1.060 | 0.976-1.126 |
| winding | 229 | 202 | 212 | 0.992 | 0.955-0.999 |
| ftetwild | (volume 229) | 206 | 211 | 0.999 | 0.992-1.000 |

**Acceptance rule** (all must hold; `poolwide_repair_report.accept`): pymeshfix result closed; |meshfix volume / sheet volume - 1| <= 15 %; meshfix, winding and fTetWild volumes agree within 15 % of each other;
density (sheet weight / repaired volume) in 0.25-1.3 g/mL; no hard audit flag (hull, vol_ratio, density, fill). The 15 % tolerance is the existing candidate filter and is above the p90 control error of meshfix on the
realistic hole types (2-9 %); the observed agreement is far tighter than that (median |ratio - 1| = 2e-6). **203 of 229 accepted**; refused: 19 meshfix volume > 15 % off the sheet, 5 not closed, 2 density.
The 19 are the scans whose sheet volume is itself doubtful (e.g. `Egg_boiledegg2` sheet 101.9 mL, 1.77 x its own convex hull).

**Closed copies for the generator** (`poolwide_patch.py`): `render.py` takes the GT volume from the rendered mesh and `batch.py` rejects a scene when it differs from the spec volume, so the OBJ the generator loads
must itself be closed. The accepted meshes are therefore written as the **original textured OBJ plus the faces pymeshfix adds** (every original face, UV and normal kept; new faces borrow vt / vn of the nearest
original vertex, so a patch carries the colour of its rim; mtl / textures symlinked). Re-reading each written file: 190 of 203 closed at the first pass; a second pass (pymeshfix, then a centroid fan on the remaining boundary
edges) closed 11 of the other 13; **2 never closed with consistent orientation (`Breaded_Fish_new_breaded_fish_2`, `Frankfurter_Sandwich_frank_sandwich_1`: 3 edges with inconsistent orientation) and are excluded**.
For the meshes closed at the first pass the written volume equals the pymeshfix volume (max relative difference < 1e-4). Per mesh (first-pass meshes): median 164 new faces (0.03 % of the faces), median 21 boundary edges before closure, closure adds a median 0.0 % volume
(p90 0.04 %, max 1.9 %) relative to the divergence volume of the open surface. Records carry `volume_source: mesh_repaired_meshfix`, `repair: {meshfix_volume_ml, open_div_ml, open_boundary_edges, n_new_faces, n_removed_faces, n_new_vertices}`.
Preview verdict on the 203 (all sheets viewed, `results/poolwide/rejects_rep.json`): **27 rejected** (bowls / paper cups / foil bag: Broccoli_2, Carrot_4, Carrot_new_1, Chocolate_3, Crab_2, Edamame_5, Fries_3, Green_beans x3, Hashbrown_1, Pasta_3,
Shrimp_7, Sweet Potato_5; black holes: Chicken_Nugget_6, Fried mushroom_2, Melons_4; purple / teal / iridescent casts: Biscuit_3, Cereal bar_2, Nutrition bars x3, Pork Chop_4, Quesadilla_1, Sandwich_1, Sweet Potato_4; silver foil Cake_1) plus the 2 closure
failures, **43 down-ranked** (21 cm bananas / omelets / corn, 400-580 mL burgers / waffles / pancakes, piles of shredded food, mottled biscuits). The patches themselves are not visible in the thumbnails (small, rim-coloured).

## 4. What "closure" costs in the existing 51 (`mesh_weld`)

`mesh_weld` in v1 = the OBJ was closed by welding UV-seam duplicates only: no hole was filled and no face added by our index step (`closure.jsonl`: all 51 closed after the 1 um weld). Whether the dataset authors closed the
underside before releasing the mesh cannot be told from the mesh, but a planar cap is not there: the flat-bottom area (faces facing down, within 2 % of the lowest point) is a median 0.6 % of the surface (p90 3.3 %),
i.e. the undersides are scanned / reconstructed surfaces. How much volume depends on the underside: removing every face that faces down by more than 45 degrees and closing with pymeshfix changes the volume by
a median 4.0 % (p90 15.8 %, max 64.7 % for `Pie_new_pie_1`) over the 51; 4.4 % / 23.7 % / 96.7 % over all 281 closed meshes (`audit.csv`, column `underside_volume_frac`). So the volume label of a flat food such as a pie
rests entirely on the reconstructed underside.

## 5. Truth audit (`poolwide_audit.py`, `audit.csv` / `audit.json`, 637 objects)

Flags (independent of the generator): `density` 0.2-1.6 g/mL (22), `cat_density` > 2 x category median or robust z > 3.5 (64), `atwater` kcal vs 4P + 4C + 9F > 15 % (57), `hull` sheet volume > 1.1 x convex hull of the scan (10),
`fill` sheet volume / bbox volume > 0.95 or < 0.03 (13), `vol_ratio` closed mesh vs sheet > 15 % (4), `typo` row matched only by fuzzy name (2).

* **Circularity.** For the 282 closed meshes, mesh volume vs sheet volume: 259 within 0.1 %, 212 within 0.01 %. The sheet volume is (almost always) the volume of the same closed mesh. Exceptions (mesh / sheet): `Waffle_2` 2.21, `Crab cake_2` 1.30,
  `Sausages_2` 0.78, `Almonds_new_1` 1.17, `Crab cake_1` 0.88, `Tuna_salad_4` 1.08. For the open meshes the repaired volume reproduces the sheet to 1e-6 median, i.e. the authors closed the same meshes in a similar way.
  Consequence: the volume agreement filters (v1 and here) catch only the rare exceptions; the **weight** is the independent quantity, and density (weight / volume) is the audit.
* **Label typos**: sheet `carrrot_8` and `new_edammame_4` (matched by fuzzy name, mass copied, `sheet_match` recorded). Negative sheet volumes: `Tortilla_new_tortilla_2` (-14.8 mL) and `_3` (-5.4 mL).
* **Density outliers** (`weight / volume`): `Green_beans_2` 30 g/mL (100 g, 3.3 mL), `Pork_Rib_1` 20 (309 g, 15 mL), `Fried_egg_2` 13 (265 g, 20 mL), `Lasagna_4` 6.8, `Lasagna_3` 0.13 (141 g, 1051 mL), `Croissant_4/5` 0.16, `Carrot_5` 0.22 (39 g, 181 mL),
  `Waffle_2` 0.33 (mesh) etc. 0 of the 51 v1 meshes and 0 of the extras fall outside 0.2-1.6; 22 objects overall do, mostly the open scans that are `repair_blocked_density_out_of_range`.
* **Sheet volume above the hull** (impossible for a solid): `Egg_boiledegg2` x1.77, `Melon_13` x1.60, `Blueberry_3/4` x1.44/1.40, `Nugget_8` x1.29, `Sausage_2`, `Nugget_7`, `Cereal bar_5`, `Rice_3`, `Beans_4` x1.17-1.23: label / scale errors of the sheet volume, none in the pool.
* **Atwater**: 57 flagged but 0 beyond ratio 0.6-1.5; 41 sit at 0.7-0.85 (high-fibre foods: the sheet kcal uses net carbohydrate), so there is no sign of gross kcal / macro typos, only a systematic fibre effect.
  Strongest: `Burrito_1/2/3` (0.75), `Asparagus_2..5` (0.77), `Nachos_1` (1.36).
* **Scale**: raw extents 1.3-30.6 cm for all 637 (median 10.7 cm), consistent with metres for every file (v1 used `to_m = 1` for all 56); the orbit `gt.json` extents agree with the census for 297 of 299 (2 differ).
* **In the pool**: of the 51 v1 meshes 3 carry flags (`Cauliflower_3`: atwater + category density 0.83 vs 0.81; `Corn_Stick_corn1`: atwater; `Gyoza_3`: density 0.48 vs category median 0.68). 47 of the 345 v2 meshes carry `mass_suspect: true`
  (category-density or Atwater flag): fine for segmentation and volume, not for calorie truth.
* **Repair provenance**: `volume_source: mesh_repaired_meshfix` is recorded for every closed copy; hole patches add median 0.0 % volume. For the 19 candidates refused for sheet disagreement the sheet volume is the suspect (their hull ratio and density flags mostly agree).

## 6. Pool v2, split proposal, how to switch

Files (small, committed): `results/poolwide/v2/pool_v2.json` (406 entries: origin, status, reason, volume source, density, audit flags, `mass_suspect`), `pool_v2_index.jsonl` (the 345 generator rows, same schema as
`assets_mf3d.jsonl` plus `pool`, `status`, `audit_flags`, `mass_suspect`, `repair`; `path` points to scratch), `SPLIT_v2.json` (same schema as `SPLIT.json`), `texture_stats_v2.json`, `asset_rejects_v2.json` (union of v1 and the new reject / down-rank lists).
On the cluster: `$S/poolwide/v2/` (same files), `$S/poolwide/nightgen_v2/` (`assets_{train,val,test}.jsonl`, `plan.json`, `queue.jsonl` for 1000 scenes: 760 / 120 / 120, 0 stratum fallbacks, 2-7 items per scene), `$S/poolwide/collision_v2/` (406 CoACD caches).

`SPLIT_v2.json` keeps every `SPLIT.json` category assignment (asserted in code: no existing category changes split). The unit is the category with families merged: the v1 families plus new near-identical foods
(Chicken_thighs joins the chicken family, so it goes to held-out with it; `Green_Bean` + `Green_beans`; `Sandwich` + `Peanut butter and jelly sandwiches`; `Cereal bars` + `Nutrition bars`). New units go, in a seeded order (20261203), to the split with the largest deficit against
shares 65 / 15 / 20 %, measured within the unit's shape kind first, so every kind has all three groups. Result: 44 / 10 / 13 units. Held-out gains `Bell Pepper, Burrito, Cereal bars+Nutrition bars, Chicken_thighs (family), Peanut butter and jelly sandwiches+Sandwich, Quesadilla, Shrimp, Tortilla_Chips`;
val gains `Frankfurter_Sandwich, French_Fry, Fried mushrooms, Taco`. The chicken family stays held-out (it was assigned in v1) and is now 5 of 19 categories / 28 of 82 meshes (v1: 5 of 9 / 5 of 11); in the 1000-scene plan the held-out scenes draw 36 % of
their items from chicken (planner favours small pieces: Chicken_Nugget 93 items, Tortilla_Chips 57, Gyoza 51). This is a proposal: another seed gives a different draw for the new units. Chicken is absent from train in both versions.
The plan uses 38 of the 45 train categories and 15 of the 19 held-out categories (the rest are too large or too tall for the plate / bowl rules).

Switching a generation chain to v2 (the v1 chain has ended; none of this touches `$P/nightgen`):
1. Copy the small plan files to the project dir: `mkdir -p $P/poolwide/nightgen_v2 && cp $S/poolwide/nightgen_v2/{assets_*.jsonl,plan.json,queue.jsonl} $P/poolwide/nightgen_v2/ && cp $S/poolwide/v2/SPLIT_v2.json $P/poolwide/nightgen_v2/SPLIT.json` (8 files, < 2 MB), plus `pool_v2_index.jsonl`, `asset_rejects_v2.json`, `texture_stats_v2.json`.
2. Deploy a NEW code copy (`git archive` as usual into `$S/nightgen/code_<sha>_pv2`) and in that copy only: `scripts/bouchet/nightgen_lib.sh`: `PLANDIR=$P/poolwide/nightgen_v2`; `nightgen_worker.sbatch`: `--collision-cache $S/poolwide/collision_v2` and
   `--asset-rejects $P/poolwide/v2/asset_rejects_v2.json`; `nightgen_fin.sbatch`: `synth.qa_gate ... --assets $P/poolwide/v2/pool_v2_index.jsonl`. Use a new `NG_TAG` (own state / scene dirs) and a `config.env` whose `CODE_DIR` is the new copy.
3. `queue_v2.jsonl` (simv2 recipe scenes) was planned against the v1 pool and must not be reused; a simv2 run on the new pool needs its own queue built from `plan.json` (the worker picks the recipe per scene from `QUEUE_V2`).
4. Held-out / val / train scene ids are s93xxxx / s92xxxx / s91xxxx exactly as in v1: use a new scene-id base or a separate output root so v1 and v2 scenes do not collide (a `NG_TAG` root already separates them).
Downstream: scene `gt.json` items carry `asset_id`; `SPLIT_v2.json` maps `id` to split. Models trained on v1 `train` have not seen the new categories, so v2 held-out numbers are not comparable with v1 held-out numbers.

## 7. Smoke test (6 scenes, pool v2)

Job `poolwide_smoke` (one GPU on `gpu_rtx6000`, `--nice=300`, about 45 min, `scripts/bouchet/poolwide_smoke.sbatch`): 2 held-out, 2 val and 2 train scenes taken from the front of the pool-v2 queue
(`s930000/s930001`, `s920000/s920001`, `s910000/s910001`), generated with exactly the nightgen recipe (hard preset, MPM settle 2.0 s, 24 views, 128 spp, `iphone_v2` noise, `--mesh-only`, crowded layout, gap 0.1-0.4 mm,
`--assets assets_<split>.jsonl` of the v2 plan, `--collision-cache collision_v2`, `--asset-rejects asset_rejects_v2.json`), then `synth.qa_gate --assets pool_v2_index.jsonl`. One GPU job; logged in COORDINATION.md before submission.

* All 6 scenes generated (246-631 s each, 0 failures, 0 retries) and **the QA gate passes 6 of 6 with 0 warnings** (`results/poolwide/smoke/qa_summary.md`, per-scene `qa_*.json`; checks include `D1_volume_vs_asset` max 2.2e-7, `F4_magenta` 0, `B1/B2/B3` overlap / penetration 0 to 0.6 mm,
  `C1..C4` floating / off-container / stability, `H1_item_colour` median 13.7 dE).
* Items: 27 items in the 6 scenes, 23 of them from new meshes (11 closed extras, 12 repaired), 8 are `usable_downranked`, categories drawn from the right split only (test: Gyoza, Chicken_Nugget, Bell Pepper, Chicken_wings, Tortilla_Chips, Cereal bars;
  val: Tomato_slice, Crab cake, Falafel, Kiwi, Tomato, Fried mushrooms; train: Broccoli, Cauliflower, Cinnamon_Roll, Tofu, Melons, Muffin, Green_Bean).
* For every item `volume_ml` (the asset label) equals `scene_volume_ml` (the volume of the rendered mesh), including the repaired meshes (e.g. `Bell Pepper_new_bell_pepper_4` 25.8 / 25.8 mL, `Cereal bars_new_cereal_bar_3` 61.4 / 61.4): the closed copies satisfy the generator's own volume check, which an open mesh would not.
* A CPU run (`poolwide_smoke_cpu.sbatch`, no CUDA: the generator fell back from MPM to Bullet, 6 views, 32 spp) of the same scenes was started first as a fallback while the GPU queue was full; 4 scenes were made and it was cancelled when the GPU job finished. It is not part of the evidence.
* I looked at one frame of a test, a val and a train scene: items sit on the dish, textures are plausible (yellow-green casts of the nugget / chip / pepper textures are visible, as in v1), no black holes or magenta.
Not covered by the smoke test: SAM 3 / volume pipeline on the new scenes, TrueDepth variants (`tdsim_make`), the finisher / manifest chain, throughput over a long run.

## 8. Not verified, caveats, reproduction

* Sheet volume agreement is mostly circular (section 5); the only independent truth available is weight (density). No mesh volume was checked against a physical measurement.
* Preview verdicts are from over-exposed Blender thumbnails; the generator's faithful render was run only on the smoke scenes. Some rejected meshes might be usable and some kept ones might render with casts (yellow cast of quickbread / nugget textures is known from v1).
  The sushi rolls kept have a pale yellow-green rice texture on the thumbnails; the two with a stronger blue-green tint were rejected.
* Hole patches are not inspected individually. A repaired mesh can contain a patch that is geometrically odd (a fan across a concave rim) with a smeared texture; the volume impact is below 2 % for every accepted mesh.
* The control experiment covers 48 meshes and synthetic holes, not real missing-geometry statistics. `voxel_table` fails by construction (flat-bottom assumption); `ftetwild` was not tried with other epsilon / edge-length settings; `winding` used a coarse grid.
* The two closed meshes `Egg_boiledegg1`, `Guacamole_guacamole_1` and a few of the 114 never-evaluated meshes disagree with the orbit `gt.json`'s watertight flag (different closedness rule).
* Meshes live on scratch: `$S/poolwide/{add33,add114}/meshes` (extras, original), `$S/poolwide/rep/{meshes,closed}` (originals and closed copies), `$S/poolwide/repair/{geom,work}` (staged geometry: 35 GB, delete after use).
  After a purge rebuild with: `sbatch poolwide_stage_extra.sbatch` (SEL=`results/poolwide/selection_{33,114,rep}.json`), `poolwide_rep.sbatch` (+ `poolwide_rep_fix.sbatch`), `poolwide_add33.sbatch` (TAG=add33 / add114), `poolwide_plan.sbatch`. CoACD is the slow step
  (about 1.5 min per mesh, serial; `poolwide_coacd_par.sbatch` runs extra workers on the same cache). `poolwide_deploy.sh TAG` copies the code. The new `path` fields in `pool_v2_index.jsonl` must be re-pointed if the scratch tree moves.
* The per-category counts in `SPLIT_v2.json` are small for some held-out categories (Shrimp 2, Nutrition bars 1 usable mesh), so held-out numbers per category are coarse.

Code: `pipeline/eval/poolwide_{inventory,stage,census,add33,repair,repair_run,repair_report,patch,audit,pool,split}.py`, tests `pipeline/tests/test_poolwide_*.py` (22 tests, no cluster data needed), scripts `scripts/bouchet/poolwide_*`.
Small result files: `results/poolwide/` (`inventory*`, `repair_*`, `audit.*`, `rejects_{extra,rep}.json`, `selection_*.json`, `v2/`, `raw/` = study outputs).


## 9. nightgen2: overnight generation on pool v2 (started 2026-12-03 17:10 EST)

Purpose (docs/CORRECTION_REFIT_AUDIT.md): the old held-out set is about 3 effective families and has been viewed with many models, and learned models are limited by the number of categories, so the most useful data now is a SEALED
CONFIRM set of scenes built only from held-out v2 meshes, balanced across families, with as many FRESH families as possible (a family is fresh when no mesh of it was in the old 51-mesh pool, in any split), plus train / val scenes on the widened pool.
**The CONFIRM set is sealed: this chain generates and quality-checks it only (QA gate incl. label volume vs rendered-mesh volume); no segmentation, volume, naming or correction method is run on it, no error is computed on it.**

**Split revision (before any scene was generated).** SPLIT_v2 as first written (section 6) held out 7 fresh families (Bell Pepper, Burrito, Cereal bars + Nutrition bars, PBJ + Sandwich, Quesadilla, Shrimp, Tortilla_Chips), far below the 20 needed.
Rule applied: the smallest move that reaches 20, i.e. every fresh family that the mesh-only placement rules can serve (at least one mesh eligible for a plate or a bowl: `placeable.json`) moves from train / val to held-out. That is 14 families:
Asparagus, Biscuits, Brownies, Cabbage, Chocolate, Cucumber, Edamame, French_toast, Green_Bean + Green_beans, Sushi (from train), Frankfurter_Sandwich, French_Fry, Fried mushrooms, Taco (from val). Whole families move, so the split stays category- and family-disjoint.
Result: held-out v2 = 135 meshes / 33 categories / 27 families, **21 fresh families** (23 categories; 3 other fresh families cannot be placed (Corn dog, Lasagna, Pasta_mixed_dishes are too large for the plate / bowl rules; they stay in train, unused));
train = 176 meshes / 35 categories / 34 families, val = 34 / 7 / 6 (only 5 of them placeable: Kiwi, Falafel, Crab cake, Yeast_bread, Tomato). Consequences, stated plainly: val is narrow, and train gets almost no fresh category (1 family in the plan), so these 21 fresh families
only enter training after the CONFIRM scoring has been done. `SPLIT_v2.json` was revised in place (field `revision`, `moved`); the earlier version is `SPLIT_v2_pre_ng2.json` (`results/poolwide/v2/`, also on the cluster). Nothing else (v1 `SPLIT.json`, nightgen outputs) changed.

**Plan** (`eval/poolwide_ng2_plan.py`, `results/poolwide/ng2/{plan.json,queue.jsonl,families.json,plan_stats.json}`): scene composition is `eval.nightgen_plan.scene_items` unchanged (strata mixed / duplicates / lookalike / sparse x plate / bowl, crowded gap 0.1-0.4 mm, same flags as nightgen);
what changes is who is drawn: the usage term of the draw weight makes FAMILIES equally likely (a family with 28 meshes is not drawn 28 times as often), and a family whose share of the planned items exceeds the cap (10 % CONFIRM, 12 % others; only when the pool has enough families for the cap to be feasible) is left out of the next scene.
Planned CONFIRM (115 scenes per recipe, v1 and v2 compositions drawn separately): 230 scenes, 868 items, 26 families (21 fresh = 657 items = 76 %), maximum family share 8.9 %; family table of the plan (accepted scenes will differ by the QA rejects, the achieved table is written by `eval.poolwide_ng2_manifest report` to `$S/nightgen2/report/family_report.json` at the end):

| family | fresh | meshes | planned CONFIRM items | share |
|---|---|---|---|---|
| Fried mushrooms | yes | 4 | 77 | 8.9 % |
| Tortilla_Chips | yes | 4 | 73 | 8.4 % |
| Gyoza | no | 4 | 72 | 8.3 % |
| Sushi | yes | 6 | 64 | 7.4 % |
| Shrimp | yes | 2 | 61 | 7.0 % |
| Edamame | yes | 3 | 60 | 6.9 % |
| Chicken (nugget, breast, tender, thighs, wings) | no | 28 | 60 | 6.9 % |
| Green_Bean+Green_beans | yes | 6 | 58 | 6.7 % |
| Peach | no | 4 | 49 | 5.6 % |
| Asparagus | yes | 2 | 44 | 5.1 % |
| Chocolate | yes | 2 | 43 | 5.0 % |
| Bell Pepper | yes | 5 | 38 | 4.4 % |
| Cereal bars+Nutrition bars | yes | 4 | 31 | 3.6 % |
| Cabbage | yes | 4 | 25 | 2.9 % |
| French_Fry | yes | 1 | 19 | 2.2 % |
| Biscuits | yes | 7 | 17 | 2.0 % |
| Cucumber | yes | 3 | 15 | 1.7 % |
| Quickbread | no | 4 | 15 | 1.7 % |
| Avocado | no | 7 | 15 | 1.7 % |
| Brownies | yes | 3 | 9 | 1.0 % |
| Peanut butter and jelly sandwiches+Sandwich | yes | 9 | 7 | 0.8 % |
| French_toast | yes | 4 | 6 | 0.7 % |
| Quesadilla | yes | 5 | 4 | 0.5 % |
| Taco | yes | 4 | 3 | 0.3 % |
| Frankfurter_Sandwich | yes | 4 | 2 | 0.2 % |
| Burrito | yes | 3 | 1 | 0.1 % |

Pork_Chop (held-out, old) is never placed (too large). The large fresh foods are rare because they rarely fit a plate next to others (Burrito 1 item, Frankfurter_Sandwich 2, Taco 3, Quesadilla 4, French_toast 6, PBJ + Sandwich 7): after QA rejects the CONFIRM set may cover fewer than 21 fresh families
(`family_report.json` will say). Val plan: 5 families, max share 27 %; train plan: 28 families, max share 9.6 %.

**Ids and sets** (also in `$S/nightgen2/README.md`, `results/poolwide/ng2/README.md`, and in every manifest row as `set`, `split`, `recipe`):
s990000-s990114 CONFIRM recipe v1 (seed 991), s991000-s991114 CONFIRM recipe v2 (seed 992), s992000-s992057 val v1, s993000-s993057 val v2, s994000-s994169 train v1, s995000-s995169 train v2; `set: confirm` has `split: test`.
s99 was unused (s91-s97 nightgen, s98 plating, s90 DEV / TEST). Targets: CONFIRM 200 accepted (about 100 per recipe), val 100, train 300; queue order CONFIRM first (v1 / v2 alternating), then 3 train : 1 val; a set stops being claimed when its target is reached.

**Chain** (`scripts/bouchet/ng2_{lib.sh,worker.sbatch,fin.sbatch,ctl.sh}`, same design as nightgen with the three path edits built in: plan dir, collision cache `$S/poolwide/collision_v2`, `asset_rejects_v2.json`, `pool_v2_index.jsonl` for the QA gate):
ONE job array `ng2_gen` (`--array=0-29%6`, `-p gpu_rtx6000,gpu_h100`, `--nice=300`, 3 h tasks; every task loops over atomic scene claims), CPU finisher `ng2_fin` (4 h self-resubmitting links, also the watchdog that submits a new array when none is queued and work remains):
QA gate -> pass: `iphone_v2` scan (the batch output) plus the `lidar_v3b` nominal variant `v3b_nom` by `eval.lidarsim_make` from the same render (about 45 s CPU, 15 MB per scene; docs/LIDAR_SIM_V3.md) -> manifest row; fail: scan to `rejected/`, one retry with seed + 1000.
Manifest `$S/nightgen2/manifest.jsonl` rows add `set`, `recipe`, `sensor_variants`, per item `family`, `family_fresh`, `mesh_in_old_pool`, `mass_suspect` (47 meshes), `pool_status`, `volume_source`, `volume_check`; per scene `families`, `n_fresh_items`, `fresh_item_share`.
Guards: STOP file (`bash ng2_ctl.sh stop`), all three targets reached, scratch group quota >= 70 %, kept data >= 350 GB (and a projection: when kept + remaining x 0.4 GB would exceed it, train scenes are finalized without v3b), a generation failure rate above one third; no 09:00 deadline.
Check: `ssh bouchet 'bash $S/poolwide/code_pw7/scripts/bouchet/ng2_ctl.sh status'`; log lines also in `$P/poolwide/STATUS.md` (prefix `ng2`).

## 10. nightgen2 re-planned to PLATES ONLY, CONFIRM first, CONFIRM target 300 plate scenes (2026-12-03, switched 21:00-21:20 EST, target raised 21:38 EST)

**Why.** Owner's rule (CLAUDE.md "Scope: plates only"): bowls are out of scope, headline numbers are plate-only. GPU time is the scarce resource, so everything not yet rendered became a plate scene. Second instruction the same evening
(owner: "freeze one configuration and score it once on the sealed plate set"): the only generation on the critical path is the CONFIRM plate target; val and train are NOT started automatically (targets 200 / 0 / 0, resume command below).
Third instruction (21:38 EST): the CONFIRM target is **300 accepted plate scenes** (the pre-registered primary comparison needs the power; same family-balance rule, same recipes), so the targets are CONFIRM 300 / val 0 / train 0 and the plan was extended once more (below).
The CONFIRM set stays sealed: this chain generates and QA-checks only; the re-plan used plan / manifest metadata (dish, family, counts) only, no image, no method output, no error.

**Where the dish type is recorded.** Plan entry `plan.json scenes[sid].dish` and queue line `"dish"` (the plan names the dish the generator builds; `synth.spec_hard` serves exactly the planned scene), manifest `dish_planned` (planned) and `container.kind`
(rendered; 91 of 91 accepted rows checked: planned == rendered). Since this switch every manifest row also has **`dish`** (`plate` / `bowl`, backfilled for all earlier rows) and **`counts_toward_target`** (accepted and plate). Targets, `sets_done`,
the progress line, the family report and the lists count accepted PLATE scenes only; accepted bowl scenes are kept (not deleted), never counted.

**Counts** (snapshots from `manifest.jsonl` + plan + claims; "failed" = rejected twice or generation failed twice; "in flight" = rendering or a rejected first attempt waiting for its retry):

| set | dish | planned (old plan) | accepted | failed | in flight | not started (old plan) | |
|---|---|---|---|---|---|---|---|
| CONFIRM | plate | 116 | 49 | 1 | 2 | 64 | before, 21:03 EST |
| CONFIRM | bowl | 114 | 47 | 3 | 4 | 60 | before, 21:03 EST |
| val | plate / bowl | 58 / 58 | 0 | 0 | 0 | 58 / 58 | before |
| train | plate / bowl | 170 / 170 | 0 | 0 | 0 | 170 / 170 | before |

| set | dish | started (old plan) | accepted | failed | in flight | not started (new plan) | |
|---|---|---|---|---|---|---|---|
| CONFIRM | plate | 77 | 64 | 1 | 13 | 229 new plate scenes (s990200-s990314, s991200-s991314; 1 already claimed) | after the FIRST plate-only plan, 21:21 EST (target was 200) |
| CONFIRM | bowl | 51 | 47 | 3 | 1 | 0 (all unclaimed bowl scenes removed) | after, kept, not counted |
| val | plate | 0 | 0 | 0 | 0 | 116 new (s992200-s992257, s993200-s993257), target 0 for now | planned, not started |
| train | plate | 0 | 0 | 0 | 0 | 340 new (s994200-s994369, s995200-s995369), target 0 for now | planned, not started |

After the re-plan for the target of 300 (21:39 EST; the unclaimed lines of the first plate-only plan were replaced, started scenes keep their ids):

| set | dish | planned in queue | accepted | failed | in flight | not started |
|---|---|---|---|---|---|---|
| CONFIRM | plate | 351 | 88 (46 v1 / 42 v2) | 1 | 12 | 250 new plate scenes (s990400-s990524 v1, s991400-s991524 v2); target 300 -> 212 more accepted needed (209 plus those in flight) |
| CONFIRM | bowl | 51 | 47 (kept, not counted) | 3 | 1 | 0 |
| val | plate | 116 | 0 | 0 | 0 | 116 (s992200-s992257, s993200-s993257), target 0 |
| train | plate | 340 | 0 | 0 | 0 | 340 (s994200-s994369, s995200-s995369), target 0 |

**What was stopped and what was allowed to finish** (no task was stopped as a whole; the chain was never idle):
* 20:58 EST: the 288 unclaimed bowl scenes (60 CONFIRM, 58 val, 170 train) were cut out of the live queue and the 3 pending retries of bowl scenes were dropped (`state/retry_dropped_bowl/`); backups `$S/nightgen2/inputs/pre_plateonly/{queue,plan}.jsonl`. The old plan's unclaimed plate scenes kept running until the new plan was ready.
* 21:00 EST: 4 array tasks that had only just started a bowl scene (97, 171, 209 and 308 s in: s991052, s990052, s991051, retry s991046.a1) were cancelled (`scancel` of tasks 35628257_7, 35628257_10, 35628257_12, 35644998_2; their queue lines removed so they are not re-claimed); their pending array siblings took the slots.
  One bowl scene that was 16 min into its render (s990046) and every plate scene in flight were left to finish. GPU time thrown away: about 13 GPU-minutes (97 + 171 + 209 + 308 s of rendering).
* 21:20 EST: new plan swapped into the live queue (below), `ng2_fin` replaced; running GPU tasks untouched.
* Found: TWO `ng2_gen` arrays were running (35628257 and 35644998, each `%6`, so up to 12 tasks instead of 6): the old finisher's watchdog saw an empty `squeue` during the scheduler outage at 20:12-20:16 and submitted a second array. `in_queue` / `reap_claims` in `ng2_lib.sh` now treat a failing `squeue` as "unknown"
  (no submission, no reaping). The extra array was left running because the CONFIRM plate target is now the critical path; it ends by itself with the chain (tasks stop at STOP / targets reached / their 3 h wall).

**New plan** (`eval/poolwide_ng2_plate.py plan`; `results/poolwide/ng2/plateonly/{plateonly_stats.json,id_map.json,plateability.json,queue_new.jsonl,plan_new_scenes.json}`; planned on the 21:16 snapshot, swapped at 21:20, one old-plan plate scene had been claimed in between):
unchanged: SPLIT_v2 as revised (category- and family-disjoint, CONFIRM = held-out v2 meshes only), families and fresh flags (`plan/families.json`), scene composition (`nightgen_plan.scene_items`: strata mixed / duplicates / lookalike / sparse, crowded gap 0.1-0.4 mm, same budgets and
placement filters), recipes v1 / v2 (about half each), usage-weighted draw (families equally likely), family cap 10 % (CONFIRM) / 12 %, queue order, QA gates, manifest fields.
Changed: every scene is a plate scene (the four strata cycle on plates, 25 % each); only plate-eligible meshes (`sp.ok_for(.,'plate')`: 121 meshes of the CONFIRM pool) are in the draw pool; the family / mesh usage of the 75 plate scenes already started (accepted or in flight) is the starting state of the draw, so the FINISHED set is balanced;
both recipes are drawn jointly (the cap holds for the set as a whole); the queue gives the recipe with fewer plate scenes the next slot (63 v1 / 62 v2 in the first 125 lines); best of 8 draws by max family share, then fresh coverage.
**Id mapping** (old id + 200, so nothing collides with an existing or planned id; the old unstarted ids are never rendered): CONFIRM v1 s990000-s990114 -> new s990200-s990314, CONFIRM v2 s991000-s991114 -> s991200-s991314, val v1 s992000-s992057 -> s992200-s992257, val v2 s993000-s993057 -> s993200-s993257,
train v1 s994000-s994169 -> s994200-s994369, train v2 s995000-s995169 -> s995200-s995369. Old scenes that had started keep their ids (they are in the queue and in `plan.json`; `plan.json` = all old scenes unchanged + the new ones). Render seeds per set are unchanged (991 / 992 / 993 / 994 / 995 / 996).

**Second layer (target 300, 21:38 EST).** `eval.poolwide_ng2_plate plan --sets confirm --id-offset 400 --n-confirm 125 --targets confirm=300` on the live queue / plan / claims (started plate scenes of BOTH layers seed the draw; val / train untouched): the 200-ish unclaimed CONFIRM lines of the first plate-only plan (s990200-s990314 and s991200-s991314, never rendered if not claimed) were replaced by 250 new plate scenes,
**s990400-s990524 (v1) and s991400-s991524 (v2)**; the first-plan scenes that had been claimed (s9902xx / s9903xx, about 25) keep their ids. Swap: `SRC=live KEEP_UNCLAIMED_SETS="val train" bash ng2_plateonly_swap.sh <dir>`; files `results/poolwide/ng2/plateonly/plan300/`, cluster `$S/nightgen2/plan_plateonly_300/`. So the CONFIRM plate scene ids are: old plan scenes that started and are plates (s990000-s990114 / s991000-s991114 range), first-layer scenes that started (s9902xx-s9903xx), second layer (s9904xx-s9905xx); select by the manifest (`dish == plate`), not by id.

**Large fresh foods on plates.** All 21 fresh held-out families are plate-eligible under the existing rule (volume <= MAX_VOL_ML['plate'], footprint radius <= 0.9 x 0.11 m); six large ones are plate-ONLY (0 bowl-eligible meshes): Burrito (1 of 3 meshes plate-eligible), Frankfurter_Sandwich (1 of 4), French_toast (3 of 4),
Quesadilla (5 of 5), Taco (4 of 4), PBJ + Sandwich (5 of 9). Their footprints (58-184 cm2) exceed the unchanged draw filters of mixed (0.45 x 140 = 63 cm2) and sparse (0.5 x 80 = 40 cm2) scenes, so they can only enter a scene as a companion in the `duplicates` stratum (area left after the copies of the small item) and through the
fallback caps: placeable, but rare, as before. Corn dog, Lasagna and Pasta_mixed_dishes are still unplaceable (`too_big_volume`: 342-357 mL; Corn dog too wide), they stay in train unused. No rule was loosened (`plateability.json` has the per-family numbers).
**Projected CONFIRM plate set, target 300** (started plate items = 91 plate scenes accepted or in flight at planning time + the first 209 queued scenes, assuming every plate scene passes QA: 0 of 88 accepted plate scenes was rejected so far; the achieved table is written by `eval.poolwide_ng2_manifest report` to `$S/nightgen2/report/family_report.json` when the chain ends):
300 plate scenes, 1279 items, 27 families, **21 fresh families = 1010 items = 79.0 %**, maximum family share 7.3 % (old bowl-and-plate plan for 200: 868 items, 26 families, 76 %, 8.9 %; first plate-only plan for 200: 857 items, 77.6 %, 7.2 %). The queue gives 104 v1 / 105 v2 and 52-53 scenes per stratum in the first 209 lines.

| family | fresh | meshes | items | share |
|---|---|---|---|---|
| Sushi | yes | 6 | 93 | 7.3 % |
| Green_Bean+Green_beans | yes | 6 | 90 | 7.0 % |
| Fried mushrooms | yes | 4 | 89 | 7.0 % |
| Edamame | yes | 3 | 85 | 6.6 % |
| Gyoza | no | 4 | 81 | 6.3 % |
| Asparagus | yes | 2 | 78 | 6.1 % |
| Tortilla_Chips | yes | 4 | 76 | 5.9 % |
| Shrimp | yes | 2 | 74 | 5.8 % |
| Chocolate | yes | 2 | 70 | 5.5 % |
| Chicken (nugget, breast, tender, thighs, wings) | no | 28 | 68 | 5.3 % |
| Bell Pepper | yes | 5 | 67 | 5.2 % |
| Cereal bars+Nutrition bars | yes | 4 | 60 | 4.7 % |
| Peach | no | 4 | 52 | 4.1 % |
| Cabbage | yes | 4 | 46 | 3.6 % |
| Cucumber | yes | 3 | 36 | 2.8 % |
| Quickbread | no | 4 | 32 | 2.5 % |
| French_Fry | yes | 1 | 32 | 2.5 % |
| Avocado | no | 7 | 32 | 2.5 % |
| Biscuits | yes | 7 | 32 | 2.5 % |
| Peanut butter and jelly sandwiches+Sandwich | yes | 9 | 19 | 1.5 % |
| Brownies | yes | 3 | 15 | 1.2 % |
| French_toast | yes | 4 | 12 | 0.9 % |
| Burrito | yes | 3 | 11 | 0.9 % |
| Quesadilla | yes | 5 | 9 | 0.7 % |
| Frankfurter_Sandwich | yes | 4 | 8 | 0.6 % |
| Taco | yes | 4 | 8 | 0.6 % |
| Pork_Chop | no | 3 | 4 | 0.3 % |

Val (planned, not started): 100 plate scenes, 5 families, max share 24.6 % (the cap is not feasible with 5 families), 0 fresh. Train (planned, not started): 300 plate scenes, 29 families, max share 8.3 %, 1 fresh family (2 % of items).

**Sensor variants.** Accepted PLATE scenes of CONFIRM and val get `v3b_high` (preset `v3b_high`, persistent bias 4.8 mm; docs/LIDAR_SIM_V3.md sections 8-12, MAIN note of 16:35 CST in COORDINATION.md: the better-supported level) from the same render, next to `v3b_nom` (`var/v3b_high/<sid>`, about 15 MB per scene, CPU, about 25 s). Train and bowl scenes: nominal only.
The 64 CONFIRM plate scenes accepted before the switch were back-filled by the new finisher link (3 CPU shards at its start); `sensor_variants` / `variants_present` / `paths` in their rows are refreshed from the directories that exist.

**Chain and commands** (code dir `$S/poolwide/code_pw8` = code_pw7 (generator and QA unchanged, COMMIT a55b8c4e) + the plates-only overlay of git commit 9d52ce3a (the file `OVERLAY` in the dir; the running finisher link and the 4 h successor were started from earlier overlay versions that differ only in the batch `wait`): `eval/poolwide_ng2_{plate,manifest}.py`, `scripts/bouchet/ng2_*`; `config.env` points at it; the old finisher was replaced, running GPU tasks keep their own code copy):
```
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet"; CTL='bash /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/code_pw8/scripts/bouchet/ng2_ctl.sh'
$SSH "$CTL status"        # tail of STATUS, queue, accepted PLATE counts vs targets, bowl count (not counted), claims / ready / dead / retry
$SSH "$CTL stop"          # STOP file: no new claims, scenes in flight finish, the finisher drains and ends the chain
$SSH "$CTL resume"        # remove the STOP file (only while the chain is still running; after the chain ended use start)
$SSH "$CTL start"         # submit array + finisher when none is queued (after a stop / end)
$SSH "$CTL targets 300 100 300 && $CTL start"   # RESUME val + train after CONFIRM is complete (the chain ends by itself when CONFIRM reaches 300 accepted plate scenes: targets are now 300 / 0 / 0)
```
Re-plan again (not needed unless the plan runs out): `python -m eval.poolwide_ng2_plate plan ...` (arguments in its docstring; needs `$S/nightgen2/inputs/prep_cache.json`, CPU only, 3 min), upload, `bash ng2_plateonly_swap.sh <dir>` (atomic, running tasks untouched).
Rate and expected completion: at 21:31 EST the last hour had 49 accepted scenes of which 37 CONFIRM plates (12 GPU tasks running, two arrays; 0 plate QA rejects so far; plate renders take a median 686 s). The 212 plate scenes still missing at 21:40 EST then take about 4.3-5.7 h at 49-37 per hour, i.e. CONFIRM completes about 02:00-03:30 EST on 2026-12-04; roughly twice as long if the extra array ends and only 6 tasks run.
Guards unchanged: STOP file, all targets reached (a target of 0 counts as reached), scratch quota >= 70 %, kept data >= 350 GB with projection, generation failure rate > 1/3; plus the watchdog no longer submits an array when `squeue` fails. Self-terminating: when CONFIRM reaches 300 accepted plate scenes the workers stop claiming, the finisher drains, writes `report/family_report.json` and cancels the array and its own successor.
Not to be started automatically: val and train (targets 0). After CONFIRM the chain stays stopped until the `targets 300 100 300 && start` command above is run.

**For the CONFIRM capture re-render (track MAIN/confirmcap, read-only on `$S/nightgen2`).**
(a) Accepted PLATE CONFIRM scenes: `manifest.jsonl` rows with `status == "accepted" and set == "confirm" and dish == "plate"` (field `counts_toward_target` is the same condition); ready-made, refreshed by the finisher every ~15 min and at the end: `$S/nightgen2/lists/confirm_plate_accepted.txt` (scene ids, one per line) and `confirm_plate_accepted.jsonl`
(scene, attempt, recipe, recipe_requested, seed_arg, layout, gap_mm, stratum, dish, container, sensor_variants, paths). A rejected first attempt has its own row with `status: rejected` and the accepted retry (attempt 1, seed + 1000) its own accepted row: use the accepted one.
(b) Settled scene spec: `$S/nightgen2/gen/specs/<sid>/spec.json` (+ `container.npz`, `distractor_*.npz`); scan `$S/nightgen2/gen/scans/<sid>/` (`gt.json`, `frames.jsonl`, `meta.json`, RGB / depth of the stock 24 views); render-resolution depth `$S/nightgen2/gen/raw/<sid>/frame_*.npz` (kept: `--keep-raw`). These are exactly what `synth.lowring_batch` reads (`<root>/specs/<sid>/spec.json`, `<root>/scans/<sid>/gt.json` for the sampler attempt):
`python -m synth.batch --lowring T2 --from-settled $S/nightgen2/gen --root <out> --start <N> --seed <seed_arg> ...` with the per-scene arguments of `ng2_worker.sbatch` `gen_one` (`--assets $S/nightgen2/plan/assets_confirm.jsonl --mesh-plan $S/nightgen2/plan/plan.json --collision-cache $S/poolwide/collision_v2 --asset-rejects $S/poolwide/v2/asset_rejects_v2.json`, layout from the row: crowded = `--mesh-layout crowded --mesh-gap-mm 0.1 0.4`,
sparse = `--mesh-margin-mm 7 --mesh-items 2 4`, `--recipe v2` for recipe v2 scenes; `--seed` is the row's `seed_arg` = queue seed + 1000 x attempt; `--start` the scene number). NOT verified by me: that `--lowring T2 --from-settled` accepts `--recipe v2` together (the confirmcap agent must check the replay equality that lowring_batch asserts), and add `--keep-raw` or the raw frames of the T2 capture are deleted.
(c) Variants for any scan directory with the layout `<gen>/scans/<sid>` + `<gen>/specs/<sid>/spec.json` + `<gen>/raw/<sid>/frame_*.npz` (frame count equal to the scan's `frames.jsonl`): `python -m eval.lidarsim_make --gen <gen> --scenes <file with scene ids> --out <var root> --variants v3b_nom,v3b_high` (CPU, from `pipeline/`, env `$P/envs/thesis`, `PYTHONPATH=pipeline`, about 25 s per scene and variant;
output `<var root>/<variant>/<sid>`, existing variants are skipped). For the nightgen2 scenes: `$S/nightgen2/var/{v3b_nom,v3b_high}/<sid>`.

**Validation plate scenes queued to start unattended (2026-12-04 00:03 EST = 2026-12-03 23:03 CST; owner's request: a fresh development set).** CPU job `ng2_valstart` = Slurm job **35663538** (day, 1 core, 11 h limit, ends by itself at 10:48 EST at the latest; `scripts/bouchet/ng2_valstart.sbatch`, copy `$S/poolwide/ng2_valstart.sbatch`).
* **Starts** when `$S/confirmcap/ctl/DONE` exists (written by `ccap_ctl` when the T2 renders, QA and lists are done) OR at cluster time 2026-12-04 08:35 EST (07:35 CST), whichever first. Then it (1) waits until no `ng2_gen` / `ng2_fin` job is queued or running, i.e. the CONFIRM chain has ended by itself (a still-running finisher link would rewrite `sets_done` with its old targets and its last step cancels `ng2_gen`; if the chain is still alive at the job's own limit, NOTHING is changed), (2) refuses when `$S/nightgen2/STOP` exists, (3) moves left-over `state/retry/*.todo` of any set other than val to `state/retry_parked/` (`next_sid` serves retries before the queue and ignores `sets_done`, so a CONFIRM retry would add a scene after the freeze), (4) runs `ng2_ctl.sh targets <T> 100 0` with T = min(300, accepted CONFIRM plate scenes), (5) checks `config.env` / `sets_done`, runs `ng2_ctl.sh start`, checks that an `ng2_gen` and an `ng2_fin` job exist (one retry of `start`).
* **Changed against the documented resume command** (`targets 300 100 300`): train 0 (not generated, as asked) and the CONFIRM target is `min(300, accepted)`, so CONFIRM is closed and never re-opened (with T = 300 this is the documented value). Safety by reading `ng2_ctl.sh` / `ng2_lib.sh` / `ng2_worker.sbatch` / `ng2_fin.sbatch`: a target of 0 counts as reached (the set goes into `sets_done`, `claim_from` skips its lines: 0 train scenes); the queue holds 116 plate val lines (target 100 accepted; a rejected first attempt gets one retry); the job runs only after the chain ended, so no CONFIRM scene is in flight, and `targets` (which truncates and rewrites `sets_done`) cannot race a worker. Run from inside a Slurm job: `start` uses only `sbatch` / `squeue` / `$USER`; the job unsets every `SLURM_*` / `SBATCH_*` variable before calling it (`sbatch --export=ALL` inside it would otherwise pass this job's allocation variables on). Idempotent: lock directory + `done` marker in `$S/poolwide/ng2_valstart.state`; a second instance waits for or sees the first and does nothing.
* **Tested**: `VS_DRY=1 VS_TRIGGER_NOW=1` on the live state (decisions only; it would wait for the chain and park the one CONFIRM retry then pending), and the whole real path (trigger, lock, `targets` through the real `ng2_ctl.sh`, verification, a stub `start`, done marker, second instance no-op) on a throw-away copy of the state; the real `targets` + `start` on the real chain have NOT been run (they cannot be while CONFIRM generates).
* **Log / progress / cancel**: log `$S/poolwide/ng2_valstart.log` (what it did, then `ng2_ctl.sh status`); once started, `bash $S/poolwide/code_pw8/scripts/bouchet/ng2_ctl.sh status` (accepted val plates `val n/100`; manifest rows with `set: val`; lists `$S/nightgen2/lists/val_plate_accepted.{txt,jsonl}`; STATUS here). Cancel before it triggers: `scancel -n ng2_valstart` (nothing was changed yet). After it started: `ng2_ctl.sh stop` (STOP file, in-flight scenes finish) and `scancel -n ng2_gen`. Val scenes are a development set (not sealed); nothing was looked at or scored.
* **NOT arranged: the low-ring (T2) second captures of the val scenes.** From `docs/CONFIRM_CAPTURE.md` and the code: `confirmcap_render.sbatch` / `confirmcap_cpu.sbatch` already take `SRC=rows:<file>` and `OUT=<other root>`, but `eval.confirmcap.accepted_plate_confirm` hardcodes `set == "confirm"` (so a val rows file has to be produced by a new `--set val` option or by hand), the lists / summary stage cross-checks against the CONFIRM list, and the controller `confirmcap_ctl.sh` and `confirmcap_chain.sh` are CONFIRM-specific (paths under `$S/confirmcap`, job prefix `ccap_`). So a val T2 run needs a small code change plus its own output root; I have not tried it, treat it as open.
