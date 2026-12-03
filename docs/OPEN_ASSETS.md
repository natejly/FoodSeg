# Open-licence asset pools and the Foodkit real-validation data

Built 2026-12-02 / 03 (Bouchet scratch, CPU only). Everything here is **opt-in**: with no new flag the generator is
unchanged (the existing golden-digest test `tests/test_synth_mesh_only.py::test_default_hard_preset_unchanged` passes with the hooks in place).
Nothing in `pipeline/foodscan/` was touched; the nightgen code, queue and `$P/nightgen` were not touched (all runs used a private
code copy in `$S/openassets/code`, and `$P/mf3dplate/assets_mf3d.jsonl` was only read).

Paths: `P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36`, `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36` (scratch is purged after 30 days).
Assets `$S/openassets/` (raw downloads `raw/<source>/<id>/`, index `index/assets_open.jsonl`, previews `preview/`, collision cache `collision/`,
log `STATUS.md`), validation data `$S/realval/foodkit/`. Small metadata (checksums, index, reports, inventory) is copied to `results/openassets/`
so it survives the purge; the assets themselves are not committed.

## 1. Use

```
python -m synth.batch --assets <base index> --preset hard --mesh-only --root OUT \
    --open-index $S/openassets/index/assets_open.jsonl \
    --asset-pool polyhaven_food          # adds the accepted Poly Haven foods to the pool (mass_source density_table)
    --dish-pool gso,polyhaven            # adds accepted scanned dishes (role container)
    --mesh-real-dish-p 0.5               # --mesh-only: share of scenes on a scanned dish (default 0 = procedural dishes only)
    --hdri-pool polyhaven                # REPLACES the HDRI list with the accepted open HDRIs
    --table-pool polyhaven,ambientcg     # REPLACES the tabletop list with the accepted open textures
```
Pools: asset `polyhaven_food`; dish `gso`, `polyhaven`; hdri `polyhaven`; table `polyhaven`, `ambientcg`. Unknown names raise; a pool flag without
`--open-index` exits. Records with `open_ok: false` are never served (`open_reason` says why). A record with the same id as an existing asset replaces it.
Code: `pipeline/synth/assets_open.py` (loaders, filters, dish measurement, pool selection), `pipeline/eval/openassets_{fetch,ingest,preview,preview_bpy,report,foodkit,unzip}.py`,
`scripts/bouchet/openassets_*.sbatch`, tests `pipeline/tests/test_assets_open.py` (14 tests on procedural fixtures, no downloads). Hooks outside new files (additive, defaults identical):
`synth/batch.py` (5 flags + one `apply_cli` call + `--mesh-real-dish-p`), `synth/spec_hard.py` (`enable_mesh_only(real_dish_p=0.0)`; a scanned dish in a mesh-only scene uses its
fitted `container_fit` as the stand-in, is not rescaled, and the plate serving radius is not normalised to the procedural 0.128 m outline).
Cafeteria-style scenes and the generator's own garish-dish list (`spec_hard.GARISH_DISHES`: turquo, yellowblue, ruby, deep_colors, dragon, scirocco, good_earth) still keep a procedural dish.
Limits found: MPM needs a CUDA device (the CPU jobs fell back to Bullet by the generator's own rule); the 12 accepted open foods are mostly whole produce 4-14 cm: in `--mesh-only`
the serving rules put only sweet potato, avocado and similar on plates / big bowls, so open foods are meant to be **added to a larger pool** (e.g. MetaFood3D), not used alone
(an open-only run gave scenes with one kind and failed the single-kind QC).

**Mass.** These foods have no measured weight. Records carry `mass_source: "density_table"`, `mass_g: null`, `density_g_ml` (the generator table `synth.density`; a name without a row falls to its
0.8 default and the record says `density_hit: null`) and `mass_g_est`; the foodscan real-meal table value and its confidence are stored beside it. The generator then labels the item mass
with its usual `density` source (never `asset`), and the item keeps `source: polyhaven`. Use them for volume / segmentation training and evaluation, **not** for density or calorie truth.

## 2. Sources, licences (checked 2026-12-02 on each source's own page / API) and what was downloaded

| source | licence confirmed at | text | downloaded (`$S/openassets/raw/`) |
|---|---|---|---|
| Poly Haven models, HDRIs, textures | https://polyhaven.com/license ; asset page https://polyhaven.com/a/wooden_bowl_01 (CC0, author Oliver Harries) | "Our assets are all licensed as CC0"; "You can use our assets for any purpose"; "You can redistribute them" | models: 32 items (19 food-tagged + 13 dish-tagged), 175 files, 0.19 GB; HDRIs 31 (2k .hdr), 0.20 GB; textures 38 (2k jpg diffuse / rough / nor_gl), 0.28 GB |
| ambientCG | https://docs.ambientcg.com/license/ | "All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License." | 8 materials (2K-JPG zips; Color, Roughness, NormalGL used), 65 files, 0.14 GB. Poly Haven's 38 textures are sufficient; these are a small supplement |
| Google Scanned Objects (Gazebo Fuel, owner GoogleResearch) | Fuel API per model: https://fuel.gazebosim.org/1.0/GoogleResearch/models/<name> (field `license_name`: "Creative Commons Attribution 4.0 International", http://creativecommons.org/licenses/by/4.0/); the app page https://app.gazebosim.org/GoogleResearch/fuel/models/... is a script page that WebFetch cannot read (404), so the API was the source | only models whose own licence field is CC0 or CC BY 4.0 are taken (all 11 downloaded models are CC BY 4.0) | 11 bowls / plates (7 bowls, 4 plates), 132 files, 0.20 GB. Attribution required: Google Research, GSO (Downs et al. 2022) |
| Foodkit / VolE | https://doi.org/10.6084/m9.figshare.31158847 via the figshare API (license CC BY 4.0, https://creativecommons.org/licenses/by/4.0/; not embargoed, not confidential, version 1, published 2026-01-27) | CC BY 4.0 | one zip, 9,401,102,652 bytes, `$S/realval/foodkit/download/FoodKit_dataset.zip` (the figshare landing page returned 403 to automated fetches; the direct link https://ndownloader.figshare.com/files/61402003 = https://figshare.com/ndownloader/files/61402003 was used) |

Request hygiene: generic browser User-Agent, no name / project / account in any request; `eval.openassets_fetch` overrides the original fetcher's project-named User-Agent.
Not taken: GSO "Bowl" (GoogleResearch/Bowl: listed as CC0 but the zip returns 404), and the other bowl / plate search matches (32 distinct models in all), which are not tableware (plant bowls and planters, dog bowls, calibration targets,
a trekking bowl, a 7 qt mixing bowl, tea set, food-on-plate sets, a running shoe); the existing fetcher's exclusion list was reused.
Counts differ from the brief's "11 bowl-named, 6 plate-named": only 7 bowls + 4 plates are tableware.

### Re-download (scratch is purged after 30 days)
```
# code: deploy pipeline/ (synth, eval, foodscan/density_table.py + matching.py), scripts/bouchet and data/density to $S/openassets/code
sbatch $S/openassets/code/scripts/bouchet/openassets_fetch.sbatch          # day partition, ~5 min; writes raw/{sources.jsonl,CHECKSUMS.sha256,fetch_report.json}
sbatch scripts/bouchet/openassets_foodkit_dl.sbatch                        # 9.4 GB zip, resumable (wget -c); checks size and md5
#   equivalent: curl -L --fail -C - -A "Mozilla/5.0 (X11; Linux x86_64)" -o FoodKit_dataset.zip https://figshare.com/ndownloader/files/61402003
sbatch scripts/bouchet/openassets_foodkit_extract.sbatch                   # bounded python-zipfile extraction (see below)
sbatch scripts/bouchet/openassets_ingest.sbatch                            # STAGE=measure; then STAGE=preview; then STAGE=final (see the script header)
sbatch scripts/bouchet/openassets_foodkit_inv.sbatch                       # INVENTORY.md, density_check.json
```
Checksums: Foodkit zip md5 `a1b3bdc6f24c39df459b45c9dc8f2c49` (equals figshare's), sha256 `6a9067bee9f1e3dbe870b3f741f20d4b302a1e7faeb94492f8fb3654b727cf7d`.
Raw assets: `results/openassets/CHECKSUMS.sha256` (517 files, one sha256 per file; the file itself has sha256 `ba250f4d2bcd54b360a7e06f9ddcb3d2277fb70f97a9c6ca0217621893adeb4c`, `sources.jsonl` `097668db72d483060d09d4449c7bd5ab5234fccde39dae526dfbf8bb602460c4`).
Verify with `cd $S/openassets/raw && sha256sum -c CHECKSUMS.sha256`. Poly Haven / ambientCG / Fuel may update an asset in place, so a differing checksum on re-download means upstream changed, not corruption;
the curated HDRI / texture lists come from `synth.fetch_assets.HDRIS / SURFACES` (all 31 + 38 ids still existed on 2026-12-02), the ambientCG ids from `openassets_fetch.AMBIENTCG_IDS`.

## 3. What passed the project's filters

Per food (`eval/openassets_ingest.py`): load with trimesh, weld (1 um) and hole fill (`closure`: closed / closed_after_weld / closed_after_sliver_removal / closed_after_fill / open; only the measurement copy is repaired),
exact volume of the closed mesh (an open mesh would only give the hull: rejected), connected bodies (a bunch or a tray is not one asset), texture colour in Lab (the project's `qa_colour` code) with a magenta flag,
size against `asset_qa`'s plausible range (flag outside +-15 %, reject outside [0.6 x lower, 1.6 x upper]; **never rescaled**), and the CoACD collision decomposition (`synth.collision`, cache `$S/openassets/collision`;
every food that reached this step decomposed). The render-based colour check is the project's `qa_colour.compare` (hue shift > 30 deg = fail) between the mean Lab of the CPU Cycles preview and of the texture.
Previews (384x288, 24 spp, CPU Cycles, HDRI studio_small_03 at strength 0.4) were looked at with the image viewer; sheets: `$S/openassets/preview/sheet_{asset,dish,hdri,table}_*.jpg`.

Looking at the previews: foods look right (apple, pomegranate, onion, lemon, lime, kiwi, lychee, croissant, cakes); ginger is a pale, thin 57 cm display root (rejected on size and shape);
the avocado is a dark Hass skin (the texture chroma is too low for the colour check to give a verdict, accepted by eye); the sweet potato is a pink-grey "dirty raw" tuber. Every dish renders as a clean dish.
Table textures: stretch_poplin (neon lime green), painted_concrete (green peeling paint) and ambientCG Fabric030 (dark carpet) were rejected by eye (`preview/visual_rejects.json`); rough_linen is a saturated blue cloth and was kept; ambientCG Marble006 / 012 show
a large specular blob under the studio HDRI. All 31 HDRIs are plausible rooms; several are warm-tinted (fireplace, warm_bar, warm_restaurant_night, lythwood_*, wooden_lounge, hotel_room, cabin; the generator has `hdri_wb`), and studio_small_03 is very bright (clips the table at strength 1).

#### Counts (index records; accepted = `open_ok`)

| pool_kind/pool | records | accepted | rejected |
|---|---|---|---|
| asset/polyhaven_food | 19 | 12 | 7 |
| dish/gso | 11 | 9 | 2 |
| dish/polyhaven | 13 | 3 | 10 |
| hdri/polyhaven | 31 | 31 | 0 |
| table/ambientcg | 8 | 7 | 1 |
| table/polyhaven | 38 | 36 | 2 |

#### Foods (Poly Haven, CC0). Scale = published scale, never rescaled; `mass_source: density_table`

| id | category | extent cm (Z up) | volume mL | closure/bodies | size check (cm) | density used g/mL (generator table) | foodscan table g/mL | render colour check (hue shift deg) | status |
|---|---|---|---|---|---|---|---|---|---|
| bananas | banana | - | - | - | - | - | - | - | REJECT: bunch of 5 bananas in one 60 cm mesh |
| carrot_cake | whole cake | 22.5x22.5x9.8 | 2557 | closed_after_weld/1 | plausible (22.5 vs [16.0, 26.0]) | 0.80 (default) | 0.41 (c0.7) | ok 12.9 | ok |
| croissant | croissant | 20.0x7.6x6.2 | 396 | closed_after_weld/1 | too_large (20.0 vs [9.0, 16.0]) | 0.80 (default) | 0.25 (c1.0) | ok 4.2 | ok [size flag] |
| food_apple_01 | apple | 9.8x9.6x8.5 | 420 | closed_after_weld/1 | plausible (9.8 vs [6.5, 9.5]) | 0.80 (default) | 0.46 (c0.9) | ok 16.5 | ok |
| food_avocado_01 | avocado | 9.5x9.5x14.3 | 614 | closed_after_fill/1 | too_large (14.3 vs [5.5, 11.0]) | 0.80 (default) | 0.63 (c1.0) | low_chroma_texture 122.5 | ok [size flag] |
| food_ginger_01 | ginger | 24.0x14.7x57.5 | 5629 | closed_after_sliver_removal/1 | too_large (57.5 vs [3.0, 10.0]) | 0.80 (default) | 0.57 (c0.9) | ok 24.0 | REJECT: size implausible: 57.5 cm vs [3.0, 10.0] (x5.75 of the upper bound) |
| food_kiwi_01 | kiwi | 7.0x6.9x9.0 | 231 | closed_after_fill/1 | too_large (9.0 vs [4.5, 7.5]) | 0.80 (default) | 0.76 (c0.9) | ok 4.8 | ok [size flag] |
| food_lime_01 | lime | 6.0x6.1x7.5 | 137 | closed_after_weld/1 | too_large (7.5 vs [4.0, 5.5]) | 0.80 (default) | 1.01 (c0.9) | ok 8.9 | ok [size flag] |
| food_lychee_01 | lychee | 4.1x4.2x5.1 | 37 | closed_after_fill/1 | too_large (5.1 vs [2.5, 3.5]) | 0.80 (default) | 0.65 (c0.2) | ok 9.3 | ok [size flag] |
| food_pears_asian_01 | pear | 12.6x16.7x7.1 | 221 | closed_after_weld/5 | too_large (16.7 vs [7.0, 11.0]) | 0.80 (default) | 0.65 (c0.9) | ok 7.1 | REJECT: 5 bodies in one mesh (cluster) |
| food_pomegranate_01 | pomegranate | 11.4x11.5x11.5 | 745 | closed_after_weld/1 | plausible (11.5 vs [8.0, 12.0]) | 0.80 (default) | 0.38 (c0.9) | ok 4.3 | ok |
| hamburger_buns | bread roll | 39.7x11.4x6.3 | 1096 | closed_after_weld/3 | too_large (39.7 vs [5.0, 12.0]) | 0.80 (default) | 0.43 (c0.7) | ok 6.5 | REJECT: 3 bodies in one mesh (cluster); size implausible: 39.7 cm vs [5.0, 12.0] (x3.31 of the upper bound) |
| lemon | lemon | 6.9x6.8x9.5 | 223 | closed_after_weld/1 | too_large (9.5 vs [5.5, 8.0]) | 0.80 (default) | 0.76 (c0.9) | ok 5.1 | ok [size flag] |
| long_life_food | long life food | - | - | - | - | - | - | - | REJECT: packaged goods (cartons, tins), not food |
| russian_food_cans_01 | russian food cans 01 | - | - | - | - | - | - | - | REJECT: packaged goods (cans), not food |
| strawberry_chocolate_cake | whole cake | 24.4x24.0x7.9 | 2140 | closed_after_weld/1 | plausible (24.4 vs [16.0, 26.0]) | 0.80 (default) | 0.41 (c0.7) | ok 6.8 | ok |
| sweet_potato | sweet potato | 5.8x6.1x10.0 | 184 | closed_after_weld/1 | plausible (10.0 vs [8.0, 16.0]) | 0.80 (default) | 0.84 (c0.9) | ok 3.9 | ok |
| wooden_cutting_board | wooden cutting board | - | - | - | - | - | - | - | REJECT: a board (clutter), not food |
| yellow_onion | onion | 7.2x6.9x8.6 | 169 | closed_after_weld/1 | plausible (8.6 vs [5.0, 11.0]) | 0.80 (default) | 0.68 (c0.9) | ok 1.2 | ok |

#### Dishes (rim = inner edge of the crest, per azimuth ray; mm)

| id | kind | outer Ø | rim inner Ø [min,max] | depth | height | capacity mL | rotational symmetry | interior clean | container fit rms/max mm | placement test (6 seeds, mean pieces placed of picked) | status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| polyhaven_brass_goblets | - | - | - | - | - | - | - | - | - | - | REJECT: goblets (cups) |
| polyhaven_brass_pan_01 | - | - | - | - | - | - | - | - | - | - | REJECT: cooking pan with a handle |
| polyhaven_brass_pot_02 | - | - | - | - | - | - | - | - | - | - | REJECT: pot |
| polyhaven_brass_vase_04 | - | - | - | - | - | - | - | - | - | - | REJECT: vase |
| polyhaven_carved_wooden_plate | plate | 270.3 | 228.6 [188.0, 256.0] | 29.2 | 38.1 | 558.0 | C2 (p95 6.1 / C4 6.5 / C2 1.94 mm) | yes (closed_after_weld, cov 1.0) | 1.25 / 3.59 | 3.8 of 3.8; open foods 2.5 of 2.5 | ok |
| polyhaven_ceramic_pot | - | - | - | - | - | - | - | - | - | - | REJECT: 65 cm storage pot |
| polyhaven_jug_01 | - | - | - | - | - | - | - | - | - | - | REJECT: jug |
| polyhaven_pot_enamel_01 | - | - | - | - | - | - | - | - | - | - | REJECT: enamel cooking pot |
| polyhaven_tea_set_01 | - | - | - | - | - | - | - | - | - | - | REJECT: tea set, 10 separate pieces in one mesh |
| polyhaven_wine_bottles_01 | - | - | - | - | - | - | - | - | - | - | REJECT: wine bottles |
| polyhaven_wooden_bowl_01 | bowl | 311.1 | 250.5 [206.0, 300.0] | 52.9 | 93.7 | 1372.0 | none (p95 20.08 / C4 17.24 / C2 18.79 mm) | yes (closed_after_weld, cov 1.0) | 0.94 / 1.62 | 5.0 of 5.0; open foods 1.0 of 1.0 | ok |
| polyhaven_wooden_bowl_02 | bowl | 127.6 | 117.9 [112.0, 122.0] | 48.4 | 73.1 | 399.0 | C2 (p95 9.71 / C4 10.51 / C2 1.21 mm) | yes (closed_after_weld, cov 1.0) | 0.47 / 0.85 | 1.5 of 1.5; open foods 1.0 of 1.0 | ok |
| polyhaven_wooden_spoon | - | - | - | - | - | - | - | - | - | - | REJECT: cutlery |
| gso_Cole_Hardware_Bowl_Scirocco_YellowBlue | bowl | 114.2 | 107.2 [104.0, 110.0] | 48.0 | 61.9 | 292.0 | continuous (p95 1.02 / C4 0.98 / C2 0.81 mm) | yes (closed_after_weld, cov 1.0) | 0.77 / 1.33 | 1.2 of 1.2; open foods 1.0 of 1.0 | ok |
| gso_Cole_Hardware_Deep_Bowl_Good_Earth_1075 | bowl | 284.0 | 263.6 [260.0, 268.0] | 119.6 | 131.8 | 4236.0 | approx_continuous (p95 2.72 / C4 2.23 / C2 2.77 mm) | NO (closed_after_sliver_removal, cov 0.9935) | 2.42 / 7.27 | - | REJECT: interior not clean (coverage 0.9935, open edge 0.0 mm, up-normals 1.0) |
| gso_Footed_Bowl_Sand | bowl | 161.2 | 154.8 [152.0, 158.0] | 103.6 | 108.8 | 1343.0 | continuous (p95 1.31 / C4 1.1 / C2 1.33 mm) | yes (closed_after_weld, cov 0.9989) | 8.13 / 12.42 | - | REJECT: container fit rms 8.13 mm (profile not well described by the generator's dish model) |
| gso_Now_Designs_Bowl_Akita_Black | bowl | 159.3 | 151.9 [148.0, 154.0] | 62.9 | 75.2 | 703.0 | continuous (p95 1.36 / C4 1.25 / C2 1.36 mm) | yes (closed_after_weld, cov 1.0) | 1.64 / 4.13 | 1.7 of 1.7; open foods 1.0 of 1.0 | ok |
| gso_Room_Essentials_Bowl_Turquiose | bowl | 157.1 | 148.1 [144.0, 150.0] | 71.7 | 82.6 | 814.0 | continuous (p95 1.29 / C4 1.1 / C2 1.31 mm) | yes (closed_after_weld, cov 1.0) | 3.05 / 5.64 | 1.7 of 1.7; open foods 1.0 of 1.0 | ok |
| gso_Threshold_Bead_Cereal_Bowl_White | bowl | 168.0 | 159.7 [156.0, 162.0] | 59.5 | 70.7 | 895.0 | approx_continuous (p95 1.64 / C4 1.66 / C2 1.4 mm) | yes (closed_after_weld, cov 1.0) | 2.61 / 9.6 | 3.0 of 3.0; open foods 1.0 of 1.0 | ok |
| gso_Threshold_Porcelain_Serving_Bowl_Coupe_White | bowl | 208.8 | 199.4 [194.0, 202.0] | 56.4 | 68.9 | 1348.0 | continuous (p95 1.26 / C4 1.05 / C2 1.29 mm) | yes (closed_after_weld, cov 1.0) | 1.26 / 4.56 | 4.3 of 4.3; open foods 1.0 of 1.0 | ok |
| gso_Room_Essentials_Salad_Plate_Turquoise | plate | 221.9 | 208.9 [206.0, 212.0] | 16.9 | 28.4 | 414.0 | approx_continuous (p95 2.21 / C4 1.7 / C2 2.28 mm) | yes (closed_after_weld, cov 1.0) | 0.93 / 1.25 | 3.7 of 3.7; open foods 3.0 of 3.0 | ok |
| gso_Threshold_Bistro_Ceramic_Dinner_Plate_Ruby_Ring | plate | 274.2 | 261.2 [260.0, 264.0] | 21.2 | 33.3 | 791.0 | approx_continuous (p95 3.7 / C4 2.76 / C2 3.82 mm) | yes (closed_after_sliver_removal, cov 1.0) | 1.42 / 2.47 | 5.2 of 5.2; open foods 3.8 of 3.8 | ok |
| gso_Threshold_Dinner_Plate_Square_Rim_White_Porcelain | plate | 272.3 | 290.8 [254.0, 364.0] | 27.3 | 38.9 | 1224.0 | C4 (p95 33.6 / C4 2.33 / C2 3.16 mm) | yes (closed_after_sliver_removal, cov 1.0) | 0.69 / 1.74 | 5.5 of 5.5; open foods 3.8 of 3.8 | ok |
| gso_Threshold_Salad_Plate_Square_Rim_Porcelain | plate | 212.2 | 226.6 [196.0, 278.0] | 22.7 | 34.3 | 596.0 | C4 (p95 26.21 / C4 1.9 / C2 2.02 mm) | yes (closed_after_weld, cov 1.0) | 0.87 / 1.77 | 4.7 of 4.7; open foods 3.2 of 3.2 | ok |

#### HDRIs and tabletop textures

HDRIs accepted 31 of 31; textures accepted 43 of 46.

| kind | id | status |
|---|---|---|
| table | table_polyhaven_surface_stretch_poplin | REJECT: preview: neon lime-green cloth, not a plausible tabletop colour |
| table | table_polyhaven_surface_painted_concrete | REJECT: preview: green peeling paint |
| table | table_ambientcg_Fabric030 | REJECT: preview: dark carpet pile, not a tabletop |

Textures with a default (unverified) tile size: table_ambientcg_Wood099, table_ambientcg_Wood097, table_ambientcg_Marble006, table_ambientcg_Marble012, table_ambientcg_Fabric030, table_ambientcg_Concrete034, table_ambientcg_Plaster003, table_ambientcg_Wood051


Notes on the tables. Whole-produce foods (`serve: whole_produce`: apple, pomegranate, onion, lemon, lime, kiwi, lychee, avocado) are served only in fruit meals by the generator's own rule; the whole cakes are `platter`.
Six foods (lime, lemon, kiwi, lychee, croissant, avocado) are 19-45 % above the upper end of the MetaFood3D-based `asset_qa` size ranges: flagged `[size flag]` and kept at the published scale (large-end real items, not unit errors).
Open foods rejected: bananas (5-banana bunch), pears (5 pears in one mesh), hamburger buns (3 buns, 40 cm), ginger (57 cm), cans / cartons / cutting board (not food).
Texture mean colour and the render-based hue check are in the index (`texture`, `colour_check`).

### Dishes: symmetry and what they are good for
`rot_symmetric` = geometry symmetric about the vertical axis to a p95 surface distance of 1.5 mm (`continuous`) or 4 mm (`approx_continuous`: scan seams / bead patterns; the open shells of the two Threshold plates and the Ruby Ring plate
fall here or at C4), measured by rotating 200k surface samples by 5 odd angles about the axis found by a small search, and comparing with the original samples (sampling floor about 0.7 mm). Printed patterns
(the Akita bowl's black-and-white print, the Ruby Ring stripes, the carved plate's relief) break symmetry in appearance but not necessarily in geometry; the class is geometry only.
- Rotationally symmetric (usable where a dish-surface study assumes it): Scirocco yellow/blue bowl, Akita bowl, Turquoise bowl, Coupe serving bowl (continuous), Bead cereal bowl, Turquoise salad plate, Ruby Ring plate (approx_continuous).
- Not symmetric, useful as robustness tests: the two Threshold square-rim plates (C4: 4-fold only), Poly Haven carved wooden plate (C2: oval with carved relief), wooden_bowl_02 (C2, boat-shaped gourd bowl),
  wooden_bowl_01 (none: a natural-edge burl bowl with a knob).
- Interior check (`interior_clean`: sample coverage of the well >= 99.5 %, no open mesh edge on the inner surface, top-surface normals up): all accepted dishes pass. Good_Earth bowl failed on coverage (99.35 %; the mesh is also open; the generator excludes it as garish anyway),
  Footed_Bowl_Sand (a stemmed bowl) was rejected because the generator's bowl model fits its profile with 8.1 mm rms.
- `container_fit` is a `geometry.Container` fitted to each measured profile (bowl: floor + (H-floor)(r/R)^q; plate: flat well + smoothstep), with rms / max error in mm; `spec_hard` uses it for placement radii and the off-dish check, as it does for the procedural dish.
- Placement: the existing `mesh_place.pick_items / place_best` was run on every dish's fitted container (6 seeds): with 6 generic scan-like pieces (2-6 cm) every accepted dish placed everything it picked (column 11, mean pieces placed of picked);
  with the open foods alone every bowl gets exactly one piece (the lychee: every other open food is bigger than a bowl floor) and the plates get 2.5-3.8 pieces on average.

### End-to-end (private code copy, CPU, `scripts/bouchet/openassets_e2e.sbatch`; logs `$S/openassets/logs/e2e_*.log`)
- **A1**, mesh-only, `--mesh-real-dish-p 1`, `--physics bullet`, base pool = the MetaFood3D watertight pool (read-only `$P/mf3dplate/assets_mf3d.jsonl`) + all open pools, 8 scenes, spec + settle only: all 8 scenes produced specs
  (`e2e_A1_35535256.log`); scanned dishes were used in 6 of them (carved wooden plate, Bead cereal bowl, wooden_bowl_01, wooden_bowl_02, Salad Square plate, Coupe bowl; the other 2 are cafeteria-style scenes, which keep a procedural dish by the generator's rule).
  The open sweet potato was served on the carved plate with the MetaFood3D tomato slice and strawberry (spec: `polyhaven_sweet_potato`, `mass_source: density`, 181.7 g, volume scaled with the serving scale). The first attempt with open foods only (no base pool) put one kind or nothing on the dishes and failed the single-kind QC, see section 1.
- **A2**, default hard preset with the pools added, 6 scenes, settle only: ran without error (the default preset does not write `spec.json` in settle-only mode, so the specs were not inspected).
- **B**, two full CPU renders (`--views 4 --res-scale 0.4 --spp 16 --noise-profile iphone_v2`, `--hdri-pool polyhaven --table-pool polyhaven,ambientcg`, 31 HDRIs and 46 textures offered): s000000 = Poly Haven carved wooden plate with 3 items (241 s), s000001 = GSO Bead cereal bowl with 4 items (92 s);
  `gt.json` carries `container.source` (`polyhaven` / `gso`) and `licence`. I looked at an RGB frame of each: the real dish is centred on an open tabletop texture, the food rests in the dish, shadows and the clutter plate are plausible. The texture list had 46 entries (not 43) because that job read the index while an ingest job was rewriting it;
  `eval/openassets_ingest.py` now writes the index atomically.
- Not run: MPM with scanned dishes (CUDA only), production-resolution renders, anything on GPU. No GPU job was submitted.

## 4. Foodkit / VolE (`$S/realval/foodkit/`)

Archive: 41,232 files (21 `locations.txt`, 41,211 PNG), 9.43 GB uncompressed. `unzip` refused it ("invalid zip file with overlapped components (possible zip bomb)"), so `eval/openassets_unzip.py` checked it first with Python's
`zipfile` (`zip_check.json`: 41,232 entries, total ratio 1.004, no shared header offsets, no overlapping spans, no unsafe names; worst single entry 20.2:1, a mask PNG) and extracted every member with a hard cap of its declared size into `extracted/`
(nothing executed). Full per-scene inventory (image count and size, poses, intrinsics, masks, ground truth): `$S/realval/foodkit/INVENTORY.md` (copy: `results/openassets/foodkit/INVENTORY.md`), machine-readable `inventory.json`.

Summary of the inventory:
- 21 items, each `images/<N>.png` (portrait 720x960, 8-bit RGB, 715-1,209 frames; counts equal the paper's Table II for all 21), `masks_omvs/<N>.mask.png` (`masks/` for napolitanas; 8-bit, values 0 / 255, foreground 0.8-5.7 % of the frame in the sampled masks) and `locations.txt`.
- **Poses**: `<N>.png<TAB>x<TAB>y<TAB>z`, the camera optical centre only. No rotation, no intrinsics, no timestamps, no depth, no readme, no ground-truth file in the archive. Units / axes are not documented; the numbers (orbit radius 25-42 units, 0.4-1.0 units between frames)
  indicate centimetres with an arbitrary origin (unverified). Some frames have no position (aguacate 50, lemon 80, pear 43, capsicum 75, panettone 50 images), apple has 2 positions without an image, napolitanas 1 image without a mask.
- **Ground truth** is only in the paper (arXiv 2505.10205, Table I; the paper is CC BY-NC-ND 4.0, only the 21 numbers are used, with source): volume by water displacement (mean of 5, +-5 mL), mass by scale (no stated uncertainty; 18 of 21 values are multiples of 25 g).
  Their attachment to the right folder is checked by the image counts of Table II.
- Depth: none (as expected). A depth-free volume check needs SfM for orientation and intrinsics, with the supplied camera centres used for metric scale (units to be confirmed first), then a masked reconstruction and mesh volume against Table I; not built. The depth-carving pipeline cannot run on this data.
- A bulk-density check needs only Table I and the project's tables (below).

### Measured density vs the project's table by name (CPU job `openassets_foodkit_inv.sbatch`)
`measured` = Table I mass / volume. `generator table` = `synth.density.density_for(name)` (names without a row get its 0.8 default). `real-meal table` = `foodscan.density_table.lookup(name)` (confidence in brackets; `any` = no kind passed, `solid` / `pieces` gave the same value except for baguette / panettone).
The name is my choice of what a naming stage would say (durum -> wrap, paxoco / napolitanas / chocolate bomb -> pastry, yellow_cane -> beer): the weak link for the foreign items.

| item | name used | mass g | volume mL | measured g/mL | plausible | generator table | real-meal table (conf) |
|---|---|---|---|---|---|---|---|
| apple | apple | 150 | 175 | 0.857 | yes | 0.8 | 0.461 (0.9) |
| orange | orange | 250 | 200 | 1.25 | yes | 0.8 | 0.761 (0.9) |
| aguacate | avocado | 125 | 85 | 1.471 | NO | 0.8 | 0.634 (1.0) |
| lemon | lemon | 22.5 | 140 | 0.161 | NO | 0.8 | 0.761 (0.9) |
| donut | doughnut | 175 | 245 | 0.714 | yes | 0.8 | 0.433 (0.9) |
| durum | wrap | 200 | 200 | 1.0 | yes | 0.8 | 0.5 (0.9) |
| pear | pear | 250 | 170 | 1.471 | NO | 0.8 | 0.651 (0.9) |
| chocolate_cake | chocolate cake | 175 | 195 | 0.897 | yes | 0.8 | 0.415 (0.9) |
| chocolate_croissant | croissant | 150 | 275 | 0.545 | yes | 0.8 | 0.25 (1.0) |
| samosa | samosa | 150 | 145 | 1.034 | yes | 0.8 | 0.433 (0.9) |
| apple_pie | apple pie | 100 | 135 | 0.741 | yes | 0.8 | 0.79 (0.9) |
| chocolate_bomb | pastry | 90 | 200 | 0.45 | yes | 0.8 | 0.25 (0.9) |
| empanadilla | empanada | 110 | 95 | 1.158 | yes | 0.8 | 0.8 (0.9) |
| falafel | falafel | 75 | 48 | 1.562 | NO | 0.95 | 0.8 (0.9) |
| french_bread | baguette | 75 | 163 | 0.46 | yes | 0.8 | 0.651 (0.2) |
| paxoco_mini | pastry | 75 | 150 | 0.5 | yes | 0.8 | 0.25 (0.9) |
| napolitanas | pastry | 175 | 233 | 0.751 | yes | 0.8 | 0.25 (0.9) |
| capsicum | bell pepper | 250 | 320 | 0.781 | yes | 0.55 | 0.63 (0.9) |
| mini_chocolate_panettone | panettone | 150 | 293 | 0.512 | yes | 0.8 | 0.651 (0.2) |
| banana | banana | 250 | 150 | 1.667 | NO | 0.8 | 0.634 (0.9) |
| yellow_cane | beer | 375 | 350 | 1.071 | yes | 0.8 | 1.006 (0.9) |

Summary (`density_summary.json`; ratio = table / measured, 1.0 = agreement; bootstrap over the items, 95 % interval of the median):
```
{
 "n_items": 21,
 "n_plausible_measured": 16,
 "excluded": [
  "aguacate",
  "lemon",
  "pear",
  "falafel",
  "banana"
 ],
 "median_ratio_synth_over_measured": [
  0.999,
  [
   0.774,
   1.468
  ]
 ],
 "median_ratio_foodscan_any_over_measured": [
  0.581,
  [
   0.5,
   0.807
  ]
 ],
 "median_ratio_foodscan_solid_over_measured": [
  0.581,
  [
   0.5,
   0.807
  ]
 ],
 "median_abs_pct_err_foodscan_any": 43.0,
 "median_abs_pct_err_synth": 27.4,
 "note": "items are the units (21 whole items = 21 scenes); bootstrap over items (4000 resamples, seed 0), percentile 95 % interval of the median ratio"
}
```

Reading it: five rows have an implausible measured density (< 0.3 or > 1.3 g/mL: lemon 22.5 g for 140 mL, banana / pear / avocado above 1.4, falafel 1.56) and are excluded from the summary; the lemon (22.5 g) is almost certainly a typo in Table I (a 140 mL lemon weighs about 100-140 g),
the others point to peel / cavities or mass rounding. Do not use those rows as density truth without the published article (not read: the Sci Rep page is behind a login redirect). On the 16 usable items the generator table (which is mostly the 0.8 default) agrees with the measured median (ratio about 1.0)
but errs by a median 27 % per item; the real-meal bulk table under-predicts whole solid items by about 40 % (median ratio 0.58), as expected for a table of as-served / envelope densities of pieces and piles applied to single whole items. This is a real check of the density stage, not of any volume method;
it is 16 items, one scene each, mass quantised to 25 g, names chosen by hand.

## 5. Gated sources: what Nate must do (no action taken)

- **MetaFood3D v2** (743 objects; the project holds the 299-object sheet): request through the form on the Purdue page; licence CC BY-NC 4.0. After the download, the existing `python -m synth.assets --metafood3d <root>` path indexes it (it joins the nutrition xlsx).
- **Madima23** (Hugging Face `lubnaa25/Madima23`, manual gate "auto", card says Apache-2.0 while the brief says CC BY-NC 4.0: **check the licence on the page after login**; 20 meals, iPhone 14 Pro LiDAR, per-item volumes in an xlsx): log in on Hugging Face, accept the gate, create a read token, then `huggingface-cli download lubnaa25/Madima23 --repo-type dataset --local-dir $S/realval/madima23`.
  The survey (`results/DATASETS_SURVEY.md` 2.1) estimates 1-2 days to write a converter; the folders `40` / `60` are assumed to be centimetres (unverified).
- **OmniObject3D** textured scans (OpenXLab login, CC BY 4.0, about 85-88 food categories; category list, metric scale and licence are unverified in the survey): after downloading `raw_scans`, make a directory holding only the food category folders
  (the ingest indexes everything under its root): `mkdir food_only && for c in <food categories>; do ln -s $RAW/$c food_only/$c; done`, then
  `cd pipeline && python -m synth.assets --out ../data/synth/assets_omni.jsonl --omni <food_only>` (layout `ROOT/<category>/<object>/*.obj`; `assets.index_mesh_dir(units="auto")`).
  **Scale check before use**: with no reference volume, `units=auto` guesses millimetres when the largest extent exceeds 1.0 and metres otherwise; so for each category take the median of the largest extent of `extent_m` in the written index and compare it with `assets_open.size_check(category, extent_m)`
  (the `asset_qa` plausible ranges): a category whose median is off by about x10 or x100 is a unit error (cm or mm scans); rescale by that factor in a per-category units table (not a silent global rule), then run the same filters as here (`openassets_ingest`'s `food_record` logic: weld / closure, bodies, colour, CoACD).
  Weighted mass does not exist: mass would be `density_table` as for the Poly Haven foods.

## 6. Not verified / open

- Foodkit units, axes and the ground-truth numbers beyond the arXiv v1 table (published Sci Rep version not read); the lemon mass.
- ambientCG tile size (API gives none: default 1 m, flagged `tile_m_source: default`); Poly Haven textures use the published `dimensions`.
- GSO per-model licence pages in the Fuel web app (read through the API instead); GSO "Bowl" (zip 404).
- Poly Haven food models are not densified: `size_flag` assets are kept at published scale.
- The open pools were exercised through the generator on CPU only up to specs and one low-res render, not at production settings; MPM (GPU) with scanned dishes was not run, only Bullet.
- Whether the open foods help any model: not tested.
