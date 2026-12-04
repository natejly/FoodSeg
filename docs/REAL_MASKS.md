# Real-scan masks: why the automatic chain is 11-13 % low on the towel scan (`realmask`)

Track MAIN/realmask, 2026-12-03 / 04. A DIAGNOSIS on N = 4 item measurements (2 real scans x kiwi and sweet potato; truth = weighed mass / handbook density, 90.5 and 252 mL, not a displacement volume). **Nothing was tuned, nothing in `pipeline/foodscan/`, `pipeline/eval/frozen_*` or `scripts/bouchet/frz_*` was changed**; FROZEN-1 is as committed (c9364d1c). Code: `pipeline/eval/rmask_{gpu,run,table,overlay,dumpcmp,dev,devsum}.py`, jobs `scripts/bouchet/rmask_*`. Results: `results/realmask/` (`factor_table.md`, `factor_table_compact.md`, `cells/*.json`, `dumpcmp/`, `refine_decision_real.json`, `dev_vp_summary.json`, overlays). GPU used: one SAM 3 dump, 307 s wall (about 0.09 GPU-h of the 2 GPU-h allowed, job `rmask_dump` 35665004); everything else is CPU.

## 0. Answer first

1. **The masks are not the cause.** The stored masks are reproduced pixel for pixel by today's SAM 3 with the original prompts (290 / 292 and 206 / 207 frames identical, at most 2 pixels differing), and the live masks of the frozen run ("single food item", 8B or A5 names) have per-frame IoU 0.997-0.999 and area ratio 1.001-1.003 against the stored masks in all 292 / 207 frames: two items, no split, no merge, no plate / towel pixels, no frame without a mask. Twenty mask cells (generic phrase food / single food item, name prompts fruit / kiwi / mango / none, merge name / none, P8a, floors 0.2-0.5) move the four volumes by at most 1.8 % at a fixed volume path (0.2-0.4 % at the live path); one pixel of erosion or dilation moves them by at most 0.7 %.
2. **The cause is the stage order of the live main path, not a mask.** `run_meal.run(segment=True)` fuses and refines the poses *before* SAM 3 has produced any mask. The pose refinement then uses its depth-only accept rule (held-out whole-cloud gain >= 0.30) and `support_local` is skipped ("no masks"). Gate g1 / REAL_CHECK T2 (and every GTM arm) give `run_meal` the masks up front, so the refinement uses its object rule (held-out food and silhouette gains). On the **towel scan the same refinement has gain 0.268 (< 0.30) and is refused**: the raw ARKit poses are fused and the carved volume is 10-13 % lower (78.6 / 224.3 mL, which is exactly the REAL_CHECK T5 `norefine` result of the same scan); with the masks available it is accepted (gain 0.271, food gain 0.313) and the volumes are 90.0-90.3 / 248.7-249.2 mL. On the plate scan the refinement is accepted either way (gain 0.53).
3. **2 x 2 (volumes in mL; towel kiwi / sweet potato).** stored masks, stored path 90.0 / 248.7 (= g1); live masks, stored path 90.3 / 249.2; stored masks, live path 78.57 / 224.28; live masks, live path 78.57 / 224.31 (= BASE). Switching the masks changes the towel volumes by 0.0-0.3 %; switching the path by -13.0 / -10.0 %.
4. **Between-scan ratio of the same item (plate / towel, kiwi and sweet potato):** stored masks and stored path 1.097 / 1.037; live masks, stored path 1.115 / 1.041; live path (either masks) 1.29 / 1.16-1.17. The live path treats the two scans differently (refinement accepted on one, refused on the other); applying one treatment to both gives ratios of 1.07-1.12 / 1.03-1.04 (even `norefine` on both: 1.068 / 1.025).
5. The same path difference exists in simulation (section 5): with GT masks held fixed, the live path moves the median DEV item volume by -1.1 % (stock) / -1.6 % (T2), the median signed error from +10.6 to +5.7 % (stock) and from +2.0 to -0.2 % (T2), and flips the refinement decision in 2 of 21 stock scenes (items -68 ... +5 %); `support_local` is inert in simulation too (132 of 132 item volumes identical). So the GTM arms (g2 / g3) are not the volume ceiling of the live arms.
6. Options for the planner, each with its risk and whether it touches FROZEN-1: section 7. What two scans cannot tell: section 8.

## 1. How the two sets of masks were made (read from the stored files, the git history and the code)

### 1.1 The stored masks (`$P/geom_real/masks/<scan>/masks`, the masks behind REAL_CHECK T2)

