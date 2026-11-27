# Footprint edge-gap fix: null result

Question: does filling footprint edge/interior gaps before carving (`_plan_occupancy` in `pipeline/foodscan/volume.py`) cut volume error on both MF3D and the nvsynth scenes (nvpilot_v3)? Answer: no. Nothing was shipped and `volume.py` has no footprint knob left.

## What was tried
- v1 (previous agent): dilate the footprint by g depth pixels (FP_GROW = 0/3/4/6), MF3D only. Table in `mf3d_table.md`: orbit auto bias +8.3 -> +8.9 at g=6; MF3D footprints are already 1.07x GT.
- v2 (this run): morphological closing, not dilation, of the carve footprint with a disk of radius r cells (2 mm cells), then hole fill. Cells added by the closing take the height of their nearest sampled neighbours. r = 2, 3, 4, 6 (4, 6, 8, 12 mm). Run on the cluster from `$PROJ/pipeline_footprint2` (env hook FP_CLOSE, now removed). Raw output: `$PROJ/results/metafood3d/e2e/runs/footprint_v2/raw/c{2,4,6}`, synth rows: `$PROJ/data/footprint2_synth/c{0,2,3,4,6}/G/rows_{val,test}.json`.

## MF3D (oracle name + GT masks, `--volume auto`, bias / APE median / APE mean %, vs mesh volume)
| variant | split | baseline c0 (g0) | closing r=2 | r=4 | r=6 |
|---|---|---|---|---|---|
| orbit | dev (n=55) | +7.9 / 7.9 / 14.9 | +7.9 / 7.9 / 14.9 | +7.9 / 7.9 / 14.9 | +7.9 / 7.9 / 15.0 |
| orbit | test (n=57) | +7.8 / 7.8 / 13.2 | identical | identical | identical |
| top1 | dev | +26.8 / 26.8 / 39.7 | identical | identical | identical |
| top1 | test | +25.9 / 25.9 / 39.0 | identical | identical | identical |

(n counts watertight non-bowl objects with the drift_v1 split.json; the old table's n=62/63 counts differ because it used a different object filter.) Closing changes nothing on MF3D: its footprints have no gaps left after the existing 3x3 closing + hole fill. top1 never carves (gate), so it cannot move.

## nvpilot_v3, GT poses + GT masks (stock lift), items with gt > 1 mL on the dish
Auto k=1 carved volume, bias / APE median / APE mean %:
| variant | val (n=82) | test (n=63) |
|---|---|---|
| baseline r=0 | +0.6 / 17.8 / 93.6 | +0.3 / 29.4 / 123.9 |
| r=2 | +0.6 / 16.4 / 94.1 | +1.0 / 31.0 / 124.4 |
| r=3 | +0.5 / 16.1 / 94.1 | +0.3 / 31.6 / 124.3 |
| r=4 | +0.7 / 16.5 / 94.2 | +1.2 / 31.7 / 124.6 |
| r=6 | +1.4 / 16.6 / 94.0 | +0.5 / 32.2 / 124.9 |

Plane envelope is unchanged to within 0.5 pp (+1.6 / 24 val, +1.7 / 31 test). Val improves by 1.2-1.7 pp median APE, test worsens by 1.6-2.8 pp: no variant wins on both, and v3 carving is already unbiased (+0.5 %), so there is no net under-count left to recover. The 810 mL "edge sampling" bucket (`lost_edge_sampling` in `$PROJ/data/sam3d_synth_v3_drift/leakage/leakage.json`, of 4084 mL lost: 2751 stacked, 222 cross-label, 295 other, 6 never visible) counts footprint cells with no raw fused point within 10 mm of height; it is measured on the raw labelled cloud before the existing closing and was not re-measured per variant; end-to-end volume did not improve.

## Real scans (`run_meal --volume auto`, saved GT-instance masks from results/real_meals, `--no-nutrition`)
Volumes in mL, baseline / closing r=2 (GT volumes: kiwi 90.5, sweet potato 252; GT mass 95 g / 270 g):
| scan | kiwi | sweet potato |
|---|---|---|
| 20261017_212836_scan | 90.7 / 91.0 | 278.3 / 280.3 |
| 20261017_213105_scan | 93.9 / 93.9 | 257.4 / 258.2 |

Closing moves real volumes by <= 2 mL. Masses are not reported: the cached masks carry the generic name "fruit" (names come from SAM concept prompts on the GPU), so the density lookup is wrong. The earlier mass check lives in `results/real_meals`.

## Also done
Removed the off-by-default ICP lift alignment (`frame_alignments`, `align=` in labels.py; `lift_align` / `--lift-align` in run_meal.py; the `--align` flag of eval/lift_touch_eval.py; the align case of tests/test_lift_touching.py; scripts/dbg_lift_align.py), the FP_GROW / FP_CROP env hooks and the grow-pixels footprint dilation in volume.py.
