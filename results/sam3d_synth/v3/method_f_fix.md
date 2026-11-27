# Method f (visual hull x height map) on multi-item plates: cause and fix

Set: the 110 of 111 v3 val+test items that have the old fusion rows (`sam3d_bias.rows.json`). Rows: `method_f_fix/rows.json`; figures `method_f_fix/fig_s0002{40,57,63,71}.png` (3-5 item scenes). Nothing tuned on val/test; both new rules are fixed rules (1 cm depth margin, 4 mm fill). Nothing committed; no foodscan or mf3d_* file touched.
Code: `pipeline/eval/sam3d_real/improve/fusion.py` (`view_carve`, `other_items_occ`; env `S3D_OLD_CARVE=1` restores the old rule), `pipeline/eval/method_f_fix_eval.py`, `method_f_fix_report.py`, test `pipeline/tests/test_view_carve.py`. Cluster: private tree `$PROJ/mfix` (outputs `mfix/out3`, `mfix/out4`, `mfix/real_{old,new}`).

## Cause (confirmed, with a second cause found)

1. The old rule skips every voxel that projects onto another food item's pixel ("unknown"). In the figures (old hull coloured by GT / why it survives) the bulk of the hull outside the GT item is orange: voxels that were seen on other food in some view. Median per item: outside-GT hull volume 186 mL, of which 165 mL was seen on another item's pixels, 0 mL never observed, 2 mL silhouette-consistent only. Background/table pixels were already carved correctly.
2. Fix A, depth rule: a voxel on another item's pixel and more than 1 cm in front of that pixel's observed (LiDAR) depth is free space and is carved. This removes about 40 % of the excess (hull/GT 4.41 -> 2.95) but not the rest: voxels behind or inside a neighbour cannot be carved from that neighbour's pixels, and a tiny item's grid (item points + 3 cm) is mostly filled by neighbours.
3. Fix B, other-item exclusion: voxels under the observed LiDAR top of any other item (`h <= top_other(u,v)`, only cells with other-item points, fill 4 mm; labels from the lift, not GT) are occupied by that item and removed from this item's hull. Hull inside a neighbour's GT: median 83 -> 66 (A) -> 1.6 mL (A+B). Hull/GT 4.41 -> 1.27.

## Synth v3 results (f, h vs GT solid; median APE % / median signed %)


| group | n | f old (APE / signed) | f depth | f depth+excl | h old | h depth | h depth+excl | hull/GT old | depth | depth+excl | d (unchanged) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 110 | 244.5 / +244.5 | 119.0 / +119.0 | 34.2 / -11.0 | 94.2 / +94.2 | 48.0 / +38.9 | 38.7 / -24.4 | 4.41 | 2.95 | 1.27 | 50.3 / -37.8 |
| rigid | 38 | 577.7 / +577.7 | 276.4 / +276.4 | 44.3 / -4.5 | 303.0 / +303.0 | 162.4 / +162.4 | 41.8 / -3.4 | 7.29 | 3.98 | 1.05 | 31.9 / -8.6 |
| soft | 72 | 160.2 / +160.2 | 72.7 / +72.7 | 30.9 / -14.7 | 60.1 / +60.1 | 33.6 / +16.5 | 38.1 / -31.2 | 3.75 | 2.53 | 1.37 | 56.2 / -42.6 |
| stacked | 51 | 252.2 / +252.2 | 134.4 / +134.4 | 51.1 / -40.7 | 108.3 / +108.3 | 52.0 / +46.3 | 55.2 / -50.5 | 4.42 | 2.99 | 0.84 | 56.9 / -56.9 |
| isolated | 59 | 185.2 / +185.2 | 96.5 / +96.5 | 17.5 / +4.8 | 78.2 / +78.2 | 34.4 / +34.4 | 26.3 / -7.8 | 3.55 | 2.68 | 1.46 | 41.7 / -14.6 |
| rigid isolated | 22 | 561.6 / +561.6 | 276.4 / +276.4 | 23.2 / +13.5 | 303.0 / +303.0 | 162.4 / +162.4 | 26.2 / +19.0 | 7.17 | 3.81 | 1.27 | 23.6 / +12.5 |
| rigid stacked | 16 | 661.9 / +661.9 | 329.6 / +329.6 | 75.3 / -53.4 | 293.8 / +293.8 | 136.5 / +136.5 | 58.6 / -48.6 | 9.06 | 4.60 | 0.52 | 50.3 / -50.3 |
| soft isolated | 37 | 80.9 / +80.9 | 61.9 / +61.9 | 13.6 / -0.4 | 31.6 / +25.9 | 29.9 / +11.2 | 27.1 / -19.7 | 2.98 | 2.44 | 1.71 | 49.8 / -29.2 |
| soft stacked | 35 | 187.0 / +187.0 | 90.6 / +90.6 | 40.7 / -39.7 | 67.4 / +67.4 | 41.3 / +27.2 | 52.4 / -50.5 | 3.97 | 2.60 | 0.97 | 58.4 / -58.4 |
| n_food>=3 | 73 | 344.4 / +344.4 | 178.4 / +178.4 | 40.2 / -27.8 | 148.2 / +148.2 | 68.2 / +68.2 | 45.3 / -30.8 | 5.83 | 3.39 | 1.01 | 50.2 / -37.9 |
| n_food<=2 | 37 | 39.8 / +37.6 | 25.4 / +21.9 | 17.6 / -0.7 | 30.2 / +0.7 | 25.4 / -1.0 | 32.8 / -19.7 | 2.27 | 2.14 | 1.68 | 54.2 / -37.8 |

