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
