# Sensitivity family M (masks-first): built, run on DEV and on the two real scans (`famM`), run once on the sealed set (section 9, `famM-sealed`)

Track MAIN/famM, 2026-12-04 (sections 0-8; the sealed-set run and section 9: track MAIN/famM-sealed, 2026-12-04). Implements the sensitivity family M registered in `docs/CONFIRM_PREREG.md` appendix B15 (motivation: `docs/REAL_MASKS.md`, stage order of the automatic chain). **Nothing was tuned, no file of the 810 under `files` in `results/confirm/sealed/SEAL.json` was changed (checked with `scripts/famm_seal_check.py` before every commit), nothing in `pipeline/foodscan/` was touched. While sections 0-8 were written nothing was run on the sealed set and nothing under `$S/frozen/confirm`, `$S/nightgen2` or `$S/confirmcap` was read or written; afterwards family M was run once on the sealed set, reading only the primary's saved masks and run files and writing only under `$S/famm/sealed/main` (section 9).** CPU only (0 GPU hours); Slurm job-name prefix `fm_`, `--nice 1000` (behind the sealed run's `frz_*` jobs). Every number below comes from a file under `results/famm/` that this track produced.

Code (new files only): `pipeline/eval/famm_run.py` (runner, run comparison, plumbing check), `pipeline/eval/famm_table.py` (tables, reproduction check, real scans, per-cell classes), `pipeline/tests/test_famm.py` (13 tests), `scripts/bouchet/fm_{deploy.sh,prep_auto.sh,cpu.sbatch,family.sh,check.sbatch,sealed.sh}`, `scripts/famm_seal_check.py`. Code commit that is deployed and that the sealed-set command uses: `951db70b` (cluster `$S/famm/code_951db70b`; its `pipeline/foodscan/` and `frozen_*` files are byte-identical to the sealed commit `c07844f3`: `git diff c07844f3 951db70b -- pipeline scripts/bouchet` lists only new `famm_*` / `fm_*` files and the unrelated `valcap_*` files of another track). Results: `results/famm/`. STATUS: `/home/nate/data/foodseg_main/famm/STATUS.md`.

## 0. Answer first

