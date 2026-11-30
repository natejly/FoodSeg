# Dish-subtract: pre-registration (written 2026-11-30, before any `subtract` / `informed` / `surface` arm run and before any TEST scene was run)

Question: does an explicit dish model (SAM plate/bowl points -> full dish model -> curved floor) lower per-item volume error on plated synthetic scenes against the shipped default? Variant: `foodscan/dish_subtract.py`, opt-in `dish_subtract=True` / `--dish-subtract`.

## What was already looked at (disclosure)
Only the shipped default and the GT-dish oracle on TUNE (82 scenes, `eval.dish_study`, code 05d3fcbb), plus offline support-error checks of the new fit on the TUNE dumps. No TEST scene has been run in any arm. Nothing from v5, v6, v7.
TUNE diagnosis so far (default vs GT dish, strict median APE): 27.2 -> 23.9 (-3.3, CI [-6.5, +1.6], not significant). The dish ceiling on this synthetic set is small after the earlier bowl/plate fixes; the variant is allowed to win by at most that headroom.

## Sets
- Source: synth v3 TRAIN (240 scenes, `data/synth/nvpilot_v3/train`). Dish constants of the shipped default were set on v3 val+test, not train; the learned models (amodal U-Net, RM) are not part of any arm. So train is clean for dish geometry.
- Split grouped by dish: scanned dishes (asset id) share a group, procedural dishes one group per scene; group -> TUNE if sha1 % 3 == 0 else TEST (`results/dish/make_split.py`, `tune_keys.txt` 82 scenes, `test_keys.txt` 158 scenes, no asset in both).
- TUNE: all design choices and the listed knobs. TEST: run once per arm with the frozen commit; no re-runs, no tuning after.
- Secondary, never used for the adoption decision: v3 val+test (dev: the default was tuned on it, so biased towards the default) and v4 test (not pristine: a one-shot of the default's dish fix, results/error_budget/PLATED_RUNMEAL.md). v5, v6 and v7 are not used.
- Single-item regression: NV-3D and MF3D scans through the existing harness (`resume_plated/plated_reg.sbatch`, `eval.mf3d_e2e_run`).

## Arms (all: GT instance masks + GT plate/bowl mask as label 254 (`gt/seg_ids`), oracle names, poses arkit, volume auto, merge=none so a kept item is a GT item, shipped defaults otherwise)
- `default`: stock run_meal.
- `subtract`: `dish_subtract=True`. Plates: stock band fit on the mask points, used as a curved floor. Bowls (rim >= 30 mm): revolution profile from the full rim ring, accepted without a visible wall (prior q 3, floor 6 mm), floor capped at the lowest food point. No dish points: stock path unchanged.
- `gtdish`: GT dish top envelope (ICP-registered) as the curved floor. Ceiling.
- `informed`: `subtract` + hint from GT {kind, diameter = 2 R}. Simulated user input.
- `surface`: diagnostic only (stock dish model used as the curved floor for plates too), to separate "better model" from "curved floor".
Lifted dish points stand in for SAM 3 plate/bowl masks: the GT container mask is an oracle, a real SAM mask is noisier (not measured here).

## Metrics (scene-clustered bootstrap, 10,000 draws, seed 0, paired across arms)
Primary: strict per-item volume APE (missing item = 100 %, honest_metric rule; with merge=none it is own-item APE), median over items. Secondary: dish-total scene APE (median over scenes), bowls / plates / non-leaf subsets, signed bias, dish-support error vs the GT envelope under the food (mm).

## Frozen knobs and tuning
Design choices were made on TUNE only. Knobs that may still change on TUNE before freezing: prior q (3.0), prior floor (6 mm), bowl rim threshold (30 mm), minimum dish points (400). Anything else is fixed. The freeze is the commit hash recorded in DISH_RESULTS.md; TEST is run only on it.

## Adoption rule (all must hold)
1. TEST: paired change in median strict APE (subtract - default), all items, CI upper bound < 0.
2. Plates: the paired plate change must not be significantly positive (CI lower bound <= 0); bowls likewise.
3. Single-item regression on NV-3D and MF3D: median volume APE worse by no more than 0.3 points. These scans carry no plate/bowl mask in the harness, so the variant falls through to the stock path there; this check is therefore a no-regression guard, not evidence for a gain (stated in the results).
4. Dish-total scene APE not significantly worse.
If adopted: it becomes the `run_meal` default behind a switch (`--no-dish-subtract`), tests updated, laptop suite run. Otherwise it stays opt-in and the result is reported as a negative or null.

## What this cannot show (fixed in advance)
Synthetic only; the generator's bowl profile family is the family the model fits (a real-world gain is not implied); the dish mask is the GT container mask, not SAM 3 output; no real plates; the ceiling on the synthetic set is small. The final claim is on the sealed v7, not here.
