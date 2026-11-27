# Fill-bug check for the SAM 3D real-scan numbers (2026-11-10)

Question: did the real-scan sprint use trimesh `.fill()`, which leaves SAM 3D meshes hollow on MF3D (volume 3-6x too low)?
Yes. `improve/common.py::local_volume` (used by every row except f) called `m.voxelized(extent/160).fill()`, as did
`analyze_real.py`, `plane_clip.py` and `fusion.voxelise_mesh` (1.5 mm grid, row d/h). The harness was then switched to `fill_voxels`.

## Result: the real-scan numbers do not change materially, and the bug is not the cause of the 45-100% spread
Re-scored all 356 saved SAM 3D meshes (pm+mono; base, more, more30; CPU only) with old vs new volume.
- Hollow frames are rare here: only 10 of the 148 pm frames (about 7% of all frames) have new/old > 1.3 (max 9.4x), none in `base`.
  The big outliers sit in more/more30 sweet-potato and one kiwi view. They lengthen the spread tails but barely move medians.
- Raw (pose-scale) pm volume spread, old -> new (per item, mL): more sweet potato 125 -> 66 % (212836), 121 -> 50 % (213105);
  more30 sweet potato 145 -> 119 %, 112 -> 47 %; more30 kiwi 213105 103 -> 53 %. Kiwi/other base spreads unchanged (7-41 %).
  So a part of the spread (the hollow outliers) was this bug, but the rest (e.g. 41 % base sweet potato, 119 % more30 212836
  sweet potato, 50 % kiwi 212836) is real pose/scale variation.
- Base-set per-frame raw volume (pm): kiwi 124-143 -> 131-150 mL, sweet potato 209-328 -> 225-354 mL (+5-8 %, none hollow).

## Caveat: the new fill_voxels is biased high by about 5-8 % on these meshes
Not a leak effect. `fill_voxels` closes the shell by 2 voxels, and at the median resolution (div 64) that adds volume. Against the old
div-160 fill on non-leaky frames, closed-fill volume vs div is: 40 +10..17 %, 64 +5..8 %, 100 +2..3 %, 160 0, 240 -1..-2 %.
Every new number below is therefore about +5-8 % too high on convex foods (kiwi 5 %, sweet potato 8 %), which is why a/g got worse.
Old div-160 volumes were right for the 93 % non-hollow frames. Suggested fix, not applied: use finer divs (e.g. 160/120/100) in `fill_voxels`, so the median still rejects
leaks but the closing bias is under 2 %.

## Main-table rows, signed % error (kiwi 213105 / sweet potato 213105 / kiwi 212836 / sweet potato 212836), MAPE, spread
Row d, f, h unchanged (d changes <= 0.2 pt after replacing the `.fill()` in `voxelise_mesh` with close+fill_holes, run with the old carve rule S3D_OLD_CARVE=1 to isolate the fill).
Rows below are old -> new (new includes the +5-8 % closing bias):

| row / set | old errors | old MAPE | old spread | new errors | new MAPE | new spread |
|---|---|---|---|---|---|---|
| a base | -7/+6/+11/+5 | 7.2 | 10 | -2/+14/+17/+13 | 11.5 | 10 |
| a more | -11/+2/+9/-4 | 6.5 | 69 | -7/+11/+14/+6 | 9.4 | 36 |
| a more30 | -8/0/+12/+1 | 5.2 | 88 | -3/+9/+17/+11 | 10.0 | 52 |
| g base | 0/-4/+11/0 | 4.0 | 3 | +5/+4/+17/+8 | 8.3 | 4 |
| g more | -2/-10/+8/-3 | 5.6 | 56 | +3/-2/+14/+6 | 6.2 | 16 |
| g more30 | -1/-8/+9/-5 | 5.6 | 77 | +5/+1/+15/+4 | 6.2 | 34 |
| d base / more / more30 | MAPE 8.8 / 4.1 / 5.7 | | | 8.8 / 4.1 / 5.8 | | |
| h base / more / more30 | MAPE 6.5 / 3.9 / 5.2 | | | 6.5 / 3.9 / 5.2 | | |
| pm/raw base / more / more30 | MAPE 28.4 / 36.7 / 30.3 | | | 34.6 / 40.5 / 35.9 | | |

## What this means for the midterm
- Headline rows d, f, h (3.9 % MAPE at 12 fr, 5.2 % at 30 fr) and the recommendation to use extent matching vs raw scale are unaffected.
- Rows a and g: the old values stand to within the hollow-frame effect (medians barely move); the "new" values above are a
  +5-8 % artifact of the coarse closing, so do NOT swap them into the thesis until `fill_voxels` uses finer divs and the table is regenerated.
- Replace the "45-100 % per-view spread" wording: about half of the spread tails come from hollow-fill outliers (spread drops
  to 35-120 % raw, 36-52 % after extent scaling for a), the remainder is real. Only rows with spread (a, g, mono) are affected.
- Not checked: the cluster data (local mirror holds all three datasets, so no ssh was needed); mono rows, e/b/c.
Scratch scripts: scratchpad `fillfix/` (run_fix.py, perframe.py). Original combine_* results are untouched (restored from backup).
