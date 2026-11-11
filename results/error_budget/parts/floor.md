# floor: measurement-floor audit (how exact is the GT, how faithful is the scan simulation)

Scope: diagnosis only, no pipeline file touched. APE = 100|est/gt-1|. Outputs: `results/error_budget/floor/` (CSV/JSON/summary txt), code `pipeline/eval/errbudget_floor_*.py`
(copies in `floor/code/`), sbatch in `floor/sbatch/`. Cluster copy `$PROJ/resume_diag/floor/`, code in `$PROJ/resume_diag/pipeline/eval/`.
Jobs: default A orbit on all 299 MF3D scans 32864592; mesh audit 32864675 (first try 32864591 failed, no openpyxl; 32864668 cancelled, wrong PYTHONPATH);
analytic + noise-free render floor 32864676; MF3D 28-object render floor 32865343 (32864702/32864964 aborted: texture handling, fixed); depth statistics 32866060; NV-3D mesh audit 32866536.
Local only (1 core): `errbudget_floor_{nv3d,synth,specs_report,depthstats(real)}`.

Reproduction first: my default run (`--volume auto`, run_meal defaults, GT masks, oracle name; `floor/defA_all.csv`) vs the headline run `resume_gate/out/off`:
**125/125 identical volumes (max diff 0 mL)**; headline recomputed 4.07 % median APE / +0.66 signed (n=125), held-out 4.86 % / +0.96 (n=63).
A re-render of 28 objects at sigma 2 mm + pipeline reproduces the existing default run to max 0.30 pp (scan RNG is seeded per object).

## Key findings (read this first)

1. **GT volume is exact where it is scored**: MF3D watertight sheet == mesh volume (median 0.002 %), no inside-out meshes, no inner shells/cavities (max 0.02 % of volume), units right (0/290 meshes loaded as mm; extents 4-31 cm).
   NV-3D 99 closed meshes: tetra volume == ref to 1e-6, 0 inside-out, 0 non-manifold. Synth v3/v4: gt.json volume == closed scene mesh for 1253/1256 on-container items (the 3 exceptions, 3.3-6.3 %, are v3 open NV-3D cucumber pieces); MPM volume change median -0.004 %, p90 |.| 0.14 %.
   => GT numeric noise is far below 5 % everywhere the headline is computed. **Exceptions that matter**: (a) the 165 MF3D sheet-only objects (below), (b) 6 NV-3D open meshes (GT = convex hull, overstated), (c) the *definition* of volume for hidden/porous synth items.
2. **The 4.1 % MF3D headline sits on a biased 43 % subset.** Only 125/290 non-bowl objects are watertight. The other 165 score **6.13 % median APE vs sheet (+4.99 % signed, mean 23.7 %)** vs 4.19 % for the 125 (diff +1.94 pp, bootstrap 95 % CI [+0.10, +4.15]).
   The subset misses 29 categories entirely (rice, pasta, sandwich, fries, pudding, lasagna, taco, french toast, rib, shrimp ...) and under-represents piles (12 % vs 18 % of non-bowl) which score 12.6 % (sheet-only) vs 5.3 % (watertight); solid 11.2 vs 6.4 %.
   Most of the gap is sheet error, not the pipeline: where a bias-corrected voxel fill of the mesh agrees with the sheet within 10 % (123/165), the median APE is **4.39 %** (+2.5 signed), the same as the watertight set; the 23/165 (14 %) objects where mesh and sheet disagree by > 20 % have median APE 51 % (the pipeline measures the mesh, so the sheet or the mesh is wrong).
