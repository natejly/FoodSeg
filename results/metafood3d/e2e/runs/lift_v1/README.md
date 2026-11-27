# lift_v1: does the mask lift leak labels between touching items?

Short answer: **not measurably on MetaFood3D composites, and no lift change helped on the nvsynth scenes.** The volume loss at touching items is
fusion under pose drift, not the label vote. No default changed. One opt-in lift option (`align`) was built, measured as a null result, and left off.
Synth numbers on `nvpilot_v3` are pending (v3 was not rendered when this finished); the debugging below used `nvpilot` / `sam3d_synth_v2_A`, which the
nvsynth lead said are for debugging only, so nothing from them is a headline number.

## Benchmark (ours, real food meshes, exact GT)
`eval/mf3d_touch_scan.py` composes 2-3 MF3D meshes per scene (watertight, non-bowl, 106-object pool): items 1 and 2 touch (closest surface points 0.5 mm apart, random side
and yaw), item 3 is isolated (>= 40 mm); every 6th scene is two pieces of one category (same name). Rendered like `mf3d_to_scan` (24 orbit + 2 overhead views, 2 mm depth
noise, flat-shaded items, exact per-item GT masks + `gt/points.npz`). 69 scenes, 186 items (138 touching, 48 isolated, 18 same-name touching).
`touch_scans` = clean ARKit poses; `touch_drift` = nvsynth-like cumulative pose drift (momentum random walk, 1.5 mm / 0.1 deg per step rms, jumps; `--drift`).
`eval/lift_touch_eval.py run|report`: `run_meal.run` with GT masks (A mode), per-item reported volume vs the exact mesh volume, plus a point-level confusion of the saved lift
against the GT surface (rigid ICP of GT into the fused frame, 6 mm). Items that `merge_contiguous` joins are scored as a group (summed volume vs summed GT).
Jobs: CPU only (`scripts/bouchet/lift_render.sbatch`, `lift_eval.sbatch`); code copy `~/project_cpsc4900/cpsc4900_njl36/pipeline_lift`; scans `data/metafood3d/touch_scans|touch_drift`.
Raw per-scan JSON in `<tag>_<volume>/raw/`; tables in `tables.md`.

## Result 1: lift leakage on touching items is ~0
Share of an item's fused points that the lift labels as the touching neighbour: clean poses 0.4 % (touching) vs 0.0 % (isolated); with drift 1.3 % vs 0.0 %.
Volume APE (plane closing, signed bias %, median): touching different names +23.9 vs isolated +20.9 (clean); +17.5 vs +17.5 (drift). With `--volume auto`: 9.0 vs 6.8 (clean), 14.5 vs 16.0 APE (drift).
Replacing the lift by GT labels (oracle) changes clean-pose volumes by 0.3 % (touching) / 0.1 % (isolated). Meal total (auto): +10.7 % bias clean, +3.8 % drift (median).
The big touching-vs-isolated gap is not there; the whole bias is plane closing (+21..24 %, known) and carving.

## Result 2: where the nvsynth "39 % leakage" cases come from (debug, nvpilot v2_A, 132 items, 6 with lift recall < 0.6)
`scripts/dbg_lift_leak.py`, `dbg_lift_align.py`, `dbg_lift_frameside.py`, `dbg_lift_depthedge.py` (cluster; read-only on nvsynth data).
* Wrong-item votes are not occlusion leaks: the signed depth gap (z_point - observed depth) of wrong-item votes is centred on 0 (median -0.3 / +1.8 mm, 10-90 % range -6..+13 mm), as for correct votes. The 1 cm depth gate is not admitting points hidden behind the neighbour.
* They are fusion artefacts: e.g. s000262 item 2 (25 mL roll next to a sandwich): its fused points lying 6-12 mm from the sandwich get 98 % sandwich votes, i.e. in every frame those points sit on sandwich pixels. The fused (drift-smeared) cloud has surface where the item is not, and the rigid GT registration that the recall / leakage buckets use cannot tell the two apart. In the MF3D composites the same rigid-registration recall is 0.84-0.87 for isolated items, so about 15 points of "lost" recall are registration + ghosting, independent of touching.
* Item-box test (`tests/test_lift_touching.py`): clean poses recall 0.997/0.980, volumes 299/127 mL (box 294/122.5); with drift the lift still labels both boxes correctly (< 0.4 % cross-label) but the plane-closed volume of the low box falls to 61 mL: fusion loss.
**Fusion fix that looks possible (not done: fuse.py / volume.py are not mine):** per-frame pose refinement before TSDF integration (frame-to-model ICP on the depth, as `labels.frame_alignments` does for votes) or fusing with a robust/weighted TSDF; the median 13 mm offset between views is what ghosts thin items.

## Lift options tried (all null; defaults unchanged)
| option | where | result |
|---|---|---|
| per-frame drift correction before voting (`lift_align`, `labels.frame_alignments`, opt-in) | MF3D drift: volume APE touching 17.7 -> 18.2 (plane), 14.5 -> 13.4 (auto); recall 0.865 -> 0.848; synth v2_A: recall 0.895 -> 0.895, precision 0.844 -> 0.845 | no gain: the cloud is built from the same recorded poses, so frame offsets to it are already ~0 |
| frame-side lift (label each frame's own back-projected depth by its mask, NN-transfer to the cloud, 4 mm) | synth v2_A | recall 0.9 -> ~0.6, abandoned |
| abstain at depth discontinuities (3x3 range > 4 / 8 / 15 mm) | synth v2_A | 4 mm: recall 0.895 -> 0.654; 8 / 15 mm: unchanged precision (0.844) |
`merge_contiguous` never merged touching different-name items. Same-name touching pieces merged in 0/18 clean scenes, 1 drift scene (the group is then scored on the summed volume, which is right; the item count is not).

## Regressions (default code path, `lift_align` off)
* Single-item MF3D, A and B, `--volume auto`, all 299 objects x {orbit, top1} (B reuses the integrated_v1 SAM 3 masks and VLM names; lift + merge + volume re-run, `mf3d/`): compared with `integrated_v1/auto/raw` by `eval/lift_regress_compare.py`: A 598 scans, max |d total volume| 0.146 mL, B 598 scans, max 0.078 mL (the 165 / 157 "differing" scans are 3-decimal TSDF noise, rounded item volume or mass differences below 0.15 mL / 0.1 g); no item list changed.
* Real demo scans (`real/`, integrated_v1 masks): 212836 auto kiwi 91 mL / 91 g, sweet potato 278 mL / 306 g (identical to integrated_v1); 213105 sweet potato 258 mL / 283 g, kiwi 94 mL / 94 g (volumes within 1 mL). Two correctly named items each. (GT kiwi 95 g / 90.5 mL, sweet potato 270 g / 252 mL.)
* Tests: `pytest pipeline/tests`: 209 passed, 1 failed, 21 skipped. The failure is `tests/test_robust_fallback.py::test_empty_vlm_answer_is_retried` (naming.py call count 5 vs 3), the naming.py work another agent has in flight; not touched by this change (passes/fails independently of labels.py). New: `tests/test_lift_touching.py` (3 cases).

## Files
`pipeline/eval/mf3d_touch_scan.py`, `lift_touch_eval.py`, `lift_regress_compare.py`; `pipeline/tests/test_lift_touching.py`; `pipeline/foodscan/labels.py` (`frame_alignments`, `collect_votes/lift_scan(align=)`), `run_meal.py` (`lift_align`, `--lift-align`); `scripts/bouchet/lift_*.sbatch|sh`, `scripts/dbg_lift_*.py`.
