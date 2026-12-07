# Scene-style parameters of the 21 older development plates

`D_plates.csv`: one row per plate scene of set D (the 21 plate scenes among the 40 first development scenes, ids s901xxx and s902xxx), with the generator's own scene parameters read from each scene's `spec.json`: scene style (home or cafeteria), plate outline, hard key light and its window-frame pattern, hand shadow, glass-pane rig, table surface, board / tray / placemat, number of table objects, second dish.

Written once on 2026-12-07 by `pipeline/tools/writeup_dataset_scenestyle.py` from a local copy of the 40 specification files (the copy is outside the repository; the specification files of the other plate sets are on the university cluster and were not copied, so no other set has realised shares). The file holds scene parameters only: no mesh, no ground truth, no render. It is the source of Table 10.10 of `docs/writeup/DATASET.md` (written by `pipeline/tools/writeup_dataset_stats.py`).