3. **The sheet itself is wrong for ~3 % of objects (checkable) and probably 5-8 % of the sheet-only ones.** Of 126 watertight objects, 4 have sheet != mesh by 12-120 %: Crab cake_1 (sheet 37.33, mesh 32.91) and Crab cake_2 (sheet 28.69, mesh 37.33 = Crab cake_1's sheet value: sheet values shifted between instances), Sausages_2 (68.4 vs 53.2), Waffle_2 (50.9 vs 112.2; voxel fill 116 and the pipeline 119 side with the mesh). So 3.2 % (1-8 % Wilson) of sheet volumes are mislabeled; among the sheet-only objects 14 % show > 20 % voxel/sheet mismatch vs 6 % in the watertight group, an excess of about 8 % (~13 objects) of wrong or plate-contaminated sheet volumes. The headline is immune (scored vs mesh); any score on sheet-only objects is not.
4. **The default is not method-unbiased: it is calibrated to the simulator's shapes.** On exactly known analytic shapes (18 sphere/cylinder/box/torus, 18-1600 mL, sigma 2 mm render, shipped path) the default has median **-5.4 % signed / 5.4 % APE (p90 11.0, max 13.2)**, worst for small/flat objects (<60 mL -11.4 %, 60-300 mL -5.7 %, >300 mL -3.0 %). On 28 MF3D objects the same path gives +4.4 % APE (-2.4 signed). The 0.7 mm shell correction fitted on MF3D removes about +5 % of non-carvable overcount of real food shapes and over-corrects convex shapes. The raw carve (shell off) at the shipped margin is +0.2 % on analytic shapes (APE 1.1) and +4.7 % on MF3D objects: the MF3D bias is shape complexity, not discretisation. So 4.1 % is a compensating-error equilibrium on MF3D shapes at sigma 2 mm, not a floor-verified accuracy.
5. **MF3D / NV-3D clean sims are optimistic vs real iPad data; the synth sensor model is faithful.** Per-ray sigma_hat: real iPad median 5.1 mm (2.7-6.5), MF3D and NV-3D renders 2.01 mm, synth v3/v4 5.2/5.6 mm. Real depth error is spatially correlated (lag-1 autocorr 0.97 vs 0.05 in MF3D/NV-3D renders), has a per-frame offset SD of 3.4 mm (renders 0.03 mm) and a per-frame table tilt of 1.0 deg (renders 0.01 deg): ARKit drift + depth bias, absent in the clean sims, present in synth (2.2-2.5 mm, 0.9-1.0 deg). Volume cost of that (existing runs): NV-3D clean -> drifted 4.4 -> 12.9 % median APE (+8.5 pp, bias -3.3 -> -7.9); MF3D with real-calibrated drift +1.5 pp (older config, `runs/drift_v1`), inferred +4.7 pp for the current default (below).
6. **NV-3D "volume" GT is mass-derived**: the rendered scene is the scaled mesh, so the APE is exactly consistent with the rendered geometry whatever the density, but the object *sizes* are set by m / rho_synth where rho_synth is the table value for only 2/105 items, a fuzzy substring match for 52 and the **0.8 g/mL default for 51 (49 %)** (steak, meatloaf, ribs, lamb, pork feet, hamburger: material density 1.0-1.1). Pipeline USDA material density vs the table: median |dev| 31 %, p90 50 %, i.e. true food volumes are uncertain by ~ +-31 % (+-9 % linear size, p90 +-13 %). Effect on the APE claim if every mesh were resized to mass/rho_material: median 4.39 -> 4.82 % (+0.4 pp, bias-vs-size model, a model not a rerun). The 6 open meshes (6 %) have GT = convex hull: the measurable ones (chicken breast, pork feet) are 0.78x/0.67x of ref, matching the pipeline's -24 %.
7. **Synth GT is numerically exact but definitionally loose**: 40-47 % of items have GT envelope/volume > 1.5 (90th percentile 5.4x; leaves 14x), only ~52-58 % of an item's surface is visible, and the existing "GT ideal height map" reference itself scores 12.8 % median APE (`results/sam3d_synth/v3/tables_v3.md`, 116 items). A visible-surface estimator cannot reach 5 % here regardless of GT precision.

## A. MF3D

### A1. Watertight vs sheet-only (default shipped config, A orbit, all 299 scans; `floor/defA_all.csv`, `floor/mf3d_objects.json`, `floor/mf3d_summary.txt`)

| set | n | median APE % (vs mesh for W, sheet for N) | median signed % | mean APE % | p90 % | frac APE > 5 % |
|---|---|---|---|---|---|---|
| watertight non-bowl (headline set; sheet == mesh) | 125 | 4.07 vs mesh (4.19 vs sheet) | +0.66 | 9.4 (10.9) | 30.5 | 0.42 |
| held-out categories (odd categories of the 72) | 63 | 4.86 | +0.96 | 9.1 | | |
| non-watertight non-bowl, sheet volume | 165 | **6.13** | **+4.99** | 23.7 | 46.8 | 0.54 |
| all non-bowl | 290 | 4.89 | +2.57 | 18.2 | 38.2 | 0.49 |
| non-watertight, voxel-fill agrees with sheet within 10 % | 123 | 4.39 | +2.50 | | | |
| non-watertight, mesh/sheet disagree > 20 % | 23 | 51.4 | +51.4 | | | |
| bowls (X, mesh includes the bowl), est/sheet | 9 | 0.97-1.40, median 1.27 | | | | |

Carve was used for all 290 (sigma_hat 2.01 mm everywhere). Composition (medians, W vs N): volume 117 vs 154 mL, flatness 0.42 vs 0.37, volume/hull 0.78 vs 0.73, density 0.86 vs 0.80; 72 vs 87 categories, 58 shared (APE 3.9 % vs 4.9 % within shared categories, n 84/87).
By food kind (`density_table.infer_kind`), W vs N: pieces 55/68 objects 4.3 / 5.7 %; single 21/21 2.4 / 4.2; pile 15/36 5.3 / 12.6; solid 25/22 6.4 / 11.2; puree 8/16 1.9 / 2.4. Category-only-in-N (29): applesauce, asparagus, bell pepper, biscuits, cabbage, cereal bars, chicken thighs, corn dog, crab, cucumber, edamame, frankfurter sandwich, french fry, french toast, fried egg, green beans, hashbrown, lasagna, nutrition bars, pasta, PBJ, pork rib, pudding, quesadilla, rice, sandwich, shrimp, taco, tortilla chips.
Why N is worse: (i) mislabeled/contaminated sheet volumes (above), (ii) more piles/solids (hard shapes), (iii) multi-component meshes (N 86/165 score 7.05 %; W 31/125 4.95 % vs single-component 3.94 %). Mesh defects of N: 143/165 have boundary edges (median 39 open edges, p90 555), 38/165 non-manifold edges, 35/165 duplicate faces, 0 inconsistent winding; trimesh hole filling closes none (my repair call may have failed, so unverified).

### A2. Mesh quality that changes the GT volume

| issue | W (125 non-bowl watertight) | N (165) |
|---|---|---|
| sheet != mesh by > 2 % | **4 (3.2 %)**, 12-120 % | not checkable |
| inner shells / negative-volume components | 0 (max 0.02 % of volume) | 1 (> 0.5 %) |
| signed volume < 0 (inside-out) | 0 | 1 |
| duplicate faces / inconsistent winding | 0 / 0 | 35 / 0 |
| zero-area faces (harmless) | 52 | |
| multi-component | 31 | 86 |
| bias-corrected voxel outer fill vs GT: > 5 / 10 / 20 / 30 % | 25 / 14 / 6 / 2 % (voxel noise floor, pitch max extent/120, fill/mesh = 1.086) | 41 / 25 / 14 / 10 % |
| base-plate-like bottom slab (area > 1.8x next 5-15 mm slices) | | 4 flagged (biscuits 1-3, salmon grill 3), unverified by eye |
| implied density (sheet weight / volume) < 0.3 or > 1.5 g/mL | 3.8 % / 2.8 % of 290 | |

So the fraction of objects where the GT volume and an outer-hull volume disagree by > 2 % is 3.2 % in W (all sheet labels, mesh exact) and 25-41 % for N at the voxel level (excess over the W voxel noise ~ +11 pp at 10 %, +8 pp at 20 %). The 9 X(bowl) meshes include the bowl (hull 500-790 mL vs sheet 219-526); A default est/sheet 0.97-1.40 (median 1.27); excluded from every headline.

### A3. Is the render faithful? What does perfect integration cost? (`floor/render/`, `floor/render_mf3d/`, `render_ci.txt`)
Analytic meshes (exact tessellated volume; 18 shapes: sphere r 2-7 cm, cylinder 6 (r,h), box 5, torus 4) and 28 MF3D watertight objects (20-2292 mL, quantiles of the 125) rendered with `mf3d_to_scan.render_scan` at depth noise 0 / 1 / 2 mm (same trajectory), pipeline = run_meal (GT masks, oracle name, poses=arkit). `raw X` = forced carve with fixed margin X mm and shell correction off.

Median signed / APE (%), per set and noise:

| config | analytic s0 | analytic s1 | analytic s2 | MF3D-28 s0 | MF3D-28 s1 | MF3D-28 s2 |
|---|---|---|---|---|---|---|
| shipped path (auto, shell 0.7) | carve gated off (sigma_hat < 0.3 mm), plane: -12.4 / 12.4 | -5.4 / 5.4 | **-5.4 / 5.4** (p90 11.0, max 13.2) | gated off: -4.8 / 7.5 | -3.4 / 5.2 | **-2.4 / 4.4** (p90 9.2, max 18.6) |
| raw carve 0.5 mm | -0.0 / **0.4** (p90 1.6, max 5.3) | -1.0 / 1.1 | -5.1 / 5.1 | +2.9 / **2.9** (p90 16.8, max 27) | +0.8 / 1.9 | -2.0 / 2.6 |
| raw carve 1 mm | +0.5 / 0.5 | -0.0 / 0.5 | -2.7 / 2.7 | +4.9 / 4.9 | +3.1 / 3.1 | +0.3 / 2.3 |
| raw carve 2 mm (shipped margin, shell off) | +4.2 / 4.2 | +2.5 / 2.5 | +0.2 / 1.1 | +9.7 / 9.7 | +7.6 / 7.6 | +4.7 / 4.7 |
| plane-closed envelope | +4.2 / 4.2 (sphere +14..+20) | +4.2 | +4.2 | +16.2 | +17.6 | +15.8 |

- **Discretisation floor** (2 mm voxels, 256x192 depth, 26 frames, fused TSDF): fused cloud to true surface distance median 0.17 mm (s0) / 0.24 mm (s2), p90 0.65 / 0.79 mm, p99 ~1.5 mm, no signed bias (-0.004 mm). Carving a noise-free analytic render at margin 0.5-1 mm recovers volume to 0.4-0.5 % median (max 5.3 % for the 2 cm sphere). The sim itself is not the error source.
- Paired bootstrap (10000, over objects), change in median APE from the shipped path: analytic -> raw carve 1 mm -2.67 pp [-3.53, -1.29]; -> raw 2 mm -4.25 [-5.75, -1.90]; -> noise-free raw 0.5 mm -4.94 [-5.94, -2.88]; sigma 2 -> 1 mm 0.00 [-0.45, +1.15]. MF3D-28: -> raw 1 mm -2.14 [-4.29, -0.07]; -> raw 2 mm +0.33 [-2.36, +2.70]; -> noise-free raw 0.5 mm -1.55 [-4.53, +1.19]; -> plane envelope **+11.4 [+4.83, +18.51]**.
- Shape-limited floor on real food shapes: even with perfect depth and a 0.5 mm margin the carve is +2.9 % median but p90 16.8 %, max 27 % (Yeast bread +27, Fried rice +21, Cookies +19, Mashed potato +16, Brownies +8, Pork chop +8): flat/rough/concave objects whose bottoms and crevices are not carvable from 30-50 deg views. Per-object table in `floor/render_mf3d/summary.txt`.
- Torus holes are preserved by the carve (torus s2 errors -0.5..-7.4 %), so the hole-fill in the height-map cap is not the problem.

## B. NV-3D (`floor/nv3d/`, `floor/nv3d_mesh_audit.csv`)
- Closed meshes (99): tetra |volume| / ref 1.000000 (by construction); signed volume < 0: 0; inner shells 0; non-manifold 0; duplicate faces 0; trimesh `is_volume` 99/99; 1 multi-component; Euler number != 2 x components for 3 (genus > 0, fine). Independent check: bias-corrected voxel fill / ref median 1.089 (IQR 1.054-1.114), vs 1.086 on MF3D watertight meshes: the welded surface encloses the same solid a voxel fill sees, so no hidden self-intersection beyond voxel noise (a direct self-intersection test was not run). Y-up -> Z-up map (x, -z, y) has det +1 (no mirror, volume sign preserved).
- Mass-derived GT (`synth/assets.py`: to_m so volume = mass / `synth.density.density_for(name)`): density hit exact 2, fuzzy substring 52, **default 0.8 g/mL 51**; table values 0.45-1.1. Versus the pipeline's USDA material density: median |dev| 31.2 %, p90 50.0 %; vs bulk density 28.6 / 45.9 %. Linear size change implied if rho_table were replaced by rho_material: median 8.7 %, p90 12.6 %. Polycam OBJ units are not usable as an independent scale (to_m spans 0.08-1.09, 13x).
- Effect on the clean headline (n=99, reproduced: median APE 4.39 %, signed -3.26 %): APE by volume tercile 5.5 / 2.7 / 4.9 % (1-28 / 28-65 / 65-869 mL); signed bias +9.7 % per decade of volume; resizing to mass/rho_material shifts the smoothed bias by median 0.72 pp (p90 3.7) and the median APE 4.39 -> 4.82 (model, unverified by rerun). Conclusion: the geometry APE is robust to the density error (<= 0.5 pp); a claim about real food volume is not (+-31 %).
- Open meshes (6: salad chicken strip, granola bar, salad beef strip, cucumber piece, chicken breast, pork feet): `to_m` makes the convex hull equal ref, so ref overstates the surface volume. Brackets: chicken breast voxel fill 0.78x ref (bias corrected), pork feet 0.67x; the four small ones cannot be closed by voxel fill (0.12-0.25x, artefact of open shells); the open-surface tetra sum depends on the origin (granola bar 31.1 vs 103.9 mL after a 10 cm shift). The pipeline's -24.3 % median vs ref on these is consistent with ref being ~25-30 % too large. They are 6/105 of the benchmark and reported separately already.

## C. Synthetic v3 (val+test, 50 scenes, 145 on-container items) and v4 (50 scenes, 182 items) (`floor/synth/`)
- gt.json `volume_ml` (scored) vs closed world mesh in final pose: median |rel| 0.000 %, p90 0.00 %; 3/145 scored v3 items (also 3/973 over all splits; all NV-3D open `cucumber-piece`, -3.3 / -6.3 / -4.0 %) exceed 2 %; v4: 0/182 (0/283 all splits). Same asset in different poses gives 12.09 vs 11.71 vs 12.50 mL: open-mesh volume is pose dependent.
- MPM (displacement of the settled mesh): `disp.vol_change` median -0.004 %, |.| p90 0.14 %, max 5.5 % (v3) / 12.2 % (v4); flipped face fraction median 0.09 %, p90 0.27 %; rms displacement 0.88 mm. Rigid-proxy fit rms 7.5 um median (max 99-160 um). So volume is conserved and the GT mesh volume equals the rest volume to < 0.15 % for 90 % of soft items.
- Definition spread, not noise: envelope/volume (GT `envelope_ratio`) quantiles 10/50/90: 0.90 / 1.28 / 5.42 (v3), 0.90 / 1.36 / 5.56 (v4), 40 % / 47 % of items > 1.5 (leaves up to 14.6x: volume 0.8 mL vs envelope 12.1 mL); hull/volume median 1.30 / 1.24; volume_above_table / volume median 1.08 / 1.13; visible_surface_frac 10/50/90: 0.36/0.52/0.78 (v3), 0.24/0.58/0.77 (v4); 74/142 v3 items are stacked (> 10 %, `posecorr_split.md`). `ideal height map` GT reference: 12.8 % median APE (v3 116 items, existing `tables_v3.md`).
- Not measured: penetration between neighbouring items (needs the posed meshes on the cluster), CoACD hull artefacts (collision hulls do not enter GT volume; only resting pose), per-item sinking depth. The column-thickness volume of GT points (synth agent's `thick`) differs from the mesh volume by median |10.8 %| / 9.5 %: it is not a mesh-volume estimator (ignores column gaps), reported only for completeness.
- Relative to 5 %: numeric GT noise < 0.15 % (soft), 3-6 % for 3/973 open-mesh items; the definition effects above are 10-1300 %.

## D. Simulator fidelity vs real iPad (`floor/depthstats_*.json`, `pipeline/eval/errbudget_floor_depthstats.py`)
Real = 7 usable of 10 `data/scans` (3 fail the plane fit), sim = 21 MF3D (6 of 27 listed failed on names with spaces) / 24 NV-3D / 24 v3 / 24 v4 scans; frames every 4th-6th, min_conf 2, max_depth 0.8 (as `volume.depth_views`). Median [p10, p90]:

| metric | real iPad (7) | MF3D sim | NV-3D sim | synth v3 | synth v4 |
|---|---|---|---|---|---|
| sigma_hat mm (carve margin driver) | 5.1 [2.7, 6.5] | 2.01 [1.99, 2.03] | 2.01 | 5.23 [3.3, 11.5] | 5.61 [3.5, 9.0] |
| residual std mm / excess kurtosis | 6.8 / 0.8 | 2.1 / 5.1 | 2.1 / 5.4 | 6.7 / -0.3 | 7.1 / -0.3 |
| lag-1 spatial autocorrelation | 0.97 | 0.05 | 0.05 | 0.96 | 0.95 |
| per-frame mean offset SD mm | 3.4 [1.0, 6.0] | 0.03 | 0.02 | 2.2 | 2.5 |
| per-frame table tilt deg (median) | 1.03 | 0.011 | 0.009 | 0.87 | 0.97 |
| missing returns (depth 0) | 0 | 0 | 0 | 0 | 0 |
| conf histogram 0/1/2 | 0.010/0.040/0.950 | 0/0/1.0 | 0/0/1.0 | 0.098/0.128/0.747 | 0.089/0.133/0.725 |
| masked by min_conf 2 | 17.5 % [1.2, 36.7] | 5.5 % (sky only) | 5.6 % | 25.4 % | 27.5 % |
| edge-bridging fraction (mixed pixels) | 0.94 | 0.33 | 0.31 | 0 (edges removed by conf mask) | 0 |
| isolated flying px per 1000 px | 0 [0, 0.43] | 0.003 | 0 | 0 | 0 |
| depth size / RGB | 256x192 / 1920x1440 | 256x192 / 960x720 (GT masks 480x360) | same | 256x192 | 256x192 |
| median ARKit step mm | 4.4 | 78 (orbit) | 79 | 54 | 57 |

Real per scan: sigma_hat 2.7-6.6 mm, frame offset SD 0.6-6.5 mm, tilt 0.35-1.4 deg (`report` printout in `floor/depthstats_report.txt`). ARKit pose error vs exact poses is not measurable (no GT poses); the table-plane offset/tilt per frame is the only proxy and matches the `drift_v1` "real" calibration (5.2 / 8.4 mm mean-frame offset).
Conclusions: (i) MF3D and NV-3D clean renders have 2.5x too small sigma, white instead of correlated noise, ~100x too small frame bias, no mixed pixels and exact poses: **optimistic**. (ii) The synth sensor model reproduces the real sigma, correlation, frame offset and tilt (slightly pessimistic on dropouts: 25-27 % vs 17.5 % masked): **faithful**, so the 23-31 % synth numbers are not a sim artefact.
Volume consequence: carve margin = sigma_hat, so real data means a 5 mm margin (shell correction disabled above 4.5 mm) instead of 2 mm. Evidence: NV-3D drifted (real-like pose drift 4-21 mm RMS) 4.4 -> **12.9 %** median APE (+8.5 pp, current default, measured); MF3D real-calibrated drift +1.5 pp (older pre-shell config); `runs/geom_adaptive/adaptive.md` held-out, adaptive carve, iPad-artefact condition (sigma_hat 6.1 mm): APE 9.6 % vs 8.5 % at sigma 2 mm (pre-shell), so with the shell active at 2 mm (held-out 4.9 %) and off at 6 mm the inferred gap is about +4.7 pp (inferred, not rerun). Two real scans (kiwi + sweet potato, 4 item estimates +0.3, +10.6, -4.1, -3.3 %) are consistent with 4-10 % but far too few to estimate a median; the real GT (90.5 / 252 mL) has no documented measurement method (mass/1.05-1.07 g/mL), unverified.
So the sim benchmarks are optimistic by roughly +1.5 to +8.5 pp of median APE and flip the bias sign (carving erodes under drift, -3 to -8 %).

## E. Floor table

| benchmark | GT volume uncertainty (derivation) | sim-vs-real fidelity gap | measurement floor from simulation | implied minimum median APE (default carving family) |
|---|---|---|---|---|
| MF3D watertight, n=125 (headline) | 0.002 % median (sheet vs mesh), 0 cavities/inside-out; sheet mislabels 3.2 % but headline scored vs mesh | sigma_hat 2.0 vs 5.1 mm, correlated drift absent: +1.5 pp (measured, old cfg) to +4.7 pp (inferred) | analytic 0.4 % (noise-free, margin 0.5 mm); MF3D-28 shape-limited 2.3-2.9 % (raw carve, p90 up to 17 %) | **~2.5 % in sim, ~4-7 % with real-like noise**; 4.1 % is a compensated equilibrium (default is -5.4 % on analytic shapes) |
| MF3D sheet-only, n=165 | unknown: 14 % of objects > 20 % voxel/sheet disagreement (6 % background), ~8 % excess wrong sheet or plate | same | same | not scoreable: 6.13 % vs sheet, 4.39 % on the 123 where sheet and mesh agree within 10 % |
| NV-3D clean, n=99 | 0 (rendered geometry exact); size realism +-31 % volume (+-9 % linear) from density table, 49 % items on the 0.8 default; APE effect <= 0.5 pp | clean -> drifted +8.5 pp (4.4 -> 12.9 %, measured, current default) | same carve floor 2-3 %, noise sigma 2.0 mm | **~3-4.4 % in sim, ~13 % with real-like drift**; 4.4 % has no headroom to 5 % under realistic pose error |
| NV-3D open meshes, n=6 | GT = convex hull, overstated ~25-30 % (0.67-0.78x measurable on 2) | | | negative 24 % bias is partly the GT's |
| Synth v3 (142) / v4 | numeric < 0.15 % (soft), 3/973 open-mesh items 3-6 %; definition spread: envelope/vol median 1.3, p90 5.4, 40-47 % > 1.5, ideal height map itself 12.8 % APE | sensor stats match real (sigma 5.2-5.6 vs 5.1 mm, tilt 0.9-1.0 vs 1.0 deg); 25-27 % vs 17.5 % dropouts | hidden surface (only 52-58 % visible), stacking (74/142) | a visible-surface + plane-closing estimator is >= 12.8 % on this GT definition (the ideal height map), so **5 % on v3/v4 needs carving/amodal completion to do the hidden part**, independent of GT noise (shipped carving scores 30.7 %) |
| Real (kiwi + sweet potato) | undocumented (90.5 / 252 mL; mass 95 / 270 g) | n/a | | 4 estimates, errors 0.3-10.6 %, cannot support a median |

GT uncertainty is comparable with 5 % in three places: MF3D sheet-only objects (3-14 % wrong), NV-3D density-implied sizes (31 % in volume, though APE-neutral) and NV-3D open meshes (~25-30 %); elsewhere it is below 0.2 %.

## Not measured / unverified
- Self-intersection test of NV-3D/MF3D meshes (only winding, signed volume, voxel consistency); base-plate flags are a heuristic and not checked by eye; trimesh hole filling result for open meshes (my repair step closed none, likely a failed call, so sheet reliability rests on the voxel check, which has +-6 % noise).
- Item penetration and per-item sinking in synth; CoACD effect on resting pose; real ARKit pose error vs truth; a rerun of the default pipeline under real-like white+correlated noise on MF3D (the +4.7 pp is inferred from older runs).
- Analytic and MF3D-28 results are one noise realisation per object (seeded); the 28 objects are quantiles of the headline 125, so they are watertight and easier than the sheet-only half.
