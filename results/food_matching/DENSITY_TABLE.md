# Measured-density rows (matching level L1d): result NOT ADOPTED, opt-in

Pre-registration: `DENSITY_PREREG.md` (before any L1d number). Code: `pipeline/eval/density_fao_build.py` (builder, curated mapping), `pipeline/foodscan/density_table.py` (`DensityTable(ext=...)`), `matching.py` level `L1d` (= L1 + the extension). Data: `data/density/bulk_density_fao.csv` (15 rows), `data/density/fao/fao_infoods_density_v2_values.csv` (the 534 numeric entries of the FAO file, extracted unchanged). Tables: `density_l1d_tune.md`, `density_l1d_test.md`. Opt in with `SETTINGS["matching"] = "L1d"`.

## Source and provenance

FAO/INFOODS Density Database v2.0, one public xlsx downloaded from fao.org (sha256 329caaec...54227); nothing from the project was sent anywhere. The file holds 534 entries with a density (the "638 foods" of the catalogue includes headings); sources inside it are USDA beverage specific gravity, FNDDS 4.1, S&W (Stumbo and Weiss 2011), a Kenyan child-nutrition project, Danish tables, ASI bulk-density chart, and R. Charrondiere's own measurements. Each new row's `basis` column lists the FAO entries, their values and their sub-source, and `is_estimate = 0`. The planned fallback (USDA FNDDS portion weights, grams per cup / 236.6 mL) is not in the repo (`data/fndds/` holds per-100 g nutrients only) and fetching it was out of scope (one public file only).

Convention (kept consistent with the existing table): `bulk` is as-spooned / as-served mass per volume incl. air, which the pipeline multiplies by the ENVELOPE volume for kinds pile / pieces / puree / liquid; `solid` rows hold intact-muscle density and carry `BULK_KIND_SCALE` 0.87; `single` and `topping` use the material column. I did NOT add pork, ribs, or other bone-in meats from FAO ("Pork, medium, with bone, raw 0.93" is bulk of cut pieces; putting it in a `solid` row would double-count the 0.87 scale), and did NOT use "Donut mix 0.64", "Cake mix", flours-as-products (dry mixes are not the baked item). Liquid and puree rows set material = bulk (void-free fluid; the topping rule reads the material column for dressings).

## Rows

| new row (kind) | bulk g/mL | FAO entries (median) | names it now takes | was |
|---|---|---|---|---|
| beer (liquid) | 1.007 | beer regular / light / pilsner | beer, lager, ale, IPA, light / stout / wheat beer | vinegar 1.006 |
| wine (liquid) | 0.993 | table wine all / red / white | wine, white wine, red wine | vinegar |
| spirits (liquid) | 0.939 | spirits 45 % | whiskey, vodka, rum, gin, tequila | vinegar |
| iced tea (liquid) | 1.034 | 3 USDA ready-to-drink teas | iced tea | orange juice 1.048 |
| milkshake (liquid) | 1.000 | milk shake, fruit and other | milkshake(s), smoothie(s) | ice cream 0.56 (frozen) / milk |
| salad dressing (puree) | 1.100 | salad dressing | salad / ranch / caesar dressing | mayonnaise 0.93 |
| jam (puree) | 1.333 | jam, jelly, jam sweetened | jam(s), jelly, preserves, marmalade | honey syrup 1.433 |
| stew (liquid) | 1.050 | 5 meat stews | stew(s), beef stew, goulash | soup 1.019 / cornbread |
| rice dish (pile) | 0.740 | rice + meat / + vegetable / + beans | paella, jambalaya, pilaf | lasagna 0.955 / barley 0.664 |
| filled pasta (pile) | 1.038 | cheese tortellini, canned mini ravioli | ravioli, tortellini | lasagna 0.955 |
| casserole (pile) | 0.942 | 6 casseroles incl. lasagna 1.042 | casserole, moussaka, eggplant parmesan, hash brown casserole | lasagna 0.955 |
| biscuit (pieces) | 0.470 | biscuits 0.41-0.53 | biscuit(s) | muffin 0.40 |
| bread roll (pieces) | 0.180 | bread, roll, soft | roll(s), bun(s), dinner / hamburger / hot dog bun, sweet roll | cornbread 0.433 |
| cornmeal (pile) | 0.640 | corn/maize meal | cornmeal | flour 0.528 |
| bread crumbs (pile) | 0.450 | breadcrumbs | bread crumbs | flour |

