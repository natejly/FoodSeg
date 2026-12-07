# Full plates, stage 5: calories per plate by volume arm (a read-out; no arm is selected here)

Status: declaration only. No calorie value of any arm other than the chain's own has been computed.

## 0. Declaration (planner's text of 2026-12-07 00:00 CST, written before any calorie value of a volume arm other than the shipped one was computed)

### 0.1 Question

Stages 1 to 4 compare volume arms by the volume error. The pipeline's end result is calories. This stage asks: **with the chain's own names and prices unchanged, what happens to the calorie error of a plate when the volume arm changes, and what would happen with the exact calories per mL?** It is arithmetic over rows that exist. No sealed set is touched (nothing of CONFIRM-2, nothing of the held-out single-food TEST). Every plate used here has been looked at before, so every number is development evidence.

Use of the answer: the expectations and the harm limit for calories in the pre-registration of CONFIRM-2 are written from these tables. This stage selects no arm and changes no decision of stages 1 to 4.

### 0.2 Rows

* **Kept chain items** of arm FROZEN1 at capture T2 in the three roots of stage 2 (validation, `iphone_v2`; first sealed set `main`, `iphone_v2`; first sealed set `v3b_nom`, `lidar_v3b` nominal): stage 2's joined rows `results/fullplates/stage2/rows_chain.csv.gz` (one row per scored ground-truth item) and `rows_chain_nonrow.csv.gz` (kept chain items that are no row: extras and absorbed fragments), with the three volumes, the chain's name, footprint and median height. Plates left out by stage 2's identity gate: none.
* **The chain's calories per kept item**: the `kcal` of each kept item in the chain's final run JSON (the quantity M10 of `docs/CONFIRM_PREREG.md` sums; "kcal None counts 0"). Where these JSON files are not on this machine they are copied from the cluster's run tree of the FIRST sealed test (JSON files of arm FROZEN1 only; that test is scored and published). The worker commits a sha256 list of the files it used; the files themselves stay outside git.
* **Published rows** of the frozen scorer for the same cells: `rows_items.csv` (`true_kcal`, `pred_kcal`, `V_g`, `V_hat`, `found`, `row_item`) and `rows_scenes.csv` (`tot_k_ape`, `tot_k_sgn`, `kcal_ok`, `any_mass_suspect`, `kcal_pop`) of `results/frozen/val`, `results/confirm/main`, `results/confirm/v3b_nom`.

### 0.3 Identity gate (before any number of an arm other than R0)

