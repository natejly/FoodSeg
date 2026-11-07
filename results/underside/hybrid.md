# Hybrid shape completion (LiDAR top + SAM 3D underside)

Code: `pipeline/eval/hybrid_shape.py` (run `PYTHONPATH=. pipeline/.venv/bin/python pipeline/eval/hybrid_shape.py`; `... hybrid_shape.py test` runs the synthetic-sphere assert: hybrid 65.5 mL vs sphere 65.5 mL, fill-down 82.1 mL). Figures: `results/underside/hybrid/section_*.png`; raw numbers: `results/underside/hybrid/rows.json`.

## Method
Table-plane frame, 1 mm XY raster. LiDAR top = first hit from above on the labelled TSDF mesh crop (label crop as in `underside_eval.load_real`); SAM top/bottom = first hit from above / below on the aligned SAM 3D mesh (`results/sam3d_real/*__aligned_pm.ply`, pointmap scale + rigid ICP, resting on the table). Per cell: top = LiDAR top where observed, else SAM top (else interpolated); bottom = max(SAM bottom, 0); volume = sum of max(top - bottom, 0) x 1 mm^2. Footprint = LiDAR footprint (holes filled) union SAM footprint. LiDAR-only cells (no SAM) get bottom = 0 (fill-down); SAM-only cells use SAM top and bottom, so a SAM mesh that is too large adds area. Variants: (a) pointmap scale; (b) extent-scaled (mesh scaled about its centroid by the `ext_scale_rel` stored in `rows.json`, then re-rested on the table; ICP not re-run); (c) underside-only: LiDAR envelope minus sum max(SAM bottom, 0) under the LiDAR footprint (SAM never adds area). The raster envelope differs slightly from the prism envelope (e.g. SP 212836 304 vs 287) because it takes the highest surface per cell. Table below uses the prior-table envelope; hybrids use the raster top. Median over frames.

## Comparison (mL, % error vs truth; kiwi 90 mL, sweet potato 252 mL)
| item / scan | envelope | env/1.28 | ellipsoid_clip | SAM 3D whole (ext) | hybrid (a) pm | hybrid (b) ext | (c) underside-only (a) | (c) underside-only (b) | truth |
|---|---|---|---|---|---|---|---|---|---|
| kiwi 213105 | 104 (+16%) | 81 (-10%) | 89 (-1%) | 84 (-7%) | 99 (+10%) | 86 (-4%) | 83 (-8%) | 84 (-6%) | 90 |
| kiwi 212836 | 121 (+34%) | 95 (+5%) | 94 (+4%) | 101 (+12%) | 119 (+33%) | 107 (+19%) | 106 (+18%) | 104 (+16%) | 90 |
| sweet potato 213105 | 271 (+8%) | 212 (-16%) | 225 (-11%) | 266 (+6%) | 257 (+2%) | 267 (+6%) | 235 (-7%) | 236 (-6%) | 252 |
| sweet potato 212836 | 287 (+14%) | 224 (-11%) | 254 (+1%) | 265 (+5%) | 287 (+14%) | 280 (+11%) | 263 (+4%) | 260 (+3%) | 252 |
| **mean abs error** | **17.9%** | **10.4%** | **4.3%** | **7.4%** | **14.5%** | **9.9%** | **9.3%** | **8.0%** | |

## Per frame (raster envelope, hybrid and sensitivity to SAM shifted -2 / +2 mm in z)

| item / scan | frame | env (raster) | hyb (a) | hyb (b) | (c) a | (c) b | hyb(a) dz-2/+2 | hyb(b) dz-2/+2 | SAM-only cells a/b % |
|---|---|---|---|---|---|---|---|---|---|
| sweet potato 213105 | 000009 | 276 | 255 | 282 | 238 | 241 | 266 / 244 | 292 / 270 | 17 / 28 |
| sweet potato 213105 | 000020 | 276 | 259 | 252 | 232 | 231 | 269 / 247 | 262 / 240 | 22 / 19 |
| kiwi 213105 | 000000 | 105 | 97 | 86 | 83 | 86 | 102 / 91 | 90 / 81 | 19 / 1 |
| kiwi 213105 | 000019 | 105 | 101 | 87 | 82 | 83 | 106 / 95 | 92 / 82 | 25 / 8 |
| kiwi 212836 | 000184 | 124 | 129 | 120 | 111 | 110 | 134 / 124 | 125 / 115 | 27 / 19 |
| kiwi 212836 | 000213 | 124 | 118 | 107 | 106 | 104 | 123 / 113 | 112 / 102 | 19 / 6 |
| kiwi 212836 | 000246 | 124 | 119 | 107 | 106 | 104 | 124 / 114 | 112 / 102 | 20 / 6 |
| sweet potato 212836 | 000022 | 304 | 269 | 301 | 260 | 264 | 279 / 258 | 311 / 290 | 12 / 27 |
| sweet potato 212836 | 000210 | 304 | 287 | 268 | 263 | 259 | 297 / 276 | 278 / 257 | 20 / 10 |
| sweet potato 212836 | 000252 | 304 | 311 | 280 | 264 | 260 | 321 / 300 | 290 / 268 | 28 / 17 |

