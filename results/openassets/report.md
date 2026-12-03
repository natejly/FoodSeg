### Counts (index records; accepted = `open_ok`)

| pool_kind/pool | records | accepted | rejected |
|---|---|---|---|
| asset/polyhaven_food | 19 | 12 | 7 |
| dish/gso | 11 | 9 | 2 |
| dish/polyhaven | 13 | 3 | 10 |
| hdri/polyhaven | 31 | 31 | 0 |
| table/ambientcg | 8 | 7 | 1 |
| table/polyhaven | 38 | 36 | 2 |

### Foods (Poly Haven, CC0). Scale = published scale, never rescaled; `mass_source: density_table`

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

### Dishes (rim = inner edge of the crest, per azimuth ray; mm)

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

### HDRIs and tabletop textures

HDRIs accepted 31 of 31; textures accepted 43 of 46.

| kind | id | status |
|---|---|---|
| table | table_polyhaven_surface_stretch_poplin | REJECT: preview: neon lime-green cloth, not a plausible tabletop colour |
| table | table_polyhaven_surface_painted_concrete | REJECT: preview: green peeling paint |
| table | table_ambientcg_Fabric030 | REJECT: preview: dark carpet pile, not a tabletop |

Textures with a default (unverified) tile size: table_ambientcg_Wood099, table_ambientcg_Wood097, table_ambientcg_Marble006, table_ambientcg_Marble012, table_ambientcg_Fabric030, table_ambientcg_Concrete034, table_ambientcg_Plaster003, table_ambientcg_Wood051
