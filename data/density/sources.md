# Sources for bulk_density.csv

Built 2026-10-16. 163 rows: 131 derived from a USDA record, 32 flagged `is_estimate=1`
(author estimates from food-engineering tables, or a USDA record for a different but
structurally similar food, marked "PROXY" in `basis`).

## Primary: USDA FoodData Central, SR Legacy (April 2018 release)

`https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip`,
file `food_portion.csv` (household-measure gram weights). For every row marked
"SR Legacy fdc_id N ... portion '...'" in `basis`:

    bulk_density_g_ml = gram_weight / (amount * 236.588 mL)      # 1 US cup = 236.588 mL

The fdc_id, record description and modifier (e.g. "cup, shredded", "cup spaghetti not packed")
are in the `basis` column, so each value can be looked up at
`https://fdc.nal.usda.gov/fdc-app.html#/food-details/<fdc_id>/portions`.
The USDA cup weights are for foods measured *in a cup* (spooned, not tamped unless the modifier says
"packed"). That is a reasonable stand-in for a pile on a plate, not an exact one: a heaped plate
can be 10-25 % denser (packing) or looser (tossed salad) than a measuring cup.

## Secondary (material density, estimates)

- Rahman, M.S. (2009) *Food Properties Handbook*, 2nd ed., CRC Press: true (material) densities
  of muscle foods, fish, cheese, eggs, chocolate, starch and sugar solids.
- Choi, Y. and Okos, M.R. (1986) "Effects of temperature and composition on the thermal properties
  of foods", in *Food Engineering and Process Applications*: composition-based density model
  (butter 0.91, oils 0.915, water 1.0, starch 1.5, protein 1.33, fat 0.92, ash 2.4).
- Katz, E.E. and Labuza, T.P. (1981) J Food Sci 46:403: densities of meat/fish/dairy.
- FAO/INFOODS Density Database v2.0 (638 foods; `https://openknowledge.fao.org/handle/20.500.14283/ap805e`):
  used only to confirm beverage and liquid-food ranges (0.98-1.05 g/mL). Its Excel table was not
  downloaded here, so no row cites a specific INFOODS record.

## Known weak points

- Bakery items (bread, bagel, croissant, muffin, cake, pizza, pita, cornbread group), french fries,
  bacon, sushi, burrito, composite dishes: author estimates; no cup/volume record exists.
- Whole-piece rows (steak, chicken piece, fish fillet, cheese block, boiled egg) are material
  densities of the muscle/curd, 1.03-1.07: right when the piece is intact, too high for breaded
  or fried items (0.8-0.9).
- PROXY rows: `ground beef cooked` and `beef diced cooked` use diced cooked pork (cup 135 g);
  `sour cream` uses cream-cheese spread (240 g/cup); `soup broth based`, `cream soup`, `shrimp`
  (canned), `lasagna` (vegetable lasagna).
- SR portion amounts occasionally disagree with intuition (e.g. rich vanilla ice cream cup = 107 g);
  `ice cream` was therefore taken from the 1/2-cup 66 g records. `butter` SR cup (227 g) is the
  8-oz convention; true density 0.91 is used.

## density_v2 edits (2026-11-10): lookup and value fixes, all from independent sources

Chosen on the MF3D *dev* categories only (alphabetical even half; see results/metafood3d/e2e/runs/density_v2/README.md); no MF3D-measured density is
stored as a table value.

- FAO/INFOODS Density Database v2.0 (2012; Excel table, sheet "Density DB", `https://openknowledge.fao.org/handle/20.500.14283/ap805e`), values originate from
  Stumbo, P.J. and Weiss, R. (2011) "Using database values to determine food density", J Food Compos Anal, doi 10.1016/j.jfca.2011.04.008:
  - `cornbread` 0.50 -> 0.433 ("Bread, cornbread", 0.433 g/mL; stays the proxy row of the baked / fried-batter bakery group in its synonyms),
  - `cake` 0.50 -> 0.415 ("Cake", 0.415 g/mL),
  - new `nachos` 0.60 ("Mexican casserole w/beef, beans, cheese, chips", 0.6 g/mL; nachos is a composite dish and was a synonym of bare tortilla chips, 0.11),
  - new `pasta mixed dish` 0.675 ("Beef, noodles and vegetables (no sauce)" 0.675; "Beef and noodles (no sauce)" 0.65); it was a synonym of plain cooked spaghetti (0.524).
- USDA SR Legacy 2018-04, `food_portion.csv`, same cup rule as above: new `cabbage cooked` 0.634 (fdc_id 169976, "Cabbage, cooked, boiled, drained, without salt",
  0.5 cup shredded = 75 g). Bare "cabbage" / "red cabbage" / "napa cabbage" now map to this cooked row (a plated cabbage is cooked far more often than raw);
  the raw leaf row (`cabbage shredded`, 0.296) keeps "raw cabbage", "shredded cabbage", "coleslaw cabbage".
- Synonyms only (no value change): `tomato chopped` += tomato slice(s); `macaroni and cheese` += mac; `burrito` (wrapped / stuffed-dough class) += gyoza, potsticker,
  wonton, pierogi; `steak beef` += pork rib(s), spare ribs; `cornbread` += corn stick(s), corn muffin.