## Frame spread and +-2 mm sensitivity (median volume; delta for SAM shifted -2 / +2 mm)

```
hybrid_a kiwi 213105 med 99 spread 4.2% dz -2/+2: +5.1/-5.5
hybrid_a kiwi 212836 med 119 spread 9.4% dz -2/+2: +5.0/-5.4
hybrid_a sweet potato 213105 med 257 spread 1.4% dz -2/+2: +10.5/-11.5
hybrid_a sweet potato 212836 med 287 spread 14.7% dz -2/+2: +10.2/-11.1
hybrid_b kiwi 213105 med 86 spread 1.4% dz -2/+2: +4.6/-4.9
hybrid_b kiwi 212836 med 107 spread 12.5% dz -2/+2: +4.9/-5.3
hybrid_b sweet potato 213105 med 267 spread 11.2% dz -2/+2: +10.5/-11.6
hybrid_b sweet potato 212836 med 280 spread 11.9% dz -2/+2: +10.1/-11.1
underside_only_a kiwi 213105 med 83 spread 1.0% dz -2/+2: +5.1/-5.5
underside_only_a kiwi 212836 med 106 spread 4.8% dz -2/+2: +5.0/-5.4
underside_only_a sweet potato 213105 med 235 spread 2.8% dz -2/+2: +10.5/-11.5
underside_only_a sweet potato 212836 med 263 spread 1.4% dz -2/+2: +10.2/-11.1
underside_only_b kiwi 213105 med 84 spread 2.9% dz -2/+2: +4.6/-4.9
underside_only_b kiwi 212836 med 104 spread 5.6% dz -2/+2: +4.9/-5.3
underside_only_b sweet potato 213105 med 236 spread 4.3% dz -2/+2: +10.5/-11.6
underside_only_b sweet potato 212836 med 260 spread 1.7% dz -2/+2: +10.1/-11.1
```

A 2 mm z shift changes volume by about 5 mL (kiwi, 5%) and 11 mL (sweet potato, 4%), the same order as the signal being recovered.

## Interpretation
- Hybrid (a) at pointmap scale is no better than the plain envelope on average (14.6% vs 17.9% mean abs error): SAM 3D pm meshes are 5-15% too large, so the union footprint adds SAM-only cells (12-28% of cells) and SAM top exceeds LiDAR top in places. Hybrid (b) extent-scaled is better (9.9%) but the footprint-union still adds area.
- Underside-only (c), which uses SAM only for what LiDAR cannot see, is the most stable (8.0-9.2%): kiwi 213105 -6%, SP 212836 +3%, SP 213105 -6%, but kiwi 212836 stays +16% (its LiDAR top is already about 34% above truth in the envelope, 5.3 cm tall vs about 4.6 cm of mesh).
- None beats `ellipsoid_clip` (4.3% mean abs error) on these four items; (c) beats env/1.28 only marginally (8.0 vs 10.4%). The SAM undercut wedge removed is real (see sections) but small relative to the LiDAR overestimate in the kiwi 212836 scan, which is TSDF fattening on top, not underside.

## Caveats
- 4 items, 2 scans: differences of a few percent are within noise; truth is 90 mL (kiwi) and 252 mL (SP at 1.07 g/mL), each with maybe 5% uncertainty.
- Result depends on SAM 3D scale: pm vs extent-scaled changes hybrid by 5-15%; the extent scale uses LiDAR height/length, so (b) is not independent of the LiDAR it completes.
- Alignment sensitivity: +-2 mm z shift = +-5 mL kiwi, +-11 mL SP. ICP aligns to the visible top only, so underside placement is the least constrained.
- Extent-scaled meshes were rebuilt by rescaling about the centroid without rerunning ICP, so (b) whole-mesh values differ slightly from the stored ext_ml.
- Frame spread up to 15% for the hybrid (a/b); the median of 2-3 frames is used.
