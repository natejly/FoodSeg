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