Cross-check of existing rows against FAO (no change made): cornbread 0.433 = S&W 0.433; ice cream 0.56 = 0.554-0.561; spaghetti cooked 0.524 vs pasta boiled 0.55-0.59; white rice cooked 0.668 vs rice boiled 0.73; carrots raw chopped 0.541 vs 0.54; boiled egg chopped 0.575 vs 0.60; corn flakes 0.118 vs 0.10-0.12; potato chips 0.144 vs 0.09-0.12. The existing USDA-cup table is consistent with FAO where they overlap.

## Coverage before and after (names, unique)

| universe | names | D1 proxy synonym, L1 | D1 under L1d | names on a measured row |
|---|---|---|---|---|
| MF3D oracle | 101 | 33 | 32 | 2 |
| MF3D VLM | 153 | 34 | 32 | 4 |
| Nutrition5k ingredients | 551 | 285 | 267 | 31 |

The FAO file is mostly raw commodities, beverages, flours and Kenyan dishes; it has NO entry for the foods that dominate the audit's D1 class (corn dog, taco, falafel, gyoza, pancake, waffle, french toast, doughnut, mango, papaya, pudding, hot dog, sandwich, pork chop, meatloaf). Those stay on their proxy rows (still burrito / cornbread / peaches). The proxy-density problem is therefore mostly NOT fixed by this table; only 15 of 285 N5k and 2-4 MF3D names move to a measured row.

## Result (TUNE then TEST once; L1d vs L1; paired category bootstrap, difference of medians, negative = better)

TEST, VLM names (deployed): density APE median 15.3 -> 16.4, **+1.2 [+0.0, +3.8]** (worse, CI includes 0); oracle names +1.3 [+0.0, +3.2]; alias-shaped categories removed: +1.1 [+0.0, +8.2] (VLM), +1.2 [+0.0, +9.5] (oracle). Downstream TEST mass APE median 19.6 -> 20.3 (+0.76 [+0.00, +5.71]), mean 30.4 -> 31.5; kcal median 26.5 -> 26.5 (+0.00 [+0.00, +1.22]). TUNE: no change in any metric (density APE 20.1 -> 20.1, mass 20.7 -> 20.7, kcal median -0.45 [-2.91, +0.00]).

Only two TEST categories touch a new row (post-hoc): `biscuits` (3 objects; oracle density APE 8.3 / 2.6 / 0.2 -> 7.7 / 14.4 / 17.7: mixed) and `cinnamon_roll` (3 objects; 13.5 / 7.3 / 7.7 -> 52.8 / 55.4 / 55.2). The cinnamon roll result is a matching defect I introduced: the fuzzy matcher sends "cinnamon roll" to the new `bread roll` row (0.18 g/mL, a light soft roll), but a cinnamon roll is a dense glazed pastry. The L1d row set is not edited after the TEST score (TEST is spent); a fix (exclude "cinnamon roll" from the roll synonym, or leave it on the old row) would be a new pre-registered variant.

**Decision: not adopted.** Rule needed TEST density APE to improve with a CI excluding 0; it got slightly worse (CI includes 0) and downstream mass moved the wrong way (CI includes 0). `SETTINGS["matching"]` stays "L1"; L1d is opt-in.

## What this does NOT show

- Not that measured densities do not help: the effect was measured on 2 TEST categories (6 objects), one of which is a matcher mistake. The benchmark has too few affected objects for any significance.
- Not that the proxy rows are good: AUDIT.md's D1 class is unchanged for MF3D (burrito for corn dog / taco / falafel, cornbread for pancake / waffle); FAO has no value for them. Closing that needs a source with prepared-food volumes (USDA FNDDS / SR portion weights with cup or piece volumes, not downloaded here) or weighed-and-measured plates.
- Not an independent check of the new values: MF3D measurements were not used to set any value (contamination guard held: values are medians of FAO entries, written by the builder script), but the list of foods to cover came from the audit, which is built from MF3D categories and VLM names.
- Several FAO sub-sources are small, non-US or of uncertain method (Kenyan dishes, canned products, a single FNDDS 4.1 number such as the milkshake 1.0), the as-served envelope convention for a plated item is not what a lab density measures, and rows tagged liquid / puree assume the envelope equals the solid volume.
- Kind rules and the 1.28 envelope ratio were not changed; the `solid` / `single` / `topping` rows were not extended (no FAO value fits their convention, see above).
