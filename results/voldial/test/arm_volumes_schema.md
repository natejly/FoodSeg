# Schema of the per-item arm-volume exports (A7, `results/voldial/frozen.json`)

One CSV schema for DEV and TEST (written by `python3 -m tools.voldial_test_run arm-volumes`, `pipeline/tools/voldial_test_run.py`); one row per scene x capture x sensor x rung x mask source x item of the scored single-owner population of the split (`eval.voldial_score.prepare`: scored, exactly one ground-truth owner, finite stock volume, stock knob set). Files: `results/voldial/test/dev_arm_volumes.csv`, `results/voldial/test/test_arm_volumes.csv`, `results/voldial/test/dev_added_arm_volumes.csv` (the first, the 46 round-1 DEV scenes, is committed with this schema; the TEST scenes and the five restored DEV scenes are written by the scoring agent after the one TEST scoring, same columns, and committed with the TEST results).

**Header line (exact):**

```
scene,object,category,split,item_id,gt_id,capture,sensor,rung,masks,true_vol_ml,C1,C2,C3,C4,C5,R0,R1,RO_plane,RO_BL075,v_plane,v_carve,v_stock,item_name
```

| column | meaning |
|---|---|
| `scene` | scene id (s998xxx) |
| `object` | the mesh id of the scene's object, as in `results/mf3d/easy_objects.tsv` (taken from `results/voldial/easy_split_v2.tsv` by scene) |
| `category` | the food category of the SCENE (`easy_split_v2.tsv`: scene -> object -> category); never taken from the row's name: a row whose category is not its scene's category stops the export |
| `split` | `DEV` or `TEST` (the scene's split in `easy_split_v2.tsv`) |
| `item_id` | the pipeline's item id in that run (for ground-truth masks it equals `gt_id`) |
| `gt_id` | the ground-truth item the row is matched to (the item of the scene) |
| `capture` | `T0` (the stock capture, 24 frames), `T2` (T0 plus 8 low frames), `T6` (64 frames of complete coverage) |
| `sensor` | `ip` = iphone_v2, `v3b` = lidar_v3b nominal |
| `rung` | `B` = the scan's own poses and depth (the shipped sensing), `P` = ground-truth poses, `NP` = ground-truth poses and noise-free depth (P and NP only with ground-truth masks) |
| `masks` | `gt` = ground-truth instance masks with oracle names, `sam` = the chain's own SAM 3 masks (rung B only) |
| `true_vol_ml` | the true volume of the item in mL |
| arm columns | the volume in mL of the arm (below), EMPTY where the arm is not defined for the row's capture, or cannot be scored (an F7 volume of C4 / C5 that is missing or not finite; a missing carve or plane volume is replaced by the stock volume, as in the scorer) |
| `v_plane`, `v_carve`, `v_stock` | the raw volumes of the row: plane closing with the underside correction, the forced carve, the shipped gate (empty where the row has none) |
| `item_name` | the pipeline's item name (for ground-truth masks the oracle name; for SAM masks the chain's own name, `food` on some rows): information only, NEVER the category |

Arm columns, in the order of the frozen file (definitions: `docs/VOL_DIAL.md` A7 and the worker's reading; machine-readable: `results/voldial/frozen.json`; blend = exp(w ln max(plane, 1) + (1 - w) ln max(other, 1))):

| column | label | role | captures where defined | meaning |
|---|---|---|---|---|
| `C1` | BL/w0.75 | primary | T0 | log V = 0.75 log F(V_plane) + 0.25 log F(V_carve), F(v) = max(v, 1 mL); V_plane = v_plane (plane closing with the underside correction) and V_carve = v_carve (the forced carve) of the same T0 scan, stock knob set |
| `C2` | plane/stock | claim | T0 | plane closing at T0 (the planner's proposal before the owner's decision) |
| `C3` | BL/w0.5 | claim | T0 | the geometric mean of plane closing and the forced carve of the same T0 scan |
| `C4` | BS/on_carve/d8m8/w0.75 | claim | T0 | blend of plane closing (v_plane of the same T0 scan, weight 0.75) with the F7 H_on_carve volume at d = 8 px, m = 8 votes (weight 0.25), the rule pick of round 2b at T0 |
| `C5` | BS/only/d2m1/w0.75 | claim | T0 | blend of plane closing (v_plane of the same T0 scan, weight 0.75) with the F7 H_only volume at d = 2 px, m = 1 vote (weight 0.25), the rule pick of round 2b at T0 |
| `R0` | stock/stock | reference | T0, T2, T6 | the shipped gate (the outcome of the declared procedure of 0.7 at T0), at T0, T2 and T6 |
| `R1` | carve/stock | reference | T0 | the forced carve at T0 (the stock volume where the scan has no forced-carve volume) |
| `RO_plane` | plane/stock | readout | T2, T6 | read-out without a claim: plane closing at T2 and T6 |
| `RO_BL075` | BL/w0.75 | readout | T2, T6 | read-out without a claim: the blend of C1 at T2 and T6 |

Notes: the arm columns of the standard capture (T0) are C1 to C5, R0, R1; at T2 and T6 only R0 and the read-outs RO_plane, RO_BL075 are defined. The scorer's tables drop an item without an F7 volume from ALL arms of its T0 context (loss rule of A7 item 6); this export keeps it (empty C4 / C5 only). SAM-mask rows: `item_id` is the chain's item, `gt_id` the matched ground-truth item; a row named `food` is still its scene's item.
