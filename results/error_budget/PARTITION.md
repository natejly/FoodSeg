# Opt-in scene partition of touching items (`run_meal --partition nearest`)

Branch `resume-precrash`, 2026-11-11. Status: **implemented and unit-tested; nothing quantitative on the benchmark** (the cluster was unreachable; the evaluation is staged, section 7). Default behaviour (`--partition columns`) is bit-identical to before.

## 1. What `run_meal` did before (file:line, `pipeline/foodscan/`)

* Labels -> items: `split_by_label` (`run_meal.py:369`), each item's points cut to 1 mm above its support (`:386-401`), items under `min_item_points` dropped.
* One carve per item, alone (`carved()` `run_meal.py:280`, `carve_item_volume` `volume.py:565`): candidate voxels are the columns under THIS item's plan footprint (`_plan_occupancy` of its own points, closed by one cell and hole-filled, `volume.py:590`, `:747`) up to the top of THIS item's own points (per-cell max, NaN holes filled from neighbours, `volume.py:607-609`). Space under a neighbour's column is never a candidate of this item.
* Depth pixels never look at labels: `carve_survivors` (`volume.py:445`) removes a voxel when >= `min_votes` views see past it; a neighbour (or the plate) in front only blocks a vote, it cannot carve. The one label-dependent step is the owner filter: `make_owner` (`volume.py:558`, built once at `run_meal.py:374`) is a KD-tree over every food-labelled point of the fused cloud; after voting, a surviving voxel is kept only if its nearest food point has this item's id (`volume.py:618-620`). `keep0` (before the filter) is kept so voxels removed by ownership are not mistaken for carve cuts in the interface (`volume.py:623`).
* So today's rule is already a 3D nearest-visible-point test, but only inside the item's own footprint columns. Consequences: a voxel under item B's overhang that is nearest to A is dropped from B and is not a candidate of A (A's footprint does not enclose it): counted by nobody (box fixture, section 4: A 180 mL -> 128). A voxel in both footprints is counted once (the nearest label decides), so there is no double counting today, only loss.
* Corrections per item, after the carve (`run_meal.py:281-299`): shell model on the carve boundary (`carve_shell_model_ml`), then the hidden-volume `frac` term (`hull_excess`, from the item's survivor grid, `:290-297`). `--amodal-fill` adds learned columns afterwards (`:424`).

Note for the amodal-scene write-up: its "rule a" (label of the column top) is not exactly this (the pipeline also has the nearest filter inside the item's own columns), so the 21.7 % of rule a is not a prediction of today's `run_meal` on the same items; the real contrast is measured by the staged R2 vs R2n run.

## 2. The rule as implemented (`partition.py`)

1. Items in contact: min 3D distance between two items' visible points (above support) <= `CONTACT_M` = 6 mm (4 fusion voxels); groups = connected components of size >= 2 (`contact_groups`). Items in no group take the per-item path untouched (volume, fields and order unchanged; they get no `partition` key).
2. One grid per group (`partition_group`, 2 mm voxels): union footprint (same closing / hole fill as the per-item path); per column the top = highest point of any item (holes filled as per item); the column bottom = the support of the item that owns the column's visible top (flat table plane, ring/local flat support or dish surface, whichever `run_meal` chose for that item: a number or the dish height function). Heights are support-relative, as `carve_item_volume(floor=...)`.
3. Observed free space: `carve_survivors` with the per-item margin and `min_votes` (+ the opt-in silhouette `outside` maps). Carved-empty voxels stay empty and are never owned.
4. Each survivor goes to the item whose visible points are nearest in 3D (one KD-tree per item). A voxel with no item within `CUTOFF_M` = 80 mm, or whose two nearest items differ by <= `TIE_M` = 0.1 mm, takes the label of its column's visible top (the per-item column rule). One owner per voxel, so the item volumes sum to the pile (tested). Constants are stated, not fitted.
5. Item volume = survivors owned x voxel volume, then the shell model (below), via the same `item_volume_result` fields (`volume_carved_ml`, `volume_ml`, `mass_volume_ml`, `volume_solid_est_ml`). Records: item `volume_columns_ml` (the per-item value), `partition` {group, raw_ml, n_nearest, n_vox}; `support.partition` {mode, groups: [{ids, pile_ml, n_pile, n_tie, n_far}]}. `carve_raw_ml`, `hidden_ml`, `fill_ratio` of grouped items still describe the per-item path.

## 3. Composition with the other corrections

* **Shell model**: applied per item on the OBSERVED boundary only: `carve_interface` on the group grid with keep = the item's voxels and keep0 = all survivors, so a face counts only when it borders a voxel a camera carved; faces against another item's voxels, the cap and the support are not boundary (same semantics as the per-item owner filter). Same `carve_shell_model_ml`, sigma, margin, scale (or the legacy constant shell under `--carve-legacy`).
* **Hidden-volume `frac`**: NOT applied to grouped items. It estimates the unobservable excess of a per-item hull (an underside clearance x footprint); the partition assigns that unobserved region explicitly, so subtracting `frac` as well would remove the same region twice. Price: for a grouped item the excess that is not in the shared hidden region is no longer corrected (in the two-box wiring test below the columns values include frac and are 5-8 % low, the partition values 0.4-2 % low; whether this is the right trade on real piles is not known).
* **`--amodal-fill`**: mutually exclusive (`ValueError`), both assign hidden space of touching items. **Sauce layer** runs after the partition (footprint x T cap on topping items). `--volume plane` / carve gate off: records `applied: False`. Containers: not supported (carve needs plane support).

## 4. Tests (`pipeline/tests/test_partition.py`, `test_partition_report.py`)

Box fixture: A 100x60x30 (180 mL) on the table, B = tall block 40x60x50 touching A's end plus a 30 mm overhang over A (156 mL), 24 rendered depth views, 2 mm margin. Per-item carving with the owner filter (today): A 128.1 / B 161.8 mL (-29 % / +4 %); partition: A 169.9 / B 166.9 (-5.6 % / +7 %); sum of errors more than halves; item volumes sum to the pile (tested). Also: no voxel owned twice and every survivor owned once; only survivors are owned and re-carving the assigned voxels removes none; a cut-off of 0 reproduces the column rule; a raised support removes support x footprint; contact grouping; default signature `columns`; `amodal_fill` exclusivity; run_meal wiring on rendered two-box scans (touching: default == `--partition columns` bit-identical, group found, `volume_columns_ml` equals the flag-off volume, partition raw volumes sum to the pile, total within 20 %; 60 mm apart: no group and every item bit-identical to flag off); isolated box with the flag on: items and totals identical.
Wiring example (120 + 75 mL boxes touching, no refine): columns 109.9 / 71.2, nearest 117.5 / 74.7 mL.

Counts: own files 10 tests (9 in `test_partition.py`, 1 in `test_partition_report.py`, ~57 s); full suite via the shared wrapper, twice: **290 passed, 22 skipped** both times (469.8 s, 386.4 s; baseline 280 / 22).

## 5. Real scans

Temp copies of the two scans under `/tmp/part_real_nate` (depth/rgb/conf symlinked, masks copied from `results/real_meals/<scan>/masks` with instance names edited to kiwi / sweet potato: the stored `instances.json` names all three "fruit", which `merge_contiguous` would merge into one item; id 3 of 212836 named "food"). Default pipeline with refined poses (pose refine ON, support-local, flat dish surface), `--no-nutrition`, once with `--partition columns`, once with `nearest`. GT from mass / handbook density (not measured): kiwi 90.5 mL, sweet potato 252 mL.

| scan | item | columns (off) | nearest (on) | GT | APE off -> on |
|---|---|---|---|---|---|
| 212836 | kiwi | 100.9 | 116.0 | 90.5 | 11.5 -> 28.2 % |
| 212836 | sweet potato | 259.4 | 266.9 | 252 | 2.9 -> 5.9 % |
| 213105 | sweet potato | 248.6 | 248.6 | 252 | 1.3 % unchanged |
| 213105 | kiwi | 90.3 | 90.3 | 90.5 | 0.2 % unchanged |

* 212836: the mode **fires** (kiwi and sweet potato are within 6 mm: group [1, 2], pile 370.7 mL, 46 337 voxels, 111 ties, 0 beyond the cut-off, 99.8 % of voxels decided by nearest point). Both items get larger (+15.1 and +7.5 mL), the kiwi's error goes from +11.5 % to +28.2 %: worse on this one scan. The kiwi's raw partition share is 111.7 mL against 100.9 mL for the per-item value after shell + `frac`; the per-item `frac` term alone removed about 4 mL (CARVE_PIPELINE.md step 9), so most of the rest is the unobserved space under the sweet potato's flank or the plate that is nearer to the kiwi. n = 1 pair, no GT volume per voxel: not evidence for or against the rule.
* 213105: **does not fire** (no item pair within 6 mm; `groups: []`), so the result is exactly the per-item path (identical volumes). I did not force it.
* The "off" runs are the flag-off pipeline (default `columns`); the two "on" runs reproduce them exactly for items outside a group and record `volume_columns_ml` equal to the off volume for grouped items (kiwi 100.907, sweet potato 259.411).

## 6. Not known

* Everything quantitative on the benchmark: no synth number for `nearest` vs columns exists; the 12.4 % of rule c in the amodal-scene study was measured on the harness grid without shell or `frac` corrections and with GT instance masks.
* Whether dropping `frac` for grouped items helps or hurts; whether contact 6 mm / cut-off 80 mm matter (unfitted, not swept).
* Same-name touching items are merged by `merge_contiguous` before any of this; the partition cannot split a merged label. Soft-on-soft pairs, where the study found columns best, are not special-cased.
* Not tested on a bowl, a container template, or masks from SAM 3.

## 7. Staged evaluation (cluster unreachable; nothing was run or submitted)

Own copy `$PROJ/resume_partition/code` (rsync of `pipeline/`, `scripts/`, `data/density`, small csv/json, `items.csv`); never `sync.sh`.

One command, from the repo root on the laptop, after `ssh bouchet` has a live Duo ControlMaster:

```
bash scripts/bouchet/partition_submit.sh
```

(`DRY=1` for the rsync dry run; `DRY=1 ROOT_DRY=/tmp/x bash scripts/bouchet/partition_submit.sh remote` prints the sbatch lines locally, checked.) It submits: (ii) synth v3 dev (`val`, 30 scenes) through `eval.final_synth_run`, rung R2 (columns) then R2n (nearest) as chained arrays (`aftercorr`); (iii) after that, `eval.mf3d_e2e_run` with `--partition columns` (PC) and `nearest` (PN) on MF3D held-out 63 (keys from `resume_default/keys_mf3d_heldout.txt`), NV-3D clean 99, NV-3D drifted 99. Account `cpsc4900`, partition `day`, conda env `thesis`. Job ids go to `$ROOT/jobs.txt`. Files: `scripts/bouchet/partition_{submit.sh,synth.sbatch,reg.sbatch,v4.sh}`, `pipeline/eval/partition_report.py`.

Report once done (login node, `$ROOT/code/pipeline`):

```
python -m eval.partition_report synth $ROOT/out/synth_v3 v3          # both unmatched conventions, subsets, scene totals, kind pairs, conservation, outside-group identity
for s in mf3d nvc nvd; do python -m eval.partition_report reg $ROOT/out/reg/$s/PC $ROOT/out/reg/$s/PN; done   # must say identical N, different 0
```

(iv) Held-out v4 is NOT in that command. Separate and explicit: `CONFIRM_V4=yes bash scripts/bouchet/partition_v4.sh` (one shot, refuses a second submission). **v4 has been looked at several times already** (`SYNTH_STACK.md` section 4, the one-shot final run in `PLATED_RUNMEAL.md`), and shares assets with v3 test, so it is not pristine held-out; run it only after the v3 dev result is analysed and the code is frozen; nothing may be tuned on it.


## 9. 2026-11-11 (Part 2 resume): v3 evaluation, pile rule v2, frozen code

Code: HEAD 765b4016 + `partition.py`, `partition_pairs.py`, the one-argument call-site change in `run_meal.py` (`apply_nearest(..., carve_diag)`), and the sbatch / test edits listed below. Part 3's concurrent edits to `labels.py` / `run_meal.py` are NOT in any number here (my cluster copies were built from `git archive HEAD` + my files). Default `--partition columns` unchanged. Cluster root `$PROJ/resume_partition/` (`code` = frozen v2 code, `out/`, `jobs.txt`).

### 9.1 v1 (contact-only grouping, as staged in sections 2-7), v3 val+test (50 scenes, 142 GT items; the PLATED_RUNMEAL set; v3 is the development set)

`partition_submit.sh` was changed minimally to run `SPLIT=valtest` (50 scenes) instead of `val` (30) so the table is comparable with PLATED_RUNMEAL section 3 (default of `partition_synth.sbatch`; `SPLIT=val` and `SPLIT=train` are options; `CODE=` and `SCLIST=` allow dev runs from another code copy). Jobs: columns 33050306, nearest 33050307 (v1 outputs kept as `out/synth_v3/R2n_contactonly_v1`).

| v3 val+test | columns (R2) | v1 nearest (R2n) | change [paired scene-clustered bootstrap, 10000, seed 0] |
|---|---|---|---|
| all items, matched only (135) median APE / signed | 23.8 / -8.8 | 20.1 / +10.2 | -3.6 [-7.7, +3.4] |
| unmatched as 100 % (142) | 24.8 | 23.1 | -1.7 [-7.9, +4.5] |
| scene total APE (50 scenes) | 16.1 | 12.4 | -3.7 [-8.9, +6.3] |
| grouped items (112) APE / signed | 25.1 / -7.3 | 22.4 / +15.7 | |

37 of 50 scenes had a contact group (114 of 137 items in groups, many of 4-8 items: chains of contact). Items outside groups identical to columns (0 differ), pile conservation holds (0 groups differ). v1 flipped the signed bias of grouped items from -7 % to +16 %.

### 9.2 What the v1 failure was (diagnosis, v3 only)

Dev tooling: the partition record now carries per-item `n_own_col` (voxels in columns whose visible top is the item itself), `n_gap`, the per-item columns hidden-volume `frac`, and per group `stats` (`pair_stats`: plan overlap of the two visible surfaces, contact heights, item height percentiles); analysis `pipeline/eval/partition_pairs.py`. Dev runs: v3 val+test grouped scenes (37, job 33051844), **v3 train (239 of 240 scenes, GT from `gt.json`; 610 non-leaf grouped items, 191 groups; job 33053162)**. v3 train is dev data (the learned models use it); it was added because v3 val+test has only 4 groups without any stacked item.

* Where v1's extra volume comes from (non-leaf grouped items, signed): the partition adds volume (a) across column boundaries (`cross`: voxels in another item's columns, 11 % of pile voxels on train, 23 % of stacked-group volume on val+test) and (b) by dropping `frac` (5-8 %) and (c) through union-footprint closing cells (`gap`, 2-7 %). Sums on train (non-leaf, 610 items): GT 61 242 mL, columns 54 971 (-10 %), v1 nearest 70 048 (+14 %).
* On v3 val+test the partition looked clearly better (non-leaf grouped median APE 20.9 -> 18.0); on **v3 train it is worse**: grouped non-leaf median APE columns 25.1 / -9.7 vs nearest 30.6 / +16.2. The val+test result was partly luck of 99 items; train is the larger sample (6x).
* Cross-assigned volume overshoots: share of cross voxels 0.2-1 (219 items): columns -24 % signed, nearest +38 %. A discount of the cross voxels fits at about 0.5 (train sum bias 0), but median APE barely moves (25.9 vs columns 25.1), so it is NOT adopted (it would be an extra fitted constant for nothing).
* Candidate pile discriminators examined offline on val+test (group-level) and train: share of cross voxels, highest item lower rim (`h_p2`; covering items sit 11-52 mm above their support on val+test, side groups <= 4 mm, but a tall rounded item next to a short one also has a high rim: sweet potato 17 mm on the real scan), plan overlap fraction, plan overlap area, height difference in the overlap. No feature separates "nearest is better" from "worse" at group level (fraction of groups where nearest beats columns by sum |error|: 0.46-0.58 in every quartile of every feature): the median per-item effect is small and noisy. Plan overlap AREA (cells holding visible points of both items) was chosen for its physical meaning (an overhang or steep flank puts visible points of both in the same plan cell; a seam does not) and because it gives the signed bias closest to zero while keeping most of the val+test gain.
* The unit fixture (overhang pile of known volume) shares at least 40 cells (asserted; 5.4 % of the smaller item's cells), the real kiwi / sweet potato pair 11, three of the four v3 side-by-side groups 15, 27 and 38 cells (pair stats). A normalised overlap (fraction of the smaller item) rejected the fixture's genuine overhang (5.4 % < 10 %), so the gate is on absolute area.

### 9.3 Rule v2 (frozen)

1. Pile edge between two items: some visible point of one within `CONTACT_M` = 6 mm of the other (unchanged, 4 fusion voxels) AND at least `OVERLAP_MIN_CELLS` = **40** common 2 mm plan cells (1.6 cm2) holding visible points of both items. Groups = connected components of pile edges (so a chain keeps only its pile links; touching items without overlap stay on the per-item path with `frac` and the owner filter, exactly like flag off). Threshold origin: swept 10..100 cells on v3 train + val/test (items in a pile / signed bias of grouped items on train: 30 -> +2.7 %, **40 -> -0.9 %**, 50 -> -5.0 %, 60 -> -6.1 %; val+test median 16.7 at 30, 19.2 at 40, 19.8 at 60); 40 = first value with train bias at zero. Not tuned on v4, MF3D held-out, NV-3D or the real scans.
2. Grouped items keep the hidden-volume `frac`: volume = shell(partition raw) x (1 - f x own-column share), f = hidden_ml / carve_model_ml of the item's per-item value (the same fraction `run_meal` computes), own-column share = voxels in columns whose visible top is the item / its voxels. Origin: physical (the excess is a property of the part under the item's own visible surface; voxels taken from under a neighbour are not part of that hull); v3 train: dropping `frac` left +10 % signed bias on grouped items. Variants frac_all / frac_own differ by < 1 pp (train 28.0 vs 28.3 median APE): frac_own kept for the physical reading.
3. Everything else as sections 2-3 (cut-off 80 mm, tie 0.1 mm, voxel 2 mm, shell on the observed boundary). Record: `support.partition` = {mode, overlap_min, pairs: [{a, b, overlap_cells, overlap_frac}], groups}; items in a group: `volume_columns_ml`, `partition` {group, raw_ml, n_nearest, n_vox, n_own_col, n_gap, frac, cols_*}.

### 9.4 v3 results of the frozen rule (job 33062705; same table with the dev copy 33058300, identical to the digit)

v3 val+test, `eval.partition_report` (`$PROJ/resume_partition/out/report_v3_final.md`; subset medians are APE %, matched only (135 items), R2 columns -> R2n nearest, change [95 % CI]):

| subset | n | columns | nearest | change |
|---|---|---|---|---|
| all | 135 | 23.8 | 20.3 | -3.5 [-5.4, +0.0] |
| all, unmatched as 100 % | 142 | 24.8 | 23.6 | -1.2 [-5.7, +0.0] |
| non-leaf | 122 | 19.5 | 18.6 | -0.9 [-5.0, +0.0] |
| non-leaf, unmatched as 100 % | 129 | 22.4 | 19.2 | -3.3 [-5.3, +0.0] |
| isolated | 68 | 18.2 | 17.6 | -0.6 [-1.3, +0.0] |
| stacked | 67 | 28.8 | 26.9 | -1.9 [-12.7, +0.0] |
| rigid | 43 | 22.4 | 19.1 | -3.4 [-3.5, +0.0] |
| soft / pile | 70 | 16.3 | 15.6 | -0.7 [-7.4, +0.8] |
| leaf (GT-definition issue) | 13 | 639.3 | 673.6 | +34.4 [+0.0, +187.0] |
| topping / sauce | 9 | 58.4 | 63.1 | +4.7 [+0.0, +11.6] |
| bowl | 51 | 23.4 | 19.0 | -4.4 [-7.9, +0.0] |
| plate | 84 | 24.2 | 22.4 | -1.7 [-5.7, +1.3] |
| scene TOTAL APE (50) median / signed | | 16.1 / -11.1 | 13.3 / -6.4 | -2.8 [-6.9, +1.9] |

(The CIs have mass at exactly 0 because only 17 of 50 scenes contain a pile group, 38 items; the lower bounds are the bootstrap lower tail.) 17 scenes with a group; items outside any group differ from columns: 0; pile conservation: 0 groups differ. Grouped items by kind pair (median APE columns -> nearest): soft 27.0 -> 26.8 (n 14), rigid+soft 5.9 -> 17.3 (5), rigid 42.9 -> 9.5 (2), sauce+soft 36.6 -> 41.3 (2), leaf-containing 238.9 -> 263.8 / 343.1 -> 358.9 / 72.5 -> 55.1; all grouped (37 items) 56.1 -> 31.1 (signed -5.9 -> +6.4).

**v3 train (239 scenes, dev; frozen rule, job 33058299; GT from `gt.json`; computed by `/tmp`-side script from the pulled JSONs, bootstrap 10000 seed 0)**: 93 scenes with a pile group, 214 grouped items of 786 matched (814 GT).

| subset | n | columns APE / signed | nearest APE / signed | change [95 % CI] |
|---|---|---|---|---|
| all, matched only | 786 | 27.2 / -7.6 | 27.8 / -4.0 | +0.6 [-0.6, +2.9] |
| all, unmatched as 100 % | 814 | 28.6 | 29.7 | +1.2 [-0.7, +2.7] |
| non-leaf, matched | 742 | 24.7 / -9.6 | 25.8 / -6.4 | +1.1 [-0.4, +3.1] |
| grouped items | 214 | 30.1 / -6.0 | 32.7 / +25.2 (leaf items inflate the signed median) | +2.6 [-2.8, +12.8] |
| rigid (nv3d) | 419 | 25.0 / -7.2 | 27.3 / -1.3 | **+2.3 [+0.5, +4.5]** |
| soft pieces | 269 | 20.3 / -16.0 | 19.9 / -11.0 | -0.4 [-4.3, +1.8] |
| items outside a group | 572 | 26.1 | 26.1 | +0.0 |
| scene total APE median / signed | 239 scenes | 17.6 / -6.7 | 15.9 / -1.9 | |

Reading: on 239 + 50 dev scenes the partition (v2) does what it should in bias (signed -8 % -> -4 %, scene totals -6.7 -> -1.9 % signed) but is **neutral on the per-item median APE** (val+test -3.5, train +0.6, pooled about 0) and **significantly worse for rigid items on train** (+2.3 [+0.5, +4.5]): a rigid item in a pile takes hidden volume that is not its own. The honest summary: the pile-only rule does not improve per-item APE on v3 in a way that generalises between the two dev splits; it moves the sum of the pile closer to the total.

### 9.5 Real scans (sanity only; local, 1 thread, from a HEAD snapshot + my files; GT kiwi 90.5, sweet potato 252 mL from mass and handbook density)

| scan / item | columns | nearest v1 | nearest v2 | GT | APE columns / v1 / v2 |
|---|---|---|---|---|---|
| 212836 kiwi | 100.9 | 116.0 | **100.9** | 90.5 | 11.5 / 28.2 / 11.5 % |
| 212836 sweet potato | 259.4 | 266.9 | **259.4** | 252 | 2.9 / 5.9 / 2.9 % |
| 213105 sweet potato | 248.6 | 248.6 | 248.6 | 252 | 1.3 % unchanged |
| 213105 kiwi | 90.3 | 90.3 | 90.3 | 90.5 | 0.2 % unchanged |

212836: the pair's plan overlap is 11 cells (1.3 % of the smaller item) < 40, so it is not a pile and both items are bit-identical to flag off. v1's extra volume for the kiwi was 11.1 mL taken from the sweet potato's columns (1389 voxels, 10 % of the pile) plus 3.7 mL from dropping `frac`. This is a consequence of the rule by construction (the gate was built from the cell count of this pair together with v3), not an independent test; n = 1 pair.

### 9.6 Regression (single-item sets, frozen code, PN vs PC; jobs 33062706-08 vs 33050308/18/19)

`python -m eval.partition_report reg ...PC ...PN`: MF3D held-out 63: identical 63, different 0; NV-3D clean (all 105 scans of `nv3d_e2e/scans`, includes the 99): identical 105, different 0; NV-3D drifted (105): identical 105, different 0; no scan has a contact group; largest difference 0.000000 mL. (v1 code: also 63 / 105 / 105 identical, jobs 33050320-22.)

### 9.7 Tests

`tests/test_partition.py` + `test_partition_report.py`: 12 passed (new: `test_plan_overlap_separates_a_pile_from_side_by_side`, `test_apply_nearest_applies_the_hidden_fraction_to_the_own_column_share`; the run_meal wiring test now asserts that touching side-by-side boxes take the per-item path untouched and record their overlap). Full suite via the shared wrapper: **297 passed, 22 skipped** (373.7 s; includes other agents' new tests).

### 9.8 Recommendation (v4 numbers to be added by the orchestrator)

Keep `--partition columns` the default; `nearest` stays opt-in. Evidence: per-item APE neutral across the two v3 dev splits (-3.5 on val+test, +0.6 on train, rigid +2.3 [+0.5, +4.5] worse on train), better only in the sum / scene-total bias (-11 % -> -6 %, train -6.7 -> -1.9 %), 10-20 % of items affected, real scans unchanged by construction. If v4 shows the same neutral median and the bias gain, do not default it on. Unverified: whether the gate generalises (40 cells is a v3 fit; v3 side-by-side groups are few), whether a kind-specific rule for rigid items would help (not tried), any real stacked scan (none exists).


### 9.9 v4 single look (2026-11-11, pointer)

See PLATED_RUNMEAL.md section 11 (v4 is NOT pristine held-out; jobs 33065231/33065232/33065233). `--partition nearest` on v4 (50 scenes, 162 matched): per-item median APE 38.0 -> 35.6 (-2.3 [-7.7, +1.1]), signed -11.8 -> -6.2, scene total 19.2 -> 17.0 (signed -11.6 -> -5.8); isolated items +3.3 [+0.0, +7.3], stacked -7.0 [-11.8, +0.0]; 15 scenes with a pile group, items outside groups identical (0 differ). Same pattern as v3: neutral median, better bias and total. Opt-in, default unchanged. The combination with `--merge instance` was not run (needs a `RUNGS` entry).
