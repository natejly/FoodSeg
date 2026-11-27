# Mass and nutrition error budget (MetaFood3D, current default `5429157b`), and what was changed

All numbers regenerate from `pipeline/eval/mass_budget.py` (per-object rows, mass RECOMPUTED with the working-tree `density_table`; it reproduces the run's stored mass for all 299 objects with the HEAD table) and `pipeline/eval/mass_budget_report.py` (tables, paired bootstrap, 10000 resamples over objects). Outputs: `results/error_budget/mass/` (`rows_before.csv`, `rows_after.csv`, `report_*.md` incl. per-category table, `compare.md`). Cluster inputs (small, copied): `resume_mass/items_F.json` = per-item rows of `resume_final/out/{mf3d,nvc}/F/A/orbit/*.json` (no-flag `run_meal`, oracle category name + GT masks, orbit scans). Predicted names: `results/metafood3d/e2e/runs/naming_v2/exp/q8/crop_vote` (Qwen3-VL-8B crop vote, an older code state; used offline with the F volumes, so "pipeline" below = F volume x predicted name x table, not a fresh B run). Not run: any new cluster job.

## 1. Ground truth for mass

| source | n | how GT mass obtained | own uncertainty |
|---|---|---|---|
| MetaFood3D (sheet `weight_g`; volume = sheet `Volume`) | 299 objects (290 non-bowl, 9 `X(bowl)` excluded); 125 watertight (volume = mesh volume, median diff 0.002 %), 174 not (sheet volume only) | real food weighed by the dataset authors; mesh from a photogrammetry scan | weight stored to 1 g (median 100-200 g, so < 1 %). weight / sheet volume is physically impossible (< 0.15 or > 1.6 g/mL) for 8 of 290 (Fried_egg 4.3 g/mL, Hashbrown, Lasagna, Meatloaf 1.6, Steak 1.4, Rice 1.1 with a 1.9 member ...), and more categories have members above their material density; Fried_egg is a thin film whose mesh volume is far off. True density is therefore noisy for an unknown further share (open meshes, scan scale error, a weight that is not the scanned portion). Treated both ways in the tables ("all" and "plausible" = 0.15 to 1.6 g/mL, n = 282) |
| NutritionVerse-3D (`resume_mass/nvgt/*.json`) | 105 scans (99 watertight) | scale weights from the folder name, integer grams (21 objects <= 20 g: +-0.5 g is up to 5 %) | **volume is NOT independent**: `vol_gt` = mass / a per-class ASSUMED density (0.8: 52, 1.05: 29, 1.1: 16, 0.45: 5, 0.75: 2, 0.6: 1; 145 g apple -> 181.25 mL = 145 / 0.8 exactly). True density is a constant, not a measurement, so NV-3D cannot measure density error; it only tests volume + "table vs the dataset's assumed class density" |
| Synthetic (`pipeline/synth/density.py`, itemstats) | v3 142 / v4 175 items | mass = volume (or envelope for leaves) x a hand table of USDA-style densities | the generator density IS the same kind of USDA cup table (leaf mass = envelope x bulk 0.15), so mass error on synth measures consistency with the generator, not with reality |
| Real scans (`data/demo_truth.json`) | 2 scans, kiwi 95 g, sweet potato 270 g (each scanned twice) | kitchen scale | 1 g; volumes 90.5 / 252 mL (displacement, implied density 1.05 / 1.07) |

## 2. Error budget on MF3D (non-bowl, n = 290; median / mean / p90 APE %)

Definitions. Oracle volume = sheet volume, oracle name = the sheet category string, oracle density = weight / sheet volume. Pipeline = F carved volume (median APE 4.1 %, signed +2.8 %), predicted name from the crop-vote namer, table density through the CURRENT mass rule (`carved_mass_volume`, kind rules, `BULK_KIND_SCALE`).

Current default, BEFORE my changes (HEAD table):

| configuration | all 290 | held-out 147 | median signed (all) |
|---|---|---|---|
| pipeline: pipeline V, predicted name, table | 21.1 / 34.3 / 70 | 21.5 / 31.4 / 73 | +0.2 |
| oracle name only | 20.8 / 31.8 / 64 | 22.0 / 29.5 / 64 | +0.4 |
| oracle volume only (predicted name) | 18.5 / 30.5 / 64 | 16.7 / 27.2 / 63 | -3.0 |
| oracle volume + oracle name = table error alone | 15.9 / 26.2 / 55 | 14.3 / 23.2 / 54 | -2.4 |
| oracle density only = volume error alone | 4.1 / 16.1 / 33 | 4.9 / 12.9 / 32 | +2.8 |
| all three oracles | 0 | 0 | 0 |

Plausible-GT subset (n = 282): pipeline 20.5 / 31.2, table alone 15.1 / 23.0, volume alone 3.9 / 13.2.

Share of Var[ln(m_pipe / m_GT)] (Cov(component, total) / Var(total); exact additive decomposition: table = ln(m[V_gt, oracle name] / w); name = ln(m[V_gt, pred name] / m[V_gt, oracle name]); volume = remainder):

| component | std of ln | share (all 290) | share (plausible 282) | share (after my changes, all) |
|---|---|---|---|---|
| pipeline volume | 0.228 | 4 % | 8 % | 5 % |
| pipeline name -> density | 0.352 | 39 % | 48 % | 40 % |
| density table at oracle name and volume | 0.432 | 57 % | 44 % | 55 % |

So the volume stage is no longer the budget (4-8 % of variance, 4 % median error); mass error is the density side: table at the right name plus the effect of wrong names. A wrong name does not necessarily cost: see 4.

### (a) Density-table error at oracle name and volume: bias or spread

ANOVA of ln(m_table / w) over the 101 categories (2-3 objects each, so "category mean" is itself noisy): between-category (the same table entry is off for the category: fixable by a better entry) = **62 %** of the sum of squares (HEAD table: 67 %), within-category (the same food varies) = 38 % (HEAD 33 %); on the plausible subset 70 % / 30 % (HEAD 76 / 24); held-out half 70 / 30 (HEAD 76 / 24). Shares dropped after my changes because the biased rows I fixed were bias. RMS table error 44 % -> 40 %.

Within-category spread (the floor for ANY name -> density lookup): pooled sd of ln(d_true) inside a category = **0.305** (0.212 plausible), i.e. CV about 31 % (21 % plausible) by sums of squares, but it is heavy-tailed: the median category has CV below 10 % (Kiwi 1 %, Apple 5 %, Rice 50 %, Lasagna and Fried_egg > 100 %, the last two GT noise). Per-category rows (n, kind, table row, table density, true density geometric mean, within-category sd of ln d, table bias %, spread %, number of implausible GT objects): `results/error_budget/mass/report_after_all.md` (HEAD: `report_before_all.md`). Largest remaining table biases at oracle volume (after changes; not fitted, not all fixable by an independent source): Hashbrown / Lasagna / Fried_egg / Meatloaf / Steak / Rice (GT noise or GT impossible), Tortilla_Chips -86 % (1 object), Brownies -61 % -> now -32 %, Cake -55 %, Corn_Stick -53 %, Quesadilla, Muffin -35 %, Papaya -29 %, Pineapple -30 %, Strawberry -29 %, Cauliflower -29 %, Grapes -28 %, Bacon +64 %, Chicken_breast +41 %, Chocolate +50 %, PBJ +41 %, Cookies +42 %.
Pattern: compact whole produce pieces (pineapple, papaya, melon, strawberry, grapes, tomato slice) have d_true 0.85-1.0 while the table holds cup-of-chunks densities (0.60-0.70); a laid-out set of pieces has a tight hull, a heaped cup does not. That is a packing cue, not a name cue: no table entry fixes it without a cue from the scan (fill ratio, `hull_feat.fullness`) that `density_table` does not receive. Not changed.

Floor with perfect volume and perfect name (density predicted by the mean of the OTHER members of the same category, leave-one-out, 2 others per object): density APE **9.8 % median / 27.3 % mean on held-out (10.4 / 26.7 all, 9.9 / 18.9 plausible)**; in-sample category mean (optimistic) 3.7 / 12.3 held-out, 6.8 / 17.5 all. The current table at the same oracles gives 14.2 / 21.8 held-out. So the median is about 4 points above what a perfect per-category entry could reach (and that comparison uses 2 objects per category); the means are already at the LOO floor, i.e. the tail is irreducible spread / GT noise.

### (b) Naming (n = 290, crop-vote names, synonym-aware token scorer of `mf3d_e2e_report`)

| | value |
|---|---|
| top name matches the category | 200 / 290 = 69.0 % (VLM empty / generic: 1) |
| wrong names | 90; 26 of them (29 %) change mass by < 10 % (similar density); only 9 map to the SAME table row as the oracle (so vocabulary mismatch is a minor part) |
| mass change caused by the name (|e_name|), correct names | median 0.0 %, mean 5.6 % |
| mass change, wrong names | median 28.7 %, mean 34.2 % |
| pipeline mass APE, name correct / wrong | 18.5 % / 34.2 % (with oracle name on the same objects: 19.3 % / 24.4 %) |
| share of Var[ln mass error] from the name | 39-40 % (48-51 % plausible subset) |

Worst confusions are recognition errors, not vocabulary (carrot -> "potato chips" -86 %, nachos -> tortilla chips -82 %, cereal bar -> cracker -75 %, guacamole -> "avocado salsa" -68 %, nutrition bar -> "loaf cake" -63 %, muffin -> "lemon" +150 %). Cheap general vocabulary fix: none found; I did not edit `naming.py`. Preparation adjectives with no table hit ("grilled meat", "roasted meat", "yellow sponge") fall to the kind median; that costs about 34 % for meats vs steak, but depends on what the namer says, not on the vocabulary.

## 3. kcal budget (offline FNDDS, `nutrition.local_per100g` path; kcal GT = sheet kcal; median / mean / p90 APE %)

| configuration | n | before | after |
|---|---|---|---|
| pipeline (predicted name, pipeline volume) | 284 | 31.9 / 56.1 / 90 | 29.7 / 55.4 / 88 |
| oracle name, pipeline volume | 281 | 27.1 / 38.2 / 70 | 25.9 / 36.6 / 69 |
| oracle name, density table only (oracle volume) | 281 | 23.2 / 33.2 / 65 | 19.3 / 31.6 / 64 |
| oracle name, oracle mass: nutrient-lookup floor | 281 | 2.6 / 12.1 / 34 | same |

The FNDDS name -> kcal/g lookup is not the problem at a correct name (floor 2.6 % median, 12 % mean); kcal error is mass error. `nutrition.py` unchanged.

## 4. Volume definition each rule expects (read-only: `volume.py`)

`carved_mass_volume` is consistent for single (carved x 1.28 / 1.28 = carved = solid; the apple at 237.9 mL x 0.85 = 202 g is right) and for pile / pieces / puree (hull of the visible heap, which includes the air between pieces that a USDA cup density includes). Checks:
- single: dev d_true / d_used 0.98, held-out 0.99 (density APE median 5.4 / 4.7 %): correct, nothing to change.
- solid (breaded / cooked pieces, `BULK_KIND_SCALE` 0.87): the scale was fitted in-sample on all categories on plane-closing volumes. Re-checked on carved volumes with the scale applied: dev ratio 0.98, held-out 1.00; without the scale held-out density APE 18.5 vs 12.3 %. It stays (now supported on both halves).
- pieces: d_true / d_used 1.05 dev, 1.08 held-out (no constant worth shipping); pile: 1.25 dev (n = 29), 1.14 held-out (n = 19); puree 1.10 vs 0.95.
- `BULK_KIND_SCALE["pile"] = 1.25` tested and NOT shipped: held-out median mass APE 21.5 -> 19.5 but the mean 30.9 -> 32.5 (dev 18.7 -> 17.5 median, 35.2 -> 38.8 mean): piles carry a heavy upward tail (fried rice +52 %, tuna salad +47 %) that the scale makes worse.
- Description of a change I did not make (belongs in `volume.py` / `run_meal`): a packing cue (carved volume / hull of the item's own footprint, or `hull_feat.fullness`) passed to `estimate_mass` would let the pieces rule use material density x fill for laid-out pieces and the cup density for heaps; it targets the +30-40 % pieces / pile bias above. Not evaluated.

## 5. What I changed

| file | change | evidence / source |
|---|---|---|
| `pipeline/foodscan/density_table.py` `RULE_BY_KIND["leaf"]` (line 181-188) | `solid` -> `bulk`; thin-layer rule now topping-only (docstring updated) | solid rule = envelope / 15 x 1.0 = 0.067 g/mL, below every leaf cup record in the table (0.089-0.296). SYNTH_HIDDEN.md s.2b (reported there, not re-run by me): on GT envelope solid rule -55.6 % signed, bulk row -15.3 % (n = 30). Synthetic evidence is NOT independent (generator leaf mass = envelope x bulk); the independent part is USDA cup weights (spinach 30 g/cup = 0.127). **No real leafy greens with weighed mass exist in MF3D / NV-3D (3 cabbage objects are cooked wedges), so this is not validated on real data.** |
| `pipeline/foodscan/density_table.py` comments around `BULK_KIND_SCALE` | pile 1.25 result and solid 0.87 re-check recorded; value unchanged | section 4 |
| `data/density/bulk_density.csv` | +8 rows (brownie 0.74, banana bread 0.61, pie 0.79, quiche 0.74, fish cake 1.00, hash brown 0.614, cookie 0.60, quesadilla 0.60); synonyms moved from cake / muffin / cornbread / french fries / chocolate | FSANZ AUSNUT 2023 density column, USDA SR Legacy cups, one UNVERIFIED snippet value (cookie); full citations in `data/density/sources.md` |
| tests | `test_mass_step.py`: leaf now bulk (3 edited assertions + `test_leaf_rule_is_bulk_not_solid`); `test_density_table.py`: `test_independent_rows_added_2026_11_11` | |
| new scripts | `pipeline/eval/mass_budget.py`, `pipeline/eval/mass_budget_report.py` | |

Caveat on selection: the foods above were found by looking at MF3D categories whose oracle name resolved to an unrelated row, so the benchmark chose WHICH rows to fix; the values are not from MF3D. Topping rule left as is: no GT either way (the synth envelope / solid 4.0 vs rule constant 3.5 is internally consistent, again generator-defined).
`quesadilla` is a proxy and AUSNUT class values (pie, quiche, fish cake) are class-level: flagged `is_estimate=1`.

## 6. Before / after, held-out objects (paired bootstrap over objects, median APE %, diff = after - before)

| metric | n | before | after | diff [95 % CI] |
|---|---|---|---|---|
| mass, pipeline (predicted names) | 147 | 21.5 | 21.5 | +0.00 [-1.77, +0.00] |
| mass, oracle name | 147 | 22.0 | 21.5 | -0.53 [-2.76, +0.00] |
| mass, table only (oracle V and name) | 147 | 14.3 | 14.2 | -0.10 [-1.97, +0.00] |
| kcal, pipeline | 143 | 31.5 | 29.3 | -2.28 [-6.52, +0.00] |
| kcal, oracle name | 142 | 26.1 | 24.1 | -2.01 [-4.09, +0.00] |

Dev half (143): mass pipeline 20.7 -> 18.7 (-1.97 [-12.03, 0.00]); oracle name 19.4 -> 15.3 (-4.14 [-8.38, -0.46]); all 290: pipeline 21.1 -> 19.9 (-1.13 [-5.01, -0.10]), table only 15.9 -> 14.6 (-1.33 [-2.37, -0.11]), kcal pipeline 31.9 -> 29.7 (-2.15 [-4.70, +0.15]). Full tables: `results/error_budget/mass/compare.md`.
Honest reading: the held-out improvement is within noise (median unchanged at 21.5; the gain is on the dev half, where the fixed categories' objects sit more often; UNVERIFIED how many fixed-category objects fall in each half). The mean held-out mass APE 31.4 -> 30.9. The table remains at about 14 % median at perfect volume and name because most of the remaining bias is the packing effect (section 2a) and GT noise, which independent table values cannot fix.

NV-3D (105 scans, volume APE 2.3 %): mass APE 25.5 / 33.0 mean, median signed -19.5 %, before and after identical (none of the changed rows is used). Not informative about density (GT density is the dataset's class constant); the signed -19.5 % is the table (chicken 0.74 x ... vs assumed 1.05) disagreeing with those constants.

Real scans (`final/real/F_*`, carved volumes, names kiwi / sweet potato assigned by size): kiwi 95 g -> 100.9 (+6.2 %) and 94.2 (-0.8 %); sweet potato 270 g -> 285.4 (+5.7 %) and 280.2 (+3.8 %); unchanged by my edits. Volume errors there +11.5 / +4.1 / +2.9 / +1.1 %.

## 7. Tests and not done

- `cd pipeline && python -m pytest tests -q`: 276 passed / 22 skipped, twice in a row via the shared wrapper (baseline 268 / 22; I added 2 tests, the other +6 come from other agents' work in the worktree, UNVERIFIED).
- Not done: packing cue for pieces / piles (section 4); any new cluster run (all offline from F outputs); naming changes (none cheap); topping rule evidence; real leafy-green validation (Nutrition5k salads were not used); a fresh B run with predicted names on current volumes (predicted names come from an older run; the name effect uses oracle volume so it is unaffected by that); GT-noise audit of the 8 + implausible objects beyond the 0.15-1.6 g/mL filter; the 9 bowl objects.
- UNVERIFIED: cookie row value (search-snippet), SYNTH_HIDDEN's leaf -55.6 % / -15.3 % (quoted).