Total bias (sum/sum-1): f old +136.8, f depth +88.2, f depth+excl -9.0, h old +51.3, h depth +27.0, h depth+excl -21.6.

| hull volume by GT/why (median per item, mL) | old | depth | depth+excl |
|---|---|---|---|
| inside GT item (+3 mm) | 99.0 | 93.7 | 61.3 |
| outside, inside a neighbour's GT | 83.4 | 66.1 | 1.6 |
| outside, free space/table | 103.2 | 30.5 | 7.3 |
| outside & seen on another item's pixel in some view | 165.0 | 83.0 | 5.7 |
| outside & never seen in any valid view | 0.0 | 0.0 | 0.0 |
| outside & only silhouette-consistent (never on other food) | 2.0 | 2.0 | 2.0 |
| GT lost by carving (mL) | 14.3 | 16.5 | 34.9 |
| GT occupancy approx / gt_ml (sanity) | 1.40 | | |

h = mean(d, f); d (SDF fusion of SAM 3D meshes) is untouched, so what is left of h's error is mostly d's own -38 % bias. "depth" = Fix A only, "depth+excl" = A+B (the shipped rule).

Reading:
- All items: f +244 % -> +119 % (A) -> -11 % signed / 34 APE (A+B); h +94 -> -24 signed / 38.7 APE. Total bias f +137 % -> -9 %.
- Isolated: f APE 185 -> 17.5 (+4.8 signed). Rigid isolated f 562 -> 23. Plates with >=3 items: 344 -> 40.
- Stacked is still the weak case (f APE 51, -41 % signed; rigid stacked -53 %): Fix B excludes the volume under any neighbour's top surface, which also removes the hidden part of an item that sits underneath another (GT lost to carving: median 14 -> 35 mL). h on stacked: APE 55 (was 108), but signed -50 %. A fix would need the stacking order, not done here.
- f now underestimates (-11 %) where it overestimated by 3x; the hull/GT median is 1.27 but the exclusion also clips GT. h is now negative because d is.
- The hull occupancy of the GT used for the breakdown is approximate (3 mm cells; occupancy/gt_ml = 1.40 median), so the mL columns are for ranking causes, not exact volumes. The f/h error columns use gt_ml directly.
- Reproduction check: the old-rule f recomputed here equals the stored f_ml for every item (max rel diff 0).

## Real scans (2 scans, 4 items, `combine.py base`, same frames)

| rule | f MAPE / median APE / bias | h MAPE / median APE / bias | per-item f err % (213105 kiwi, sweet potato, 212836 kiwi, sweet potato) |
|---|---|---|---|
| old (reproduces stored combine_base) | 5.0 / 5.4 / +5.0 | 6.5 / 5.1 / +6.5 | +7.8, +6.0, +4.8, +1.6 |
| depth only | identical to old | identical | |
| depth + other-item exclusion (shipped) | 1.5 / 1.7 / +1.5 | 4.8 / 3.9 / +4.8 | +2.3, +2.7, +1.0, +0.1 |

No regression: f improves 5.0 -> 1.5 MAPE and h 6.5 -> 4.8 MAPE (median APE 5.1 -> 3.9; the "3.9" quoted for h is its median APE; MAPE was 6.5). The depth-only rule leaves the 2-item real scans unchanged, as expected (each kiwi/sweet potato pair barely overlaps in view). a and d are untouched.

## Caveats
- Only two real scans, two items each: the real check is that f/h do not regress, not that multi-item plates work in reality.
- The 1 cm depth margin is the LiDAR noise scale, the 4 mm fill is below the item gap; neither was swept.
- Per-item amodal masks (idea 3) not used: the other-item exclusion already covers the occlusion case without them.
- 1 of 111 items has no old fusion row and is absent from the comparison.