1. **Built as registered.** For every (arm, scene) cell the chain's own per-frame masks (label PNGs, `instances.json`, `concepts.json` that the automatic run of the same cell wrote; saved by `eval.frozen_run.keep_masks`) are given to `foodscan.main.run(..., names=..., masks_dir=...)` FIRST, the supplied-mask entry point of the GTM rows and gate g1. No SAM 3, no namer, no GPU. BASE-M / CAP-M keep the SAM co-vote item names of the saved `instances.json`; SEG-M / FROZEN1-M re-run A1 on the new lift with the automatic run's saved name set and counts and re-price (section 1).
2. **It differs from the automatic arm only through the refinement.** With the pose refinement switched off in both orders, all 84 DEV cells (4 arms x 21 scenes, 318 scored-item slots) are bit-identical between the automatic run and the M run (item ids, names, kinds, lift labels and coordinates, volumes, masses, kcal, A1 assignments) except run metadata; with `support_local` left on, only the `support.mask_evidence` bookkeeping differs and volumes are identical on the 6 cells tried (section 2). The two entry points reach `run_meal.run` with identical keyword arguments except the SAM 3 / namer ones, and the masks exist before the refinement only in the M order (unit test).
3. **DEV, 21 plate scenes, 66 items (simulated poses).** Median per-item volume error, automatic -> M: BASE 13.3 -> 14.0 %, CAP 9.5 -> 10.7, SEG 12.8 -> 13.6, FROZEN1 10.0 -> 11.1; paired change +0.7, +1.2, +0.8, +1.1 points, every scene-clustered CI contains 0. Median signed error: +4.7 -> +9.2, -0.4 -> +0.2, +6.0 -> +8.9, +0.1 -> +2.3; paired +4.5 [+0.5, +14.2], +0.7 [-1.5, +3.5], +2.9 [-0.7, +11.0], +2.2 [-1.3, +3.2] points. The refinement decision differs in 2 of 21 scenes for BASE (stock), 0 for CAP (T2), 3 for SEG (stock), 0 for FROZEN1 (T2); 26-30 of 66 items move by more than 2 % in every arm (median +0.9 %).
4. **The pre-registered primary contrast hardly moves**: FROZEN1 - BASE in the automatic family -3.3 [-9.3, +1.8] points of median APE; FROZEN1-M - BASE-M in family M -2.9 [-9.8, +2.2]; difference of the two +0.4 [-3.5, +4.6]. The names, RNRI and the per-item priced name are identical in the two families (paired RNRI change +0.0 pp), the per-plate kcal APE moves by at most 4 points (the signed per-plate kcal error of BASE by +13 points, because its volumes rise).
5. **Real scans (N = 4 items, report only).** Towel scan, automatic -> M: kiwi 78.6 -> 90.3 mL (-13.2 -> -0.3 %), sweet potato 224.3 -> 249.2 mL (-11.0 -> -1.1 %); plate scan 101.7 -> 100.6 (+12.3 -> +11.2 %) and 262.2 -> 259.5 (+4.0 -> +3.0 %). Plate / towel volume ratio of the same item: kiwi 1.294 -> 1.115, sweet potato 1.169 -> 1.041. Same numbers as the `REAL_MASKS.md` stored-path cells with live masks (BASE and FROZEN-1 have the same instances).
6. What this cannot show: which order is right (section 5).
7. **Sealed set (section 9; SENSITIVITY, run once after the primary, 285 plate scenes, 1209 items, 1140 cells, 0 crash rows, no re-run).** Masks first changes the median per-item volume error by -0.0 to +0.8 points in the four arms, every scene-clustered CI contains 0; the pre-registered primary contrast FROZEN1 - BASE is -5.1 [-6.7, -3.2] in the automatic family (the primary's own number) and -5.7 [-7.2, -3.4] in family M; the refinement decision differs in 5-6 % of scenes per arm (all to "accepted" on the stock capture). The verdict of the primary is unchanged.

## 1. What was built

### 1.1 The entry point and what is held fixed

`eval.famm_run.run_main_masks` is `eval.frozen_run._run_main` with the masks supplied: same blind work copy of the scan (rgb, depth, confidence, `frames.jsonl`, `meta.json`; no `gt`), same patches (`FR.patched_shipped`: plated stack forced on, learned correction OFF, FDC online lookup off), same `poses = arkit`, same scene time limit (3600 s). It calls `foodscan.main.run(scan, out, names=<prompt_names of the automatic run>, masks_dir=<copy of the saved masks>, poses="arkit", plated_stack=True)`; `main.run` then goes to `run_meal.run(masks_dir=..., names=..., **kw)` with the same `kw` (SETTINGS + PLATED_STACK: `pose_refine` True, `pose_refine_kw` use_masks / object rule, `support_local` True, `merge` none, `volume` auto, `dish_surface` flat, `learned_correction` None ...). Because the masks directory now exists before the refinement, `pose_refine.food_masks` finds them (object rule, silhouette term) and `support_local` runs; in the automatic order `run_meal` has to fall back to the depth-only rule (`mask_note "no masks"`) and skips `support_local` (`docs/REAL_MASKS.md` 3.2). The saved masks are copied into the M work directory; nothing under the automatic root is ever opened for writing.

| item | automatic arm | M arm |
|---|---|---|
| scan, frames, poses | the scan directory, exported (ARKit) poses | the same |
| masks | produced by SAM 3 (replayed from the stored dump) after the refinement | the very same files, given before the refinement |
| item names BASE / CAP | SAM co-vote names in `instances.json` (the 8B names are the prompts) | the same `instances.json` |
| name set, counts SEG / FROZEN1 | A5 set and counts, P8a on the dump, A1 assignment | the saved set and counts; P8a dump rebuilt from the saved dumps; **A1 re-run on the new lift** (`eval.frozen_a1.assign_names`), same re-pricing (`frozen_run._reprice`) |
| plated stack, learned correction, FDC, kcal cache | as frozen | as frozen; kcal fallback answers from the copied cache of the same root (no LLM call was needed) |
| refinement, support_local | depth-only rule, skipped | object rule, runs |

A cell whose automatic run has no saved masks is written as an error row naming the reason (the scorer turns it into a crash row); a cell whose automatic run kept no item (naming failed) is carried over as that same failure. DEV: 0 such cells, 0 crash rows in either family. Safeguards: the M root is refused when it equals or lies inside the automatic root or inside a sealed tree (`famm_run.check_roots`, `fm_family.sh`, `fm_sealed.sh`), is created fresh, receives copies of `lists/`, `cache/` (the A1 cloud cache) and `kcal_cache.json`; the job scripts never write under `$S/frozen`.

### 1.2 One thing to know about A1 in family M

A1 (`frozen_a1.build_field`) computes its heat evidence on its own depth-only cloud (arm-independent, cached) and takes the lift labels of the run's `lift.npz`. In the automatic order that lift lives on the very same cloud (max coordinate deviation 0.0, `a1.lab0_map` absent in 42 of 42 SEG / FROZEN1 cells). In family M the poses differ, the fused cloud has another point count, and the frozen code path for that case ("cloud differs: carry the lift labels over by nearest neighbour, < 3 mm", as `heat_field.run_scene`) is taken: `a1.lab0_map == "nn"` in 41 of 42 M cells of SEG / FROZEN1 (`results/famm/dev/famm_cells.json`, key `a1_lift_label_transfer`: automatic direct 21 + 21, M nn 21 + 20, direct 1). The final names of the 66 scored items are identical to the automatic ones in all four arms (`names_changed_items` 0 in `famm_dev.json`), so this transfer did not change a name on DEV.

### 1.3 Scoring

`eval.frozen_score rows` (unmodified) scores both roots (`results/famm/dev/auto_rows`, `m_rows`); `eval.famm_table` joins the rows (M arms as `<arm>_M`) and calls the scorer's own `absolute`, `contrast`, `boot1`, `boot2` (scene-clustered percentile bootstrap, B = 10 000, `default_rng(0)` afresh per statistic, difference = arm of the claim minus comparator, paired by (scene, item)). Nothing is adjusted or labelled (B15: exploratory).

## 2. Verification (all produced here)

| check | result | file |
|---|---|---|
| unit tests, local | 13 passed (`pipeline/tests/test_famm.py`): the two entry points reach `run_meal.run` with identical keyword arguments except `segment`, `vlm_names`, `require_names`, `seg_mode`, `linker`, `plated_gate` (live path) and `masks_dir`, `names` (M); masks absent before the refinement in the automatic order, present and equal to the saved digest in the M order; item ids, names and prompts equal, only volume and refinement bookkeeping differ; A1 called with the saved name set / counts, the new lift, the root's own cache; error-row policy; roots refused; settings restored; table glue, refusal of different row sets | `pipeline/tests/test_famm.py` |
| unit tests, cluster environment (open3d present) | final run on `code_951db70b` (`test_famm`, `test_frozen`, `test_frozen_score`): 37 passed, 2 skipped (the seal test, which needs `results/confirm/sealed/SEAL.json`, absent in a deployment, and one skip in the older frozen tests, which skip when a local DEV mirror or the gitignored density tables are absent) | `results/famm/dev/pytest_cluster_env_final.txt` (earlier code version: `pytest_cluster_env.txt`) |
| plumbing check, real pipeline code, refinement OFF in both orders, `support_local` OFF | **84 of 84 cells pass** (BASE, CAP, SEG, FROZEN1 x 21 DEV scenes, 318 item slots): volumes identical in 84, lift labels and coordinates identical in 84; the only differing fields are run metadata (`auto_run`, `family`, `masks_first`, `masks_sha256`, `masks_source`, `seconds`, `timings_s.*`); 0 cells with any difference in the refinement, identity or downstream class | `results/famm/dev/plumbing_full_summary.json`, `plumbing_full/` |
| the same, `support_local` ON (3 scenes x BASE, FROZEN1) | 6 of 6 pass: volumes identical (support_local inert), the six `support.mask_evidence` bookkeeping fields differ | `results/famm/dev/plumbing_3scenes_sl_on.json` |
| the automatic re-run with the audited code reproduces the committed rows | DEV: 66 / 66 / 66 / 66 item rows, max abs volume difference 0.0 mL, 0 differing names, 0 differing found flags, 0 differing scene status; real: 8 of 8 items, max abs volume difference 0.0 mL | `results/famm/dev/repro_vs_committed.json`, `results/famm/real/famm_real.json` |
| independent recomputation of the headline numbers from the row CSVs (APE recomputed from `V_hat` and `V_g`, medians, flip and carve-disagree lists) | agrees with `famm_dev.json` (BASE 13.31 / 13.99, signed 4.7 / 9.2, flips s901010 + s902008 ...) | (inline, this track) |
| rehearsal of the sealed-set command `fm_sealed.sh` on a 2-scene copy of the DEV layout (`FM_CONFIRM_ROOT`) | the chain ran through (`fm_prep`, `fm_m`, `fm_mprice`, `fm_scoreM`), 16 item rows, 0 crash rows, identical to the DEV M rows of the same scenes (max abs difference 0.0 mL, 0 names differ) | `results/famm/dev/sealed_command_rehearsal.json` |

What the plumbing check does and does not say. It shows that nothing but the pose refinement (and the mask evidence it enables) separates the M order from the automatic order, including naming, pricing, the lift and A1. With the refinement on, the two orders differ in the poses, hence in everything downstream; those are the effects measured in section 3, and they are not "plumbing" differences. In 4 of the 84 cells that downstream effect reaches the item identity fields (`results/famm/dev/famm_cells.json`): BASE s902008 and SEG s902008 (a mask-id merge changes, the refinement is refused in M), BASE s902052 (a mask fragment is merged into a different item by the lift's id repair, one 0.2 mL fragment item has no mass: status ok -> partial), CAP s902036 (a 0.1 mL fragment gets priced). All four cells are identical between the two orders when the refinement is off (plumbing check above), so they are consequences of the poses, not of the supplied masks.

## 3. DEV results: 21 plate scenes (66 scored items), simulated poses

Source: `results/famm/dev/famm_dev.md` / `famm_dev.json` (B = 10 000). The automatic family is the re-run of this track (identical to `results/frozen/dev` rows, section 2); arms: BASE (stock scan, shipped segmentation + naming), CAP (T2 scan, shipped), SEG (stock, P8a + A1 + A5), FROZEN1 (T2, P8a + A1 + A5). 0 crash rows, 0 missed items in any cell.

### 3.1 Automatic order and M, absolute

| arm | capture | order | median APE % [CI] | median signed % [CI] | per-plate kcal APE % [CI] | per-plate kcal signed % | RNRI price % |
|---|---|---|---|---|---|---|---|
| BASE | stock | automatic | 13.3 [9.8, 18.9] | +4.7 [-6.0, +10.2] | 32.0 [18.6, 66.7] | -31.9 | 47.0 |
| BASE | stock | M | 14.0 [9.2, 20.3] | +9.2 [+0.8, +15.1] | 32.1 [15.4, 45.2] | -18.5 | 47.0 |
| CAP | T2 | automatic | 9.5 [5.8, 13.5] | -0.4 [-5.8, +3.2] | 40.8 [23.3, 48.6] | -29.1 | 50.0 |
| CAP | T2 | M | 10.7 [6.4, 15.0] | +0.2 [-6.0, +4.9] | 39.4 [24.1, 47.7] | -28.3 | 50.0 |
| SEG | stock | automatic | 12.8 [8.6, 19.4] | +6.0 [-2.8, +12.2] | 18.2 [12.8, 28.5] | -8.6 | 71.2 |
| SEG | stock | M | 13.6 [8.8, 18.2] | +8.9 [+3.6, +15.4] | 18.1 [12.2, 30.9] | -7.0 | 71.2 |
| FROZEN1 | T2 | automatic | 10.0 [6.3, 15.3] | +0.1 [-5.4, +4.3] | 21.8 [5.7, 31.5] | -2.9 | 71.2 |
| FROZEN1 | T2 | M | 11.1 [6.7, 15.5] | +2.3 [-4.5, +5.5] | 17.9 [7.0, 32.6] | -5.7 | 71.2 |

(Signed error of found items equals the all-items version: no item is missed. Family-clustered intervals and per-scan volume APE are in the JSON.)

### 3.2 M minus automatic, paired (difference of medians, scene-clustered 95 % CI)

| arm | median APE (points) | median signed error (points) | per-scan volume APE (points) | per-plate kcal APE (points) | per-plate kcal signed (points) | RNRI price (pp) | items better / worse (APE) |
|---|---|---|---|---|---|---|---|
| BASE | +0.7 [-2.8, +3.6] | +4.5 [+0.5, +14.2] | +1.5 [-0.7, +3.7] | +0.0 [-21.5, +2.5] | +13.4 [-0.9, +16.5] | +0.0 [+0.0, +0.0] | 44 % / 56 % |
| CAP | +1.2 [-1.6, +3.5] | +0.7 [-1.5, +3.5] | -0.4 [-4.1, +2.9] | -1.4 [-2.7, +4.4] | +0.8 [-2.1, +2.7] | +0.0 [+0.0, +0.0] | 41 % / 56 % |
| SEG | +0.8 [-5.2, +3.7] | +2.9 [-0.7, +11.0] | +0.9 [-3.5, +3.3] | -0.1 [-9.1, +12.5] | +1.6 [-0.9, +23.2] | +0.0 [+0.0, +0.0] | 41 % / 59 % |
| FROZEN1 | +1.1 [-1.3, +3.3] | +2.2 [-1.3, +3.2] | -2.3 [-4.0, +2.0] | -3.9 [-3.9, +3.1] | -2.7 [-4.6, +3.9] | +0.0 [+0.0, +0.0] | 41 % / 56 % |

(A CI whose point sits at its edge, e.g. the FROZEN1 kcal APE, is what the scorer's difference-of-medians bootstrap gives; it is reported as computed. The remaining 3 % of items per row have an unchanged APE.)

### 3.3 Contrasts inside each family (arm of the claim minus comparator; negative APE = better)

| id | contrast | median APE (points) automatic | median APE (points) M | median signed error (points) automatic | median signed error (points) M | per-plate kcal APE (points) automatic | per-plate kcal APE (points) M |
|---|---|---|---|---|---|---|---|
| **C1 (primary)** | FROZEN1 - BASE | **-3.3 [-9.3, +1.8]** | **-2.9 [-9.8, +2.2]** | -4.6 [-9.6, +4.6] | -6.9 [-15.4, -1.4] | -10.2 [-44.9, +1.9] | -14.1 [-35.6, +4.1] |
| C2 | CAP - BASE | -3.8 [-9.9, +0.6] | -3.3 [-11.0, +1.9] | -5.1 [-10.8, +2.8] | -9.0 [-16.4, -3.1] | +8.8 [-21.3, +15.0] | +7.4 [-4.5, +15.7] |
| C3 | SEG - BASE | -0.5 [-3.1, +2.1] | -0.4 [-5.1, +1.3] | +1.3 [+0.0, +6.6] | -0.3 [-3.6, +3.7] | -13.8 [-49.1, +0.0] | -14.0 [-30.4, +3.4] |
| C4 | FROZEN1 - CAP | +0.5 [-1.4, +3.6] | +0.4 [-1.0, +3.5] | +0.5 [-0.0, +3.6] | +2.1 [-0.2, +5.4] | -19.0 [-36.4, +2.4] | -21.5 [-36.0, +4.2] |
| C5 | FROZEN1 - SEG | -2.8 [-9.7, +3.4] | -2.5 [-8.1, +3.3] | -6.0 [-11.8, +1.0] | -6.6 [-15.7, -2.3] | +3.6 [-13.2, +13.3] | -0.2 [-12.4, +13.8] |

RNRI (price) differences are identical in the two families (C1 +24.2 pp [+9.8, +39.7], C3 +24.2 [+9.2, +40.5], C2 +3.0, C4 +21.2, C5 0.0). Difference of the two primary contrasts, (FROZEN1-M - BASE-M) - (FROZEN1 - BASE), median APE: +0.4 [-3.5, +4.6] points (66 items, 21 scenes). The signed-error contrast of the capture (T2 minus stock) is more negative in family M (C1 -6.9 [-15.4, -1.4], C2 -9.0 [-16.4, -3.1]) than in the automatic family (-4.6, -5.1, both CIs containing 0), because the stock arms move up (+4.5, +2.9) more than the T2 arms (+0.7, +2.2). This is a descriptive reading of intervals that were not planned; it is not a label.

### 3.4 How often the refinement decision differs, which estimator the gate chose

`refine_mode` is `refine` (accepted), `refused` or `none`; `carve_used` True = space carving, False = plane closing (scene level, the shipped `auto` gate).

| arm | capture | scenes | automatic refine_mode | M refine_mode | decisions that differ | refused -> refined | refined -> refused | carve gate agrees | items moving by more than 2 % | item volume change, median (p10, p90; min, max) % |
|---|---|---|---|---|---|---|---|---|---|---|
| BASE | stock | 21 | refine 20, refused 1 | refine 20, refused 1 | **2 (10 %)** | 1 | 1 | 20 / 21 | 27 of 66 | +0.97 (-0.9, +29.1; -4.2, +210.1) |
| CAP | T2 | 21 | refine 20, refused 1 | refine 20, refused 1 | **0** | 0 | 0 | 21 / 21 | 30 of 66 | +0.85 (-2.5, +4.3; -5.9, +20.7) |
| SEG | stock | 21 | refine 20, refused 1 | refine 19, refused 2 | **3 (14 %)** | 1 | 2 | 20 / 21 | 26 of 66 | +0.92 (-1.5, +19.4; -14.4, +210.1) |
| FROZEN1 | T2 | 21 | refine 20, refused 1 | refine 20, refused 1 | **0** | 0 | 0 | 21 / 21 | 28 of 66 | +0.91 (-1.3, +3.6; -5.9, +20.7) |

Flipped scenes (automatic -> M, gain_all / gain_obj): s901010 refused (0.675 / 0.728) -> refined (0.679 / 0.723) in BASE and SEG, items +29 ... +210 %; s902008 refined (0.580 / 0.628) -> refused (0.585 / 0.630) in BASE and SEG, items -4 ... +161 %; s902052 refined (0.483 / 0.587) -> refused (0.480 / 0.546) in SEG only, items -14 and -11 %. These are the two scenes `REAL_MASKS.md` section 5 found with GT masks (s901010, s902008). Estimator: BASE carve 14 -> 15 of 21 scenes (s902008 plane closing -> carve, with its refusal), SEG 14 -> 15; CAP 12 -> 12, FROZEN1 12 -> 12 (same scenes). In 10 (BASE), 17 (CAP), 8 (SEG) and 15 (FROZEN1) scenes without a decision flip at least one item still moves by more than 2 %: the accepted solution of the object rule is not the accepted solution of the depth rule (gains 0.268 vs 0.271 on the real towel scan), so M moves volumes slightly even when both orders accept.

Reading. With the poses of this simulator the masks-first order raises the stock-capture volumes (median item +1 %, signed error +3 to +5 points) and moves the T2 arms by less (+0.7, +2.2 points), without improving the median APE (+0.7 ... +1.2 points, CIs contain 0); the scene-level decision flips (2-3 of 21 scenes, none on the T2 capture) carry the extreme items. The direction agrees with `REAL_MASKS.md` section 5 (GT masks: signed +5.7 -> +10.6 stock, -0.2 -> +2.0 T2).

## 4. The two real scans (N = 4 items; report only)

Source: `results/famm/real/famm_real.md` (`results/famm/real/{auto,m}/runs/...` are the run JSONs). Truth: `data/demo_truth.json` (weighed mass / handbook density: kiwi 90.5 mL, sweet potato 252 mL; not displacement volumes). Items are paired with the truth by volume rank, never by name. The automatic rows are the re-run of this track and equal `results/frozen/real/real_table.json` (max abs volume difference 0.0 mL).

| scan | arm | item | name automatic / M | volume mL automatic (err %) | volume mL M (err %) | change % | kcal automatic / M |
|---|---|---|---|---|---|---|---|
| plate 212836 | BASE | kiwi | kiwi / kiwi | 101.7 (+12.3) | 100.6 (+11.2) | -1.0 | 62.0 / 61.4 |
| plate 212836 | BASE | sweet potato | sweet potato / sweet potato | 262.2 (+4.0) | 259.5 (+3.0) | -1.0 | 248.0 / 245.5 |
| towel 213105 | BASE | kiwi | kiwi / kiwi | 78.6 (-13.2) | 90.3 (-0.3) | +14.9 | 47.9 / 55.1 |
| towel 213105 | BASE | sweet potato | sweet potato / sweet potato | 224.3 (-11.0) | 249.2 (-1.1) | +11.1 | 212.2 / 235.7 |
| plate 212836 | FROZEN1 | kiwi | mango / mango | 101.7 (+12.3) | 100.6 (+11.2) | -1.0 | 61.0 / 60.4 |
| plate 212836 | FROZEN1 | sweet potato | sweet potato / sweet potato | 262.2 (+4.0) | 259.5 (+3.0) | -1.0 | 248.0 / 245.5 |
| towel 213105 | FROZEN1 | kiwi | mango / mango | 78.6 (-13.2) | 90.3 (-0.3) | +14.9 | 47.1 / 54.2 |
| towel 213105 | FROZEN1 | sweet potato | sweet potato / sweet potato | 224.3 (-11.0) | 249.2 (-1.1) | +11.1 | 212.2 / 235.7 |

Plate-scan / towel-scan volume ratio of the same item (BASE and FROZEN1 have the same instances, so the same ratios): kiwi **1.294 -> 1.115**, sweet potato **1.169 -> 1.041** (automatic -> M); the item volumes themselves agree with the stored-masks / masks-first cells of `REAL_MASKS.md` (100.6 / 259.5 / 90.3 / 249.2 mL). Pose refinement, automatic -> M (mode, gain_all / gain_obj): plate scan refine 0.533 / 0.587 -> refine 0.531 / 0.555; **towel scan refused 0.268 / 0.371 -> refine 0.271 / 0.337**; carve gate carve in all four runs; M mask evidence `support_local` True with 292 / 207 mask views. A5 still names the kiwi "mango" (price-equivalent), the 8B namer says kiwi; the kcal moves with the volume (mass = volume x density).

## 5. What can and cannot be concluded

**Can (on what was run).** (a) Family M exists, runs on CPU from what the primary run saves, and is the automatic arm plus mask-aware refinement and nothing else (84 of 84 DEV cells bit-identical when the refinement is off). (b) On the 21 DEV plate scenes, in the simulator, the masks-first order does not change the median volume APE detectably (+0.7 ... +1.2 points, all CIs contain 0), raises the median signed error by +0.7 ... +4.5 points (the CI excludes 0 for BASE only), flips the refinement decision in 2-3 of 21 stock scenes and in none of the 21 T2 scenes, and leaves names, the RNRI and, to within 4 points, the per-plate kcal error alone. (c) The pre-registered primary contrast (FROZEN-1 minus BASE) is -3.3 [-9.3, +1.8] in the automatic family and -2.9 [-9.8, +2.2] in family M: its sign, size and the inconclusive interval do not depend on the stage order on DEV. (d) On the two real scans the towel-scan gap is entirely the refinement decision (-13 / -11 % -> -0.3 / -1.1 %), the plate scan moves by -1 point, and the between-scan ratio of the same item falls to 1.04-1.12 from 1.17-1.29.

**Cannot.** (1) Which order is closer to the truth in general: on DEV the masks-first order is not better in APE and moves the signed error up on the stock capture; on the real towel scan it is closer to the handbook-density truth for 2 of 2 items, but N = 4, the truth is a quotient, and the plate scan is +11 / +3 % high in both orders. (2) How often the refinement decision flips on real captures: 1 of 2 real scans, 2-3 of 21 (stock) and 0 of 21 (T2) simulated scenes; the simulator's pose error is not the real one (the simulator's rotation error is about twice the real one: the real / simulated ratio of the label-free rotation correction is 0.48 [0.26, 0.94], of the table-normal spread 0.42 [0.33, 0.51], `docs/POSE_DEPTH_REFINE.md` section 8.3; translation about the same, 1.13 [0.93, 1.41]), so the DEV flip counts are not a forecast for real use, and the accept threshold (0.30) was set on the rendered NV-3D clean DEV half (docstring of `pose_refine.py`). (3) The sealed-set effect: nothing was run or read there when this was written; the DEV numbers carry a single 21-scene sample whose intervals are wide (half-widths 3-8 points); it must not be quoted as an effect size for the sealed set. [The sealed-set numbers are in section 9.] (4) A deployable masks-first chain: M hands the refinement masks that were themselves produced under the automatic order's poses (SAM 3 was run on the frames, the co-vote linker on the automatic fused cloud); a real two-pass or refine-after-SAM chain (options B and C of `REAL_MASKS.md` section 7) would link the masks on refined poses and is not what M measures. (5) That M is a faithful "stored masks" analogue for SEG / FROZEN1: A1 sees nearest-neighbour-transferred lift labels in 41 of 42 cells (section 1.2); no name changed on DEV, but the transfer is a code path that the primary never uses. (6) Anything about other foods, plates, phones; the kcal numbers inherit the circular truth of `FROZEN_CONFIG.md` section 3.

## 6. Deviations and what was not verified

* **Commit trailer.** The task text asked for a `Co-Authored-By: Claude` trailer; the checked-in `CLAUDE.md` (owner's rule of 2026-12-04, committed during this task) forbids any Claude attribution in commit messages, so none is used.
* **The automatic rows are a re-run, not the committed file.** The DEV rows committed under `results/frozen/dev` predate the saved masks and the `refine_mode` fields, and the cluster run files had no `.masks`; the four automatic arms were therefore re-run with the audited code on a root of symlinks to the DEV dumps / names / A5 results (`$S/famm/dev_auto`) and shown to reproduce the committed item rows exactly (section 2). The real scans likewise (`$S/famm/real_auto`).
* **Names in BASE-M / CAP-M** are the SAM co-vote names of the saved `instances.json`, as registered; they are identical to the automatic ones for all 66 scored items in every arm. **A1 in SEG-M / FROZEN1-M** is re-run as registered (section 1.2).
* Not verified: the full DEV plumbing check covers the refinement-off case only (the refinement-on case is the effect, measured, not checked against a second implementation); the `support_local`-on plumbing check covers 3 scenes x 2 arms; the later commits after `951db70b` change `eval/famm_table.py` (local tables: `cells` also counts the A1 label-transfer mode) and the documents and results only, the deployed `famm_run.py` and job scripts are those of `951db70b`; `fm_sealed.sh` itself was rehearsed on a copy of the DEV layout (2 scenes) before the sealed run, and was then run on the sealed root once, by the trigger job (section 9); the kcal fallback needed no LLM server (every priced name was in the copied cache; `famm_run price` exits 3 otherwise), so no GPU was used.
* The earlier version of the one-wait loop of this track exited early once because `squeue` failed transiently and a failed call was read as "no job"; the jobs were unaffected and the loop was fixed to treat a failed `squeue` as unknown.

## 7. The sealed-set command (registered procedure; run once on 2026-12-04 by the trigger job after `RUN_DONE`, results in section 9)

Status (added by MAIN/famM-sealed): step 1 was done before the run (`$S/famm/code_951db70b`, checked byte-identical to `git archive 951db70b` before and after the run); step 2 was executed by the 1-core job `fm_trigger` 35725292 (`scripts/bouchet/fm_trigger.sbatch`, commit `8efd7344`), which polled for `RUN_DONE` and ran `fm_sealed.sh` at 18:42:35 CST (19:42:35 EST), 51 s after `RUN_DONE` was written; steps 3-4 were run after the chain ended (20:00:06 CST). Do not run steps 1-2 again (`fm_deploy.sh` refuses an existing directory, `fm_sealed.sh` refuses an existing root). The procedure below is kept as registered.

Preconditions the command checks itself and refuses otherwise: `$S/frozen/confirm/RUN_DONE` exists; `$S/frozen/confirm/main/score/rows_items.csv` and `rows_scenes.csv` exist; `$S/frozen/confirm/sealed/META.json` exists; at least one `runs/BASE/*/*.masks` directory was saved by the primary; the family-M root `$S/famm/sealed/main` is new and not inside a sealed tree. It reads (only) the masks, dumps (`dump/`, `dumpb/`), names (`names8b/`, `a5/`), A1 cloud cache, kcal cache, lists and run JSONs that the primary run saved under `$S/frozen/confirm/main`, writes to the new root `$S/famm/sealed/main`, uses CPU only (no SAM 3, no namer, no GPU), and changes no sealed file.

```
# 1. (this checkout, repo root) deploy the code OUTSIDE $S/frozen:
bash scripts/bouchet/fm_deploy.sh 951db70b
#    prints /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/famm/code_951db70b
# 2. THE COMMAND (the one ssh form; bash only on the login node; submits the chain fm_prep -> fm_m (array of 56) -> fm_mprice -> fm_scoreM and prints the id of its last job, also in $S/famm/sealed/main/LAST_JOB):
ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet 'bash /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/famm/code_951db70b/scripts/bouchet/fm_sealed.sh /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/famm/code_951db70b'
# 3. when that last job has ended (about 1140 cells at about 2 CPU-min each = 38 CPU-h, 1-2 h wall; one long wait on the job id), copy the two row directories and the run JSONs and compute the tables
#    (any machine with this repo, CPU; the commands were tested on the DEV rehearsal layout with the paths substituted):
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet"; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
P1=frozen/confirm/main; P2=famm/sealed/main; D=results/famm/sealed; mkdir -p $D/auto_rows $D/m_rows $D/runs
$SSH "cd $S; tar -c $P1/score/rows_items.csv $P1/score/rows_scenes.csv $P2/score_rows" | tar -x -C $D/runs
mv $D/runs/$P1/score/*.csv $D/auto_rows/; mv $D/runs/$P2/score_rows/*.csv $D/m_rows/
(cd pipeline && PYTHONPATH=.:.. python3 -m eval.famm_table dev --auto ../$D/auto_rows --m ../$D/m_rows --out ../$D --title "Family M (masks-first) on the sealed set")
# 4. (optional) per-cell classes and A1 label transfer from the run JSONs (excludes the large .npz and .masks files)
$SSH "cd $S; tar -c --exclude='*.npz' --exclude='*.masks' $P1/runs $P2/runs" | tar -x -C $D/runs
(cd pipeline && PYTHONPATH=.:.. python3 -m eval.famm_table cells --auto ../$D/runs/$P1 --m ../$D/runs/$P2 --out ../$D)
```
(`fm_sealed.sh` runs `fm_family.sh` with `ARMS=BASE,CAP,SEG,FROZEN1 CAPS=T0,T2 NSH=56 AUTO_RUN=0 SCORE=1 SCORE_AUTO=0 META=$S/frozen/confirm/sealed/META.json TIME=12:00:00 JOBPFX=fm`; the primary's own `score/rows_*.csv` are the automatic family, so it is not re-scored; `--meta` is the sealed `META.json` so that the scorer joins the same scene / item metadata; `--seal` is not used because family M has its own code directory and is exploratory.) Report it as family M of B15: unadjusted, no label, verdict unchanged; give the refinement-flip counts per arm and capture from `famm_dev.md` ("Refinement decision" table) next to the paired tables. One run per root: the chain refuses a family-M root that already holds a run; after an infrastructure failure re-run with another root (`OUT=$S/famm/sealed/main2 bash ...fm_sealed.sh ...`, and `P2=famm/sealed/main2` in step 3) and log the failure. Do not run this command, nor read anything under `$S/frozen/confirm`, before the primary run's tables are published. (That order was kept: the trigger started the chain only after `RUN_DONE`, and no output of the sealed run or of family M was read before the chain had ended.)

Rehearsal (what was done on DEV instead): `FM_CONFIRM_ROOT=$S/famm/rehearsal/frozen/confirm OUT=$S/famm/rehearsal/out_main NSH=4 bash $CODE/scripts/bouchet/fm_sealed.sh $CODE` on a 2-scene copy of the DEV layout (symlinks to the DEV auto root, `RUN_DONE` marker, `META.json` = `dev_meta.json`); result in `results/famm/dev/sealed_command_rehearsal.json`.

## 8. Files, commands and compute

* DEV, one root: `bash scripts/bouchet/fm_prep_auto.sh $S/frozen/dev $S/famm/dev_auto` then `AUTO_RUN=1 ARMS=BASE,CAP,SEG,FROZEN1 CAPS=T0,T2 NSH=8 SCORE=1 META=$S/frozen/dev_meta.json bash $CODE/scripts/bouchet/fm_family.sh $CODE $S/famm/dev_auto $S/famm/dev_m` (jobs `fm_auto`, `fm_autoprice`, `fm_prep`, `fm_m`, `fm_mprice`, `fm_scoreA`, `fm_scoreM`; DEV wall about 25 min per array stage on 8 x 2 CPUs). Real: `AUTO_RUN=1 ARMS=BASE,FROZEN1 CAPS=R CAPARG="--cap R" NSH=2 SCORE=0 bash $CODE/scripts/bouchet/fm_family.sh $CODE $S/famm/real_auto $S/famm/real_m`. Plumbing check: `fm_check.sbatch` (`eval.famm_run check`), 7 jobs for the 21 DEV scenes. Tables: `python -m eval.famm_table dev|repro|real|cells`.
* Cluster tree `$S/famm` (code dirs, `dev_auto`, `dev_m`, `real_auto`, `real_m`, `check_*`, `rehearsal`, `logs`, `STATUS.log`); scratch is purged after 30 days, the tables, rows and run JSONs needed are in `results/famm/`.
* Compute: CPU only, no GPU; the 45 `fm_` jobs together used 16.6 allocated CPU-hours (`sacct`, 2 CPUs per job; both automatic re-runs, both M runs, scoring, the plumbing checks, the rehearsal and the final tests).
* Results: `results/famm/dev/{famm_dev.md,famm_dev.json,famm_cells.json,repro_vs_committed.json,plumbing_full_summary.json,plumbing_full/,plumbing_3scenes_*.json,sealed_command_rehearsal.json,auto_rows/,m_rows/}`, `results/famm/real/{famm_real.md,famm_real.json,auto/,m/}`.
* Sealed set (section 9): `results/famm/sealed/{famm_dev.md,famm_dev.json,famm_cells.json,auto_rows/,m_rows/,auto_rows.sha256,recompute_check.py,recompute_check.txt,trigger/}`; scripts `scripts/bouchet/fm_trigger.sbatch` (the trigger job), `scripts/bouchet/fm_sealed_status.sh` (one-line remote state of the trigger and the chain) and `scripts/bouchet/fm_sealed_wait.sh` (a waiter of this track, superseded by `scripts/tools/cluster_wait.sh`; not used for the sealed run). The sealed chain: 59 jobs, 70.7 allocated CPU-hours, 0 GPU (section 9.1).

## 9. Sealed set (sensitivity, registered as family M)

Track MAIN/famM-sealed, 2026-12-04. **SENSITIVITY (family M of `docs/CONFIRM_PREREG.md` appendix B15: exploratory, unadjusted, no label). The verdict of the primary is unchanged: it is computed and labelled by the primary alone (`docs/CONFIRM_PREREG.md`, `docs/CONFIRM_RESULTS.md`).** Family M was run once, by the trigger job of section 7, after the primary sealed run was over (marker `RUN_DONE`), on the 285 sealed plate scenes (1209 scored GT items per arm) with the code `951db70b`; CPU only, 0 GPU hours. The tables are the output of the registered commands (section 7, steps 3-4), produced once. The descriptive extras added after the registered tables had been seen are marked: the flipped-scene error split in 9.5 and `recompute_check.py` in 9.1. Before `RUN_DONE` existed only job states and the existence of marker files were looked at; no score, row, table or log line of the sealed run or of family M, and no image of a sealed scene, was opened. No file of the 810 under `files` in `results/confirm/sealed/SEAL.json` and nothing under `$S/frozen/confirm` was written (`scripts/famm_seal_check.py` before the commit; `find -newer RUN_DONE` finds no file under `$S/frozen/confirm/main`). Every number below comes from `results/famm/sealed/famm_dev.md` / `famm_dev.json` / `famm_cells.json` (B = 10 000, the scorer's own scene-clustered statistics, paired by (scene, item), as in section 1.3) or from the files named in 9.1. Layout and column definitions as in section 3.

### 9.0 Answer first

1. **Run as registered, once, nothing failed.** 1140 cells (285 scenes x 4 arms), all status ok, 0 crash rows in family M and 0 in the primary, no infrastructure failure, no re-run; 59 of 59 jobs COMPLETED 0:0 (trigger fired 18:42:35 CST = 19:42:35 EST, scoring ended 20:00:06 CST = 21:00:06 EST, 1 h 17 min; 9.1). Missed items: automatic 1 / 1 / 1 / 2, M 1 / 2 / 1 / 2 (BASE / CAP / SEG / FROZEN1) of 1209 items.
2. **Masks first does not change the median volume error detectably.** Median per-item APE, automatic -> M: BASE 24.7 -> 25.2 %, CAP 19.1 -> 19.2, SEG 24.9 -> 25.7, FROZEN1 19.6 -> 19.6; paired change +0.6 [-0.6, +1.7], +0.0 [-1.1, +0.9], +0.8 [-0.7, +1.7], -0.0 [-0.9, +1.2] points (scene-clustered 95 % CI; every one contains 0). Median signed error (all items) +21.2 -> +22.1, +13.5 -> +13.7, +22.9 -> +22.9, +15.2 -> +15.8 %; paired +0.8 [-0.2, +1.8], +0.2 [-0.8, +1.4], -0.1 [-0.8, +1.8], +0.6 [-0.7, +1.8] points (all contain 0). The large positive bias of the sealed set stays.
3. **Per-plate kcal error** (98 plates with a kcal truth): APE automatic -> M BASE 37.2 -> 37.2, CAP 43.2 -> 43.7, SEG 18.0 -> 20.0, FROZEN1 23.3 -> 22.3 %; paired +0.0 [-1.6, +2.2], +0.5 [-3.3, +1.7], +2.1 [-2.4, +3.8], -1.0 [-3.7, +1.1] points; signed -17.5 -> -15.9, -24.6 -> -25.1, +6.7 -> +7.2, -2.6 -> -2.4 %.
4. **The pre-registered primary contrast does not depend on the stage order.** FROZEN1 - BASE, median APE: **-5.1 [-6.7, -3.2]** points in the automatic family (the primary's own number, 9.1) and **-5.7 [-7.2, -3.4]** in family M (FROZEN1-M - BASE-M); difference of the two -0.6 [-1.9, +1.1] (n = 1209 items, 285 scenes). Family-clustered (27 families, sensitivity B2): -5.1 [-7.6, -2.5] and -5.7 [-8.1, -2.7]. Same sign, similar size, both intervals exclude 0. RNRI price of C1 +20.9 [+17.6, +24.3] pp (automatic) and +20.7 [+17.3, +24.0] pp (M); per-plate kcal APE -13.9 [-23.2, -1.6] and -14.9 [-25.0, -0.9] points.
5. **Refinement decision.** It differs between the two orders in 15 of 285 scenes for BASE (5 %), 16 for CAP (6 %), 15 for SEG (5 %), 15 for FROZEN1 (5 %); 27 distinct scenes in at least one arm. On the stock capture every flip is refused -> refined (M accepts the refinement in all 285 stock scenes); on T2 9 refused -> refined and 7 (CAP) / 6 (FROZEN1) refined -> refused. The carve / plane-closing gate agrees in 283 / 280 / 282 / 280 of 285 scenes. 428 / 558 / 440 / 554 items move by more than 2 % (35-46 % of the items; median change +0.6 to +0.8 %).
6. **Against DEV (section 3).** Same direction on the stock arms, nothing on the T2 arms, and every interval contains 0 as on DEV: DEV APE change +0.7, +1.2, +0.8, +1.1 points, sealed +0.6, +0.0, +0.8, -0.0; the DEV rise of the stock arms' signed error (+4.5 BASE, +2.9 SEG) is not reproduced (+0.8, -0.1); the DEV statement that no T2 decision flips (0 of 21) does not hold (15-16 of 285); the DEV primary contrast (-3.3 vs -2.9) and the sealed one (-5.1 vs -5.7) agree in sign and size between the two orders. Section 9.7.
7. **What this cannot show** (9.7): which order is right, anything about real captures, and anything beyond an exploratory description; the primary's verdict is not touched.

### 9.1 Run, accounting and cross-checks

| stage | job | state | start - end (CST; cluster EST = CST + 1 h) | wall |
|---|---|---|---|---|
| marker | `RUN_DONE` (job `frz_done` 35701693, behind the five primary scorers) | written | 18:41:43 (19:41:43 EST) | |
| trigger | `fm_trigger` 35725292 (1 core, since 11:32 CST) | COMPLETED, fired once | fired 18:42:35 (19:42:35 EST) | 51 s after `RUN_DONE` |
| prep | `fm_prep` 35756242 | COMPLETED 0:0 | 18:42:37 - 18:43:22 | 45 s |
| M run | `fm_m` 35756243, array of 56 (2 CPUs, 16 GB each, all 56 running at once) | 56 of 56 COMPLETED 0:0 | 18:43:25 - 19:39:32 (last task end) | longest task 56 min 07 s |
| price | `fm_mprice` 35756244 | COMPLETED 0:0 | 19:39:36 - 19:40:02 | 26 s |
| score | `fm_scoreM` 35756245 (the last job of the chain, `LAST_JOB`) | COMPLETED 0:0 | 19:40:06 - 20:00:06 | 20 min 00 s |

Listing: `results/famm/sealed/trigger/sacct_chain.txt` (59 jobs, all COMPLETED 0:0; `sacct`), next to `trigger.log`, `fm_sealed.out`, `FIRED_AT`, `DONE`. Wall from `RUN_DONE` to the end of scoring 1 h 18 min 23 s (from the trigger 1 h 17 min 31 s); the measured value, not an estimate. Compute: 70.7 allocated CPU-hours (wall x allocated CPUs: `fm_m` 70.05 = 35.03 task-hours x 2 CPUs, scoring 0.67, prep and price 0.02), 0 GPU; the kcal fallback priced 0 items by an LLM call (all 1140 `fm_mprice` lines: 0 items repriced, 0 failed calls), so no server was needed. Section 7 estimated about 38 CPU-hours (1140 cells at about 2 CPU-minutes); the allocated time per cell was about 3.7 CPU-minutes (the CPU time actually used was not extracted).

**Crash and infrastructure accounting.** Crash rows: family M `m_rows/crash_rows.csv` header only (0 rows), primary `auto_rows/crash_rows.csv` header only (0 rows). All 1140 M scene rows have status ok; the 56 shard logs report `{'cells': 1140, 'done_before': 0, 'ok': 1140, 'error': 0}` in total. No cell crashed, so there was no infrastructure failure and no re-run: no `main2` root exists, nothing was logged for a re-run, family M ran once on `$S/famm/sealed/main` (`docs/CONFIRM_PREREG.md` 8.4). The primary needed none either: no `infra_reruns.json` in its root, its row files were written 17:09 CST (18:09 EST) and `summary.json` 17:14 CST, both before `RUN_DONE`, and no file under `$S/frozen/confirm/main` is newer than `RUN_DONE`, so family M's inputs did not change after the trigger fired.

**Code.** Code commit `951db70b` (cluster `$S/famm/code_951db70b`, built by `git archive 951db70b pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt` plus the `data/` copy); re-hashed after the run: all 1082 source files (no `__pycache__`, no `data/`) are byte-identical to `git archive 951db70b`. Trigger commit `8efd7344` (`scripts/bouchet/fm_trigger.sbatch`, copy in `$S/famm/trigger`; started `fm_sealed.sh` of section 7 once, `trigger.log` lines in `results/famm/sealed/trigger/`). `pipeline/foodscan/` and `pipeline/eval/frozen_*.py` are identical in the sealed commit `c07844f3` and in `951db70b` (`git diff` empty).

**Cross-checks (the automatic family is the primary's own published FINAL rows, copied, not recomputed).**

1. The three automatic files copied from `$S/frozen/confirm/main/score/` (`rows_items.csv`, `rows_scenes.csv`, `crash_rows.csv`) are byte-identical (`cmp`) to `results/confirm/main/{rows_items,rows_scenes,crash_rows}.csv` that MAIN/results committed (`8e9187b6`); sha256 sums in `results/famm/sealed/auto_rows.sha256`. As two copies of one file there is no `runtime_s` difference to expect.
2. The automatic arms' numbers in `famm_dev.json` equal the primary's own `summary.json` (the cluster's `score/summary.json` and `summary.md` are byte-identical to `results/confirm/main/summary.*`): all 22 `absolute` fields of each of the four arms (88 values) and the 12 metric blocks of each of C1-C5, exactly (e.g. FROZEN1 19.6 [17.8, 21.8] %, BASE 24.7 [22.6, 26.5] %, C1 -5.08 [-6.69, -3.19]). No mismatch.
3. Row counts: 4836 M item rows = 4 x 1209, 1140 M scene rows = 285 x 4 = 1140; the same (arm, scene, item) rows and truth volumes as the automatic family (`famm_table` did not refuse). The automatic file holds nine arms (2565 scene rows); the four registered arms are used.
4. Independent recomputation (`results/famm/sealed/recompute_check.py`, output `recompute_check.txt`; csv + numpy only, nothing imported from `pipeline/eval`): APE and signed error recomputed from `V_hat` and `V_g` equal the CSV columns (largest difference 1e-13); the medians of all eight (arm, order) cells, the four paired point estimates, the ten contrast point estimates (C1-C5, both families), the refinement-flip, carve-gate, moved-item and name-change counts equal `famm_dev.json` exactly; its own scene-clustered bootstrap (B = 10 000, another random stream) gives interval end points within 0.08 points of the scorer's in all 14 comparisons. One count differs by a rounding rule of `famm_table`: it rounds each item change to 0.01 % before the scene-level test "a scene without a flip in which an item moves by more than 2 %" (SEG 178; 179 unrounded, one item at +2.0005 %); the item-level counts are not rounded.

### 9.2 Automatic order and M, absolute (285 plate scenes, 1209 items per arm)

| arm | capture | order | median APE % [CI] | median signed % (found items) [CI] | median signed % (all items) [CI] | per-plate kcal APE % [CI] | per-plate kcal signed % [CI] | RNRI price % | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| BASE | stock | automatic | 24.7 [22.6, 26.5] | +21.3 [+18.8, +24.0] | +21.2 [+18.8, +24.0] | 37.2 [27.1, 46.4] | -17.5 [-29.1, -9.3] | 18.0 | 0.46 |
| BASE | stock | M | 25.2 [22.6, 27.3] | +22.1 [+19.6, +25.0] | +22.1 [+19.6, +25.0] | 37.2 [24.3, 47.0] | -15.9 [-31.1, -7.1] | 18.0 | 0.46 |
| CAP | T2 | automatic | 19.1 [17.6, 21.2] | +13.5 [+11.3, +15.9] | +13.5 [+11.2, +15.9] | 43.2 [35.4, 48.1] | -24.6 [-41.4, -19.9] | 16.8 | 0.68 |
| CAP | T2 | M | 19.2 [17.5, 21.4] | +13.7 [+12.1, +16.3] | +13.7 [+12.0, +15.9] | 43.7 [33.6, 48.4] | -25.1 [-41.8, -19.1] | 16.9 | 0.67 |
| SEG | stock | automatic | 24.9 [23.2, 27.7] | +23.0 [+20.1, +24.9] | +22.9 [+20.1, +24.9] | 18.0 [14.4, 27.7] | +6.7 [-3.9, +11.6] | 38.6 | 0.29 |
| SEG | stock | M | 25.7 [22.8, 27.9] | +22.9 [+20.8, +26.4] | +22.9 [+20.8, +26.4] | 20.0 [13.6, 29.6] | +7.2 [-1.4, +11.7] | 38.4 | 0.28 |
| FROZEN1 | T2 | automatic | 19.6 [17.8, 21.8] | +15.2 [+13.0, +17.6] | +15.2 [+12.8, +17.5] | 23.3 [20.7, 28.6] | -2.6 [-12.1, +7.6] | 39.0 | 0.40 |
| FROZEN1 | T2 | M | 19.6 [18.0, 22.3] | +15.9 [+13.2, +18.2] | +15.8 [+13.2, +18.1] | 22.3 [19.2, 28.3] | -2.4 [-11.4, +9.0] | 38.7 | 0.36 |

(0 crashed scenes in any row. Per-plate kcal on the 98 plates of the kcal population. A missed item counts APE 100 and signed -100 in the "all items" columns, the scorer's convention: missed items automatic 1 / 1 / 1 / 2, M 1 / 2 / 1 / 2; the found flag differs in 1 item (CAP). Family-clustered intervals, per-scan volume APE and the other fields are in the JSON.)

Reading. The automatic rows are the primary's: the large positive bias (median signed +13 to +23 %) and the median APE of 19-26 % are what the sealed run measured. Masks first leaves them where they are: the largest change of a median APE is +0.8 points (SEG), of a median signed error +0.8 (BASE), of a per-plate kcal APE +2.1 (SEG).

### 9.3 M minus automatic, paired (difference of medians, scene-clustered 95 % CI)

| arm | median APE (points) | median signed error (points) | per-scan volume APE (points) | per-plate kcal APE (points) | per-plate kcal signed (points) | RNRI price (pp) | items better / worse (APE) |
|---|---|---|---|---|---|---|---|
| BASE | +0.6 [-0.6, +1.7] | +0.8 [-0.2, +1.8] | +0.6 [-0.7, +1.6] | +0.0 [-1.6, +2.2] | +1.5 [-1.2, +5.9] | +0.0 [+0.0, +0.0] | 41 % / 59 % |
| CAP | +0.0 [-1.1, +0.9] | +0.2 [-0.8, +1.4] | +0.6 [-1.0, +1.3] | +0.5 [-3.3, +1.7] | -0.5 [-1.2, +3.6] | +0.1 [+0.0, +0.3] | 43 % / 56 % |
| SEG | +0.8 [-0.7, +1.7] | -0.1 [-0.8, +1.8] | +1.3 [-0.3, +2.3] | +2.1 [-2.4, +3.8] | +0.5 [-1.8, +4.1] | -0.2 [-0.7, +0.1] | 41 % / 59 % |
| FROZEN1 | -0.0 [-0.9, +1.2] | +0.6 [-0.7, +1.8] | +0.2 [-0.9, +1.4] | -1.0 [-3.7, +1.1] | +0.2 [-2.5, +2.7] | -0.2 [-0.7, +0.2] | 42 % / 57 % |

Reading. Of the 24 paired intervals of this table 0 exclude 0 (the CAP price interval has 0.0 as its lower end). The median per-item APE is higher in M in 56-59 % of the items and lower in 41-43 % in every arm (DEV: 56-59 % worse, 41-44 % better), with a small median shift per item (+0.37, +0.38, +0.39, +0.46 points for BASE / CAP / SEG / FROZEN1); no interval was planned for that split, it is a description. The RNRI price moves by at most 0.3 pp (section 9.6).

### 9.4 Contrasts inside each family (arm of the claim minus comparator; negative APE = better)

| id | contrast | median APE (points) automatic | median APE (points) M | median signed error (points) automatic | median signed error (points) M | per-plate kcal APE (points) automatic | per-plate kcal APE (points) M | RNRI price (pp) automatic | RNRI price (pp) M |
|---|---|---|---|---|---|---|---|---|---|
| **C1 (primary)** | FROZEN1 - BASE | **-5.1 [-6.7, -3.2]** | **-5.7 [-7.2, -3.4]** | -6.1 [-8.4, -4.1] | -6.3 [-8.6, -4.4] | -13.9 [-23.2, -1.6] | -14.9 [-25.0, -0.9] | +20.9 [+17.6, +24.3] | +20.7 [+17.3, +24.0] |
| C2 | CAP - BASE | -5.5 [-7.1, -3.7] | -6.1 [-8.0, -4.1] | -7.7 [-10.0, -5.7] | -8.4 [-10.3, -6.4] | +5.9 [-1.9, +15.8] | +6.5 [-2.7, +16.4] | -1.2 [-3.0, +0.6] | -1.2 [-2.9, +0.6] |
| C3 | SEG - BASE | +0.2 [-0.2, +1.3] | +0.5 [-0.4, +1.4] | +1.7 [+0.6, +2.4] | +0.8 [+0.1, +2.4] | -19.3 [-28.6, -4.4] | -17.2 [-28.6, -3.2] | +20.6 [+17.2, +23.9] | +20.3 [+17.0, +23.6] |
| C4 | FROZEN1 - CAP | +0.5 [-0.2, +1.4] | +0.4 [+0.0, +1.9] | +1.7 [+0.7, +2.9] | +2.1 [+0.7, +3.2] | -19.8 [-26.3, -10.8] | -21.4 [-26.8, -10.0] | +22.2 [+18.8, +25.4] | +21.8 [+18.5, +25.1] |
| C5 | FROZEN1 - SEG | -5.3 [-7.2, -3.7] | -6.2 [-7.6, -3.8] | -7.8 [-9.6, -5.7] | -7.1 [-9.7, -5.4] | +5.4 [-3.0, +10.3] | +2.3 [-4.5, +8.3] | +0.3 [-1.4, +2.1] | +0.3 [-1.4, +2.0] |

Difference of the two primary contrasts, (FROZEN1-M - BASE-M) - (FROZEN1 - BASE), median APE: -0.6 [-1.9, +1.1] points (1209 items, 285 scenes). Per-scan volume APE of C1: -4.6 [-7.0, -2.9] (automatic), -5.0 [-7.2, -3.0] (M). Reading. Every contrast keeps its sign and about its size when the stage order changes (the largest change of a median-APE contrast is 0.9 points). C1, C2 and C5, the contrasts that contain the capture change (stock -> T2), have intervals that exclude 0 in both families; C3 and C4, the segmentation / naming package at a fixed capture, have intervals that contain 0 in both families except the lower end of C4 in family M (automatic +0.5 [-0.2, +1.4], M +0.4 [+0.0, +1.9]; the M lower end is +0.04), which, with 5 contrasts x 2 families x several fields shown and nothing adjusted, is what chance gives and is not a label. The signed-error contrast of the capture (T2 minus stock) is -6.1 [-8.4, -4.1] (C1) and -7.7 [-10.0, -5.7] (C2) in the automatic family, -6.3 [-8.6, -4.4] and -8.4 [-10.3, -6.4] in family M: both families exclude 0, M by a hair more. The RNRI price differences agree to within 0.3 pp.

### 9.5 How often the refinement decision differs, which estimator the gate chose

`refine_mode` is `refine` (accepted), `refused` or `none`; `carve_used` True = space carving, False = plane closing (scene level, the shipped `auto` gate), as in section 3.4.

| arm | capture | scenes | automatic refine_mode | M refine_mode | decisions that differ | refused -> refined | refined -> refused | carve gate agrees | items moving by more than 2 % | item volume change, median (p10, p90; min, max) % |
|---|---|---|---|---|---|---|---|---|---|---|
| BASE | stock | 285 | refine 270, refused 15 | refine 285 | **15 (5 %)** | 15 | 0 | 283 / 285 | 428 of 1208 | +0.61 (-1.6, +5.1; -42.8, +1064.3) |
| CAP | T2 | 285 | refine 273, refused 12 | refine 275, refused 10 | **16 (6 %)** | 9 | 7 | 280 / 285 | 558 of 1204 | +0.79 (-3.0, +7.1; -99.2, +4199.1) |
| SEG | stock | 285 | refine 270, refused 15 | refine 285 | **15 (5 %)** | 15 | 0 | 282 / 285 | 440 of 1208 | +0.60 (-2.0, +5.2; -65.9, +1064.3) |
| FROZEN1 | T2 | 285 | refine 273, refused 12 | refine 276, refused 9 | **15 (5 %)** | 9 | 6 | 280 / 285 | 554 of 1204 | +0.83 (-2.8, +6.8; -76.9, +5062.2) |

Estimator choice (carve versus plane closing, scene level):

| arm | capture | automatic: carve / plane closing | M: carve / plane closing | carve -> plane closing | plane closing -> carve | scenes where the gate differs and the decision flipped |
|---|---|---|---|---|---|---|
| BASE | stock | 238 / 47 | 236 / 49 | 2 | 0 | 2 of 2 |
| CAP | T2 | 220 / 65 | 219 / 66 | 3 | 2 | 4 of 5 |
| SEG | stock | 238 / 47 | 237 / 48 | 2 | 1 | 2 of 3 |
| FROZEN1 | T2 | 220 / 65 | 219 / 66 | 3 | 2 | 4 of 5 |

Flipped scenes (the full lists with gains and per-item changes are in `famm_dev.md`): BASE and SEG flip the same 15 scenes (15 and 15), CAP and FROZEN1 share 15 of their 16 and 15; scenes that flip on both captures: 4 (BASE and CAP), 4 (SEG and FROZEN1). The largest item changes sit in flipped scenes where the automatic order refused the refinement and some small items had collapsed: BASE / SEG s991501 asparagus 0.62 -> 7.17 mL (+1064 %; truth 5.5 mL), CAP s990048 tortilla chips 0.22 -> 9.34 mL (+4199 %; truth 3.7) and FROZEN1 s990048 chicken nugget 0.33 -> 17.20 mL (+5062 %; truth 19.3); in s990048 the estimator also changes (carve -> plane closing, CAP and FROZEN1). In 178 (BASE), 220 (CAP), 178 (SEG) and 214 (FROZEN1) of the 270 / 269 / 270 / 270 scenes without a flip at least one item still moves by more than 2 % (SEG 179 without the rounding of 9.1): the accepted solution of the object rule is not the accepted solution of the depth rule, as on DEV.

Item error inside flipped and unflipped scenes (descriptive, added after the registered tables had been seen; the groups are defined by the outcome of the decision, so this is not an interval and not an effect estimate; `recompute_check.txt`):

| arm | group | scenes | items | median APE automatic -> M | median signed automatic -> M | items better / worse | median item APE change (points) |
|---|---|---|---|---|---|---|---|
| BASE | refused -> refined | 15 | 57 | 25.5 -> 20.8 | +1.7 -> +12.4 | 47 % / 53 % | +0.66 |
| BASE | refined -> refused | 0 | 0 | - | - | - | - |
| BASE | no flip | 270 | 1152 | 24.7 -> 25.4 | +21.8 -> +22.5 | 41 % / 59 % | +0.36 |
| CAP | refused -> refined | 9 | 47 | 38.9 -> 25.9 | +4.6 -> +13.5 | 70 % / 30 % | -4.24 |
| CAP | refined -> refused | 7 | 33 | 16.0 -> 34.0 | +13.5 -> +6.1 | 33 % / 67 % | +5.60 |
| CAP | no flip | 269 | 1129 | 18.8 -> 18.5 | +13.6 -> +13.9 | 42 % / 57 % | +0.40 |
| SEG | refused -> refined | 15 | 57 | 25.5 -> 23.3 | +6.0 -> +13.5 | 47 % / 53 % | +1.20 |
| SEG | refined -> refused | 0 | 0 | - | - | - | - |
| SEG | no flip | 270 | 1152 | 24.9 -> 25.9 | +23.4 -> +23.2 | 40 % / 60 % | +0.39 |
| FROZEN1 | refused -> refined | 9 | 47 | 38.9 -> 21.9 | +4.8 -> +14.0 | 68 % / 32 % | -4.61 |
| FROZEN1 | refined -> refused | 6 | 28 | 18.0 -> 34.7 | +14.6 -> +7.2 | 43 % / 57 % | +5.49 |
| FROZEN1 | no flip | 270 | 1134 | 19.0 -> 19.4 | +15.3 -> +16.3 | 41 % / 58 % | +0.48 |

Reading. The decision is what moves the number where it flips: on T2 the scenes that M accepts and the automatic order refused lose a large part of their error (median APE 38.9 -> 25.9 % for CAP, 38.9 -> 21.9 % for FROZEN1), the scenes the automatic order accepted and M refuses gain it (16.0 -> 34.0, 18.0 -> 34.7); on the stock capture the 15 flips all go to "accepted" and move the median APE by -4.7 (BASE) and -2.2 (SEG) points, while the median signed error of those scenes rises (+1.7 -> +12.4, +6.0 -> +13.5). In the unflipped scenes the median item APE rises by 0.4-0.5 points and 57-60 % of the items get worse in all four arms. With 6-15 scenes per flipped cell this is a pointer, not a result.

### 9.6 Names, identity and the A1 label transfer

| arm | cells whose run JSON differs in item identity fields (of 285) | cells that differ downstream (volumes etc.) | final item names that differ, M vs automatic (of 1209) | found flag differs | RNRI price flag lost / gained | RNRI exact flag lost / gained | A1 lift labels in M: nearest neighbour / direct |
|---|---|---|---|---|---|---|---|
| BASE | 12 | 285 | 2 | 0 | 0 / 0 | 0 / 0 | n/a (names are the saved co-vote names) |
| CAP | 37 | 282 | 3 | 1 | 0 / 1 | 0 / 1 | n/a (names are the saved co-vote names) |
| SEG | 11 | 285 | 14 | 0 | 4 / 1 | 3 / 1 | 285 / 0 (automatic: direct 285 of 285) |
| FROZEN1 | 23 | 283 | 24 | 0 | 5 / 2 | 3 / 1 | 282 / 3 (automatic: direct 285 of 285) |

Names and the RNRI are not exactly the same in the two families on the sealed set (on DEV no name changed): the final name of 2 / 3 / 14 / 24 items differs, through the item identity (a mask-id merge or fragment assignment changes with the poses, as in the four DEV cells of section 2) and, for SEG and FROZEN1, through A1 re-run on the nearest-neighbour-transferred lift labels (section 1.2: used in 567 of 570 M cells of SEG / FROZEN1 and never in the primary). The price level of the RNRI moves by +0.00 (BASE), +0.08 (CAP), -0.25 (SEG), -0.25 (FROZEN1) pp, the exact level by +0.00, +0.08, -0.17, -0.17 pp (net of -3 items at the price level for FROZEN1, of 1209). The name changes were not split into identity-change effects and label-transfer effects.

### 9.7 DEV direction, what can and cannot be concluded

**Against DEV (section 3, 21 scenes, 66 items).** (i) Median APE, M minus automatic: DEV +0.7 [-2.8, +3.6], +1.2 [-1.6, +3.5], +0.8 [-5.2, +3.7], +1.1 [-1.3, +3.3] (BASE, CAP, SEG, FROZEN1); sealed +0.6 [-0.6, +1.7], +0.0 [-1.1, +0.9], +0.8 [-0.7, +1.7], -0.0 [-0.9, +1.2]: the same sign on the two stock arms and about the same size, none on the T2 arms, intervals 2 to 4 times narrower, all containing 0. (ii) Median signed error: DEV +4.5 [+0.5, +14.2] (the only DEV interval that excluded 0), +0.7, +2.9, +2.2; sealed +0.8 [-0.2, +1.8], +0.2 [-0.8, +1.4], -0.1 [-0.8, +1.8], +0.6 [-0.7, +1.8]: the rise of the stock capture's bias is not reproduced. (iii) Decisions: DEV 2 and 3 of 21 stock scenes, 0 of 21 on T2; sealed 15 and 15 of 285 on the stock capture (all to accepted) and 16 and 15 on T2 (both directions): the DEV zero on T2 was a small-sample feature. (iv) Item volumes: median change +0.6 / +0.8 / +0.6 / +0.8 % (DEV +0.97 / +0.85 / +0.92 / +0.91), 428 of 1208 to 558 of 1204 items moving by more than 2 % (DEV 26-30 of 66). (v) The primary contrast: DEV -3.3 [-9.3, +1.8] (automatic) and -2.9 [-9.8, +2.2] (M), sealed -5.1 [-6.7, -3.2] and -5.7 [-7.2, -3.4]: the sign and size do not depend on the stage order on either set, and on the sealed set the interval excludes 0 in both. (vi) The signed-error contrast of the capture: on DEV only M's interval excluded 0 (C1 -6.9 [-15.4, -1.4], C2 -9.0 [-16.4, -3.1]) and the automatic one did not (-4.6, -5.1); on the sealed set both families exclude 0 and agree (-6.1 [-8.4, -4.1] / -6.3 [-8.6, -4.4]; -7.7 [-10.0, -5.7] / -8.4 [-10.3, -6.4]), so that apparent order dependence is not reproduced.

**Can (on what was run).** (a) Family M ran once, as registered, on all 285 sealed plate scenes with no crash and no re-run, and its rows are the automatic arm plus mask-aware refinement and nothing else (the DEV plumbing check of section 2 showed that for the same pipeline code; it was not repeated on the sealed set, 9.8). (b) On the sealed set, in the simulator, the masks-first order does not change the median per-item volume error detectably (-0.0 to +0.8 points; 0 of the 24 paired intervals of 9.3 exclude 0; half-widths of the APE and signed-error intervals 1.0-1.3 points), nor the median signed error, the per-plate kcal error or the RNRI by more than about 2 points; it flips the refinement decision in 5-6 % of scenes in every arm and moves 35-46 % of the items by more than 2 %. (c) The pre-registered primary contrast has the same sign and about the same size in family M (-5.7 [-7.2, -3.4]) as in the automatic family (-5.1 [-6.7, -3.2]); the primary's H1 verdict is the primary's alone and is not changed or re-derived here. (d) Where the decision flips, the error moves with the decision (9.5, descriptive).

**Cannot.** (1) Which order is closer to the truth in general: M is not better in APE on the sealed set (no arm improves detectably) and is not detectably worse (half-widths 1.0-1.3 points), and the small, consistent shift of the items (57-60 % worse, median +0.4 points in the unflipped scenes, 9.3 and 9.5) was not tested. (2) How often the decision flips on real captures: 5-6 % of simulated scenes is a property of the simulator's pose error, which is about twice the real rotation error (section 5(2), `docs/POSE_DEPTH_REFINE.md` section 8.3), and the accept threshold (0.30) was set on DEV scenes of the same simulator; the 285 sealed scenes carry the simulator's poses like the 21 DEV scenes, so the agreement between the two sets is agreement of two simulated sets, not evidence about real captures. (3) A deployable masks-first chain: M hands the refinement masks that were themselves produced under the automatic order's poses (section 5(4)); a refine-after-SAM chain would link the masks on refined poses and is not what M measures. (4) That M is a faithful "stored masks" analogue for SEG / FROZEN1: A1 sees nearest-neighbour-transferred lift labels in nearly every M cell, and the final names of 14 (SEG) and 24 (FROZEN1) items differ (9.6); the effect on the RNRI is at most 0.3 pp, but the transfer is a code path the primary never uses. (5) Anything about other foods, plates, phones, real scans, or the calorie numbers beyond the circular truth of `docs/FROZEN_CONFIG.md` section 3. (6) Anything that would be a label: family M is exploratory and unadjusted, and its intervals are not corrected for the number of fields and contrasts shown.

### 9.8 Deviations and what was not verified

* **Source of the automatic family.** On DEV the automatic rows were a re-run of this track (the committed DEV rows lacked the saved masks and `refine_mode`); on the sealed set they are the primary's own FINAL rows, copied (9.1, check 1), because the primary saved the masks and the refinement fields. Not recomputed.
* **Recomputation scope.** The independent check (9.1, check 4) re-derives point estimates and counts exactly and fourteen interval comparisons within 0.08 points; the other intervals of the tables are the scorer's and were not re-bootstrapped.
* **The sentence in the header of this document** that `git diff c07844f3 951db70b -- pipeline scripts/bouchet` lists only new `famm_*` / `fm_*` files and the `valcap_*` files of another track is incomplete: the listing also holds `realsession_bands.py` (+ test), `cleanup_inventory.py` and six deleted helper scripts of other tracks (`corrfit_sync.sh`, `gsr_deploy.sh`, `name3d_sync.sh`, `nv3d_sync.sh`, `splat_collect.sh`, `splat_deploy.sh`). What matters, and was checked here, is that `pipeline/foodscan/` and `pipeline/eval/frozen_*.py` are identical and that the deployed tree is `git archive 951db70b` (it does not contain the deleted scripts).
* **Not verified.** The `data/` part of `$S/famm/code_951db70b` (copied by `fm_deploy.sh` from `$P/volseg/code_9e778e70/data`) was not re-hashed after the run; the DEV plumbing check (refinement off, bit-identical to the automatic run) was not repeated on the sealed set, because that needs a pipeline run on sealed scenes; the run JSONs were compared only through the fields `famm_table cells` classifies, not field by field with a second implementation; the cause of an individual flip or of a changed name was not investigated; wall times are `sacct` values, not estimates.
* **Files.** `results/famm/sealed/`: `auto_rows/` (3 CSV), `m_rows/` (3 CSV), `famm_dev.md`, `famm_dev.json`, `famm_cells.json`, `auto_rows.sha256`, `recompute_check.py`, `recompute_check.txt`, `trigger/` (`trigger.log`, `fm_sealed.out`, `FIRED_AT`, `DONE`, `sacct_chain.txt`). The run JSONs of the four primary arms and of family M (no `.npz`, no `.masks`; 22 MB, 2280 files) are not committed: `/home/nate/data/foodseg_main/famm/sealed_runs`. Cluster: `$S/famm/sealed/main` (scratch, purged after 30 days).
