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