- Tried and NOT shipped: dev-fitted per-kind scale on BULK_KIND_SCALE (pile 1.27, pieces 0.96): the dev/held-out ratios disagree (pile 1.28 vs 1.03, pieces 0.98 vs 1.14), held-out medians gain 0.3 points but means worsen by 2 to 4 points.

## mass_budget edits (2026-11-11): rows for foods that resolved to an unrelated row

Motivation: results/error_budget/MASS_BUDGET.md (per-category table bias at oracle name and volume). The categories were found by
inspecting MF3D objects, so they are "chosen on looking at the benchmark"; the VALUES below are all from independent sources and none
is an MF3D measurement. Synonyms were moved from the old row to the new row (they are not duplicated).

- FSANZ AUSNUT 2023 "Food measures" (`https://www.foodstandards.gov.au/sites/default/files/2025-08/AUSNUT%202023%20-%20Food%20measures.xlsx`,
  sheet "AUSNUT 2023", rows with Descriptor 1 = "density", g/mL; downloaded 2026-11-11; also tabulated on
  `https://www.foodstandards.gov.au/science-data/food-composition-databases/ausnut/foodnutrient/cake`). Many AUSNUT densities are one value per
  food class (all pies 0.79, all sandwiches 0.60, steak "1.2"): rows built from class values are flagged `is_estimate=1`.
  - `brownie` 0.74 (13304001 Brownie, commercial; 13304002 homemade). Was a synonym of `cake` (0.415).
  - `banana bread` 0.61 ("Banana bread, without icing or nuts"). Takes quickbread / quick bread / zucchini bread / pound cake / loaf cake from `muffin` (0.40).
  - `pie` 0.79 (13402006 apple pie homemade, 13405011 meat pie commercial; class value) and `quiche` 0.74 (13404003, class value). Were synonyms of `cornbread` (0.433).
  - `fish cake` 1.00 (15502007 Fish patty or cake, purchased frozen, cooked; 15502010 salmon patty; class value). Takes crab cake from a fuzzy head-noun match to `cake`.
  - `quesadilla` 0.60: PROXY, 13503006 "Sandwich or roll, cheese, toasted" (no quesadilla record exists). Was a synonym of `cornbread`.
- USDA SR Legacy 2018-04 `food_portion.csv`, same cup rule as above: `hash brown` 0.614 = mean of fdc_id 167605 (130 g/cup, 0.549), 170044 (150 g/cup, 0.634),
  170036 (156 g/cup, 0.659). Was a synonym of `french fries` (0.35).
- `cookie` 0.60: apparent density of baked products by CT and pycnometer, Foods 2020, 9(11):1586 (PMC7692711), Table 2: sugar cookie 0.56-0.57, shortbread 0.64-0.66 g/cm3.
  UNVERIFIED: the numbers were read from a web-search summary of that table (the PMC page could not be opened); verify before citing. Was a synonym of `chocolate` (solid bar, 1.3).
- Checked and left unchanged: `cake` (AUSNUT cakes 0.30-0.52 agree with 0.415), `muffin` (cake-style muffin 0.39 agrees with 0.40), `cornbread` 0.433.
  Not changed although AUSNUT differs: pancake / waffle (AUSNUT 0.30 / 0.33 are crepe-type values, the table keeps 0.433 from the cornbread group),
  sandwich (AUSNUT class value 0.60 vs table 0.50), meatloaf (AUSNUT 1.16 is above the muscle density, not credible), steak / ribs (AUSNUT 1.2 same problem).
- FAO/INFOODS Density Database v2.0 (6564 rows, same file as above) has no record for brownie, cookie, pancake, waffle, quiche, quesadilla, crab cake, hash brown or meatloaf;
  only "Cake" 0.415 (already used).
- Tried and NOT shipped: `BULK_KIND_SCALE["pile"]` = 1.25 (dev ratio 1.25, n=29; held-out 1.14, n=19): median mass APE improves, mean worsens on both halves.
- Rule change in `density_table.py`: `RULE_BY_KIND["leaf"]` solid -> bulk (see MASS_BUDGET.md section 5).

## Extension: bulk_density_fao.csv (matching level L1d, opt-in)

15 rows from the FAO/INFOODS Density Database v2.0 (the public xlsx; values in `fao/fao_infoods_density_v2_values.csv`), built by `pipeline/eval/density_fao_build.py`; provenance per row in its `basis` column; see `results/food_matching/DENSITY_TABLE.md`.

## Z3 multi-source files (results/mass_model/ZEROSHOT.md; built by `pipeline/eval/fndds_cup_density.py`, used only at matching levels L1z / L1dz / L1zf / L1zw)
- `fndds_cup_density.csv`: USDA FNDDS 2019-2020 household-measure portion weights (FoodData Central survey CSV release 2022-10-28, `food_portion.csv`, zip sha256 e9a10d13a975bf45087f70306fc6ce1077fe538599843f028329a8b11c37b958), volume portions only, g/mL median per food code, portion strings kept in `basis`. Built with a substring modifier exclusion (see deviation 1 in ZEROSHOT.md); `fndds_cup_density_wb.csv` is the whole-word corrected file.
- `ausnut_density.csv`: FSANZ AUSNUT 2023 "Food measures" xlsx (same URL as above), rows with Descriptor 1 = density.