* **Run.** `scripts/bouchet/real_meal.sbatch` (commit e165d432, removed from the tree in the 2026-12-01 cleanup, still in git): `python -m foodscan.run_meal <scan> --segment --names "kiwi,sweet potato" --no-nutrition`, one GPU job, both scans. The mask files are dated 2026-10-18 08:13 (towel) and 08:17 (plate) EDT (`ls --time-style=full-iso`), i.e. (inferred from these times and from the field `prompt` in the stored `instances.json`) the second SAM 3 run, made after the prompt / name split commit c468b01b; the directory itself was created at 22:29 / 22:45 on 2026-10-17 (first run; the plate scan's console log `results/real_meals/20261017_212836_scan/run.log` reads `image: 3 food instances (3 named), prompts ['fruit', 'sweet potato']` and names the item "fruit"). `segment.py` of that commit has `simplify_names=True` by default, so the name `kiwi` was asked as the prompt **"fruit"**.
* **Prompts and thresholds** (stored `concepts.json`): generic concept = the literal phrase **"food"**, score >= 0.3; name prompts **"sweet potato" (>= 0.2)** and **"fruit" (>= 0.3, a vague one-word name)**; aux prompts plate / bowl / cup (container, 0.3) and fork / knife / spoon / napkin / phone (clutter, 0.3). SAM 3 image mode (`"mode": "image"`), image side 1008, **every frame** (292 and 207), label maps at <= 960 px, linker `covote` (raw ids 584 -> 3 clusters in the plate scan, 414 -> 2 in the towel scan), no OOM rebuild. The item instances come from the generic detections; the name prompts only name them (majority of the covered pixels) or split an instance when a name mask covers a sub-region (IoU < 0.7, > 5 % of its area).
* **Merge / post-processing: none in the segmentation** (no `PostOpts`, no 2D split, no erosion, no hole filling, no CRF). Plate scan: 3 ids (1 kiwi, 2 sweet potato, 3 = a 16-frame fragment of the sweet potato that the "fruit" prompt had named "kiwi"; the lift's id repair merges 3 into 2, `merged_ids {"3": 2}`); towel scan: 2 ids. `eval.realcheck_run.NAMES` re-labels the ids with the oracle names.
* **What REAL_CHECK T2 / gate g1 did with them.** Not the 2026-10-17 volumes (old pipeline, envelope 121 / 287 mL). The current `run_meal` defaults (carve stack, pose refinement ON, support_local ON, `dish_surface flat`, `merge name`, learned correction OFF) applied to the stored masks with `masks_dir` given, all frames: 98.8 / 258.0 / 90.0 / 248.7 mL. **The masks exist before the pose refinement runs.**

### 1.2 The live masks of the frozen run (`results/frozen/real`, arms BASE and FROZEN-1)

* **BASE** = `foodscan.main.run(plated_stack=True)` -> `run_meal.run(segment=True, vlm_names=True, ...)`: pose refinement and fusion first, then the Qwen3-VL-8B names (`kiwi`, `sweet potato`, whole names) as SAM 3 prompts, then SAM 3 image mode on every frame (dump replay, floor 0.05, <= 60 detections per prompt, image side 1008): generic key = the phrase **"single food item"** (`PLATED_STACK["generic_prompt"]`), name prompts "kiwi" / "sweet potato" (0.2), aux as above (0.3), generic threshold 0.3, linker `covote`, **`merge none`**, learned correction OFF in every frozen arm (it is ON in the shipped plated stack).
* **FROZEN-1** = pass A (generic + aux) -> instances -> A5 names (SigLIP 2 + MiniCPM-V; "mango", "sweet potato") -> pass B -> **P8a** (k best detections per frame and name; names only, the generic key is untouched) -> the same shipped path -> A1 names. Its volumes equal BASE (same instances).
* Plated stack "forced on" and the **shipped automatic gate** are the same for these scans: `main.gate_decision(None, {}, names)` returns `plated True` for `['kiwi', 'sweet potato']` and for `['mango', 'sweet potato']` (2 distinct items >= `GATE_MIN_ITEMS`; checked by calling the function). The shipped automatic stack would additionally switch the learned correction ON (REAL_CHECK T2: 21-31 % low); the frozen arms switch it off, so it is in neither number.

### 1.3 Every difference between the two configurations

| # | factor | stored masks (g1 / REAL_CHECK) | live masks (BASE / FROZEN-1) | measured here |
|---|---|---|---|---|
| 1 | generic phrase | "food" | "single food item" | cells `N_F*` vs `N_S*` |
| 2 | name prompts | "fruit" (simplified from kiwi) + "sweet potato" | "kiwi" + "sweet potato" (8B) / "mango" + "sweet potato" (A5) | `N_*k / *f / *0`, `O_a5` |
| 3 | P8a filter on name detections | none | FROZEN-1 only | `O_p8`, `O_a5` |
| 4 | merge | `name` | `none` | `*_name` vs `*_none` |
| 5 | thresholds | generic 0.3, names 0.2 (vague 0.3), aux 0.3 | the same | `O_food02 / 04 / 05` |
| 6 | frames given to SAM 3 | all (292 / 207) | all | identical; sensitivity `O_stride2 / 4` (every 2nd / 4th frame) |
| 7 | post-processing | none | none | `O_erode1 / O_dilate1` (sensitivity) |
| 8 | SAM 3 weights, image side, floor, backend code | `facebook/sam3`, 1008; `Sam3ImageBackend` functionally unchanged since 2026-10-16 (LoRA options added, off by default) | same | dump comparison, 3.4 |
| 9 | instance-naming code | `_choose_name` majority (segment.py of 2026-10-17) | + `name_generic`, `relative_names`, specific-over-vague (2026-11) | changes names, not masks |
| 10 | **masks before pose refinement / mask evidence?** | **yes**: refinement rule `object` (silhouette term; held-out food and silhouette gains), `support_local` ON | **no**: rule `depth` (whole-cloud held-out gain >= 0.30), `support_local` skipped ("no masks") | **the 2 x 2 of 3.1** |
| 11 | learned correction | OFF | OFF in the frozen arms, ON in the shipped plated stack | in neither number |

## 2. Method

A **cell** is a mask configuration (`rmask_run.CELLS`, a fixed grid, nothing tuned); each cell is run on both scans and yields two volumes per item, one per **volume path**:

* **live path**: what the shipped main path does. Replay cells call `run_meal.run(segment=True, sam_replay=...)` exactly as `foodscan.main.run` does (SAM 3 detections served from a dump through the unchanged `segment_scan`, lift and volume stage). Stored-mask cells give `run_meal` the stored masks but with `support_local=False` and the maskless refinement keywords that `run_meal` itself uses when no mask exists (`w_sil 0, rule depth`). Validity: cell `O_live` / live path reproduces BASE of `results/frozen/real` to the third decimal (kiwi / sweet potato 101.668 / 262.153 mL plate scan, 78.566 / 224.314 mL towel scan, both identical to the run JSONs).
* **stored path**: what gate g1 did. The masks exist before the refinement (replay cells: the masks written by the live run are handed back to `run_meal` as `masks_dir`; stored-mask cells: the stored directory). Validity: cell `STORED` / stored path reproduces g1 (98.801 / 257.998 / 90.047 / 248.742 mL, identical to `results/frozen/gates.json`).
* Extra variants on the same masks: `sl_off` (masks first, `support_local` off), `rf_off` (masks first, maskless refinement), `norefine` (pose refinement off).
* Item matching: a live item is matched to the stored item (kiwi / sweet potato) with the larger mean per-frame IoU; per-frame area ratio and IoU are over all frames, against the stored label maps (960 x 720). Between-scan ratio = plate volume / towel volume of the same item.
* SAM 3 dump (`rmask_gpu`, 16 prompts, every key its own phrase, floor 0.05, cap 60, image side 1008, all frames of both scans) so that the original prompt set could be replayed; compared with the dump of the frozen run (`rmask_dumpcmp`).

## 3. Results

### 3.1 The 2 x 2: masks x volume path (volumes in mL, error against 90.5 / 252 mL)

| masks | volume path | plate kiwi | plate SP | towel kiwi | towel SP | ratio kiwi | ratio SP | pose refinement plate / towel |
|---|---|---|---|---|---|---|---|---|
| stored | stored (REAL_CHECK, g1) | 98.8 (+9.2 %) | 258.0 (+2.4 %) | 90.0 (-0.5 %) | 248.7 (-1.3 %) | 1.097 | 1.037 | accepted / accepted |
| live (BASE) | stored | 100.6 (+11.2 %) | 259.5 (+3.0 %) | 90.3 (-0.3 %) | 249.2 (-1.1 %) | 1.115 | 1.041 | accepted / accepted |
| stored | live | 101.5 (+12.2 %) | 261.1 (+3.6 %) | 78.6 (-13.2 %) | 224.3 (-11.0 %) | 1.292 | 1.164 | accepted / **refused** |
| live (BASE) | live | 101.7 (+12.3 %) | 262.2 (+4.0 %) | 78.6 (-13.2 %) | 224.3 (-11.0 %) | 1.294 | 1.169 | accepted / **refused** |
| stored, `norefine` (REAL_CHECK T5: 84.0 / 230.7 / 78.6 / 224.3) | - | 84.0 (-7.2 %) | 230.7 (-8.5 %) | 78.6 (-13.2 %) | 224.3 (-11.0 %) | 1.069 | 1.029 | off / off |

Estimator gate in every cell: **carve** (never plane closing); depth-noise estimate 2.3 mm (plate scan) and 4.4 / 4.5 mm (towel scan, live / stored path). Items found: 2 in every cell, no extra item, no dropped item.

### 3.2 The decision that carries the effect (`results/realmask/refine_decision_real.json`, from the run JSONs of the frozen run)

| scan | path | rule | held-out whole-cloud gain | other gains | decision | median / max pose move |
|---|---|---|---|---|---|---|
| plate | live (BASE) | depth, needs >= 0.30 | 0.533 | obj 0.587 | accepted | 9.2 / 15.2 mm, 4.3 deg |
| plate | masks first (g1) | object (needs all >= 0.03 / 0.10 / 0) | 0.531 | food 0.539, sil 0.798 | accepted | 9.5 / 14.2 mm, 3.3 deg |
| towel | live (BASE) | depth, needs >= 0.30 | **0.268** | obj 0.371 | **refused** (`gain_all 0.268 gain_obj 0.371`) | - |
| towel | masks first (g1) | object | 0.271 | food 0.313, sil 0.465 | accepted | 7.8 / 11.9 mm, 2.2 deg |

The held-out residual of the refined poses is 27-53 % lower than that of the raw ARKit poses in both scans (towel 2.56 -> 1.87 mm), and the solution is essentially the same in the two rules (0.268 vs 0.271); only the accept test differs, and it sits 0.03 below its threshold on the towel scan. Without refinement the towel scan fuses a footprint 6 % smaller (SP 63.7 vs 67.8 cm2, kiwi 30.9 vs 32.8 cm2) and 1 mm lower (SP 50.7 vs 51.7 mm), and the carved volume is 10-13 % lower. `support_local` is inert on these scans: `sl_off` equals the stored path to 0.01 mL in both scans; `rf_off` equals the live path to 0.01 mL. The live runs record the situation themselves: `support.pose_correct.refine.mask_note = "no masks: refined without the silhouette term / object rule"` and `support.mask_evidence = {"support_local": false, "skipped": "no masks"}` in the run JSONs of both live scans (`results/realmask/refine_decision_real.json`), and the same `"no masks"` skip is in the run JSON of every scene of every live DEV arm (BASE, CAP, SEG, FROZEN1, NAM8, ORN_T2: 21 of 21 each; 0 of 21 in GTM_T0 / GTM_T2; counted with `grep -l` on `$S/frozen/dev/runs/<arm>/*/*.json`).

### 3.3 One factor at a time (`results/realmask/factor_table_compact.md`; the full table with every volume-path variant is `factor_table.md`)

Volumes are kiwi / sweet potato in mL (error against truth). Mask columns: mean per-frame area of the cell's masks relative to the stored masks, and mean per-frame IoU with them (kiwi / sweet potato; plate; towel). "Stored path" and "live path" as in section 2.

| change | cell | STORED PATH plate: kiwi / SP mL (err) | towel | ratio plate/towel kiwi, SP | LIVE PATH plate | towel | ratio | masks vs stored: area x, kiwi / SP (plate; towel) | IoU kiwi / SP (plate; towel) | gate plate; towel (live path) |
|---|---|---|---|---|---|---|---|---|---|---|
| **2 x 2** | | | | | | | | | | |
| stored masks (REAL_CHECK, g1) | STORED | 98.8 / 258.0 (9.2 / 2.4 %) | 90.0 / 248.7 (-0.5 / -1.3 %) | 1.097, 1.037 | 101.5 / 261.1 (12.2 / 3.6 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.292, 1.164 | 1.000 / 1.000; 1.000 / 1.000 | 1.000 / 1.000; 1.000 / 1.000 | carve 2.3mm; carve 4.4mm |
| live masks of the frozen run (BASE) | O_live | 100.6 / 259.5 (11.2 / 3.0 %) | 90.3 / 249.2 (-0.3 / -1.1 %) | 1.115, 1.041 | 101.7 / 262.2 (12.3 / 4.0 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.294, 1.169 | 1.003 / 1.002; 1.003 / 1.001 | 0.997 / 0.998; 0.997 / 0.999 | carve 2.3mm; carve 4.4mm |
| **from the stored configuration, one factor at a time** | | | | | | | | | | |
| stored configuration re-run on today's SAM 3 (generic food, fruit + sweet potato, merge name) | N_Ff_name | 98.8 / 258.0 (9.2 / 2.4 %) | 90.0 / 248.7 (-0.5 / -1.3 %) | 1.097, 1.037 | 101.5 / 261.1 (12.2 / 3.6 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.292, 1.164 | 1.000 / 1.000; 1.000 / 1.000 | 1.000 / 1.000; 1.000 / 1.000 | carve 2.3mm; carve 4.4mm |
| generic phrase food -> single food item | N_Sf_name | 100.6 / 259.5 (11.2 / 3.0 %) | 90.3 / 249.2 (-0.3 / -1.1 %) | 1.115, 1.041 | 101.7 / 262.2 (12.3 / 4.0 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.294, 1.169 | 1.003 / 1.002; 1.003 / 1.001 | 0.997 / 0.998; 0.997 / 0.999 | carve 2.3mm; carve 4.4mm |
| name prompts fruit -> kiwi | N_Fk_name | 98.8 / 258.0 (9.2 / 2.4 %) | 90.0 / 248.7 (-0.5 / -1.3 %) | 1.097, 1.037 | 101.5 / 261.1 (12.2 / 3.6 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.292, 1.164 | 1.000 / 1.000; 1.000 / 1.000 | 1.000 / 1.000; 1.000 / 1.000 | carve 2.3mm; carve 4.4mm |
| name prompts -> none (generic only) | N_F0_name | 98.8 / 258.0 (9.2 / 2.4 %) | 90.0 / 248.7 (-0.5 / -1.3 %) | 1.097, 1.037 | 101.5 / 261.1 (12.2 / 3.6 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.292, 1.164 | 1.000 / 1.000; 1.000 / 1.000 | 1.000 / 1.000; 1.000 / 1.000 | carve 2.3mm; carve 4.4mm |
| merge name -> none | N_Ff_none | 98.8 / 258.0 (9.2 / 2.4 %) | 90.0 / 248.7 (-0.5 / -1.3 %) | 1.097, 1.037 | 101.5 / 261.1 (12.2 / 3.6 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.292, 1.164 | 1.000 / 1.000; 1.000 / 1.000 | 1.000 / 1.000; 1.000 / 1.000 | carve 2.3mm; carve 4.4mm |
| **from the live configuration, one factor at a time** | | | | | | | | | | |
| live configuration (single food item, 8B names kiwi + sweet potato, merge none) | O_live | 100.6 / 259.5 (11.2 / 3.0 %) | 90.3 / 249.2 (-0.3 / -1.1 %) | 1.115, 1.041 | 101.7 / 262.2 (12.3 / 4.0 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.294, 1.169 | 1.003 / 1.002; 1.003 / 1.001 | 0.997 / 0.998; 0.997 / 0.999 | carve 2.3mm; carve 4.4mm |
| merge none -> name | O_live_mname | 100.6 / 259.5 (11.2 / 3.0 %) | 90.3 / 249.2 (-0.3 / -1.1 %) | 1.115, 1.041 | 101.7 / 262.2 (12.3 / 4.0 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.294, 1.169 | 1.003 / 1.002; 1.003 / 1.001 | 0.997 / 0.998; 0.997 / 0.999 | carve 2.3mm; carve 4.4mm |
| generic phrase single food item -> food | N_Fk_none | 98.8 / 258.0 (9.2 / 2.4 %) | 90.0 / 248.7 (-0.5 / -1.3 %) | 1.097, 1.037 | 101.5 / 261.1 (12.2 / 3.6 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.292, 1.164 | 1.000 / 1.000; 1.000 / 1.000 | 1.000 / 1.000; 1.000 / 1.000 | carve 2.3mm; carve 4.4mm |
| name prompts kiwi -> fruit | N_Sf_none | 100.6 / 259.5 (11.2 / 3.0 %) | 90.3 / 249.2 (-0.3 / -1.1 %) | 1.115, 1.041 | 101.7 / 262.2 (12.3 / 4.0 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.294, 1.169 | 1.003 / 1.002; 1.003 / 1.001 | 0.997 / 0.998; 0.997 / 0.999 | carve 2.3mm; carve 4.4mm |
| name prompts -> none | O_gen_only | 100.6 / 259.5 (11.2 / 3.0 %) | 90.3 / 249.2 (-0.3 / -1.1 %) | 1.115, 1.041 | 101.7 / 262.2 (12.3 / 4.0 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.294, 1.169 | 1.003 / 1.002; 1.003 / 1.001 | 0.997 / 0.998; 0.997 / 0.999 | carve 2.3mm; carve 4.4mm |
| P8a top-1 filter on the name detections | O_p8 | 100.6 / 259.5 (11.2 / 3.0 %) | 90.3 / 249.2 (-0.3 / -1.1 %) | 1.115, 1.041 | 101.7 / 262.2 (12.3 / 4.0 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.294, 1.169 | 1.003 / 1.002; 1.003 / 1.001 | 0.997 / 0.998; 0.997 / 0.999 | carve 2.3mm; carve 4.4mm |
| A5 names (mango + sweet potato) with P8a = FROZEN-1 | O_a5 | 100.6 / 259.5 (11.2 / 3.0 %) | 90.3 / 249.2 (-0.3 / -1.1 %) | 1.115, 1.041 | 101.7 / 262.2 (12.3 / 4.0 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.294, 1.169 | 1.003 / 1.002; 1.003 / 1.001 | 0.997 / 0.998; 0.997 / 0.999 | carve 2.3mm; carve 4.4mm |
| generic / name floor 0.2 / 0.2 | O_food02 | 100.6 / 259.5 (11.2 / 3.0 %) | 90.3 / 249.2 (-0.3 / -1.1 %) | 1.115, 1.041 | 101.7 / 262.2 (12.3 / 4.0 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.294, 1.169 | 1.003 / 1.002; 1.003 / 1.001 | 0.997 / 0.998; 0.997 / 0.999 | carve 2.3mm; carve 4.4mm |
| generic floor 0.4 | O_food04 | 100.6 / 259.5 (11.2 / 3.0 %) | 90.3 / 249.2 (-0.3 / -1.1 %) | 1.115, 1.041 | 101.7 / 262.2 (12.3 / 4.0 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.294, 1.169 | 1.003 / 1.002; 1.003 / 1.001 | 0.997 / 0.998; 0.997 / 0.999 | carve 2.3mm; carve 4.4mm |
| generic / name floor 0.5 / 0.5 | O_food05 | 100.6 / 259.5 (11.2 / 3.0 %) | 90.3 / 249.2 (-0.3 / -1.1 %) | 1.115, 1.041 | 101.7 / 262.2 (12.3 / 4.0 %) | 78.6 / 224.3 (-13.2 / -11.0 %) | 1.294, 1.169 | 1.003 / 1.002; 1.003 / 1.001 | 0.997 / 0.998; 0.997 / 0.999 | carve 2.3mm; carve 4.4mm |
| every 2nd frame given to SAM 3 and the pipeline (146 / 104 frames) | O_stride2 | 101.5 / 266.2 (12.1 / 5.7 %) | 90.9 / 250.0 (0.5 / -0.8 %) | 1.116, 1.065 | 101.9 / 264.4 (12.6 / 4.9 %) | 79.5 / 225.5 (-12.1 / -10.5 %) | 1.282, 1.172 | 1.003 / 1.002; 1.003 / 1.001 | 0.997 / 0.998; 0.997 / 0.999 | carve 2.3mm; carve 4.5mm |
| every 4th frame (73 / 52 frames) | O_stride4 | 103.1 / 262.5 (13.9 / 4.2 %) | 91.5 / 249.7 (1.1 / -0.9 %) | 1.127, 1.051 | 102.5 / 263.9 (13.2 / 4.7 %) | 81.0 / 223.8 (-10.5 / -11.2 %) | 1.264, 1.179 | 1.002 / 1.001; 1.003 / 1.001 | 0.997 / 0.998; 0.997 / 0.999 | carve 2.3mm; carve 4.6mm |
| **sensitivity (not a difference between the two configurations)** | | | | | | | | | | |
| generic masks eroded 1 px (1008 grid) | O_erode1 | 100.7 / 258.2 (11.3 / 2.4 %) | 89.7 / 248.2 (-0.9 / -1.5 %) | 1.122, 1.040 | 101.4 / 263.1 (12.0 / 4.4 %) | 78.6 / 223.9 (-13.2 / -11.1 %) | 1.291, 1.175 | 0.981 / 0.985; 0.980 / 0.984 | 0.981 / 0.985; 0.980 / 0.984 | carve 2.3mm; carve 4.4mm |
| generic masks dilated 1 px (1008 grid) | O_dilate1 | 101.1 / 259.0 (11.7 / 2.8 %) | 90.1 / 249.3 (-0.5 / -1.1 %) | 1.122, 1.039 | 101.8 / 262.3 (12.5 / 4.1 %) | 78.7 / 225.5 (-13.1 / -10.5 %) | 1.294, 1.163 | 1.024 / 1.018; 1.026 / 1.019 | 0.977 / 0.983; 0.975 / 0.981 | carve 2.3mm; carve 4.4mm |

Reading (all cells, both scans): (a) **volume path**: stored -> live path with the masks fixed is the only factor that moves the towel volumes (-12.7 / -9.8 % with the stored masks, -13.0 / -10.0 % with the live masks); (b) **masks**: with the original prompts today's SAM 3 reproduces the stored cell to the last digit (`N_Ff_name`: IoU 1.000, area 1.000, g1 volumes); the generic phrase food -> single food item changes the masks by +0.1-0.3 % in area (IoU 0.997-0.999) and the stored-path volumes by +1.8 / +0.6 % (plate) and +0.3 / +0.2 % (towel), +0.2 / +0.4 % and 0.0 % at the live path; name prompts (fruit / kiwi / none), merge name / none, P8a, the A5 names (mango), floors 0.2-0.5: 0.0 % (identical masks; names only name instances and the generic masks are the instances); one pixel of erosion / dilation of the generic masks (1008 grid): area -2 % / +2 %, volumes within -0.7 ... +0.5 % at the stored path and -0.3 ... +0.5 % at the live path. (c) **frames given to SAM 3**: every 2nd / 4th frame (146 / 73 and 104 / 52 frames) changes the volumes by -0.2 ... +3.1 % at the live path and +0.2 ... +2.6 % at the stored path (upward, as the subset means of docs/REAL_CHECK.md T3), masks unchanged (IoU 0.997-0.999 on the used frames), and leaves the path effect as it is (towel refinement refused with the live path, accepted with masks first, in both). The plate scan's +12 % (live) against +9 % (stored) is therefore +2.7 % from the path (stored masks 98.8 -> 101.5) plus +0.2 % from the generic phrase at the live path (+1.8 % at the stored path), not a mask problem.

### 3.4 Raw SAM 3 detections (`results/realmask/dumpcmp/*.json`, score >= 0.3, mean over 292 / 207 frames)

| prompt | detections per frame | covers kiwi (plate; towel) | covers sweet potato (plate; towel) | outside both items | frames with a detection |
|---|---|---|---|---|---|
| food | 2.00; 2.00 | 0.999; 0.999 | 0.999; 1.000 | 0.06 %; 0.07 % | 292; 207 |
| single food item | 2.00; 2.00 | 0.999; 0.999 | 0.999; 1.000 | 0.24 %; 0.25 % | 292; 207 |
| fruit | 1.93; 1.96 | 0.964; 0.979 | 0.961; 0.975 | 0.13 %; 0.13 % | 282; 203 |
| kiwi | 1.16; 1.33 | 0.772; 0.833 | **0.383; 0.492** | 0.28 %; 0.29 % | 226; 173 |
| sweet potato | 0.93; 0.93 | 0.000; 0.000 | 0.927; 0.926 | 0.09 %; 0.08 % | 271; 192 |
| mango | 0.10; 0.13 | 0.072; 0.077 | 0.031; 0.053 | 0.24 %; 0.39 % | 21; 16 |

Both generic phrases return exactly two detections in every frame, each covering 99.9 % of its food, with 0.06-0.25 % of the union outside the two foods (nothing on the plate, the towel or the shadows): SAM 3 sees the two foods as two clean objects. The name prompts are the unreliable ones (`kiwi` covers 38-49 % of the sweet potato, `fruit` fires on both, `mango` hardly fires), which is why the pipeline uses the generic masks as instances and the names only to label them (docs/SAM_PROMPTING.md; docs/REAL_CHECK.md 3(e) reports the same coverage, "the food prompt covers 0.999 of both items").
**Reproducibility:** the frozen run's dump and this track's dump (a separate GPU job) hold identical top detections for `single food item`, `kiwi`, `sweet potato` (mean absolute top-score difference 0.0000, maximum 0.0005; mean IoU of the top masks 1.0; no difference in the number of detections >= 0.3). The stored masks (2026-10-18) against `N_Ff_name` (today, original prompts): 290 / 292 and 206 / 207 frames identical, at most 2 differing pixels in a frame, identical instance ids, names, frame counts and mean scores (0.9648052894905822 on both).

## 4. How the masks differ (task 3), per scan, in plain terms

Live masks (BASE; FROZEN-1 has the same instances) against the stored masks, all frames (`factor_table.md`, `overlay_live_vs_stored_*`):

| | plate scan (292 frames) | towel scan (207 frames) |
|---|---|---|
| items, extra items, frames with a mask | 2, 0, kiwi 292 / SP 292 | 2, 0, kiwi 207 / SP 207 |
| mean per-frame area, live / stored | kiwi 1.003, SP 1.002 | kiwi 1.003, SP 1.001 |
| mean per-frame IoU | kiwi 0.997, SP 0.998 | kiwi 0.997, SP 0.999 |
| worst frame IoU (kiwi) | 0.996 (frame 289) | 0.992 (frame 93) |

* **Does the live mask miss part of the item?** No (area ratio >= 1.00, IoU >= 0.99 in the worst frame). **Include plate / towel / shadow?** Only boundary pixels: the live mask is 0.1-0.3 % larger in area (the "single food item" phrase has a slightly looser boundary than "food"), concentrated on the contour (blue fringe in the difference panels); precision against the stored mask 0.997-0.999. **Split?** No; the plate scan's 16-frame fragment (id 3) is the same fragment in both runs and the lift merges it into the sweet potato in both. **Merge the two items?** No (the two generic detections are separate in every frame). **Disappear in some frames?** No.
* Overlays (`results/realmask/overlay_live_vs_stored_<scan>_<k>_<frame>.png`, 3 per scan: the worst, the median and the best frame by kiwi IoU; panels stored | live | difference, red = stored only, blue = live only): the two masks are indistinguishable by eye in all six; the differences are single-pixel fringes.
* What does differ between the two runs is not in the masks: the poses and the fused geometry (section 3.2).

## 5. Does the same path difference exist in the simulated DEV scenes? (`results/realmask/dev_vp_summary.json`)

The 21 DEV plate scenes, stock capture T0 and low-ring capture T2 (the lists of docs/FROZEN_CONFIG.md 8.2), GT masks and GT names, shipped main path with the plated stack, learned correction OFF, run twice per scene: **stored** = masks exist before the refinement (this is the GTM_* arm; it reproduces the stored GTM per-item volumes to 8.6e-12 mL, a validity check) and **live** = the conditions of the live arms (`support_local` off, maskless refinement). The masks are identical in the two runs.

| capture | volume path | refinement accepted / refused (scenes) | median signed error % | median APE % | paired change vs stored: median (quartiles; 10 / 90 %; min / max) % | items with abs change > 2 % | scenes whose decision differs from stored |
|---|---|---|---|---|---|---|---|
| stock T0 | stored (= GTM arm: masks first) | 20 / 1 | +10.57 | 13.62 | - | - | none |
| stock T0 | live (maskless refinement + support_local skipped) | 20 / 1 | +5.69 | 12.74 | -1.09 (-2.49, -0.15; -15.1 / +0.8; -67.9 / +5.2) | 36 % of 66 | s901010, s902008 |
| stock T0 | support_local off only | 20 / 1 | +10.57 | 13.62 | +0.00 (+0.00, +0.00; +0.0 / +0.0; +0.0 / +0.0) | 0 % of 66 | none |
| stock T0 | maskless refinement only | 20 / 1 | +5.69 | 12.74 | -1.09 (-2.49, -0.15; -15.1 / +0.8; -67.9 / +5.2) | 36 % of 66 | s901010, s902008 |
| low-ring T2 | stored (= GTM arm: masks first) | 20 / 1 | +2.05 | 11.34 | - | - | none |
| low-ring T2 | live (maskless refinement + support_local skipped) | 20 / 1 | -0.25 | 10.20 | -1.58 (-2.53, -0.36; -3.4 / +0.4; -20.0 / +1.8) | 36 % of 66 | none |
| low-ring T2 | support_local off only | 20 / 1 | +2.05 | 11.34 | +0.00 (+0.00, +0.00; +0.0 / +0.0; +0.0 / +0.0) | 0 % of 66 | none |
| low-ring T2 | maskless refinement only | 20 / 1 | -0.25 | 10.20 | -1.58 (-2.53, -0.36; -3.4 / +0.4; -20.0 / +1.8) | 36 % of 66 | none |

66 plate items in 21 scenes per capture; V_g = mesh volume (results/frozen/dev/items.csv); the `stored` rows equal the GTM_T0 / GTM_T2 rows of docs/FROZEN_CONFIG.md 8.2 (signed +10.57 / +2.05, APE 13.62 / 11.34). `support_local` off changes none of the 132 item volumes; the maskless refinement alone reproduces the `live` row exactly: the whole effect is the refinement accept rule.

The live conditions lower the median simulated volume by about 1-2 %, move the signed error down by 2-5 points and (here) the median APE down by about 1 point (13.6 -> 12.7 stock, 11.3 -> 10.2 T2); in the scenes where the refinement decision differs between the two rules the items move by tens of percent in either direction. FROZEN-1's DEV numbers (docs/FROZEN_CONFIG.md 8.2: FROZEN1 median signed +0.1 % on T2) were therefore produced under the live conditions, while the GTM arms (+10.6 % stock, +2.0 % T2) were produced with the masks first; so the GTM arms differ from the live arms in the volume path as well as in the masks, by 2-5 points of median signed error: the same GT masks under the live conditions give -0.25 % (T2) and +5.7 % (stock) against +2.0 % and +10.6 % under the GTM conditions, and FROZEN1 / BASE give +0.1 % / +4.7 % (docs/FROZEN_CONFIG.md 8.2, found items), so the masks themselves account for little of the GTM-to-live gap in simulation too. This was not used to change anything.

## 6. The mechanism I can support, and what two scans cannot tell

**Supported (measured above):** (i) the stored and the live SAM 3 masks are the same masks (3.3, 3.4, 4); (ii) the towel-scan gap is produced by the volume path: with the masks held fixed, giving `run_meal` the masks before the pose refinement moves the towel volumes by +14.6 / +10.9 % (stored masks; +14.9 / +11.1 % with the live masks) and the plate volumes by -2.7 / -1.2 % (stored masks); with the path held fixed, swapping the masks moves them by 0.0-0.3 % (towel) and 0.2-1.8 % (plate) (3.1); (iii) the path acts through the pose-refinement decision: the same refinement (gain 0.268 / 0.271) is refused by the depth rule (needs 0.30) and accepted by the object rule, and the refused case equals `norefine` to 0.1 mL (3.2, 3.1); (iv) `support_local` plays no role on these scans; (v) the carve gate chose carve everywhere (sigma 2.3 / 4.4 mm); (vi) the same path difference exists in simulation (5).

**Cannot be told from two scans:**
* Which treatment is *right*. Against the handbook-density truth the refined cells are closer (|error| 9.2 / 2.4 / 0.5 / 1.3 % against 7.2 / 8.5 / 13.2 / 11.0 % unrefined), and the held-out depth residual falls by 27-53 % with refinement, but the truth is a quotient and N = 4; the plate scan with refinement is +9 / +2 % high, so refinement does not make the result unbiased.
* How often the depth-rule gain sits near 0.30 on real captures: one scan of two here (0.268); 2 of 21 stock DEV scenes flip in simulation.
* Whether the label-free consistency check favours one treatment: applying one treatment to both scans gives similar ratios (refine / refine 1.097 / 1.037; unrefined / unrefined 1.069 / 1.029); what the check shows is that the live path mixes the two treatments (1.29 / 1.17).
* Anything about other foods, other plates, a different phone, or the naming (A5 names the kiwi "mango" in both scans, price-equivalent; not a volume matter).
* Whether the sealed chain on simulated T2 scenes is affected: its live path is the one evaluated on DEV (section 5), so the number it will produce already contains this effect; the effect on a sealed set is not measured here (no sealed scene was read).

## 7. Options for the planner (not chosen by the four errors)

| option | what it is | touches FROZEN-1 / the simulated results? | evidence beyond the four items | risk |
|---|---|---|---|---|
| A. Keep everything, report the real result as it is | FROZEN-1 and the live path unchanged; real table of docs/FROZEN_CONFIG.md 8.3 plus this diagnosis | No | the diagnosis here; DEV shows the live conditions are what the whole DEV / CONFIRM chain uses | the real headline (+12 / +4, -13 / -11 %) contains a refinement-decision artefact: it is not "mask quality"; the pre-registered real session (REAL_SESSION_PREREG: FROZEN-1 against displacement volume, plate-clustered, +-3 % rule) can inherit ~10 % jumps in any scan whose depth-rule gain falls near 0.30, which lowers its power (the realkit power simulation, quoted from COORDINATION.md 2026-12-03 20:51, assumed an item-error SD of 2.9-7.1 %) and can make the verdict "not decided" |
| B. Add a labelled secondary two-pass result for real scans | pass 1: live chain (masks, names); pass 2: `foodscan.main.run(scan, names=..., masks_dir=<pass-1 masks>)`, an existing oracle-mask entry point, so no foodscan edit | Simulated results: no. The real chain then differs from the simulated one (two passes against one), so it is a different arm and must be declared as such before use | this report: live masks, stored path = 100.6 / 259.5 / 90.3 / 249.2 mL (+11.2 / +3.0 / -0.3 / -1.1 %, ratios 1.115 / 1.041); the GTM arms and the component studies (`volseg_run --masks sam`) already used masks-first | adds one CPU volume run (a few minutes) per scan, no extra GPU; the second pass reads pass-1 masks, so a pass-1 mask error propagates; it does not remove the plate-scan +11 % |
| C. Change the pipeline so the refinement sees masks (refine after SAM 3, or re-run refinement and fusion with the pass-A masks) | an edit of `pipeline/foodscan/run_meal.py` / `main.py` (forbidden to this track) | **Yes**: every live arm; the pipeline fingerprint changes (stack_sam_v2 guard) and the FROZEN-1 hashes; simulated results move (section 5: median -1 ... -2 %, signed error 2-5 points, flips in 2 of 21 stock scenes, single items down to -68 %) | the DEV path comparison of section 5 only; a new DEV dry run and a re-freeze would be needed | cannot be done after sealing; changes the numbers the owner has seen; the direction in simulation is not uniform |
| D. Use food-name prompts on real scans | e.g. "kiwi" / "sweet potato" instead of "single food item" as the instance source | the generic phrase is part of the plated stack (frozen); the name prompts are already in the chain | none supports a volume effect: all prompt types give the same masks within 0.3 % (3.3); docs/SAM_PROMPTING.md: names improve naming, per-item strict volume -1.6 ... +1.2 points, every CI contains 0; REAL_CHECK 3(e): name prompts cross-fire (`kiwi` covers 0.42 / 0.46 of the sweet potato) | does nothing for the towel gap; the `kiwi` prompt alone would lose 17-23 % of the kiwi and cover 38-49 % of the sweet potato (3.4) |
| E. Lower the depth-rule threshold (0.30) or force acceptance | would turn the towel scan to "accepted" | Yes (shipped constant, the pose-refinement default) | none: the 0.30 was set on the NV-3D clean DEV half (docstring of `pose_refine.py`) | tuning on the four items; excluded by the brief; flips other scans in unknown directions |
| F. Record the decision | write `support.pose_correct.refine.mode / gain_all / reason` into every real-scan result and the real-session sheets, flag refused scans | No (reads fields the run already writes) | this report: the flag would have marked the towel scan | none; it only makes the artefact visible |

## 8. What was not verified

* The frame-subset factor is identical in the two configurations (all frames); the sensitivity cells `O_stride2` / `O_stride4` (a thinned, renumbered scan: 146 / 104 and 73 / 52 frames; a first version of these cells that did not renumber the frames broke the 3D id linking and was discarded and re-run) give the same picture as all frames (towel: refinement refused at the live path, accepted with masks first; live 79.5 / 225.5 and 81.0 / 223.8 mL, stored path 90.9 / 250.0 and 91.5 / 249.7 mL; plate 101.9 / 264.4 and 102.5 / 263.9 mL live path). For the stored masks on frame subsets see docs/REAL_CHECK.md T3.
* Post-processing (erosion, hole filling): neither configuration uses any; the sensitivity cells (+-1 px) only bound the effect of a boundary change.
* The label-free ratios use two scans; the 0.30 threshold's distribution on real scans is unknown.
* The DEV path comparison used GT masks (the masks are identical in both runs by construction) and the DEV list only; it says nothing about SAM-mask scenes beyond what the masks-fixed 2 x 2 says for the two real scans; no CONFIRM, nightgen2 or confirmcap path was read.
* Whether a refused refinement also changes the A5 / A1 naming chain: naming does not feed the volume (docs/FROZEN_CONFIG.md 1.2); not tested.
* The simulated-scene analogue of `support_local` / refinement attribution is in 5 only to the extent shown there.

## 9. Files and rerun

* Deploy: `bash scripts/bouchet/rmask_deploy.sh TAG [COMMIT]` (pins c9364d1c, adds the `rmask_*` files). GPU: `CODE=... ROOT=... sbatch --export=ALL scripts/bouchet/rmask_gpu.sbatch` (SAM 3 dump into `$ROOT/dump2`). CPU cells: `LIST` lines `CELL SCAN`, `sbatch --export=ALL --array=0-N scripts/bouchet/rmask_cpu.sbatch` (`python -m eval.rmask_run cell CELL SCAN --root ROOT`). DEV path test: `scripts/bouchet/rmask_dev.sbatch` (`python -m eval.rmask_dev run`). Raw detections: `scripts/bouchet/rmask_misc.sbatch`.
* Tables: `python -m eval.rmask_table --cells results/realmask/cells --out results/realmask`; DEV: `python -m eval.rmask_devsum --dev DIR_dev_vp DIR_dev_vp2 --items results/frozen/dev/items.csv --out results/realmask/dev_vp_summary.json`; overlays: `python -m eval.rmask_overlay`.
* Cluster: `$S/realmask/r1` (cells, masks, dump2, dev_vp, dev_vp2, dumpcmp), code `$S/realmask/code_t7`, logs `$S/realmask/logs`. STATUS: `/home/nate/data/foodseg_main/realmask/STATUS.md`.
