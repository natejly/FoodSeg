# MF3D-single: the EASY-single set (single easily identified foods alone on a plate, for tuning the volume stage)

Status: section 0 (the declaration) written 2026-12-04 by track MAIN/mf3d, stage 1, BEFORE any scan of this set existed and before any arm was scored. Sections 1 and later (the stage-1 record: what was built, submitted and checked) are added at the end of stage 1.
**This is a benchmark report on assets that development has already used, NOT a sealed test. The meshes are development-exposed (section 0.6 counts how many were in an earlier scene set). Nothing is tuned or selected on the results of this set by this document; the volume tuning that will use the DEV objects is a separate track (MAIN/voldial), and its TEST objects are scored once, at the end.**
The sealed CONFIRM sets are untouched: no file of `results/confirm/sealed/SEAL.json` is edited (`scripts/famm_seal_check.py` before every commit), no scene of the new sealed set (ids s996000-s997999) is run or read.

## 0. Declaration

### 0.1 What the set is
EASY-single: every scanned food object of an EASY category (section 0.5) alone on a plate, one scene per object, at serving scale exactly 1.0, made with the CURRENT scene generator (`synth.batch`, hard preset, `--mesh-only` with a one-item mesh plan, MPM physics, the plate rule) and captured three ways from the SAME settled scene: **T0** (the stock capture, 24 frames), **T2** (stock + the low ring, 32 frames) and **T6** (the complete-coverage capture, 64 frames; `pipeline/synth/lowring.py`, docs/LOW_RING.md), sensor `iphone_v2`, plus the sensor variant `lidar_v3b` nominal (`v3b_nom`) of every capture as a CPU step from the kept raw frames. The truth is the generator's own `gt.json` (exact item volume, mass, kcal at scale 1.0). The set is for tuning the volume stage of the pipeline on the DEV objects (section 0.6); the reference arms of section 0.8 say where the frozen configuration stands on it.

Scope change (owner, 2026-12-04, second message): the first brief asked for the broad single-object benchmark (every object of the pool, up to 3 per category, named MF3D-single) and for an EASY-plates set (60 plates of 2 to 4 EASY foods). Both are DEFERRED and nothing is built or queued for them; how they would be added is in section 0.10.

### 0.2 Licence
MetaFood3D is CC BY-NC 4.0; the open-licence foods are CC0 (Poly Haven). **No mesh, texture or rendered image of either is committed**: this repository gets tables, small CSV / JSON files and code only. Scans, renders and meshes stay on cluster scratch (purged after 30 days).

### 0.3 Object universe and filters (counts from `results/mf3d/easy_funnel.json`)
* MetaFood3D objects the generator can serve with exact volume truth = pool v2 (`results/poolwide/v2/pool_v2_index.jsonl`, docs/POOL_WIDENING.md): 345 meshes in 75 categories (closed or pymeshfix-closed meshes; sheet volume within 15 %; density 0.25-1.3 g/mL; at most 22 cm and 700 mL; no bowl scans, no `(` categories, none of the excluded groups; the colour / black-hole rejects of `asset_rejects_v2.json` are not in the index).
* Filter 1 (texture and shape quality): status `usable`; the 88 `usable_downranked` meshes (dull, dark or oversized textures, tiny or large items) are left out because a set of foods that must be recognised at a glance should not contain them. Left: 257.
* Filter 2 (the plate rule): `mesh_place.eligible(asset, "plate")` applied to the real mesh footprint, per mesh from `results/mf3d/mesh_plate_eligibility.tsv` (volume <= 250 mL and footprint radius x 1.05 <= 0.099 m; the per-mesh values were read from the cluster file `$S/nightgen2/inputs/prep_cache.json` and reproduce the committed per-category counts of `results/poolwide/ng2/placeable.json` in all 75 categories). Left: 225 objects in 68 categories. Bowl-content categories are not in the pool (`X(bowl)`), and bowls are out of scope.
* Open-licence foods (`results/openassets/assets_open.jsonl`, docs/OPEN_ASSETS.md): 19 food records, 12 accepted by the project's open-asset filters (`open_ok`), 6 of them pass the plate volume test (lychee, lime, onion, sweet potato, lemon, kiwi). The footprint half of the plate rule needs the real mesh and is checked by a cluster pre-flight before the first GPU job; an open object that fails it is removed and not replaced.
* Candidate objects: 231 (225 MetaFood3D + 6 open) under 71 category names (68 MetaFood3D names + lemon, lime, lychee; kiwi, onion and sweet potato exist in both sources and are ONE category each). A category NAME is the pool field `name` (lower case words, e.g. `baked potato`; for open foods their category). `results/mf3d/easy_names.tsv` lists the names.

### 0.4 What a scene is, and the truth
One object at scale 1.0 (`"scale": 1.0` in the mesh plan entry; the generator keeps it, no random serving scale), layout `crowded` (the single piece sits at the dish centre), dish `plate` (procedural plate, sized by the generator to the object), all other randomisation (lighting, table, camera jitter, clutter) the generator's own. Truth, from `gt.json` of the scan: MetaFood3D objects: volume = closed-mesh volume (equal to the sheet volume; per-object sheet volume in `easy_objects.tsv`), mass = the sheet WEIGHT, kcal = the sheet kcal; 79 objects in all. **Open-licence objects have a volume truth only**: the volume of the closed mesh; the generator labels their mass as volume x 0.9 g/mL (its density table for a piece of food, `synth/density.py`) and they carry no kcal, so they are excluded from every mass and calorie number (they stay in volume and name numbers; the doc and tables say so). Objects whose sheet weight is out of line with their category (`mass_suspect`) are excluded from mass and calorie numbers as in docs/VAL_DEV_TABLE.md. Per-object truth fields are in `results/mf3d/easy_objects.tsv`.

### 0.5 The EASY list: by NAME only (`results/mf3d/easy_categories.tsv`, `easy_label_runs.json`)
Every one of the 71 category names of section 0.3 was labelled EASY or NOT by two OpenAI models, gpt-6-luna and gpt-6.2-sol, text only (no image, no count, no pipeline result; nobody looked at any naming table or per-family error while this was made), one request per about 40 names (40 names per request: 2 requests per model of 36 and 35 names in alphabetical order), strict JSON output (`name`, `label` in EASY, NOT), through the plumbing of `eval.name_judge` (Responses API backend, request cache, key redaction, spend ledger; `pipeline/eval/mf3_easy.py`, 13 tests; the key is read at run time from the key file into process memory, never printed or written; this machine only). The request holds nothing but this rule text (sha256 `60a83ed4ecd0`) and the names:

> Label each food name EASY or NOT. EASY = a single-ingredient food in its whole or simply cut natural form that an ordinary adult would name correctly at a glance when it lies alone on a plate: whole or sliced fruit, berries, raw or plainly cooked whole vegetables, a piece of cheese, an egg, plain bread or a roll, plain nuts. NOT = mixed or prepared dishes, battered, fried or sauced foods, baked goods with fillings, processed snacks and sweets, anything whose identity depends on what is inside it, and anything commonly confused with a similar-looking food.

