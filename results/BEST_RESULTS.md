# Volume estimation: best results so far and how we got them

Status as of 2026-11-11, branch `resume-precrash`. Metric is median absolute percentage error (APE) of item volume unless stated. "Legacy" is the pipeline as it stood at the 2026-11-10 crash (`--carve-legacy` reproduces it exactly).

Two pieces of work are still running and are not included below: making pose refinement + local support the default, and a learned full-volume model for the synthetic plated benchmark.

## Update: final no-flag default, independently verified (2026-11-11)

Since the sections below were written, pose refinement, local support, a dish surface and a scan-dependent view policy became default-on (`--no-pose-refine`, `--no-support-local`, `--carve-legacy` switch them off). An independent verifier reproduced every number below from a clean export of commit `5429157b`, bit-identical per scan (`results/error_budget/VERIFY_FINAL.md`). Where sections 1-6 say pose refinement is opt-in, this section supersedes them.

| Set | n | Final default (no flags) | Previous default | Legacy |
|---|---|---|---|---|
| NV-3D clean | 99 | 2.17% | 1.98% | 4.38% |
| MF3D held-out | 63 | 3.37% | 3.18% | 4.86% |
| MF3D non-watertight | 165 | 5.51% | 5.70% | 6.13% |
| NV-3D drifted, all | 99 | 4.21% | 14.03% | 13.20% |
| NV-3D drifted, test half | 41 | 4.81% | 13.39% | 11.80% |
| MF3D held-out with drift | 63 | 4.41% | 11.70% | 10.92% |
| MF3D held-out, 5 mm correlated noise | 63 | 4.90% | 5.46% | 9.39% |
| Real scans | 4 items | 3.53% | 3.50% | 3.78% |
| Synth plated v3 (dev), real `run_meal` | 130 of 142 | 37.0% | 64.9% | - |
| Synth plated v4, real `run_meal` | 154 of 175 | 44.6% | 54.1% | - |

The MF3D drift and 5 mm rows use the benchmark's mesh volume as truth, as every other row does; the original write-up used a different truth field for those two rows (4.41 / 12.31 / 11.66 and 5.04 / 5.90 / 9.39).

**Stress tests the verifier added (median APE, final default):**

| Condition | NV-3D | MF3D held-out |
|---|---|---|
| Fresh, independent drift draw | 4.06% | 3.09% |
| Drift at 1.5x magnitude | 4.68% | 5.91% |
| 5 mm correlated noise, no drift | 4.85% | 4.90% |
| 5 mm correlated noise + drift | 8.48% | 8.04% |

**What the verification changes about the claims:**
- Under 5% on drifted scans holds on a fresh drift draw, and at 1.5x drift on NV-3D but not on MF3D.
- It does not hold for drift combined with realistic depth noise (8.0-8.5%), which is the realistic phone case. There the final default is not significantly better than legacy.
- The drifted gain is pose refinement. Local support, the dish surface and the view policy contribute 0 +/- 0.5 points on every benchmark; the dish surface never fires on MF3D or NV-3D.
- The view policy (fusing every frame on sparse orbits) costs about +0.2 points on NV-3D clean; not significant.
- Synth v4 is not a one-shot held-out set: it was used in the earlier gap diagnostics. Unmatched items are dropped from the synth medians; counting them as 100% error gives 42.4% (v3) and 48.8% (v4).
- Medians hide tails: 51-79% of scans are individually under 5%, and the 90th percentile is 11-31%.
- Runtime is 12-15x the previous default (about 63 s against 5 s per benchmark scan on the cluster).
- Test suite: 267 passed, 23 skipped under the pyenv interpreter (the earlier 268 / 22 came from a different interpreter).

**Other routes tried since:**
- SAM 3D as a hidden-region shape prior: closed. Even the ground-truth mesh in the unobservable zone does not beat the one-number footprint correction (`results/sam3d_fuse/README.md`).
- Learned full-volume model for plated scenes: pilot at 13.4% on validation; items that look alike to the cameras differ in true volume by about 8-10%, so 5% is not reachable with this capture. Final run pending (`results/error_budget/synth_learn/`).

## 0. The pipeline

Everything here is `foodscan.run_meal` (`pipeline/foodscan/run_meal.py`): one scan directory in, per-item name, volume, mass and nutrition out. A scan is an ARKit-style capture: RGB frames, LiDAR depth maps, confidence maps and camera poses from an orbit around the food.

