# The simulated dataset: how the scans were generated, the sets, the sensor and capture models

Part of the writeup kit (`docs/writeup/README.md`). Written for a reader who has never seen the project. Every number names the committed file it comes from; numbers in the statistics tables (section 10) are written by a script into marked blocks and checked by a test. Internal labels of the project appear once in brackets next to the reader's name.

**Status.** All 14 sections are written. Open slots: PENDING in section 9.5 (the sealed scoring of the second sealed set, not yet done) and the items of section 14.1 that the documents do not record. The generated tables of section 10 are written by `pipeline/tools/writeup_dataset_stats.py`; the number check `pipeline/tools/writeup_numcheck.py` passes on the whole file.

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

Sources: `pipeline/synth/spec.py`, `pipeline/synth/lidar.py`, `docs/SIZE_POLICY.md`, `docs/VAL_REPEAT.md`, `docs/TRAIN_DEV.md`, `docs/CONFIRM_CAPTURE.md`, `docs/CONFIRM2_CAPTURE.md`, `docs/MF3D_SINGLE.md`, `docs/synthetic_data.md`

**What a simulated scan is.** A simulated scan is the record of a person walking once around a plated meal with an iPhone, produced entirely in software:

1. *A render.* Scanned meshes of real foods are set down on a simulated plate on a simulated table and photographed by a path-tracing renderer (Blender, Cycles) from a simulated hand-held camera path, 24 or more views of 1920 x 1440 pixels each (section 4).
2. *A simulated LiDAR depth channel.* From the render's exact depth, a sensor model produces what an iPhone depth sensor would report: a 256 x 192 depth map per view with noise, edge smearing, dropouts and a 0/1/2 confidence map (section 6).
3. *Simulated pose drift.* The camera poses stored with the scan are not the true ones: they are the true poses composed with a random walk with occasional jumps, as a phone's motion tracking reports them (section 6.4). The true poses are kept as ground truth.
4. *Ground truth.* Per food item: its exact volume, its instance masks in every view, labelled surface points of every object, the noise-free depth, the part of its surface no view sees, and the exact plate (section 7).

**Why simulation.** The true volume of every food item is known exactly, because it is the volume of a closed mesh. No such label exists for real meals. The project's own survey at the start of the work found no public data set that combines rendered plated food, exact volume labels and LiDAR-like depth (`docs/synthetic_data.md`, "The gap", compiled 2026-09-28, whose sentence reads "No public dataset combines rendered plated food + exact volume labels + LiDAR-like depth."; not re-checked for this kit). The sentence is about rendered data: real data with LiDAR and reference volumes exist, namely MADiMa '23 (20 real meals, iPhone 14 Pro LiDAR, per-item reference volumes; `docs/OPEN_ASSETS.md`, `docs/DATA_ATTRIBUTION.md`), against whose reference volumes the project evaluates its volume estimates (`results/madima/`). The price is that every result on these scans is a result on simulated scans: the food meshes are real scans of real foods, but the plate, the table, the light, the camera path, the depth sensor and the pose drift are models (section 12 lists what the models do not contain).

**What is real.** Only the food geometry and textures (scans of real foods, section 2) and the numbers used to set the sensor model (section 6.6). Two weighed real scans of two foods exist elsewhere in the project; they are not part of the data set described here.

**Sets.** Table 1.1 lists every set of scans with its role. A *plate* is one scene (one plate with its food). All sets are plates only: bowls are out of scope (section 3.1). "Development" means the plates were looked at or scored before and selection may have used them; "sealed" means the plate list was fixed before any pipeline output on it existed and the set was scored once; a sealed set becomes development data once it has been scored. Counts are in Table 10.1 (generated); section 9 describes each set.

| set (reader's name [internal label]) | plates | captures per plate | sensor models | role | section |
|---|---|---|---|---|---|
| older development plates [D] | 21 | standard, low-ring, complete-coverage (64 frames, and its 48-frame subset) | iPhone LiDAR model | development | 9.1 |
| validation plates [C] | 95 | standard, low-ring, two repeats of the low-ring capture (the second capture passed on 93 plates and the third on 93; 92 plates have all three) | iPhone LiDAR model; second sensor model nominal and high for the standard and low-ring captures (none for the repeats) | development | 9.2 |
| train development plates [B] | 118 | standard, low-ring | iPhone LiDAR model; second sensor model nominal and high | development | 9.3 |
| first sealed set [A, CONFIRM-1] | 285 | standard, low-ring | iPhone LiDAR model; second sensor model nominal and high | sealed test, scored once; development since | 9.4 |
| second sealed set [CONFIRM-2] | 200 (primary list; 253 pass all captures) | standard, low-ring, two repeats of the low-ring capture | iPhone LiDAR model; second sensor model nominal and high | sealed, not scored | 9.5 |
| single-food sets [EASY-single, development and held-out objects] | 51 development, 28 held-out | standard, low-ring, complete-coverage | iPhone LiDAR model; second sensor model nominal | development (51); held out (28) | 9.6 |

Table 1.1. Sources of the counts: `docs/SIZE_POLICY.md` section 0.3 (sets D, C, B, A and their cells), `docs/VAL_REPEAT.md` section 3.1 (repeats of C), `docs/TRAIN_DEV.md` section 4 (B), `docs/CONFIRM_CAPTURE.md` section 6.7 (A), `docs/CONFIRM2_CAPTURE.md` section 4.1 (CONFIRM-2), `docs/MF3D_SINGLE.md` section 2.6 (single-food sets). The sensor-variant columns are explained in section 6; the captures in section 5.

## 2. Assets: food meshes, plates, tables, lighting

Sources: `docs/DATA_ATTRIBUTION.md`, `docs/OPEN_ASSETS.md`, `docs/POOL_WIDENING.md`, `docs/NIGHTGEN.md`, `docs/synthetic_data.md`, `docs/TRAIN_DEV.md`, `docs/CONFIRM2_CAPTURE.md`, `docs/MF3D_SINGLE.md`, `pipeline/synth/mesh_place.py`, `pipeline/synth/fetch_assets.py`, `pipeline/synth/spec_hard.py`, `pipeline/synth/batch.py`, `results/poolwide/v2/SPLIT_v2.json`

### 2.1 Food meshes: MetaFood3D

Source and licence (`docs/DATA_ATTRIBUTION.md`): MetaFood3D, "3D Food Dataset with Nutrition Values" (arXiv:2409.01966, 2024), licence CC BY-NC 4.0; the repository holds no mesh, texture or render of it, only tables derived from it. What the archive holds (`docs/POOL_WIDENING.md` section 1, 2026-12-03): 637 objects in 108 categories, scanned with a Revopoint turntable scanner (`docs/synthetic_data.md`, "MetaFood3D as downloaded", checked 2026-10-11), each a mesh with a texture, plus a nutrition sheet with the weight, energy and macronutrients of the scanned portion and a volume column.

*Real-world size.* The meshes are in metres with the up axis Z and rest on z = 0 (`docs/synthetic_data.md`, same section); the generator never rescales them to a "typical" size: it imports them at real size and applies a serving scale drawn uniformly between 0.95 and 1.05 (`pipeline/synth/mesh_place.py`, `SCALE_RANGE`; the production command passes `--mesh-scale 0.95 1.05`, section 13). A check over all 637 objects found raw extents from 1.3 to 30.6 cm (median 10.7 cm), consistent with metres for every file (`docs/POOL_WIDENING.md` section 5).

*Which meshes can be used.* The scene generator needs the exact volume of a closed mesh. Only some of the 637 objects are usable (`docs/POOL_WIDENING.md` section 1): 282 are watertight under the project's weld rule; 355 are open. Open meshes were closed by a repair study when the closure added almost no volume (median 0.0 %, `docs/POOL_WIDENING.md` section 0, finding 2), and a mesh is used only if it passes a set of filters (a closed mesh; a volume within 15 % of the nutrition sheet; a density of 0.25 to 1.3 g/mL; at most 22 cm and 700 mL; not a bowl scan; not a category of liquids, piles or purees; no colour or black-hole defect on a preview). The result is the mesh pool described in 2.2.

*How good is the volume label.* The volume label of a mesh is the volume of the closed mesh. The nutrition sheet's volume column is, for 259 of the 282 closed meshes, equal to the mesh volume within 0.1 % (`docs/POOL_WIDENING.md` section 5): the sheet volume is derived from the same mesh, so agreement with the sheet is not an independent check of the volume. The only independent quantity is the weight; density (weight over volume) was audited, and 47 of the 345 meshes of the pool are marked `mass_suspect` (a weight out of line with its category or with the sheet's own energy values): fine for volume, not for calorie truth. No mesh volume was checked against a physical measurement (`docs/POOL_WIDENING.md` section 8).

### 2.2 The mesh pools and how they changed

| pool | when | usable meshes | categories | split (train / validation / held-out meshes) | source |
|---|---|---|---|---|---|
| older pool (nightgen v1) | 2026-12-02 | 51 (35 plus 16 down-ranked) | 48 | 33 / 7 / 11 meshes; 32 / 7 / 9 categories | `docs/NIGHTGEN.md` "Asset pool and split"; `docs/POOL_WIDENING.md` section 0 |
| widened pool (pool v2), first proposal of the split | 2026-12-03 | 345 (257 plus 88 down-ranked) | 75 | 216 / 47 / 82 meshes; 45 / 11 / 19 categories | `docs/POOL_WIDENING.md` section 0 |
| widened pool, split as revised before any scene was generated | 2026-12-03 | 345 | 75 | 176 / 34 / 135 meshes; 35 / 7 / 33 categories; 34 / 6 / 27 families | `docs/POOL_WIDENING.md` section 9; generated Table 10.6 |

Table 2.1. The older pool came from the objects of an earlier orbit data set (299 of the 637 objects had been looked at; `docs/POOL_WIDENING.md` section 0, finding 1). The widened pool added 120 of 147 extra closed meshes and 174 of 203 repaired open meshes (27 and 27 were rejected on a preview sheet; `docs/POOL_WIDENING.md` section 0). The split unit is the *family*: a food category with near-identical categories merged so that, for example, chicken nuggets, breasts, tenders, thighs and wings never straddle the split (`docs/NIGHTGEN.md`, `docs/POOL_WIDENING.md` section 6). A *down-ranked* mesh is served by the generator but flagged (dull, dark, oversized, tiny or large texture or shape).

*The revision of the split.* The first proposal for the widened pool held out 7 families the older pool had never used ("fresh" families), far below the 20 wanted for the first sealed set. Before any scene was generated, every fresh family that the placement rules can serve (at least one mesh that fits a plate or a bowl) was moved from train or validation to held-out: 14 families moved, so that the held-out group has 21 fresh families (`docs/POOL_WIDENING.md` section 9; the record is the `revision` field of `results/poolwide/v2/SPLIT_v2.json`). Consequences stated in that document: the validation group is narrow (only 5 of its 6 families are placeable), and the train group holds almost no fresh family, so the 21 fresh families enter training only after the first sealed scoring.

*Which meshes may appear in which set.*

| set | meshes allowed | rule and source |
|---|---|---|
| older development plates [D] | not restricted by the split | built before the split existed; the plates mix meshes of all groups (`docs/NIGHTGEN.md`, "Existing evaluation scenes ... the rest mix splits"); the mesh list is not restated here |
| validation plates [C] | validation-group meshes of the widened pool | scene generator receives only the assets of its own group (`docs/NIGHTGEN.md`; `docs/POOL_WIDENING.md` section 9) |
| train development plates [B] | train-group meshes of the widened pool | `docs/TRAIN_DEV.md` section 1: all 9 pairwise intersections of the three groups are empty at the level of meshes, categories and families |
| first sealed set [A] | held-out-group meshes only (135 meshes, 33 categories, 27 families) | `docs/POOL_WIDENING.md` section 9 |
| second sealed set [CONFIRM-2] | the same held-out meshes and families as the first sealed set | `docs/CONFIRM2_CAPTURE.md` section 1.1: the asset and family files are byte copies of the first set's |
| single-food sets | any group: plate-eligible, not down-ranked meshes of the widened pool, and 6 open-licence foods; split into development and held-out objects by category | `docs/MF3D_SINGLE.md` sections 0.3 and 0.6 |

Table 2.2. Consequence stated plainly: the second sealed set uses the same meshes, the same categories and the same families as the first; what differs is the draw of scenes (section 3.4) and the random seeds, not the food. What this means for a generalisation claim: the fit rows of the next configuration are the first sealed set's rows outside the 11 held-out families [HOLD] plus the train development plates (`docs/SIZE_POLICY.md` section 0.3), so for the 16 families that are not HOLD the second sealed set shows new arrangements of the same foods whose first-set rows were in that fit; only the 11 HOLD families were not read when the next configuration was selected (section 9.4). Generated Table 10.5 counts the families the plate sets have in common (the older development plates share 5 families with the first sealed set, the validation and train development plates share none with it or with each other).

*Three meanings of "held out" in this file.* The held-out group is the test split of the mesh pool: 135 meshes, 33 categories, 27 families (Table 10.6), the group both sealed sets are drawn from. The held-out families [HOLD] are 11 of those 27 families, set aside after the first scoring (section 9.4). The held-out single-food objects are the 28 test objects of the single-food set (section 9.6). Where the text says only "held-out meshes" it means the first of the three.

### 2.3 Everything else in a scene

