# Fill-bug check for the SAM 3D real-scan numbers (2026-11-10)

## UPDATE 2026-11-10 (evening): fill_voxels corrected; the "new" numbers and the "+5-8 % high" caveat below are SUPERSEDED
`improve/common.py` now has `fill_voxels` (divs 160/120/100, 2-voxel closing, median volume, pitch capped at min extent / 10) and `voxel_volume` (mean of the filled
voxel count and the count after one 18-connected erosion; a filled surface voxelisation is dilated by about half a voxel, so the raw count is +2-4 % high).
Analytic check (`pipeline/tests/test_fill_voxels.py`: sphere, box, thin slab, sphere with punched holes, sphere with an inverted inner shell): all within 1 % (5/5 pass, .venv python).
Validation on all 356 saved real SAM 3D meshes (base 20, more 96, more30 240; pm+mono; CPU), new fill vs the div-160 fill:
- vs the OLD fill's raw count (what the midterm used): median new/old = 0.968 (p5 0.950, p95 0.973) on the 337 non-hollow meshes. This is NOT within 1 % and should not be:
  the old raw div-160 count is itself +3.3 % dilated (median old / unbiased div-160 = 1.033).
- vs an unbiased div-160 reference (plain trimesh fill at div 160 passed through `voxel_volume`): median new/ref = 1.0008, p5 1.0005, p95 1.0021; 332 of 356 within +-1 % (max 1.0021 among them).
- Hollow/leaky frames: 19 meshes have new/old > 1.3 (5.3-7.1x of the old count; 9.8-13.6x of the unbiased reference), all filled. 5 more (more30: 1 kiwi, sweet potato x4) have new/ref 1.22-1.42 (partial leaks the old fill half-missed); these are the only deviations > 1 % and are intended.
- Verdict: PASS against the +-1 % criterion for non-hollow meshes when the reference is the unbiased div-160 count; FAIL if the reference is the raw old count (reference bias, not a fill bias). Interpreter: pipeline/.venv python; script `scratch real.py` (not in repo).

Re-score of the combine rows with the corrected fill (same item-scans, n = 4 item-scans per set; run with S3D_OLD_CARVE=1 so only the fill differs from the old column).
Outputs: `results/sam3d_real/improvements/fill_fixed/combine_{base,more,more30}/`; the original `results/sam3d_real_improve/combine_*` are unchanged. MAPE % (median APE / bias):

| row | set | old fill (midterm) | corrected fill |
|---|---|---|---|
| a pm/ext median | base | 7.2 (6.2 / +3.8) | 4.8 (4.5 / -0.0) |
| a | more | 6.5 (6.3 / -1.1) | 7.0 (5.9 / -4.2) |
| a | more30 | 5.2 (4.5 / +1.2) | 6.5 (6.5 / -2.2) |
| g pm/ext3 median | base | 4.0 (2.3 / +1.7) | 6.2 (6.4 / -2.0) |
| g | more | 5.6 (5.5 / -1.6) | 7.3 (5.5 / -4.8) |
| g | more30 | 5.6 (6.5 / -1.2) | 7.0 (6.5 / -4.3) |
| pm/raw median | base / more / more30 | 28.4 / 36.7 / 30.3 | 26.1 / 32.9 / 27.6 |
| d, f, h (midterm headline: h 3.9 % at 12 frames, 5.2 % at 30) | all | unchanged | unchanged (fusion.voxelise_mesh uses its own plain .fill() on a 1.5 mm grid and is not touched by this fix) |

The corrected fill lowers every SAM 3D volume by about 3 % (removes the dilation) and, on these 12-frame sets, a/g shift from slightly positive to slightly negative bias (-0.0 to -4.8 %).
The midterm headline rows d/f/h do not change. With n = 4 item-scans the a/g MAPE moves (+-1.5 pt) are within the bootstrap CIs. Not re-run: mono rows beyond pm/raw, rows e/b/c (unchanged code path, only the volume count changes).

## Original analysis (earlier today; its "new" numbers use the superseded high-biased fill)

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
