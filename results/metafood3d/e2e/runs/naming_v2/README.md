# naming_v2: tight food crops + multi-view vote (Qwen3-VL-8B), MF3D sim scans

Code: `foodscan/naming.py` (`pick_frames`, `project_box`, `crop_view`, `food_crops`, `vote_items`, `fndds_vocab`, `name_scan(vote=, constrain=)`), `foodscan/run_meal.py` (`--vlm-names` now names from crops, after the plane fit),
harness `eval/mf3d_naming_exp.py` (boxes / names), scorers `eval/mf3d_naming_report.py` (dev/held-out name match) and `eval/mf3d_integrated_report.py` (mass/kcal). Cluster copy `pipeline_naming/` (rsync, no --delete).
Scorer fix (applies to old and new alike): `hash brown` ~ `hashbrown` in `mf3d_e2e_report.PHRASES`. Split: categories (bowl pooled) alphabetical, even = dev (choose here), odd = held-out.

## Diagnosis
- (b) The VLM got 3 full 960x720 frames (pick_views); the GT food bbox is a median 6.8 % of the frame (p5 1.7 %, p95 17.6 %): `diag_stats.json`. No crop.
- (a) `diag_sheet1.jpg`, `diag_sheet2.jpg` (20 random orbit misses: 3 frames sent + GT-box crop). By eye about a quarter to a third are nameable by a human (carrots, hash brown, nachos, maybe pork chop/steak);
  the rest are not (blue-tinted boiled egg, dark falafel ball, plain cinnamon roll, nutrition bar, crab cake, tuna salad blob). The sim (untextured-looking, colour-shifted, floating, no context) caps naming; the VLM's remaining misses on nameable foods are
  mostly a tiny object.
- (c) Majority vote over (joint + 3 single views) helps only on top of crops, and by little (below). On full frames it is mixed.
- (d) Qwen3-VL-32B-Instruct-FP8 is in the offline cache; Hopper (H100/H200) only (B200 vLLM needs nvcc). Job 32757285 (32B) failed because it landed on a B200 node: "Could not find nvcc" in vLLM startup; fixed by constraint gpu:h100|gpu:h200.

## Name match (top item, synonym-aware), `naming_table.md`
| config (8B unless noted) | orbit dev | orbit held-out | top1 dev | top1 held-out |
|---|---|---|---|---|
| base (3 full frames, = integrated_v1) | 68.2 | 58.3 | 54.7 | 43.7 |
| crop (3 tight crops) | 73.0 | 66.2 | 62.8 | 43.7 |
| **crop_vote** (chosen on dev) | 73.6 | 66.7 | 62.8 | 45.7 |
| crop2s (coarse class, then name) | 74.3 | 63.3 | 61.5 | 45.7 |
| vote (full frames) | 69.6 | 57.3 | 58.8 | 42.4 |
| crop_vocab / crop_vote_vocab (FNDDS-constrained names) | 62.8 / 63.5 | 53.3 / 52.7 | 56.8 / 56.1 | 37.7 / 38.4 |
| 32B base / crop / crop_vote | 66.2 / 73.0 / 71.6 | 50.3 / 60.3 / 60.3 | 51.4 / 62.2 / 60.8 | 39.7 / 48.3 / 47.7 |
Selection rule: highest mean dev (orbit, top1) = crop_vote. n = 148-151 per cell, so +-4 points is noise. Vocabulary constraint hurts (first FNDDS segment lacks kiwi, pork chop, biscuit; forces a wrong member).

## Full pipeline, B, `--volume auto`, non-bowl, `report/table.md`, `report/per_object.csv` (rows: baseline/integrated plane = integrated_v1 names, integrated auto = naming_v2 crop_vote)
Held-out half (median / mean APE %): mass, kcal with predicted names, name match end to end.
| | mass | kcal pred | name match |
|---|---|---|---|
| old orbit | 27.8 / 34.3 | 27.9 / 50.3 | 55.4 |
| new orbit | 22.4 / 31.0 | 28.7 / 48.7 | 62.4 |
| old top1 | 27.7 / 40.3 | 34.3 / 67.6 | 39.3 |
| new top1 | 27.0 / 40.7 | 34.3 / 75.7 | 38.9 |
Dev half: orbit mass 26.8/39.7 -> 27.3/40.5, name 65.2 -> 69.1; top1 mass 26.8/44.0 -> 28.2/44.3. All 290 non-bowl, orbit: mass 27.3/36.9 -> 26.1/35.5, kcal pred 31.4/57.7 -> 29.3/55.6, name 60 -> 66 %; top1 flat (name 44 -> 45 %).

## Real-data checks (`checks/q8`)
- Both real demo scans through `run_meal --vlm-names --segment --volume auto`: 213105 names ['sweet potato','kiwi'], items sweet potato 283 g, kiwi 94 g; 212836 names ['kiwi','sweet potato'], items kiwi 91 g, sweet potato 306 g. Both correct.
- Nutrition5k, 150 plates (`eval/mf3d_robust_n5k_check.py`, single overhead image, so crop/vote do not apply; the path is unchanged): ingredient recall >=10 % mass, new prompt 0.576 with new code vs 0.573 with integrated code (noise); old prompt 0.611/0.607. Not a regression.