```
python -m foodscan.run_meal SCAN_DIR [--masks SCAN_DIR/masks] [--names "a,b,c"] [--out result.json]
```

| # | Stage | What it does | Module |
|---|---|---|---|
| 0 | Pose refinement (opt-in) | Jointly re-aligns camera poses from depth and mask silhouettes; keeps the original poses unless a held-out consistency check improves | `pose_refine.py` |
| 1 | Fuse | Integrates the depth frames into a TSDF mesh and point cloud (1.5 mm voxels) | `fuse.py` |
| 2 | Support | Fits the table plane with a seeded RANSAC, or registers a known container template | `volume.py`, `container.py` |
| 3 | Names | From `--names`, the mask metadata, or a VLM | `naming.py` |
| 4 | Masks to 3D | Per-frame instance masks (SAM 3, `segment.py`) vote a label onto every 3D point; contiguous same-name fragments merge into one item | `labels.py` |
| 5 | Volume | Per item, space carving: a voxel is removed if any view's depth shows free space in front of it by more than a noise-adaptive margin. `--volume auto` (default) carves when the views support it and otherwise closes the item's mesh down to the support plane | `volume.py` |
| 5a | Carve corrections (default) | Derived shell model, then the hidden-volume footprint clearance | `volume.py`, `hull_excess.py` |
| 6 | Mass and nutrition | Volume times bulk density, then FNDDS nutrients | `density_table.py`, `nutrition.py` |

The volume numbers in this document are stage 5 output only. Density and naming errors are separate and not included.

**How the benchmarks feed it**
- **MF3D and NV-3D:** each ground-truth mesh is rendered into a simulated ARKit scan (24-26 view orbit at 30-50 degrees elevation, simulated depth noise) by `pipeline/eval/mf3d_to_scan.py`, then run through `run_meal`. These runs use ground-truth instance masks and oracle names, so they measure geometry, not segmentation. SAM 3 masks cost about +0.75 points on MF3D.
- **Drifted sets:** the same scans with simulated ARKit-style pose drift injected.
- **Synthetic plated scenes:** scored in an evaluation harness that shares the carve code but supplies ground-truth masks, the ground-truth dish surface and all 24 views. It is not the full `run_meal` path, which scores much worse on these scenes (section 4).
- **Real scans:** phone captures run through `run_meal` with saved SAM 3 masks.

**Not part of this pipeline:** SAM 3D. It was evaluated as a separate shape model and reads 13-26% low on volume once its scoring bug was fixed, so it is not used for the volume numbers here.

**In progress, not yet verified:** the working tree already has pose refinement and local support switched on by default, a scan-dependent fusion stride and confidence gate, and a fitted dish surface under plated food. None of that is reflected in the tables below until its evaluation finishes.

## 1. Headline numbers

| Benchmark | n | Legacy | Best so far | How | Held-out? |
|---|---|---|---|---|---|
| NV-3D clean (single items, true poses) | 99 | 4.38% | **1.98%** | new default carve stack, no flags | Yes: never used for any fit |
| MF3D held-out (single items) | 63 | 4.86% | **3.18%** | new default carve stack, no flags | Yes (gain not significant: CI [-2.92, +0.10]) |
| MF3D watertight, all | 125 | 4.07% | 2.93% | same | No: 62 of these are the fit set |
| MF3D non-watertight vs sheet volume | 165 | 6.13% | 5.70% | same | Yes (not significant) |
| NV-3D drifted (simulated pose drift), all | 99 | 13.20% | **4.09%** | default carve + `--pose-refine` | Partly: 58 are the tuning half |
| NV-3D drifted, test half | 41 | 11.85% | **4.51%** (4.14% with `--support-local`) | default carve + `--pose-refine` | Yes |
| MF3D held-out with injected drift | 63 | 10.33% | **4.42%** | default carve + `--pose-refine` | Yes |
| MF3D held-out, 5 mm correlated noise | 63 | 9.36% | 5.90% (4.07% with `--mask-evidence`) | default carve | Yes; not independently re-run |
| 18 analytic shapes, 2 mm noise | 18 | 5.3% | 3.62% | default carve | n/a |
| Synthetic plated scenes v4 (harness) | 175 | 32.2% | **23.9%** | full opt-in stack (section 4) | Yes, with caveats |
| Synthetic plated scenes, real `run_meal` | 317 | 52-56% | not yet improved | - | - |
| Real phone scans (1 meal, 2 scans) | 4 items | 3.5% | 3.1-4.0% | refined poses + support fixes | Not a claimable result (section 5) |

