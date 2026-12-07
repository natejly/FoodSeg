# SAM 3D meshes of the 46 DEV scenes against the fit library (stage 2c, step A; truth-free: meshes and cached solids only)

1101 meshes (`results/s3dfit/stage2/dw_meshes.csv`; `python -m eval.s3f_dwdiag tables`).  Classes: single_wall = inner wall below 5% of the skin area; closed_double = an inner wall and >= 90% of the deep interior read as inside by the library; open_cavity = an inner wall and <= 10% read as inside; other = the rest.

## by class

| class | meshes | share | ratio_lib median | p5 | p95 | share ratio_lib < 0.5 | not watertight (merged) | signed/solid median | inner share of skin median | gap/ext median | gap/p_lib median |
|---|---|---|---|---|---|---|---|---|---|---|---|
| single_wall | 7 | 0.006 | 0.8448 | 0.6778 | 0.8580 | 0.000 | 0 | 0.841 | 0.003 | 0.0053 | 0.425 |
| closed_double | 843 | 0.766 | 0.8870 | 0.7982 | 0.9418 | 0.000 | 22 | 0.122 | 0.479 | 0.0080 | 0.658 |
| open_cavity | 207 | 0.188 | 0.1824 | 0.0600 | 0.3437 | 0.981 | 8 | 0.173 | 0.451 | 0.0103 | 0.873 |
| other | 44 | 0.040 | 0.6595 | 0.3412 | 0.8353 | 0.318 | 6 | 0.647 | 0.233 | 0.0098 | 1.116 |

## by food category and class (counts)

| category | meshes | single_wall | closed_double | open_cavity | other | ratio_lib median |
|---|---|---|---|---|---|---|
| apple | 72 | 0 | 72 | 0 | 0 | 0.943 |
| asparagus | 45 | 0 | 26 | 0 | 19 | 0.805 |
| broccoli | 72 | 0 | 29 | 38 | 5 | 0.287 |
| carrot | 24 | 0 | 24 | 0 | 0 | 0.803 |
| chicken breast | 72 | 0 | 58 | 13 | 1 | 0.837 |
| chicken thighs | 72 | 0 | 41 | 31 | 0 | 0.855 |
| cucumber | 48 | 0 | 37 | 5 | 6 | 0.856 |
| edamame | 24 | 0 | 24 | 0 | 0 | 0.827 |
| green bean | 72 | 0 | 67 | 5 | 0 | 0.832 |
| kiwi | 48 | 7 | 37 | 2 | 2 | 0.930 |
| lemon | 24 | 0 | 24 | 0 | 0 | 0.928 |
| lime | 24 | 0 | 20 | 4 | 0 | 0.928 |
| lobster | 24 | 0 | 7 | 16 | 1 | 0.321 |
| melons | 48 | 0 | 45 | 3 | 0 | 0.905 |
| onion | 48 | 0 | 29 | 17 | 2 | 0.894 |
| peach | 48 | 0 | 48 | 0 | 0 | 0.923 |
| pork chop | 72 | 0 | 63 | 8 | 1 | 0.858 |
| strawberry | 48 | 0 | 35 | 13 | 0 | 0.928 |
| sweet potato | 72 | 0 | 72 | 0 | 0 | 0.894 |
| tomato slice | 72 | 0 | 31 | 36 | 5 | 0.418 |
| yeast bread | 72 | 0 | 54 | 16 | 2 | 0.870 |

## the mechanism (closed double walls: the sign layer of `Shape` leaves a positive layer at the inner wall; open cavities: the flood fill enters the cavity)

* closed_double (843 meshes): ratio_lib median 0.8870; closed-form prediction 1 - 0.75 p A_inner / V median 0.8797; |ratio_lib - prediction| median 0.0084, p95 0.0472, share below 0.02 0.819; share of probe points 0.4 pitch inside the cavity at the inner wall with a positive field 0.5328 (median over meshes), share of probes 0.4 pitch on the material side with a negative field 0.4933
* open_cavity (207 meshes): ratio_lib median 0.1824; trimesh's signed volume over the solid's median 0.1731; |ratio_lib - signed/solid| median 0.0045, p95 0.0173; share of the deep interior read as inside median 0.0030

## the wall gap and the library's pitch (meshes with an inner wall; local units are the mesh's own; mm = at SAM 3D's own pose scale, before the midterm's extent scale)

| class | meshes | gap / longest extent median [p10, p90 over meshes] | gap mm median [p10, p90] | library pitch mm median | gap / library pitch median [p10, p90] | longest extent mm median |
|---|---|---|---|---|---|---|
| closed_double | 843 | 0.0080 [0.0052, 0.0154] | 0.77 [0.38, 1.49] | 1.06 | 0.66 [0.42, 1.42] | 98 |
| open_cavity | 207 | 0.0103 [0.0055, 0.0165] | 0.80 [0.42, 1.53] | 0.93 | 0.87 [0.47, 1.36] | 79 |
| other | 44 | 0.0098 [0.0052, 0.0142] | 1.16 [0.42, 1.61] | 1.04 | 1.12 [0.42, 1.44] | 118 |

## watertight, winding and the quality of the fill-based solid