*Two scene styles.* The generator draws a scene style first, for every scene: the cafeteria style with probability 0.25, otherwise the home style (`pipeline/synth/spec_hard.py`, `_sample_scene_hard`: `style = "cafeteria" if rng.random() < 0.25 else "home"`; the code's comment on the cafeteria style reads "Nutrition5k-like: white plate on a tan board under ceiling light"). The style is stored as `style` in the `spec.json` of the scene and changes the plate outline, the table, the light, the objects on the table and whether a glass-pane rig is built (Table 2.3). Every probability in the table is a constant in the generator code. No study document named in this file records a source for them (`docs/OPEN_ASSETS.md` mentions the cafeteria style only to say that its scenes keep a procedural dish), so they are design choices of the generator, not estimates from real scenes; only the dimensions of the rig were measured, on Nutrition5k overhead frames, according to the docstring of `rig_look`.

Table 2.3. The two scene styles as the code draws them. Where a probability is given for the styles it is the probability inside that style.

| parameter | home style (0.75 of scenes) | cafeteria style (0.25 of scenes) | code |
|---|---|---|---|
| plate outline | rounded square (superellipse exponent drawn from 3.5 to 6.0) with probability 0.55, otherwise round | rounded square with probability 0.85, otherwise round | `sample_container`, `p_square` (`pipeline/synth/geometry.py`; the two values are set in `_sample_scene_hard`) |
| table surface | with probability 0.7 a photographed texture (kind wood 0.5, cloth 0.3, stone 0.2, then one texture of that kind), otherwise a plain colour from a list of 6 | with probability 0.55 a texture from the 7 light tan wood textures (`TAN_WOODS`), otherwise a plain colour | `P_PBR`, `KIND_P`, `_table_look` |
| hard key light | with probability 0.6: a window's sun (0.65 of the keys; in 0.3 of those a window-frame or blinds pattern) or a ceiling spot (0.35) | with probability 0.25: a window's sun without pattern; never a spot | `lighting`, `_hard_light` |
| hand shadow over the table (the hand is not visible, it only casts a shadow) | probability 0.3 with a hard key, 0.12 without | probability 0.2 | `lighting`, `_hand`; `render.py` (shadow caster invisible to the camera) |
| environment map | one of the 31 maps: a studio map (5 of them) with probability 0.1, otherwise one of the other 26; the map's strength is lowered when there is a hard key | one of the maps of `CAFE_HDRIS` (5 names) with probability 0.5, otherwise none | `lighting` |
| other lights | ceiling area light (0.25 with a hard key, 0.5 without), a softer window light at the side (0.4 without a hard key, always when there is no map), a small lamp (0.25) | one overhead area light, a second one with probability 0.6 (an LED downlight with probability 0.4) | `lighting` |
| board, tray or placemat under the plate | with probability 0.25 (board, placemat, paper, slate) | with probability 0.70 (tray or board), but not when the rig is built | `mat_look` |
| objects on the table | none with probability 0.45, otherwise 1 to 3 drawn from 12 kinds | none with probability 0.70, otherwise 1 to 3 drawn from 8 kinds | `distractors` |
| glass-pane rig (the Nutrition5k capture rig seen from above) | never | with probability 0.85 | `P_RIG`, `rig_look`, `push_outside_rig` |

*What the table gives over all scenes.* The generator's expectation, by arithmetic from its probabilities and with the style drawn independently of the other choices, is 0.25 of scenes in the cafeteria style; a rounded-square outline in 0.75 x 0.55 + 0.25 x 0.85 = 0.625 of the plates; a hard key light in 0.75 x 0.6 + 0.25 x 0.25 = 0.5125 of scenes (the 0.6 of the home style alone is not the share over all scenes); the glass-pane rig in 0.25 x 0.85 = 0.2125 of scenes; a photographed table texture in 0.75 x 0.7 + 0.25 x 0.55 = 0.6625 of scenes; no object on the table in 0.75 x 0.45 + 0.25 x 0.7 = 0.5125 of scenes. These are the generator's expectations, not realised shares. Realised shares are recorded for one set only: the 21 older development plates [D] (generated Table 10.10, from `results/dataset_scenestyle/D_plates.csv`: 5 plates in the cafeteria style and 16 in the home style, 17 rounded-square outlines, 8 with a hard key light, 5 rigs, 13 photographed table textures). For the validation, train development, first sealed and second sealed plates the realised shares are not recorded in a committed file: the `spec.json` of each scene holds them and these files are on the university cluster. The second sealed set was not opened for this file.

*Plates.* Plates are procedural: a lathe-built profile (flat well, one slope up to a rounded lip) whose outline is round or a rounded square (Table 2.3), with a glaze material, sized by the generator to the food it carries (`docs/MF3D_SINGLE.md` section 0.4; `pipeline/synth/spec_hard.py`, `glaze`, `dish_colour`). The production command uses procedural plates only (`--mesh-real-dish-p` has its default 0.0, `pipeline/synth/batch.py`). A scanned real dish is an opt-in option of the generator (Google Scanned Objects dishes, `docs/synthetic_data.md`, 2026-10-13, `docs/OPEN_ASSETS.md`) that none of the sets of this chapter uses. A food is placed on a plate only if it passes the plate rule: volume at most 250 mL and footprint radius times 1.05 at most 0.099 m (`pipeline/synth/mesh_place.py` `MAX_VOL_ML`; `docs/MF3D_SINGLE.md` section 0.3).

*Table surface and light.* With the probabilities of Table 2.3 the table surface is a photographed texture drawn from the generator's list of 38 surface textures (29 wood, 4 cloth and 5 stone), otherwise a plain colour; the light includes a real indoor environment map drawn from a list of 31 (`pipeline/synth/fetch_assets.py`, `SURFACES` and `HDRIS`; both from Poly Haven, licence CC0, `docs/OPEN_ASSETS.md` section 2). So the table is a texture of the list of 38 in only about two thirds of scenes (0.6625 expected, see above). The surface also carries wear (stains, crumbs, scratches, smudges, sometimes a glossy top; `table_extras`). The light is an environment map plus man-made light as Table 2.3 gives it: a hard key light (a window's sun or a ceiling spot, with crisp shadows; a window-frame pattern only on a window's sun in the home style) in 0.5125 of scenes by the generator's expectation, a hand shadow, ceiling and window area lights and a small lamp, with colours from warm tungsten to cool daylight (`pipeline/synth/spec_hard.py`, `lighting`).

*Table objects.* Scenes may carry non-food objects on the table (cutlery, chopsticks, glasses, mugs, bottles, shakers, napkins, a phone, a board; label 253 in the masks): none or 1 to 3 of them, with the probabilities of Table 2.3. One possible kind is `plate2`, another dish (empty or pushed aside, "mostly out of frame" in the code's comment), so a scene can hold a second dish besides the plate that carries the food. The objects are partly procedural and partly real scanned objects (`pipeline/synth/spec_hard.py`, `distractors`; `docs/synthetic_data.md`, "Hard preset" and 2026-10-13; the object types that appear as causes of gate failures are in `docs/TRAIN_DEV.md` section 4 and `docs/VAL_REPEAT.md` section 3.2). They matter for capture quality: a tall table object next to the plate is the recorded cause of the low-ring gate failures (section 8).

*Open-licence assets.* A separate, opt-in pool of CC0 and CC BY assets (12 accepted Poly Haven foods, 9 + 3 dishes, 31 environment maps, 7 + 36 table textures) was built for the generator (`docs/OPEN_ASSETS.md` section 3, "Counts"); of these only 6 foods enter any set, the single-food set (`docs/MF3D_SINGLE.md` section 0.3). Their mass is not a measurement (a default density of 0.80 g/mL in `docs/CONFIRM2_CAPTURE.md` section 1.4, 0.9 g/mL in `docs/MF3D_SINGLE.md` section 0.4: the two documents differ on this default, see section 14), so they carry volume truth only.

### 2.4 Licences

| asset | licence | what is in the repository | source |
|---|---|---|---|
| MetaFood3D meshes, textures, nutrition sheet | CC BY-NC 4.0 | tables derived from it (volumes, weights, names) and three point-cloud files; no mesh, texture or render | `docs/DATA_ATTRIBUTION.md` |
| Poly Haven models, environment maps, textures; ambientCG materials | CC0 | nothing (renders appear only as figures outside the repository) | `docs/OPEN_ASSETS.md` section 2 |
| Google Scanned Objects dishes; YCB objects | CC BY 4.0 | nothing | `docs/OPEN_ASSETS.md` section 2; `docs/synthetic_data.md` (2026-10-13) |
| Foodkit / VolE | CC BY 4.0 | numbers only; used for a density comparison, not for scenes | `docs/OPEN_ASSETS.md` sections 2 and 4 |
| MADiMa '23 volume data set | CC BY-NC 4.0, research only | the project's estimates and errors only | `docs/DATA_ATTRIBUTION.md` |

Table 2.4. Renders and anything that shows a mesh stay outside the public repository (`docs/writeup/` rules); an attribution line per image set is in the licence note of the assembled kit.

## 3. Scene composition

Sources: `docs/NIGHTGEN.md`, `docs/POOL_WIDENING.md`, `docs/CONFIRM2_CAPTURE.md`, `docs/CONFIRM_CAPTURE.md`, `docs/TRAIN_DEV.md`, `docs/SIM_V2.md`, `docs/PLATING.md`, `docs/LOW_RING.md`, `docs/REAP_CHECK.md`, `docs/MF3D_SINGLE.md`, `pipeline/eval/nightgen_plan.py`, `pipeline/eval/poolwide_ng2_plan.py`, `pipeline/synth/mesh_place.py`, `pipeline/synth/segbench_plan.py`, `pipeline/synth/simv2.py`, `CLAUDE.md`

### 3.1 Plates only

All sets of this chapter contain plates only. The rule is the project owner's scope decision of 2026-12-03 (`CLAUDE.md`, "Scope: plates only"): bowls are out of scope, no bowl scenes are generated, headline numbers are for plate scenes, and a bowl number may appear only as a labelled aside when it already exists. an amendment at the end of section 0 of `docs/LOW_RING.md` records that this was a scope change by the owner and not a choice made after seeing results, and `docs/POOL_WIDENING.md` section 10 adds that GPU time was the scarce resource, so everything not yet rendered became a plate scene. The older chain had generated bowl scenes before the rule (the older development set has 21 plates and 19 bowls, `docs/LOW_RING.md` section 0.5; the first sealed chain kept 47 accepted bowl scenes, never counted, `docs/POOL_WIDENING.md` section 10 and `docs/REAP_CHECK.md` section 3.1); they are not in any set of Table 1.1. The owner's own stated reason is recorded only in these terms: see section 14.

### 3.2 What a scene holds

A scene holds 2 to 7 scored food items on one plate (the older development plates 2 to 5, the first sealed set 2 to 7: generated Table 10.1). The number of items per plate is set by an area budget: the footprints of the items (convex hull areas, with a clearance) may cover at most 140 cm2 on a crowded plate and 80 cm2 on a sparse plate (`docs/NIGHTGEN.md`, "Scene mix"), and one kind of food may take at most 55 % of the plate when there are two or more kinds (`pipeline/eval/nightgen_plan.py`, `BUDGET`; `pipeline/synth/mesh_place.py`, `GROUP_SHARE`). A food with small pieces is served as 2 to 5 copies of the same mesh (`MAX_COPIES`). Items sit in the pose in which they were scanned (flat side down, with a random rotation about the vertical), at free spots of the plate, and are then settled by physics (section 4.1). Items are placed in one layer: none is put on another, and the footprints at the start do not overlap (`pipeline/synth/mesh_place.py` docstring: "nothing overlapping, nothing tumbling"; the crowded layout leaves gaps of the order of 0.1 mm, section 4.1). That does not guarantee that items never touch or overlap after settling: the physics has no contact stress between bodies (section 4.2), a settled scene is rejected before it is rendered only when two items interpenetrate deeper than 4 mm (`PEN_MM` in `pipeline/synth/mesh_place.py`), and the generation gate warns at a penetration depth of 4 mm and fails above 6 mm (`B1_depth_mm` in `pipeline/synth/qa_geom.py`, Table 8.1). The opt-in "untidy plating" mode of `docs/PLATING.md` (tilted, leaning and stacked items) is a separate benchmark, in which untidy plating made the volume pipeline about 5 points of median per-item error worse and did not restore a touching penalty (`docs/PLATING.md`, status line); it is not used by any set here.

### 3.3 Strata, layouts and recipes

*Strata* (`docs/NIGHTGEN.md`, "Scene mix"; `pipeline/eval/nightgen_plan.py`, `scene_items`). Each planned scene belongs to one of four strata, cycled so that each holds about a quarter of the scenes:

| stratum | what is drawn | layout |
|---|---|---|
| mixed | 3 to 7 different foods | crowded |
| duplicates | 2 to 5 copies of one small food plus 1 to 3 other foods | crowded |
| lookalike | 3 or 4 foods of similar mean colour (a largest pairwise colour distance of at most dE 14 at first, relaxed stepwise up to dE 50 when the pool is small) | crowded |
| sparse | 2 to 6 foods | sparse |

Table 3.1. *Crowded* layouts place items with a gap of 0.1 to 0.4 mm between footprints (items touch), *sparse* layouts keep a 7 mm clearance (`docs/NIGHTGEN.md`; `docs/CONFIRM_CAPTURE.md` section 2). When a small pool cannot build a stratum, the planner falls back to a simpler one and records both the planned and the built stratum (`docs/NIGHTGEN.md`).

*Recipes v1 and v2.* Two scene families run in every chain, drawn separately with their own scene ids and seeds. Recipe v2 is a bundle of six opt-in realism fixes to the camera and sensor model (`docs/SIM_V2.md`, written 2026-12-03; `pipeline/synth/simv2.py`):

| flag | what recipe v2 changes | evidence tying it to real scans (all from 2 real plate scans) |
|---|---|---|
| `fx` | focal length 1607 px at 1920 px width (v1: 1440), plus the existing 2 % jitter | real scans 1607 px (`docs/SIM_V2.md`, validation table) |
| `traj` | camera path: elevation centred at 68 deg (N(68, 8), clipped to 52-82 deg), 8 % near-overhead frames (v1: 15 %), ring arc 200 to 370 deg (v1: 288 to 360), pose drift rescaled per unit time | real elevation median 69.6 deg, arc 228 and 370 deg |
| `rot` | rotation step of the pose drift halved | pose statistics moved toward real on the same views, two moved the wrong way |
| `clutter` | no crumbs, fewer table scratches and smudges, smaller bowl enlargement | not measured against real |
| `conf` | lower share of low-confidence depth pixels (logit constant -1.3) | weakly supported: 2 real scans, "chosen to remove most of the 4x excess, not fitted" |
| `meta` | exposure metadata 1/60 s with a slow exposure drift of at most about 0.2 EV | real metadata |

Table 3.2. Source of every row: `docs/SIM_V2.md` ("The fixes", "Validation", "Pose inconsistency", "Confidence map"). A recipe-v2 scene differs from the recipe-v1 scene of the same id and seed only through the flagged effects (`docs/SIM_V2.md`, "How a flag is selected"). The colour correction of `docs/SIM_V2.md` was left out of the bundle. How to tell the recipes apart in a scan: the scene id (older chain: v1 s91, s92, s93, v2 s95, s96, s97; first sealed chain, validation and train development: v1 s990xxx, s992xxx, s994xxx and v2 s991xxx, s993xxx, s995xxx; second sealed set: v1 s996xxx, v2 s997xxx; `docs/NIGHTGEN.md`, `docs/POOL_WIDENING.md` section 9, `docs/CONFIRM2_CAPTURE.md` header), the field `provenance.recipe` of `gt.json` (absent in v1), or an exposure duration of 0.016667 s (v1: 0.01 s, `docs/NIGHTGEN.md`).

### 3.4 The planner and the family-balanced draw

Scenes are not sampled at render time: a planner (`pipeline/eval/nightgen_plan.py`, `pipeline/eval/poolwide_ng2_plan.py`, `pipeline/eval/poolwide_ng2_plate.py`) writes the whole plan first (scene id, seed, stratum, layout, dish, the list of meshes and copies), and the generator is told to serve exactly that plan (`--mesh-plan`). The draw rule, from the code and `docs/POOL_WIDENING.md` sections 9 and 10:

1. *Within a scene.* Meshes are drawn with probability proportional to 1 / (1 + uses)^2, where `uses` counts how often the mesh was drawn so far, so that rarely used meshes are favoured; the foods of one scene are of distinct categories, and the footprints must fit the area budget of 3.2 (`pipeline/synth/segbench_plan.py`, `pick_weighted`).
2. *Family-balanced draw (widened pool).* The usage term is set so that families, not meshes, are equally likely: a family with 28 meshes is not drawn 28 times as often as a family with one (`docs/POOL_WIDENING.md` section 9; `pipeline/eval/poolwide_ng2_plan.py`, module docstring and the formula (1 + u_a)^2 = n_fam (1 + fam_items)^2 with a small per-mesh term so the meshes of one family rotate).
3. *The cap.* A family whose share of the items planned so far exceeds the cap is left out of the pool of the next scene: the cap is 10 % for the sealed sets and 12 % for the others, applied only when the pool has enough families for it to be feasible and after at least 40 items are planned (`pipeline/eval/poolwide_ng2_plan.py`, `build_set`, defaults `cap` 0.10, `cap_other` 0.12, `min_items_for_cap` 40).
4. *The selection rule.* The planner draws the whole set several times with different seeds and keeps the draw with the smallest maximum family share, then, among equals, the best coverage of fresh families (best of 8 for the first sealed set, best of 12 for the second; `docs/POOL_WIDENING.md` section 10; `docs/CONFIRM2_CAPTURE.md` section 1.2). The rule uses plan metadata only, never an image or an outcome.
5. *Train development plates.* A different, exact rule chose 150 of the 340 planned train plates: 75 per recipe, 18 or 19 per recipe and stratum, no family above 5 % of the items, maximising the sum over families of ln(1 + items) plus 0.02 per distinct mesh, solved as a mixed-integer program (`docs/TRAIN_DEV.md` section 1).
6. *Plan sizes.* The first sealed set was planned as 300 plates, 1279 items, 27 families of which 21 fresh (79.0 % of the items), maximum family share 7.3 % (`docs/POOL_WIDENING.md` section 10); the second as 270 plates, 1123 items, 27 families, 21 fresh (78.7 %), maximum share 7.1 % (`docs/CONFIRM2_CAPTURE.md` section 1.2).

Foods that are large for a plate (burrito, frankfurter sandwich, French toast, quesadilla, taco, peanut-butter sandwich) can only enter a scene as a companion in the duplicates stratum or through fallbacks and are therefore rare; `docs/POOL_WIDENING.md` (sections 9 and 10) calls three fresh families (corn dog, lasagna, mixed pasta dishes) unplaceable under the unchanged plate rules. That holds for lasagna and mixed pasta dishes: no item of either stands in any plate set of the committed tables, and `docs/CONFIRM2_CAPTURE.md` section 1.4 says the plate rule admits none of their meshes (above the plate volume limit). It does not hold for corn dog: two of its five meshes pass the plate rule through its box fallback (`results/mf3d/mesh_plate_eligibility.tsv`: `plate_eligible_hull` 0 and `plate_eligible_boxfallback` 1 for `corn_dog_1` and `corn_dog_2`), and 4 corn dog items stand in the train development plates (section 9.3; Table 10.4; `results/traindev/capture/item_table.tsv`; `docs/TRAIN_DEV.md` section 4). The two documents disagree, and the tables decide.

### 3.5 Scene ids and seeds

Scene ids encode the set: older chain v1 train / validation / held-out s91 / s92 / s93 and recipe v2 s95 / s96 / s97 (`docs/NIGHTGEN.md`); first sealed chain s990000 to s991999 with render seeds 991 and 992, validation s992200 to s993257, train development s994200 to s995369 (`docs/POOL_WIDENING.md` sections 9 and 10; `docs/CONFIRM2_CAPTURE.md` section 1.1); second sealed set s996000 to s997999 with seeds 997 and 998 (a retried scene uses seed + 1000); single-food scenes s998000 to s998078 (`docs/MF3D_SINGLE.md` section 0.7). A machine check shows that the second sealed set's ids and seeds clash with no earlier id or seed (`results/confirm2cap/plan/disjointness.json`, `docs/CONFIRM2_CAPTURE.md` section 1.2).

## 4. Physics and rendering

Sources: `docs/synthetic_data.md`, `docs/SIM_V2.md`, `docs/VAL_REPEAT.md`, `docs/POOL_WIDENING.md`, `docs/NIGHTGEN.md`, `pipeline/synth/mesh_place.py`, `pipeline/synth/mpm.py`, `pipeline/synth/looks.py`, `pipeline/synth/spec_hard.py`, `pipeline/synth/presettle.py`, `pipeline/synth/batch.py`, `pipeline/synth/render.py`, `pipeline/synth/camera.py`, `pipeline/synth/finalize.py`, `pipeline/synth/spec.py`, `pipeline/synth/simv2.py`, `ng2_worker.sbatch`

A scene becomes frames in three steps, all before any sensor model is applied: the items are placed on the plate (4.1), a physics simulation settles them (4.2), and a path-tracing renderer produces the frames of a camera path (4.3, 4.4). The depth channel, the exported camera poses and the ground truth are computed afterwards from these raw frames (sections 6 and 7). Every capture of a scene (section 5) is rendered from the same settled scene: the physics is run once per scene and never again.

### 4.1 Placing the items on the plate

The plan (section 3.4) fixes which meshes and how many copies a scene has. The generator then sets the items down one at a time, the item with the largest footprint first, using the convex footprint polygon of each mesh (`pipeline/synth/mesh_place.py`, `place_items`, `place_crowded`). An item stands in the pose in which it was scanned, flat side down, turned by a random angle about the vertical axis. A spot is free when the footprint lies inside the usable radius of the plate, the plate surface rises by at most 0.018 m under the footprint (`SLOPE_TOL_M`) and the footprint keeps the clearance of the layout from every footprint placed before it. A *sparse* layout draws free spots at random and keeps a clearance of 0.007 m (`MARGIN_M`). A *crowded* layout grows a cluster outward from the centre of the plate: the largest item sits near the centre and each further item is slid in along a ray aimed at the cluster until its footprint is at a gap, drawn from the range given on the command line (0.1 to 0.4 mm in all sets of this chapter, section 13), from its nearest neighbour; of three valid candidates the one nearest the centre is kept. A greedy packing can block itself, so it is repeated and the attempt that places most items wins (`place_best`, `place_best_crowded`); an item that still finds no spot is dropped from the scene and recorded as not placed (counted for the train development plates in section 9.3). The plate rules of 2.3 and 3.2 (volume, copies of small items, share of one food, at most 8 pieces in a scene, `MAX_PIECES`) are applied before placement.

### 4.2 Settling by physics

*What is simulated.* The placed items are settled by a particle simulation, the material point method in its moving-least-squares form (MLS-MPM; written in Taichi and run on a GPU: `pipeline/synth/mpm.py`). The solver was built to settle soft foods as well (sand, fluid and plastic material models, `docs/synthetic_data.md`, "Real online assets and physics", 2026-10-13); in the sets of this chapter every food is a scanned mesh (the generator's `--mesh-only` mode, section 13), so only its rigid-body part is used.

*Scans as rigid bodies.* Each scan is decomposed into at most 12 convex parts after decimation to 20k faces (CoACD, `docs/synthetic_data.md`, same section). Particles fill the parts at a spacing of half the grid spacing, only the skin of the body is kept and its density is scaled so that the body keeps its mass (nominal density 1000, `ITEM_PHYSICS` in `pipeline/synth/looks.py`). At every step the particles of a body are given the rigid motion with the same linear and angular momentum (`rigidify`), so a scan neither deforms nor breaks; the module docstring of `mpm.py` still calls scans "stiff elastic", the earlier model, and the code uses the rigid one. Bodies are coupled to each other and to the plate only through the shared background grid; they have no contact stress between them, so an overlap at the start would never be resolved by the simulation. Overlapping starts are therefore pushed apart before the fall (`separate_bodies`).

*Plate, table and settings.* The plate and the table are a height field that particles cannot enter, with Coulomb friction 0.6 (`FRICTION`) and gravity 9.81 m/s2. Grid spacing 0.002 m (`--dx` default of `mpm.py`; the generator coarsens it by a factor of 1.15 when a scene has too many particles). The time step is 0.3 grid spacings divided by the fastest wave speed, taken as at least 5 m/s. Velocities are damped at a rate of 2 per second during the first 60 % of the simulated time and then with a rate that grows linearly to 62 per second, to remove jiggle. Each item starts 0.003 m above the plate surface under it (`MESH_DROP_GAP_M` in `pipeline/synth/spec_hard.py`; `compact_drops` lowers each body, the lowest first, to just above what is under it, so the empty fall is skipped). The simulated time is 2.0 s in the production command (`--mpm-time 2.0`, `docs/POOL_WIDENING.md` section 7; the default of the option is 1.0, `pipeline/synth/batch.py`).

*After the simulation.* Each scan receives the rigid pose that best fits the final positions of its particles (a Kabsch fit); that pose is applied to the full-resolution mesh, so the physics proxy never enters the volume or the render. Volumes are those of the output meshes.

*Rest check.* Over the last 0.2 s of the simulation each body must have moved by at most 1.5 mm and turned by at most 2 degrees (`REST_WINDOW_S`, `REST_DRIFT_MM`, `REST_ROT_DEG` in `pipeline/synth/mesh_place.py`). Speeds are recorded (the limits 0.02 m/s and 0.5 rad/s are stored with the result) but do not decide, because the solver's grid velocity is noisy: the code comment reports 0.03 to 0.3 m/s on bodies whose centroid moves 0.00 to 0.2 mm.

*Checks before rendering.* A scene whose settled state shows a problem (an item off the plate, a volume mismatch, an item no view can see, two items penetrating each other by more than 4 mm, `PEN_MM`, or a body not at rest) is re-planned with the next attempt index in its random stream before anything is rendered (`pipeline/synth/presettle.py`, `settled_problems`; `pipeline/synth/batch.py`, `--max-attempts` default 3).

*Fallback.* Rigid bodies in Blender's own physics (Bullet) are the fallback, chosen by `--physics bullet` or used automatically when the MPM step fails for a scene (`pipeline/synth/batch.py`). The engine used is stored per scan in `gt.json` (`provenance.physics`); how many scans of the sets used the fallback is not recorded in any document read for this chapter (section 14). One CPU smoke run that fell back to Bullet is stated to be "not part of the evidence" (`docs/POOL_WIDENING.md` section 7).

### 4.3 The renderer

| setting | value | source |
|---|---|---|
| program | Blender 4.2.1, driven by BlenderProc 2.8, Cycles path tracer; one Blender process per scene | `pipeline/synth/render.py` (header), `docs/synthetic_data.md` ("Route A") |
| device | GPU; a render that fails on the GPU is repeated once on the CPU | `pipeline/synth/batch.py` |
| samples per pixel | 128 | `pipeline/synth/batch.py` (`--spp` default), `ng2_worker.sbatch` |
| light paths | at most 4 diffuse, 4 glossy and 4 transmission bounces, 8 in total, 8 transparent | `pipeline/synth/render.py` |
| image | 1920 x 1440 pixels (the scale `--res-scale` is 1.0) | `pipeline/synth/spec.py`, `pipeline/synth/batch.py` |
| colour | scene-linear, stored as 16-bit float; exposure and tone curve are applied later by the phone camera model (4.4) | `pipeline/synth/spec_hard.py` (`look`), `pipeline/synth/render.py` |
| depth | z-depth in metres (distance along the optical axis), antialiasing off so that an edge pixel never blends two depths, float32; non-finite values and values above 1e4 stored as 0 | `pipeline/synth/render.py` |
| identifiers | segmentation by category: 0 table and background, 1 to K food items, 253 table objects, 254 plate | `pipeline/synth/render.py`, `pipeline/synth/finalize.py` |
| clipping | 0.01 m to 20 m | `pipeline/synth/render.py` |
| depth of field | full-frame-equivalent f-number drawn from 8 to 16 per scene, focused on the middle of the plate at half the plate's height | `pipeline/synth/spec_hard.py`, `pipeline/synth/render.py` |
| denoising | not recorded | section 4.5 |

Table 4.1. The light is an environment map plus man-made light, the table and plate materials are textured and the table objects are in the scene (section 2.3). The renderer writes one file per frame with the colour, the depth and the identifiers, and a record of the final pose and the volume of every mesh as placed (`render_meta.json`), which the ground truth is checked against (section 7).

### 4.4 The camera: intrinsics, world frame, image chain

*Intrinsics.* The camera is a pinhole without lens distortion; lens effects are applied as image effects by the phone model below. The focal length is 1440 pixels at the width of 1920 pixels in recipe v1 (a placeholder, `pipeline/synth/spec.py`: "iPad K is a placeholder") and 1607 pixels in recipe v2 (the value of the two real reference scans, `docs/SIM_V2.md`), multiplied for each scan by 1 + N(0, 0.02). The principal point is the image centre plus N(0, 4 pixels) on each axis. One K is used for all frames of a scan (a real device varies it slightly with autofocus, `pipeline/synth/spec.py`, TODO comment). ARKit puts pixel centres at +0.5 and BlenderProc at integers; the renderer subtracts 0.5 from the principal point (`pipeline/synth/render.py`). The intrinsics of the depth channel are K scaled to 256 x 192 (section 6).

*World frame.* The render uses Blender's frame (Z up, table at z = 0, plate axis at the origin). A random yaw about the vertical axis and a random offset map it to an ARKit-like world (Y up), as an ARKit session starts wherever tracking began (`pipeline/synth/spec.py`, `world_to_arkit`). Camera axes are the same in both: +X right, +Y up, -Z forward. The camera paths are described in section 5.

*Image chain.* The linear frames are turned into the JPEG images of the scan by a phone camera model (`pipeline/synth/camera.py`, `PhoneCamera.process`, called from `pipeline/synth/finalize.py`) in the order a phone does it: lens softness, hand-shake blur (in 15 to 50 % of the frames of a scan, `motion_p`) and occasional slight defocus; auto-exposure metered once on every 4th frame of the scan and re-metering partly on each frame's own content, with a slow drift and a per-frame jitter of N(0, 0.06 EV) (`docs/VAL_REPEAT.md` section 1.1); shot and read noise; white balance with an illuminant-estimation error and a partial grey-world correction; local and global tone mapping; a small colour-matrix error; noise reduction and sharpening; JPEG with a quality drawn per scan from 84 to 95 and 4:2:0 chroma subsampling. A fifth of the scans (`p_degraded` 0.2) are drawn as poor captures with blur up to 6 pixels and more noise. All parameters are drawn once per scan, stored in `gt.json` (`phone_camera`) and varied smoothly from frame to frame. Recipe v2 adds exposure metadata of 1/60 s with a slow exposure offset (`docs/SIM_V2.md`, fix `meta`). The depth channel never passes through this chain: the depth sensor sees the clean render (section 6).

### 4.5 What is not recorded

* *Render denoising.* The render script sets no denoiser (`pipeline/synth/render.py`); whether the library's default denoising is on in the version used is not recorded in the repository. The cost plan of `docs/synthetic_data.md` assumes "OptiX denoise" and a review of 2026-10-14 recommends one (`docs/review_2026-10-14_synth_and_pipeline.md`); both are estimates, not records of a run.
* *Render seed.* The renderer exposes no Cycles seed (`docs/VAL_REPEAT.md` section 1.3): the 128-sample noise pattern of a frame cannot be reproduced or varied independently of the camera.
* *Evidence for the phone model.* The ranges of `PhoneCamera.sample` are the project's choices; no document records a fit of them to real phone images. The only real colour statistic is the chroma of the image centre of two real scans, which includes plate and table (`docs/SIM_V2.md`, validation table); there is no real reference for the colour of the food itself.
* *GPU of each render.* The GPU model that rendered a given stock capture is not in the manifest (`docs/CONFIRM_CAPTURE.md` section 6.6); section 11 gives what is known.

## 5. Capture protocols

Sources: `docs/LOW_RING.md`, `docs/VAL_REPEAT.md`, `docs/VAL_CAPTURE.md`, `docs/CONFIRM_CAPTURE.md`, `docs/CONFIRM2_CAPTURE.md`, `docs/MF3D_SINGLE.md`, `docs/SIM_V2.md`, `pipeline/synth/spec.py`, `pipeline/synth/simv2.py`, `pipeline/synth/lowring.py`

A *capture* is one simulated walk around a settled scene: a camera path of 24 to 64 frames with its own sensor noise and pose drift. A scene has one *standard capture* [T0, also called "stock"], rendered when the scene is generated, and may have further captures rendered afterwards from the same settled scene; the physics is not re-run (section 4), so all captures of a scene show the same food, plate, table, light and camera intrinsics. *Elevation* below is the angle of the camera above the table as seen from the plate centre (90 degrees = looking straight down).

| capture [internal label] | frames | camera path | sets that have it |
|---|---|---|---|
| standard capture [T0] | 24 | a hand-held ring around the plate and a short near-overhead pass (5.1) | every set |
| low-ring capture [T2] | 32 | the 24 standard frames unchanged, then 8 frames at 20 degrees elevation (5.2) | every set |
| repeat captures [rep2, rep3] | 32 each | the low-ring protocol walked again, with independent hand jitter and drift (5.3) | validation plates; second sealed set |
| complete-coverage capture [T6] | 64 | rings at 15, 30, 50 and 70 degrees and an overhead pass over the full circle; the standard frames are not included (5.4) | older development plates (with a 48-frame subset [T6s]); single-food sets |

Table 5.1. Which set has which capture: `docs/LOW_RING.md` section 1 (older development plates: arms T0, T2, T6s, T6 rendered and scored on the 21 plates), `docs/VAL_CAPTURE.md` section 0 and `docs/VAL_REPEAT.md` section 3 (validation plates), `docs/CONFIRM_CAPTURE.md` section 1 (first sealed set: standard and low-ring), `docs/TRAIN_DEV.md` (train development plates: standard and low-ring), `docs/CONFIRM2_CAPTURE.md` section 1.5 (second sealed set: standard, capture 1 = low-ring, repeats 2 and 3), `docs/MF3D_SINGLE.md` section 0.7 (single-food sets: T0, T2, T6). Other capture arms were designed or partly rendered in `docs/LOW_RING.md` (a swap of 8 ring frames for low frames [T1]; a low ring at 30 degrees [T3]; the steep orbit of recipe v2 alone [T4] and with the low ring [T5]; a 96-frame complete-coverage capture [T6x]); they were dropped by the study's priority order or rendered for 10 scenes or fewer, were not scored, and belong to no set (`docs/LOW_RING.md` section 1.9).

### 5.1 The standard capture

The camera path is drawn by `orbit_poses` in `pipeline/synth/spec.py`; recipe v2 changes the draws marked below (`pipeline/synth/simv2.py`, `docs/SIM_V2.md`).

| quantity | recipe v1 | recipe v2 |
|---|---|---|
| frames | 24 (`--views`) | 24 |
| near-overhead frames | 15 % of the frames, rounded | 8 % (`TOP_SHARE`) |
| ring elevation | one value per scan from U(36, 62) degrees, plus N(0, 3 degrees) per frame | per scan N(68, 8) clipped to 52 to 82 degrees, a linear slope along the arc U(-12, 12) degrees, a dip of 8 to 18 degrees in the low part of the ring in 35 % of scans; the elevation of a frame is clipped to 45 to 84 degrees |
| near-overhead elevation | U(76, 88) degrees | U(76, 88) degrees |
| ring arc | U(1.6, 2.0) times pi (288 to 360 degrees), random direction, random start azimuth | U(200, 370) degrees, random direction, random start azimuth |
| distance | such that the plate spans U(0.60, 0.90) of the image width, clipped to 0.25 to 0.45 m, then N(0, 5 %) per frame (near-overhead frames times 0.95); per-frame floor 0.235 m | the same with a floor of 0.28 m (per-frame floor 0.26 m) |
| aim point | the plate centre plus N(0, 12 mm) | the same |
| roll | N(0, 4 degrees) | the same |
| framing | a shift of the plate in the image U(-0.05, 0.05) of the image width per scan plus U(-0.04, 0.04) per frame | the same |
| duration | U(20, 40) s, frames evenly spaced in time | the same |

Table 5.2. Source: `pipeline/synth/spec.py` (`orbit_poses`; the docstring there quotes older ranges, the code is quoted here), `pipeline/synth/simv2.py` (`ELEV_MU`, `ELEV_SD`, `ELEV_LO`, `ELEV_HI`, `ELEV_SLOPE_DEG`, `LOW_VIEW_P`, `LOW_DIP_DEG`, `DIST_MIN_V2`, `TOP_SHARE`, `SWEEP_DEG`), `docs/SIM_V2.md` ("The fixes"). The hand-held jitter of each frame is drawn independently from frame to frame (an optional smoothing exists in the code and is off).

*Evidence behind the v2 values.* Two real scans of a plate with an iPad (207 and 292 frames at 15 frames per second) gave a median elevation of 62 and 77 degrees, an arc of 228 and 370 degrees, a distance of 0.29 and 0.33 m and a focal length of 1607 pixels (`docs/SIM_V2.md`, validation table and `pipeline/synth/simv2.py`); the v1 path had a median elevation of 47.8 degrees against 69.6 for the real scans. Two scans are an indication, not a distribution (`docs/SIM_V2.md`, first paragraph). The simulated captures have 24 frames, the real ones 207 and 292 (`docs/SIM_V2.md`, "Frames are 24 in all simulated scans (cost)").

### 5.2 The low-ring capture

*What it is.* The 24 standard frames, unchanged and in order, followed by 8 frames at about 20 degrees elevation spread over the same arc: azimuth along the scan's own ring arc plus N(0, 2 degrees), elevation 20 degrees plus N(0, 2 degrees) clipped to 4 degrees either way, distance the scan's own distance times (1 + N(0, 5 %)), aim, roll and framing jitter as in 5.1 (`docs/LOW_RING.md` section 0.3, `pipeline/synth/lowring.py`). Timestamps continue at the standard frame spacing. The scene, the 24 standard camera poses and the exported poses of those frames are the standard capture's.

*Why.* A ring of steep views leaves the underside of rounded foods unseen, and an underside that no view sees cannot be recovered from the depth maps; the largest remaining volume error of the first studies was this hidden underside plus the far side (`docs/LOW_RING.md` section 0.1).

*Rules the low frames obey.* A low camera must stay at least 0.20 m from the nearest point of the plate rim (the LiDAR is unusable at short range): the distance is raised in steps of 5 mm up to 0.50 m until this holds. The camera is at least 0.04 m above the table. A table object near the path is avoided by moving the frame along the arc in steps of 4 degrees up to 40 degrees; when no clear azimuth exists the frame is dropped (`RIM_CLEAR_M`, `DIST_MAX_M`, `CAM_Z_MIN_M` and the clutter margins in `pipeline/synth/lowring.py`). On the 40 older development scenes the rim rule raised the distance of 284 of 320 low frames (median distance of a low frame 0.33 m against 0.27 m for a standard frame) and 2 frames were moved for table objects (`docs/LOW_RING.md` section 0.3 amendments). On the first sealed set the low cameras stood 0.30 to 0.39 m from the plate with a rim clearance of at least 0.20 m (`docs/CONFIRM_CAPTURE.md` section 5).

*What the low frames look like to the sensor.* A low ray meets the plate at a grazing angle, so the LiDAR model gives these frames more depth error and more low-confidence pixels, and about 28 % of their pixels have no depth return (the room above the table has no geometry): the share of confidence-2 pixels is about 0.68 against 0.97 for standard frames (`docs/LOW_RING.md` section 0.3 amendments; `docs/CONFIRM_CAPTURE.md` section 5).

*What differs between the standard and the low-ring capture of one scene* (`docs/CONFIRM_CAPTURE.md` section 5): the per-frame noise draws of the 24 shared frames are independent (the generator's noise stream depends on the frame set); the exposure is metered over the whole scan, so the 24 shared images are developed with a slightly different exposure (mean luminance ratio 1.011, 1.050 and 1.061 on three validation scenes); a 32-frame scan accumulates more simulated pose drift than a 24-frame scan (section 6.4). Identical: the scene, the true and exported poses of the shared frames, the sensor parameters and the phone camera model.

### 5.3 The repeat captures

A repeat is the low-ring capture walked again by the same person with the same phone in the same session (`docs/VAL_REPEAT.md` section 1). The question it serves is how much a second and third scan of the same plate change the result, so the construction decides what is independent and what is held:

| independent in every repeat | held at the first capture's value |
|---|---|
| start azimuth of the walk | the scene, bit for bit (food, plate, table, table objects, light, intrinsics, depth of field) |
| hand jitter of position, aim and roll of every frame (24 + 8) | the device: LiDAR amplitude, persistent bias field and dropout parameters; drift step sizes and momentum; phone image parameters |
| the exported pose drift (a fresh walk and fresh jumps) | the person's scan-wide habits: ring elevation, framing distance, arc extent and direction, framing shift, duration |
| per-frame sensor noise, dropouts and confidence | |
| exposure and white-balance wander (the four phase parameters are redrawn; the per-frame jitter is fresh) | |

Table 5.3. Source: `docs/VAL_REPEAT.md` sections 1.1 and 1.2. The seed of a repeat is the scene's seed plus 1000003 times the repeat number (2 or 3), with a fixed tag 202612041 for the side streams (`docs/VAL_REPEAT.md` section 1.1). Every repeat is a deterministic function of the scene id and the repeat number.

*What the repeats under-represent* (`docs/VAL_REPEAT.md` section 1.3): the render noise (the renderer exposes no seed); device parameters, which differ between real scans (temperature, calibration state, where auto-exposure locks); the person's habits; the scene (nothing is re-plated or moved between scans). A repeat that fails a gate (typically because the camera path now passes close to a tall table object) is listed with its reason and not redrawn, so the lists of valid captures are conditional on a clear path (section 8). The document concludes that every omission makes the repeats more alike than real repeat scans would be, so a gain measured by combining them is a lower-bound-type estimate with respect to the modelled error sources, and says nothing about error sources the simulator does not contain.

### 5.4 The complete-coverage capture

The capture arm of the study "scan until coverage is complete" (the owner's direction of 2026-12-03, `docs/LOW_RING.md` section 0, amendments): 64 frames on rings at 15, 30, 50 and 70 degrees elevation and a near-overhead pass, with 14, 14, 14, 12 and 10 frames; each ring runs over the full circle, the rings run from low to high and the sweep direction alternates; the elevation of a ring frame is the ring value plus N(0, 2 degrees) clipped to 4 degrees either way (the near-overhead pass U(76, 88) degrees, distance times 0.95); distance, rim clearance, table objects, aim and jitter follow the low-ring rules. The standard frames are not included. A 48-frame subset [T6s] keeps the frames with index modulo 4 not equal to 3 (`pipeline/synth/lowring.py`, docstring; `docs/LOW_RING.md` section 0.3). The older development plates have the 64-frame capture and the subset for their 21 plates (`docs/LOW_RING.md` section 1); the single-food sets have it for every scene (`docs/MF3D_SINGLE.md` section 0.7). The study found that, on plates, the complete-coverage capture adds 0.008 of coverage over the low-ring capture and no measurable gain in volume error at the shipped sensing (`docs/LOW_RING.md` section 1.9; a development result on 21 plates, not restated here).

### 5.5 Not recorded

* Timing of a real capture in frames per second is not modelled: the frames are evenly spaced over a duration drawn once per scan (U(20, 40) s), whereas the real scans were recorded at 15 frames per second (`docs/SIM_V2.md`).
* The real arc, distance and elevation distributions rest on two scans (`docs/SIM_V2.md`); no document records a larger sample of real scans of plated meals.

## 6. Sensor simulation

Sources: `pipeline/synth/lidar.py`, `pipeline/synth/lidar_v3.py`, `pipeline/synth/lidar_v3_presets.json`, `pipeline/synth/simv2.py`, `pipeline/synth/finalize.py`, `docs/LIDAR_SIM_V3.md`, `docs/lidarsim_evidence_raw.md`, `docs/SIM_V2.md`, `docs/TRUEDEPTH_SIM.md`, `docs/synthetic_data.md`, `docs/LOW_RING.md`, `docs/VAL_REPEAT.md`, `docs/CONFIRM_CAPTURE.md`, `docs/CONFIRM2_CAPTURE.md`, `docs/MF3D_SINGLE.md`, `results/synth_v5/README.md`, `results/synth_v5/sensor_table.md`, `results/synth_v5/sensor_table_v2.md`

### 6.1 What the sensor models take and give

The sensor model of a scan starts from the exact z-depth of each render (1920 x 1440 pixels, section 4) and the true camera pose of the frame, and writes the channels of a scan in the format of the capture app (`pipeline/synth/finalize.py`): `depth` (256 x 192, float32, metres), `smooth_depth` (a second depth map of the same size), `conf` (256 x 192, uint8, values 0 low, 1 medium, 2 high confidence) and, as ground truth, `gt/depth_clean` (the exact depth at 256 x 192, section 7). The depth channel never passes through the phone camera model (section 4.4). The camera poses exported with the scan are the true poses with simulated drift (6.4). Three sensor models exist; two are used by the sets of this chapter:

| sensor model (reader's name [internal name]) | what it imitates | used by |
|---|---|---|
| iPhone LiDAR model [`iphone_v2`] | the dense 256 x 192 depth map of an iPhone or iPad LiDAR as ARKit reports it, built term by term (6.2) | every set (the scans as generated) |
| second sensor model [`lidar_v3b`], nominal [`v3b_nom`] and high [`v3b_high`] | the same device built the other way round: a sparse grid of 576 depth measurements densified under the guidance of the colour image (6.3) | variants of the same renders for the validation, train development, first sealed, second sealed and single-food sets (single-food: nominal only; Table 1.1) |
| TrueDepth model [`truedepth_v1`] | the front-camera structured-light depth, 640 x 480 (6.5) | not used by any set of Table 1.1 |

Table 6.1. A *variant* is the same render with another depth channel: the RGB, the true poses, the exported poses and the ground truth are identical, only `depth`, `smooth_depth` and `conf` differ (`docs/CONFIRM2_CAPTURE.md` section 1.5). The sensor model is chosen when the scan is finalised; a variant is made on a CPU in about 25 s per scene and variant (`docs/CONFIRM2_CAPTURE.md` section 1.5).

### 6.2 The iPhone LiDAR model

Each term below is applied in this order to every frame (`pipeline/synth/lidar.py`, module docstring and `LidarParams`; the numbers are the values of the profile `iphone_v2`):

| term | what it does and its parameters | where the value comes from |
|---|---|---|
| resolution | the render is averaged by area to 256 x 192, so pixels at an edge mix depths | the sensor's output size (`docs/LIDAR_SIM_V3.md` section 1: 256 x 192, 1 mm quantisation) |
| smooth axial error | a spatially correlated error of per-scan size `lo_sigma_m`: log-normal with median 1.8 mm and log-sd 0.28, clipped to 1.1 to 3.5 mm; multiplied beyond 45 degrees of incidence by sqrt(1 + ((i - 45)+ / 15.7)^2) for incidence i in degrees; its variance is split into a pattern fixed in the sensor image (share a drawn per scan from U(0.2, 0.4), spatial scale 12 pixels), a field persistent in the world (share b from U(0.3, 0.5)) and a fresh part per frame (the rest, scale 8 pixels); low-confidence pixels carry 3.1 times more of it | the size and spread: fit to the 7 usable real iPad scans, whose smooth part has a median of 1.75 mm and a range of 1.50 to 3.14 mm (`results/synth_v5/sensor_table.md`); the code comment states that the constants of this profile were fitted on them (`iphone_v1_fit.json`); the split into three parts "is still assumed" (`results/synth_v5/README.md`) |
| white part | per-pixel noise of 0.1 mm (`hp_sigma_m`) | the real 3-pixel high-pass total is 0.24 mm, mostly from the smooth fields (`pipeline/synth/lidar.py`, comment; `results/synth_v5/sensor_table.md`) |
| persistent bias field | a smooth field fixed in the world frame, sampled at each pixel's 3D point so that fusing many views cannot average it away: rms amplitude 1.5 mm (`bias_amp_m`), two spatial scales of about 6 mm (variance share 0.2) and about 30 mm (share 0.8), a per-frame innovation of 20 % of the amplitude | the amplitude is the code default; no document records a measurement of it (there is no real plate depth reference, `docs/LIDAR_SIM_V3.md` section 8.3) |
| edge ramp | a Gaussian blur across depth jumps above 0.01 m, sigma 1.2 depth pixels (`edge_sigma_px`; 1.5 in the earlier profile) | tuned in the step from the earlier profile on 5 rendered scenes: near-edge bleed 0.27 pixels against 0.33 pixels in the 2 real scans that have food masks (`results/synth_v5/README.md`, `results/synth_v5/sensor_table_v2.md`) |
| dropouts | dark pixels (linear luminance below 0.06) and specular pixels (above 0.95) drop out with probability 0.1 each, times a per-scan factor U(0.5, 2); no dropout at grazing incidence (`p_drop_grazing` is 0); a return nearer than 0.12 m becomes confidence 0; a dropped pixel is filled with a weight U(0.5, 0.9) per scan on the farther neighbour (`far_bias`); translucent foods read deeper by U(1, 3) mm per scan | the probabilities and the minimum range were lowered to close the gap in the share of confidence-0 pixels: 0.010 in the simulation against 0.009 real (range 0.001 to 0.036) on 5 scenes, confirmed on 150 scenes (`results/synth_v5/README.md`) |
| confidence | P(confidence below 2) = expit(0.594 (i - 45)+/10 - 0.216 (z - 0.4)+/0.1 - 3.92) for incidence i (degrees) and range z (m), independent of edges; 80 % of the low-confidence pixels read 1 and 20 % read 0 | the code comment states a fit on the real scans (`iphone_v1_fit.json`); recipe v2 lowers the constant by 1.3 (about 0.27 times as many low-confidence pixels at small angle and range), "weakly supported by 2 easy real scans" (`docs/SIM_V2.md`) |
| smooth depth | the second depth map keeps 0.4 of the white noise (`smooth_factor`) | not recorded |

Table 6.2. The terms of the earlier general model (sub-pixel lateral jitter, an edge bleed radius, dropout at grazing angles) are switched off in this profile (`pipeline/synth/lidar.py`, `iphone_v1`). Per scan the model draws once: the size of the smooth error, the variance split, the dropout factor, the seed of the bias field, the translucency offset and the fill weight; in a repeat capture they are held (section 5.3). The low frames of a low-ring capture meet the plate at about 70 degrees of incidence: the smooth error is 1.9 times larger there (3.4 mm) and 8 % of the pixels have low confidence against 2 % at 40 degrees (`docs/LOW_RING.md` section 0.3).

*How good the match is.* On the 5 rendered scenes of the tuning, 19 of 29 statistics of the simulated scans have their median inside the range of the 7 real scans; the rows still outside are the autocorrelation at lags 1 and 2, the high-pass autocorrelation and the edge profile at 0, 1 and 3 pixels, which were not targeted (`results/synth_v5/sensor_table_v2.md`). An independent check on 150 rendered scenes did not confirm two of the tunings: the per-frame tilt of the exported poses was 1.72 degrees against 1.03 real, and the edge bleed 0.05 pixels against 0.33 (`results/synth_v5/README.md`). The real scans are few (7 usable, of which 2 have food masks). Real low-confidence pixels come in patches (99.5 % touch another low-confidence pixel) while the simulated ones are speckle (21 % and 13 % touch another, for recipes v1 and v2; `docs/LIDAR_SIM_V3.md` section 1, "The two real plate scans").

### 6.3 The second sensor model: nominal and high

*What it is.* A different construction of the same device, written to test whether conclusions depend on the sensor model (`docs/LIDAR_SIM_V3.md` sections 2, 8 and 9; `pipeline/synth/lidar_v3.py`; presets in `pipeline/synth/lidar_v3_presets.json`). The sensor measures depth at a sparse grid of dots, not at every pixel, and a densifier fills the map under the guidance of the colour image: (1) 24 x 24 = 576 anchors on a regular grid (the literature gives 576 dots as an 8 x 8 tile repeated 3 x 3; the regular grid is an assumption), each with a footprint of 1.5 pixels that takes the strongest depth cluster, a per-frame random phase and jitter, and its own noise of 0.1 mm; (2) an edge-aware least-squares densifier with weights from the colour image, with sub-pixel data rows and interpolation in inverse depth (two options that removed an artificial floor of the flat-patch noise); (3) dense noise with a range exponent of 0.5, an edge blur of 1.0 pixel, low-confidence pixels 6 times noisier, and confidence set by quantiles so that 0.7 % of pixels read 1 and 0.3 % read 0; (4) the persistent bias field at the 30 mm scale only.

*Nominal and high differ in one number:* the amplitude of the persistent bias, 1.5 mm for nominal (the geometric mean of the two bounds) and 4.8 mm for high (the median absolute error of the real ARKit depth against a laser-scanner reference at 0.3 to 0.5 m, an upper bound because it contains the reference's own error). A third level, low (0.5 mm, the only close-range repeatability figure found in the literature), exists and is used by no set (`docs/LIDAR_SIM_V3.md` section 8.3). The levels were chosen from published bounds before any volume result, and no level was selected by its volume outcome. The amplitudes are assumptions: there is no real plate ground-truth depth.

*Calibration, not validation.* The model was fitted to 2 real plate scans (an iPad, identifier iPad14,3) and 12 scenes of a public room-scale data set (ARKitScenes); every real statistic is also a fitting target, and no real scan was held out (`docs/LIDAR_SIM_V3.md` section 8). The targets and the pass rules were declared on 2026-12-03 and the presets were frozen at a commit before any volume run (section 9 there). Of 14 declared rules at plate range, 11 pass; the unmatched ones are the slope of the residual spectrum (P3a), the rank of depth edges against colour edges (P5a, where even the noise-free grid does not reach the declared level) and the temporal noise of the multi-view residual (2.68 mm against 1.88 mm real; P8). Against the room-scale data the edge width fails (A1) and small-scale detail is over-smoothed (A3 fails at 0.75 and 1.5 pixels) (`docs/LIDAR_SIM_V3.md` section 9).

### 6.4 Pose drift of the exported camera poses

A phone's motion tracking reports camera poses that drift and occasionally jump. The scan stores such poses (`frames.jsonl`, field `transform`); the true poses stay in the scene specification and are the ground truth for pose studies (section 7).

*The model* (`pipeline/synth/lidar.py`, `PoseNoiseParams`, `perturb_poses`). The exported pose of frame i is the true pose composed with a drift D_i applied in the world frame, with D_0 the identity (the first frame is exact). D_i is a random walk on translation and rotation whose step is an AR(1) process (smooth, with momentum), plus rare jumps:

| quantity | value, drawn once per scan | recipe-v2 change |
|---|---|---|
| translation step per frame (rms) | U(0.5, 3) mm | steps and jump rate rescaled to the frame spacing, step times sqrt(dt / 1.30 s) and jump probability times dt, so that the total drift does not depend on the number of frames (flag `traj`) |
| rotation step per frame (rms) | U(0.3, 0.9) degrees (the earlier profile `iphone_v1`, used by no set, had U(0.05, 0.2)) | halved (flag `rot`) |
| momentum of the walk (AR(1) coefficient) | U(0.3, 0.8) | none |
| jump | probability 0.05 per frame, a translation of 5 to 10 mm in a random direction | probability rescaled as above |

Table 6.3. Source: `pipeline/synth/lidar.py` (`PoseNoiseParams`, `V2_ROT_STEP_DEG`), `pipeline/synth/simv2.py` (`ROT_SCALE`, `DT_REF_S`, `scale_pose_noise`), `docs/SIM_V2.md` ("The fixes", B and C). The single-food sets use the flags `rot` and `traj` only (`docs/MF3D_SINGLE.md` section 0.7).

*How much drift a scan has.* Median over the 248 scenes of the pre-registered strict list of the first sealed set: 12.3 mm and 2.1 degrees per scan for the standard capture, 14.5 mm and 2.4 degrees for the 32-frame low-ring capture (`docs/CONFIRM_CAPTURE.md` section 6.6). A longer capture drifts further when the steps are per frame: on the older development scenes (recipe v1) the medians were 14 mm and 3.3 degrees at 24 frames against 17 mm and 3.8 degrees at 32 frames (`docs/CONFIRM_CAPTURE.md` section 5). The drift has no gravity anchor, so it also tilts the table plane between frames, by about 2 degrees in the older development study (`docs/LOW_RING.md` section 0.6).

*Evidence tying it to real scans.* Real scans of plates with an iPad are the only reference, and the same statistics were computed on simulated scans with the same code. Two comparisons exist, on different samples:

| statistic | real median [range], 7 scans | simulated, earlier profile `iphone_v1` (5 scenes) | simulated, iPhone LiDAR model `iphone_v2` (5 scenes) |
|---|---|---|---|
| per-frame tilt of the table plane (degrees) | 1.03 [0.30, 1.45] | 0.56 | 0.84 |
| per-frame offset, standard deviation (mm) | 3.36 [0.60, 6.22] | 3.28 | 2.29 |

Table 6.4. Source: `results/synth_v5/sensor_table_v2.md`. On 150 independent scenes the tilt was 1.72 degrees, outside the real range (`results/synth_v5/README.md`).

| statistic | real (2 scans) | simulated, recipe v1 (6 scenes) | simulated, recipe v1 with the rotation step halved |
|---|---|---|---|
| rotation correction found by registration (degrees) | 0.224 | 0.498 | 0.337 |
| translation correction found by registration (mm) | 3.41 | 2.34 | 2.03 |
| first-to-last rotation gap (degrees) | 0.85 | 0.78 | 0.51 |

Table 6.5. Source: `docs/SIM_V2.md`, "Pose inconsistency". Two statistics moved in the wrong direction when the rotation step was halved (the translation correction and the first-to-last rotation gap), and on the recipe-v2 camera paths the simulated pose-consistency numbers were not closer to the real ones; the document concludes that with a real-like geometry the simulated pose noise is probably still too large. The source of the translation step, momentum and jump values is not recorded in the documents read (section 14).

### 6.5 The alternative sensor (described only)

A model of the front TrueDepth camera, `truedepth_v1` (`pipeline/synth/truedepth.py`, `docs/TRUEDEPTH_SIM.md`), exists and was run on 57 paired scenes in a separate study: 640 x 480 depth by the median of each 3 x 3 footprint, an edge blend of sigma 1 pixel (forum evidence only), noise rising with range and with colour saturation, holes (not filled), projector shadows from the baseline between projector and camera, and no confidence channel. Its parameters are marked sourced or assumed one by one in that document. No set of Table 1.1 uses it and no result of this kit depends on it.

### 6.6 What ties the parameters to real scans and to the literature

| model | tie to real scans | tie to the literature | not tied |
|---|---|---|---|
| iPhone LiDAR model | smooth error size and spread, 7 usable real iPad scans; confidence, dropout and edge constants tuned on 5 rendered scenes against those scans (19 of 29 statistics inside the real range) | the first placeholders came from two papers (about 0.5 mm noise and at most 3 mm bias at 30 to 40 cm; plus or minus 1 cm for objects over 10 cm), `pipeline/synth/lidar.py` docstring and `docs/synthetic_data.md` | the three-way split of the error; the bias amplitude; patchy low confidence is not reproduced; tilt and edge bleed not confirmed on 150 scenes |
| second sensor model | calibrated to 2 real plate scans and 12 room-scale scenes: 11 of 14 rules pass | 576 dots, 256 x 192 output, 1 mm quantisation, centre-pixel noise 0.54 mm at 0.5 m (`docs/LIDAR_SIM_V3.md` section 1; 29 sources with the flags READ, FETCH-SUMMARY and SNIPPET in `docs/lidarsim_evidence_raw.md`) | grid geometry, anchor count after the device's own pipeline, close-range noise against range, edge blur width, incidence table, confidence at close range, any accuracy study on food (`docs/LIDAR_SIM_V3.md` section 1: "Not supported by any source found") |
| pose drift | compared with 2 to 7 real scans: two statistics moved the wrong way | none found in the documents read | the source of the translation step, momentum and jump values |

Table 6.6. The project's own survey states that no published iPhone or ARKit depth-noise model or code exists (`docs/synthetic_data.md`, "The gap", compiled 2026-09-28 and not re-checked for this kit): the models above are the project's own. The evidence table `docs/lidarsim_evidence_raw.md` was compiled by read-only web research on 2026-12-03; it flags which passages were read in the source and which came through a summary or a search snippet, and `docs/LIDAR_SIM_V3.md` states that no number was spot-checked beyond those flags. The real plate scans are from an iPad (identifier iPad14,3), not an iPhone; no document tests whether the two behave alike.

## 7. Ground truth

Sources: `pipeline/synth/finalize.py`, `pipeline/synth/render.py`, `pipeline/synth/manifest.py`, `pipeline/synth/qa_geom.py`, `pipeline/synth/spec_hard.py`, `docs/CONFIRM_PREREG.md`, `docs/CONFIRM_CAPTURE.md`, `docs/LOW_RING.md`, `docs/POOL_WIDENING.md`, `docs/synthetic_data.md`

Every scan carries its ground truth next to the simulated measurements. Units: volume in millilitres (mL, equal to cm3), mass in grams, lengths and depths in metres, angles in degrees; depth maps are float32, confidence maps uint8, label images 8-bit PNG. All ground truth is exact for the simulated scene: it is computed from the meshes in their final pose, not estimated.

### 7.1 The files of a scan

| file | what it is | how it is computed |
|---|---|---|
| `gt.json` | per-item truth (7.2), the plate parameters and capacity, the table plane, the world-to-ARKit transform, the total volume, the sensor and pose-noise parameters, the phone camera parameters, the render settings and timing, and the provenance (seed, recipe, number of views, code commit, physics engine) | `pipeline/synth/finalize.py` |
| `gt/seg_ids/NNNNNN.png` | per frame, at the image resolution of 1920 x 1440: 0 table and background, 1 to K the food items, 253 table objects, 254 the plate | the renderer's category segmentation (section 4.3) |
| `gt/masks/NNNNNN.png`, `gt/masks/instances.json` | the same with 253 and 254 set to 0: food only; `instances.json` names each id (an oracle segmentation) | derived from `gt/seg_ids` |
| `gt/container/NNNNNN.png` | the mask of the plate | derived from `gt/seg_ids` |
| `gt/container.npz` | the exact plate (surface points of the procedural plate; for a scanned dish its own samples plus a ring of table) | the plate's analytic surface |
| `gt/points.npz` | labelled surface samples of every object in its final pose, in the ARKit frame: label 1 to K items, 254 plate, 253 table objects, 252 table | area-uniform samples, about 1 per mm2, at least 500 and at most 60000 per object (`surface_samples` in `pipeline/synth/render.py`); table samples added by the finalising step |
| `gt/depth_clean/NNNNNN.f32` | the noise-free depth at 256 x 192, metres | the render's exact depth averaged to the sensor resolution (section 6.1) |
| `gt/underside.npz` | per item: `hidden_<id>`, the surface samples that no frame of this capture sees, and `contact_<id>`, the samples within 3 mm of the plate or the table | a sample is seen in a frame when it projects into the image and its depth is within 0.002 m of the render's depth there (`VIS_TOL_M`); contact distance `CONTACT_EPS_M` of 0.003 m |

Table 7.1. Source of every row: the module docstring and `_finalize` in `pipeline/synth/finalize.py`. Not produced in the production command of the sets: `gt/depth_hr` (noise-free depth at the image resolution, option `--keep-hr`) and `gt/amodal` (the full silhouette of each item, option `--no-amodal` in the command of section 13). The true camera poses are in the scene's specification (`spec.json`, next to the scan, not inside it); the exported poses with drift are in `frames.jsonl` (section 6.4). A gate shows that the true poses of the specification equal the harness's reconstruction to less than 1e-6 m and 1e-6 degrees (`docs/LOW_RING.md` section 0.6; `docs/CONFIRM_CAPTURE.md` section 3, check `gt_pose`).

### 7.2 The truth of an item

| field of `gt.json` (per item) | meaning | definition |
|---|---|---|
| `volume_ml` | true volume | the volume of the closed mesh at the serving scale s: the asset's mesh volume times s cubed, s drawn from 0.95 to 1.05 (section 2.1; 1.0 in the single-food sets); for a food mesh closed by the weld rule or by repair the source is recorded as `volume_source` (`mesh_weld`, `mesh_repaired_meshfix`; `docs/CONFIRM_PREREG.md` row S8) |
| `scene_volume_ml` | volume of the mesh as placed and rendered | measured on the posed mesh by the renderer; the generation gate checks it twice: D1 compares `volume_ml` with the asset's volume times the determinant of the item's pose (warn above 0.02, fail above 0.05, relative) and D2 compares `scene_volume_ml` with `volume_ml` (tolerance 0.10, relative; `pipeline/synth/qa_geom.py`, `pipeline/synth/manifest.py`) |
| `mass_g`, `mass_source` | mass | the weight of the scanned portion from the nutrition sheet times s cubed (`mass_source` = `asset`); for a food without a weight, the volume times a default density (`mass_source` = `density`, `density_g_ml`; open-licence foods, section 2.3) |
| `kcal`, `carb`, `fat`, `protein` | energy and macronutrients | the sheet values of the scanned portion, scaled with the mass (only for foods with a nutrition sheet) |
| `frames_visible` | views that show the item | the number of frames in whose food mask the item appears |
| `visible_surface_frac`, `contact_surface_frac` | share of the item's surface samples seen in at least one frame; share within 3 mm of the plate or table | from the surface samples of `gt/underside.npz`, computed per capture |
| `off_container` | the item is off the plate | the centre of the item's bounding box is farther from the plate axis than the plate radius plus rim width |
| `pose_arkit` | item pose | 4 x 4 transform in the ARKit frame |
| `name`, `category`, `asset_id`, `source` | identity | the food name and category of the mesh, its asset identifier, its source (MetaFood3D or open-licence) |

Table 7.2. Source: `pipeline/synth/finalize.py` (`_finalize`), `pipeline/synth/spec_hard.py` (`add`: mass scales with volume), `docs/synthetic_data.md` ("Implementation"). The item ids of one scene are the same in all its captures; `frames_visible`, `visible_surface_frac` and `contact_surface_frac` are the fields that the identity check between two captures of a scene leaves out because they are computed per capture (`docs/CONFIRM_CAPTURE.md` section 3, check `sensor_identity`). Family, fresh-family status and the mass-suspect flag are properties of the mesh: they are not in `gt.json` and are joined by `asset_id` from the pool tables (`docs/CONFIRM_CAPTURE.md` section 8).

### 7.3 What counts as a scored item

The scored items of a scene are those with a true volume above 1 mL that stayed on the plate (`off_container` false); the set of items is a property of the scene and is identical in the standard and the low-ring `gt.json` (`docs/CONFIRM_PREREG.md`, M0, which also names the truth per item: `volume_ml`, `mass_g`, `kcal`, `name`). Table objects (label 253) and the plate (254) are never scored. A fresh family is a family with no mesh in the older 51-mesh pool; an item is *mass-suspect* when its weight is out of line with its category or the sheet's energy values (47 meshes of the 345, section 2.1). Convexity is the item's volume over the volume of the convex hull of its labelled surface samples; an item is convex when this is at least 0.8411, the median of the 66 older development plate items (`docs/CONFIRM_PREREG.md`, M8; Table 10.3).

### 7.4 What the ground truth is not

* The volume truth is the volume of a scanned mesh, closed by a weld rule or by repair; it is not a physical measurement of the real food (section 2.1: the sheet volume is derived from the same mesh; `docs/POOL_WIDENING.md` section 8).
* The calorie and mass truth assume the serving scale changes the mass with the cube of the scale (constant density), and rest on the sheet weight of one scanned portion; 47 meshes have a suspect weight and the open-licence foods have none (sections 2.1 and 2.3).
* The plate and the table are exact only as the simulator's own objects; the true poses are the simulator's poses, and the exported poses carry the simulated drift (section 6.4).

## 8. Quality gates

Sources: `pipeline/synth/qa_gate.py`, `pipeline/synth/qa_geom.py`, `pipeline/synth/qa_image.py`, `pipeline/synth/qa_colour.py`, `docs/CONFIRM_CAPTURE.md`, `docs/CONFIRM2_CAPTURE.md`, `docs/VAL_CAPTURE.md`, `docs/VAL_REPEAT.md`, `docs/TRAIN_DEV.md`, `docs/MF3D_SINGLE.md`, `docs/NIGHTGEN.md`, `docs/SIM_V2.md`, `docs/REAP_CHECK.md`, `docs/CONFIRM_PREREG.md`, `docs/LOW_RING.md`, `results/confirm2cap/reapcheck/summary.txt`

Three layers of automatic checks decide which scans enter a set. None of them looks at a pipeline result: they read geometry, files and camera paths, so the lists they produce are filters by construction, not selections on an outcome.

### 8.1 The generation gate

The generation gate (`python -m synth.qa_gate`, `pipeline/synth/qa_gate.py`) runs on each finished scan with three groups of checks. A scene fails when any check has the status "fail"; a "warn" is recorded and the scene passes; a check that crashes counts as a fail. Thresholds are in `GEOM_THRESH` (`pipeline/synth/qa_geom.py`) and `IMAGE_THRESH` (`pipeline/synth/qa_image.py`) and are copied into the QA output of each run.

| group | checks | examples of the rule (warn, fail) |
|---|---|---|
| geometry (`qa_geom`) | B1 item-item, B2 item-plate, B3 item-table penetration; C1 floating, C2 off the plate, C3 over the rim, C4 rest stability; D1, D2 volume consistency; E1 plate in view, E2 near plane, E3 food cut by the image border, E4 orbit azimuth | B1 penetration depth 4 and 6 mm; B2 3 and 5 mm; C1 unsupported gap 6 and 12 mm; C3 excess beyond the rim 15 and 30 mm; D1 relative volume error 0.02 and 0.05; E2: the smallest noise-free depth of any frame below 0.10 m warns and below 0.06 m fails (a camera that close to visible geometry risks near-plane clipping) |
| image and files (`qa_image`) | A1 to A4 structure (files, `frames.jsonl`, `gt.json`, image sizes); D3 to D6 masks, visibility, footprint; F1 to F7 exposure, depth validity, depth against clean depth, magenta pixels (a missing texture), item texture, fireflies, JPEG size | share of frames with valid depth: warn below 0.7, fail below 0.3 |
| colour (`qa_colour`) | H1 item colour against the mesh's texture | warn only |

Table 8.1. Source: `pipeline/synth/qa_gate.py` (docstring), `pipeline/synth/qa_geom.py` (`GEOM_THRESH`), `pipeline/synth/qa_image.py` (`IMAGE_THRESH`), `pipeline/synth/qa_colour.py`. The thresholds are not restated beyond these examples.

Before rendering, the generator also checks the settled scene (an item off the plate, a volume mismatch, an item no view can see, penetration, not at rest; section 4.2). In the generation chain a first attempt that the gate rejects gets one retry with the seed plus 1000; a second rejection is final and the scene is dead (`docs/NIGHTGEN.md`, "What was verified at launch"; `docs/MF3D_SINGLE.md` section 0.7: seeds 999 and 1999 for the single-food sets). On the first 24 scenes of the older chain the gate rejected 2 (`docs/NIGHTGEN.md`); at one later look it had rejected 14 of 183 recipe-v1 rows (8 %) and 2 of 19 recipe-v2 rows (`docs/SIM_V2.md`, "Validation").

### 8.2 The capture gates

A scene enters a plate set only if all of its captures pass. The checks of the first sealed set, fixed before any of its scenes was rendered and calibrated on the 21 older development plates (`docs/CONFIRM_CAPTURE.md` section 3):

| check | what it demands |
|---|---|
| `files_stock`, `files_t2` | 24 and 32 frames; every per-frame file present with the right size; images decode; no non-finite depth; confidence within 0 to 2 |
| `pose_identity` | the 24 shared frames have bit-identical camera poses, exported poses and per-frame records in both captures; the low frames have an elevation of 10 to 30 degrees, the nearest plate rim at least 0.19 m from the camera, a distance of at most 0.52 m and a height of at least 0.04 m |
| `sensor_identity` | the sensor parameters, pose-noise parameters, phone camera, plate, table plane, items (except the per-capture fields) and provenance of the two captures are equal |
| `provenance` | the low-ring scan says it reused the settled scene, has 32 frames, the same sensor profile and recipe, and a plate |
| `gt_pose_t2`, `gt_pose_stock` | the true poses of the specification equal the harness's reconstruction to less than 1e-6 m and 1e-6 degrees |
| `shared_frames` | on the 24 shared frames the clean depth differs by more than 1 mm on at most 0.05 % of the pixels and at most 50 label pixels differ |
| `error_rows_t2`, `error_rows_stock` | no failure log or dead marker; for the stock capture the generation chain's own gate passed |
| `qa_gate_t2` | the generation gate (8.1) does not fail on the low-ring scan, including E2 |

Table 8.2. Source: `docs/CONFIRM_CAPTURE.md` section 3. From the first sealed set on, the identity comparisons accept a float64 round-off tolerance (relative and absolute 1e-12) instead of exact equality (amendment B19 of `docs/CONFIRM_PREREG.md`, `docs/CONFIRM_CAPTURE.md` section 6.7); the validation plates, the train development plates and the second sealed set use the same tolerance. A repeat capture is judged by the same checks with two dropped (the identity of the 24 shared frames and the shared-frame check: a repeat has its own path) and three added: scene identity (plate and table samples identical to the first capture's), device identity (the same sensor parameters; the phone camera equal except the exposure phases) and a provenance seed equal to the scene's seed plus 1000003 times the repeat number (`docs/VAL_REPEAT.md` section 1.5). In the second sealed set a scene is accepted only if the standard capture, capture 1 and both repeats pass (`docs/CONFIRM2_CAPTURE.md` section 1.6). For the single-food sets the checks are the generation gate (its pair checks return "not applicable" for a one-item scene), the identity checks of the standard capture against the low-ring capture, and for the complete-coverage capture the frame count, decoding, sensor identity, true poses and equality of items, plate and light with the standard capture (`docs/MF3D_SINGLE.md` section 0.7).

### 8.3 What the gates rejected, set by set

| set | passed generation | passed all capture gates | what failed and why | source |
|---|---|---|---|---|
| older development plates [D] | not recorded | not recorded | renders of the 40 development scenes (21 plates and 19 bowls) for the low-ring and complete-coverage captures: 40 of 40, 0 error rows | `docs/LOW_RING.md` section 1.9 |
| validation plates [C] | 107 | 95 | 12 scenes (11.2 %), all `E2_near_plane` only | `docs/VAL_CAPTURE.md` section 0 |
| repeats of the validation plates | 190 renders | 186 | 4 repeats (2.1 %), all `E2_near_plane` only | `docs/VAL_REPEAT.md` sections 3.1 and 3.2 |
| train development plates [B] | 127 of 150 chosen | 118 | 9 scenes (7.1 %): 8 `E2_near_plane` only, 1 identity failure after a re-generation that overwrote its scan (8.4); of the 150 chosen, 7 failed for good in generation | `docs/TRAIN_DEV.md` sections 2 and 4 |
| first sealed set [A] | 310 | 285 (248 with exact identity, 37 with round-off identity) | of 310, under the tolerance: 22 `E2_near_plane` only, 1 `E2_near_plane` and `F3_depth_vs_clean`, 2 dead before rendering (stock capture does not match its manifest row); under exact identity 62 (20.0 %) failed | `docs/CONFIRM_CAPTURE.md` sections 6.1 and 6.7 |
| second sealed set [CONFIRM-2] | 273 | 253 pass all four captures; 200 on the primary list | 32 failed captures on 20 scenes, every one with `E2_near_plane`, one repeat also `F3_depth_vs_clean`; no file, identity, provenance or pose failure | `docs/CONFIRM2_CAPTURE.md` section 4.1 (counts only); Table 10.8 |
| single-food sets | 71 on the first pass (63 at the first attempt, 8 at the second), 8 dead | 79 after the re-draw of the 8 | all 24 rejected attempts failed `E2_near_plane` in the complete-coverage capture and 12 also in the low-ring capture; the standard capture never failed | `docs/MF3D_SINGLE.md` sections 2.1 and 2.6 |

Table 8.3. All counts are scenes except where stated. `F3_depth_vs_clean` is the image check of the noisy depth against the clean depth. In the second sealed set two scenes also used generator time and produced no scan after repeated time-outs (counted in section 9.5).

*Why scenes fail.* `E2_near_plane` is the camera of a frame passing within 0.06 m of visible geometry. Where the cause was analysed it is a tall table object beside the plate: in the validation plates a mug (5 scenes), drinking glass (5), bottle (2) or salt shaker (1) in all 12 failing scenes (13 offending objects, one scene has two), never a flat object, a food item or the plate (`docs/VAL_CAPTURE.md` section 5); in the train development plates a glass (5 scenes), mug (2) or shaker (1) (`docs/TRAIN_DEV.md` section 4); in the repeats a bottle (3 frames) or glass (2) (`docs/VAL_REPEAT.md` section 3.2). For the first sealed set the object types were not recorded (`docs/CONFIRM_CAPTURE.md` section 6.2). The identity failures by round-off, 37 scenes of the first sealed set before the tolerance, were all in recipe-v2 scenes (`docs/CONFIRM_CAPTURE.md` section 6.2). Consequence: *the lists are conditional on a clear low-ring path in every capture they name*; scenes with a tall table object near the plate are under-represented, and the document of each set says so (`docs/CONFIRM_CAPTURE.md` section 6.2; `docs/TRAIN_DEV.md` section 6).

### 8.4 The check for scenes generated twice (the reap check)

*The defect.* The generation chain releases a claim when its job has vanished. A first attempt that failed or timed out leaves its claim without a terminal marker; the claim is released, the scene is generated again, and the second run can overwrite the accepted scan, even after the captures were rendered from the first one (`docs/REAP_CHECK.md` section 1). It was found on one train development scene (the stock scan showed 2 items and its low-ring capture 3) and then checked on every set.

*The check* is metadata only (manifest rows, the chain's log, marker files, file times). Per scene with an accepted row it reports codes: A (more than one accepted row), B and Bafter (the claim was released at any time or after the first acceptance; B alone is the designed use and not an exclusion), C (stock files newer than a capture or its QA record), R (a generation started after the first acceptance), M (stock files missing), E (a stock file newer than the last accepted row), W (a file outside the generation window of the accepted run), A2 (a rejected row written after an acceptance), L (single-food sets: more than one task log names the scene). *The exclusion rule* (amendment R1 of `docs/CONFIRM2_CAPTURE.md`, 2026-12-05, written before any list of the second sealed set existed): a scene flagged A, Bafter, C, R, M, E, W or A2 is excluded from every list, and the primary list is re-derived by its rule (`docs/REAP_CHECK.md` section 2; `docs/CONFIRM2_CAPTURE.md` section 6.1). The instrument was validated by a positive control (it flags exactly the one known train scene among 127), a self-test on a synthetic chain and 21 deliberate mutations of the script (`docs/REAP_CHECK.md` section 2).

| set | accepted scenes checked | flagged (excluded) | source |
|---|---|---|---|
| train development plates [B] (control) | 127 | 1 (the known scene, excluded before) | `docs/REAP_CHECK.md` section 3 |
| first sealed set [A] | 357 (310 plates and 47 bowls) | 3 (one bowl, two plates), none among the 285 listed | `docs/REAP_CHECK.md` section 3 |
| validation plates [C] | 107 | 1, with codes B and Bafter only; nothing indicates two instances, so it was kept | `docs/REAP_CHECK.md` section 3.2 |
| second sealed set [CONFIRM-2] | 273 | 0 (manifest columns, chain log and file times only; no scan or image was opened) | `docs/CONFIRM2_CAPTURE.md` section 4.1; `results/confirm2cap/reapcheck/summary.txt` |
| single-food sets | the first 3 scenes | 0; the chain has no claim reaper | `docs/REAP_CHECK.md` section 3.5 |

Table 8.4. The older development plates are not among the sets that document checks. In the validation plates the flagged scene was kept: by the rule written for the second sealed set it would be excluded, but nothing indicates two instances, and its stock scan and all captures agree in items, volumes, placement and geometry bytes (`docs/REAP_CHECK.md` section 3.2, which also gives the counts if it is excluded).

## 9. The sets, one by one

Sources: `docs/SIZE_POLICY.md`, `docs/NIGHTGEN.md`, `docs/POOL_WIDENING.md`, `docs/LOW_RING.md`, `docs/VAL_CAPTURE.md`, `docs/VAL_REPEAT.md`, `docs/TRAIN_DEV.md`, `docs/CONFIRM_PREREG.md`, `docs/CONFIRM_CAPTURE.md`, `docs/CONFIRM_RESULTS.md`, `docs/CONFIRM2_CAPTURE.md`, `docs/MF3D_SINGLE.md`, `docs/VOL_DIAL.md`, `docs/S3D_EASY.md`, `docs/S3D_FIT.md`, `docs/OPEN_ASSETS.md`, `results/frozen2/hold_families.txt`, `results/voldial/easy_split_v2.tsv`

Counts of scenes, items and families are in the generated tables of section 10 and are not repeated except where a count is needed for the argument. "Development" and "sealed" are defined in section 1.

### 9.1 Older development plates [D]

*Purpose and draw.* The 21 plate scenes of the 40 development scenes of the project's first studies: 12 pilot scenes (ids s901000 to s901011) and 28 scenes of the segmentation benchmark (ids s902xxx with the scene number modulo 4 in {0, 1}), of which 21 are plates and 19 bowls. The 29 scenes of the benchmark's test half (ids s9020xx with the scene number modulo 4 in {2, 3}) are never rendered, read or scored by the studies of this kit (`docs/LOW_RING.md` section 0.5). The set was built before the family split existed, so its plates mix meshes of all three groups (section 2.2); recipe v1; 66 scored items (Table 10.1). One of the 66 items is a peach (scene s901002, item 2), a food of the 11 held-out families [HOLD] of section 9.4: a held-out food that was seen in development (`results/fullplates/stage3/rows_slim3.csv.gz`, set D, `hold` = 1).

*Captures and role.* Standard, low-ring and complete-coverage captures (section 5). Development: it is the set on which the low-ring capture was designed and its gates were calibrated (`docs/LOW_RING.md`; `docs/CONFIRM_CAPTURE.md` section 3), the convexity cut of section 7.3 was taken, and, in the size-policy work, a check set (`docs/SIZE_POLICY.md` section 0.3, set (d)). Generation compute: not recorded.

### 9.2 Validation plates [C]

*Purpose and draw.* Plates of the validation group of the widened mesh pool: 34 meshes in 7 categories and 6 families, of which 5 families can be placed on a plate (Table 10.6 and section 2.2). Planned and generated by the same chain as the first sealed set, ids s992200 to s993257 (section 3.5). 107 accepted plates (recipe v1 54, v2 53; strata mixed 28, duplicates 27, lookalike 26, sparse 26; crowded layout 81, sparse 26); 95 pass all capture gates (v1 50, v2 45; 80 with bit-identical identity checks, 15 at round-off level) (`docs/VAL_CAPTURE.md` section 0). Five families, 381 scored items: Falafel 95, Kiwi 91, Tomato and sliced tomato 88, Crab cake 78, Yeast bread 29; no fresh family. Any mass-suspect item in 40 scenes (46 items) and a mesh of the older pool in 58 scenes (86 items) (`docs/VAL_CAPTURE.md` section 0; Table 10.4).

*Captures and role.* Standard and low-ring captures, and two repeats of the low-ring capture for each plate (section 5.3): 190 repeat renders, of which 92 of the 95 plates have three valid low-ring captures and 94 have at least two (`docs/VAL_REPEAT.md` section 3.1). Development: a check set of the size-policy work (`docs/SIZE_POLICY.md` section 0.3, set (c)) and the set on which repeat captures were studied (`docs/VAL_REPEAT.md`). It shares no mesh, category or family with the train development plates or the sealed sets (Table 10.5).

### 9.3 Train development plates [B]

*Purpose and draw.* Plates of the train group, made for the food-name chooser work (`docs/TRAIN_DEV.md`, title) with foods that the sealed sets do not contain (section 1 there). The 340 planned train plates use 99 of the 176 train meshes and 29 of the 34 train families; the other 5 families cannot be placed on a plate under the unchanged rules (`docs/TRAIN_DEV.md` section 1). An exact rule chose 150 of them for food diversity (section 3.4, item 5); 127 were accepted before the GPU-hour guard stopped the generation (7 of the 150 failed for good and the rest were never generated), and 118 of those have both captures passing every gate (Table 8.3). Achieved: 397 items in 29 families (Tables 10.1 and 10.4); recipe 57 v1 and 61 v2; strata mixed 30, sparse 30, lookalike 30, duplicates 28; crowded 88, sparse 30; 98 plates with bit-identical identity checks and 20 at round-off level, all recipe v2 (`docs/TRAIN_DEV.md` section 4).

*What the draw did not achieve.* The only fresh family is corn dog with 4 items (15 planned): large items were not placed in a quarter to a third of the draws, and 26 of the 453 planned items of the accepted scenes were not placed (`docs/TRAIN_DEV.md` section 4). The largest family share of the 118 plates is 6.0 % (strawberry, 24 items) against a planned 5.0 % cap (`docs/TRAIN_DEV.md` section 4). 65 items have a mesh of the older pool and 91 a suspect mass (Table 10.4).

*Role.* Development, and the fit rows of the size-policy work: its plates plus the first sealed set outside the held-out families (`docs/SIZE_POLICY.md` section 0.3). One plate (s994350) was generated a second time after its captures and its scan was overwritten; it is excluded (section 8.4). It shares 13 families with the older development plates and none with the validation plates or the sealed sets (Table 10.5).

### 9.4 First sealed set [A, CONFIRM-1]

*Purpose and draw.* The pre-registered test of the first frozen configuration (frozen configuration 1 [FROZEN-1], `docs/CONFIRM_PREREG.md`, drafted 2026-12-03 and sealed 2026-12-04, Appendix A there; the seal record is `results/confirm/sealed/SEAL.json`). Plates built from the meshes of the held-out group only (135 meshes, 33 categories, 27 families; Table 10.6), planned as 300 plates with 1279 items by the best of 8 draws of the family-balanced planner (section 3.4), ids s990000 to s991999. 310 plates were accepted by the generation chain; 285 have both captures passing the capture gates under the round-off tolerance and form the set (248 passed with exact identity, the pre-registered strict list, kept as a sensitivity row) (`docs/CONFIRM_CAPTURE.md` sections 6.1 and 6.7). The 285 listed plates are 142 recipe v1 and 143 recipe v2 (`docs/CONFIRM_CAPTURE.md` section 6.7); of the 310 accepted plates the strata are mixed 77, sparse 76, lookalike 78 and duplicates 79, and the layouts sparse 76 and crowded 234 (`docs/CONFIRM_CAPTURE.md` section 6.2). The 285 plates hold 1209 scored items in 27 families, 21 of them fresh (Tables 10.1 and 10.4).

*Role.* Sealed test, scored once (`docs/CONFIRM_RESULTS.md`); development data since it was scored. Known biases of the list, stated in `docs/CONFIRM_CAPTURE.md` section 6.6: the selection by camera clearance and by replay round-off, the mix of render GPUs between the captures, and the independent noise draws of the shared frames. The reap check found no affected plate among the 285 (section 8.4).

*The held-out families [HOLD].* Of the 27 families, 11 were set aside after the scoring for the next configuration (frozen configuration 2 [FROZEN-2]): the families with the smallest hash of their name, `sha256(family + "frozen2-hold-v1")` (`docs/SIZE_POLICY.md` section 0.4; the list is `results/frozen2/hold_families.txt`: Edamame, Cereal bars with Nutrition bars, French fries, Biscuits, Sushi, Brownies, Peach, Green beans, Pork chop, Asparagus, Burrito). They hold 514 of the 1209 scored items (Table 10.1). *What the rule covers.* Items of the HOLD families are excluded from every fit and every selection for FROZEN-2 and later configurations; their rows are produced and are read only by one scoring after the selection, labelled "families not used for fitting" (`docs/SIZE_POLICY.md` section 0.4). The fit rows are the first sealed set outside HOLD plus the train development plates (section 0.3 there). *What it does not cover, as the sources record it.* (1) It is a weakened hold-out, stated by the same document: an exploratory note had already looked at every sealed row, and the plates stay in the fit rows, only the HOLD items are excluded. (2) One HOLD item is in the older development plates [D]: a peach (scene s901002, item 2; section 9.1). That set was used for development, and the item is one of the 66 whose median defines the convexity cut (section 7.3). So the statement of `docs/SIZE_POLICY.md` section 0.4 that the older development families are disjoint from the sealed families, so that HOLD concerns the first sealed set only, is not exact: the two share 5 families, among them peach (Table 10.5). (3) The HOLD rows were read once after each decision record in the full-plate stages (1 and 3 on the true masks, 2 on the pipeline's masks, 4 on thin foods), each time labelled as families not used for the decision or for the design (`docs/FULL_PLATES.md` section 4, `docs/FULL_PLATES_CHAIN.md` section 0.7, `docs/FULL_PLATES_THIN.md` sections 0.6 and 2.7). In stage 2 this was a read-out without a decision. In stage 4 the HOLD rows also carry a pass/fail condition, a second gate: if on the HOLD items of the chain rows the mean absolute percentage error of the arm with the thickness prior is larger than that of the arm without it under either sensor model, the arm is not offered as part of a primary arm of the second sealed test (it may still be registered as a secondary arm); the document counts that step as the fifth use of these rows. (4) Two of the 11 HOLD families, peach and pork chop, are not fresh: a mesh of each was in the older 51-mesh pool (the other 9 are fresh; `results/confirm/main/rows_items.csv`, column `family_fresh`).  Earlier planning notes spoke of "11 of the 33 sealed families"; the set has 27 family units and 33 categories, as `docs/SIZE_POLICY.md` section 0.4 states.

### 9.5 Second sealed set [CONFIRM-2]

*Purpose and draw.* A second sealed test set, planned and captured before any pipeline output on it exists. It uses the same meshes, categories and families of the held-out group as the first sealed set (the asset, family and split files are byte copies; section 2.2), a new draw of scenes by the same planner (planner state empty, best of 12 draws; a queue of 300 scenes, 150 per recipe, of which the first 270 are the generation target; Table 10.9 for the outcome), new ids s996000 to s997999 and new seeds (997 and 998), three low-ring captures per plate (capture 1 and two repeats) and the standard capture (`docs/CONFIRM2_CAPTURE.md` sections 1.1 to 1.5). No unused family could be added: the 6 families no earlier set used are train or validation families that no plate rule admits (`docs/CONFIRM2_CAPTURE.md` section 1.4).

*Counts* (committed capture records and lists only; Tables 10.1, 10.8, 10.9): 273 plates accepted by the generation chain; 253 have all four captures passing; the primary list is the first 200 of them in queue order, and 53 are spare. The identity checks pass at round-off level in 42 of the 261 scenes in which the standard capture and capture 1 pass, all recipe v2. Two scenes used generator time and produced no scan after repeated time-outs (`docs/CONFIRM2_CAPTURE.md` section 4.1).

*Role and what is not stated here.* Sealed test, not scored: nothing in this file or its tables reads the content of a scan of this set. PENDING: the sealed scoring of the next frozen configuration on this set; its numbers will come from the results files of that scoring, which do not exist yet (the pre-registration is not sealed in the documents read).

### 9.6 Single-food sets [EASY-single]

*Purpose and draw.* One scanned food object alone on a plate, at serving scale exactly 1.0, made by the same generator command with a one-item plan, recipe flags `rot` and `traj` only (section 6.4) and the iPhone LiDAR model; ids s998000 to s998078 (`docs/MF3D_SINGLE.md` sections 0.1 and 0.7). 79 objects: 73 MetaFood3D objects and 6 Poly Haven foods, in 33 categories. The categories are the ones two language models both labelled as easy from the category name alone (33 of 71 names; text only, no image), with up to 3 objects per category ranked by mesh closure class and then by `sha256("easy-select-v1|" + id)` (`docs/MF3D_SINGLE.md` sections 0.5 and 0.6). Captures: standard (24 frames), low-ring (32), complete-coverage (64) from one settled scene; second sensor model nominal only. Truth: the closed-mesh volume; MetaFood3D objects also carry the sheet weight and energy; the Poly Haven foods carry volume truth only (a default density of 0.9 g/mL in `docs/MF3D_SINGLE.md` section 0.4 against 0.80 g/mL in `docs/OPEN_ASSETS.md` and `docs/CONFIRM2_CAPTURE.md` section 1.4: the documents differ, section 14). 64 of the 73 MetaFood3D objects were already items of earlier plate sets, so the set is development-exposed at the level of assets (Table 10.7).

*How many development and held-out scenes there are: the documents give three answers, by date.*

| date | document | split | development | held out |
|---|---|---|---|---|
| 2026-12-04 | `docs/MF3D_SINGLE.md` section 0.6 (declaration) | by object | 49 objects | 30 objects |
| 2026-12-05 | `docs/MF3D_SINGLE.md` section 2.1 (after the first pass, before the re-draw of 8 dead scenes), category-level split of `results/voldial/easy_split_v2.tsv` | by category | 46 scenes in 21 categories | 25 scenes in 11 categories |
| 2026-12-05 | `docs/MF3D_SINGLE.md` section 2.6 (final counts after the re-draw) | by category | 51 scenes in 22 categories | 28 scenes in 11 categories |

Table 9.1. The category-level split replaced the object-level one before any held-out result existed. Which count each later study used (all quoted from the documents; the final split is `results/voldial/easy_split_v2.tsv`):

* the volume track (`docs/VOL_DIAL.md`, rounds 1 to 2b and the table of the frozen arms next to the held-out scoring): the 46 development scenes in 21 categories; its held-out scoring covers the 28 held-out scenes in 11 categories;
* the SAM 3D tracks (`docs/S3D_EASY.md` section 0.3, `docs/S3D_FIT.md` sections 0.6 and 0.11): the 46 development scenes; the 5 scenes restored later "may be run as added later" and no choice uses them; the held-out events use the 28 held-out scenes;
* the reference-arm report on the single-food scenes (`docs/MF3D_SINGLE.md` section 3): all 51 development scenes; the 28 held-out scenes "were not listed, run, read or scored".

So "46 development and 28 held-out" in the planning notes is the count of the volume and SAM 3D tracks (46 development scenes that existed when they started, 28 held-out scenes of the final split); the set itself has 51 and 28 after the re-draw, and 49 and 30 only in the earlier object-level declaration. The held-out scenes have been used by more than one study after the development choices were frozen (`docs/S3D_FIT.md` section 0.11 says the held-out objects "will have been used twice" before that track could ask for a held-out set); this file states no number of those events.

### 9.7 What the sets share

* *Meshes and families.* The validation plates, the train development plates and the sealed sets use three groups of the widened pool whose pairwise intersections are empty at the level of meshes, categories and families (`docs/TRAIN_DEV.md` section 1; Table 10.5). The second sealed set uses the same meshes, categories and families as the first, so the held-out group is the same for both. A food is unseen at fitting only for the 11 held-out families [HOLD] and only for the next configuration: the fit rows of that configuration hold first-sealed rows of the other 16 families (section 9.4). The older development plates share 4 families with the validation plates, 13 with the train development plates and 5 with the sealed sets (Table 10.5).
* *Scenes.* A machine check shows that the ids and seeds of the second sealed set clash with no earlier id or seed (section 3.5), and the single-food ids are checked against the other sets (`docs/MF3D_SINGLE.md` section 0.7).
* *Single-food objects.* 64 of the 73 MetaFood3D objects of the single-food sets also appear as items in a plate set (Table 10.7); the set does not give a fresh-asset test.

## 10. Dataset statistics (generated tables)

The tables of this section are written by `pipeline/tools/writeup_dataset_stats.py` from committed files and compared with this text by `pipeline/tests/test_writeup_dataset.py`; each is also stored as `docs/writeup/tables/dataset_<name>.csv` and `.tex`. Nothing in the blocks is typed by hand.

<!-- block: dstats_sets -->
<!-- written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand -->

**Table 10.1. The sets: scenes, scored items, items per plate, recipe, families, categories**

| set | role | scenes | scored items | items per plate, median | min | max | scenes recipe v1 | scenes recipe v2 | families | categories |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Older development plates [D] | development | 21 | 66 | 3.0 | 2 | 5 | 21 | 0 | 22 | 25 |
| Validation plates [C] | development | 95 | 381 | 4.0 | 2 | 7 | 50 | 45 | 5 | 6 |
| Train development plates [B] | development | 118 | 397 | 3.0 | 2 | 6 | 57 | 61 | 29 | 30 |
| First sealed set [A, CONFIRM-1] | sealed test, scored once; development since | 285 | 1209 | 4.0 | 2 | 7 | 142 | 143 | 27 | 33 |
|   of which the 11 held-out families [HOLD] (scenes with at least one such item; counts only) | excluded from the fit and the selection of the next configuration (exceptions: section 9.4) | 243 | 514 | n/r | n/r | n/r | n/r | n/r | 11 | 12 |
| Second sealed set [CONFIRM-2], primary list | sealed, not scored | 200 | 829 | 4.0 | 2 | 7 | 99 | 101 | 27 | n/r |
| Single-food set, development objects [EASY-single DEV] | development | 51 | 51 | 1.0 | 1 | 1 | n/r | n/r | n/r | 22 |
| Single-food set, held-out objects [EASY-single TEST] | held out | 28 | 28 | 1.0 | 1 | 1 | n/r | n/r | n/r | 11 |

Scored items = ground-truth items with volume above 1 mL that stayed on the plate (`docs/CONFIRM_PREREG.md` M0), counted over the cells of the set (a cell in which the pipeline found no row for an item has one row fewer; the union is the published count: 1209 items for the first sealed set). Rows D, C, B, A and the HOLD row come from `results/fullplates/stage3/rows_slim3.csv.gz`. The second sealed set row is the primary list of 200 plates: scenes counted from the list file, items per plate computed from the counts of items per scene in section 4.1 of `docs/CONFIRM2_CAPTURE.md` (the items equal the 829 stated there); its categories are not recorded in the counts. The recipe columns are the recipe of the scene (v1 or v2, section 3 of this document); the single-food scenes use the pose-drift flags of recipe v2 only (`docs/MF3D_SINGLE.md` 0.7). Single-food rows: the category-level split `results/voldial/easy_split_v2.tsv` after the re-draw of 2026-12-05 (the earlier object-level split of `docs/MF3D_SINGLE.md` 0.6 is in section 9 of this document).

Sources (path and last commit of each file): `results/fullplates/stage3/rows_slim3.csv.gz` (`4da10e8d`); `results/frozen2/hold_families.txt` (`4b9329bd`); `results/confirm2cap/lists/confirm2_plates_primary.txt` (`e7c2eebc`); `docs/CONFIRM2_CAPTURE.md` (`e7c2eebc`); `results/voldial/easy_split_v2.tsv` (`7fa7f1a1`). `n/r` = not recorded in a committed file.

<!-- end: dstats_sets -->

<!-- block: dstats_bands -->
<!-- written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand -->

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

<!-- end: dstats_bands -->

<!-- block: dstats_convexity -->
<!-- written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand -->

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

<!-- end: dstats_convexity -->

<!-- block: dstats_families -->
<!-- written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand -->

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

<!-- end: dstats_families -->

<!-- block: dstats_overlap -->
<!-- written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand -->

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

<!-- end: dstats_overlap -->

<!-- block: dstats_pools -->
<!-- written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand -->

**Table 10.6. The widened mesh pool (pool v2) and its split by family**

| split | meshes | usable | usable, down-ranked | categories | families | origin: old pool | origin: extra closed meshes | origin: repaired open meshes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| train | 176 | 122 | 54 | 35 | 34 | 33 | 65 | 78 |
| validation | 34 | 24 | 10 | 7 | 6 | 7 | 11 | 16 |
| held-out (first and second sealed set) | 135 | 111 | 24 | 33 | 27 | 11 | 44 | 80 |
| all | 345 | 257 | 88 | 75 | 67 | 51 | 120 | 174 |

Revised split (`revision` field of the file: 14 fresh families moved to held-out before any scene was generated, 2026-12-03). `usable, down-ranked` meshes are served by the generator but flagged (dull, dark, oversized, tiny or large); `origin`: `v1` = a mesh of the old 51-mesh pool, `v2_extra33` = extra closed meshes (the 33 + 114 of `docs/POOL_WIDENING.md` section 2, as accepted), `v2_repaired` = open meshes closed by repair (`docs/POOL_WIDENING.md` section 3). The category count of the row `all` counts distinct names and the family count is the sum of the three splits.

Sources (path and last commit of each file): `results/poolwide/v2/SPLIT_v2.json` (`b8724122`). `n/r` = not recorded in a committed file.

<!-- end: dstats_pools -->

<!-- block: dstats_single -->
<!-- written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand -->

**Table 10.7. The single-food set: objects (one scene each) by split**

| split | scenes | categories | MetaFood3D objects | open-licence objects | MetaFood3D objects used as an item in an earlier plate set | with a suspect mass | median volume (mL) |
|---|---:|---:|---:|---:|---:|---:|---:|
| development | 51 | 22 | 46 | 5 | 38 | 9 | 72.8 |
| held-out | 28 | 11 | 27 | 1 | 26 | 9 | 55.9 |
| all | 79 | 33 | 73 | 6 | 64 | 18 | 66.7 |

One object alone on a plate per scene, serving scale 1.0 (`docs/MF3D_SINGLE.md` 0.4). The split is by category (`results/voldial/easy_split_v2.tsv`). An earlier plate set here means the older development plates, the validation plates, the train development plan or the first sealed set (`in_dev21`, `in_val95`, `in_train150_plan`, `in_sealed285`). Open-licence objects carry a volume truth only (mass from a default density, no energy value): they are excluded from mass and calorie numbers (`docs/MF3D_SINGLE.md` 0.4).

Sources (path and last commit of each file): `results/voldial/easy_split_v2.tsv` (`7fa7f1a1`); `results/mf3d/easy_objects.tsv` (`6c136079`). `n/r` = not recorded in a committed file.

<!-- end: dstats_single -->

<!-- block: dstats_confirm2 -->
<!-- written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand -->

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

<!-- end: dstats_confirm2 -->

<!-- block: dstats_confirm2groups -->
<!-- written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand -->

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

<!-- end: dstats_confirm2groups -->

<!-- block: dstats_scenestyle -->
<!-- written by pipeline/tools/writeup_dataset_stats.py from the files named below; do not edit by hand -->

**Table 10.10. Realised scene-style parameters of the 21 older development plates [D]**

| parameter | level | plates | share of the plates |
|---|---|---:|---:|
| scene style | home | 16 | 76.2 % |
| scene style | cafeteria | 5 | 23.8 % |
| plate outline | round | 4 | 19.0 % |
| plate outline | rounded square | 17 | 81.0 % |
| hard key light | yes | 8 | 38.1 % |
| hard key light | no | 13 | 61.9 % |
| window-frame pattern on the key light | yes | 0 | 0.0 % |
| window-frame pattern on the key light | no | 21 | 100.0 % |
| hand shadow | yes | 3 | 14.3 % |
| hand shadow | no | 18 | 85.7 % |
| glass-pane rig | yes | 5 | 23.8 % |
| glass-pane rig | no | 16 | 76.2 % |
| table surface | photographed texture | 13 | 61.9 % |
| table surface | plain colour | 8 | 38.1 % |
| board, tray or placemat under the plate | none | 14 | 66.7 % |
| board, tray or placemat under the plate | board | 2 | 9.5 % |
| board, tray or placemat under the plate | placemat | 4 | 19.0 % |
| board, tray or placemat under the plate | slate | 1 | 4.8 % |
| table objects | 0 | 5 | 23.8 % |
| table objects | 1 | 6 | 28.6 % |
| table objects | 2 | 5 | 23.8 % |
| table objects | 3 | 5 | 23.8 % |
| second dish on the table | yes | 4 | 19.0 % |
| second dish on the table | no | 17 | 81.0 % |

One row per level; the plates are the 21 plate scenes of set D (`pipeline/tools/writeup_dataset_scenestyle.py` read their scene specifications once; the specifications of the other sets are not in the repository, so no other set has realised shares). 21 plates are one small sample of the generator's random draws: compare them with the generator's probabilities of section 2.3, which are the expectation, not with a fitted rate.

Sources (path and last commit of each file): `results/dataset_scenestyle/D_plates.csv` (`uncommitted`). `n/r` = not recorded in a committed file.

<!-- end: dstats_scenestyle -->

## 11. Compute

Sources: `docs/VAL_CAPTURE.md`, `docs/VAL_REPEAT.md`, `docs/TRAIN_DEV.md`, `docs/CONFIRM_CAPTURE.md`, `docs/CONFIRM2_CAPTURE.md`, `docs/MF3D_SINGLE.md`, `docs/NIGHTGEN.md`, `docs/ARCHIVE_PLAN.md`

All rendering ran on GPUs of the university cluster (H100, RTX PRO 6000 Blackwell and, in the first chain, RTX 6000 and H200 cards, `docs/NIGHTGEN.md`); sensor variants and QA ran on CPUs. Where the documents give GPU-hours they are the sum of the elapsed times of the GPU tasks. A total over the whole project is not stated in any document read.

| set | stage | GPU-hours | detail | source |
|---|---|---|---|---|
| older development plates [D] | generation | not recorded | | |
| validation plates [C] | low-ring renders | 13.03 | 12 tasks, 107 renders, median 403 s (range 286 to 1050 s) per scene; wall time 1 h 34 min; RTX PRO 6000 Blackwell 71 scenes (mean 367 s), H100 36 scenes (mean 575 s) | `docs/VAL_CAPTURE.md` section 0 |
| | standard-capture generation | total not stated | median 419 s, mean 462 s, maximum 1642 s per scene | `docs/TRAIN_DEV.md` section 2 |
| | two repeats | 25.88 | 190 renders, median 481 s (quartiles 384 to 558 s); H100 96 renders (15.29 GPU-hours), RTX PRO 6000 94 renders (10.58) | `docs/VAL_REPEAT.md` section 3.3 |
| train development plates [B] | generation | 48.81 | 30 tasks; accepted attempts median 786 s, mean 937 s, maximum 2353 s per scene | `docs/TRAIN_DEV.md` section 2 |
| | low-ring renders | 35.48 | 28 tasks; the 127 renders took 26.97 GPU-hours (mean 764 s each); generation and renders together 84.29 of a 90-hour budget; wall time 10 h 11 min | `docs/TRAIN_DEV.md` section 2 |
| first sealed set [A] | low-ring renders | 58.5 | 308 renders, median 712 s (minimum 403 s, maximum 1532 s) per scene; H100 for 228 scenes, RTX PRO 6000 Blackwell for 80 | `docs/CONFIRM_CAPTURE.md` sections 6.5 and 6.6 |
| | standard-capture generation | total not stated | mean 657.9 s per accepted plate over 311 plates | `docs/MF3D_SINGLE.md` section 0.9 (quoting `results/confirm2cap/sizing.json`) |
| second sealed set [CONFIRM-2] | generation and all captures | 180.21 | generation 63.26 (30 tasks, 21 completed and 9 cancelled), renders 116.95 (60 tasks); the planning estimate was 174.2 | `docs/CONFIRM2_CAPTURE.md` sections 1.3 and 4.1 |
| single-food sets | re-draw of 8 scenes | 6.316 | 8 tasks of one H100, 0:35:13 to 1:27:20 each | `docs/MF3D_SINGLE.md` section 2.5 |
| | first pass | not stated | the plan's estimate was 0.489 GPU-hours per scene on the RTX PRO 6000 and 0.662 on the H100 | `docs/MF3D_SINGLE.md` section 0.9 |
| sensor variants (all sets) | CPU | none | about 25 s per scene and variant | `docs/CONFIRM2_CAPTURE.md` section 1.5 |

Table 11.1. The estimate for the second sealed set is 0.183 GPU-hours per accepted scene for generation, 0.190 per capture-1 render and 0.136 per repeat render (`docs/CONFIRM2_CAPTURE.md` section 1.3); the actual use was 180.21 GPU-hours. Storage of the second sealed set at the end of its run: 93.0 GB kept (`docs/CONFIRM2_CAPTURE.md` section 4.1). In the first chain, scenes took 230 to 340 s each on an RTX 6000, 13 to 15 scenes per hour per card (`docs/NIGHTGEN.md`).

*What is kept and for how long.* The raw frames of a capture (full-resolution RGB, depth and ids) are needed only to make another sensor variant or to finalise again; they are deleted after the variants and the QA exist (for the validation repeats on 2026-12-04: a new variant of a repeat now needs a re-render, `docs/VAL_REPEAT.md` section 6). Scans live on cluster scratch storage, where a file is purged 30 days after it was written; the plan for archiving them, including how closely a re-render reproduces a scan, is `docs/ARCHIVE_PLAN.md`. The committed files of the repository hold lists, counts and tables, never scans (section 2.4).

## 12. What the simulation does not contain

Sources: `docs/POOL_WIDENING.md`, `docs/LIDAR_SIM_V3.md`, `docs/SIM_V2.md`, `docs/PLATING.md`, `docs/VAL_REPEAT.md`, `docs/LOW_RING.md`, `docs/CONFIRM_CAPTURE.md`, `docs/synthetic_data.md`, `docs/OPEN_ASSETS.md`, `results/synth_v5/README.md`

Each row is a limit that the project's own documents state or that follows from a statement in them; none is a result of this kit. The wording of a result that rests on these scans must say that the scans are simulated.

| area | what the simulation does not contain or has not been checked against | source |
|---|---|---|
| food appearance | only the scanned textures of the meshes; yellow-green colour casts of some textures are known; some preview images were over-exposed; there is no real reference for the colour of cooked food and the colour correction of recipe v2 was left out of the bundle | `docs/POOL_WIDENING.md` sections 2, 7 and 8; `docs/SIM_V2.md` |
| food shape and state | single solid scanned objects: no piles, heaps, stacked or leaning items, no soft deformation, no liquids, soups, purees or leafy greens (excluded groups of the pool); scans are rigid in the physics step; untidy plating exists only as a separate benchmark | section 2.1; section 4.2; `docs/POOL_WIDENING.md` section 1; `docs/PLATING.md` |
| scene content | plates only (bowls out of scope); one procedural plate that carries the food (a second, empty dish can lie on the table: section 2.3); no person's hand in the image (a hand is only a shadow on the table), no cutlery on the plate; table objects only on the table; two hand-written scene styles, home and cafeteria, whose probabilities have no source recorded in the repository (nothing in it says that they were fitted to real scenes); the cafeteria style's glass-pane rig models the Nutrition5k capture rig seen from above, not a home or restaurant table | sections 2.3 and 3.1 |
| truth | the volume is the volume of a scanned mesh, not a physical measurement; the sheet volume is derived from the same mesh; 47 of 345 meshes have a suspect weight; repaired open meshes may carry odd patches; some held-out categories have very few usable meshes (the document names shrimp with 2 and nutrition bars with 1), so per-category numbers are coarse | section 7.4; `docs/POOL_WIDENING.md` sections 5 and 8 |
| depth sensor | fitted to 7 usable real iPad scans (iPhone LiDAR model) and to 2 real plate scans and 12 room scenes (second sensor model), calibration and not validation; the persistent bias amplitudes are assumptions; real low confidence comes in patches and the iPhone LiDAR model makes speckle; tilt and edge bleed of the iPhone LiDAR model were not confirmed on 150 scenes; the real scans are from an iPad, not an iPhone | section 6; `docs/LIDAR_SIM_V3.md` sections 1 and 8; `results/synth_v5/README.md` |
| pose drift | a generic random walk with jumps and no gravity anchor; two statistics moved the wrong way and the simulated noise is probably still too large; compared with two real scans | section 6.4; `docs/SIM_V2.md`; `docs/LOW_RING.md` section 0.6 |
| captures | 24-frame standard captures against 207 and 292 frames in the real scans; frames evenly spaced in time; lists conditional on a clear low-ring path (a tall table object near the plate removes a plate); repeats hold the device parameters and the person's habits fixed, so they are more alike than real repeats; the render noise has no exposed seed | section 5; section 8.3; `docs/VAL_REPEAT.md` section 1.3 |
| transfer to real meals | only two real weighed scans of two foods exist and they are not part of these sets; the project's survey cites literature on training with synthetic data (`docs/synthetic_data.md`, "Sim-to-real evidence"), which was not re-checked for this kit; this chapter makes no claim of transfer | section 1; `docs/synthetic_data.md` |

Table 12.1. A result on these scans measures the pipeline's behaviour on renders of scanned foods with a modelled sensor. It is not a measurement of accuracy on real meals.

## 13. Reproduce

Sources: `docs/CONFIRM_CAPTURE.md`, `docs/CONFIRM2_CAPTURE.md`, `docs/VAL_REPEAT.md`, `docs/MF3D_SINGLE.md`, `docs/LIDAR_SIM_V3.md`, `docs/NIGHTGEN.md`, `docs/POOL_WIDENING.md`, `docs/TRAIN_DEV.md`, `docs/REAP_CHECK.md`, `pipeline/synth/batch.py`, `ng2_worker.sbatch`

The commands below are the ones the documents and scripts record; angle brackets are values a reader fills in. Generation, renders and the cluster-side QA ran as batch jobs on the university cluster through the shell scripts of the `scripts/` directory; the python commands run from `pipeline/` with `PYTHONPATH` set to the repository root and `pipeline/`, in the environment of the scene generator (Blender 4.2.1 with BlenderProc 2.8, Taichi and the packages of `pipeline/synth/requirements.txt`). Where a command is not recorded the text says so.

### 13.1 One scene (the standard capture)

The production worker of the generation chain (`ng2_worker.sbatch`, function `gen_one`) calls the generator once per scene with this command; the seed is the queue seed plus 1000 times the attempt number, the layout and the recipe come from the plan:

```
python -m synth.batch --assets <assets_SET.jsonl> --root <generation root> \
  --n 1 --start <scene number> --seed <seed> --spp 128 --views 24 --preset hard \
  --physics mpm --mpm-time 2.0 --collision-cache <cache> --online-dir <online assets> \
  --noise-profile iphone_v2 --mesh-only --mesh-dish alternate --mesh-scale 0.95 1.05 \
  --asset-rejects <asset_rejects_v2.json> --mesh-plan <plan.json> <layout> \
  --keep-raw --no-amodal [--recipe v2] --blender <blender 4.2.1 directory>
# crowded layout:  --mesh-layout crowded --mesh-gap-mm 0.1 0.4
# sparse layout:   --mesh-margin-mm 7 --mesh-items 2 4
```

For a single-food scene the same command is used with a one-item plan, serving scale 1.0 and `--recipe v2:rot,traj` (`docs/MF3D_SINGLE.md` section 0.7; job script `mf3_scene.sbatch`, section 1.2 there). The command that made the older development plates is not recorded in the documents read: they were made by earlier versions of the generator.

### 13.2 The plans

The plan of a set is written before any scene is rendered. First sealed set: the planner `eval.poolwide_ng2_plan`, then `python -m eval.poolwide_ng2_plate plan --sets confirm --id-offset 400 --n-confirm 125 --targets confirm=300` for the second layer of the plate-only plan (`docs/POOL_WIDENING.md` section 10). Train development plates: `python -m tools.traindev_select`, and `python -m tools.traindev_select verify` recomputes its statistics without the solver (`docs/TRAIN_DEV.md` section 1). Second sealed set: `python -m tools.seal2_plan` (`docs/CONFIRM2_CAPTURE.md` section 1.2; its arguments are in `pipeline/tools/seal2_plan.py`).

### 13.3 Further captures of a settled scene

The low-ring capture replays the sampler of the standard scene with the real generator code, checks that everything but the camera equals the settled scene, and renders the 32-frame path (`docs/CONFIRM_CAPTURE.md` section 2):

```
python -m synth.batch --lowring T2 --from-settled <generation root> --root <output root> \
  --start <scene number> --seed <seed argument of the standard scene> <the other arguments of the standard scene> \
  --keep-raw --no-amodal --max-attempts 1
```

`eval.confirmcap.render_args` builds the full argument list from one row of the job table. The complete-coverage capture is the same command with `--lowring T6` (`docs/MF3D_SINGLE.md` section 0.7). Repeats: `python -m eval.valrep batch --rep K -- <the synth.batch arguments of the scene's low-ring capture, with --root of the repeat>` for the validation plates (`docs/VAL_REPEAT.md` section 1.4) and `eval.seal2cap batch --rep K` for the second sealed set (`docs/CONFIRM2_CAPTURE.md` section 1.5), K being 2 or 3.

### 13.4 A sensor variant

```
python -m eval.lidarsim_make --gen <generation root> --scenes <file with scene ids> \
  --out <variant root> --variants v3b_nom,v3b_high
```

on a CPU, from `pipeline/`; it needs `<generation root>/scans/<scene>`, `<generation root>/specs/<scene>/spec.json` and `<generation root>/raw/<scene>/frame_*.npz` (`docs/LIDAR_SIM_V3.md` section 6). Variants of the low-ring captures and of the repeats are made by `eval.confirmcap.make_variants` and `eval.lidarsim_refinalize` (`docs/CONFIRM2_CAPTURE.md` section 1.5). The TrueDepth variant is made by `eval.tdsim_make` (`docs/NIGHTGEN.md`).

### 13.5 The quality gates and the reap check

Generation gate: `python -m synth.qa_gate <scans> --out <QA directory> [--assets <asset index>]` (`pipeline/synth/qa_gate.py`). Capture gates: `python -m eval.confirmcap qa ... --identity-tol-rel 1e-12 --identity-tol-abs 1e-12`, then the stages `lists` and `e2only` (exact job commands: `docs/CONFIRM_CAPTURE.md` section 7; the lists are a pure function of the manifest and the per-scene QA records, so the same inputs give byte-identical files). Reap check: the shell script `reapcheck.sh` with `PRESET` set to the set (`docs/REAP_CHECK.md` sections 2 and 7).

Tests of this machinery (no cluster data needed): `pipeline/tests/test_synth*.py`, `pipeline/tests/test_confirmcap.py`, `pipeline/tests/test_lowring.py` and `pipeline/tests/test_valrep.py`; `docs/CONFIRM_CAPTURE.md` section 7 states how many pass.

### 13.6 The tables of this chapter

```
PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_dataset_stats.py --write   # rewrite the generated blocks and files
PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_dataset_stats.py --check    # compare them with fresh output
python3 -m pytest pipeline/tests/test_writeup_dataset.py -q
```

The script reads committed files only and never a scan of a sealed set (`pipeline/tools/writeup_dataset_stats.py`).

## 14. Open questions and what is not recorded

Sources: `docs/POOL_WIDENING.md`, `docs/OPEN_ASSETS.md`, `docs/MF3D_SINGLE.md`, `docs/CONFIRM_CAPTURE.md`, `docs/CONFIRM2_CAPTURE.md`, `docs/SIM_V2.md`, `docs/LIDAR_SIM_V3.md`, `docs/synthetic_data.md`, `docs/dataset_curation.md`, `docs/SIZE_POLICY.md`, `results/synth_v5/README.md`, `results/synth_v5/sensor_table_v2.md`, `pipeline/synth/mpm.py`, `pipeline/synth/spec.py`

### 14.1 Questions for the owner and items not recorded

| item | what is missing | where the answer would be |
|---|---|---|
| reason for plates only | the documents record the scope decision of 2026-12-03 and GPU time as the scarce resource, not the owner's own reason (section 3.1) | the owner |
| source of the pose-drift values | the translation step U(0.5, 3) mm, the momentum U(0.3, 0.8) and the jump rule (probability 0.05, 5 to 10 mm) are in the code; no document says where they come from (section 6.4) | the owner or the history of `pipeline/synth/lidar.py` |
| other parameters of the iPhone LiDAR model | the origin of the incidence law (45 and 15.7 degrees), the confidence coefficients (the code comment says fitted on the real scans), the three-way variance split ("assumed"), the persistent bias amplitude and the factor 0.4 of `smooth_depth` (section 6.2) | `results/synth_v5/iphone_v1_fit.json` and the owner |
| the real reference scans | what the 7 usable real iPad scans of the fit are (who recorded them, when, with which device), and whether the 2 real plate scans (iPad14,3) are among them; the edge rows use the 2 of the 7 that have food masks (section 6.2) | `results/synth_v5/`, the owner |
| render denoising | whether the renderer's default denoising was on in the version used (section 4.5) | the render configuration of the cluster environment |
| phone camera model | evidence for the ranges of `PhoneCamera.sample`; no document records a fit to real phone images (section 4.5) | the owner |
| GPU of each render | the GPU model of each standard capture is not in the manifest (`docs/CONFIRM_CAPTURE.md` section 6.6); how many scans used the Bullet fallback is not counted | the job logs of the cluster |
| open-licence foods | two default densities: 0.80 g/mL in `docs/OPEN_ASSETS.md` and `docs/CONFIRM2_CAPTURE.md` section 1.4, 0.9 g/mL in `docs/MF3D_SINGLE.md` section 0.4 (section 2.3); only volume truth is used for them | `pipeline/synth/density.py` |
| counts of the older development plates | generation compute, the list of meshes, the gate results at generation (sections 8.3 and 11) | not in the repository |
| counts of the first sealed set | the generation-stage rejections and the total compute (sections 8.3 and 11) | the generation chain's manifest |
| second sealed set | the categories and the convexity of its items are not tabulated, because per-scene content is sealed (Tables 10.1 and 10.3) | the scoring, after it exists |
| convexity | not stored for the train development and older development plates and not tabulated for the single-food sets (Table 10.3) | a re-run of the per-item truth tool |
| gate thresholds | restated only by example (Table 8.1) | `GEOM_THRESH` and `IMAGE_THRESH`, and `thresholds.json` of each QA run |
| single-food held-out events | which events used the held-out scenes and how often is stated by the studies, not by this chapter (section 9.6) | `docs/VOL_DIAL.md`, `docs/S3D_EASY.md`, `docs/S3D_FIT.md` |
| PENDING | the sealed scoring on the second sealed set (section 9.5) | the results files of that scoring, which do not exist yet |

Table 14.1.

### 14.2 Contradictions between documents (both quoted, not reconciled)

1. *Single-food counts.* The planning notes say 46 development and 28 held-out objects; `docs/MF3D_SINGLE.md` section 0.6 (2026-12-04) declares an object-level split of 49 and 30; section 2.6 (2026-12-05) gives 51 scenes in 22 categories and 28 in 11 after the re-draw; the volume and SAM 3D studies used the 46 scenes that existed when they started (section 9.6).
2. *Default density of open-licence foods.* 0.80 g/mL in `docs/OPEN_ASSETS.md` (2026-12-03) and `docs/CONFIRM2_CAPTURE.md` section 1.4; 0.9 g/mL in `docs/MF3D_SINGLE.md` section 0.4 (the density table of `pipeline/synth/density.py`, "piece of food").
3. *Usable MetaFood3D meshes.* `docs/synthetic_data.md` (2026-10-11): 637 meshes in 108 categories on disk, 522 usable in 100 categories (volume from the sheet when the mesh is open), 743 in 131 categories in the paper; `docs/POOL_WIDENING.md` (2026-12-03): 345 usable in 75 categories (closed or repaired meshes only, after later filters). The later document governs this chapter (section 2).
4. *Plan against what was built.* `docs/dataset_curation.md` (draft 2026-10-13) planned plates 60 % and bowls 40 %, object-disjoint 80, 10 and 10 % splits and targets of 2000, 200 and 300 scenes; the sets built are plates only, with a split by family planned as 65, 15 and 20 % and 176, 34 and 135 meshes in the end, and far fewer scenes (sections 2 and 3).
5. *Number of sealed families.* Planning notes spoke of "11 of the 33 sealed families"; the first sealed set has 27 family units and 33 categories (`docs/SIZE_POLICY.md` section 0.4; section 9.4).
6. *Pose tilt of the simulator.* `results/synth_v5/sensor_table_v2.md` has the simulated per-frame tilt of 0.84 degrees inside the real range on 5 scenes; `results/synth_v5/README.md` reports 1.72 degrees on an independent check of 150 scenes and says it does not confirm the tuning. These are different samples, not different files (section 6.4).
7. *Physics model of the scans.* The module docstring of `pipeline/synth/mpm.py` says scans are "stiff elastic"; the code makes them rigid bodies (section 4.2).
8. *Camera path ranges.* The docstring of `orbit_poses` in `pipeline/synth/spec.py` quotes a ring elevation of 35 to 65 degrees and a plate span of 0.62 to 0.90 of the image width; the code draws 36 to 62 degrees and 0.60 to 0.90 (section 5.1: the code is quoted).
9. *Status of the synth_v5 files.* `results/synth_v5/README.md` says "Nothing here is committed" (status line of 2026-11-12); the files are in the repository now.