Under-5% is reached and independently reproduced on every held-out simulated single-item set, clean and drifted. It is not reached on the synthetic plated benchmark, and it is not established on real scans.

Without `--pose-refine`, the current default is still 14.0% on NV-3D drifted and 12.3% on MF3D with drift. Pose refinement is opt-in until the in-progress default change lands.

## 2. How the single-item results were achieved

The legacy pipeline carved a visual hull from depth views, then subtracted a constant 0.7 mm shell fitted on MF3D. An error budget showed that its sub-5% numbers came from two opposite errors cancelling: the hull over-counts volume no camera can see (all-oracle floor 5.7-6.0%), and the margin plus shell eroded it back. Each fix below removed one cancelling term.

1. **Derived shell model** (`--carve-shell-model`, now default). Replaces the 0.7 mm constant with the expected hull offset computed from the depth-noise estimate, carve margin, vote rule, view poses and measured boundary area. Nothing fitted. Takes analytic shapes from -5.3% bias to -0.4%.
2. **All views** (`--carve-all-views`, now default). Carving used every second frame by convention; it now uses all of them.
3. **Hidden-volume estimate** (`--carve-hidden-model frac`, now default). The over-count left after step 1 scales with contact footprint, so one parameter (a 1.19 mm footprint clearance) is subtracted. Fitted on the 62 MF3D dev keys plus 35 procedural shapes; never on the held-out 63 or on NV-3D.
4. **Bug fixes found on the way** (all default):
   - fusion returned the point cloud in thread-timing order;
   - Open3D `segment_plane` ignores its seed, so the support plane is now a seeded numpy RANSAC (`volume.ransac_plane`);
   - `run_meal` centred the carve gate on all above-table points instead of the food.

   Together these make runs bit-reproducible. They change no clean-set number.

Independent verification (`results/error_budget/VERIFY.md`): a separate agent re-ran everything from a clean commit with its own metric and bootstrap code, re-derived the fitted constant (1.1891 vs shipped 1.18913), and confirmed no held-out key enters any fit. Per-scan volumes matched bit-for-bit on the clean sets.

### The two carve corrections in detail

Both are applied, in order, to each item's raw carved volume. The first corrects what carving does at surfaces the cameras can see; the second corrects for volume the cameras cannot see at all.

**Why raw carving is biased.** Carving starts from a block of voxels around the item and removes a voxel when enough views show free space in front of it. To stop noise eating the object, a voxel is removed only if the depth reading is beyond it by more than a margin set from the scan's own depth-noise estimate. That gives two opposite errors at every visible surface:
- fattening: voxels just outside the true surface survive because they are within the margin;
- erosion: noisy depth readings occasionally land deep enough to remove voxels that are really inside.

**Shell model (`--carve-shell-model`).** Computes the expected net of those two effects.
- For a voxel at signed distance x from the true surface, each camera has a probability of voting to remove it, depending on the margin, the depth noise and the angle between the camera ray and the surface.
- Combining the per-camera probabilities under the vote rule gives the probability the voxel survives.
- Integrating survival probability across the surface gives the expected net offset t of the carved surface from the true one. It can be positive (fat) or negative (eroded).
- The correction is t times the area of the carved boundary, measured on the item.

Inputs are all measured per scan (noise estimate, margin, vote rule, camera poses, boundary area). Nothing is fitted to any benchmark. Code: `volume.hull_shell_offset`, `volume.carve_shell_model_ml`.

**Hidden-volume estimate (`--carve-hidden-model frac`).** With the shell model on, real food meshes still come out 6-8% too large. With cameras orbiting at 30-50 degrees elevation, the region where an object curves under towards its contact with the table is never seen from the side, so it stays filled.
- Computing the unobservable zone directly from camera geometry explained almost none of the excess (r2 0.07).
- The excess does track footprint: roughly a constant thickness times footprint area (median 1.25 mm on MF3D dev, 1.07 mm on NV-3D). The footprint used is the plan-view area of the whole carved hull (its shadow on the table), not only the contact patch.
- As implemented: predicted excess fraction `y = phi x footprint / V`, capped at 0.3, with `phi` = 1.19 mm (1.56 mm when carving with every second view); the corrected volume is `carved / (1 + y)`. For small `y` that is close to subtracting `phi x footprint`.
- That one number was fitted on the 62 MF3D dev objects plus 35 procedural shapes. Code: `pipeline/foodscan/hull_excess.py`, `hull_excess_model.json`.