1. For every found row, the JSON's `kcal` of the chain item `row_item` equals the published `pred_kcal` to 1e-9 relative (both absent counts as equal).
2. Per plate, 100 (sum of the kept items' `kcal` / sum of `true_kcal` over the scored items - 1) equals the published `tot_k_sgn` to 1e-6 relative, and its absolute value equals `tot_k_ape`.
3. The median of `tot_k_ape` over the `kcal_pop` plates of root `main` equals the published 23.3 to the printed precision.

If a point fails on any root, the stage stops and reports, and no arm is scored.

### 0.4 Calories of an item under a volume arm

The pipeline prices by name: calories = volume x density of the name x calories per gram of the name. The worker first establishes from the code (reading only; `pipeline/foodscan/` is never edited) whether, for a fixed name, the calories are exactly proportional to the volume, and lists every rule that is not (a price per piece, a clamp, a rule that depends on the mass). Then:

* For a kept item with `kcal` present and chain volume `v_stock` > 0: k(X) = `kcal` x V_X / `v_stock`, where V_X is the item's volume under arm X. If the code holds a rule that is not proportional and that applies to at least one kept item, the worker instead applies the pipeline's own pricing function to V_X with the chain's name and the root's published cache, with a guard that refuses any model call, and says so; the proportional formula is then reported next to it.
* `kcal` absent: 0 in every arm (M10).
* `v_stock` not above 0 while V_X is above 0: the item takes the median calories per mL of the same name in the same root; if no other item carries the name, 0. Such items are counted.
* A negative or non-finite V_X counts as 0 calories. A missed ground-truth item has no chain item and adds nothing.

Volume arms: R0 = `v_stock`, C2 = `v_plane`, C1 = the blend (0.75 plane, 0.25 carve, as stage 2), T2(C1) and T2(C2) = the thin-sheet arm of stage 4 with the class S2 on the frozen prior table, computed with stage 4's committed module unchanged (`pipeline/eval/fullplates_thin.py`), for rows and for kept items that are no row alike. CV (forced carve) as a read-out.

Calorie paths:

* **K (the chain's prices)**: k(X) as above for every kept item.
* **E (exact calories per mL)**: a found row takes `true_kcal` / `V_g` x V_X; a kept item that is no row keeps its value of path K. Path E shows what the volume arm alone would give if every found item were named and priced without error.

### 0.5 Metrics and intervals

* Per plate (M10): 100 |sum of k(X) over every kept item / sum of `true_kcal` over the scored items - 1| and its signed form. The population is the chain's own: the plates with `kcal_pop` = 1 in the published rows, the same plates for every arm. Headline: median over plates; next to it the signed median, the mean and the share of plates within 20 %.
* Per item, found rows: 100 |k(X) / `true_kcal` - 1| with a missed item = 100, median over items (the `k_ape` of the published rows for R0).
* Read-out: per plate the two terms of `docs/CONFIRM_ANATOMY.md` section 4 (volume term and calories-per-mL term) for each arm, with that document's definition and code if they are committed; if the definition cannot be reproduced on R0 to the printed precision, this read-out is left out and the report says so.
* Intervals: 95 % percentile bootstrap, B = 10 000, scenes as clusters, seed 20261205, the same draws for every arm; for per-item numbers also family units as clusters (seed 20261204). Differences are paired (arm minus R0, same plates).

### 0.6 Order

1. Validation plates and the plates of the first sealed set that hold no item of a HOLD family (`docs/SIZE_POLICY.md` 0.4), both sensor models. Tables and a record `results/fullplates/kcal/readout5.json` are committed.
2. Then, labelled "all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows": the same tables over all `kcal_pop` plates of `main` and `v3b_nom`. Only these are comparable with the published 23.3.

### 0.7 No rule

This stage decides nothing and ranks nothing. The planner writes the calorie expectations and the calorie harm limit of the pre-registration from its tables, and says there that they come from here.

### 0.8 What the planner already knows, and expects

Known before this declaration:

* The published result of the first sealed test (`results/confirm/main/summary.md`): FROZEN-1 per-plate calorie error 23.3 [20.7, 28.6], signed -2.6 [-12.1, 7.6]; with oracle names (ORN_T2) 16.0; with true masks and names (GTM_T2) 16.9; median item volume error 19.6, signed +15.2; per-scan volume error 14.1.
* `docs/CONFIRM_ANATOMY.md` conclusion 4 and section 4 (exploratory, 98 plates): FROZEN-1's calorie result rests on a cancellation, volume term +10.2 [+6.9, +15.7] against a calories-per-mL term of -7.3; with exact calories per mL FROZEN-1 would be at 14.6.
* Stage 2 (`docs/FULL_PLATES_CHAIN.md`): per-plate total VOLUME error, validation R0 6.18, C2 7.40, C1 5.26; first sealed set, all items, `iphone_v2` / `lidar_v3b`: R0 14.1 / 14.8, C2 9.0 / 11.3, C1 9.1 / 11.9.
* Stage 4 before its HOLD step (`results/fullplates/thin/decision4.json`): T2(C1) holds by stage 4's rule and meets stage 2's five conditions; the signed median of the item volume error on the FIT items falls from +16.7 (R0) to +12.6 (C1) and +8.7 (T2(C1)) under `iphone_v2`.
* The naming study (`docs/NAMER2.md`): no naming arm replaces the chain's names.
* The planner has computed no calorie value by volume arm.

Expectations, written down so that they can fail:

(a) The identity gate passes on all three roots.
(b) For a fixed name the pipeline's calories are exactly proportional to the volume for every kept item that has a price.
(c) Path K, all `kcal_pop` plates of the first sealed set, `iphone_v2`: the per-plate calorie error of C1 and of T2(C1) is within 2.5 points of R0's (no gain is expected, because the smaller volume loses the cancellation); the signed median of C1 and of T2(C1) is 2 to 8 points below R0's.
(d) Path E, same plates: R0 is between 12 and 17; C1 is at least 2.5 points below R0; T2(C1) is not above C1 by more than 0.3.
(e) Path K, validation plates: C1 is within 2 points of R0.
(f) Per item (found rows, path K, first sealed set, `iphone_v2`): the median calorie error of T2(C1) is within 2 points of R0's.

### 0.9 Limits known before the run

One chain, one capture, three roots; the calorie population of the first sealed set is 98 of 285 plates (the chain's own `kcal_pop`), so every interval is wide. The names and prices are the chain's; a better namer would change which volume arm gives the lower calorie error, and this stage cannot say how. Path E uses the truth's calories per mL and is no pipeline. Simulated scenes only.

## 1. The worker's readings, fixed before any calorie value of a volume arm other than R0 was computed

Everything below this line is the worker's text; the declaration above is the planner's and is never edited. This section was written after the code had been read and after the identity gate had been run on a dry run (R0 only, nothing printed for any other arm), and before any calorie value of the arms CV, C2, C1, T2(C1), T2(C2) was computed. Numbers that come from data are not written by hand anywhere in this document: they are in the generated blocks (`<!-- block: NAME -->` regions, pasted from `results/fullplates/kcal/TABLES_KCAL.md` by `python -m eval.fullplates_kcal doc`; the test `test_the_committed_document_blocks_equal_the_generators_output` checks that every block equals the generator's output from the committed record files).

### 1.1 What the code does (the proportionality question of 0.4, read from the code; `pipeline/foodscan/` is fingerprinted and was only read)

* **The function that maps name and volume to calories.** The `kcal` of a kept chain item in the final run JSON of arm FROZEN1 is set by `eval.frozen_run._reprice` (after the A1 assignment of the names) through `foodscan.main._price(item)`: `mass_g` = `foodscan.density_table.estimate_mass(name, None, item["mass_volume_ml"], item["footprint_cm2"], item["height_mm"])` (the kind is inferred from the name), then `kcal` = (kcal per 100 g of the name) x `mass_g` / 100, where the kcal per 100 g is the local nutrition table (`foodscan.nutrition.local_per100g`), else the language-model ingredient breakdown of `foodscan.kcal_fallback.price_per100` (its answers are cached; `eval.frozen_run.stage_price` asked the model once for the names the table cannot price and stored the result in the run JSON), else the flagged generic median. The price per 100 g depends on the name only.
* **The volume the function takes is not the reported volume.** `_price` takes `mass_volume_ml`; the volume the chain reports and the scorer scores is `volume_ml` (= `volume_pipeline_ml` = stage 2's `v_stock`; the learned correction is off in FROZEN-1). On the carve path `mass_volume_ml` = `volume.carved_mass_volume(volume_carved_ml, kind)`: the carved volume, times `ENVELOPE_RATIO["single"]` = 1.28 when the kind is `single`. On the plane path `mass_volume_ml` is the raw envelope `volume_envelope_ml`, while the reported `volume_ml` is the underside-corrected envelope (`volume.item_volume_result`: "plane-closing path only; the mass rule keeps the raw envelope"). So the calories are fixed by the mass volume, and the reported volume reaches them only through the item's own conversion factor (mass volume over reported volume), which is 1 or 1.28 on the carve path and item-specific on the plane path.
* **The rules of `estimate_mass`.** Bulk kinds: mass = mass volume x bulk density of the name (times `BULK_KIND_SCALE`). Topping: mass = mass volume / `ENVELOPE_RATIO["topping"]` x material density. **Thin layer** (topping with `height_mm` below `THIN_HEIGHT_MM` = 4 mm): mass = footprint x thickness x material density, which does not depend on the volume at all. Clamp: `max(mass, 0)`. **Detection failure**: an item whose `volume_envelope_ml` is not above 0 gets `kcal` None (no price). The opt-in rules `sauce_layer_mm` (caps the reported volume of a topping, mass untouched), `amodal_fill` and the learned correction are not in the frozen configuration (the run files' settings carry no such key and `learned_correction` is null).
* **So** for a fixed item the pipeline's calories are exactly proportional to its mass volume except where the thin-layer rule applies (and the clamp, never active at a positive volume); they are not proportional to the REPORTED volume with one constant per name, because the conversion factor differs between items. The data checks that decide whether the thin-layer rule or any other non-proportional rule applies to a kept item are in block `kcal5_prop` (the pipeline's whole pricing function was run on every kept item under a guard that refuses every model call and compared with the formula at half, once and twice the mass volume).

### 1.2 Readings of the declaration (each fixed here, before the numbers)

1. **Population.** The plates of a table are the plates with `kcal_pop` = 1 in the published `rows_scenes.csv` of arm FROZEN1 of the root, the same plates for every arm and both paths. Per plate T = the sum of `true_kcal` over all scored items of the plate (a missed item included), P = the sum of the arm's calories over ALL kept chain items of the plate (found rows, kept items that are no row; absorbed fragments are none in any root, which stage 2 checked). The kept items are every item of the `items` list of the final run JSON.
2. **Order step 1, HOLD.** A plate of the first sealed set "holds no item of a HOLD family" when none of its scored ground-truth items has a family on the HOLD list (`results/frozen2/hold_families.txt`; the `hold` flag of stage 2's rows). The kept items that are no row have no family and stay with their plate. A plate with such an item is left out whole from step 1; the files of those plates are written only by `join --part hold` and read only by `all-plates`, which refuse to start before the files of step 1 are committed. Validation has no HOLD family. Step 1 tabulates per plate, per arm and per item only; no table by family exists in this document.
3. **R0.** The calories of an item under R0 are the chain's own `kcal` in every case (absent counts 0, M10), by definition: this is what makes the identity gate of 0.3 and the published rows the definition of R0. For an item with `v_stock` above 0 the formula of 0.4 gives the same number.
4. **Order of the cases for the other arms** (0.4, first match wins): `kcal` absent -> 0 in every arm; then `V_X` zero, negative or not finite -> 0; then `v_stock` not above 0 (or not finite) with `V_X` above 0 -> the median rule; otherwise `kcal x V_X / v_stock`. `V_X` = 0 exactly gives 0 by the formula anyway.
5. **The median rule.** "The median calories per mL of the same name in the same root" is the median of `kcal / v_stock` over the kept items of that name (stripped, nothing else, as stage 4 matches names) that have `kcal` present and `v_stock` above 0, among the kept items loaded at the order step, `kcal_pop` plate or not, rows and kept items that are no row alike: step 1 reads the items of its plates only (no plate with a HOLD item), step 2 those of all plates of the root. Such an item cannot be in its own median. The items taking the rule and those that find no partner are counted (block `kcal5_*_counts`).
6. **How a volume arm enters the pricing (the one reading on which the tables depend).** The volume arms of stages 1 to 4 change the REPORTED volume. The pipeline's pricing takes the mass volume, which equals the reported volume times an item-specific factor (1.1). The tables keep that factor: the mass volume of an item under arm X is its own mass volume times `V_X / v_stock` ("names and prices unchanged": the item's calories per reported mL are kept). With this, the pipeline's own pricing function applied at that mass volume and the formula `kcal x V_X / v_stock` are the same number wherever the pricing function is proportional in its volume input; the data check of block `kcal5_prop` runs the pipeline's function (guarded, with the root's published cache) at that mass volume for every item and every arm and reports whether it equals the formula (1e-9 relative). The **trigger** of 0.4 ("a rule that is not proportional and that applies to at least one kept item") is read as: the pipeline's function is not exactly proportional in its mass volume for some kept item with a price; if the data check finds one, `require_prop` stops the stage and nothing is scored (the module computes the formula only). If none exists, the formula is the basis of every table and the pipeline's function is reported next to it by that check. **Not used, and why:** feeding `V_X` itself in place of the mass volume would make R0 differ from the chain's own number on every item whose conversion factor is not 1 (the identity of 0.3 and the published `k_ape` of R0 would not hold), and the same function has no route for a blend or a thin cap. **Consequence stated here so that nobody reads more into the tables:** on plane-path plates the shipped chain prices the raw envelope, so the REPORTED volume does not enter its calories at all; the arms' calories answer "what if the arm's volume were the volume priced, with each item's conversion factor kept", not "what the shipped pipeline outputs when its reported volume is replaced".
7. **Expectation (b)** is read as the data check requested in 0.4: `kcal / v_stock` constant per name within a root to 1e-9 relative over the kept items with `kcal` present and `v_stock` above 0 (order-step-1 items). It holds when no name deviates in any root. Whether the pricing function is exactly proportional in its own volume input is reported next to it (block `kcal5_prop`), not folded into the verdict.
8. **Path E** (0.4): a found row takes `true_kcal / V_g x V_X` whatever the chain priced (also when the chain gave the item no `kcal`; `V_X` not above 0 or not finite -> 0); a kept item that is no row keeps its path-K value under the same arm. A missed ground-truth item adds nothing.
9. **Per item** (0.5): the scored items of the `kcal_pop` plates; a found item takes the calories and volume of its chain item (`row_item`), a missed item has 0 calories and error 100. The signed median of the found items is added to the per-item table as context; no table by family is made.
10. **Intervals** (0.5): per cell (root at an order step) one set of scene draws over its `kcal_pop` scenes (seed 20261205, B = 10 000) serves every arm, every path and the per-plate and the per-item numbers; one set of family draws over the family units of its scored items (seed 20261204) serves the per-item numbers with family clusters. The paired difference of an arm is the difference of the medians (arm minus R0) on the same plates or items, and its interval is the percentile interval of the differences of the medians over the same draws. The share within 20 % is the share of plates with an error of at most 20 (inclusive, tolerance 1e-9).
11. **The two terms** (0.5): the definition of `docs/CONFIRM_ANATOMY.md` section 4 (code `pipeline/tools/confirm_anatomy.py`, `kcal_terms`), re-implemented in `eval.fullplates_kcal.kcal_terms` for any arm: V = volume term, R = calories-per-mL term (split by the published exact-name flag), X = cross term, M = missed items, E = kept items that no truth item owns; they add up to the signed plate error exactly (checked per plate). A found item whose `V_X` is zero or not finite has no R and X term (its calories are 0 by 4). The read-out is made for a root only if R0 reproduces the committed numbers of that document (V, R and the oracle APE of `results/confirm_anatomy`, 1e-6): the gate records this for `main` and `val`; for `v3b_nom` the anatomy has no set, so the same definition is applied and marked as not checked against a printed number.
12. **The judged populations of the expectations.** (c) and (d) name "all `kcal_pop` plates of the first sealed set": order step 2, root `main` (`iphone_v2`). (e): the validation plates (the same at both steps). (f): "per item (found rows, path K, first sealed set, `iphone_v2`)": the scored items of all `kcal_pop` plates of `main` (order step 2); the number on the step-1 plates is recorded next to it and is not the judged one. Every verdict is computed by `judge_*` in the module from the committed record files; the limits are inclusive with the tolerance 1e-9.
13. **Checks that are not part of 0.3.** Besides the three points of 0.3 the gate checks that the kept items of the run JSON and stage 2's chain rows are the same items (one to one), that the JSON's `volume_pipeline_ml`, `volume_ml`, envelope and footprint equal stage 2's `v_stock`, `v_env` and footprint, that the names equal those of stage 2's three-volume rows and that the numbers of kept and of non-row items per plate equal the published `n_items`, `extras` and `absorbed`; any failure stops the stage. The scoring steps add cross-checks of the arms against the committed files of stages 2 and 4 (block `kcal5_*_checks`); a failed cross-check is reported and no number is used without it being read.
14. **What is not computed.** No arm other than the six of 0.4; no read-outs BL25 and BL50; no table by family or by name of a HOLD family; no calorie value of any scene of CONFIRM-2; no model call (the guard of `cache_only` refuses every call and the stage never sets an endpoint); no variant that feeds `V_X` into the mass volume (6).

## 2. Before the scoring: sources, the identity gate and the proportionality question

Status of the document: the Status line at the top of this file ("declaration only") is part of the planner's declaration, byte for byte, and was true when it was written; the document now holds the results of both order steps.

Written after order step 1 had been scored and committed (`readout5.json`, `plates5_fit.csv`, `items5_fit.csv.gz` and the first generated tables) and before the plates that hold an item of a HOLD family were joined or scored. Every number of a table is in a generated block; the prose around the blocks carries none, so a reader who wants a number reads the block, whose caption says what it is. No table by family exists in this document and no row of a HOLD family is printed.

### 2.1 Sources

<!-- block: kcal5_sources -->
Run JSON files used (the chain's final run files of arm FROZEN1; the validation files from the committed `results/frozen/val/runs_json.tar.gz`, the files of the two roots of the first sealed set copied from the university cluster, the run tree of the first sealed test, JSON files of that one level only; none of them is in git, their sha256 lists are):

| root | run files | list | sha256 of the list (first 16 characters) |
|---|---|---|---|
| validation plates (iphone_v2) | 95 | `runs_sha256_val.txt` | 0c0548444da830ba |
| first sealed set, iphone_v2 | 285 | `runs_sha256_main.txt` | 4fa5b9a3e272a19b |
| first sealed set, lidar_v3b nominal | 285 | `runs_sha256_v3b_nom.txt` | 6a75a71b3e3c7ba1 |

Derived tables (committed; the plates of order step 1; the other plates of the first sealed set are written only for order step 2):

| file | rows | sha256 (first 16 characters) |
|---|---|---|
| kept_fit.csv.gz | 731 | 27733b5b4fe5f02f |
| scored_fit.csv.gz | 679 | dedeaa6e1b873849 |
| plates_fit.csv | 179 | f8f9d09afc9f5da8 |
| kept_holdplates.csv.gz | 2289 | c4e65af1804f4b3e |
| scored_holdplates.csv.gz | 2120 | f6af396fece58537 |
| plates_holdplates.csv | 486 | 64435f3e1b9184ee |

Order step 1 population:

| root | plates | kcal_pop plates | kept items | scored items |
|---|---|---|---|---|
| val | 95 | 55 | 391 | 381 |
| main | 42 | 27 | 168 | 149 |
| v3b_nom | 42 | 27 | 172 | 149 |
<!-- end: kcal5_sources -->

### 2.2 The identity gate of 0.3 (expectation (a))

<!-- block: kcal5_identity -->
Identity gate (0.3), recorded in `identity5.json`, run on the committed code (git head ad0e85d8f65c); over all plates of every root, compared only with the published numbers.  **Passed: True** (declared points: True; joins: True).

| root | point 1: JSON kcal of the row item = published pred_kcal (1e-9) | point 2: 100 (sum of kept kcal / sum of true_kcal - 1) = published tot_k_sgn and its absolute value tot_k_ape (1e-6) | point 3: median tot_k_ape over the kcal_pop plates | result |
|---|---|---|---|---|
| validation plates (iphone_v2) | 381 rows, 0 not equal, largest relative deviation 0.0e+00 | 95 plates, 0 not equal, largest relative deviation 5.0e-14 | median 26.287 over 55 plates (no printed value declared) | passed |
| first sealed set, iphone_v2 | 1207 rows, 0 not equal, largest relative deviation 0.0e+00 | 278 plates, 0 not equal, largest relative deviation 2.5e-14 | median 23.350 over 98 plates; printed 23.3: equal | passed |
| first sealed set, lidar_v3b nominal | 1203 rows, 0 not equal, largest relative deviation 0.0e+00 | 278 plates, 0 not equal, largest relative deviation 4.1e-14 | median 20.281 over 98 plates (no printed value declared) | passed |

What the points assume about the joins (checked, not part of 0.3):

| root | kept items | kept items without a partner | volume_pipeline_ml = v_stock, volume_ml = volume_pipeline_ml: failures | envelope = v_env: failures | footprint: failures | kept items per plate = published n_items: failures | items that are no row = published extras + absorbed: failures | names = stage 2's three-volume rows: failures | run status | result |
|---|---|---|---|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | 391 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | {"ok": 94, "partial": 1} | passed |
| first sealed set, iphone_v2 | 1320 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | {"ok": 276, "partial": 9} | passed |
| first sealed set, lidar_v3b nominal | 1309 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | {"ok": 275, "partial": 10} | passed |

R0 reproduces the two terms of docs/CONFIRM_ANATOMY.md section 4 (this module's value / the committed value of results/confirm_anatomy; medians over the kcal_pop plates):

| root | plates | V, volume term | R, calories-per-mL term | per-plate APE with exact calories per mL (path E at R0) | result |
|---|---|---|---|---|---|
| validation plates (iphone_v2) | 55 | +0.412593 / +0.412593 | -21.844886 / -21.844886 | 7.522797 / 7.522797 | reproduced |
| first sealed set, iphone_v2 | 98 | +10.152352 / +10.152352 | -7.336204 / -7.336204 | 14.605981 / 14.605981 | reproduced |
| first sealed set, lidar_v3b nominal | 98 | +7.643959 | -7.127950 | 11.445198 | no committed reference (CONFIRM_ANATOMY has no such set) |
<!-- end: kcal5_identity -->

The gate stops the stage when a point fails. Scoring went on only because it passed on all three roots, so R0 of every table below is the shipped chain's own calories, reproduced from its run JSON to the published precision (the verdict of (a) is in block `kcal5_expect` and in the list of section 5).

### 2.3 The proportionality question of 0.4 (expectation (b))

<!-- block: kcal5_prop -->
Data checks of 0.4 over the kept items of order step 1 (validation and the plates of the first sealed set without an item of a HOLD family; recorded in `prop5.json`).  The pipeline's pricing function (`foodscan.main._price`) was run on every kept item under a guard that refuses every model call, with the root's published cache.

(1) The pricing function on the items: mass rules, reproduction of the chain's kcal at the item's own mass volume, and exact proportionality in its own volume input (kcal at half and twice the mass volume).

| root | kept items | kcal present | kcal absent | kcal present, v_stock not above 0 | mass rule of the priced items | function = chain kcal (1e-9) | function proportional in its mass volume (1e-9) | cache misses |
|---|---|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | 391 | 388 | 3 | 0 | {"solid_material": 112, "envelope_bulk": 276} | 388 of 388 | 388 of 388 | kiwifruit |
| first sealed set, iphone_v2 | 168 | 167 | 1 | 0 | {"solid_material": 9, "envelope_bulk": 158} | 167 of 167 | 167 of 167 | none |
| first sealed set, lidar_v3b nominal | 172 | 170 | 2 | 0 | {"solid_material": 10, "envelope_bulk": 160} | 170 of 170 | 170 of 170 | none |

(2) The volume the pricing function takes (`mass_volume_ml`) over the volume the chain reports (`v_stock`), items with kcal present and v_stock above 0, by gate path:

| root | gate path | items | minimum | median | maximum | items with a factor other than 1 | distinct factors |
|---|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | carve | 286 | 1.000 | 1.000 | 1.280 | 80 | 2 |
| validation plates (iphone_v2) | plane | 102 | 1.115 | 1.198 | 2.000 | 102 | 97 |
| first sealed set, iphone_v2 | carve | 109 | 1.000 | 1.000 | 1.280 | 7 | 2 |
| first sealed set, iphone_v2 | plane | 58 | 1.122 | 1.234 | 2.000 | 58 | 56 |
| first sealed set, lidar_v3b nominal | carve | 98 | 1.000 | 1.000 | 1.280 | 8 | 2 |
| first sealed set, lidar_v3b nominal | plane | 72 | 1.107 | 1.209 | 2.000 | 72 | 70 |

(3) kcal / v_stock per name within a root (a name with two items or more; deviating = relative spread (max - min) / min above 1e-09), and the same for kcal / mass volume:

| root | names with 2 items or more | names whose kcal / v_stock deviates | largest relative spread | names whose kcal / mass volume deviates | largest relative spread |
|---|---|---|---|---|---|
| validation plates (iphone_v2) | 32 | 25 | 1.000 | 0 | 0.000 |
| first sealed set, iphone_v2 | 32 | 24 | 1.000 | 0 | 0.000 |
| first sealed set, lidar_v3b nominal | 31 | 25 | 1.000 | 0 | 0.000 |

(4) The formula kcal * V_X / v_stock against the pipeline's function at the mass volume mass_volume * V_X / v_stock (items with kcal present, v_stock and V_X above 0), per arm:

| root | arm | items | equal (1e-9) | largest relative difference |
|---|---|---|---|---|
| validation plates (iphone_v2) | CV | 388 | 388 | 4.1e-16 |
| validation plates (iphone_v2) | C2 | 388 | 388 | 3.9e-16 |
| validation plates (iphone_v2) | C1 | 388 | 388 | 4.5e-16 |
| validation plates (iphone_v2) | T2(C1) | 388 | 388 | 4.5e-16 |
| validation plates (iphone_v2) | T2(C2) | 388 | 388 | 3.9e-16 |
| first sealed set, iphone_v2 | CV | 165 | 165 | 3.1e-16 |
| first sealed set, iphone_v2 | C2 | 167 | 167 | 4.0e-16 |
| first sealed set, iphone_v2 | C1 | 167 | 167 | 4.1e-16 |
| first sealed set, iphone_v2 | T2(C1) | 167 | 167 | 4.1e-16 |
| first sealed set, iphone_v2 | T2(C2) | 167 | 167 | 4.0e-16 |
| first sealed set, lidar_v3b nominal | CV | 169 | 169 | 4.9e-16 |
| first sealed set, lidar_v3b nominal | C2 | 170 | 170 | 4.1e-16 |
| first sealed set, lidar_v3b nominal | C1 | 170 | 170 | 4.0e-16 |
| first sealed set, lidar_v3b nominal | T2(C1) | 170 | 170 | 4.0e-16 |
| first sealed set, lidar_v3b nominal | T2(C2) | 170 | 170 | 4.1e-16 |

(5) The names whose kcal / v_stock deviates, largest spread first (60 of 74 shown; all of them are in `prop5_names.csv`):

| root | name | items | on carve-path plates | on plane-path plates | kcal per mL, smallest | largest | relative spread | spread of kcal / mass volume | mass volume / v_stock, smallest | largest |
|---|---|---|---|---|---|---|---|---|---|---|
| val | cookie | 42 | 32 | 10 | 2.9520 | 5.9040 | 1.000 | 3.0e-16 | 1.000 | 2.000 |
| v3b_nom | fried chicken | 6 | 3 | 3 | 1.8561 | 3.7123 | 1.000 | 2.4e-16 | 1.000 | 2.000 |
| v3b_nom | chicken piece | 6 | 3 | 3 | 2.7222 | 5.4445 | 1.000 | 1.6e-16 | 1.000 | 2.000 |
| val | fritter | 33 | 25 | 8 | 1.6367 | 3.2735 | 1.000 | 4.1e-16 | 1.000 | 2.000 |
| main | fried chicken | 5 | 2 | 3 | 1.8561 | 3.7123 | 1.000 | 1.2e-16 | 1.000 | 2.000 |
| main | taco | 4 | 2 | 2 | 1.9680 | 3.9360 | 1.000 | 1.1e-16 | 1.000 | 2.000 |
| main | fritter | 19 | 12 | 7 | 1.6367 | 3.2411 | 0.980 | 2.7e-16 | 1.000 | 1.980 |
| main | gyoza | 3 | 1 | 2 | 1.5604 | 2.8950 | 0.855 | 0.0e+00 | 1.000 | 1.855 |
| main | fried cauliflower | 2 | 1 | 1 | 1.1423 | 1.9073 | 0.670 | 0.0e+00 | 1.000 | 1.670 |
| v3b_nom | dumpling | 4 | 0 | 4 | 0.6552 | 1.0734 | 0.638 | 2.1e-16 | 1.210 | 1.983 |
| main | dumpling | 3 | 0 | 3 | 0.6665 | 1.0825 | 0.624 | 0.0e+00 | 1.231 | 2.000 |
| val | meatball | 20 | 13 | 7 | 1.2847 | 1.8336 | 0.427 | 3.5e-16 | 1.000 | 1.427 |
| v3b_nom | fritter | 18 | 11 | 7 | 1.6367 | 2.3097 | 0.411 | 2.7e-16 | 1.000 | 1.411 |
| main | pie slice | 3 | 2 | 1 | 2.3384 | 3.2242 | 0.379 | 0.0e+00 | 1.000 | 1.379 |
| v3b_nom | cake | 2 | 1 | 1 | 1.1869 | 1.6077 | 0.355 | 0.0e+00 | 1.000 | 1.355 |
| v3b_nom | fried chicken chunks | 2 | 1 | 1 | 1.8561 | 2.4985 | 0.346 | 1.2e-16 | 1.000 | 1.346 |
| main | tortilla chips | 11 | 6 | 5 | 0.5192 | 0.6958 | 0.340 | 0.0e+00 | 1.000 | 1.340 |
| main | candy | 6 | 3 | 3 | 4.8520 | 6.3392 | 0.307 | 1.8e-16 | 1.000 | 1.307 |
| v3b_nom | toast | 8 | 6 | 2 | 0.7644 | 0.9803 | 0.282 | 1.5e-16 | 1.000 | 1.282 |
| v3b_nom | tortilla chips | 11 | 7 | 4 | 0.5192 | 0.6624 | 0.276 | 0.0e+00 | 1.000 | 1.276 |
| v3b_nom | livers | 4 | 1 | 3 | 1.0597 | 1.3486 | 0.273 | 2.1e-16 | 1.000 | 1.273 |
| main | potstickers | 4 | 3 | 1 | 1.6176 | 2.0525 | 0.269 | 1.4e-16 | 1.000 | 1.269 |
| val | tomato slice | 36 | 28 | 8 | 0.1370 | 0.1736 | 0.267 | 4.1e-16 | 1.000 | 1.267 |
| v3b_nom | candy | 6 | 3 | 3 | 4.8520 | 6.1468 | 0.267 | 3.7e-16 | 1.000 | 1.267 |
| main | chicken tenders | 2 | 1 | 1 | 2.0040 | 2.5065 | 0.251 | 0.0e+00 | 1.000 | 1.251 |
| main | shrimp | 4 | 1 | 3 | 0.7899 | 0.9856 | 0.248 | 1.4e-16 | 1.000 | 1.248 |
| v3b_nom | shrimp | 4 | 1 | 3 | 0.7899 | 0.9819 | 0.243 | 1.4e-16 | 1.000 | 1.243 |
| main | livers | 2 | 1 | 1 | 1.0597 | 1.3133 | 0.239 | 2.1e-16 | 1.000 | 1.239 |
| val | kiwi sliced | 12 | 9 | 3 | 0.4642 | 0.5746 | 0.238 | 2.4e-16 | 1.000 | 1.238 |
| main | chicken piece | 4 | 3 | 1 | 2.7222 | 3.3617 | 0.235 | 1.6e-16 | 1.000 | 1.235 |
| main | turnover | 2 | 0 | 2 | 1.6216 | 2.0024 | 0.235 | 1.6e-16 | 1.185 | 1.463 |
| val | sliced tomato | 10 | 6 | 4 | 0.1370 | 0.1689 | 0.233 | 2.0e-16 | 1.000 | 1.233 |
| main | cookie bar | 4 | 1 | 3 | 2.9963 | 3.6931 | 0.233 | 1.5e-16 | 1.000 | 1.233 |
| main | chicken nugget | 6 | 5 | 1 | 2.2703 | 2.7878 | 0.228 | 0.0e+00 | 1.000 | 1.228 |
| val | potato patty | 14 | 10 | 4 | 0.5710 | 0.6995 | 0.225 | 3.9e-16 | 1.000 | 1.225 |
| val | egg foo yung | 3 | 1 | 2 | 0.9439 | 1.1510 | 0.219 | 2.4e-16 | 1.000 | 1.219 |
| val | hashbrown | 14 | 13 | 1 | 1.3324 | 1.6245 | 0.219 | 3.3e-16 | 1.000 | 1.219 |
| val | muffin | 5 | 4 | 1 | 1.5000 | 1.8282 | 0.219 | 0.0e+00 | 1.000 | 1.219 |
| v3b_nom | chicken wing | 3 | 1 | 2 | 2.1741 | 2.6481 | 0.218 | 0.0e+00 | 1.000 | 1.218 |
| v3b_nom | taco | 3 | 1 | 2 | 1.9680 | 2.3901 | 0.215 | 0.0e+00 | 1.000 | 1.215 |
| main | bread | 3 | 2 | 1 | 0.7420 | 0.9009 | 0.214 | 1.5e-16 | 1.000 | 1.214 |
| val | raisin | 10 | 9 | 1 | 1.8329 | 2.2234 | 0.213 | 2.4e-16 | 1.000 | 1.213 |
| main | cheese slice | 2 | 1 | 1 | 3.4257 | 4.1463 | 0.210 | 1.3e-16 | 1.000 | 1.210 |
| val | meatballs | 6 | 3 | 3 | 1.2847 | 1.5546 | 0.210 | 3.5e-16 | 1.000 | 1.210 |
| v3b_nom | tempura | 4 | 2 | 2 | 1.0305 | 1.2455 | 0.209 | 2.2e-16 | 1.000 | 1.209 |
| v3b_nom | gyoza | 2 | 1 | 1 | 1.5604 | 1.8804 | 0.205 | 1.4e-16 | 1.000 | 1.205 |
| v3b_nom | cookie bar | 4 | 1 | 3 | 2.9963 | 3.6036 | 0.203 | 1.5e-16 | 1.000 | 1.203 |
| val | potato bread | 2 | 1 | 1 | 0.2604 | 0.3127 | 0.201 | 2.1e-16 | 1.000 | 1.201 |
| main | bread slice | 7 | 4 | 3 | 0.7420 | 0.8908 | 0.201 | 3.0e-16 | 1.000 | 1.201 |
| val | toast | 2 | 1 | 1 | 0.7644 | 0.9175 | 0.200 | 1.5e-16 | 1.000 | 1.200 |
| v3b_nom | chicken nugget | 5 | 4 | 1 | 2.2703 | 2.7248 | 0.200 | 3.9e-16 | 1.000 | 1.200 |
| val | persimmon | 5 | 2 | 3 | 0.4263 | 0.5016 | 0.177 | 1.3e-16 | 1.000 | 1.177 |
| v3b_nom | cheese slice | 2 | 1 | 1 | 3.4257 | 4.0085 | 0.170 | 1.3e-16 | 1.000 | 1.170 |
| val | falafel | 2 | 1 | 1 | 4.1120 | 4.8065 | 0.169 | 0.0e+00 | 1.000 | 1.169 |
| val | bread slice | 10 | 9 | 1 | 0.7420 | 0.8662 | 0.167 | 3.0e-16 | 1.000 | 1.167 |
| v3b_nom | bread slice | 5 | 3 | 2 | 0.7420 | 0.8606 | 0.160 | 3.0e-16 | 1.000 | 1.160 |
| main | crisp | 3 | 2 | 1 | 0.3096 | 0.3583 | 0.157 | 1.8e-16 | 1.000 | 1.157 |
| v3b_nom | crisp | 2 | 1 | 1 | 0.3096 | 0.3579 | 0.156 | 0.0e+00 | 1.000 | 1.156 |
| v3b_nom | bread | 3 | 2 | 1 | 0.7420 | 0.8525 | 0.149 | 1.5e-16 | 1.000 | 1.149 |
| main | cabbage | 3 | 2 | 1 | 0.1585 | 0.1807 | 0.140 | 0.0e+00 | 1.000 | 1.140 |
<!-- end: kcal5_prop -->

Reading, without softening. The pipeline's pricing function, run on every kept item with a price under a guard that refuses every model call, reproduces the chain's calories and is exactly proportional in the volume it takes, which is the item's own MASS volume; no item is priced by the thin-layer rule, so the proportional formula is the basis of every table. But expectation (b) asks for calories that are constant per name per REPORTED millilitre, and they are not: the chain prices its own mass volume, not the volume it reports and the scorer scores (section 1.1). On the carve path that mass volume is the carved volume, times 1.28 for items of kind `single`; on the plane path it is the raw envelope, while the reported volume is the underside-corrected envelope. Two items with the same name therefore have different calories per reported millilitre whenever their conversion factors differ, and expectation (b) FAILED. Calories per mass volume are constant per name; the block above gives both checks. The consequence for every table is reading 6 of section 1.2: on a plane-path plate the shipped chain's calories do not depend on its reported volume at all, so the tables of the volume arms answer "what if the arm's volume were the volume priced, each item keeping its own conversion factor", and that is all they answer.

## 3. Order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family

Per plate, per arm and per item only. The population of a table is the `kcal_pop` plates of its cell (reading 1 of section 1.2); the arms are the six of 0.4 and the same plates and the same draws serve every arm.

### 3.1 Path K (the chain's prices)

How to read the tables. Every arm changes only the volume that enters the chain's own price per reported millilitre of each item (reading 6 of section 1.2); names, prices and every item's conversion factor are the chain's. The paired difference to R0 is on the same plates and the same draws, so it is not the difference of two intervals. With this few plates a difference whose interval contains zero is not a finding. In the table of the two terms, R, the calories-per-mL term, is the same for every arm by construction (the chain's calories per reported millilitre are kept in every arm, reading 6); the arms differ in the volume term V and in the cross term X. A missed ground-truth item counts as an error of 100 in the per-item table and enters every arm alike.

<!-- block: step1_plates_K -->
Per-plate calorie error, path K (the chain's prices); order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  Median of 100 |P / T - 1| over the kcal_pop plates (P = the arm's calories over all kept items, T = the true calories over all scored items) with the 95 % percentile interval of the median (scenes as clusters, B = 10 000, seed 20261205, the same draws for every arm); the difference is the median of the arm minus the median of R0 on the same plates with its interval from the same draws.

**validation plates (iphone_v2)**: 55 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 55 | 26.3 [22.7, 32.4] | -22.7 | 30.4 | 31 | - |
| CV | 55 | 28.6 [23.4, 37.3] | -19.5 | 30.2 | 33 | 2.3 [-3.8, 9.1] |
| C2 | 55 | 28.1 [22.0, 33.8] | -27.5 | 32.0 | 35 | 1.8 [-3.9, 6.7] |
| C1 | 55 | 29.3 [20.6, 33.5] | -26.4 | 31.4 | 36 | 3.0 [-4.5, 5.7] |
| T2(C1) | 55 | 29.3 [20.6, 33.5] | -26.4 | 31.4 | 36 | 3.0 [-4.5, 5.7] |
| T2(C2) | 55 | 28.1 [22.0, 33.8] | -27.5 | 32.0 | 35 | 1.8 [-3.9, 6.7] |

**first sealed set, iphone_v2**: 27 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 27 | 23.8 [20.7, 32.9] | -12.1 | 31.6 | 30 | - |
| CV | 27 | 23.3 [20.7, 33.8] | -3.3 | 34.9 | 30 | -0.4 [-5.6, 6.2] |
| C2 | 27 | 26.6 [12.2, 32.4] | -12.1 | 29.9 | 33 | 2.9 [-8.7, 7.4] |
| C1 | 27 | 25.7 [14.5, 29.1] | -8.9 | 30.1 | 33 | 2.0 [-6.7, 5.6] |
| T2(C1) | 27 | 25.7 [18.4, 28.1] | -14.5 | 30.6 | 33 | 2.0 [-6.7, 5.2] |
| T2(C2) | 27 | 27.9 [19.0, 31.5] | -12.2 | 30.3 | 33 | 4.2 [-7.6, 7.8] |

**first sealed set, lidar_v3b nominal**: 27 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 27 | 21.8 [12.0, 32.2] | -2.5 | 27.2 | 44 | - |
| CV | 27 | 24.0 [19.7, 35.8] | +6.6 | 33.5 | 33 | 2.2 [0.0, 17.5] |
| C2 | 27 | 20.6 [10.6, 32.2] | -4.4 | 26.4 | 48 | -1.2 [-8.9, 6.5] |
| C1 | 27 | 20.5 [14.0, 32.4] | +1.1 | 27.4 | 48 | -1.2 [-6.8, 7.5] |
| T2(C1) | 27 | 20.5 [14.0, 36.6] | -4.5 | 27.4 | 48 | -1.2 [-7.6, 7.5] |
| T2(C2) | 27 | 18.8 [11.5, 32.2] | -7.7 | 26.9 | 52 | -3.0 [-9.7, 6.9] |
<!-- end: step1_plates_K -->

<!-- block: step1_items_K -->
Per-item calorie error, path K (the chain's prices); order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  Median of 100 |k / true_kcal - 1| over the scored items of the kcal_pop plates (a missed item counts 100), intervals with scenes as clusters (seed 20261205) and with family units as clusters (seed 20261204), the same draws for every arm; the difference is the paired difference of medians (arm minus R0).

**validation plates (iphone_v2)**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 226 | 28.4 [23.6, 37.7] | 28.4 [15.6, 61.4] | -14.4 | - | - |
| CV | 226 | 27.9 [19.5, 37.7] | 27.9 [9.8, 60.2] | -7.4 | -0.5 [-5.1, 3.2] | -0.5 [-8.1, 1.7] |
| C2 | 226 | 30.7 [25.2, 39.4] | 30.7 [19.2, 64.6] | -19.7 | 2.3 [-0.7, 6.5] | 2.3 [-2.0, 5.9] |
| C1 | 226 | 30.6 [22.4, 38.3] | 30.6 [15.0, 63.6] | -16.0 | 2.2 [-2.5, 5.1] | 2.2 [-5.3, 4.3] |
| T2(C1) | 226 | 30.6 [22.4, 38.3] | 30.6 [15.0, 63.6] | -16.0 | 2.2 [-2.5, 5.1] | 2.2 [-5.3, 4.3] |
| T2(C2) | 226 | 30.7 [25.2, 39.4] | 30.7 [19.2, 64.6] | -19.7 | 2.3 [-0.7, 6.5] | 2.3 [-2.0, 5.9] |

**first sealed set, iphone_v2**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 92 | 35.3 [28.5, 46.5] | 35.3 [25.1, 48.1] | -11.5 | - | - |
| CV | 92 | 40.1 [33.1, 47.7] | 40.1 [33.5, 47.6] | -6.4 | 4.8 [0.0, 11.1] | 4.8 [-2.1, 11.6] |
| C2 | 92 | 31.2 [25.4, 46.2] | 31.2 [22.0, 49.0] | -12.7 | -4.1 [-8.8, 4.3] | -4.1 [-8.6, 8.5] |
| C1 | 92 | 30.9 [26.2, 44.4] | 30.9 [24.9, 47.3] | -10.7 | -4.4 [-8.4, 6.4] | -4.4 [-7.2, 7.5] |
| T2(C1) | 92 | 31.1 [26.2, 46.3] | 31.1 [24.9, 56.0] | -10.7 | -4.1 [-8.0, 7.9] | -4.1 [-6.9, 9.2] |
| T2(C2) | 92 | 31.3 [25.4, 48.3] | 31.3 [22.0, 55.0] | -12.7 | -4.0 [-8.5, 9.1] | -4.0 [-8.3, 10.3] |

**first sealed set, lidar_v3b nominal**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 92 | 36.2 [30.5, 41.0] | 36.2 [31.4, 45.5] | -5.7 | - | - |
| CV | 92 | 39.1 [32.5, 46.6] | 39.1 [32.5, 49.3] | -1.0 | 2.9 [-2.0, 10.8] | 2.9 [-4.1, 14.0] |
| C2 | 92 | 34.5 [25.7, 41.9] | 34.5 [25.3, 43.2] | -8.4 | -1.7 [-8.0, 3.7] | -1.7 [-7.5, 3.2] |
| C1 | 92 | 35.7 [28.2, 42.4] | 35.7 [28.2, 45.5] | -5.8 | -0.5 [-5.4, 2.8] | -0.5 [-4.6, 3.2] |
| T2(C1) | 92 | 36.0 [28.2, 49.3] | 36.0 [28.2, 52.9] | -5.8 | -0.2 [-5.3, 7.6] | -0.2 [-4.5, 12.5] |
| T2(C2) | 92 | 34.5 [25.7, 44.3] | 34.5 [25.3, 53.0] | -8.4 | -1.7 [-8.0, 4.6] | -1.7 [-7.4, 10.4] |
<!-- end: step1_items_K -->

<!-- block: step1_terms_K -->
The two terms of docs/CONFIRM_ANATOMY.md section 4 per arm, path K (the chain's prices); order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  Percent of the plate's true calories; V = volume term, R = calories-per-mL term, X = cross term, M = missed items, E = kept items that no truth item owns; the terms add up to the signed plate error exactly (largest deviation in the last column).  Medians over plates [scene CI]; the means add up, the medians do not.

**validation plates (iphone_v2)**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 0.4 [-1.1, 4.5] | -21.8 [-30.1, -13.4] | -0.6 | +0.0 | +0.0 | -22.7 | 3.7e-14 |
| CV | 7.7 [4.5, 11.2] | -21.8 [-30.1, -13.4] | -1.5 | +0.0 | +0.0 | -19.5 | 3.0e-14 |
| C2 | -8.1 [-9.3, -4.1] | -21.8 [-30.1, -13.4] | +1.2 | +0.0 | +0.0 | -27.5 | 3.7e-14 |
| C1 | -3.8 [-4.8, -1.5] | -21.8 [-30.1, -13.4] | +0.2 | +0.0 | +0.0 | -26.4 | 3.0e-14 |
| T2(C1) | -3.8 [-4.8, -1.5] | -21.8 [-30.1, -13.4] | +0.2 | +0.0 | +0.0 | -26.4 | 3.0e-14 |
| T2(C2) | -8.1 [-9.3, -4.1] | -21.8 [-30.1, -13.4] | +1.2 | +0.0 | +0.0 | -27.5 | 3.7e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +0.8 | -19.5 | -0.7 | +0.0 | -0.0 | -19.5 |
| CV | +7.5 | -19.5 | -1.7 | +0.0 | -0.0 | -13.7 |
| C2 | -7.4 | -19.5 | +1.5 | +0.0 | +0.0 | -25.4 |
| C1 | -4.0 | -19.5 | +0.8 | +0.0 | +0.0 | -22.7 |
| T2(C1) | -4.0 | -19.5 | +0.8 | +0.0 | +0.0 | -22.7 |
| T2(C2) | -7.4 | -19.5 | +1.5 | +0.0 | +0.0 | -25.4 |

**first sealed set, iphone_v2**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 18.0 [8.1, 23.4] | -21.8 [-30.2, 0.2] | -3.6 | +0.0 | +0.0 | -12.1 | 3.9e-14 |
| CV | 20.0 [15.9, 33.4] | -21.8 [-30.2, 0.2] | -5.1 | +0.0 | +0.0 | -3.3 | 3.9e-14 |
| C2 | 4.9 [-0.3, 16.9] | -21.8 [-30.2, 0.2] | -1.1 | +0.0 | +0.0 | -12.1 | 2.8e-14 |
| C1 | 10.0 [4.6, 18.4] | -21.8 [-30.2, 0.2] | -2.0 | +0.0 | +0.0 | -8.9 | 2.8e-14 |
| T2(C1) | 6.1 [3.2, 10.4] | -21.8 [-30.2, 0.2] | -1.4 | +0.0 | +0.0 | -14.5 | 2.0e-14 |
| T2(C2) | 2.1 [-0.3, 5.6] | -21.8 [-30.2, 0.2] | -0.9 | +0.0 | +0.0 | -12.2 | 2.5e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +16.5 | -10.4 | -9.1 | +0.0 | +3.2 | +0.3 |
| CV | +24.6 | -10.4 | -9.3 | +0.0 | +2.5 | +7.5 |
| C2 | +9.4 | -10.4 | -8.9 | +0.0 | +3.2 | -6.7 |
| C1 | +12.8 | -10.4 | -9.0 | +0.0 | +3.0 | -3.5 |
| T2(C1) | +6.7 | -10.4 | -3.8 | +0.0 | +3.0 | -4.5 |
| T2(C2) | +3.3 | -10.4 | -3.8 | +0.0 | +3.2 | -7.6 |

**first sealed set, lidar_v3b nominal**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 19.4 [10.1, 35.2] | -17.8 [-32.4, 1.2] | -3.9 | +0.0 | +0.0 | -2.5 | 3.4e-14 |
| CV | 31.3 [20.9, 44.6] | -17.8 [-32.4, 1.2] | -6.0 | +0.0 | +0.0 | +6.6 | 3.4e-14 |
| C2 | 14.3 [6.1, 24.5] | -17.8 [-32.4, 1.2] | -3.8 | +0.0 | +0.0 | -4.4 | 3.2e-14 |
| C1 | 16.1 [10.0, 27.9] | -17.8 [-32.4, 1.2] | -4.6 | +0.0 | +0.0 | +1.1 | 2.2e-14 |
| T2(C1) | 11.9 [7.8, 21.0] | -17.8 [-32.4, 1.2] | -3.0 | +0.0 | +0.0 | -4.5 | 2.2e-14 |
| T2(C2) | 8.9 [3.5, 18.0] | -17.8 [-32.4, 1.2] | -2.4 | +0.0 | +0.0 | -7.7 | 3.2e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +21.6 | -12.2 | -9.2 | +0.0 | +2.8 | +3.0 |
| CV | +32.3 | -12.2 | -10.8 | +0.0 | +2.3 | +11.6 |
| C2 | +16.9 | -12.2 | -8.6 | +0.0 | +2.8 | -1.2 |
| C1 | +20.4 | -12.2 | -9.1 | +0.0 | +2.7 | +1.7 |
| T2(C1) | +13.2 | -12.2 | -3.0 | +0.0 | +2.7 | +0.7 |
| T2(C2) | +9.9 | -12.2 | -2.7 | +0.0 | +2.8 | -2.1 |
<!-- end: step1_terms_K -->

### 3.2 Path E (exact calories per mL)

How to read the tables. Path E replaces the chain's calories per millilitre of every found row by the true ones (`true_kcal / V_g`), so the arm's volume is the only error of a found item; a kept item that is no row keeps its path-K value. It shows what the volume arm alone would give if every found item were named and priced without error. Path E is no pipeline: it uses the truth.

<!-- block: step1_plates_E -->
Per-plate calorie error, path E (exact calories per mL); order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  Median of 100 |P / T - 1| over the kcal_pop plates (P = the arm's calories over all kept items, T = the true calories over all scored items) with the 95 % percentile interval of the median (scenes as clusters, B = 10 000, seed 20261205, the same draws for every arm); the difference is the median of the arm minus the median of R0 on the same plates with its interval from the same draws.

**validation plates (iphone_v2)**: 55 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 55 | 7.5 [4.7, 9.3] | +0.4 | 8.1 | 95 | - |
| CV | 55 | 9.5 [6.5, 12.0] | +7.7 | 10.5 | 89 | 2.0 [0.1, 5.4] |
| C2 | 55 | 8.3 [5.1, 9.3] | -8.1 | 8.8 | 95 | 0.8 [-2.6, 4.2] |
| C1 | 55 | 4.7 [3.8, 6.5] | -3.8 | 6.7 | 96 | -2.9 [-4.8, 1.1] |
| T2(C1) | 55 | 4.7 [3.8, 6.5] | -3.8 | 6.7 | 96 | -2.9 [-4.8, 1.1] |
| T2(C2) | 55 | 8.3 [5.1, 9.3] | -8.1 | 8.8 | 95 | 0.8 [-2.6, 4.2] |

**first sealed set, iphone_v2**: 27 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 27 | 18.8 [9.3, 23.8] | +18.8 | 20.2 | 59 | - |
| CV | 27 | 23.8 [18.0, 33.4] | +23.8 | 27.4 | 44 | 5.0 [0.0, 15.4] |
| C2 | 27 | 8.0 [5.6, 18.0] | +6.9 | 15.2 | 70 | -10.8 [-14.3, -1.6] |
| C1 | 27 | 10.4 [6.4, 22.3] | +10.4 | 17.3 | 67 | -8.4 [-11.9, 1.1] |
| T2(C1) | 27 | 7.1 [4.6, 11.8] | +6.4 | 11.2 | 81 | -11.7 [-16.3, -3.2] |
| T2(C2) | 27 | 5.6 [2.6, 8.3] | +2.6 | 9.3 | 85 | -13.2 [-18.1, -3.9] |

**first sealed set, lidar_v3b nominal**: 27 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 27 | 20.9 [13.2, 35.4] | +20.9 | 26.5 | 48 | - |
| CV | 27 | 31.8 [24.3, 44.6] | +31.8 | 36.6 | 26 | 10.8 [0.0, 23.6] |
| C2 | 27 | 16.8 [8.9, 25.9] | +16.8 | 20.1 | 59 | -4.1 [-13.9, 0.4] |
| C1 | 27 | 20.2 [11.6, 27.9] | +20.2 | 23.7 | 48 | -0.7 [-9.4, 5.9] |
| T2(C1) | 27 | 13.0 [8.2, 21.0] | +13.0 | 16.5 | 63 | -7.9 [-17.6, 2.2] |
| T2(C2) | 27 | 10.6 [4.8, 18.0] | +10.6 | 13.1 | 78 | -10.3 [-21.4, -1.1] |
<!-- end: step1_plates_E -->

<!-- block: step1_items_E -->
Per-item calorie error, path E (exact calories per mL); order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  Median of 100 |k / true_kcal - 1| over the scored items of the kcal_pop plates (a missed item counts 100), intervals with scenes as clusters (seed 20261205) and with family units as clusters (seed 20261204), the same draws for every arm; the difference is the paired difference of medians (arm minus R0).

**validation plates (iphone_v2)**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 226 | 9.1 [7.8, 10.5] | 9.1 [7.8, 10.8] | +0.9 | - | - |
| CV | 226 | 10.1 [8.1, 12.2] | 10.1 [8.1, 11.4] | +7.4 | 0.9 [-0.3, 2.6] | 0.9 [0.1, 1.3] |
| C2 | 226 | 9.3 [8.2, 10.9] | 9.3 [8.2, 10.7] | -7.0 | 0.2 [-1.6, 2.1] | 0.2 [-1.6, 1.6] |
| C1 | 226 | 6.9 [6.1, 8.1] | 6.9 [6.0, 8.3] | -3.0 | -2.2 [-3.8, -0.5] | -2.2 [-3.4, -1.2] |
| T2(C1) | 226 | 6.9 [6.1, 8.1] | 6.9 [6.0, 8.3] | -3.0 | -2.2 [-3.8, -0.5] | -2.2 [-3.4, -1.2] |
| T2(C2) | 226 | 9.3 [8.2, 10.9] | 9.3 [8.2, 10.7] | -7.0 | 0.2 [-1.6, 2.1] | 0.2 [-1.6, 1.6] |

**first sealed set, iphone_v2**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 92 | 21.8 [14.0, 24.9] | 21.8 [11.3, 35.2] | +17.8 | - | - |
| CV | 92 | 25.6 [22.7, 34.1] | 25.6 [18.0, 40.3] | +25.2 | 3.8 [0.6, 14.6] | 3.8 [1.4, 12.3] |
| C2 | 92 | 11.2 [8.3, 15.0] | 11.2 [7.6, 26.2] | +6.0 | -10.6 [-14.4, -1.9] | -10.6 [-14.9, 0.9] |
| C1 | 92 | 13.6 [10.1, 16.9] | 13.6 [7.9, 31.5] | +11.6 | -8.3 [-12.0, -0.2] | -8.3 [-11.9, 2.5] |
| T2(C1) | 92 | 11.8 [7.8, 15.8] | 11.8 [7.9, 16.5] | +7.2 | -10.0 [-13.9, -1.6] | -10.0 [-20.9, 0.9] |
| T2(C2) | 92 | 10.5 [7.9, 13.6] | 10.5 [7.6, 14.9] | +3.3 | -11.3 [-15.2, -3.0] | -11.3 [-22.4, -0.2] |

**first sealed set, lidar_v3b nominal**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 92 | 19.5 [16.8, 27.9] | 19.5 [12.7, 52.0] | +18.1 | - | - |
| CV | 92 | 33.9 [23.3, 45.2] | 33.9 [20.2, 59.6] | +32.0 | 14.4 [3.6, 22.1] | 14.4 [3.6, 20.1] |
| C2 | 92 | 14.7 [11.1, 18.6] | 14.7 [9.5, 40.6] | +14.2 | -4.8 [-10.3, -2.0] | -4.8 [-11.8, 0.0] |
| C1 | 92 | 18.1 [13.2, 23.2] | 18.1 [10.6, 43.9] | +17.6 | -1.4 [-6.7, 2.4] | -1.4 [-7.0, 3.6] |
| T2(C1) | 92 | 14.9 [10.6, 19.3] | 14.9 [9.7, 19.3] | +12.7 | -4.6 [-12.0, -0.3] | -4.6 [-37.3, 0.3] |
| T2(C2) | 92 | 12.3 [9.5, 14.8] | 12.3 [8.7, 15.2] | +10.2 | -7.2 [-14.7, -3.5] | -7.2 [-40.2, -2.3] |
<!-- end: step1_items_E -->

<!-- block: step1_terms_E -->
The two terms of docs/CONFIRM_ANATOMY.md section 4 per arm, path E (exact calories per mL); order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  Percent of the plate's true calories; V = volume term, R = calories-per-mL term, X = cross term, M = missed items, E = kept items that no truth item owns; the terms add up to the signed plate error exactly (largest deviation in the last column).  Medians over plates [scene CI]; the means add up, the medians do not.

**validation plates (iphone_v2)**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 0.4 [-1.1, 4.5] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +0.4 | 4.1e-14 |
| CV | 7.7 [4.5, 11.2] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +7.7 | 4.1e-14 |
| C2 | -8.1 [-9.3, -4.1] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | -8.1 | 2.4e-14 |
| C1 | -3.8 [-4.8, -1.5] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | -3.8 | 3.9e-14 |
| T2(C1) | -3.8 [-4.8, -1.5] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | -3.8 | 3.9e-14 |
| T2(C2) | -8.1 [-9.3, -4.1] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | -8.1 | 2.4e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +0.8 | +0.0 | +0.0 | +0.0 | +0.0 | +0.8 |
| CV | +7.5 | +0.0 | +0.0 | +0.0 | +0.0 | +7.5 |
| C2 | -7.4 | +0.0 | +0.0 | +0.0 | +0.0 | -7.4 |
| C1 | -4.0 | -0.0 | +0.0 | +0.0 | -0.0 | -4.0 |
| T2(C1) | -4.0 | -0.0 | +0.0 | +0.0 | -0.0 | -4.0 |
| T2(C2) | -7.4 | +0.0 | +0.0 | +0.0 | +0.0 | -7.4 |

**first sealed set, iphone_v2**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 18.0 [8.1, 23.4] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +18.8 | 3.6e-14 |
| CV | 20.0 [15.9, 33.4] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +23.8 | 2.8e-14 |
| C2 | 4.9 [-0.3, 16.9] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +6.9 | 3.6e-14 |
| C1 | 10.0 [4.6, 18.4] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +10.4 | 3.5e-14 |
| T2(C1) | 6.1 [3.2, 10.4] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +6.4 | 3.5e-14 |
| T2(C2) | 2.1 [-0.3, 5.6] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +2.6 | 3.6e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +16.5 | +0.0 | +0.0 | +0.0 | +3.2 | +19.7 |
| CV | +24.6 | +0.0 | +0.0 | +0.0 | +2.5 | +27.1 |
| C2 | +9.4 | +0.0 | +0.0 | +0.0 | +3.2 | +12.6 |
| C1 | +12.8 | +0.0 | +0.0 | +0.0 | +3.0 | +15.8 |
| T2(C1) | +6.7 | +0.0 | +0.0 | +0.0 | +3.0 | +9.6 |
| T2(C2) | +3.3 | +0.0 | +0.0 | +0.0 | +3.2 | +6.6 |

**first sealed set, lidar_v3b nominal**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 19.4 [10.1, 35.2] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +20.9 | 3.9e-14 |
| CV | 31.3 [20.9, 44.6] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +31.8 | 3.0e-14 |
| C2 | 14.3 [6.1, 24.5] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +16.8 | 3.9e-14 |
| C1 | 16.1 [10.0, 27.9] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +20.2 | 3.6e-14 |
| T2(C1) | 11.9 [7.8, 21.0] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +13.0 | 2.5e-14 |
| T2(C2) | 8.9 [3.5, 18.0] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +10.6 | 3.9e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +21.6 | +0.0 | +0.0 | +0.0 | +2.8 | +24.4 |
| CV | +32.3 | +0.0 | +0.0 | +0.0 | +2.3 | +34.5 |
| C2 | +16.9 | -0.0 | +0.0 | +0.0 | +2.8 | +19.7 |
| C1 | +20.4 | +0.0 | +0.0 | +0.0 | +2.7 | +23.0 |
| T2(C1) | +13.2 | +0.0 | +0.0 | +0.0 | +2.7 | +15.9 |
| T2(C2) | +9.9 | -0.0 | +0.0 | +0.0 | +2.8 | +12.7 |
<!-- end: step1_terms_E -->

### 3.3 Special cases of 0.4 and cross-checks

The counts say how many items took each special case of 0.4 (calories absent, the median rule, a volume of the arm that is not above zero) and how many kept items the thin cap of T2 changes. The cross-checks compare the volumes of the arms of every scored item with stage 4's committed rows and the plate volume totals with stage 2's tables; a failed cross-check would be reported here and no number would be used without being read.

<!-- block: step1_counts -->
Special cases of 0.4 and items counted; order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family.  `loaded` = every kept item of the loaded plates of the root (the set of the median rule), `kcal_pop` = the kept items of the kcal_pop plates.  kcal absent = the chain priced nothing (0 in every arm); the median rule = kcal present, v_stock not above 0, V_X above 0 (the item takes the median calories per mL of its name; no_name = 0 because no other item carries the name); V_X not above 0 = kcal present, the arm's volume is zero, negative or not finite (0 calories).  Path K counts; path E changes only the found rows.

**validation plates (iphone_v2)**

| arm | loaded: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kcal_pop: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kept items the thin cap changes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CV | 391 | 3 | 0 | 0 | 0 | 226 | 0 | 0 | 0 | 0 | - |
| C2 | 391 | 3 | 0 | 0 | 0 | 226 | 0 | 0 | 0 | 0 | - |
| C1 | 391 | 3 | 0 | 0 | 0 | 226 | 0 | 0 | 0 | 0 | - |
| T2(C1) | 391 | 3 | 0 | 0 | 0 | 226 | 0 | 0 | 0 | 0 | 0 |
| T2(C2) | 391 | 3 | 0 | 0 | 0 | 226 | 0 | 0 | 0 | 0 | 0 |

**first sealed set, iphone_v2**

| arm | loaded: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kcal_pop: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kept items the thin cap changes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CV | 168 | 1 | 0 | 0 | 2 | 104 | 1 | 0 | 0 | 0 | - |
| C2 | 168 | 1 | 0 | 0 | 0 | 104 | 1 | 0 | 0 | 0 | - |
| C1 | 168 | 1 | 0 | 0 | 0 | 104 | 1 | 0 | 0 | 0 | - |
| T2(C1) | 168 | 1 | 0 | 0 | 0 | 104 | 1 | 0 | 0 | 0 | 9 |
| T2(C2) | 168 | 1 | 0 | 0 | 0 | 104 | 1 | 0 | 0 | 0 | 9 |

**first sealed set, lidar_v3b nominal**

| arm | loaded: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kcal_pop: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kept items the thin cap changes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CV | 172 | 2 | 0 | 0 | 1 | 105 | 1 | 0 | 0 | 0 | - |
| C2 | 172 | 2 | 0 | 0 | 0 | 105 | 1 | 0 | 0 | 0 | - |
| C1 | 172 | 2 | 0 | 0 | 0 | 105 | 1 | 0 | 0 | 0 | - |
| T2(C1) | 172 | 2 | 0 | 0 | 0 | 105 | 1 | 0 | 0 | 0 | 9 |
| T2(C2) | 172 | 2 | 0 | 0 | 0 | 105 | 1 | 0 | 0 | 0 | 9 |
<!-- end: step1_counts -->

<!-- block: step1_checks -->
Cross-checks of the arms against the committed files of stages 2 and 4 (not part of 0.3): volumes of the arms of every scored item against stage 4's rows, plate volume totals against stage 2's tables.

| check | n | result | largest relative difference |
|---|---|---|---|
| volume_val | - | passed | - |
| thin_rows_val | 381 | passed | 0.0e+00 |
| thin_rows_main | 149 | passed | 0.0e+00 |
| thin_rows_v3b_nom | 149 | passed | 0.0e+00 |
<!-- end: step1_checks -->

## 4. Order step 2: all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows

Sections 4 to 7 were written after order step 2 had been scored and committed. Order step 2 was run only after the files of order step 1 and the derived tables of the plates with an item of a HOLD family had each been committed on their own (the commit order of the repository shows it). The identity gate of 0.3 was run over every plate of the three roots that has a published calorie error, the plates added here included (block `kcal5_identity`), and the proportionality record is that of order step 1. The population of a table is the `kcal_pop` plates of the root among all plates of the first sealed set; the plate counts are in the plate tables. Only these tables are comparable with the published per-plate calorie error of the first sealed test, and only these judge the expectations (c), (d) and (f) (reading 12 of section 1.2). Per plate, per arm and per item only: no table by family exists and no row of a HOLD family is printed.

### 4.1 Path K (the chain's prices)

The tables are read as in 3.1.

<!-- block: step2_plates_K -->
Per-plate calorie error, path K (the chain's prices); all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  Median of 100 |P / T - 1| over the kcal_pop plates (P = the arm's calories over all kept items, T = the true calories over all scored items) with the 95 % percentile interval of the median (scenes as clusters, B = 10 000, seed 20261205, the same draws for every arm); the difference is the median of the arm minus the median of R0 on the same plates with its interval from the same draws.

**first sealed set, iphone_v2**: 98 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 98 | 23.3 [20.6, 28.5] | -2.6 | 30.1 | 39 | - |
| CV | 98 | 23.4 [20.7, 28.9] | +6.2 | 32.1 | 39 | 0.1 [-3.0, 3.9] |
| C2 | 98 | 23.5 [19.7, 26.6] | -10.2 | 27.8 | 42 | 0.1 [-4.7, 3.0] |
| C1 | 98 | 23.0 [18.5, 27.1] | -7.0 | 28.2 | 43 | -0.3 [-4.5, 2.2] |
| T2(C1) | 98 | 23.2 [18.5, 26.1] | -7.2 | 28.5 | 43 | -0.2 [-4.7, 2.5] |
| T2(C2) | 98 | 23.0 [19.8, 27.9] | -12.1 | 28.2 | 42 | -0.3 [-5.0, 3.1] |

**first sealed set, lidar_v3b nominal**: 98 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 98 | 20.3 [16.6, 24.6] | -3.6 | 25.7 | 49 | - |
| CV | 98 | 22.0 [17.5, 30.4] | +6.2 | 29.0 | 45 | 1.7 [-0.1, 7.4] |
| C2 | 98 | 20.5 [15.3, 24.6] | -4.3 | 24.0 | 47 | 0.3 [-3.3, 3.6] |
| C1 | 98 | 19.1 [15.2, 26.1] | -0.6 | 24.4 | 51 | -1.2 [-3.4, 3.6] |
| T2(C1) | 98 | 19.1 [15.2, 24.7] | -3.0 | 24.4 | 51 | -1.2 [-3.5, 3.1] |
| T2(C2) | 98 | 20.3 [15.3, 23.9] | -4.6 | 24.1 | 48 | 0.0 [-3.8, 3.2] |
<!-- end: step2_plates_K -->

<!-- block: step2_items_K -->
Per-item calorie error, path K (the chain's prices); all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  Median of 100 |k / true_kcal - 1| over the scored items of the kcal_pop plates (a missed item counts 100), intervals with scenes as clusters (seed 20261205) and with family units as clusters (seed 20261204), the same draws for every arm; the difference is the paired difference of medians (arm minus R0).

**first sealed set, iphone_v2**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 368 | 37.6 [34.5, 43.2] | 37.6 [28.5, 50.4] | -3.9 | - | - |
| CV | 368 | 41.3 [36.3, 45.7] | 41.3 [32.4, 50.3] | -0.2 | 3.7 [0.0, 5.9] | 3.7 [-1.7, 5.5] |
| C2 | 368 | 35.5 [31.1, 43.9] | 35.5 [25.5, 47.9] | -11.9 | -2.1 [-5.6, 2.0] | -2.1 [-6.7, 2.2] |
| C1 | 368 | 36.7 [30.8, 44.0] | 36.7 [26.2, 49.4] | -9.4 | -1.0 [-5.1, 2.4] | -1.0 [-5.7, 2.2] |
| T2(C1) | 368 | 39.3 [31.6, 46.5] | 39.3 [26.3, 52.0] | -9.4 | 1.7 [-3.9, 5.9] | 1.7 [-5.4, 7.5] |
| T2(C2) | 368 | 38.3 [31.3, 45.9] | 38.3 [25.7, 52.4] | -11.9 | 0.7 [-4.5, 4.9] | 0.7 [-6.3, 7.0] |

**first sealed set, lidar_v3b nominal**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 368 | 37.3 [32.2, 42.4] | 37.3 [27.0, 48.8] | -10.5 | - | - |
| CV | 368 | 40.6 [35.2, 46.2] | 40.6 [32.2, 48.4] | -4.2 | 3.3 [0.7, 6.4] | 3.3 [-1.1, 8.0] |
| C2 | 368 | 36.7 [31.7, 41.9] | 36.7 [26.1, 45.3] | -9.5 | -0.6 [-3.6, 2.1] | -0.6 [-3.7, 1.6] |
| C1 | 368 | 36.1 [31.4, 41.2] | 36.1 [27.5, 45.2] | -7.4 | -1.2 [-3.3, 1.5] | -1.2 [-3.3, 1.5] |
| T2(C1) | 368 | 37.1 [31.4, 43.0] | 37.1 [27.5, 51.1] | -7.7 | -0.2 [-2.8, 2.5] | -0.2 [-3.0, 5.3] |
| T2(C2) | 368 | 36.9 [31.8, 42.8] | 36.9 [26.2, 50.0] | -9.6 | -0.4 [-3.3, 2.7] | -0.4 [-3.5, 4.3] |
<!-- end: step2_items_K -->

<!-- block: step2_terms_K -->
The two terms of docs/CONFIRM_ANATOMY.md section 4 per arm, path K (the chain's prices); all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  Percent of the plate's true calories; V = volume term, R = calories-per-mL term, X = cross term, M = missed items, E = kept items that no truth item owns; the terms add up to the signed plate error exactly (largest deviation in the last column).  Medians over plates [scene CI]; the means add up, the medians do not.

**first sealed set, iphone_v2**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 10.2 [6.8, 15.7] | -7.3 [-14.8, -0.9] | -1.8 | +0.0 | +0.0 | -2.6 | 4.3e-14 |
| CV | 15.6 [12.8, 19.5] | -7.3 [-14.8, -0.9] | -1.9 | +0.0 | +0.0 | +6.2 | 4.3e-14 |
| C2 | 1.0 [-1.6, 4.6] | -7.3 [-14.8, -0.9] | -1.0 | +0.0 | +0.0 | -10.2 | 4.3e-14 |
| C1 | 4.4 [1.6, 7.4] | -7.3 [-14.8, -0.9] | -0.8 | +0.0 | +0.0 | -7.0 | 4.3e-14 |
| T2(C1) | 2.9 [-0.1, 5.7] | -7.3 [-14.8, -0.9] | -0.4 | +0.0 | +0.0 | -7.2 | 4.3e-14 |
| T2(C2) | -0.3 [-2.9, 1.4] | -7.3 [-14.8, -0.9] | -0.4 | +0.0 | +0.0 | -12.1 | 4.3e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +12.0 | -0.8 | -5.1 | +0.0 | +0.9 | +7.1 |
| CV | +18.3 | -0.8 | -5.2 | +0.0 | +0.7 | +13.0 |
| C2 | +3.9 | -0.8 | -5.5 | +0.0 | +0.9 | -1.4 |
| C1 | +7.2 | -0.8 | -5.5 | +0.0 | +0.8 | +1.9 |
| T2(C1) | +3.4 | -0.8 | -2.3 | +0.0 | +0.8 | +1.3 |
| T2(C2) | +0.2 | -0.8 | -2.4 | +0.0 | +0.9 | -2.0 |

**first sealed set, lidar_v3b nominal**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 7.6 [2.5, 11.1] | -7.1 [-11.8, -0.7] | -1.7 | +0.0 | +0.0 | -3.6 | 5.7e-14 |
| CV | 14.0 [10.0, 20.0] | -7.1 [-11.8, -0.7] | -1.2 | +0.0 | +0.0 | +6.2 | 5.7e-14 |
| C2 | 3.9 [1.4, 7.0] | -7.1 [-11.8, -0.7] | -2.0 | +0.0 | +0.0 | -4.3 | 5.0e-14 |
| C1 | 5.9 [3.9, 9.1] | -7.1 [-11.8, -0.7] | -1.8 | +0.0 | +0.0 | -0.6 | 4.3e-14 |
| T2(C1) | 5.5 [3.7, 7.7] | -7.1 [-11.8, -0.7] | -0.9 | +0.0 | +0.0 | -3.0 | 4.3e-14 |
| T2(C2) | 2.9 [1.3, 5.1] | -7.1 [-11.8, -0.7] | -0.9 | +0.0 | +0.0 | -4.6 | 5.0e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +11.9 | -2.8 | -5.7 | +0.0 | +0.8 | +4.2 |
| CV | +18.6 | -2.8 | -6.2 | +0.0 | +0.6 | +10.3 |
| C2 | +8.6 | -2.8 | -5.7 | +0.0 | +0.8 | +0.9 |
| C1 | +10.8 | -2.8 | -5.8 | +0.0 | +0.7 | +2.9 |
| T2(C1) | +6.3 | -2.8 | -1.9 | +0.0 | +0.7 | +2.3 |
| T2(C2) | +4.1 | -2.8 | -1.9 | +0.0 | +0.8 | +0.2 |
<!-- end: step2_terms_K -->

### 4.2 Path E (exact calories per mL)

The tables are read as in 3.2.

<!-- block: step2_plates_E -->
Per-plate calorie error, path E (exact calories per mL); all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  Median of 100 |P / T - 1| over the kcal_pop plates (P = the arm's calories over all kept items, T = the true calories over all scored items) with the 95 % percentile interval of the median (scenes as clusters, B = 10 000, seed 20261205, the same draws for every arm); the difference is the median of the arm minus the median of R0 on the same plates with its interval from the same draws.

**first sealed set, iphone_v2**: 98 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 98 | 14.6 [9.7, 17.6] | +11.5 | 16.6 | 68 | - |
| CV | 98 | 16.2 [13.7, 19.9] | +15.8 | 20.2 | 60 | 1.6 [0.0, 6.3] |
| C2 | 98 | 7.5 [5.8, 9.9] | +1.4 | 12.1 | 83 | -7.1 [-9.7, -2.3] |
| C1 | 98 | 7.9 [6.7, 10.1] | +4.7 | 12.8 | 82 | -6.7 [-8.5, -2.1] |
| T2(C1) | 98 | 7.0 [5.8, 8.2] | +3.1 | 9.8 | 89 | -7.6 [-10.2, -3.0] |
| T2(C2) | 98 | 6.8 [5.4, 8.7] | -0.1 | 9.5 | 89 | -7.9 [-10.6, -3.1] |

**first sealed set, lidar_v3b nominal**: 98 kcal_pop plates

| arm | plates | median per-plate error, % [95 % CI] | signed median, % | mean, % | within 20 %, % of plates | difference to R0, points [95 % CI] |
|---|---|---|---|---|---|---|
| R0 | 98 | 11.4 [9.6, 15.0] | +8.7 | 18.3 | 68 | - |
| CV | 98 | 16.7 [12.5, 23.6] | +14.5 | 23.4 | 56 | 5.2 [1.0, 10.2] |
| C2 | 98 | 8.7 [6.3, 10.5] | +4.4 | 14.4 | 77 | -2.8 [-6.4, -1.2] |
| C1 | 98 | 9.0 [7.3, 10.9] | +6.0 | 15.7 | 73 | -2.4 [-5.4, -0.7] |
| T2(C1) | 98 | 8.3 [6.2, 9.7] | +5.6 | 11.2 | 83 | -3.2 [-6.7, -1.6] |
| T2(C2) | 98 | 6.9 [4.8, 8.8] | +3.0 | 9.9 | 88 | -4.6 [-8.4, -2.3] |
<!-- end: step2_plates_E -->

<!-- block: step2_items_E -->
Per-item calorie error, path E (exact calories per mL); all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  Median of 100 |k / true_kcal - 1| over the scored items of the kcal_pop plates (a missed item counts 100), intervals with scenes as clusters (seed 20261205) and with family units as clusters (seed 20261204), the same draws for every arm; the difference is the paired difference of medians (arm minus R0).

**first sealed set, iphone_v2**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 368 | 16.7 [14.4, 19.0] | 16.7 [11.6, 26.6] | +13.1 | - | - |
| CV | 368 | 20.7 [17.8, 24.6] | 20.7 [13.7, 31.9] | +18.5 | 4.0 [1.7, 7.5] | 4.0 [1.2, 8.4] |
| C2 | 368 | 11.6 [10.2, 13.7] | 11.6 [8.5, 18.8] | +3.6 | -5.0 [-7.2, -2.7] | -5.0 [-9.4, -0.8] |
| C1 | 368 | 11.6 [9.9, 14.1] | 11.6 [8.4, 20.8] | +7.1 | -5.1 [-6.7, -2.5] | -5.1 [-7.9, -1.6] |
| T2(C1) | 368 | 10.6 [9.2, 13.4] | 10.6 [8.3, 15.3] | +4.5 | -6.1 [-8.0, -3.7] | -6.1 [-13.0, -2.0] |
| T2(C2) | 368 | 11.0 [9.6, 12.3] | 11.0 [8.5, 14.1] | +1.5 | -5.7 [-8.1, -3.3] | -5.7 [-13.6, -1.0] |

**first sealed set, lidar_v3b nominal**

| arm | items | median error, % [scene CI] | [family CI] | signed median of the found items, % | difference to R0 [scene CI] | [family CI] |
|---|---|---|---|---|---|---|
| R0 | 368 | 17.5 [14.8, 20.1] | 17.5 [12.8, 23.7] | +8.7 | - | - |
| CV | 368 | 21.8 [18.5, 24.6] | 21.8 [15.9, 33.6] | +15.6 | 4.4 [2.0, 6.6] | 4.4 [2.2, 9.2] |
| C2 | 368 | 12.7 [11.0, 14.9] | 12.7 [9.2, 18.4] | +6.3 | -4.7 [-7.0, -2.8] | -4.7 [-6.9, -2.4] |
| C1 | 368 | 13.6 [11.2, 16.8] | 13.6 [9.3, 20.9] | +7.9 | -3.9 [-5.9, -1.5] | -3.9 [-5.8, -0.9] |
| T2(C1) | 368 | 11.9 [10.4, 14.2] | 11.9 [8.9, 16.8] | +5.8 | -5.6 [-7.7, -3.1] | -5.6 [-10.7, -1.9] |
| T2(C2) | 368 | 11.8 [10.2, 13.0] | 11.8 [8.9, 15.0] | +4.5 | -5.7 [-8.4, -3.7] | -5.7 [-11.2, -2.8] |
<!-- end: step2_items_E -->

<!-- block: step2_terms_E -->
The two terms of docs/CONFIRM_ANATOMY.md section 4 per arm, path E (exact calories per mL); all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  Percent of the plate's true calories; V = volume term, R = calories-per-mL term, X = cross term, M = missed items, E = kept items that no truth item owns; the terms add up to the signed plate error exactly (largest deviation in the last column).  Medians over plates [scene CI]; the means add up, the medians do not.

**first sealed set, iphone_v2**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 10.2 [6.8, 15.7] | -0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +11.5 | 3.6e-14 |
| CV | 15.6 [12.8, 19.5] | -0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +15.8 | 3.0e-14 |
| C2 | 1.0 [-1.6, 4.6] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +1.4 | 4.3e-14 |
| C1 | 4.4 [1.6, 7.4] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +4.7 | 3.9e-14 |
| T2(C1) | 2.9 [-0.1, 5.7] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +3.1 | 3.5e-14 |
| T2(C2) | -0.3 [-2.9, 1.4] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | -0.1 | 4.3e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +12.0 | +0.0 | +0.0 | +0.0 | +0.9 | +13.0 |
| CV | +18.3 | +0.0 | +0.0 | +0.0 | +0.7 | +19.0 |
| C2 | +3.9 | +0.0 | +0.0 | +0.0 | +0.9 | +4.9 |
| C1 | +7.2 | +0.0 | +0.0 | +0.0 | +0.8 | +8.1 |
| T2(C1) | +3.4 | +0.0 | +0.0 | +0.0 | +0.8 | +4.3 |
| T2(C2) | +0.2 | +0.0 | +0.0 | +0.0 | +0.9 | +1.1 |

**first sealed set, lidar_v3b nominal**, medians

| arm | V | R | X | M | E | signed error e | closure |
|---|---|---|---|---|---|---|---|
| R0 | 7.6 [2.5, 11.1] | 0.0 [0.0, 0.0] | +0.0 | +0.0 | +0.0 | +8.7 | 3.9e-14 |
| CV | 14.0 [10.0, 20.0] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +14.5 | 3.6e-14 |
| C2 | 3.9 [1.4, 7.0] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +4.4 | 4.4e-14 |
| C1 | 5.9 [3.9, 9.1] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +6.0 | 4.1e-14 |
| T2(C1) | 5.5 [3.7, 7.7] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +5.6 | 4.1e-14 |
| T2(C2) | 2.9 [1.3, 5.1] | 0.0 [-0.0, 0.0] | +0.0 | +0.0 | +0.0 | +3.0 | 4.9e-14 |

means

| arm | V | R | X | M | E | e |
|---|---|---|---|---|---|---|
| R0 | +11.9 | +0.0 | +0.0 | +0.0 | +0.8 | +12.7 |
| CV | +18.6 | +0.0 | +0.0 | +0.0 | +0.6 | +19.2 |
| C2 | +8.6 | +0.0 | +0.0 | +0.0 | +0.8 | +9.4 |
| C1 | +10.8 | +0.0 | +0.0 | +0.0 | +0.7 | +11.5 |
| T2(C1) | +6.3 | +0.0 | +0.0 | +0.0 | +0.7 | +7.0 |
| T2(C2) | +4.1 | +0.0 | +0.0 | +0.0 | +0.8 | +4.9 |
<!-- end: step2_terms_E -->

### 4.3 Special cases of 0.4 and cross-checks

The median rule and the zero-volume rule act on kept items of plates outside the scored population only (the columns of the counts that belong to the `kcal_pop` plates carry the zeros; the loaded columns say how many items of the other plates took a rule); an item whose calories the chain left absent counts 0 in every arm. The cross-checks of this step compare the plate volume totals of every plate of the two sealed roots with stage 2's committed per-plate totals; the thin arms of the added plates are not compared with stage 4 (its HOLD step is another worker's and was not read).

<!-- block: step2_counts -->
Special cases of 0.4 and items counted; all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows.  `loaded` = every kept item of the loaded plates of the root (the set of the median rule), `kcal_pop` = the kept items of the kcal_pop plates.  kcal absent = the chain priced nothing (0 in every arm); the median rule = kcal present, v_stock not above 0, V_X above 0 (the item takes the median calories per mL of its name; no_name = 0 because no other item carries the name); V_X not above 0 = kcal present, the arm's volume is zero, negative or not finite (0 calories).  Path K counts; path E changes only the found rows.

**first sealed set, iphone_v2**

| arm | loaded: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kcal_pop: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kept items the thin cap changes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CV | 1320 | 11 | 0 | 0 | 10 | 390 | 5 | 0 | 0 | 0 | - |
| C2 | 1320 | 11 | 8 | 0 | 0 | 390 | 5 | 0 | 0 | 0 | - |
| C1 | 1320 | 11 | 8 | 0 | 0 | 390 | 5 | 0 | 0 | 0 | - |
| T2(C1) | 1320 | 11 | 8 | 0 | 0 | 390 | 5 | 0 | 0 | 0 | 22 |
| T2(C2) | 1320 | 11 | 8 | 0 | 0 | 390 | 5 | 0 | 0 | 0 | 22 |

**first sealed set, lidar_v3b nominal**

| arm | loaded: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kcal_pop: kept items | kcal absent | median rule | of which no_name | V_X not above 0 | kept items the thin cap changes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CV | 1309 | 10 | 0 | 0 | 3 | 384 | 1 | 0 | 0 | 0 | - |
| C2 | 1309 | 10 | 1 | 0 | 0 | 384 | 1 | 0 | 0 | 0 | - |
| C1 | 1309 | 10 | 1 | 0 | 0 | 384 | 1 | 0 | 0 | 0 | - |
| T2(C1) | 1309 | 10 | 1 | 0 | 0 | 384 | 1 | 0 | 0 | 0 | 21 |
| T2(C2) | 1309 | 10 | 1 | 0 | 0 | 384 | 1 | 0 | 0 | 0 | 21 |
<!-- end: step2_counts -->

<!-- block: step2_checks -->
Cross-checks of the arms against the committed files of stages 2 and 4 (not part of 0.3): volumes of the arms of every scored item against stage 4's rows, plate volume totals against stage 2's tables.

| check | n | result | largest relative difference |
|---|---|---|---|
| volume_sealed_main | 285 | passed | 4.3e-16 |
| volume_sealed_v3b_nom | 285 | passed | 4.1e-16 |
<!-- end: step2_checks -->

## 5. Headline and the expectations of 0.8

<!-- block: kcal5_headline -->
Headline: the median per-plate calorie error, % [95 % CI, scenes as clusters], and the difference to R0 in points (arm minus R0, paired), per cell and path.

**order step 1, path K (the chain's prices)**

| cell | plates | R0 | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | 55 | 26.3 [22.7, 32.4] | 28.6 [23.4, 37.3] | 28.1 [22.0, 33.8] | 29.3 [20.6, 33.5] | 29.3 [20.6, 33.5] | 28.1 [22.0, 33.8] |
| first sealed set, iphone_v2 | 27 | 23.8 [20.7, 32.9] | 23.3 [20.7, 33.8] | 26.6 [12.2, 32.4] | 25.7 [14.5, 29.1] | 25.7 [18.4, 28.1] | 27.9 [19.0, 31.5] |
| first sealed set, lidar_v3b nominal | 27 | 21.8 [12.0, 32.2] | 24.0 [19.7, 35.8] | 20.6 [10.6, 32.2] | 20.5 [14.0, 32.4] | 20.5 [14.0, 36.6] | 18.8 [11.5, 32.2] |

| cell | plates | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | 55 | 2.3 [-3.8, 9.1] | 1.8 [-3.9, 6.7] | 3.0 [-4.5, 5.7] | 3.0 [-4.5, 5.7] | 1.8 [-3.9, 6.7] |
| first sealed set, iphone_v2 | 27 | -0.4 [-5.6, 6.2] | 2.9 [-8.7, 7.4] | 2.0 [-6.7, 5.6] | 2.0 [-6.7, 5.2] | 4.2 [-7.6, 7.8] |
| first sealed set, lidar_v3b nominal | 27 | 2.2 [0.0, 17.5] | -1.2 [-8.9, 6.5] | -1.2 [-6.8, 7.5] | -1.2 [-7.6, 7.5] | -3.0 [-9.7, 6.9] |

**order step 1, path E (exact calories per mL)**

| cell | plates | R0 | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | 55 | 7.5 [4.7, 9.3] | 9.5 [6.5, 12.0] | 8.3 [5.1, 9.3] | 4.7 [3.8, 6.5] | 4.7 [3.8, 6.5] | 8.3 [5.1, 9.3] |
| first sealed set, iphone_v2 | 27 | 18.8 [9.3, 23.8] | 23.8 [18.0, 33.4] | 8.0 [5.6, 18.0] | 10.4 [6.4, 22.3] | 7.1 [4.6, 11.8] | 5.6 [2.6, 8.3] |
| first sealed set, lidar_v3b nominal | 27 | 20.9 [13.2, 35.4] | 31.8 [24.3, 44.6] | 16.8 [8.9, 25.9] | 20.2 [11.6, 27.9] | 13.0 [8.2, 21.0] | 10.6 [4.8, 18.0] |

| cell | plates | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|
| validation plates (iphone_v2) | 55 | 2.0 [0.1, 5.4] | 0.8 [-2.6, 4.2] | -2.9 [-4.8, 1.1] | -2.9 [-4.8, 1.1] | 0.8 [-2.6, 4.2] |
| first sealed set, iphone_v2 | 27 | 5.0 [0.0, 15.4] | -10.8 [-14.3, -1.6] | -8.4 [-11.9, 1.1] | -11.7 [-16.3, -3.2] | -13.2 [-18.1, -3.9] |
| first sealed set, lidar_v3b nominal | 27 | 10.8 [0.0, 23.6] | -4.1 [-13.9, 0.4] | -0.7 [-9.4, 5.9] | -7.9 [-17.6, 2.2] | -10.3 [-21.4, -1.1] |

**order step 2: all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows, path K (the chain's prices)**

| cell | plates | R0 | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|---|
| first sealed set, iphone_v2 | 98 | 23.3 [20.6, 28.5] | 23.4 [20.7, 28.9] | 23.5 [19.7, 26.6] | 23.0 [18.5, 27.1] | 23.2 [18.5, 26.1] | 23.0 [19.8, 27.9] |
| first sealed set, lidar_v3b nominal | 98 | 20.3 [16.6, 24.6] | 22.0 [17.5, 30.4] | 20.5 [15.3, 24.6] | 19.1 [15.2, 26.1] | 19.1 [15.2, 24.7] | 20.3 [15.3, 23.9] |

| cell | plates | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|
| first sealed set, iphone_v2 | 98 | 0.1 [-3.0, 3.9] | 0.1 [-4.7, 3.0] | -0.3 [-4.5, 2.2] | -0.2 [-4.7, 2.5] | -0.3 [-5.0, 3.1] |
| first sealed set, lidar_v3b nominal | 98 | 1.7 [-0.1, 7.4] | 0.3 [-3.3, 3.6] | -1.2 [-3.4, 3.6] | -1.2 [-3.5, 3.1] | 0.0 [-3.8, 3.2] |

**order step 2: all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows, path E (exact calories per mL)**

| cell | plates | R0 | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|---|
| first sealed set, iphone_v2 | 98 | 14.6 [9.7, 17.6] | 16.2 [13.7, 19.9] | 7.5 [5.8, 9.9] | 7.9 [6.7, 10.1] | 7.0 [5.8, 8.2] | 6.8 [5.4, 8.7] |
| first sealed set, lidar_v3b nominal | 98 | 11.4 [9.6, 15.0] | 16.7 [12.5, 23.6] | 8.7 [6.3, 10.5] | 9.0 [7.3, 10.9] | 8.3 [6.2, 9.7] | 6.9 [4.8, 8.8] |

| cell | plates | CV | C2 | C1 | T2(C1) | T2(C2) |
|---|---|---|---|---|---|---|
| first sealed set, iphone_v2 | 98 | 1.6 [0.0, 6.3] | -7.1 [-9.7, -2.3] | -6.7 [-8.5, -2.1] | -7.6 [-10.2, -3.0] | -7.9 [-10.6, -3.1] |
| first sealed set, lidar_v3b nominal | 98 | 5.2 [1.0, 10.2] | -2.8 [-6.4, -1.2] | -2.4 [-5.4, -0.7] | -3.2 [-6.7, -1.6] | -4.6 [-8.4, -2.3] |
<!-- end: kcal5_headline -->

<!-- block: kcal5_expect -->
Expectations of 0.8, judged mechanically from the committed files by `eval.fullplates_kcal` (the numbers behind each verdict are in the last column and in `expect5.json`):

|  | expectation | verdict | numbers |
|---|---|---|---|
| (a) | the identity gate passes on all three roots | HELD | `{"per_root": {"main": true, "v3b_nom": true, "val": true}}` |
| (b) | for a fixed name the calories are exactly proportional to the volume for every kept item that has a price | FAILED | `{"deviating_names": {"main": 24, "v3b_nom": 25, "val": 25}, "largest_spread": {"main": 0.9999999999999998, "v3b_nom": 1.0000000000000004, "val": 1.0000000000000007}, "pipeline_not_proportional_in_mass_volume": {"main": 0, "v3b_nom": 0, "val": 0}}` |
| (c) | path K, all kcal_pop plates, main: C1 and T2(C1) within 2.5 points of R0; signed medians 2 to 8 points below R0's | HELD | `{"arms": {"C1": {"diff_median_ape": -0.34005751157090813, "signed_2_to_8_below": true, "signed_below_r0_by": 4.452393291082301, "within_2_5": true}, "T2_C1": {"diff_median_ape": -0.1916076462223728, "signed_2_to_8_below": true, "signed_below_r0_by": 4.6367361231800635, "within_2_5": true}}, "r0": {"median_ape": 23.349851105167332, "signed_median": -2.5857904354208037}}` |
| (d) | path E, main, all kcal_pop plates: R0 between 12 and 17; C1 at least 2.5 below R0; T2(C1) not above C1 by more than 0.3 | HELD | `{"parts": {"c1_at_least_2_5_below_r0": true, "r0_in_12_17": true, "t2c1_over_c1_at_most_0_3": true}, "values": {"C1": 7.922239535673037, "R0": 14.605980742341963, "T2_C1": 7.028412362104481, "r0_minus_c1": 6.683741206668926, "t2c1_minus_c1": -0.8938271735685559}}` |
| (e) | path K, validation plates: C1 within 2 points of R0 | FAILED | `{"diff_c1_minus_r0": 3.012819478715844, "values": {"C1": 29.299356240605157, "R0": 26.286536761889312}}` |
| (f) | per item (path K, main): the median calorie error of T2(C1) within 2 points of R0's | HELD | `{"diff_t2c1_minus_r0": 1.6548946496901777, "population": "all kcal_pop plates of main (order step 2)", "step1": {"diff_t2c1_minus_r0": -4.134323140496168, "population": "the plates of main without an item of a HOLD family (order step 1), recorded, not the judged one", "within_2": false}, "values": {"R0": 37.631684944019426, "T2_C1": 39.286579593709604}}` |
<!-- end: kcal5_expect -->

### 5.1 Verdicts of the expectations of 0.8 (written from `expect5.json`; a test compares these words with the record)

* (a) HELD. The identity gate passed on all three roots.
* (b) FAILED. For a fixed name the pipeline's calories are NOT constant per reported millilitre. The chain prices the item's own mass volume, not the volume it reports (section 1.1): the carved volume times 1.28 for items of kind `single` on the carve path, the raw envelope on the plane path while the reported volume is the underside-corrected envelope. Names with two items or more deviate in every root; the calories per mass volume are constant per name, and the pricing function is exactly proportional in the volume it takes (block `kcal5_prop`).
* (c) HELD. Path K, all `kcal_pop` plates of the first sealed set, `iphone_v2`: C1 and T2(C1) are within 2.5 points of R0 and their signed medians are 2 to 8 points below R0's (numbers in block `kcal5_expect`).
* (d) HELD. Path E, same plates: R0 is between 12 and 17, C1 is at least 2.5 points below R0, and T2(C1) is not above C1 by more than 0.3 (numbers in block `kcal5_expect`).
* (e) FAILED. Path K, validation plates: C1 is more than 2 points above R0 on the point estimate; the interval of the paired difference contains zero (block `step1_plates_K`).
* (f) HELD. Per item, found rows, path K, first sealed set, `iphone_v2`, all `kcal_pop` plates: the median calorie error of T2(C1) is within 2 points of R0's. On the plates of order step 1 the same difference lies outside that limit and has the other sign; it is recorded in block `kcal5_expect` and is not the judged one, so the verdict depends on which plates are used.

### 5.2 Two readings of the tables (each is checked by the data test; neither is a rule)

* On path K no paired difference to R0 of C1 or of T2(C1) has an interval that excludes zero, in any cell of either order step.
* On path E, in order step 2, the paired differences to R0 of C2, C1, T2(C1) and T2(C2) are negative with intervals that exclude zero, for both sensor models.

## 6. The conversion factor of the pricing, for the pre-registration of the next sealed test

The table below is not one of the module's blocks (the module is frozen at its gate commit): `pipeline/tools/fullplates_kcal_convfactor.py` generates it from the committed derived tables, writes its record `results/fullplates/kcal/convfactor5.json`, and pastes it between the `convblock` markers; the data test recomputes it in plain pandas. It is the factor by which the chain's pricing function takes a different volume from the one the chain reports, per gate path (section 1.1): where it is 1 the reported volume is the priced volume, where it differs the arms' volumes reach the calories only through it. No arm number and no calorie value is in it.

<!-- convblock: kcal5_conv -->
Conversion factor of the chain's pricing: the volume the pricing function takes (`mass_volume_ml`) over the volume the chain reports (`v_stock`), per gate path, over the kept items of the loaded plates of the root that have a price (`kcal` present) and a reported volume above 0, `kcal_pop` plate or not; shares are of that population; percentiles by linear interpolation. Order step 2 is "all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows". No arm and no calorie value enters this table; no table by family.

| order step | cell | kept items with a price and a reported volume | priced items with no reported volume above 0 (no factor) | carve path: items (share) | carve path: factor median [10th, 90th percentile] | plane path: items (share) | plane path: factor median [10th, 90th percentile] |
|---|---|---|---|---|---|---|---|
| order step 1 | validation plates (iphone_v2) | 388 | 0 | 286 (73.7 %) | 1.000 [1.000, 1.280] | 102 (26.3 %) | 1.198 [1.155, 1.267] |
| order step 1 | first sealed set, iphone_v2 | 167 | 0 | 109 (65.3 %) | 1.000 [1.000, 1.000] | 58 (34.7 %) | 1.234 [1.169, 1.701] |
| order step 1 | first sealed set, lidar_v3b nominal | 170 | 0 | 98 (57.6 %) | 1.000 [1.000, 1.000] | 72 (42.4 %) | 1.209 [1.158, 1.394] |
| order step 2 | first sealed set, iphone_v2 | 1301 | 8 | 986 (75.8 %) | 1.000 [1.000, 1.000] | 315 (24.2 %) | 1.227 [1.176, 1.340] |
| order step 2 | first sealed set, lidar_v3b nominal | 1298 | 1 | 912 (70.3 %) | 1.000 [1.000, 1.000] | 386 (29.7 %) | 1.206 [1.161, 1.276] |
<!-- end-convblock: kcal5_conv -->

## 7. Limits, what the tables answer, what was not checked, how to reproduce

### 7.1 What the tables answer and what they do not

They answer: "what if the arm's volume were the volume priced, each item keeping its own conversion factor". They do not say what a pipeline would give whose density table were calibrated to the arm's volume: no density, no calories-per-gram and no price was changed or re-fitted here, so the calorie-per-millilitre term R of every item is the chain's own and is the same for every arm on path K. They do not say what the shipped pipeline outputs when its reported volume is replaced either: on a plane-path plate the shipped chain prices the raw envelope, so its reported volume does not enter its calories at all (reading 6 of section 1.2, section 6). Path E answers a different question, the calorie error of the volume alone when every found item is named and priced without error; it uses the truth's calories per millilitre and is no pipeline.

### 7.2 Limits

One chain (arm FROZEN1), one capture (T2), three roots; the names and the prices are the chain's, so a better namer would change which volume arm gives the lower calorie error, and this stage cannot say how. The calorie population is the chain's own `kcal_pop` (the declaration's 0.9 gives the first sealed set's count), so the intervals are wide, and the plates of order step 1 are fewer still. The population is the pre-registered one of `docs/CONFIRM_PREREG.md` (every scored ground-truth item carries a mass and calories, and the manifest flags no item as `mass_suspect`); the plates the manifest flags are the larger part of the first sealed set, and the tables say nothing about them; a difference whose interval contains zero is not a finding, and the number of plates of every cell is in the column `plates` of block `kcal5_headline`. All scenes are simulated. Every plate used here has been looked at before: the numbers are development evidence, order step 2 is the sixth use of the rows of the first sealed set, and it is no new test. The median rule and the zero-volume rule touch no item of a `kcal_pop` plate in either step (block `step1_counts`, `step2_counts`), so they influence no table; the kept items that carry no price (calories absent) count 0 in every arm and enter every table alike. Expectation (f) is sensitive to the plates used (5.1). The conversion factor is defined for items with a price and a reported volume above 0 only (section 6).

### 7.3 What was not checked

* The intervals are the module's (cluster draws of `eval.size_policy_study`, seeds of 0.5); the data test recomputes the point values of every cell, path and arm in plain pandas, not the intervals; a coarse independent bootstrap of the R0 intervals is the only check of them.
* The run JSON files are the chain's own and sit outside git (their sha256 lists are committed, `results/fullplates/kcal/runs_sha256_*.txt`); the stage reads them, never writes them, and the cluster was not called by this part of the stage.
* The pricing function was run with the root's published cache; a name the cache lacks (block `kcal5_prop`) did not change the result: the function still reproduced the chain's calories of every priced item.
* The thin arms of the plates added at order step 2 are not compared with stage 4's rows (its HOLD step belongs to another worker and its files were not read); their volumes come from stage 4's module unchanged on the frozen prior table, and the data test recomputes the arms from the formula.
* The same tables on all plates that carry calories (`kcal_ok`), the sensitivity row of the pre-registration, are not made: the declaration fixes the population to the chain's own `kcal_pop`.
* The mutation tool covers the module and its unit tests (`results/fullplates/kcal/mutants_kcal.json`), not the conversion-factor tool, whose toy tests are in `pipeline/tests/test_fullplates_kcal_convfactor.py`.
* Nothing of the second sealed set (CONFIRM-2), no held-out single-food TEST file, no model, no web and no cluster call was used by order steps 1 and 2.

### 7.4 How to reproduce

From the worktree root, `export PYTHONPATH=pipeline:.`: `python3 -m eval.fullplates_kcal join` and `join --part hold` (they read the run JSON outside git), `identity`, `proportionality`, `score`, `all-plates`, `tables`, `doc`; then `python3 -m tools.fullplates_kcal_convfactor`; tests `python3 -m pytest pipeline/tests/test_fullplates_kcal.py pipeline/tests/test_fullplates_kcal_convfactor.py pipeline/tests/test_fullplates_kcal_data.py -q`; mutants `python3 -m tools.fullplates_kcal_mutants`. Every stage that writes a number refuses to start on uncommitted code or uncommitted input files.
