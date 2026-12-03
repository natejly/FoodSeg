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