Full step-by-step reference with `file:line` citations: `results/CARVE_PIPELINE.md`.

**Contribution of each (median APE):**

| Set | Legacy | Shell model + all views | + hidden-volume estimate |
|---|---|---|---|
| NV-3D clean (99) | 4.38% | 5.71% | 1.98% |
| MF3D held-out (63) | 4.86% | 4.71% | 3.18% |
| 18 analytic shapes | 5.3% | 0.9% | 3.5% |

Two rows differ slightly between runs made before and after the determinism fixes: analytic shapes 3.49% (this table) vs 3.62% (section 1), and MF3D held-out at 5 mm correlated noise 5.46% vs 5.90% (section 1 uses the later run).

The middle column is worse on NV-3D because the shell model exposes the hidden-volume over-count that the old constant was masking.

**Limits of the hidden-volume estimate:**
- it is an empirical constant, not a derivation; about 80% of the item-to-item variation in the excess is unexplained;
- it over-corrects objects with truly flat bottoms (analytic shapes go from 0.9% to 3.5%);
- the MF3D gain disappears if the constant is above about 1.6 mm.

## 3. How the drifted results were achieved

With true poses the drifted scans score 3.95%, so the whole gap was camera pose error. The existing feature-based correction reached only 7 of 99 scans because single food items have too little texture.

**Pose refinement** (`--pose-refine`, opt-in, `pipeline/foodscan/pose_refine.py`):
- registers all views jointly from depth alone, treating orientation and height as corrections from the table plane;
- adds a silhouette-consistency term from the instance masks for in-plane position, which is what carving is most sensitive to;
- accepts the result only if held-out object-region consistency improves, otherwise keeps the original poses. It accepts 0% of clean scans and 96-100% of drifted ones.

Median pose error on NV-3D drifted: vertical 3.4 mm to 0.2 mm, horizontal 5.0 mm to 1.3 mm, rotation 0.89 deg to 0.34 deg.

Settings were tuned on the dev half of NV-3D drifted only (`crc32(key) % 2 == 0`). The test half and MF3D-with-drift were scored with the final setting.

Command:
```
--pose-refine --pose-refine-kw '{"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object"}'
```

## 4. Synthetic plated scenes

Rungs on held-out v4 (175 items), order declared before any combined result was computed:

| Rung | Median APE | Change vs shipped [95% CI] |
|---|---|---|
| Shipped | 32.2% | - |
| + pose refinement | 29.1% | -3.1 [-9.8, +0.5] |
| + derived shell model | 25.0% | -7.1 [-12.6, -1.3] |
| + learned hidden-volume fill (`--amodal-fill`) | 24.6% | -7.5 [-14.6, -2.4] |
| + sauce as a thin layer | 23.9% | -8.3 [-15.1, -3.0] |
| leafy scored against occupied envelope (reporting only) | 22.6% | - |

Signed bias goes from -18.5% to +2.9%. At the final rung 14% of items are under 5%, 26% under 10%, 42% under 20%.

Why it is not lower:
- With every oracle on, the carving method bottoms out at 15.3%. The volume no camera sees is alone 10.7% median on non-leafy items.
- Largest residuals: leafy greens (ground truth is the solid volume of a thin sheet, 11.3x smaller than the envelope the pipeline measures), draped sauces, buried items, small items.
- These are harness numbers (ground-truth masks and dish support, 24 views). The real `run_meal` on the same scans is 52-56%: fusion settings tuned for 100+ frame scans cost +12.9 points, and the missing dish model costs +11.8 points.
- v4 shares 7 of its 10 mesh assets with the v3 test set, so it is not fully blind to earlier design choices.

### Learned volume model: results (frozen model, each held-out set scored once)

Trained on 726 scenes / 2,435 items (240 original training scenes plus 486 newly generated; zero asset-leakage violations). Gradient-boosted regression on 101 features, correcting the shell-model carve volume; amodal and sauce columns excluded. Median APE in the evaluation harness:

| Held-out set | n | Shipped default | Geometric full stack | Learned model | Learned, no food-kind input |
|---|---|---|---|---|---|
| v4 | 177 | 29.1% | 23.7% | **14.7%** [11.8, 18.5] | 17.6% |
| v3 test | 60 | 27.7% | 16.2% | **13.8%** [10.1, 17.8] | 19.1% |
| v4 novel (category-disjoint) | 102 | 25.7% | 22.1% | **11.1%** [8.8, 18.3] | 15.7% |

On v4 the mean APE falls from 116% to 26%, and the share of items within 5 / 10 / 20% goes from 15 / 26 / 43% to 21 / 36 / 60%.

v4 by subset (geometric full stack -> learned): isolated non-leaf 7.8 -> 5.4% (n=12); stacked 25.1 -> 16.0%; small 50.4 -> 27.9%; mid-size 20.2 -> 10.9%; large 11.4 -> 11.3%; leafy 969 -> 29.8%; liquid 25.1 -> 10.9%; toppings 28.5 -> 42.8% (worse).

What it does not do:
- It does not reach 5%. The learning-curve fit predicts about 14.5% with twice the data and about 12.6% with ten times.
- A 3D network on the item grid beat the tabular model on validation (14.5% vs 17.3%; out-of-fold 14.1% vs 15.9%) but was not deployed, because the frozen-model path only handles tabular models. It would likely gain 2-3 points, not ten.
- The ambiguity estimate is not settled: items with similar observable features differ in true volume by about 8-10% (5.6% among the closest fifth; extrapolating to identical features gives 3.4-4.7%).
- It must not be applied to single items: ungated it makes MF3D held-out 7.8% (geometric 3.4%) and NV-3D clean 10.7% (geometric 2.2%). A contact gate leaves single items untouched.
- It runs on harness features (ground-truth masks, names and dish support), not on real `run_meal` output.

Raw tables: `results/error_budget/synth_learn/final_run/` (`heldout/*/table.csv`, `breakdown.csv`, `decision.json`, `lc_fit.json`, `nn_floor.json`). 

Low-elevation capture test (38 training-pool scenes, 147 items, re-rendered with a low camera orbit): low views in place of the standard ones make the carve worse (25.7% -> 35.5%, +9.8 [+3.0, +16.8]); a small model given both the standard and the low views is not significantly better than standard alone (20.0% -> 18.9%, -1.1 [-3.4, +3.2]). Extra low-angle views do not lower the floor on plated scenes.

### Learned volume model: design and transfer to real scenes

Carving cannot get below about 15% on plated scenes, so a learned per-item model is being trained to predict true volume from what the scan can observe.

| Aspect | Design |
|---|---|
| Training data | Freshly simulated plated scenes from the training-pool meshes only; target at least 500 scenes (about 1,500 items) |
| Inputs per item | Geometric estimates (carved, plane-closed, convex hull, shell and hidden terms), visible-surface shape descriptors, how much of the item was observable, context (contact with neighbours, under/over other food, sauce coverage), food kind |
| Output | Log ratio of true volume to the geometric estimate: a correction to the carve, not a replacement |
| Model | Gradient-boosted regression first; a small 3D network on the item's voxel grid if that plateaus |
| Test | Frozen model scored once on the held-out v4 scenes, whose 10 meshes are never used in training |

Nothing else in this document is a trained model: SAM 3D is pretrained inference, the hidden-volume `frac` term is one calibrated number, the shell model is derived, pose refinement is a per-scan optimisation, and `--amodal-fill` is a small model trained before the crash and used frozen.

**Does it work on real scenes? Unknown, and not currently measurable.** It has not been run on real scenes, and the only real ground truth is four items from one meal with no stacked or plated food.

Reasons to expect poor transfer as trained:
- it learns the simulator's foods: a fixed set of meshes and procedural generators;
- the simulated sensor is too clean (about 2 mm uncorrelated noise, against about 5 mm correlated on real LiDAR, with 1-2 pixels of edge bleed), so surface features will look different on real data;
- it corrects the carve, so it inherits whatever the carve gets wrong on real data (section 5: the support surface was 4-11 mm off);
- it takes the food kind as an input, which is an oracle label on synth and would come from the naming stage on real scans (about 60% accurate on MF3D).