**EASY = both models say EASY.** Result: 33 of 71 names EASY; both models NOT 36; exactly one model EASY 2 (croissant and salmon grill: gpt-6.2-sol said EASY, gpt-6-luna said NOT, so both are NOT in the final list). The list was not adjusted by hand. Calls: 4, models returned `gpt-6-luna` and `gpt-6.2-sol`, effort low (the plumbing's fixed setting), spend of this step 0.0119 USD against the cap of 1.00 USD (project total 12.442815 USD of 75, the latest record before this step being 12.430918, ledger `/home/nate/data/foodseg_main/mf3d/easy_llm/`). The rule was fixed before the call and a result below 12 categories would have stopped the track instead of changing it.

### 0.6 Objects per category (seeded rule), DEV / TEST split, exposure
* **Selection.** Per EASY category up to 3 objects of the candidates (both sources together): rank key = (closure class, sha256("easy-select-v1|" + object id)); closure class 0 = natively closed mesh (MetaFood3D `mesh_weld`; open `closed` / `closed_after_weld`), 1 = otherwise (MetaFood3D `mesh_repaired_meshfix`; open `closed_after_fill`); the first 3 in ascending key order. No look at any result, image or exposure flag entered the choice. Result: **79 objects in 33 categories** (73 MetaFood3D + 6 open-licence; categories with 3 / 2 / 1 objects: 21 / 4 / 8), scenes s998000-s998078 in the order (category, object id); the per-object table is `results/mf3d/easy_objects.tsv` (also: sheet and truth fields, volume source, closure class, exposure columns).
* **DEV / TEST split of the OBJECTS** (owner's rule; `results/mf3d/easy_split.tsv`: object, category, split): within each category sort the selected objects by sha256(object id + "easy-split-v1") (hex, ascending); with 3 objects the first two are DEV and the third TEST; with 2 objects one each (first DEV); with 1 object DEV if the first hex digit of its hash is even, else TEST. Result: DEV 49, TEST 30 (MetaFood3D 46 / 27, open 3 / 3). **All tuning is done on DEV objects; TEST objects are scored once, at the end, by another track.** In this track the reference arms (0.8) run on DEV objects only; the TEST lists are written but nobody opens a TEST scan result before that final scoring.
* **Exposure** (descriptive stratum; `results/mf3d/mesh_exposure.tsv`, built from committed per-scene item tables of the four sets, the planned train scenes of `results/traindev/selection.json` and the November run's `per_object.csv`): of the 73 MetaFood3D objects, 64 were used as an item in at least one of the four earlier scene sets (older development 21 plates, validation 95, the train development plan, the first sealed set) and 9 were not; 35 were in the November MetaFood3D end-to-end run (299 objects). The 6 open objects have no earlier use. These sets used the same meshes in other plates: they are development-exposed assets. **A comparison "used" against "never used" is reported as a stratum and is not a selection.**

| category | objects | MetaFood3D / open | DEV / TEST | volumes (mL) |
|---|---|---|---|---|
| apple | 3 | 3 / 0 | 2 / 1 | 240.8, 198.5, 221.7 |
| asparagus | 2 | 2 / 0 | 1 / 1 | 5.1, 7.3 |
| avocado | 3 | 3 / 0 | 2 / 1 | 83.4, 209.1, 201.8 |
| bagel | 1 | 1 / 0 | 1 / 0 | 218.5 |
| baked potato | 3 | 3 / 0 | 2 / 1 | 234.8, 178.1, 183.5 |
| bell pepper | 3 | 3 / 0 | 2 / 1 | 21.2, 12.7, 13.1 |
| broccoli | 3 | 3 / 0 | 2 / 1 | 23.7, 32.7, 14.6 |
| cabbage | 3 | 3 / 0 | 2 / 1 | 55.5, 45.9, 55.3 |
| carrot | 1 | 1 / 0 | 0 / 1 | 22.6 |
| cauliflower | 3 | 3 / 0 | 2 / 1 | 79.2, 69.4, 39.7 |
| chicken breast | 3 | 3 / 0 | 2 / 1 | 116.3, 149.5, 245.8 |
| chicken thighs | 3 | 3 / 0 | 2 / 1 | 109.6, 178.4, 208.7 |
| chicken wings | 3 | 3 / 0 | 2 / 1 | 81.4, 38.4, 42.4 |
| cucumber | 2 | 2 / 0 | 1 / 1 | 65.8, 60.4 |
| edamame | 1 | 1 / 0 | 1 / 0 | 4.9 |
| egg | 3 | 3 / 0 | 2 / 1 | 53.2, 52.2, 56.4 |
| green bean | 3 | 3 / 0 | 2 / 1 | 6.6, 6.9, 6.6 |
| kiwi | 3 | 2 / 1 | 2 / 1 | 64.0, 14.5, 231.0 |
| lemon | 1 | 0 / 1 | 1 / 0 | 222.6 |
| lime | 1 | 0 / 1 | 0 / 1 | 137.5 |
| lobster | 1 | 1 / 0 | 0 / 1 | 169.2 |
| lychee | 1 | 0 / 1 | 0 / 1 | 37.3 |
| mango | 1 | 1 / 0 | 0 / 1 | 113.2 |
| melons | 3 | 3 / 0 | 2 / 1 | 23.0, 52.5, 33.8 |
| onion | 3 | 2 / 1 | 2 / 1 | 108.5, 37.3, 168.9 |
| peach | 2 | 2 / 0 | 1 / 1 | 176.6, 20.1 |
| pork chop | 3 | 3 / 0 | 2 / 1 | 196.6, 187.0, 201.9 |
| shrimp | 2 | 2 / 0 | 1 / 1 | 13.5, 16.2 |
| strawberry | 3 | 3 / 0 | 2 / 1 | 57.7, 13.6, 38.5 |
| sweet potato | 3 | 2 / 1 | 2 / 1 | 195.0, 217.1, 183.6 |
| tomato | 3 | 3 / 0 | 2 / 1 | 88.0, 92.3, 74.2 |
| tomato slice | 3 | 3 / 0 | 2 / 1 | 36.1, 18.5, 66.7 |
| yeast bread | 3 | 3 / 0 | 2 / 1 | 116.1, 127.0, 72.8 |

### 0.7 The scenes: generator, flags, captures, identifiers, quality gates
* **Generator.** `python -m synth.batch ... --mesh-only --mesh-plan plan.json --mesh-layout crowded --noise-profile iphone_v2 --physics mpm --mpm-time 2.0 --spp 128 --views 24 --keep-raw --no-amodal --recipe v2:rot,traj` exactly as the nightgen2 worker runs a scene (docs/NIGHTGEN.md, `scripts/bouchet/ng2_worker.sbatch`), with a mesh plan of one item per scene (scale 1.0) and, for the open objects, their asset rows merged into the set's own asset file with `serve: "plated"` (data-only; without it the generator raises a KeyError for whole produce). No file listed in `results/confirm/sealed/SEAL.json` is edited; the generator code is the committed code unchanged.
* **Pose noise: recipe flags `rot` and `traj` of generator recipe v2 for EVERY scene and every capture** (owner's instruction; `pipeline/synth/simv2.py` `scale_pose_noise`, applied in `pipeline/synth/finalize.py`): rotation step x 0.5 (`rot`) and the random-walk steps and jump rate rescaled to the frame spacing (`traj`: the total drift of a capture does not depend on its frame count; `traj` also selects the steeper v2 orbit for the stock path, as for the T4 / T5 arms of docs/LOW_RING.md). The other recipe-v2 flags (`fx`, `clutter`, `conf`, `meta`) are NOT used; recipe v1's pose law is not used. The flags each scene actually used are read back from its `gt.json` (`provenance.recipe`) by the capture QA and written per scene and capture into `lists/summary.json`.
* **Captures** from the same settled scene (physics run once, in the T0 generation): T0 = the generation render, 24 frames; T2 = `--lowring T2 --from-settled` (the 24 stock frames + 8 at about 20 degrees elevation, 32 frames); T6 = `--lowring T6 --from-settled` (64 frames on rings at elevation 15, 30, 50, 70 degrees and a near-overhead pass, full 360 degrees azimuth, the stock frames not included). All three use the existing arms of `pipeline/synth/lowring.py` unchanged, so T6 needs no change of sealed generator code. Raw render frames, the exported (drifting) poses, the true poses and `gt/depth_clean` are kept for the ground-truth-pose and clean-depth runs of the volume track. Sensor variant `v3b_nom` for T0, T2 and T6 (CPU, `eval.lidarsim_make`, about 25 s per scene and variant in the earlier chains).
* **Identifiers.** Scene ids s998000-s998078 inside the reserved block s998000-s998299 (the block s998000-s998999 is reserved for this track); disjoint from every other set: `results/mf3d/easy_ids_check.json` (machine check against the {'max': 's995362', 'n_clashes': 0, 'n_ids': 2637}-line scratch id list of `results/confirm2cap/inputs/ids_in_use_scratch.txt`, {'bayes/raw/MANIFEST.tsv': {'ids': 47, 'seeds': 0}, 'confirm/e2only/rows_scenes.csv': {'ids': 22, 'seeds': 0}, 'confirm/main/rows_scenes.csv': {'ids': 285, 'seeds': 0}, 'confirm/s9/rows_scenes.csv': {'ids': 23, 'seeds': 0}, 'confirm/v3b_high/rows_scenes.csv': {'ids': 285, 'seeds': 0}, 'confirm/v3b_nom/rows_scenes.csv': {'ids': 285, 'seeds': 0}, 'confirm2cap/plan/plan.json': {'ids': 300, 'seeds': 0}, 'confirm2cap/plan/queue.jsonl': {'ids': 300, 'seeds': 2}, 'confirm2cap/plan/seal2_plan_meta.json': {'ids': 5, 'seeds': 0}, 'confirm2cap/smoke/summary_0.tsv': {'ids': 2, 'seeds': 0}, 'confirmcap/confirmcap_summary.json': {'ids': 310, 'seeds': 0}, 'confirmcap/primary/confirmcap_summary.json': {'ids': 310, 'seeds': 0}, 'corrfit/ap70_scenes.csv': {'ids': 82, 'seeds': 0}, 'corrfit/dev_scenes.csv': {'ids': 40, 'seeds': 0}, 'corrfit/main_scenes.csv': {'ids': 550, 'seeds': 0}, 'corrfit/np_scenes.csv': {'ids': 82, 'seeds': 0}, 'corrfit/npap70_scenes.csv': {'ids': 82, 'seeds': 0}, 'corrfit/raw/MANIFEST.tsv': {'ids': 25, 'seeds': 0}, 'corrfit/test_scenes.csv': {'ids': 29, 'seeds': 0}, 'corrfit_dual/cond_ap70_scenes.csv': {'ids': 127, 'seeds': 0}, 'corrfit_dual/cond_np_scenes.csv': {'ids': 127, 'seeds': 0}, 'corrfit_dual/cond_npap70_scenes.csv': {'ids': 127, 'seeds': 0}, 'corrfit_dual/dual_dev_scenes.csv': {'ids': 40, 'seeds': 0}, 'corrfit_dual/dual_gt_scenes.csv': {'ids': 550, 'seeds': 0}, 'corrfit_dual/dual_sam_scenes.csv': {'ids': 550, 'seeds': 0}, 'corrfit_policy/scenes_dev.txt': {'ids': 29, 'seeds': 0}, 'corrfit_policy/sensor_lidar_scenes.csv': {'ids': 57, 'seeds': 0}, 'corrfit_policy/sensor_lidclean_scenes.csv': {'ids': 57, 'seeds': 0}, 'corrfit_policy/sensor_v3b_high_scenes.csv': {'ids': 57, 'seeds': 0}, 'corrfit_policy/sensor_v3b_low_scenes.csv': {'ids': 57, 'seeds': 0}, 'corrfit_policy/sensor_v3b_nom_scenes.csv': {'ids': 57, 'seeds': 0}, 'corrfit_policy/sensor_v3p_scenes.csv': {'ids': 57, 'seeds': 0}, 'famm/dev/auto_rows/rows_scenes.csv': {'ids': 21, 'seeds': 0}, 'famm/dev/m_rows/rows_scenes.csv': {'ids': 21, 'seeds': 0}, 'famm/dev/plumbing_3scenes_sl_off.json': {'ids': 3, 'seeds': 0}, 'famm/dev/plumbing_3scenes_sl_on.json': {'ids': 3, 'seeds': 0}, 'famm/sealed/auto_rows/rows_scenes.csv': {'ids': 285, 'seeds': 0}, 'famm/sealed/m_rows/rows_scenes.csv': {'ids': 285, 'seeds': 0}, 'frozen/audit/dev_rescore/rows_scenes.csv': {'ids': 21, 'seeds': 0}, 'frozen/audit/dev_rescore_final/rows_scenes.csv': {'ids': 21, 'seeds': 0}, 'frozen/dev/kcal_scenes.csv': {'ids': 21, 'seeds': 0}, 'frozen/dev/rows_scenes.csv': {'ids': 21, 'seeds': 0}, 'frozen/val/famm/m_rows/rows_scenes.csv': {'ids': 95, 'seeds': 0}, 'frozen/val/kcal_scenes.csv': {'ids': 95, 'seeds': 0}, 'frozen/val/rows_scenes.csv': {'ids': 95, 'seeds': 0}, 'heat/raw/MANIFEST.tsv': {'ids': 137, 'seeds': 0}, 'lidarsim/raw/MANIFEST.tsv': {'ids': 57, 'seeds': 0}, 'lidarsim/volume/abl_all/summary.json': {'ids': 57, 'seeds': 0}, 'lidarsim/volume/abl_dev/summary.json': {'ids': 29, 'seeds': 0}, 'lidarsim/volume/gt4_all/summary.json': {'ids': 57, 'seeds': 0}, 'lidarsim/volume/gt4_dev/summary.json': {'ids': 29, 'seeds': 0}, 'lidarsim/volume/gt4_test/summary.json': {'ids': 28, 'seeds': 0}, 'lidarsim/volume/main_all/summary.json': {'ids': 57, 'seeds': 0}, 'lidarsim/volume/main_dev/summary.json': {'ids': 29, 'seeds': 0}, 'lidarsim/volume/main_test/summary.json': {'ids': 28, 'seeds': 0}, 'lidarsim/volume/v3b_all/summary.json': {'ids': 57, 'seeds': 0}, 'lidarsim/volume/v3b_dev/summary.json': {'ids': 29, 'seeds': 0}, 'lidarsim/volume/v3b_test/summary.json': {'ids': 28, 'seeds': 0}, 'lowring/aside_all_dishes/summary.json': {'ids': 40, 'seeds': 0}, 'lowring/aside_all_dishes_variants/summary.json': {'ids': 40, 'seeds': 0}, 'lowring/dev/summary.json': {'ids': 40, 'seeds': 0}, 'lowring/dev_variants/summary.json': {'ids': 40, 'seeds': 0}, 'lowring/pilot/dry_summary_partial.json': {'ids': 40, 'seeds': 0}, 'lowring/raw/MANIFEST.tsv': {'ids': 40, 'seeds': 0}, 'lowring/raw/out/MANIFEST.tsv': {'ids': 40, 'seeds': 0}, 'name3d/raw/MANIFEST.tsv': {'ids': 69, 'seeds': 0}, 'name3d/shortlist_diag_dev_sam.json': {'ids': 12, 'seeds': 0}, 'poolwide/ng2/plan.json': {'ids': 686, 'seeds': 0}, 'poolwide/ng2/plateonly/plan300/plan_new_scenes.json': {'ids': 250, 'seeds': 0}, 'poolwide/ng2/plateonly/plan300/queue_new.jsonl': {'ids': 250, 'seeds': 2}, 'poolwide/ng2/plateonly/plan_new_scenes.json': {'ids': 686, 'seeds': 0}, 'poolwide/ng2/plateonly/queue_new.jsonl': {'ids': 686, 'seeds': 6}, 'poolwide/ng2/queue.jsonl': {'ids': 686, 'seeds': 6}, 'posefix/raw/MANIFEST.tsv': {'ids': 54, 'seeds': 0}, 'posefix/raw/cluster/MANIFEST.tsv': {'ids': 54, 'seeds': 0}, 'posefix/raw/grav_list.txt': {'ids': 25, 'seeds': 0}, 'posefix/raw/half_list.txt': {'ids': 25, 'seeds': 0}, 'realmask/dev_vp_summary.json': {'ids': 2, 'seeds': 0}, 'sp2/dev/P0.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/P0T.ids.txt': {'ids': 29, 'seeds': 0}, 'sp2/dev/ca.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/caT.ids.txt': {'ids': 29, 'seeds': 0}, 'sp2/dev/cb.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p0r.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p1.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p2.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p3.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p3f.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p3fg.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p3g.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p3p.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p3r1.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p4.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p4b.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p4c.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p5.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p6.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p6p.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p7a.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p7b.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p7x3.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p7x4.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p8a.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p8aT.ids.txt': {'ids': 29, 'seeds': 0}, 'sp2/dev/p8b.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/dev/p8c.ids.txt': {'ids': 40, 'seeds': 0}, 'sp2/test/P0T.ids.txt': {'ids': 29, 'seeds': 0}, 'sp2/test/caT.ids.txt': {'ids': 29, 'seeds': 0}, 'sp2/test/p8aT.ids.txt': {'ids': 29, 'seeds': 0}, 'splat/B/res/N13.segb/scenes.csv': {'ids': 40, 'seeds': 0}, 'splat/B/res/N3.segb/scenes.csv': {'ids': 40, 'seeds': 0}, 'splat/B/res/P0.segb/scenes.csv': {'ids': 40, 'seeds': 0}, 'splat/B/res/S24.segb/scenes.csv': {'ids': 40, 'seeds': 0}, 'splat/B/res/ids.txt': {'ids': 40, 'seeds': 0}, 'surfbias/raw/MANIFEST.tsv': {'ids': 104, 'seeds': 0}, 'synth_v5/global_plane_stats.json': {'ids': 29, 'seeds': 0}, 'synth_v5/lists_heldout.txt': {'ids': 150, 'seeds': 0}, 'tdsim/main_gt/summary.json': {'ids': 57, 'seeds': 0}, 'tdsim/main_sam/summary.json': {'ids': 57, 'seeds': 0}, 'tdsim/res_gt/summary.json': {'ids': 57, 'seeds': 0}, 'tdsim/res_sam/summary.json': {'ids': 57, 'seeds': 0}, 'tdsim/sens_gt/summary.json': {'ids': 57, 'seeds': 0}, 'tdsim/smoke_v0_gt/summary.json': {'ids': 6, 'seeds': 0}, 'tdsim/smoke_v0_res_gt/summary.json': {'ids': 6, 'seeds': 0}, 'tdsim/views_iid_lidar_orig/summary.json': {'ids': 6, 'seeds': 0}, 'tdsim/views_iid_lidar_resc/summary.json': {'ids': 6, 'seeds': 0}, 'tdsim/views_iid_lidclean_resc/summary.json': {'ids': 6, 'seeds': 0}, 'tdsim/views_iid_nopose/summary.json': {'ids': 6, 'seeds': 0}, 'tdsim/views_iid_tdclean_resc/summary.json': {'ids': 6, 'seeds': 0}, 'tdsim/views_iid_tdm_orig/summary.json': {'ids': 6, 'seeds': 0}, 'tdsim/views_iid_tdm_resc/summary.json': {'ids': 6, 'seeds': 0}, 'tdsim/views_smooth_lidar_orig/summary.json': {'ids': 11, 'seeds': 0}, 'tdsim/views_smooth_lidar_resc/summary.json': {'ids': 11, 'seeds': 0}, 'tdsim/views_smooth_lidclean_resc/summary.json': {'ids': 11, 'seeds': 0}, 'tdsim/views_smooth_nopose/summary.json': {'ids': 11, 'seeds': 0}, 'tdsim/views_smooth_tdclean_resc/summary.json': {'ids': 11, 'seeds': 0}, 'tdsim/views_smooth_tdm_orig/summary.json': {'ids': 11, 'seeds': 0}, 'tdsim/views_smooth_tdm_resc/summary.json': {'ids': 11, 'seeds': 0}, 'traindev/selection.json': {'ids': 340, 'seeds': 0}, 'traindev/train_queue_order.txt': {'ids': 340, 'seeds': 0}, 'v7/list_v7.txt': {'ids': 120, 'seeds': 0}, 'valcap/valcap_summary.json': {'ids': 107, 'seeds': 0}, 'valrep/consensus/consensus_scenes.csv': {'ids': 95, 'seeds': 0}, 'valrep/pipe/rep2/kcal/kcal_scenes.csv': {'ids': 93, 'seeds': 0}, 'valrep/pipe/rep2/score_rows/rows_scenes.csv': {'ids': 93, 'seeds': 0}, 'valrep/pipe/rep2_m/kcal/kcal_scenes.csv': {'ids': 93, 'seeds': 0}, 'valrep/pipe/rep2_m/score_rows/rows_scenes.csv': {'ids': 93, 'seeds': 0}, 'valrep/pipe/rep3/kcal/kcal_scenes.csv': {'ids': 93, 'seeds': 0}, 'valrep/pipe/rep3/score_rows/rows_scenes.csv': {'ids': 93, 'seeds': 0}, 'valrep/pipe/rep3_m/kcal/kcal_scenes.csv': {'ids': 93, 'seeds': 0}, 'valrep/pipe/rep3_m/score_rows/rows_scenes.csv': {'ids': 93, 'seeds': 0}, 'valrep/valrep_summary.json': {'ids': 95, 'seeds': 0}, 'voldial/gate/gate_selection.json': {'ids': 16, 'seeds': 0}} committed plan / queue / manifest / list files and the reserved CONFIRM-2 block s996000-s997999: no clash). Render seed 999 (a retry uses 1999); neither is a seed of any earlier set.
* **Quality gates and retries.** Each capture passes `synth.qa_gate` (the standard scene gate, one-item scenes included: its pair checks return `na`), the identity checks of the stock scan against T2 (shared frames, sensor parameters, provenance, ground-truth poses) and, for T6, frame count, decodability, sensor identity, ground-truth poses and the same items / container / lighting as the stock spec. A scene whose generation or any capture fails a gate is regenerated ONCE with seed 1999; a second failure is final (dead, listed, not replaced). The lists contain only scenes whose three captures pass and whose variants exist.
* A one-item planned scene has never been rendered on a GPU before this set: the first run is a CPU smoke test (generation with Bullet physics, replays with `--settle-only`), then a GPU canary; the outcome is recorded in section 1.

### 0.8 Reference arms and scoring (declared now, run later; not part of stage 1)
* **Arms**: the frozen configuration exactly as on the 95 validation plates (docs/VAL_DEV_TABLE.md): BASE (T0, shipped), CAP (T2, shipped), SEG (T0, P8a + A1 + A5), FROZEN1 (T2, P8a + A1 + A5), NAM8 (T2, P8a + A1 with the 8B names) and the diagnostic rows GTM_T0 / GTM_T2 (GT masks and names) and ORN_T0 / ORN_T2 (oracle names), automatic stage order only; code unchanged from a fresh deploy (the seal of 810 files verified). They run on the DEV objects now; TEST objects only in the final scoring. T6 and the `v3b_nom` variants are inputs for the volume track, not frozen-arm inputs.
* **Metrics**: the frozen scorer's (`eval.frozen_score`): item volume APE and signed error against the generator truth, name right on the right item at the exact and the price level; plus item mass error against the SHEET weight (MetaFood3D objects, not `mass_suspect`) and per-plate calories on the single item; names also at the level "both judges accept" (`eval.name_judge`, judges gpt-6-luna and gpt-6.2-sol, committed verdict cache; new reference / predicted pairs judged later on this machine under the track's own cap).
* **Tables and intervals**: a per-category table and the overall table; 95 % percentile bootstrap intervals (B = 10 000, seed 0) CLUSTERED BY CATEGORY (the unit of independence is the food category, not the scene); descriptive strata: exposed against never-used meshes, MetaFood3D against open-licence objects, volume bands (below 20 mL, 20 mL and above). With 79 objects in 33 categories (8 of them with one object) the category-clustered intervals are wide; that is stated, not hidden.
* Nothing is tuned or selected on the results of the reference arms; they are a reading of the frozen configuration on assets the development has used.

### 0.9 Cost estimate (measured tables only; `results/mf3d/easy_estimate.json`, `pipeline/tools/mf3_estimate.py`)
Per scene: generation (mean 657.9 s over 311 accepted plate scenes of the first sealed set, `results/confirm2cap/sizing.json`) + T2 (validation set `results/valcap/render_times.tsv`, mean 367.0 s on the RTX PRO 6000, 574.9 s on the H100) + T6 taken as twice T2 (64 against 32 frames; an upper bound). That is 0.489 GPU-h per scene on the RTX PRO 6000 and 0.662 on the H100; for 79 scenes with a 20 % allowance for regenerated scenes: **46.3 to 62.7 GPU-hours** (RTX PRO 6000 to H100), well under the 100 GPU-hour limit. No one-item scene has been timed; the first canary scenes give the real figure, which `scripts/tools/cluster_eta.sh` reports while the array runs.

### 0.10 Deferred, and how it would be added
EASY-plates (60 plates of 2 to 4 EASY foods): run the standard planner (`eval.nightgen_plan.scene_items` through `synth.segbench_plan.prep`, the helpers the sealed sets used) on an assets file restricted to the EASY categories of `results/mf3d/easy_categories.tsv` (a pool file; the generator is unchanged), new ids in the reserved block s998300-s998399, the same captures and chain. The broad single-object benchmark (every plate-eligible usable object, up to 3 per category, the 36 non-EASY names included; EASY then a stratum of it): the same `tools.mf3_plan` with the EASY filter switched off, ids in s998400-s998899, to be started after the CONFIRM-2 capture has finished (its GPUs have priority), arms and scoring as in 0.8 with the category table over all names.

### 0.11 Files
`results/mf3d/`: `easy_names.tsv`, `easy_funnel.json`, `easy_categories.tsv`, `easy_label_runs.json`, `easy_objects.tsv`, `easy_split.tsv`, `easy_plan_meta.json`, `easy_ids_check.json`, `easy_estimate.json`, `mesh_plate_eligibility.tsv`, `mesh_exposure.tsv`, `plan/` (the generator inputs: `plan.json`, `assets_easy.jsonl`, `rows.tsv`, `ids.txt`, `collision_links.tsv`, `preflight_needed.tsv`; metadata rows only, the `path` fields point to cluster scratch). Code: `pipeline/tools/mf3_plan.py` (27 tests), `pipeline/eval/mf3_easy.py` (13 tests), `pipeline/tools/mf3_estimate.py`. Reproduce: `PYTHONPATH=pipeline python3 -m tools.mf3_plan names --out results/mf3d`; `cd pipeline && PYTHONPATH=..:. python3 -m eval.mf3_easy label` (needs the key file); `PYTHONPATH=pipeline python3 -m tools.mf3_plan plan --easy results/mf3d/easy_categories.tsv --out results/mf3d --plan-dir results/mf3d/plan --cluster-root /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/mf3d --first-sid 998000`.

## 1. Stage-1 record (what was built, checked and submitted; written 2026-12-05 after the submission, nothing of it is a result)

### 1.1 Commits and code that runs
Section 0 and the object, split and plan files: `6c136079` (before any scene existed). The capture chain: `d12cc434` (`pipeline/eval/mf3cap.py`, `scripts/bouchet/mf3_{scene,final,smoke,foot}.sbatch`, `mf3_{prep,deploy,submit}.sh`, `pipeline/tools/mf3_foot.py`; tests on stub generators: 96 mf3 tests at this commit, 104 at the next). Four fixes from an independent read of the chain by a second agent (no blocker found): `e3c8d7ab` (a crashed QA or variants step is not a verdict on a scene: exit 3, a `state/STOP` file, nothing rejected, the scene stays open; the stock scan is judged by the capture QA right after its generation, so a failed stock scan costs no T2 / T6 render; a stage killed by a timeout that the remaining wall time had shortened leaves the scene open; a failed smoke cancels the pending array). Deployed from the committed state to `$S/mf3d/code_e3c8d7ab` (and `code_d12cc434` for the smoke), `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`; `sha256sum -c` of the 793 sealed files of `pipeline/` and `scripts/` in the deployed copy: byte-identical to `results/confirm/sealed/SEAL.json`; `scripts/famm_seal_check.py` clean for every new path; no file of the seal was edited.

### 1.2 How a scene is made (per array task = one scene, `scripts/bouchet/mf3_scene.sbatch`)
T0 = the generation, exactly the nightgen2 worker's `synth.batch` command (`scripts/bouchet/ng2_worker.sbatch`) with `--recipe v2:rot,traj`, a one-item plan at scale 1.0 and `--keep-raw --no-amodal`; then the checks of the stock scene (exactly one item, the planned asset, plate, seed, recipe flags, MPM physics) and the capture QA of the stock scan; then the replays T2 and T6 from the SETTLED stock spec (`--lowring T2|T6 --from-settled <stock root>`, physics not re-run, `confirmcap.render_args`); then the capture QA of the three captures (`synth.qa_gate` through `run_scene`, pose / sensor / provenance identity of T2 against T0, frame counts 24 / 32 / 64 and decodability, ground-truth poses, the same items, container and lighting in T6, recipe flags `rot, traj` read back from every `gt.json`, seed, hemisphere-path sanity gates of T6); then the `v3b_nom` variants of the three captures (`eval.lidarsim_make` through `confirmcap.make_variants`, from the kept raw frames; raw frames are never deleted); then `state/done/<sid>.json`. A failure moves the attempt's outputs to `$S/mf3d/rejected/<sid>.a<k>/` (reason in `reason.txt`) and regenerates the scene once with seed 1999; two failures end in `state/dead/<sid>.json` (no replacement).
Layout of `$S/mf3d`: `plan/` and `collision/` (symbolic links to the caches of the 79 objects), `gen/ T2/ T6/` each with `{specs,raw,scans}/<sid>` (T0 = `gen`), `var/v3b_nom/{stock,T2,T6}/<sid>`, `qa/<label>/<sid>.json` and `qa_gate/`, `state/{done,dead,attempts}/` and `state/render_times.tsv`, `rejected/`, `lists/{all,dev,test}/{T0,T2,T6,v3b_nom_T0,v3b_nom_T2,v3b_nom_T6}.txt` (lines `<sid><TAB><scan dir>`, paired: only scenes whose three captures pass every gate and whose variants exist), `lists/summary.json` (per scene: status, attempt used, seeds, failed gates, recipe flags per capture, seconds per stage, host), `lists/FINAL_OK`, `ctl/DONE`, `FAILED`, `logs/`.

### 1.3 Checks before the GPU array
* Pre-flight job `35784618` (CPU): 79 asset rows, 0 failing; mesh and collision files exist for every object; the plate rule on the REAL mesh footprint of the six open-licence objects (radius x 1.05: kiwi 3.72 cm, lemon 3.70, lime 3.33, lychee 2.24, onion 3.89, sweet potato 3.38; limit 9.9 cm).
* CPU smoke `35784727` (Bullet physics, 2 spp, no GPU): the MetaFood3D apple `s998000` and the open-licence kiwi `s998045` were generated by the unchanged generator in 917 s and 824 s on CPU; each has exactly one item at scale 1.0 on a plate, recipe flags `rot, traj`; the T2 (32 frames) and T6 (64 frames) `--settle-only` replays passed every equality check of `lowring_batch`; `synth.qa_gate` pass (the kiwi with the warning `E4_orbit_azimuth`). `SMOKE OK`. The first array `35784728` (depending on that smoke, old code) was cancelled before it started and replaced by the one below with the reviewed code.
* No scene of this set had been rendered on a GPU before the array; no open-licence food had ever been rendered on a GPU (the generator's volume gate for the `closed_after_fill` open meshes kiwi and lychee against the rendered mesh is not verified).

### 1.4 Submission
Array `mf3_scene` job `35787388` (79 tasks, one GPU each, partitions `gpu_rtx6000,gpu_h100`, `--nice=0`, time limit 3 h per task, throttle 4 until the first scenes pass the capture QA, then raised with `scontrol update JobId=35787388 ArrayTaskThrottle=12`), `mf3_final` job `35787389` (CPU, afterany the array: lists and `ctl/DONE`). The submission was logged in `/home/nate/Thesis/COORDINATION.md` before it was made. The estimate of section 0.9 (46.3 to 62.7 GPU-h) is from measured tables; the real rate is read with `bash scripts/tools/cluster_eta.sh --jobs 35787388` once tasks have finished.

### 1.5 Facts and traps found while building (all handled in code or data)
* The generator raises a KeyError for a planned open-licence whole-produce object (kiwi, lemon, lime, lychee, onion) unless the asset row says `serve: "plated"`; the set's own asset file carries that data-only fix. The 14 pool keys the open rows lack are filled with None (listed in `results/mf3d/easy_plan_meta.json`).
* The truth mass of an open-licence object is volume x 0.9 g/mL (the generator's density for a piece of food), not the 0.8 of the asset index; no kcal. One MetaFood3D object also lacks a kcal value (`kcal_sheet` empty in `easy_objects.tsv`).
* `synth.batch` exits 0 on a failed scene: a stage counts as passed only when its `gt.json` exists and the stock check passes. A planned item that cannot be placed would give a scene with zero items (two wasted renders): the plate rule was applied to every object beforehand and the stock check rejects a zero-item scene.
* `eval.confirmcap`'s pose-identity and provenance checks are hard-wired to the T2 arm, and its row check compares recipe NAMES (a flag subset is named `custom`); the chain therefore has its own T6 and recipe checks.
* 14 of the 79 objects are below 20 mL and 6 below 10 mL (asparagus 5.1 and 7.3, edamame 4.9, green bean 6.6, 6.9 and 6.6): near the resolution of the 256 x 192 depth map. D5 / D6 / F5 of the QA gate have never been run on objects that small; a systematic rejection of them would show as dead scenes.
* The category names are food names. The project's family merges (chicken breast + chicken thighs + chicken wings, tomato + tomato slice, baked potato + sweet potato) are not applied to the category label of the DEV / TEST split; a leave-one-family-out analysis has to merge them itself. The DEV / TEST split is by object inside a category (the owner's rule), so a TEST object is a new OBJECT of a food already seen on DEV, not a new food.
* Disclosure: a read-only research agent that counted earlier uses of each mesh also opened four untracked planning files of the CONFIRM-2 plan (`results/confirm2cap/plan/*`: scene ids and planned meshes, no scene, scan or pipeline output) although the brief allowed only committed planning metadata; that count appears in no committed table of this set (`mesh_exposure.tsv` is built from committed files only) and nothing of CONFIRM-2 was run.

### 1.6 Not verified
Real GPU renders of one-item scenes (render seconds, whether the T6 sanity gates and D5 / D6 / F5 pass on real scans), the volume gate of the open `closed_after_fill` meshes, `eval.lidarsim_make` on real 64-frame raw frames, the share of scenes that need the second attempt (T2 failed 7 to 11 % in the earlier sets; T6 has more low frames and is expected to fail more often), and the disk use (about 1.7 GiB per scene with every raw frame kept, an estimate of the author of the chain, not measured).

### 1.7 Amendment (2026-12-05, after the first GPU tasks; the declaration of section 0 is unchanged)
The first GPU array (`35787388`, code `e3c8d7ab`) stopped itself within minutes: the stock QA of its first scene crashed with `No module named 'pipeline'` (the sbatch scripts set `PYTHONPATH=$CODE/pipeline`; `eval.gsr_gtcheck`, used by the ground-truth pose gate of `confirmcap.check_gt_pose`, imports `pipeline.*`; the CPU smoke never ran that gate). The crash safeguard of `e3c8d7ab` did its job: `state/STOP` was written, nothing was rejected or moved, the two scenes that had finished their generation (`s998000`, `s998001`) stayed open. Fix `0a6a2ab6` (the code root is on `PYTHONPATH`, test added), deployed to `$S/mf3d/code_0a6a2ab6`; a CPU re-run of the stock QA on the two existing stock scans passed (job `35788218`); the array was re-submitted as `35788244` (final `35788245`), the two scenes resume after their generation. Nothing was generated twice except `s998002` and `s998003`, whose generation was cancelled by `scancel` and restarts from scratch.

### 1.8 The first scenes on the GPU (2026-12-05, from `results/mf3d/capture/render_times_first_scenes.tsv`, the cluster's `state/render_times.tsv` at 02:23 EST)
Array `35788244` (throttle raised from 4 to 12 after the first scene passed). Scenes `s998000` (MetaFood3D apple) and `s998001` are DONE: T0 (24 frames), T2 (32 frames) and T6 (64 frames) pass the capture QA (the stock record, the T2 record with its identity checks, the T6 record; T6 with the warning `F2_depth_valid` on `s998000`), the three `v3b_nom` variants exist with 24 / 32 / 64 depth frames, and `gt.json` of all three captures carries the recipe flags `rot, traj`. Measured seconds per stage (one-item scenes, mean of the two where there are two): generation 459 and 498 s on the H100 (293 s on the RTX PRO 6000 for `s998002`), T2 replay 391 s (RTX PRO 6000) and 564 s (H100), T6 replay 850 s (RTX PRO 6000) and 1059 s (H100), QA 11 to 16 s, variants 42 to 68 s: about 0.44 GPU-h per scene on the RTX PRO 6000 and 0.61 GPU-h on the H100 (the estimate of 0.489 and 0.662 in 0.9; two scenes are not a rate). Sizes of `s998000`: stock scan 22 MiB, T6 scan 55 MiB, stock raw frames 262 MiB, T6 raw frames 707 MiB, T6 variant 40 MiB. `scripts/tools/cluster_eta.sh --jobs 35788244` at 02:23 EST: "2 of 79 tasks done, median task time 25 min, about 16 h 13 min left at the current concurrency (2 running, 75 pending, throttle 12)": the concurrency, not the throttle, is what limits it (the CONFIRM-2 chain started its generation array at the same time and the GPU partitions hold hundreds of pending jobs of other users).

## 2. Stage 2a (2026-12-05): the eight scenes that the capture QA gate rejected twice

Track MAIN/mf3d, stage 2a. Sections 2.1 to 2.4 (starting state, diagnosis, decision, procedure) were written BEFORE any re-draw was submitted; the results are added below them (2.5 and later) when the re-draw has finished. Nothing of the food pipeline was run on any scene and no volume estimate was read: the diagnosis uses the capture QA records and the noise-free ground-truth depth maps, the specs and the labelled ground-truth surface samples that every attempt kept. TEST scenes are handled by capture and QA only, exactly as the others.

### 2.1 Starting state (files: `results/mf3d/capture/summary_first_pass.json`, `render_times_first_pass.tsv`, `ctl_DONE_first_pass.txt`, `first_pass_dead/`, saved before anything was changed)
The first pass (array 35788244, code 0a6a2ab6) ended with 71 scenes done (63 at attempt 0, 8 at attempt 1) and 8 dead, a dead scene being one whose two attempts (seeds 999 and 1999) both failed a capture QA gate: s998010 baked potato, s998019 cabbage, s998023 cauliflower (TEST categories of the category-level split `results/voldial/easy_split_v2.tsv`) and s998044 kiwi, s998050 mango, s998053 melons, s998054 onion, s998064 strawberry (DEV categories). By that split the first pass left DEV 46 of 51 scenes (21 of 22 categories: the only DEV mango is dead) and TEST 25 of 28 scenes (11 of 11 categories). All 24 rejected attempts (16 scenes: the 8 dead ones and 8 that passed at the second attempt) failed `E2_near_plane` in the T6 capture, 12 of them also in T2; `F3_depth_vs_clean` failed together with it in 5 captures (4 T6, 1 T2); the stock capture never failed (95 of 95 attempts pass, closest noise-free depth 0.128 m or more).

### 2.2 Diagnosis (tool `pipeline/tools/mf3_e2diag.py` scan + `mf3_e2report.py`; tables `results/mf3d/redraw/`: `diag/`, `e2_gate_values.tsv`, `diagnosis.json`, `t6_failing_captures.tsv`, `t2_failing_captures.tsv`, `scene_attempts.tsv`, `rings_summary.tsv`)
The tool reads, for all 95 attempts (the 71 accepted ones and the 24 rejected ones, which keep their scans under `rejected/`), the 64 T6 and the 32 T2 frames (9120 frames, CPU job 35808912, about one minute), back-projects the closest pixel of every frame below 0.10 m with the spec's own camera pose and names the object by the labelled ground-truth samples (the classification of `tools.valcap_e2cause`, used for the validation set in docs/VAL_CAPTURE.md section 5). Its closest depth per capture agrees with the E2 value of the chain's own `synth.qa_gate` records in 190 of 190 captures (largest difference below 2e-5 m; `e2_gate_values.tsv` holds those records).
* **Which frames fail.** T6: 23 of 95 captures fail the gate (none of the 71 accepted ones); in all 23 the deciding frame lies on the **15 degree ring** (frame positions 1 to 12 of 0 to 13; drawn elevation 11.0 to 19.0 degrees, camera height 0.041 to 0.119 m, camera radius about the dish axis 0.271 to 0.323 m). The 15 degree ring holds 28 of the 32 frames below 0.06 m; the other 4 are on the 30 degree ring, in 3 captures that also fail on the 15 degree ring. The 50 and 70 degree rings and the overhead pass never come closer than 0.107 m. 17 failing captures have one frame below 0.06 m, 3 have two, 3 have three (at most 3 of 64). T2: 12 of 95 fail, each with one frame of the 8 low frames (positions 25 to 31).
* **How close, to what.** The deciding pixel lies on a table object in 21 of the 23 failing T6 captures (mug 10, glass 5, bottle 3, shaker 2, a phone lying flat 1) and on the table plane in 2 (0.0574 and 0.0565 m, both with the elevation jitter at its limit of minus 4.0 degrees and the camera at 0.041 to 0.043 m); in T2 it is a table object in 12 of 12 (mug 6, bottle 3, glass 2, shaker 1). The closest depth of the failing T6 captures is 0.022 to 0.059 m (median 0.044 m). The table object stands 0.193 to 0.295 m from the dish axis (median 0.249 m), the nearest point of it 0.022 to 0.059 m inside the camera's radius and 3.8 to 9.8 degrees of azimuth off the camera, at the border of the depth map: the object stands on the circle the lowest ring travels. The camera never comes near the food or the plate: nearest approach of any camera centre in the 95 T6 attempts, food 0.158 m (median 0.219), plate 0.193 m (median 0.201); the table plane 0.047 m (median 0.077), a table object 0.020 m (median 0.067, over the 49 attempts that have one).
* **The lowest ring is thin by itself.** 328 of the 1330 frames of the 15 degree ring (24.7 %) are below 0.10 m (the median ring minimum is 0.086 m, camera height median 0.090 m, distance 0.310 m): of all T6 frames in the warn band 0.06 to 0.10 m, 249 look at the table plane, 68 at a table object, 1 is unlabelled. The 71 accepted T6 captures have a closest depth of 0.067 to 0.126 m (median 0.092 m) and 49 of them lie in the warn band: the gate's 0.06 m sits just under the table clearance of the lowest ring.
* **Does it follow the object or the draw?** The draw. T6 captures with no tall (5 cm or more) table object: 3 of 70 fail (the table twice, a flat phone once: 0.056 to 0.058 m); with one tall object: 17 of 22 fail; with two or more: 3 of 3. By number of table objects of any kind (0 / 1 / 2 / 3): 2 of 46, 4 of 21, 2 of 9, 15 of 19. All 28 tall table objects of the 95 T6 attempts (mug 12, glass 6, shaker 6, bottle 4) come within 0.076 m of a camera centre (median 0.050 m). The 16 scenes whose first attempt failed (T2 or T6) against the 63 that passed: item height median 0.050 against 0.045 m (Mann-Whitney p 0.40), item extent p 0.60, dish radius 0.0872 against 0.0892 m (p 0.056), camera distance of the lowest ring 0.3107 against 0.3111 m (p 0.60); the 16 are 15 different categories and the tallest item is 7.3 cm; the eight dead scenes are eight different categories with items of 1.5 to 6.0 cm height. The object does not enter the near plane (above) and no tested property of it separates failing from passing scenes. Eight of the 16 scenes passed with another draw.
* **What is shared between the attempts of one scene (not explained further).** The elevation jitter of the T6 path is identical in all attempts of a scene (largest difference 0.0 degrees over the 16 scenes with two attempts): `synth.lowring` draws it from a stream seeded by the scene id, while the start azimuth, the camera distance and the table objects come from the stream of the generation seed. First attempts were rejected in 16 of 79 scenes (20.3 %), second attempts in 8 of 16 (50 %; binomial tail p 0.0076 if the rate were that of the first attempts): the attempts of one scene are therefore not fully independent, and the scene-id jitter is the only shared quantity found. The probability that four further attempts all fail is 0.0017 at the first-attempt rate and 0.0625 at the second-attempt rate, per scene.

### 2.3 Decision and procedure
The failure follows the draw (the table objects near the lowest ring), not the object: new seeds can pass, as 8 scenes already did at their second attempt. No option has to be changed and none is: the objects stay the planned ones at scale 1.0, the capture definitions (T0 24 frames, T2 32, T6 64, recipe `v2:rot,traj`) and every gate stay as they were, and no file of the generator that `results/confirm/sealed/SEAL.json` hashes is edited. (For the record: no existing option sets the camera distance; `synth.batch` has none, the orbit distance comes from the plate size with a floor of 0.28 m in `synth.spec.orbit_poses`, and `synth.lowring` has constants only. Had the failure followed the object, the choices would have been reported here, not forced.)
* The chain's own retry path gets a switch (non-sealed files only: `pipeline/eval/mf3cap.py`, `scripts/bouchet/mf3_scene.sbatch`; default unchanged, tests in `pipeline/tests/test_mf3cap.py`): the environment variable `MF3_MAX_ATTEMPTS` (default 2; 6 here) lets a scene have attempts 2 to 5, with the chain's own seed rule row seed + 1000 x attempt, i.e. **seeds 2999, 3999, 4999, 5999** (none of them is a seed of an earlier set: the seeds in use were 991 to 998 and their retries 1991 to 1998, `results/mf3d/easy_ids_check.json`); `MF3_REOPEN=1` makes the task of a scene first run `mf3cap reopen`, which MOVES a dead scene's marker to `state/dead_first_pass/<sid>.json` (kept) and writes `state/reopened/<sid>.json`; a scene that is not dead is left alone, a done scene is refused. A re-drawn scene keeps its scene id; its done marker and the lists' `summary.json` say so (`redraw` true, `attempt_used`, `seed_used`, every earlier attempt with its seed, status and failed gates; the summary adds `redrawn_scenes`, `n_redrawn`, `max_attempts`).
* The re-draw is one array of 8 tasks (one scene per task, throttle 8: at most 8 GPUs), the chain's `mf3_scene.sbatch` and `mf3_final.sbatch` (QA of the three captures, sensor variants `v3b_nom`, done marker, lists) unchanged otherwise; the 71 finished scenes are not touched. Afterwards: the metadata check of `/home/nate/data/foodseg_main/mf3d/STATUS.md` B2, the lists, and the tables of 2.5.
* Selection note: a re-drawn scene is, like every accepted scene, conditional on a clear path of the low rings (this set, like the validation set of docs/VAL_CAPTURE.md, over-represents scenes without a tall table object near the plate).

### 2.4 For the capture definition of future sets (hypotheses, not tested here)
Dropping the frames below the gate's limit instead of rejecting the scan would cost 1 to 3 of the 64 T6 frames in each of the 23 failing captures (the real app can do the same: docs/VAL_CAPTURE.md section 5). The lowest T6 ring (15 degrees, jittered by up to 4 degrees, camera height about 0.09 m) is where the table plane alone sits at 0.067 to 0.126 m in the accepted scans; a ring at 20 degrees, a camera-height floor or a table-object-aware path would remove most failures, at the price of changing the capture; none of this is part of this set.

### 2.5 The re-draw: record and result (written 2026-12-05 07:13 CST = 08:13 EST, after the array and the final job had ended)
Files: `results/mf3d/capture/` (`summary_final.json`, `render_times_final.tsv`, `ctl_DONE_final.txt`, `sacct_redraw.tsv`, `FINAL_OK_final.json`) and `results/mf3d/redraw/` (`redraw_result.tsv`, `counts.json`, `counts_by_category.tsv` from `pipeline/tools/mf3_redraw_summary.py`, commit 535a14f3, exit 0 with an empty `problems` list; `done_markers/`, `done_markers_check.tsv`, `rejected_attempts_final.tsv` with its script `rejected_attempts_extract.py`, `reapcheck_stage2a.txt` and `reapcheck_stage2a_flags.tsv`, `lists_check_stage2a.txt`, `new_scenes_paths_qa.tsv`, `cluster_state_final.txt`, `code_diff_first_pass_vs_redraw.txt`). Nothing of the food pipeline was run on any scene and no volume estimate was read: the QA records were read for the field `status` only.

**What ran.** Code `c08a3021`, deployed to `$S/mf3d/code_c08a3021` (`S` as in 1.4); array `mf3_scene` **35810332** (8 tasks, one scene per task, throttle 8) and `mf3_final` **35810333** (afterany, CPU), submitted as logged in COORDINATION.md (2026-12-05 05:22 CST) with `MF3_MAX_ATTEMPTS=6 MF3_REOPEN=1 SMOKE=0 THROTTLE=8` and the 8 scene ids as `SIDS`. Each task first reopened its scene (the dead marker moved to `state/dead_first_pass/`, `state/reopened/<sid>.json` written): at the end `state/done` holds 79 markers, `state/dead` 0, `state/dead_first_pass` 8, `state/reopened` 8, no `state/STOP` (`cluster_state_final.txt`). The first task started 2026-12-05 06:23 EST; the final job wrote `ctl/DONE` at 08:03 EST: `COMPLETE done=8 dead=0 in_progress=0 pending=0 total=8 canary 2026-12-05T08:03:34-05:00` (the final job judged the 8 re-drawn ids only; `ctl_DONE_final.txt`). All 8 tasks ran on H100 nodes and ended COMPLETED, the final job too (`sacct_redraw.tsv`; the wait script exited 0 with no failed job). The seeds follow the chain's own rule, row seed + 1000 x attempt: 2999 at attempt 2, 3999 at attempt 3.

**Nothing else was changed.** The recipe flags in the done markers of all 8 scenes are `rot,traj` for the stock, T2 and T6 captures (the recipe `v2:rot,traj` of 0.7) and every stage of every marker is `ok` (`done_markers_check.tsv`); between the code of the first pass (0a6a2ab6) and the deployed code (c08a3021) no file under `pipeline/synth/` (generator, `qa_gate`, `lowring`, `spec`), `pipeline/foodscan/` or `pipeline/eval/confirmcap.py` differs, and of the chain's own files only `pipeline/eval/mf3cap.py` (the further-attempt switch of 2.3: the attempt limit, `reopen`, the redraw records) and `scripts/bouchet/mf3_scene.sbatch` do (`code_diff_first_pass_vs_redraw.txt`); the seal check (`scripts/famm_seal_check.py`) on every path of the commit that holds this section found none of them in `results/confirm/sealed/SEAL.json`.

**Result per scene** (`redraw_result.tsv`; split = the category-level split of `results/voldial/easy_split_v2.tsv`; the scenes of TEST categories were handled by capture and QA only, like all others):

| scene | category | split | object | restored | attempt used | seed | attempts of the re-draw |
|---|---|---|---|---|---|---|---|
| s998010 | baked potato | TEST | `metafood3d_Baked_Potato_potato_4` | yes | 2 | 2999 | a2:seed2999:done |
| s998019 | cabbage | TEST | `metafood3d_Cabbage_cabbage_2` | yes | 2 | 2999 | a2:seed2999:done |
| s998023 | cauliflower | TEST | `metafood3d_Cauliflower_new_cauliflower_4` | yes | 2 | 2999 | a2:seed2999:done |
| s998044 | kiwi | DEV | `metafood3d_Kiwi_new_kiwi_3` | yes | 2 | 2999 | a2:seed2999:done |
| s998050 | mango | DEV | `metafood3d_Mango_new_mango_3` | yes | 2 | 2999 | a2:seed2999:done |
| s998053 | melons | DEV | `metafood3d_Melons_melon_9` | yes | 2 | 2999 | a2:seed2999:done |
| s998054 | onion | DEV | `metafood3d_Onion_new_onion_2` | yes | 2 | 2999 | a2:seed2999:done |
| s998064 | strawberry | DEV | `metafood3d_Strawberry_new_strawberry_1` | yes | 3 | 3999 | a2:seed2999:failed(gate:E2_near_plane); a3:seed3999:done |

**All 8 scenes were restored.** Seven passed at attempt 2 (seed 2999). s998064 strawberry was rejected once more (attempt 2: `E2_near_plane` in T6; its T2 and stock captures passed; `rejected_attempts_final.tsv`) and passed at attempt 3 (seed 3999); attempts 4 and 5 (seeds 4999 and 5999) were not needed. No scene is dead or still open. The rejected attempt was not diagnosed further (the scan of 2.2 was not run on the new attempts). The 71 scenes finished in the first pass keep their status, attempt used and seed used (`counts.json`, `untouched`: 0 of 71 changed). Attempt used over the 79 scenes: attempt 0 for 63, attempt 1 for 8, attempt 2 for 7, attempt 3 for 1.

**Reading against 2.2 and 2.3.** 8 of the 9 new attempts passed the capture QA, seven of the eight scenes at their first new draw: with new seeds and the same objects, scale and gates, the scenes that had failed twice pass, which is what 2.3 assumed when it put the failure on the draw and not on the object. (The remark of 2.2 that the attempts of one scene share the elevation jitter and are not fully independent is not tested by this; it did not keep any scene dead.)

**Correction to 2.1 (and to the hand-off of the first part of stage 2a).** 2.1 says that all 24 rejected first-pass attempts failed `E2_near_plane` in the T6 capture. `rejected_attempts_final.tsv` (made from `summary_final.json` by `rejected_attempts_extract.py`) has 23 of the 24 with a T6 failure; the 24th, s998019 attempt 0, failed `E2_near_plane` in T2 only. 12 first-pass attempts failed in T2, 11 of them also in T6; no stock capture failed. The counts of 2.2 (T6: 23 of 95 captures fail, T2: 12 of 95) are not affected. With the re-draw there are 25 rejected attempts in all (24 in the first pass, 1 in the re-draw): 24 with a T6 failure, 12 with a T2 failure, `E2_near_plane` in 36 failed captures and `F3_depth_vs_clean` in 5 (4 in T6, 1 in T2), none in the stock capture.

**Metadata check** (STATUS section B2, docs/REAP_CHECK.md; `reapcheck_stage2a.txt`, run 2026-12-05 07:05 CST = 08:05 EST on the finished set, after `ctl/DONE`): 79 scenes with an accepted row, **0 to exclude** (`flagged.txt` empty), 12 scenes with the code `L` and no other code. `L` (informational: more than one array-task log names the scene) stands on the 8 re-drawn scenes, as the hand-off predicted (the first-pass task log and the re-draw task log), and on s998000 to s998003, whose first tasks ran in the cancelled array 35787388. The hand-off named the first three; s998003 has the same cause: its task 3 of the cancelled array named it in two log lines only (the start and the launch of its generation) and was cancelled after 00:01:51, and the scene was generated once, in task 3 of array 35788244. Evaluable: stock `gt.json`, `spec.json` and raw directory 79 of 79, T2 and T6 `gt.json` and QA record 79 of 79, stock QA record 79 of 79. The check finds no sign that a scene was accepted twice; no scene is dropped.

**Lists and files** (`lists_check_stage2a.txt`, `new_scenes_paths_qa.tsv`, `FINAL_OK_final.json`): the six `lists/all/*.txt` (T0, T2, T6, v3b_nom_T0, v3b_nom_T2, v3b_nom_T6) hold the same 79 scene ids (identical md5 of the sorted ids); the 8 re-drawn scenes are in all six; `lists/FINAL_OK` was written again at 08:03 EST (it holds the sha256 of every list). Each of the 8 scenes has all six scan directories (`gen/scans`, `T2/scans`, `T6/scans`, `var/v3b_nom/{stock,T2,T6}`) and the QA record of its stock, T2 and T6 captures says `pass`. The cluster's `lists/dev` (49 scenes) and `lists/test` (30 scenes) follow the VOID object-level split and are not the split of this set (2.6).

**Cost** (`sacct_redraw.tsv`, `render_times_final.tsv`, `counts.json`): 8 array tasks of one H100 each, elapsed 0:35:13 to 1:27:20, **6.316 GPU hours** in all (the sum of the tasks' elapsed times, `counts.json` `sacct.gpu_hours`); the final job (CPU, partition `day`) ran 8 s. The stage seconds of the 9 attempts that ran (8 scenes, s998064 twice) add up to 22626 s = 6.285 h: generation 4947 s, T2 6071 s, T6 10915 s, QA 134 s, variants 559 s; 2101 to 2993 s per attempt. The CPU diagnosis job of 2.2 (35808912) is not included.

### 2.6 Final counts, and what is new for MAIN/voldial
**Final counts** (the category-level split of `results/voldial/easy_split_v2.tsv`; `counts.json`, `counts_by_category.tsv`): 79 scenes done and none dead, in 33 categories (before the re-draw: 71 done, 8 dead, 32 categories with a scene).
* **DEV: 51 of 51 planned scenes in 22 of 22 categories** (before: 46 scenes in 21 categories; the only DEV mango had no scene).
* **TEST: 28 of 28 planned scenes in 11 of 11 categories** (before: 25 scenes in 11 categories).

The categories that changed (all other categories: planned = done before = done after):

| category | split | planned scenes | done before | done after | restored scene |
|---|---|---|---|---|---|
| baked potato | TEST | 3 | 2 | 3 | s998010 |
| cabbage | TEST | 3 | 2 | 3 | s998019 |
| cauliflower | TEST | 3 | 2 | 3 | s998023 |
| kiwi | DEV | 3 | 2 | 3 | s998044 |
| mango | DEV | 1 | 0 | 1 | s998050 |
| melons | DEV | 3 | 2 | 3 | s998053 |
| onion | DEV | 3 | 2 | 3 | s998054 |
| strawberry | DEV | 3 | 2 | 3 | s998064 |

Scenes per category after the re-draw. DEV (22 categories, 51 scenes): apple 3, asparagus 2, broccoli 3, carrot 1, chicken breast 3, chicken thighs 3, cucumber 2, edamame 1, green bean 3, kiwi 3, lemon 1, lime 1, lobster 1, mango 1, melons 3, onion 3, peach 2, pork chop 3, strawberry 3, sweet potato 3, tomato slice 3, yeast bread 3. TEST (11 categories, 28 scenes): avocado 3, bagel 1, baked potato 3, bell pepper 3, cabbage 3, cauliflower 3, chicken wings 3, egg 3, lychee 1, shrimp 2, tomato 3.

**New for MAIN/voldial.** The 8 re-drawn scenes are new and usable. DEV: s998044 kiwi, s998050 mango, s998053 melons, s998054 onion, s998064 strawberry, so the DEV set has 51 scenes in 22 categories where it had 46 in 21 until now (the 46 are the DEV scenes that MAIN/voldial's rounds 1 to 2b scored; a list built from `lists/all` before 08:03 EST of 2026-12-05 does not hold the new ones). TEST: s998010 baked potato, s998019 cabbage, s998023 cauliflower (capture and QA handling only: no volume estimate of a scene of a TEST category is opened before the freeze). Where: the scans in `$S/mf3d/gen/scans/<sid>` (T0, 24 frames), `$S/mf3d/T2/scans/<sid>` (32 frames) and `$S/mf3d/T6/scans/<sid>` (64 frames) and the sensor variants in `$S/mf3d/var/v3b_nom/{stock,T2,T6}/<sid>`; the done marker of each scene is `$S/mf3d/state/done/<sid>.json` (a copy in `results/mf3d/redraw/done_markers/<sid>.json`: `redraw` true, `attempt`, `seed`, every earlier attempt with its failed gates). The `lists/all/*.txt` were REBUILT by the final job at 08:03 EST: 79 scenes each (until then they held the 71 scenes of the first pass); the sha256 of every list is in `results/mf3d/capture/FINAL_OK_final.json`. The DEV and TEST lists of a new run are built from `lists/all` plus the category-level file `results/voldial/easy_split_v2.tsv` (`scripts/voldial_r1_inputs.sh`, `MODE=all` or `MODE=done`), not from the cluster's `lists/dev` and `lists/test`. The 71 scenes of the first pass are unchanged (same ids, same attempts and seeds).

**Dead scenes: none.** The capture QA gate, the capture definitions and the generator are as declared in section 0; the open point of the capture definition (the lowest T6 ring, 2.4) stays a hypothesis for future sets, not part of this set. The scans live on scratch under `$S/mf3d`, which is purged 30 days after creation: copy what is needed before then.


## 3. Reference arms on the 51 DEV scenes (stage 3)

**Status: benchmark report on development-exposed assets, nothing tuned or selected.** The 51 DEV scenes are the scenes of the 22 DEV categories of `results/voldial/easy_split_v2.tsv`; the 28 scenes of the 11 TEST categories were not listed, run, read or scored. The hypothesis labels (H1 to H5) and the line `Ships (7.4)` that the scorer prints in `summary.md` are its mechanical output under rules written for another set; nothing was frozen on this set and nothing follows from them here. Every number in this section comes from a committed file named in the subsection; the tables are laid out by `eval.mfa_doc` and `eval.mfa_pop2` from those files, no number was typed in. Written 2026-12-05, after the run had finished and the files were fetched (declared in 0.8; stage 1 and 2a in sections 1 and 2).

### 3.1 What ran
* **Code and chain.** Commit `e48a9269` deployed to `$S/mf3d/arms/code_e48a9269` (`git archive` of the commit, the two sealed documents from c07844f3); the frozen runner, the GPU stages, the scorer and the collector ran unchanged from that tree. The chain was submitted by `scripts/bouchet/mfa_all.sh` at 2026-12-05T08:47:54-05:00 cluster time (EST; the machine's clock is one hour behind): verify 35821270, prep 35821271 (array of 34), gpu_aT0 35821272, gpu_aT2 35821273, mid 35821274, gpu_bT0 35821275, gpu_bT2 35821276, fin 35821277, kfb 35821278, score 35821279, collect 35821280, done 35821281 (`chain_jobs.txt`).
* **Arms.** BASE (T0, shipped), CAP (T2, shipped), SEG (T0, P8a + A1 + A5), FROZEN1 (T2, P8a + A1 + A5), NAM8 (T2, P8a + A1 with the 8B names) and the diagnostic rows GTM_T0 / GTM_T2 (GT masks and names) and ORN_T0 / ORN_T2 (oracle names); automatic stage order only; scorer `eval.frozen_score all` in development mode (no `--seal`); the kcal fallback ran on a local vLLM Qwen3-VL-8B (job `mfa_kfb`, `MODE=kfb` of `scripts/bouchet/mfa_gpu.sbatch`, which states `NO paid API`).
* **GPU.** The 5 GPU jobs ran on one type, NVIDIA H200 (`status_log.txt`; one type because SAM 3 output differs across GPU types, section 1 of docs/VAL_DEV_TABLE.md). GPU-hours: 0.63 (766 + 948 + 208 + 260 + 90 s of one GPU each, `jobs_sacct.tsv`). Wall time: submission 2026-12-05T08:47:54-05:00 to the done marker 2026-12-05T10:51:51-05:00, i.e. 2 h 3 min 57 s.
* **Outcome.** `DONE`: `RESULT=ALL_COMPLETED jobs_not_completed=0`. No job failed, nothing was resubmitted, re-run or moved to another GPU type. `rows_items.csv` holds 459 item rows = 51 scenes x 9 arms; `crash_rows.csv` holds 0 crash rows.

### 3.2 Checks
* **Seal.** `verify.txt` (the chain's first job `mfa_verify`, the deployed tree against the sealed hashes): `seal verified (810 files)`.
* **Lists** (`lists_check.json`): 51 DEV scenes in 22 categories, 51 scored GT items, both captures present for 51 of 51 scenes, 0 TEST scenes, 0 TEST categories and 0 scenes of s996000-s997999 in any list; 5 open-licence items and 14 mass-suspect items in 14 scenes (open-licence objects are mass-suspect by rule).
* **Collector against scorer** (`collect_check.json`): `against_scorer.identical` is True (459 item rows and 459 scene rows, 0 field differences), `derive_mass_mismatches` 0; `tables_scene/tables.json` `kcal_inputs_vs_scorer_rows`: 459 scored rows checked, ok True.
* **Independent recomputation of the statistics** (numpy only, from the row files): `check_point_values.json` compares 180 point values of `summary.json` and `cat/summary.json` with the scorer's, 0 differences; `pop2/check.json` compares 1008 point values of the mass tables of both populations, 0 differences, and the population-(i) run through the new code reproduces the mass blocks of `cat/tables.json` and `tables_scene/tables.json` exactly, intervals included.

### 3.3 Overall tables, the food category as the cluster
Method, as declared in 0.8: 95 % percentile bootstrap, B = 10 000, seed 0, food categories drawn with replacement with all their items. `eval.mfa_cat relabel` runs the scorer's and `valdev_table`'s own statistics (imported, unchanged) on copies of the rows whose `scene` column is the category (`cat/`: the four relabelled row copies, `summary.*`, `tables.*`); the words "scene" and "n_scenes" in those files then count categories and the H1 to H5 labels are meaningless. Unless a table says otherwise: n = 51 items (one scored item per scene) in 22 categories, and the first table's "clusters" column is the number of categories. With 22 DEV categories, six of them with one scene (carrot, edamame, lemon, lime, lobster, mango; section 2.6), the intervals are wide.

**Volume and names** (`cat/summary.json`; `cat/summary.md`, `cat/tables.md`). Volume APE is against the generator truth (the mesh volume); a missed item would count 100 (none was missed in any arm). Names: the share of the 51 scored items whose matched chain item carries the true name at the exact level or at the price level.

Volume and names, the five automatic arms (category-clustered).

| arm | clusters | items | median volume APE % | median signed % (found) | items with APE <= 10 % | p90 APE % | name right on the right item, exact % | price level % | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| BASE | 22 | 51 | 16.7 [10.9, 23.6] | 12.7 [9.3, 18.8] | 27 % | 47.5 | 43.1 [25.5, 61.5] | 56.9 [38.8, 73.8] | 0.12 |
| CAP | 22 | 51 | 12.8 [8.4, 17.7] | 4.5 [-4.8, 11.2] | 41 % | 37.6 | 51.0 [32.1, 70.6] | 68.6 [52.0, 83.6] | 0.20 |
| SEG | 22 | 51 | 16.7 [11.2, 23.6] | 14.6 [10.2, 19.3] | 25 % | 47.5 | 45.1 [28.0, 63.0] | 64.7 [46.0, 82.0] | 0.10 |
| FROZEN1 | 22 | 51 | 12.6 [8.1, 14.9] | 4.5 [-4.3, 11.2] | 45 % | 37.6 | 49.0 [30.4, 67.4] | 64.7 [46.0, 82.2] | 0.14 |
| NAM8 | 22 | 51 | 12.6 [8.1, 14.9] | 4.5 [-4.3, 11.2] | 45 % | 37.6 | 51.0 [32.1, 70.6] | 70.6 [54.4, 85.2] | 0.16 |

Volume and names, the diagnostic rows (category-clustered).

| arm | clusters | items | median volume APE % | median signed % (found) | items with APE <= 10 % | p90 APE % | name right on the right item, exact % | price level % | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| GTM_T0 | 22 | 51 | 16.3 [10.9, 22.7] | 12.9 [10.2, 19.1] | 27 % | 46.6 | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.00 |
| GTM_T2 | 22 | 51 | 9.8 [6.9, 15.6] | 4.7 [1.8, 13.5] | 51 % | 30.8 | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.00 |
| ORN_T0 | 22 | 51 | 16.7 [11.2, 23.6] | 14.6 [10.2, 19.3] | 25 % | 47.5 | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.10 |
| ORN_T2 | 22 | 51 | 12.6 [8.1, 14.9] | 4.5 [-4.3, 11.2] | 45 % | 37.6 | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.14 |

**Calories** (`cat/summary.json`). The kcal population is the scenes with a complete truth and no mass-suspect item, as the scorer defines it; n and categories are stated in the caption. The kcal tables stay on this population.

Per-plate calories, the five automatic arms (category-clustered).

Kcal population: 36 plates (the single item of a scene with a complete truth, not mass-suspect), 18 categories.

| arm | per-plate kcal APE % | per-plate kcal signed % |
|---|---|---|
| BASE | 32.3 [18.8, 62.1] | 2.9 [-17.7, 33.6] |
| CAP | 20.8 [14.1, 28.7] | -5.7 [-20.2, 2.3] |
| SEG | 30.3 [16.3, 55.0] | 2.4 [-16.3, 38.4] |
| FROZEN1 | 26.7 [20.0, 68.0] | -0.6 [-22.0, 21.6] |
| NAM8 | 20.1 [14.1, 28.7] | -5.7 [-20.2, 1.7] |

Per-plate calories, the diagnostic rows (category-clustered).

Kcal population: 36 plates (the single item of a scene with a complete truth, not mass-suspect), 18 categories.

| arm | per-plate kcal APE % | per-plate kcal signed % |
|---|---|---|
| GTM_T0 | 26.2 [14.5, 37.0] | 1.6 [-15.0, 26.7] |
| GTM_T2 | 21.7 [10.7, 27.0] | -2.4 [-22.1, 10.7] |
| ORN_T0 | 25.1 [15.4, 36.5] | 1.9 [-15.9, 26.2] |
| ORN_T2 | 20.7 [8.6, 27.8] | -1.6 [-22.2, 8.0] |

**Mass against the sheet weight, on two populations** (`pop2/mass_two_populations.md` and `.json`, built by `eval.mfa_pop2`). The chain's mass population drops every object flagged `mass_suspect`: the open-licence objects (no sheet weight) and the MetaFood3D objects carrying the pool-audit flag `cat_density` and / or `atwater` (`results/poolwide/audit.csv`; `eval/poolwide_audit.py`): `cat_density` = the object's density is an outlier within its category (the WEIGHT is doubtful), `atwater` = the sheet's kcal is more than 15 % from 4 P + 4 C + 9 F (the KCAL of the sheet is doubtful, the weight is not). The planner asked, after the run and before any number on the second population was computed (2026-12-05), for every mass table on two populations: (i) the chain's own and (ii) the same with the objects that carry only `atwater` kept in (open-licence objects and every object with `cat_density`, with or without `atwater`, stay out). The per-object flags of the 51 DEV objects are in `pop2/dev_audit_flags.csv` (read from `results/mf3d/plan/assets_easy.jsonl` and `results/poolwide/audit.csv`, which agree on every one of the 46 MetaFood3D DEV objects; the chain's `mass_suspect` equals open-licence or `cat_density` or `atwater` for all 51), the counts in `pop2/flag_counts.json`:

| what | DEV objects | note |
|---|---|---|
| DEV objects (scenes) | 51 | 22 categories; 46 MetaFood3D, 5 open-licence |
| flag `cat_density` | 5 | the WEIGHT is doubtful; categories carrot, cucumber, kiwi, onion, peach; 4 with this flag only |
| flag `atwater` | 5 | the sheet's KCAL is doubtful; categories asparagus, cucumber, green bean; 4 with this flag only |
| both flags | 1 | metafood3d_Cucumber_new_cucumber_5 |
| open-licence | 5 | no sheet weight, no kcal (`kcal_ok` 0: 5 of them); categories kiwi, lemon, lime, onion, sweet potato |
| removed by the chain's rule (i) | 14 | open-licence + cat_density + atwater (union); 37 kept |
| removed in population (ii) | 10 | open-licence + cat_density (with or without atwater); 41 kept |
| scenes without a complete truth (`kcal_ok` 0) | 6 | out of every mass population |
| mass population (i) | 36 items | 18 categories |
| mass population (ii) | 40 items | 19 categories |
| reference (iii): no flag excluded | 45 items | 20 categories |

A missed item counts APE 100. The scene without a complete truth that is not open-licence is s998001 (apple, mesh `metafood3d_Apple_apple_5`, no audit flag): its sheet gives a weight (176 g, `results/mf3d/easy_objects.tsv`) but no kcal (the `kcal_sheet` field is empty), so the chain marks the scene `kcal_ok` 0 and leaves its mass error blank; it is in neither mass population, because the mass populations inherit the chain's `kcal_ok` (truth complete = weight and kcal). The columns "plate" are the per-plate mass error (the single item's predicted mass against the sheet weight), on the same items.

Clusters: food category.  Population (i): n = 36 items (= plates), 18 categories.  Population (ii): n = 40 items (= plates), 19 categories.  Reference (iii), no flag excluded: n = 45, 20 categories.  A missed item counts APE 100.

| arm | (i) item mass APE % | (i) item mass signed % (found) | (i) plate mass APE % | (i) plate mass signed % | (ii) item mass APE % | (ii) item mass signed % (found) | (ii) plate mass APE % | (ii) plate mass signed % | (iii) item mass APE % |
|---|---|---|---|---|---|---|---|---|---|
| BASE | 21.5 [15.9, 28.7] | 1.3 [-16.9, 15.8] | 21.5 [15.9, 28.9] | 4.4 [-10.0, 18.1] | 21.9 [15.9, 32.0] | 1.3 [-17.9, 12.1] | 21.9 [15.9, 32.0] | 4.4 [-13.0, 15.8] | 22.5 [18.1, 35.1] |
| CAP | 19.6 [12.7, 33.0] | -6.9 [-26.8, 5.6] | 17.0 [11.6, 26.8] | -6.8 [-21.0, 5.6] | 20.5 [12.7, 33.6] | -8.7 [-28.4, 2.3] | 18.9 [12.3, 33.4] | -8.4 [-21.0, 2.3] | 21.0 [12.9, 33.6] |
| SEG | 18.5 [12.1, 36.2] | -1.2 [-7.5, 15.4] | 18.5 [12.1, 36.2] | -1.2 [-7.5, 15.4] | 20.0 [14.0, 39.4] | -1.6 [-14.0, 12.1] | 20.0 [14.0, 39.4] | -1.6 [-14.0, 12.1] | 21.8 [14.9, 43.8] |
| FROZEN1 | 23.0 [15.7, 28.4] | -10.6 [-21.0, 2.7] | 21.9 [14.0, 26.5] | -6.9 [-18.0, 3.8] | 23.9 [16.0, 30.7] | -12.7 [-26.8, 2.3] | 23.0 [14.0, 29.2] | -12.3 [-23.2, 2.7] | 24.6 [16.9, 32.9] |
| NAM8 | 18.9 [12.6, 29.3] | -4.7 [-22.4, 5.7] | 18.9 [12.6, 26.8] | -4.7 [-21.0, 5.7] | 19.6 [12.6, 33.6] | -6.9 [-24.7, 2.7] | 19.4 [12.6, 33.4] | -6.9 [-21.0, 2.7] | 20.0 [12.7, 33.8] |
| GTM_T0 | 21.7 [11.9, 41.8] | 3.5 [-8.8, 29.1] | 21.7 [11.9, 41.8] | 3.5 [-8.8, 29.1] | 24.6 [12.1, 42.5] | 1.7 [-15.2, 23.0] | 24.6 [12.1, 42.5] | 1.7 [-15.2, 23.0] | 25.7 [17.5, 42.5] |
| GTM_T2 | 19.8 [10.1, 26.3] | 0.3 [-13.5, 11.7] | 19.8 [10.1, 26.3] | 0.3 [-13.5, 11.7] | 20.5 [10.1, 30.3] | -2.7 [-13.6, 10.8] | 20.5 [10.1, 30.3] | -2.7 [-13.6, 10.8] | 21.0 [11.6, 34.0] |
| ORN_T0 | 20.0 [11.9, 38.5] | 3.4 [-7.3, 27.8] | 20.0 [11.9, 38.5] | 3.4 [-7.3, 27.8] | 22.8 [11.9, 38.5] | 0.9 [-11.9, 22.5] | 22.8 [11.9, 38.5] | 0.9 [-11.9, 22.5] | 26.2 [15.7, 42.3] |
| ORN_T2 | 17.2 [8.8, 23.9] | -2.7 [-13.6, 11.9] | 15.2 [8.5, 22.3] | -0.3 [-13.6, 11.9] | 19.6 [10.6, 28.8] | -4.7 [-21.0, 8.4] | 17.2 [8.8, 26.9] | -3.7 [-14.0, 8.4] | 20.7 [12.7, 29.2] |

Paired differences against BASE (points of median APE, food category-clustered 95 % CI, same items for every arm).

| arm | (i) item mass APE | (i) plate mass APE | (ii) item mass APE | (ii) plate mass APE |
|---|---|---|---|---|
| CAP | -1.9 [-8.6, +9.1] | -4.5 [-11.5, +3.8] | -1.4 [-8.7, +10.0] | -3.0 [-11.3, +5.1] |
| SEG | -3.0 [-10.3, +11.7] | -3.0 [-9.6, +10.6] | -1.9 [-9.4, +9.9] | -1.9 [-8.4, +9.2] |
| FROZEN1 | +1.5 [-6.3, +8.1] | +0.4 [-7.9, +5.9] | +2.0 [-6.3, +8.7] | +1.1 [-8.1, +6.2] |
| NAM8 | -2.6 [-9.8, +6.6] | -2.6 [-9.5, +4.0] | -2.3 [-9.8, +9.0] | -2.5 [-9.7, +5.5] |
| GTM_T0 | +0.2 [-10.1, +14.1] | +0.2 [-10.0, +13.6] | +2.7 [-10.0, +13.0] | +2.7 [-9.8, +11.9] |
| GTM_T2 | -1.7 [-13.3, +5.5] | -1.7 [-12.7, +5.1] | -1.4 [-13.2, +6.4] | -1.4 [-12.6, +5.4] |
| ORN_T0 | -1.5 [-11.0, +12.8] | -1.5 [-10.4, +11.9] | +0.9 [-10.6, +11.2] | +0.9 [-10.3, +10.3] |
| ORN_T2 | -4.3 [-13.3, +3.3] | -6.3 [-14.2, +2.2] | -2.3 [-13.2, +4.0] | -4.7 [-14.1, +2.2] |

**Paired differences against BASE** (points of median APE, category-clustered 95 % CI): volume, names and per-plate kcal on 51 items / 22 categories (kcal: 36 plates, 18 categories), the mass columns on population (i) as in the chain's own table (36 items, 18 categories); the paired mass differences on both populations are in the table above.

| arm | median APE (points) | median signed (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) | item mass APE (points) | per-plate mass APE (points) |
|---|---|---|---|---|---|---|---|
| CAP | -3.9 [-9.6, +1.5] | -8.2 [-15.3, -5.2] | +7.8 [+1.8, +16.3] | +11.8 [+3.5, +22.7] | -11.5 [-32.6, +2.0] | -1.9 [-8.6, +9.1] | -4.5 [-11.5, +3.8] |
| SEG | +0.0 [-2.7, +3.2] | +1.9 [+0.0, +4.3] | +2.0 [-8.2, +12.5] | +7.8 [-2.1, +18.9] | -2.0 [-18.4, +14.0] | -3.0 [-10.3, +11.7] | -3.0 [-9.6, +10.6] |
| FROZEN1 | -4.1 [-10.2, +0.6] | -8.2 [-14.8, -5.2] | +5.9 [-6.2, +18.9] | +7.8 [-4.0, +20.0] | -5.6 [-19.2, +21.2] | +1.5 [-6.3, +8.1] | +0.4 [-7.9, +5.9] |
| NAM8 | -4.1 [-10.2, +0.6] | -8.2 [-14.8, -5.2] | +7.8 [+1.8, +16.3] | +13.7 [+4.0, +25.5] | -12.2 [-33.8, +1.7] | -2.6 [-9.8, +6.6] | -2.6 [-9.5, +4.0] |

**Comparison with the declared clustering**: the same statistics with the scene as the cluster (n = 51 scenes in 22 categories; `summary.json`, `tables_scene/`), point values identical, intervals narrower or equal:

Comparison: the same statistics with the SCENE as the cluster (`summary.json`).

| arm | clusters | items | median volume APE % | median signed % (found) | items with APE <= 10 % | p90 APE % | name right on the right item, exact % | price level % | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| BASE | 51 | 51 | 16.7 [11.2, 23.6] | 12.7 [9.3, 18.5] | 27 % | 47.5 | 43.1 [29.4, 56.9] | 56.9 [43.1, 70.6] | 0.12 |
| CAP | 51 | 51 | 12.8 [8.9, 15.5] | 4.5 [-4.1, 9.9] | 41 % | 37.6 | 51.0 [37.3, 64.7] | 68.6 [56.9, 80.4] | 0.20 |
| SEG | 51 | 51 | 16.7 [12.4, 23.6] | 14.6 [10.4, 18.8] | 25 % | 47.5 | 45.1 [31.4, 58.8] | 64.7 [51.0, 76.5] | 0.10 |
| FROZEN1 | 51 | 51 | 12.6 [8.4, 14.6] | 4.5 [-1.5, 9.9] | 45 % | 37.6 | 49.0 [35.3, 62.7] | 64.7 [51.0, 78.4] | 0.14 |
| NAM8 | 51 | 51 | 12.6 [8.4, 14.6] | 4.5 [-1.5, 9.9] | 45 % | 37.6 | 51.0 [37.3, 64.7] | 70.6 [58.8, 82.4] | 0.16 |

Clusters: scene.  Population (i): n = 36 items (= plates), 18 categories.  Population (ii): n = 40 items (= plates), 19 categories.  Reference (iii), no flag excluded: n = 45, 20 categories.  A missed item counts APE 100.

| arm | (i) item mass APE % | (i) item mass signed % (found) | (i) plate mass APE % | (i) plate mass signed % | (ii) item mass APE % | (ii) item mass signed % (found) | (ii) plate mass APE % | (ii) plate mass signed % | (iii) item mass APE % |
|---|---|---|---|---|---|---|---|---|---|
| BASE | 21.5 [15.9, 28.4] | 1.3 [-11.1, 15.8] | 21.5 [15.9, 28.4] | 4.4 [-7.3, 18.1] | 21.9 [17.0, 28.8] | 1.3 [-13.0, 14.0] | 21.9 [16.9, 28.9] | 4.4 [-8.1, 15.8] | 22.5 [18.3, 28.9] |
| CAP | 19.6 [12.7, 28.8] | -6.9 [-21.0, 0.7] | 17.0 [10.6, 24.6] | -6.8 [-12.6, 0.7] | 20.5 [12.9, 33.0] | -8.7 [-21.7, -0.1] | 18.9 [12.3, 26.8] | -8.4 [-12.7, -0.1] | 21.0 [13.6, 33.6] |
| SEG | 18.5 [12.0, 28.7] | -1.2 [-6.0, 12.1] | 18.5 [12.0, 28.7] | -1.2 [-6.0, 12.1] | 20.0 [13.0, 30.8] | -1.6 [-12.0, 5.8] | 20.0 [13.0, 30.8] | -1.6 [-12.0, 5.8] | 21.8 [14.9, 37.6] |
| FROZEN1 | 23.0 [15.3, 30.7] | -10.6 [-21.0, 2.3] | 21.9 [14.0, 28.4] | -6.9 [-18.0, 2.7] | 23.9 [15.7, 31.8] | -12.7 [-24.2, -1.9] | 23.0 [14.7, 29.9] | -12.3 [-22.1, 0.1] | 24.6 [15.7, 32.9] |
| NAM8 | 18.9 [12.1, 26.5] | -4.7 [-16.5, 2.3] | 18.9 [12.1, 24.6] | -4.7 [-15.8, 2.3] | 19.6 [12.7, 30.9] | -6.9 [-16.9, 1.1] | 19.4 [12.7, 26.8] | -6.9 [-16.2, 1.1] | 20.0 [12.9, 33.4] |
| GTM_T0 | 21.7 [15.2, 29.1] | 3.5 [-3.9, 18.8] | 21.7 [15.2, 29.1] | 3.5 [-3.9, 18.8] | 24.6 [17.0, 29.8] | 1.7 [-8.8, 17.1] | 24.6 [17.0, 29.8] | 1.7 [-8.8, 17.1] | 25.7 [18.4, 41.2] |
| GTM_T2 | 19.8 [10.8, 25.3] | 0.3 [-10.1, 10.7] | 19.8 [10.8, 25.3] | 0.3 [-10.1, 10.7] | 20.5 [11.2, 28.0] | -2.7 [-12.6, 8.5] | 20.5 [11.2, 28.0] | -2.7 [-12.6, 8.5] | 21.0 [13.5, 29.8] |
| ORN_T0 | 20.0 [13.4, 28.9] | 3.4 [-3.2, 18.1] | 20.0 [13.4, 28.9] | 3.4 [-3.2, 18.1] | 22.8 [14.4, 30.0] | 0.9 [-7.3, 15.7] | 22.8 [14.4, 30.0] | 0.9 [-7.3, 15.7] | 26.2 [17.9, 38.5] |
| ORN_T2 | 17.2 [10.6, 23.8] | -2.7 [-12.7, 8.1] | 15.2 [8.8, 23.0] | -0.3 [-10.6, 8.1] | 19.6 [12.3, 26.5] | -4.7 [-13.8, 5.3] | 17.2 [11.2, 23.9] | -3.7 [-13.1, 5.9] | 20.7 [14.0, 28.4] |

Paired differences against BASE (points of median APE, scene-clustered 95 % CI, same items for every arm).

| arm | (i) item mass APE | (i) plate mass APE | (ii) item mass APE | (ii) plate mass APE |
|---|---|---|---|---|
| CAP | -1.9 [-8.9, +6.1] | -4.5 [-11.4, +2.1] | -1.4 [-9.0, +7.9] | -3.0 [-11.9, +3.1] |
| SEG | -3.0 [-10.6, +9.2] | -3.0 [-10.4, +8.6] | -1.9 [-10.2, +9.5] | -1.9 [-9.9, +8.9] |
| FROZEN1 | +1.5 [-6.8, +10.2] | +0.4 [-7.9, +8.1] | +2.0 [-6.8, +9.7] | +1.1 [-7.9, +8.1] |
| NAM8 | -2.6 [-10.3, +4.3] | -2.6 [-9.8, +2.2] | -2.3 [-10.6, +5.9] | -2.5 [-10.0, +3.1] |
| GTM_T0 | +0.2 [-7.3, +10.2] | +0.2 [-6.8, +9.7] | +2.7 [-6.8, +10.0] | +2.7 [-6.3, +9.4] |
| GTM_T2 | -1.7 [-11.7, +4.7] | -1.7 [-11.1, +4.0] | -1.4 [-11.8, +5.1] | -1.4 [-11.2, +4.4] |
| ORN_T0 | -1.5 [-8.5, +9.9] | -1.5 [-8.1, +9.3] | +0.9 [-8.5, +9.8] | +0.9 [-7.8, +9.2] |
| ORN_T2 | -4.3 [-11.7, +3.2] | -6.3 [-13.0, +2.0] | -2.3 [-11.4, +3.5] | -4.7 [-12.8, +1.9] |

**Reading** (descriptive; each interval says how much a difference is worth):
* Volume: median APE over the 51 items is 16.7 (BASE), 16.7 (SEG) under the T0 capture and 12.8 (CAP), 12.6 (FROZEN1), 12.6 (NAM8) under the T2 capture; with ground-truth masks 16.3 (T0) and 9.8 (T2). The signed median of found items is 12.7 (BASE) and 14.6 (SEG) under T0 against 4.5, 4.5 and 4.5 under T2: the T0 capture over-estimates the volume, the T2 capture nearly cancels it.
* Paired against BASE (median APE, points): CAP -3.9 [-9.6, +1.5], SEG +0.0 [-2.7, +3.2], FROZEN1 -4.1 [-10.2, +0.6], NAM8 -4.1 [-10.2, +0.6]. Intervals that exclude 0, by quantity: median volume APE: none of the four arms; median signed volume error: CAP, FROZEN1, NAM8; right name on the right item, exact: CAP, NAM8; right name, price level: CAP, NAM8; per-plate kcal APE: none of the four arms.
* Names: exact level BASE 43.1, CAP 51.0, SEG 45.1, FROZEN1 49.0, NAM8 51.0 % and price level BASE 56.9, CAP 68.6, SEG 64.7, FROZEN1 64.7, NAM8 70.6 % (intervals in the first table; the oracle-name rows are 100 % by construction).
* Mass (item APE, point values): population (i) BASE 21.5, CAP 19.6, SEG 18.5, FROZEN1 23.0, NAM8 18.9; population (ii) BASE 21.9, CAP 20.5, SEG 20.0, FROZEN1 23.9, NAM8 19.6. Keeping the four atwater-only objects in moves the point values of the five automatic arms by +0.4 (BASE) to +1.5 (SEG) points; the category-clustered intervals of those point values are 12.7 to 25.4 points wide.
* Per-plate kcal APE (36 plates, 18 categories): BASE 32.3, CAP 20.8, SEG 30.3, FROZEN1 26.7, NAM8 20.1.
* Every interval is wide; arms that differ by a few points are not told apart by this set.

### 3.4 Per category (`cat/by_category.csv` and `.md`: all 198 rows with n items, n found, volume APE, signed error, exact and price shares, mass APE and plate kcal APE; point values only, a category has 1 to 3 items and no interval is meaningful)
Median volume APE % per category (point values; the number of scenes of the category in brackets).

| category (scenes) | BASE | CAP | SEG | FROZEN1 | NAM8 | GTM_T0 | GTM_T2 | ORN_T0 | ORN_T2 |
|---|---|---|---|---|---|---|---|---|---|
| apple (3) | 2.1 | 12.6 | 2.1 | 12.6 | 12.6 | 1.0 | 8.9 | 2.1 | 12.6 |
| asparagus (2) | 16.7 | 42.1 | 16.7 | 42.1 | 42.1 | 17.8 | 21.9 | 16.7 | 42.1 |
| broccoli (3) | 47.5 | 19.6 | 47.5 | 19.6 | 19.6 | 48.4 | 21.2 | 47.5 | 19.6 |
| carrot (1) | 10.6 | 4.6 | 10.6 | 4.6 | 4.6 | 11.3 | 8.3 | 10.6 | 4.6 |
| chicken breast (3) | 29.8 | 17.7 | 29.8 | 17.7 | 17.7 | 33.5 | 25.5 | 29.8 | 17.7 |
| chicken thighs (3) | 26.2 | 13.7 | 26.2 | 13.7 | 13.7 | 27.6 | 17.7 | 26.2 | 13.7 |
| cucumber (2) | 43.8 | 43.8 | 43.8 | 43.8 | 43.8 | 6.6 | 5.2 | 43.8 | 43.8 |
| edamame (1) | 20.2 | 15.1 | 20.2 | 15.1 | 15.1 | 22.0 | 16.9 | 20.2 | 15.1 |
| green bean (3) | 26.4 | 28.9 | 26.4 | 28.9 | 28.9 | 25.2 | 23.9 | 26.4 | 28.9 |
| kiwi (3) | 28.8 | 29.7 | 14.9 | 4.1 | 4.1 | 15.9 | 3.6 | 14.9 | 4.1 |
| lemon (1) | 2.4 | 6.9 | 2.4 | 6.9 | 6.9 | 2.9 | 6.9 | 2.4 | 6.9 |
| lime (1) | 19.9 | 4.3 | 19.9 | 4.3 | 4.3 | 19.8 | 2.7 | 19.9 | 4.3 |
| lobster (1) | 6.7 | 39.1 | 40.8 | 40.4 | 48.6 | 46.6 | 30.8 | 40.8 | 40.4 |
| mango (1) | 52.7 | 12.7 | 52.7 | 12.7 | 12.7 | 53.6 | 14.3 | 52.7 | 12.7 |
| melons (3) | 8.9 | 9.9 | 8.9 | 9.9 | 9.9 | 9.3 | 11.1 | 8.9 | 9.9 |
| onion (3) | 13.8 | 10.9 | 13.8 | 10.9 | 10.9 | 15.9 | 9.8 | 13.8 | 10.9 |
| peach (2) | 18.1 | 9.0 | 18.1 | 9.0 | 9.0 | 18.3 | 9.6 | 18.1 | 9.0 |
| pork chop (3) | 14.6 | 12.8 | 14.6 | 12.8 | 12.8 | 12.9 | 13.4 | 14.6 | 12.8 |
| strawberry (3) | 16.7 | 25.6 | 16.7 | 12.4 | 12.4 | 10.1 | 13.5 | 16.7 | 12.4 |
| sweet potato (3) | 9.1 | 6.6 | 9.1 | 6.6 | 6.6 | 10.9 | 6.2 | 9.1 | 6.6 |
| tomato slice (3) | 18.0 | 3.4 | 18.0 | 3.4 | 3.4 | 17.8 | 4.1 | 18.0 | 3.4 |
| yeast bread (3) | 6.7 | 3.9 | 6.7 | 3.9 | 3.9 | 7.3 | 4.4 | 6.7 | 3.9 |

Share of the category's items named right at the exact level.

| category (scenes) | BASE | CAP | SEG | FROZEN1 | NAM8 |
|---|---|---|---|---|---|
| apple (3) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| asparagus (2) | 1.00 | 1.00 | 0.50 | 0.50 | 1.00 |
| broccoli (3) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| carrot (1) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| chicken breast (3) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| chicken thighs (3) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| cucumber (2) | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 |
| edamame (1) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| green bean (3) | 0.67 | 0.67 | 0.67 | 1.00 | 0.67 |
| kiwi (3) | 0.67 | 1.00 | 0.67 | 0.67 | 1.00 |
| lemon (1) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| lime (1) | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| lobster (1) | 0.00 | 0.00 | 1.00 | 1.00 | 0.00 |
| mango (1) | 0.00 | 1.00 | 0.00 | 0.00 | 1.00 |
| melons (3) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| onion (3) | 0.33 | 0.67 | 0.67 | 0.67 | 0.67 |
| peach (2) | 0.50 | 0.50 | 0.00 | 0.00 | 0.50 |
| pork chop (3) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| strawberry (3) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| sweet potato (3) | 0.67 | 0.67 | 0.33 | 0.33 | 0.67 |
| tomato slice (3) | 0.00 | 0.00 | 0.33 | 0.67 | 0.00 |
| yeast bread (3) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

Share of the category's items named right at the price level.

| category (scenes) | BASE | CAP | SEG | FROZEN1 | NAM8 |
|---|---|---|---|---|---|
| apple (3) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| asparagus (2) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| broccoli (3) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| carrot (1) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| chicken breast (3) | 0.33 | 0.33 | 0.00 | 0.00 | 0.33 |
| chicken thighs (3) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| cucumber (2) | 0.50 | 0.50 | 1.00 | 1.00 | 0.50 |
| edamame (1) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| green bean (3) | 0.67 | 0.67 | 0.67 | 1.00 | 0.67 |
| kiwi (3) | 0.67 | 1.00 | 1.00 | 1.00 | 1.00 |
| lemon (1) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| lime (1) | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| lobster (1) | 0.00 | 0.00 | 1.00 | 1.00 | 1.00 |
| mango (1) | 0.00 | 1.00 | 0.00 | 0.00 | 1.00 |
| melons (3) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| onion (3) | 0.33 | 0.67 | 0.67 | 0.67 | 0.67 |
| peach (2) | 0.50 | 0.50 | 0.00 | 0.00 | 0.50 |
| pork chop (3) | 0.00 | 0.67 | 0.33 | 0.33 | 0.67 |
| strawberry (3) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| sweet potato (3) | 0.67 | 0.67 | 0.67 | 0.67 | 0.67 |
| tomato slice (3) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| yeast bread (3) | 1.00 | 1.00 | 1.00 | 0.67 | 1.00 |

Median per-plate kcal APE % per category (kcal population; the plates of the category in brackets; blank = no plate of the category in the population).

| category (scenes) | BASE | CAP | SEG | FROZEN1 | NAM8 | GTM_T0 | GTM_T2 | ORN_T0 | ORN_T2 |
|---|---|---|---|---|---|---|---|---|---|
| apple (3) | 15.9 (2) | 23.8 (2) | 15.9 (2) | 23.8 (2) | 23.8 (2) | 15.0 (2) | 23.0 (2) | 15.9 (2) | 23.8 (2) |
| asparagus (2) | 71.0 (1) | 81.8 (1) | 58.2 (1) | 73.7 (1) | 81.8 (1) | 69.7 (1) | 74.4 (1) | 71.0 (1) | 81.8 (1) |
| broccoli (3) | 37.7 (3) | 8.6 (3) | 37.7 (3) | 8.6 (3) | 8.6 (3) | 38.4 (3) | 10.1 (3) | 37.7 (3) | 8.6 (3) |
| carrot (1) |  |  |  |  |  |  |  |  |  |
| chicken breast (3) | 95.4 (3) | 76.8 (3) | 234.6 (3) | 231.8 (3) | 76.8 (3) | 85.9 (3) | 84.6 (3) | 85.3 (3) | 83.7 (3) |
| chicken thighs (3) | 23.4 (3) | 2.9 (3) | 22.1 (3) | 9.6 (3) | 2.9 (3) | 26.7 (3) | 10.7 (3) | 26.2 (3) | 11.5 (3) |
| cucumber (2) |  |  |  |  |  |  |  |  |  |
| edamame (1) | 82.7 (1) | 83.4 (1) | 82.7 (1) | 83.4 (1) | 83.4 (1) | 1.5 (1) | 2.7 (1) | 0.1 (1) | 4.2 (1) |
| green bean (3) | 54.5 (1) | 64.4 (1) | 54.5 (1) | 64.4 (1) | 64.4 (1) | 55.5 (1) | 63.5 (1) | 54.5 (1) | 64.4 (1) |
| kiwi (3) | 36.7 (1) | 12.6 (1) | 9.5 (1) | 2.1 (1) | 2.1 (1) | 10.4 (1) | 2.2 (1) | 9.5 (1) | 2.1 (1) |
| lemon (1) |  |  |  |  |  |  |  |  |  |
| lime (1) |  |  |  |  |  |  |  |  |  |
| lobster (1) | 79.7 (1) | 22.7 (1) | 47.1 (1) | 3.8 (1) | 19.6 (1) | 52.3 (1) | 36.0 (1) | 47.1 (1) | 3.8 (1) |
| mango (1) | 134.4 (1) | 19.1 (1) | 329.8 (1) | 217.0 (1) | 19.1 (1) | 62.4 (1) | 20.9 (1) | 61.5 (1) | 19.1 (1) |
| melons (3) | 68.9 (3) | 297.6 (3) | 819.9 (3) | 716.4 (3) | 297.6 (3) | 34.2 (3) | 41.0 (3) | 34.7 (3) | 42.0 (3) |
| onion (3) | 191.6 (1) | 28.4 (1) | 14.0 (1) | 28.4 (1) | 28.4 (1) | 12.4 (1) | 25.3 (1) | 14.0 (1) | 28.4 (1) |
| peach (2) | 18.8 (1) | 20.0 (1) | 55.0 (1) | 56.5 (1) | 20.0 (1) | 19.3 (1) | 21.0 (1) | 18.8 (1) | 20.0 (1) |
| pork chop (3) | 39.7 (3) | 12.7 (3) | 11.7 (3) | 15.0 (3) | 12.7 (3) | 5.7 (3) | 1.8 (3) | 5.5 (3) | 1.5 (3) |
| strawberry (3) | 25.0 (3) | 27.8 (3) | 25.0 (3) | 27.8 (3) | 27.8 (3) | 30.6 (3) | 27.0 (3) | 25.0 (3) | 27.8 (3) |
| sweet potato (3) | 25.0 (2) | 43.5 (2) | 20.7 (2) | 11.7 (2) | 43.5 (2) | 34.2 (2) | 22.8 (2) | 32.7 (2) | 22.6 (2) |
| tomato slice (3) | 15.6 (3) | 2.2 (3) | 11.7 (3) | 22.6 (3) | 2.2 (3) | 20.7 (3) | 22.3 (3) | 20.7 (3) | 22.6 (3) |
| yeast bread (3) | 2.4 (3) | 8.5 (3) | 2.4 (3) | 21.4 (3) | 8.5 (3) | 1.7 (3) | 8.1 (3) | 2.4 (3) | 8.5 (3) |

**Mass APE per category, on both populations** (the five automatic arms; the diagnostic rows are in `pop2/mass_two_populations.md`; an empty cell: no object of the category in the population; the categories that gain an object in (ii) are asparagus, cucumber and green bean):

| category | BASE: (i) APE (n) | (ii) APE (n) | CAP: (i) APE (n) | (ii) APE (n) | SEG: (i) APE (n) | (ii) APE (n) | FROZEN1: (i) APE (n) | (ii) APE (n) | NAM8: (i) APE (n) | (ii) APE (n) |
|---|---|---|---|---|---|---|---|---|---|---|
| apple | 1.3 (2) | 1.3 (2) | 10.6 (2) | 10.6 (2) | 1.3 (2) | 1.3 (2) | 10.6 (2) | 10.6 (2) | 10.6 (2) | 10.6 (2) |
| asparagus | 28.9 (1) | 47.1 (2) | 55.4 (1) | 65.7 (2) | 2.5 (1) | 33.8 (2) | 35.7 (1) | 55.9 (2) | 55.4 (1) | 65.7 (2) |
| broccoli | 57.9 (3) | 57.9 (3) | 24.6 (3) | 24.6 (3) | 57.9 (3) | 57.9 (3) | 24.6 (3) | 24.6 (3) | 24.6 (3) | 24.6 (3) |
| carrot |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |
| chicken breast | 61.7 (3) | 61.7 (3) | 33.6 (3) | 33.6 (3) | 61.7 (3) | 61.7 (3) | 60.3 (3) | 60.3 (3) | 33.6 (3) | 33.6 (3) |
| chicken thighs | 15.9 (3) | 15.9 (3) | 4.1 (3) | 4.1 (3) | 2.2 (3) | 2.2 (3) | 18.0 (3) | 18.0 (3) | 4.1 (3) | 4.1 (3) |
| cucumber |  (0) | 6.4 (1) |  (0) | 11.9 (1) |  (0) | 6.4 (1) |  (0) | 11.9 (1) |  (0) | 11.9 (1) |
| edamame | 21.8 (1) | 21.8 (1) | 25.2 (1) | 25.2 (1) | 21.8 (1) | 21.8 (1) | 25.2 (1) | 25.2 (1) | 25.2 (1) | 25.2 (1) |
| green bean | 64.8 (1) | 61.7 (3) | 72.4 (1) | 63.0 (3) | 64.8 (1) | 61.7 (3) | 72.4 (1) | 63.0 (3) | 72.4 (1) | 63.0 (3) |
| kiwi | 28.7 (1) | 28.7 (1) | 36.8 (1) | 36.8 (1) | 14.9 (1) | 14.9 (1) | 2.7 (1) | 2.7 (1) | 2.7 (1) | 2.7 (1) |
| lemon |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |
| lime |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |  (0) |
| lobster | 3.4 (1) | 3.4 (1) | 32.5 (1) | 32.5 (1) | 46.4 (1) | 46.4 (1) | 38.1 (1) | 38.1 (1) | 46.6 (1) | 46.6 (1) |
| mango | 1.6 (1) | 1.6 (1) | 19.1 (1) | 19.1 (1) | 66.4 (1) | 66.4 (1) | 22.7 (1) | 22.7 (1) | 19.1 (1) | 19.1 (1) |
| melons | 37.9 (3) | 37.9 (3) | 42.5 (3) | 42.5 (3) | 51.0 (3) | 51.0 (3) | 49.3 (3) | 49.3 (3) | 42.5 (3) | 42.5 (3) |
| onion | 22.5 (1) | 22.5 (1) | 28.4 (1) | 28.4 (1) | 14.0 (1) | 14.0 (1) | 28.4 (1) | 28.4 (1) | 28.4 (1) | 28.4 (1) |
| peach | 18.8 (1) | 18.8 (1) | 20.0 (1) | 20.0 (1) | 18.8 (1) | 18.8 (1) | 20.0 (1) | 20.0 (1) | 20.0 (1) | 20.0 (1) |
| pork chop | 28.4 (3) | 28.4 (3) | 3.1 (3) | 3.1 (3) | 1.7 (3) | 1.7 (3) | 3.2 (3) | 3.2 (3) | 3.1 (3) | 3.1 (3) |
| strawberry | 17.9 (3) | 17.9 (3) | 21.0 (3) | 21.0 (3) | 17.9 (3) | 17.9 (3) | 21.0 (3) | 21.0 (3) | 21.0 (3) | 21.0 (3) |
| sweet potato | 12.0 (2) | 12.0 (2) | 22.5 (2) | 22.5 (2) | 25.5 (2) | 25.5 (2) | 23.3 (2) | 23.3 (2) | 22.5 (2) | 22.5 (2) |
| tomato slice | 15.8 (3) | 15.8 (3) | 12.9 (3) | 12.9 (3) | 15.8 (3) | 15.8 (3) | 14.0 (3) | 14.0 (3) | 12.9 (3) | 12.9 (3) |
| yeast bread | 5.1 (3) | 5.1 (3) | 10.6 (3) | 10.6 (3) | 5.1 (3) | 5.1 (3) | 23.2 (3) | 23.2 (3) | 10.6 (3) | 10.6 (3) |

### 3.5 Strata (descriptive; `cat/strata.json` and `.md`, category-clustered; nothing selected)
MetaFood3D against open-licence objects, exposed meshes (`mesh_in_old_pool`: the mesh was an item of one of the four earlier scene sets, columns `in_dev21`, `in_val95`, `in_train150_plan`, `in_sealed285` of `results/mf3d/easy_objects.tsv`) against never-used meshes, and volume below / at or above 20 mL (true volume). The mass column of this table is population (i); the open-licence objects have no sheet weight, so their mass cell is empty. The same strata with the mass column on both populations are in `pop2/mass_two_populations.md`.

Category-clustered percentile bootstrap (B = 10000, seed 0 per statistic); descriptive strata, nothing selected.  Median volume APE (%), signed error of found items (%), name right (exact / price level, share), median mass APE (%) on the mass population.

| stratum | scenes | categories | arm | median volume APE | signed (found) | exact | price | median mass APE (n items) |
|---|---|---|---|---|---|---|---|---|
| source: MetaFood3D | 46 | 20 | BASE | 18.2 [11.2, 26.2] | 14.2 [9.8, 19.5] | 0.39 [0.20, 0.60] | 0.54 [0.34, 0.73] | 21.5 [15.9, 28.7] (36) |
| source: MetaFood3D | 46 | 20 | CAP | 13.9 [9.9, 20.9] | 5.6 [-5.3, 12.7] | 0.46 [0.26, 0.67] | 0.65 [0.47, 0.81] | 19.6 [12.7, 33.0] (36) |
| source: MetaFood3D | 46 | 20 | FROZEN1 | 13.1 [8.9, 17.7] | 5.6 [-1.5, 12.7] | 0.46 [0.26, 0.66] | 0.61 [0.40, 0.80] | 23.0 [15.7, 28.4] (36) |
| source: MetaFood3D | 46 | 20 | NAM8 | 13.1 [8.9, 17.7] | 5.6 [-1.5, 12.7] | 0.46 [0.26, 0.67] | 0.67 [0.50, 0.83] | 18.9 [12.6, 29.3] (36) |
| source: MetaFood3D | 46 | 20 | SEG | 18.2 [12.5, 26.2] | 15.1 [10.6, 20.9] | 0.41 [0.24, 0.61] | 0.61 [0.40, 0.80] | 18.5 [12.1, 36.2] (36) |
| source: open-licence | 5 | 5 | BASE | 4.4 [2.4, 19.9] | 4.4 [2.4, 19.9] | 0.80 [0.40, 1.00] | 0.80 [0.40, 1.00] | n/a (0) |
| source: open-licence | 5 | 5 | CAP | 6.9 [4.1, 10.9] | -4.3 [-10.9, 6.9] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | n/a (0) |
| source: open-licence | 5 | 5 | FROZEN1 | 6.9 [4.1, 10.9] | -4.3 [-10.9, 6.9] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | n/a (0) |
| source: open-licence | 5 | 5 | NAM8 | 6.9 [4.1, 10.9] | -4.3 [-10.9, 6.9] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | n/a (0) |
| source: open-licence | 5 | 5 | SEG | 4.4 [2.4, 19.9] | 4.4 [2.4, 19.9] | 0.80 [0.40, 1.00] | 1.00 [1.00, 1.00] | n/a (0) |
| exposure: exposed (used in an earlier set) | 38 | 19 | BASE | 18.4 [11.2, 28.4] | 13.2 [9.3, 20.2] | 0.42 [0.20, 0.64] | 0.58 [0.36, 0.77] | 23.0 [17.9, 39.1] (28) |
| exposure: exposed (used in an earlier set) | 38 | 19 | CAP | 14.6 [9.9, 23.4] | 4.5 [-8.0, 12.4] | 0.50 [0.28, 0.71] | 0.68 [0.49, 0.84] | 23.5 [13.6, 34.9] (28) |
| exposure: exposed (used in an earlier set) | 38 | 19 | FROZEN1 | 12.7 [8.9, 19.6] | 4.5 [-6.3, 12.4] | 0.50 [0.28, 0.69] | 0.66 [0.44, 0.84] | 23.9 [15.3, 35.7] (28) |
| exposure: exposed (used in an earlier set) | 38 | 19 | NAM8 | 12.7 [8.9, 19.6] | 4.5 [-6.3, 12.4] | 0.50 [0.28, 0.71] | 0.68 [0.49, 0.84] | 21.7 [12.9, 33.6] (28) |
| exposure: exposed (used in an earlier set) | 38 | 19 | SEG | 17.3 [11.2, 26.4] | 14.2 [10.0, 20.2] | 0.45 [0.24, 0.63] | 0.66 [0.45, 0.83] | 19.5 [4.6, 43.8] (28) |
| exposure: never used | 13 | 11 | BASE | 12.4 [6.7, 19.9] | 12.4 [4.0, 19.9] | 0.46 [0.15, 0.77] | 0.54 [0.23, 0.85] | 14.0 [5.1, 18.8] (8) |
| exposure: never used | 13 | 11 | CAP | 8.0 [4.3, 13.9] | 3.9 [-4.3, 13.5] | 0.54 [0.23, 0.85] | 0.69 [0.38, 1.00] | 6.5 [1.5, 20.0] (8) |
| exposure: never used | 13 | 11 | FROZEN1 | 8.0 [4.3, 13.9] | 3.9 [-4.3, 13.5] | 0.46 [0.21, 0.75] | 0.62 [0.31, 0.92] | 16.3 [2.3, 35.5] (8) |
| exposure: never used | 13 | 11 | NAM8 | 8.0 [4.3, 13.9] | 3.9 [-4.3, 13.5] | 0.54 [0.23, 0.85] | 0.77 [0.47, 1.00] | 6.5 [1.5, 20.0] (8) |
| exposure: never used | 13 | 11 | SEG | 15.7 [6.7, 23.7] | 15.7 [6.7, 23.7] | 0.46 [0.21, 0.75] | 0.62 [0.31, 0.92] | 18.5 [8.6, 33.5] (8) |
| size: 20 mL and above | 41 | 19 | BASE | 14.6 [10.6, 19.3] | 12.7 [10.0, 18.6] | 0.37 [0.19, 0.57] | 0.51 [0.33, 0.71] | 20.3 [15.8, 28.4] (30) |
| size: 20 mL and above | 41 | 19 | CAP | 10.9 [8.0, 13.7] | 4.5 [-4.8, 9.9] | 0.46 [0.27, 0.68] | 0.66 [0.48, 0.83] | 18.9 [12.6, 32.5] (30) |
| size: 20 mL and above | 41 | 19 | FROZEN1 | 9.7 [6.9, 12.8] | 4.5 [-4.3, 9.9] | 0.44 [0.25, 0.66] | 0.59 [0.39, 0.79] | 20.5 [13.8, 27.0] (30) |
| size: 20 mL and above | 41 | 19 | NAM8 | 9.7 [6.9, 12.8] | 4.5 [-4.3, 9.9] | 0.46 [0.27, 0.68] | 0.68 [0.51, 0.86] | 17.0 [11.6, 28.4] (30) |
| size: 20 mL and above | 41 | 19 | SEG | 14.9 [10.6, 19.9] | 14.6 [10.5, 18.8] | 0.44 [0.25, 0.66] | 0.61 [0.41, 0.82] | 18.0 [5.1, 36.2] (30) |
| size: below 20 mL | 10 | 7 | BASE | 27.2 [16.7, 30.9] | 12.8 [-12.6, 30.9] | 0.70 [0.43, 0.92] | 0.80 [0.56, 1.00] | 25.4 [8.1, 61.3] (6) |
| size: below 20 mL | 10 | 7 | CAP | 29.3 [15.1, 35.7] | 6.8 [-33.8, 29.7] | 0.70 [0.43, 0.92] | 0.80 [0.56, 1.00] | 31.4 [7.1, 63.9] (6) |
| size: below 20 mL | 10 | 7 | FROZEN1 | 29.3 [15.1, 35.7] | 6.8 [-33.8, 29.7] | 0.70 [0.38, 0.93] | 0.90 [0.62, 1.00] | 33.2 [15.2, 55.0] (6) |
| size: below 20 mL | 10 | 7 | NAM8 | 29.3 [15.1, 35.7] | 6.8 [-33.8, 29.7] | 0.70 [0.43, 0.92] | 0.80 [0.56, 1.00] | 31.4 [7.1, 63.9] (6) |
| size: below 20 mL | 10 | 7 | SEG | 27.2 [16.7, 30.9] | 12.8 [-12.6, 30.9] | 0.50 [0.22, 0.71] | 0.80 [0.56, 1.00] | 25.2 [6.3, 61.3] (6) |

### 3.6 Gate path read-outs (`gate_readout.json` and `.md`, from `dev_items_for_par.csv`, no truth mass or kcal)
**(a) Items per gate path per arm** (scored items + extras; the gate decision is the scene's: every item of a scene is on the scene's path):

| arm | carve: scored + extra | plane_closing: scored + extra | other paths |
|---|---|---|---|
| BASE | 50 + 6 | 1 + 0 | 0 |
| CAP | 50 + 10 | 1 + 0 | 0 |
| SEG | 50 + 5 | 1 + 0 | 0 |
| FROZEN1 | 50 + 7 | 1 + 0 | 0 |
| NAM8 | 50 + 8 | 1 + 0 | 0 |
| GTM_T0 | 50 + 0 | 1 + 0 | 0 |
| GTM_T2 | 50 + 0 | 1 + 0 | 0 |
| ORN_T0 | 50 + 5 | 1 + 0 | 0 |
| ORN_T2 | 50 + 7 | 1 + 0 | 0 |

Total rows per path: carve 498, plane_closing 9; no row on `plane_closing_item_not_carved` or `unknown`.

**(b) The volume the mass rule took, relative to the reported volume** (`mass_volume_ml` and `solid_ml_in_mass_rule` over `pred_volume_ml`; n rows that have a reported volume, median [min, max]):

| gate path | kind | n rows | mass_volume_ml / reported | solid_ml_in_mass_rule / reported |
|---|---|---|---|---|
| plane_closing | all | 9 | 1.140 [1.135, 1.207] | 0.943 [0.890, 1.140] |
| plane_closing | single | 6 | 1.206 [1.140, 1.207] | 0.942 [0.890, 0.943] |
| plane_closing | solid | 3 | 1.140 [1.135, 1.140] | 1.140 [1.135, 1.140] |
| carve | all | 487 | 1.000 [1.000, 1.280] | 1.000 [1.000, 1.000] |
| carve | liquid | 2 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] |
| carve | pieces | 198 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] |
| carve | pile | 63 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] |
| carve | single | 158 | 1.280 [1.280, 1.280] | 1.000 [1.000, 1.000] |
| carve | solid | 66 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] |

On the plane-closing path (9 rows, all scored items: scene s998046 (lemon) under BASE, SEG, GTM_T0, ORN_T0 and scene s998027 (chicken breast) under CAP, FROZEN1, NAM8, GTM_T2, ORN_T2; no extras on this path) the volume the mass rule took is the RAW ENVELOPE (`mass_vol_is_envelope` 1 in all 9; 0 exceptions in the recomputation) and it is 1.140 times the reported volume (range 1.135 to 1.207). For kind `single` (6 rows) the density was multiplied with envelope / 1.28, 0.942 of the reported volume (range 0.890 to 0.943); for kind `solid` (3 rows: the chicken-breast scene under FROZEN1, GTM_T2 and ORN_T2) with the envelope itself (1.140), because the divisor 1.28 is the envelope ratio of kind `single` only. On the carve path the density meets the carved volume, which is the reported volume (ratio 1.000, range 1.000 to 1.000); the rule's input volume is 1.28 times the carved volume for kind `single` (158 rows, `mass_volume_ml` / reported 1.280) and the carved volume for every other kind. The answer to PAR's question is therefore yes, for these rows: on the plane-closing path the mass rule is fed the raw envelope, which exceeds the reported volume. The columns `gate_used`, `mass_volume_ml`, `pred_volume_ml`, `solid_ml_in_mass_rule`, `solid_over_reported` of the per-item table carry it row by row; the recomputation of the two ratio columns from the volumes found 0 differences in 496 rows. One scene per arm is on this path (two different scenes over the nine arms: the lemon under the T0 captures, the chicken breast under the T2 captures), so this is a statement about those two scenes, not a rate.

### 3.7 Names: the judge step (count and cost only; nothing was sent)
`eval.mfa_items names` wrote `name_pairs.tsv` (82 unique (true name, chain name) pairs of the nine arms). `pipeline/eval/namer2_judge.py missing --names results/mf3d/arms/name_pairs.tsv` (`name_judge_missing.txt`): 60 unique pairs in judge form (identical forms and blank names left out), 29 cached (a verdict of J1 and of J2 in the committed cache), 31 missing (J1 lacks 31, J2 lacks 31); estimated cost of sending the missing pairs 0.0148 USD including the safety factor 1.5 (J1 gpt-6-luna 0.0008 USD, J2 gpt-6.2-sol 0.0140 USD), ledger total so far 7.0189 of 15.00 USD. No judge request was sent in this track (sending needs the planner's go), so the level "both judges accept" is not in any table of this section; the `exact` and `price` levels above are the scorer's own.

**Update 2026-12-05 10:39 CST (the planner's go was given):** the 31 missing pairs were sent and judged, and the level "both judges accept" is in 3.11. The paragraph above is the state when this section was first written.

### 3.8 The per-item table for PAR, and the files that carry truth
* **Table**: `results/mf3d/arms/dev_items_for_par.csv` (commit 214762bd; column map `dev_items_for_par_columns.md`, commit 0f9a0065; built by `eval.mfa_items build`, checked by `eval.mfa_items check`): 507 rows (459 scored + 48 extra items, 0 fragments) x 53 columns, one row per scene x arm x item; sha256 `c890a6ddf4c220a65368280d2b366a7d5e33754e5deb0881632ba9639492aeb7`.
* **Truth rule** (agreed with PAR): the table carries the true NAME and true VOLUME (`true_name`, `true_volume_ml`, `vol_ape`, `vol_signed`, errors of the volume) and the chain's own outputs, and NO truth mass, NO truth kcal, no sheet weight, no truth density, no mass or kcal error and no population flag that depends on them. The builder enforces it (allow-list of columns plus a forbidden-name check); the header grep for `true_(mass|kcal|dens)|sheet|ape|signed|kcal_ok|kcal_pop|suspect` prints only `vol_ape` and `vol_signed`; an outside check, `eval.mfa_leakcheck` (`par_leak_check.json`), compares each of the 28 numeric columns with each of the 12 truth columns of `kcal_inputs.csv` (`true_mass_g`, `true_kcal`, `true_density_g_ml`, `true_kcal_per_g`, the mass and kcal errors and the population flags) row by row for equality, a constant ratio, a constant offset and identical ranks: 0 flags, `ok` True; the column closest to the sheet weight by rank correlation is `true_volume_ml` (rho 0.954), a correlation and not a function.
* **Files under `results/mf3d/arms/` that carry truth mass or kcal, or a population flag derived from them** (PAR's workers stay out of them): `kcal_inputs.csv`, `kcal_scenes.csv`, `rows_items.csv`, `rows_scenes.csv`, `summary.json`, `summary.md`, `META.json` (the `mass_suspect` flag only, no weight), `tables_scene/`, `cat/`, `pop2/` (the audit flags and the mass tables). Truth-free: `dev_items_for_par.csv`, `a5_instances.csv`, `a5_candidates.csv`, `collect_check.json`, `check_point_values.json`, `par_leak_check.json`, `preflight_check.json`, `lists_check.json`, `lists/`, `jobs_sacct.tsv`, `status_log.txt`, `runs_json.tar.gz` (no `true_` key, no sheet field), `gate_readout.*`, `name_pairs.tsv`, `name_judge_missing.txt`. Outside the run directory the truth source is `results/mf3d/easy_objects.tsv`.

### 3.9 Limits
* 22 DEV categories, six with one scene and none with more than three; the category-clustered intervals are wide and per-category numbers are point values of 1 to 3 items. The run is one pass of the pipeline per arm and scene: the intervals cover the sampling of categories, not the stochasticity of the pipeline (no replicate was run).
* Development-exposed assets: 38 of the 51 scenes use a mesh that was an item of an earlier scene set (stratum "exposed", 3.5), and the frozen configuration was fixed on earlier development and validation data (0.8); nothing was tuned or selected here, and the numbers are not a test result.
* Truth: volume is the generator truth (mesh volume); mass and kcal are the SHEET values of MetaFood3D objects. Five DEV objects are open-licence (no sheet weight, no kcal) and scene s998001 has a sheet weight but no sheet kcal (`kcal_ok` 0, in no mass population), so the mass and kcal populations hold 36 items in 18 categories (i) and 40 in 19 (ii), against 51 items in 22 categories for volume and names. The audit flags describe the sheet, not the pipeline: `cat_density` questions the weight, `atwater` the kcal; the kcal tables use population (i) only, and the second mass population was added after the run (before any number on it was computed).
* The GPU stages ran on one GPU type (H200); the validation chain's `gpu_bT0` ran on an H100 (docs/VAL_DEV_TABLE.md section 1), so a small difference between the two chains' SAM 3 output on the same scene cannot be excluded.
* The judged name level is missing (3.7); the scorer's `exact` and `price` levels are string-based. Update 2026-12-05 10:39 CST: the judged level is in 3.11.
* The gate read-out rests on two scenes on the plane-closing path.

### 3.10 Files and how to reproduce
`results/mf3d/arms/`: the scorer's rows and statistics (`rows_items.csv`, `rows_scenes.csv`, `crash_rows.csv`, `summary.json`, `summary.md`), the collector's (`kcal_inputs.csv`, `kcal_scenes.csv`, `a5_instances.csv`, `a5_candidates.csv`, `collect_check.json`), the run record (`DONE`, `RUN_MARKER`, `chain_jobs.txt`, `status_log.txt`, `jobs_sacct.tsv`, `verify.txt`, `preflight_check.json`, `hashes_at_start.json`, `lists_check.json`, `META.json`, `lists/`, `dev_sids.txt`, `runs_json.tar.gz` = the 459 run JSONs), the tables (`tables_scene/`, `cat/`, `pop2/`, `gate_readout.*`, `check_point_values.json`, `par_leak_check.json`, `name_pairs.tsv`, `name_judge_missing.txt`) and the hand-over (`dev_items_for_par.csv`, `dev_items_for_par_columns.md`). Code: `pipeline/eval/mfa_prep.py`, `mfa_items.py`, `mfa_cat.py`, `mfa_pop2.py`, `mfa_gate.py`, `mfa_doc.py`, `mfa_leakcheck.py` (tests `pipeline/tests/test_mfa*.py`), `scripts/bouchet/mfa_*`. Reproduce, from the fetched files, with `cd pipeline && PYTHONPATH=..:.`: `python3 -m eval.valdev_table tables --rows ../results/mf3d/arms --kcal ../results/mf3d/arms/kcal_inputs.csv --out ../results/mf3d/arms/tables_scene`; `python3 -m eval.mfa_cat relabel|table|strata --src ../results/mf3d/arms --split ../results/voldial/easy_split_v2.tsv [--objects ../results/mf3d/easy_objects.tsv] --out ../results/mf3d/arms/cat`; `python3 -m eval.mfa_items build|check`; `python3 -m eval.mfa_pop2 flags|tables|check` (arguments in its docstring); `python3 -m eval.mfa_gate readout --table ../results/mf3d/arms/dev_items_for_par.csv --out ../results/mf3d/arms/gate_readout`; `python3 -m eval.mfa_doc blocks|check --src ../results/mf3d/arms`; `python3 -m eval.mfa_leakcheck --par ../results/mf3d/arms/dev_items_for_par.csv --truth ../results/mf3d/arms/kcal_inputs.csv --out ../results/mf3d/arms/par_leak_check.json`. The relabelled copies `cat/*.csv` are copies of the rows with the scene replaced by the category (`scene_id` keeps the scene); they carry the truth columns of the source files.

### 3.11 Name levels with the judge
Added 2026-12-05 10:39 CST, after the planner's go for the judge requests (3.7 and 3.9 carry a dated note). The status line of section 3 holds: **benchmark report on development-exposed assets, nothing tuned or selected**. Every number below is read from `results/mf3d/arms/names_judged/` (`levels.json`, `levels.md`, `spend.json`, `judge_run.txt`, `pairs_sent.tsv`, `pair_verdicts.tsv`, `missing_after.txt`, `request_audit.json`); the tables are copied from `levels.md` (written by `eval.mfa_judged`), no number was typed in.

* **What was sent.** The tool of 3.7, unchanged, ran `python3 -I pipeline/eval/namer2_judge.py judge --names results/mf3d/arms/name_pairs.tsv --max-usd 0.10` on 2026-12-05 at 10:30 CST (ledger times in `spend.json`). It sent the 31 (true name, chain name) pairs that had no verdict of J1 or of J2 in the cache (`pairs_sent.tsv`: plain food names, only the letters a to z, apostrophes and spaces, checked before sending; the other 29 of the 60 pairs in judge form were cached) to J1 = gpt-6-luna and to J2 = gpt-6.2-sol (effort low, rubric hash `ec7c60256a6b`, runs `nm2-j1` and `nm2-j2`, 2 requests each, 4 in all). The four cached requests were read back after the call (`request_audit.json`, `python3 -m eval.mfa_judged requests`; only the request part of the cache files is read, never a response or a header): each holds only the known request fields, the fixed rubric as its instructions (hash `ec7c60256a6b`) and one user message made of `Pairs:`, the pair lines (names of the letters a to z, apostrophes and spaces only, ids 1 to k) and the closing line, so no path, scene id, project name or other data was sent; the pair lines of each judge are exactly the 31 pairs of `pairs_sent.tsv`, each once (`ok` true). The key was read by the tool's own plumbing at run time only and is in no file of `names_judged/`. Every pair got a verdict from both judges (`judge_run.txt`: still missing 0; `missing_after.txt`: 60 cached, 0 missing). The 62 verdict lines were appended to the committed cache `results/namejudge/judgments.jsonl` and the two runs registered as the additive roles `J1_NM2` and `J2_NM2` of `results/namejudge/judges.json` (commit 8c2cc913); `pair_verdicts.tsv` is the tool's `levels` output (the relations of J1 and J2 for all 60 pairs).
* **Spend** (`spend.json`, from the NAMER2 track's ledger): 0.0101 USD (J1 0.0005, J2 0.0096); the estimate before sending was 0.0148 USD including the safety factor 1.5; the cap of this call was 0.10 USD; the ledger total went from 7.0189 to 7.0290 of 15.00 USD. No other paid request was made.
* **Levels.** `exact` and `price` are the scorer's own columns of `rows_items.csv` (price: the same nutrition-table row, or kcal per gram and density both within 15 %; docs/NAME_JUDGE.md, introduction). `judge J1` / `judge J2`: the name is exact, or the judge's relation between the true name and the given name is same, narrower or broader (group and different are rejections). `both judges accept` (the level reported from here on, docs/NAMER2.md 0.6): exact, or both judges accept. exact implies both judges accept implies each judge; the price level is neither above nor below the judge levels (docs/NAME_JUDGE.md 0.4). Items: the 51 scored items (one per scene) of the 22 DEV categories; a missed item would be wrong at every level (none was missed). Intervals: the scorer's own `boot1`, imported (95 % percentile bootstrap, B = 10000, seed 0, the food category as the cluster, as in 3.3). `eval.mfa_judged` first recomputes exact and price of every arm and requires them to equal `cat/summary.json` (largest difference 0.0 in all nine arms, `levels.json` `checks.identity`), so the first two columns below are the 3.3 values.

Name levels, the five automatic arms (EASY-single DEV, n = 51 scored items in 22 food categories): the share of the 51 items whose given name is right on the right item at each level, with the 95 % category-clustered percentile bootstrap interval (B = 10000, seed 0, the scorer's own `boot1`).  A missed item is wrong at every level.  The two judge columns count a name as right when it is exact or the judge's relation is same, narrower or broader; the last column needs both judges (J1 = gpt-6-luna, J2 = gpt-6.2-sol).

| arm | items | categories | exact % | price level % | judge J1 % | judge J2 % | both judges accept % |
|---|---|---|---|---|---|---|---|
| BASE | 51 | 22 | 43.1 [25.5, 61.5] | 56.9 [38.8, 73.8] | 58.8 [40.9, 75.0] | 56.9 [38.8, 73.8] | 54.9 [37.7, 71.2] |
| CAP | 51 | 22 | 51.0 [32.1, 70.6] | 68.6 [52.0, 83.6] | 62.7 [45.1, 79.2] | 62.7 [43.5, 80.8] | 60.8 [42.3, 78.3] |
| SEG | 51 | 22 | 45.1 [28.0, 63.0] | 64.7 [46.0, 82.0] | 68.6 [52.1, 83.7] | 62.7 [45.5, 79.2] | 62.7 [45.5, 79.2] |
| FROZEN1 | 51 | 22 | 49.0 [30.4, 67.4] | 64.7 [46.0, 82.2] | 68.6 [52.0, 83.7] | 62.7 [45.5, 79.2] | 62.7 [45.5, 79.2] |
| NAM8 | 51 | 22 | 51.0 [32.1, 70.6] | 70.6 [54.4, 85.2] | 64.7 [47.3, 81.0] | 64.7 [45.6, 82.6] | 62.7 [44.2, 80.0] |

Items right per level (of 51): BASE 22 / 29 / 30 / 29 / 28; CAP 26 / 35 / 32 / 32 / 31; SEG 23 / 33 / 35 / 32 / 32; FROZEN1 25 / 33 / 35 / 32 / 32; NAM8 26 / 36 / 33 / 33 / 32 (exact / price / J1 / J2 / both).

Price level against "both judges accept" (items: both right / price only / judges only / neither): BASE 28 / 1 / 0 / 22; CAP 31 / 4 / 0 / 16; SEG 31 / 2 / 1 / 17; FROZEN1 31 / 2 / 1 / 17; NAM8 32 / 4 / 0 / 15.

The four oracle rows (GTM_T0, GTM_T2, ORN_T0, ORN_T2) carry the true name: 51 of 51 items at all five levels (checked, `checks.identity`).

Where the 51 items go (22 categories; the classes add up to 51 in every row).  `both accept, not exact` splits into pairs that both judges call `same` (a synonym or a spelling variant) and pairs with a narrower or broader name for at least one judge.

| arm | exact | both accept, not exact: same | both accept, not exact: narrower or broader | accepted by one judge only | rejected by both | missed | items |
|---|---|---|---|---|---|---|---|
| BASE | 22 | 0 | 6 | 3 | 20 | 0 | 51 |
| CAP | 26 | 0 | 5 | 2 | 18 | 0 | 51 |
| SEG | 23 | 1 | 8 | 3 | 16 | 0 | 51 |
| FROZEN1 | 25 | 0 | 7 | 3 | 16 | 0 | 51 |
| NAM8 | 26 | 0 | 6 | 2 | 17 | 0 | 51 |

FROZEN1: the name pairs that both judges reject (relation group or different for J1 and for J2; 16 of the 51 items, 15 pairs; items = the number of scenes with that pair):

| items | true name | name given | J1 | J2 | of which right at the price level |
|---|---|---|---|---|---|
| 2 | melons | cheese block | different | different | 0 |
| 1 | chicken thighs | fritter | different | different | 0 |
| 1 | chicken thighs | yeast | different | different | 0 |
| 1 | edamame | green bean | different | different | 0 |
| 1 | mango | egg | different | different | 0 |
| 1 | melons | cheese cube | different | different | 0 |
| 1 | onion | luncheon slice | different | different | 0 |
| 1 | peach | jelly | different | different | 0 |
| 1 | peach | mango | different | different | 0 |
| 1 | pork chop | livers | different | different | 0 |
| 1 | pork chop | pork roast | different | different | 0 |
| 1 | sweet potato | potato | different | different | 1 |
| 1 | sweet potato | ripe plantain | different | different | 0 |
| 1 | tomato slice | stuffed tomato | different | different | 1 |
| 1 | yeast bread | biscuit | different | different | 0 |

FROZEN1: the pairs the judges split (one accepts, the other rejects; 3 items, 2 pairs; wrong at the level "both judges accept"):

| items | true name | name given | J1 | J2 | of which right at the price level |
|---|---|---|---|---|---|
| 2 | chicken breast | fried chicken | narrower | different | 0 |
| 1 | chicken thighs | fried chicken chunks | broader | different | 0 |

FROZEN1: the names both judges accept although they are not exact (7 items, 7 pairs; right at the level "both judges accept", wrong at the exact level):

| items | true name | name given | J1 | J2 | of which right at the price level |
|---|---|---|---|---|---|
| 1 | asparagus | asparagus spears | narrower | narrower | 1 |
| 1 | chicken breast | grilled chicken | broader | narrower | 0 |
| 1 | cucumber | cucumber sliced | narrower | narrower | 1 |
| 1 | kiwi | kiwi sliced | narrower | narrower | 1 |
| 1 | pork chop | pork | broader | broader | 1 |
| 1 | yeast bread | bread | broader | broader | 1 |
| 1 | yeast bread | bread slice | narrower | broader | 1 |

* **The strict levels under-count.** "Both judges accept" is above exact in every arm, by 6 (BASE), 5 (CAP), 9 (SEG), 7 (FROZEN1) and 6 (NAM8) items of 51: a synonym is an error at the exact level, and so is any narrower or broader name that the judges accept. The one pair of the five arms that both judges call `same` is tomato slice -> sliced tomato (SEG, 1 item, `levels.json`); all other accepted names are narrower or broader than the true name (FROZEN1: asparagus spears for asparagus, cucumber sliced for cucumber, kiwi sliced for kiwi, pork for pork chop, bread and bread slice for yeast bread, grilled chicken for chicken breast). Most of them are already right at the price level, so the judged level adds little to the price level on this set (FROZEN1: 33 items at the price level, 32 at both judges; the price level is above "both judges accept" in every arm, by 1 item for BASE, SEG and FROZEN1 and by 4 for CAP and NAM8, because it accepts names that the judges reject: line "Price level against both judges accept" above).
* **The arms.** BASE has the lowest share at every level (22 / 29 / 30 / 29 / 28 of 51), and the five arms' intervals share a common region at every level (for example 45.5 to 71.2 % at "both judges accept"); the data do not separate the arms at this sample size (51 items, 22 categories), and no paired contrast was computed.
* **The real naming errors (FROZEN1).** 16 of the 51 items are rejected by both judges (15 pairs, the table of rejected pairs above; two scenes of melons were named cheese block) and 3 more are split (J1 accepts, J2 rejects: fried chicken for chicken breast twice, fried chicken chunks for chicken thighs), so 19 items are wrong and 32 right at "both judges accept". The rejected names are other foods (cheese for melons, livers or pork roast for pork chop, mango or jelly for peach, fritter or yeast for chicken thighs). Two of the 15 pairs (sweet potato -> potato, tomato slice -> stuffed tomato) are right at the price level although both judges reject them as a different food.
* **Limits.** The judges read names, not pictures; narrower and broader names count as right (lenient on purpose, docs/NAME_JUDGE.md 0.10); the borderline verdicts are not stable (on the 1911 pairs of the earlier run, binary kappa of J1 against J2 0.830 [0.787, 0.868] and of J1 against its own repeat 0.844 [0.804, 0.880], docs/NAME_JUDGE.md 1.1), and the 3 split items of FROZEN1 sit on that boundary. 51 items in 22 categories give wide intervals. The exact and price levels of the sealed tests and their registered numbers are unchanged; nothing was tuned or selected on these results.
* **Files and reproduce.** `results/mf3d/arms/names_judged/`: `levels.json` (all arms including the oracle rows, the outcome classes, the three pair lists of every arm with their scenes, the identity check), `levels.md`, `spend.json`, `judge_run.txt`, `pairs_sent.tsv`, `pair_verdicts.tsv`, `missing_after.txt`, `request_audit.json`. Code `pipeline/eval/mfa_judged.py` (commits 2d80280c and 00289390, tests `pipeline/tests/test_mfa_judged.py`, one of which rebuilds `levels.json` and `levels.md` from the committed files). From the repository root, without key or network: `PYTHONPATH=pipeline:. python3 -m eval.mfa_judged levels --src results/mf3d/arms --split results/voldial/easy_split_v2.tsv --out results/mf3d/arms/names_judged` and, on this machine (it reads the request cache of the NAMER2 track outside the repository), `PYTHONPATH=pipeline:. python3 -m eval.mfa_judged requests --sent results/mf3d/arms/names_judged/pairs_sent.tsv --out results/mf3d/arms/names_judged/request_audit.json`. Running the paid command again sends nothing: no pair is missing.
