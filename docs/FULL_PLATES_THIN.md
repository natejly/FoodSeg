# Full plates, stage 4: thin sheets by name (a thickness prior from general knowledge)

Status: declaration only. No volume of this stage's arm has been computed for any item, and no language model has been asked anything for it.

## 0. Declaration (planner's text of 2026-12-06 22:22 CST, written before the prior table exists and before any volume of the arm T is computed)

### 0.1 Why, and the question

Stages 1 to 3 (`docs/FULL_PLATES.md`) left one food at the top of the error list. On the items of the first sealed set outside the HOLD families, one family, tortilla chips (75 of 695 items), carries about half of the summed per-item error of every volume arm: each chip is over-estimated by about 170 %. A chip is a thin curved sheet. Seen from above, the space under it cannot be told from food, so every estimator that closes the visible surface down to the plate counts air. Stage 3 showed that no correction computed from the scan alone removes this without hurting other foods, and the repeat captures of the validation plates show that the remaining per-item error is a property of the item, not of the capture (the planner's read of 22:25 CST, 0.8). What the scan cannot see, the name can say: a tortilla chip is a sheet about two millimetres thick whatever the scan measures under it.

Question: **does a thickness prior taken from general knowledge by the item's name, applied only to foods that are thin sheets with air under them, lower the volume error on plates without harming the other foods, with the true names and with the names the chain gives?**

The prior is not fitted to any truth of this project: the thickness comes from two language models that are given the name and nothing else. Nothing of CONFIRM-2 and nothing of the held-out single-food TEST is touched. All plates used here have been looked at before; every number is development evidence.

### 0.2 The prior procedure (frozen before any call)

* **Names.** Every distinct value of the column `name` in `results/fullplates/stage3/rows_slim3.csv.gz` (the truth's own name of an item's category) and every distinct `item_name` in `results/fullplates/stage2/tv_rows_{val,s1_main,s1_v3b}.csv` (the chain's names). Names only; no volume, no scene.
* **Models.** The two judge models registered for `docs/NAMER2.md` (J1 and J2), through the same client, cache and ledger code as that study but with this stage's own cache folder. One call per name and model, the lowest temperature the model accepts, JSON answer. A request holds the fixed prompt below and the name: no path, no scene id, no project name, no number of this project. Spending cap of the stage: 2.00 USD (read from the ledger before every batch; the stage stops at the cap).
* **Prompt** (verbatim, `{name}` replaced):

```
You are a food scientist. Answer with one JSON object and nothing else.

Food label: "{name}"
The label was given to one segmented food item lying on a dinner plate. It may be generic.

Fields:
"sheet": true only if the edible material of this food is, by its nature and in practically every serving, a thin sheet or a thin-walled shell of roughly uniform thickness, much thinner than it is long and wide. false if it is commonly a chunk, a stick, a filled or stuffed item, a slice thicker than about 8 mm, a spread, a liquid or a granular food, or if the label is too generic to tell.
"air_under": true only if "sheet" is true and a single piece is usually curved, cupped, wavy or ring-shaped, so that when it lies on a plate a clearly visible amount of air sits under it or inside its outline. false if a piece lies flat on the plate.
"thickness_mm": {"low": number, "typical": number, "high": number}: the thickness of the food material itself of one piece, in millimetres (not the height the piece reaches above the plate). null if "sheet" is false.
"piece_max_dimension_mm": the largest length a single piece commonly has, in millimetres. null if "sheet" is false.
"piece_max_height_mm": the greatest height above the plate that a single piece lying on a plate commonly reaches, its curvature included, in millimetres. null if "sheet" is false.
"confidence": a number from 0 to 1: how sure you are that "sheet" is right for an item carrying this label.
```

* **Class S (thin sheets with air under them).** A name is in S when BOTH models answer `sheet` true and `air_under` true, both give the three numeric fields, both `thickness_mm.typical` are at most 8, and the two typical values differ by less than a factor of 2. For a name in S: t = the geometric mean of the two typical thicknesses, H = the geometric mean of the two `piece_max_height_mm`, L = the geometric mean of the two `piece_max_dimension_mm`. An answer that cannot be parsed after one repeat of the call counts as `sheet` false.
* **Freeze.** The table (name, both answers, in S or not, t, H, L), the prompt, the model ids and the code are committed, with the table's sha256 in the commit message, BEFORE any volume of the arm is computed. Afterwards neither the prompt nor the class rule nor a number of the table is changed. A name that appears later (another naming arm, CONFIRM-2) is answered by the same frozen procedure.

### 0.3 The arm (no number is fitted)

For a base arm X (C1 = the owner's blend, C2 = plane closing, as defined in stage 1) and an item with name n, footprint A (cm^2, the estimator's own footprint) and median height h (mm, `height_med_mm`):

**T(X) = min(V_X, A t / 10)** if n is in S, h <= H and A <= L^2 / 100; otherwise T(X) = V_X.

In words: an item whose name says "thin sheet with air under it", and whose size is that of a single piece, gets at most its footprint times the sheet's typical thickness. The two size conditions keep a heap of such pieces, or a large item that carries the name wrongly, on the measured volume. The prior never raises a volume.

Read-out variants (no decision): T_cap (the models' `high` thickness instead of the typical one); T_one (class by either model, numbers of that model); T_flat (also names with `sheet` true, `air_under` false and both `high` at most 4 mm); T without the two size conditions; and, on the chain's rows, T with the TRUE name of the matched ground-truth item instead of the chain's name (it separates the naming from the rule).

### 0.4 Rows

* **G: true masks, true names.** `results/fullplates/stage3/rows_slim3.csv.gz`: FIT rows as in stage 1 (the first sealed set outside the 11 HOLD families plus the train development set, capture T2, both sensor models), the validation plates (C_T2_ip), read-outs on T0 and the older plates. Name = `name`, A = `f_footprint_cm2`, h = `height_med_mm`.
* **K: the chain's masks, the chain's names.** The joined rows of stage 2 (`docs/FULL_PLATES_CHAIN.md`: the scored ground-truth items of the validation plates and of the first sealed set under both sensor models, each with the three volumes of its chain item; a missed item has volume 0 and APE 100 in every arm) and, for the per-plate totals, every kept chain item. Name = the chain item's `item_name`, A = `footprint_cm2`, h = `height_med_mm` of the chain row. FIT = the scored items of the first sealed set outside HOLD. If stage 2's identity gate has not passed, K waits for it.
* **HOLD** rows of both G and K: once, after the decision record is committed (0.6).
* **Affected items** of T(X) = the items whose volume T(X) changes.

### 0.5 Metrics and intervals

As stages 1 and 2 and with their code: per-item strict APE, median (headline), mean, p90, signed median; per-plate total over all kept items (K) or all scored items (G); the worse of the two sensor models where a single number is needed. Intervals: 95 % percentile bootstrap, B = 10 000, the same draws for both columns of a pair; family units as clusters (seed 20261204) and scenes as clusters (seed 20261205). Because the affected items lie in very few families, a family-clustered interval of this arm's benefit says little; it is reported, and the conditions below use scene clusters and say so.

### 0.6 The rule

For X in {C1, C2}, **T(X) holds** if all of the following hold.

1. *It helps where it acts.* On the affected FIT items, in each of the four cells (G and K, each under `iphone_v2` and `lidar_v3b`), there are at least 20 affected items, the median APE of T(X) is lower than that of X, and the difference of the two medians has a scene-clustered 95 % interval whose upper end is below 0.
2. *It does not harm the whole.* On all FIT items, in each of the four cells: the median APE of T(X) is not larger than that of X, and the mean APE of T(X) is not larger than that of X. On the validation plates (G and K): the median APE and the median per-plate total APE of T(X) are not worse than those of X by more than 0.25 point.
3. *Wrong names stay rare.* On the affected FIT items of K, under each sensor model: at most a quarter of them have an APE that is more than 10 points worse under T(X) than under X.

Then, once, the HOLD rows (their fifth use; labelled so): T(X) against X under G and K. With the true names no HOLD item should be affected unless a HOLD family's name is in S. With the chain's names every affected HOLD item is a naming false positive or a HOLD food that is a thin sheet. **Second gate, declared here:** if on the HOLD items of K the mean APE of T(X) is larger than that of X under either sensor model, T(X) is not offered as part of a primary arm of CONFIRM-2; it may still be registered there as a secondary arm.

Comparisons at a limit are inclusive with a tolerance of 1e-9; "lower" and "below 0" are strict. The rule is applied to each X separately. Whether an arm T(X) that holds is named in the pre-registration of CONFIRM-2, and as what, is decided by the planner with the owner before that pre-registration is sealed.

### 0.7 Read-outs (no decision)

* The table of S: every name in it, the two answers, t, H, L; the names where the two models disagree; how many names of each source (truth, chain) are in S.
* Per true family: affected items, APE before and after, for every variant of 0.3.
* K: affected items by whether the matched ground-truth item's true name is in S (true positives and false positives), the chips the chain found but named outside S (misses of the class), and the same with the true name in place of the chain's.
* How often each size condition binds.
* Per-plate totals of the plates that hold at least one affected item.
* The overall tables of stages 1 and 2 with the rows T(C1) and T(C2) added.

### 0.8 What the planner already knows, and expects

Known before this declaration:

* Everything listed in 0.8 of stage 2's declaration and in `docs/FULL_PLATES.md`.
* Read by the planner on 2026-12-06 between 22:15 and 22:30 CST from `rows_slim3.csv.gz`, rows outside HOLD only: (i) a table per family of the FIT and validation rows (count, median true volume, footprint, true volume over footprint, median height, median APE of R0, C2, C1, share of the summed error): tortilla chips 75 items, true volume 3.9 mL over 21.4 cm^2 (1.9 mm), median height 6.6 mm, APE 161 to 169 %, 54 % of the summed APE of C1 on the sealed-type FIT items; bell pepper 58 items, 5.6 mm, APE 36 to 45 %, 11 %; every other family of these rows has a true volume over footprint of 7.5 mm or more. (ii) For those two families only, the median APE of "footprint times a constant thickness" on a grid: tortilla chips 22.6 to 24.3 % at 1.5 mm, 10.8 to 14.2 % at 2.0 mm, 26.9 to 34.2 % at 2.5 mm; bell pepper about 10 % at 5 mm, 17 to 20 % at 6 mm, 31 % at 7 mm. So the planner knows what thickness would suit these meshes; that is why the thickness is not the planner's to choose, and why the prompt names no thickness and no food of this project. (iii) The three-capture consensus of the validation plates with true masks: median APE of C1 7.49 single capture against 7.57 consensus (C2 9.31 against 9.20; R0 8.59 against 8.41); the correlation of an item's log error between two captures is 0.43 to 0.63.
* Read at the same time from `tv_rows_s1_main.csv`: the 60 most frequent names the chain gives on the first sealed set, HOLD items included (names and counts only): among them "tortilla chips" 52, "chips" 21, "corn chips" 10, "crisp" 7, "wafers" 8, "green pepper" 7, "cheese slice" 8.
* From the published anatomy of the first sealed set (`docs/CONFIRM_ANATOMY.md`): the five thin families named there and their errors, two of which are HOLD families of this study (French fries 129, green beans 29, asparagus 34).

Expectations, written down so that they can fail:

(a) With the true names, S holds "tortilla chips" and no other name of the FIT or validation families; "bell pepper" is not in S (the models will not call it a sheet in practically every serving).
(b) The typical thickness the models give for tortilla chips is between 1.2 and 2.5 mm.
(c) G: the median APE of the chips under T(C2) is between 10 and 35 % under each sensor model (from about 168).
(d) K: at least 80 % of the true chips that the chain found carry a name in S; at most 15 % of the affected FIT items are not chips by truth.
(e) T(C1) and T(C2) both hold by the rule. On the FIT items of K the mean APE falls by 5 to 18 points and the median by 0.5 to 2.5 points.
(f) Validation: at most 3 items are affected (no thin sheet is plated there).
(g) HOLD, K: fewer than 5 % of the HOLD items are affected, and the second gate is not triggered.

### 0.9 Limits known before the run

The benefit, if any, rests on one food family of one simulator (a few scanned chip meshes); other thin sheets (leaves, crisps of other kinds, shells) do not occur on these plates, so the class is tested by one member and the rule's protection against wrong names by whatever the chain mislabels. The thickness is general knowledge of two language models, not a measurement, and the simulator's chips are photogrammetry meshes whose thickness may differ from real chips. The second sealed set shares its meshes and families with the first, so it can confirm the rule on new plates of the same chips, not on new thin foods. A heap of chips in one mask, the usual way chips are served, is left to the measured volume by the size conditions and is not tested here. No real scan of a thin food exists in the project.

### A1. Planner's amendment of 2026-12-06 22:28 CST: the class S also requires the models' own confidence

Written before the planner has seen any answer of a language model, any prior table or any volume of the arm; the planner does not know at the time of writing whether the worker has begun the calls (the worker records that in its section). Nothing in it comes from data.

In 0.2, a name is in S only if, in addition to the conditions written there, BOTH models give a `confidence` of at least 0.8 (inclusive; a missing or non-numeric confidence counts as 0). Reason: the class is meant to hold only names that leave no doubt (a leaf vegetable can be a loose leaf or a solid wedge, and from above the two cannot be told apart, so a doubtful name must stay on the measured volume); the prompt already asks for `sheet` to be true only without doubt, and the models' own confidence is the second, independent statement of the same thing. The threshold is fixed here and is not tuned.

Added read-out variant (no decision): T_any = the arm with the class as 0.2 wrote it, without the confidence condition. Everything else in section 0 is unchanged; the rule of 0.6 is applied to the arm with the amended class.