Reasons it may transfer partly:
- it predicts a correction ratio, so metric scale still comes from measured depth and a wrong prediction is bounded;
- some of what it learns is physical (hidden volume under a neighbour scales with contact area; a pile on a plate has a hidden base);
- it is being checked on MF3D and NV-3D, which use different meshes from the training scenes, though still simulated depth.

What it would take to know: real plated scans with measured volumes. A practical protocol is to scan a plate, then remove items one at a time and measure each by water displacement. Twenty to thirty plates would show whether the model helps or hurts. Until then it is a synth-benchmark result and stays opt-in for real scans.

Also about 46% of the v4 test items come from the same procedural generators as the training data, so the test measures generalisation to new objects of familiar kinds, not to unfamiliar foods.

## 5. Real scans

Signed error per item, two scans of one meal:

| Poses | Variant | Kiwi 212836 | Sweet potato 212836 | Sweet potato 213105 | Kiwi 213105 | Median APE |
|---|---|---|---|---|---|---|
| Raw ARKit | default | +3.1% | +12.0% | +2.0% | +3.9% | 3.5% |
| Refined | default | +34.1% | +15.4% | +12.3% | +17.6% | 16.5% |
| Refined | `--support-local` | +6.3% | -6.0% | -1.8% | +2.1% | 4.0% |
| Refined | `--support-local --halo-fix` | -1.0% | -6.6% | -4.8% | -1.4% | 3.1% |

What was found:
- The food sits on a plate or towel 4-11 mm above the fitted table plane, and volume was integrated from the table. Each millimetre costs 3-7 mL on these items.
- LiDAR depth bleeds 1-2 pixels past the object edge (5-11 mm high at 1 pixel).
- Raw ARKit pose error erodes the object by about as much as those two add, which is why the raw default looks accurate.
- `--support-local` is only correct with refined poses; on raw poses it over-corrects to about 15%.

What cannot be claimed: any accuracy figure on real data. There is one meal, two scans, four items, and the ground truth is mass divided by a handbook density, not a measured volume.

## 6. Reproducing

Run from `pipeline/` with bare `python` (pyenv 3.10.9). Test suite: `python -m pytest tests -q` (252 passed, 22 skipped at the last full run).

| Result | Flags |
|---|---|
| Clean single items (1.98% / 3.18%) | none |
| Drifted (4.1-4.5%) | `--pose-refine --pose-refine-kw '{...}'` as in section 3 |
| Legacy numbers | `--carve-legacy` |
| Real scans, refined | section 3 flags + `--support-local` (+ `--halo-fix`) |

Benchmark data lives on Bouchet only. Each agent's cluster working copy and its job IDs are listed in the write-ups below.

## 7. Where the detail is

| Topic | File |
|---|---|
| Error budget and oracle ladder | `results/error_budget/README.md` |
| Shell model, all views, gate centre | `results/error_budget/CARVE_FIXES.md` |
| Hidden-volume estimate, full stack | `results/error_budget/HULL_EXCESS.md` |
| Independent verification | `results/error_budget/VERIFY.md` |
| Pose refinement | `results/nv3d/e2e/POSE_REFINE.md` |
| Gate, 2x2, non-determinism | `results/nv3d/e2e/README.md` |
| Default change, real-scan diagnosis | `results/error_budget/REAL_AND_DEFAULTS.md` |
| Synth hidden volume, leafy greens | `results/error_budget/SYNTH_HIDDEN.md` |
| Synth full stack, `run_meal` gap | `results/error_budget/SYNTH_STACK.md` |
| SAM 3D re-scores with corrected fill | `results/sam3d_real/improvements/FILL_FIX.md`, `results/sam3d_synth/v3/sam3d_bias.md` |

## 8. Caveats to carry into the thesis

- Medians hide the tail: only 51-79% of scans are individually under 5% on the headline rows.
- The hidden-volume term is still one fitted constant. It transfers from MF3D to NV-3D, but the MF3D gain vanishes if the constant exceeds about 1.6 mm.
- On the drifted sets most of the gain is pose refinement; the hidden-volume term's extra contribution is not significant.
- The NV-3D dev/test split is by item, not category (24 of 41 test items share a category with dev).
- The simulator is optimistic about depth noise: about 2 mm white, against about 5 mm correlated on real LiDAR.
- Exclusions are inherited conventions: 9 MF3D bowls and 6 NV-3D open meshes. With nothing excluded, MF3D all 290 is 3.66% and NV-3D all 105 is 2.05%.