| class | meshes | not watertight as given | not watertight after the cleaning | winding inconsistent | solid / convex hull median | share solid / hull < 0.5 | share < 0.7 |
|---|---|---|---|---|---|---|---|
| single_wall | 7 | 0 | 0 | 0 | 0.1164 | 1.000 | 1.000 |
| closed_double | 843 | 19 | 22 | 0 | 0.8935 | 0.058 | 0.191 |
| open_cavity | 207 | 8 | 8 | 0 | 0.8079 | 0.029 | 0.295 |
| other | 44 | 6 | 6 | 0 | 0.3108 | 0.773 | 0.955 |

## step C: the candidate input (single-wall surface of the fill-based solid, `eval.s3f_shapein`)

* library volume of the candidate / solid volume (the gate of run 2), 1101 meshes: median 1.0004, min 0.1401, max 1.0954; share within 1 % of 1: 0.983; within 3 %: 0.988; below 0.9: 3 meshes; by class (median): closed_double 1.0004, open_cavity 1.0004, other 1.0058, single_wall 1.0616
* the raw mesh for comparison: ratio_lib median 0.8600, p5 0.1309
* the rescale factor of the construction (solid volume / marching-cubes volume, cube root): median 1.0011, min 1.0002, max 31.8642; all candidate meshes watertight: False
* distance from the candidate surface to the raw mesh's OUTER wall (1101 meshes; exact point-triangle distance, 20 000 area-uniform points): per-mesh median: median over meshes 0.083 mm (p95 over meshes 0.497 mm, max 101.548), in solid pitches 0.1328, in library pitches 0.0740; per-mesh 95th percentile of the distance: median 0.241 mm, p95 over meshes 2.112 mm; SIGNED median (outside = +) over meshes +0.025 mm [p10 +0.006, p90 +0.218]; meshes with a per-mesh median above 0.3 mm: 142 of 1101
* offset against the solid's pitch (the construction that sets the resolution of the cached solid; `fill_voxels` fine pitch = extent / 160, coarse = extent / 48 to 64): solid pitch / extent quartile 1 (0.63 mm): offset median 0.066 mm, share above 0.3 mm 0.00, solid pitch / extent quartile 2 (0.60 mm): offset median 0.066 mm, share above 0.3 mm 0.00, solid pitch / extent quartile 3 (1.86 mm): offset median 0.333 mm, share above 0.3 mm 0.53, solid pitch / extent quartile 4 (1.27 mm): offset median 0.266 mm, share above 0.3 mm 0.44
* cost of building it: marching cubes 0.53 s (median), the library's `Shape` of the candidate 3.19 s, against 7.98 s for the library's `Shape` of the raw mesh (measured with 8 to 12 processes on a loaded machine; the fill-based solid is cached already)

## step C: for which meshes is the candidate (plain construction) not valid?

Rule: uniform rescale factor k <= 1.05 and library volume / solid volume in [0.9, 1.03].  Invalid: 45 of 1101 meshes (0.041); k > 1.05: 42 (median k 1.19, max 31.9); ratio outside the band: 13.  Solid core fraction (F = 1 over filled): 42 meshes below 0.41, and all 42 meshes with k > 1.05 are among them, the other 1059 meshes have at least 0.41.

| category | meshes | invalid | k > K_MAX | ratio outside | core fraction median of the invalid |
|---|---|---|---|---|---|
| asparagus | 45 | 20 | 20 | 0 | 0.22 |
| chicken breast | 72 | 1 | 1 | 0 | 0.10 |
| kiwi | 48 | 9 | 9 | 6 | 0.02 |
| lobster | 24 | 1 | 1 | 0 | 0.34 |
| onion | 48 | 2 | 2 | 0 | 0.33 |
| pork chop | 72 | 2 | 2 | 1 | 0.11 |
| tomato slice | 72 | 4 | 4 | 2 | 0.18 |
| yeast bread | 72 | 6 | 3 | 4 | 0.50 |

Groups (scene, mask source) with at least one invalid mesh: 16 of 92; scenes: 13 of 46; groups left with fewer than 3 valid meshes: 2 (with none: 1): gt/s998003 0 of 12, sam/s998003 1 of 9


## step C: the candidate with `match="auto"` (uniform rescale while k <= 1.05, else the iso-level that gives the solid's volume) on the meshes run again with it

* the 45 meshes that are invalid under the plain construction: auto uses the level branch on 42; library volume / solid volume: median 1.006, min 0.140, within [0.97, 1.03]: 42, outside [0.9, 1.03]: 3; the volume of the surface over the solid's: min 0.993, max 1.001; distance to the raw mesh's outer wall (per-mesh median, mm at SAM scale): median 0.29, max 0.89 (plain: median 1.13, max 101.5); signed median (outside +) +0.25 mm
* 30 meshes that are valid under the plain construction (a sample): auto uses the rescale branch on 30; the ratio and the distance equal the plain construction's: max |ratio difference| 0.0e+00, max |offset difference| 0.0e+00 mm
* meshes that stay outside [0.9, 1.03] under auto: gt__s998076__i1__f000017__pm.npz (yeast bread, ratio 0.14, core fraction 0.79), gt__s998076__i1__f000019__pm.npz (yeast bread, ratio 0.15, core fraction 0.78), sam__s998076__i1__f000017__pm.npz (yeast bread, ratio 0.20, core fraction 0.79)

