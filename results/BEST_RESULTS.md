# Volume estimation: best results so far and how we got them

History of every thread tried (adopted, rejected, parked) and how to recover removed code: [RESEARCH_HISTORY.md](../RESEARCH_HISTORY.md).

Status as of 2026-11-12, branch `resume-precrash`. Metric is median absolute percentage error (APE) of per-item volume unless stated. "Legacy" is the pipeline as it stood at the 2026-11-10 crash; `--carve-legacy` reproduces it exactly.

Results that landed late are in section 10 (SAM 3 and plated work) and 10a (phone noise model and v5 benchmark).

## 1. Where things stand

| Target | Best verified result | Status |
|---|---|---|
| Single items, true poses | 2.2% (NV-3D clean), 3.4% (MF3D held-out) | Under 5%, no flags, independently verified |
| Single items with pose drift | 4.2-4.8% (NV-3D), 4.4% (MF3D) | Under 5%, no flags, independently verified |
| Single items, drift + realistic 5 mm depth noise | 8.0-8.5% by default; 4.4-5.4% with `noise_adapt` | Fix verified on fresh seeds; opt-in until the real-scan check returns |
| Plated multi-item scenes, real `run_meal` | 39.3% per item, 19% dish total (v4) | Far from 5% |
| Plated scenes, evaluation harness + learned model | 14.7% (v4), 11.1% (unseen categories) | At the published frontier; not 5% |
| Plated scenes, ceiling with ground-truth shapes | 8.6% | 5% per item is not reachable with this capture |
| Real phone scans | 2.1-3.5% median over 4 items | Not a claimable result (one meal, handbook-density truth) |
| Mass (single items, MF3D) | 21.5% | Limited by density table and naming, not volume |

## 2. The pipeline

Everything here is `foodscan.run_meal` (`pipeline/foodscan/run_meal.py`): one ARKit-style scan directory in (RGB, LiDAR depth, confidence, camera poses from an orbit), per-item name, volume, mass and nutrition out.

```
python -m foodscan.run_meal SCAN_DIR [--masks SCAN_DIR/masks] [--names "a,b,c"] [--out result.json]
```

| # | Stage | What it does | Module |
|---|---|---|---|
| 0 | Pose refinement (default) | Jointly re-aligns camera poses from depth and mask silhouettes; keeps the original poses unless a held-out consistency check improves | `pose_refine.py` |
| 1 | Fuse | Integrates depth frames into a TSDF mesh and point cloud; uses every frame on sparse orbits and every second frame on dense phone scans | `fuse.py`, `run_meal.view_policy` |
| 2 | Support | Seeded RANSAC table plane; under plated food a fitted dish surface (bowls as a surface of revolution when a wall is visible), falling back to a local ring estimate, then the table | `volume.py`, `dish_surface.py`, `mask_evidence.py` |
| 3 | Names | From `--names`, mask metadata, or a VLM | `naming.py` |
| 4 | Masks to 3D | SAM 3 instance masks vote a label onto every 3D point; contiguous same-name fragments merge | `labels.py` |
| 5 | Volume | Per-item space carving with a noise-adaptive margin, then the derived shell model and the hidden-volume term; falls back to closing the mesh down to the support | `volume.py`, `hull_excess.py` |
| 6 | Mass and nutrition | Volume times bulk density, then FNDDS nutrients | `density_table.py`, `nutrition.py` |

Volume numbers in this document are stage 5 output. Step-by-step carve reference with `file:line` citations: `results/CARVE_PIPELINE.md`.

**How the benchmarks feed it**
- **MF3D and NV-3D (single items):** each ground-truth mesh is rendered into a simulated scan (24-26 views at 30-50 degrees elevation, simulated depth noise) and run through `run_meal` with ground-truth masks and oracle names. They measure geometry, not segmentation.
- **Drifted sets:** the same scans with simulated ARKit-style pose drift.
- **Synthetic plated scenes (v3 dev, v4 held-out):** physics-settled multi-item scenes on plates and in bowls. Scored two ways: through real `run_meal`, and in an evaluation harness that shares the carve code but is given ground-truth masks, item definitions and dish surface.
- **Real scans:** two phone captures of one meal with saved SAM 3 masks.

## 3. Single items

### 3.1 Final no-flag default, independently verified

An independent verifier reproduced every number from a clean export of commit `5429157b`, bit-identical per scan (`results/error_budget/VERIFY_FINAL.md`). A later bowl-model change was confirmed to leave all 551 MF3D and NV-3D scans bit-identical.

| Set | n | Final default | Legacy |
|---|---|---|---|
| NV-3D clean | 99 | 2.17% | 4.38% |
| MF3D held-out | 63 | 3.37% | 4.86% |
| MF3D watertight, all | 125 | 3.08% | 4.07% |
| MF3D non-watertight vs sheet volume | 165 | 5.51% | 6.13% |
| NV-3D drifted, all | 99 | 4.21% | 13.20% |
| NV-3D drifted, test half | 41 | 4.81% | 11.80% |
| MF3D held-out with drift | 63 | 4.41% | 10.92% |
| MF3D held-out, 5 mm correlated noise (how this noise model compares to measured phone noise: section 10a) | 63 | 4.90% | 9.39% |
| 18 analytic shapes, 2 mm noise | 18 | 3.68% | 5.56% |

Runs are deterministic: the default run twice on both drifted sets differs on zero scans.

### 3.2 How it was achieved

The legacy pipeline carved a visual hull and subtracted a constant 0.7 mm shell fitted on MF3D. An error budget showed its sub-5% numbers came from two opposite errors cancelling: the hull over-counts volume no camera can see (all-oracle floor 5.7-6.0%), and the margin plus shell eroded it back. Each fix removed one cancelling term.

1. **Derived shell model.** Carving keeps voxels within a noise margin of the surface (fattening) while noisy depth occasionally removes real voxels (erosion). The shell model computes the expected net offset from the scan's noise estimate, margin, vote rule and camera poses, and applies it over the measured carve boundary. Nothing fitted. Analytic-shape bias goes from -5.3% to -0.4%.
2. **All views.** Carving used every second frame by convention; it now uses all of them.
3. **Hidden-volume estimate.** With the shell model on, real meshes are still 6-8% too large: the region where an object curves under towards the table is never seen from a 30-50 degree orbit. The excess tracks footprint, so the correction predicts an excess fraction `y = phi x footprint / V` (capped at 0.3, `phi` = 1.19 mm with all views) and returns `carved / (1 + y)`. The footprint is the plan-view area of the whole carved hull. `phi` was fitted on 62 MF3D dev objects plus 35 procedural shapes, never on the held-out 63 or on NV-3D.
4. **Bug fixes:** fusion returned points in thread-timing order; Open3D `segment_plane` ignores its seed (now a seeded numpy RANSAC); the carve gate was centred on all above-table points instead of the food.

| Set | Legacy | Shell model + all views | + hidden-volume estimate |
|---|---|---|---|
| NV-3D clean (99) | 4.38% | 5.71% | 1.98% |
| MF3D held-out (63) | 4.86% | 4.71% | 3.18% |
| 18 analytic shapes | 5.3% | 0.9% | 3.5% |

Those are the carve stack alone. The final default adds refinement, support and the view policy, giving the 2.17% and 3.37% in 3.1; the view policy costs about +0.2 points on NV-3D clean (not significant).

Limits of the hidden-volume term: it is one empirical constant; about 80% of the item-to-item variation in the excess is unexplained; it over-corrects truly flat-bottomed objects; the MF3D gain disappears above about 1.6 mm.

### 3.3 Pose drift

With true poses the drifted scans score about 4%, so the gap was camera pose error. The old feature-based correction reached only 7 of 99 scans because single food items have too little texture.

Pose refinement (`pose_refine.py`, default on) registers all views jointly from depth, adds a silhouette-consistency term from the instance masks for in-plane position, and accepts the result only if held-out object-region consistency improves. It accepts 0% of clean scans and 96-100% of drifted ones. Median pose error on NV-3D drifted: vertical 3.4 mm to 0.2 mm, horizontal 5.0 mm to 1.3 mm, rotation 0.89 to 0.34 degrees. Settings were tuned on the dev half of NV-3D drifted only.

### 3.4 Stress tests added by the verifier (final default)

| Condition | NV-3D | MF3D held-out |
|---|---|---|
| Fresh, independent drift draw | 4.06% | 3.09% |
| Drift at 1.5x magnitude | 4.68% | 5.91% |
| 5 mm correlated noise, no drift (see section 10a for how this compares to measured phone noise) | 4.85% | 4.90% |
| 5 mm correlated noise + drift | 8.48% | 8.04% |

Drift plus realistic depth noise is the realistic phone case, and the default does not hold there.

### 3.5 Noise-adaptive refinement (opt-in `noise_adapt`, verified on fresh seeds)

Diagnosis: at 5 mm noise the silhouette term's fixed 1.5 mm tolerance makes the solver shrink the object by 1.3-1.9 mm radially, and the acceptance check refuses 14-16% of good refinements. The fix estimates each scan's depth noise from its own depth maps and scales the solver's gates, weights, silhouette tolerance and acceptance threshold by it. At or below 2.8 mm nothing changes (bit-identical poses).

Held-out evaluation, frozen code, fresh drift and noise seeds (`results/nv3d/e2e/noise_adapt_final_tables.md`):

| Set, 5 mm noise + drift | n | Default | Noise-adaptive | Change [95% CI] | True poses, same noise |
|---|---|---|---|---|---|
| NV-3D test half | 41 | 9.22% | 4.39% | -4.83 [-8.46, -1.14] | 4.23% |
| NV-3D all | 99 | 8.21% | 4.70% | -3.52 [-5.66, -1.41] | 4.30% |
| MF3D held-out | 63 | 9.17% | 5.37% | -3.80 [-6.35, +0.94] | 5.39% |
| MF3D all | 125 | 7.78% | 5.23% | -2.55 [-4.57, -0.37] | 5.20% |

Clean, noise-only and low-noise drift rows are identical to the default (largest change -0.13 points). The result is within 0.4 points of true poses on every row. MF3D at 5 mm noise stays at 5.2-5.4% even with true poses: that is the carve's own bias at that noise level. It will become the default after the real-scan check (section 10).

### 3.6 Speed

Refinement raised per-scan time from about 20 s to about 3 minutes. Exact optimisations (batched neighbour queries, skipping the final fit when the check has already refused) bring a real scan to about 2.3 minutes and clean benchmark scans to about 2.3x faster, with bit-identical poses and zero changed volumes on six evaluation sets. Approximate modes reach 4-5x but move drifted medians by about a point, so they stay opt-in.

## 4. Plated multi-item scenes

### 4.1 Real `run_meal`

| Version | v3 (dev), per item | v3, dish total | v4, per item | v4, dish total |
|---|---|---|---|---|
| Previous default (carve stack only) | 64.9% | - | 54.1% | - |
| Final default (refinement, support, dish surface, view policy) | 36.7-37.0% | 45.1% | 44.6-45.4% | 23.2% |
| + bowls fitted as a surface of revolution | 23.8% | 16.1% | 39.3% | 19.1% |

Counting unmatched (mostly merged) items as 100% error: v3 24.8%, v4 42.0%. v4 has been looked at many times and is no longer a pristine held-out set. The v3 and v4 rows for the bowl fit predate its wall guard; the guarded numbers are being read back (section 10).

Where the gap to the harness comes from (v3, one harness input substituted into `run_meal` at a time): the dish is dominant (ground-truth dish support takes bowls from 62% to 26% and the scene total from 45% to 14%); not merging items -4.0 points (n.s.); sauce as a thin layer -4.0 (n.s.); ground-truth point labels +3.0 (n.s.); SAM 3 masks versus ground-truth masks: no difference (43.9% vs 44.6%). (Superseded for the bowl-fit pipeline; see the dish decomposition in section 10.)

v4 by subset (final default): mid-size 29%, rigid 32%, large 33%, soft or piled 34%, plates 40%, isolated 44%, stacked 46%, bowls 48%, small items 89%, toppings and sauces 89%, leafy greens about 1,000% (ground truth is the solid volume of the leaves, 11 times smaller than the occupied space the scan measures).

Plated error-attribution ladder on `run_meal` (174 dev scenes, strict, 2026-11-30, `results/plated_volume/LADDER.md`): GT masks B 25.5% [22.1, 28.4] -> all run-level oracles (GT dish, poses, noise-free depth, shell 0) 16.3% -> + GT partition of the scene total 10.3% [8.9, 13.3]; GT dish alone 0 pp, noise-free depth -3.7 alone / +7.1 when removed; SAM 3 (C1) 31.3% -> 20.0%, mask term +3.7 to +5.7 pp. No realistic non-oracle stack reaches 10%.

Explicit dish model (`--dish-subtract`, SAM plate/bowl points -> full dish -> curved floor; the dish study in RESEARCH_HISTORY.md (tag `archive/pre-cleanup-2026-12-01`), 2026-11-30): TEST (158 v3-train scenes, GT masks, frozen once) strict median APE 28.1 -> 27.1 (-1.0 [-2.7, +1.4]), not adopted, opt-in. GT dish on TEST +0.5 [-3.1, +3.7] (dev v3 +1.1, v4 -1.0): the dish is no longer a lever after the revolution-bowl fix; single-item NV-3D/MF3D unchanged (0 of 404 scans differ).

### 4.2 Evaluation harness (ground-truth masks, item definitions and dish surface)

| Method | v4 (177 items) | v3 test (60) | v4 novel categories (102) |
|---|---|---|---|
| Shipped default | 29.1% | 27.7% | 25.7% |
| Geometric full stack (refinement, shell model, amodal fill, sauce layer) | 23.7% | 16.2% | 22.1% |
| Learned correction model | **14.7%** [11.8, 18.5] | **13.8%** | **11.1%** |
| Learned, no food-kind input | 17.6% | 19.1% | 15.7% |

**Learned model.** Gradient-boosted regression on 101 geometric and context features, correcting the carve volume; trained on 726 simulated scenes / 2,435 items (zero asset-leakage violations); frozen, each held-out set scored once. On v4 mean APE falls from 116% to 26% and the share of items within 5 / 10 / 20% goes from 15 / 26 / 43% to 21 / 36 / 60%. Subsets (geometric stack to learned): isolated non-leaf 7.8 to 5.4%; stacked 25.1 to 16.0%; small 50.4 to 27.9%; leafy 969 to 29.8%; toppings 28.5 to 42.8% (worse).

Why it stops at about 15%: the learning curve predicts 14.5% with twice the data and 12.6% with ten times; a 3D network was 2-3 points better on validation but is not deployed; items with similar observable features differ in true volume by 8-10% (3.4-4.7% when extrapolated to identical features). It must not be applied to single items (ungated it makes MF3D 7.8% and NV-3D 10.7%); a contact gate leaves them untouched. It has not been run on real `run_meal` output or on real scenes.

### 4.3 What limits plated scenes

**Ceiling with ground-truth shapes (v3 validation, 75 items):**

| Method | Median APE |
|---|---|
| Vertical columns | 21.7% |
| Geometric full stack | 15.2% |
| Learned model | 13.1% |
| Nearest-visible-surface partition (no model) | 12.4% |
| SAM 3D shapes, 3-view consensus | 12.3% |
| Ground-truth shapes placed from the visible surface | 8.9-9.6% |
| Ground-truth shapes at true positions | 8.6% |

Even with every item's exact shape and pose the error is 8.6% (stacked items 13-17%), while the dish total is 0.992 of truth and mis-assignment between items is 0.2%. Hidden shape and separation are not the main limit; per-item measurement of the pile is. What that 8.6% is made of is under investigation (section 10).

**Things tried that did not help:**
- SAM 3D as a hidden-shape prior, two designs. Carve-first fusion was worse than the existing amodal fill on v4 (31.9% vs 24.6%) and on single items even the ground-truth mesh as prior did not beat the one-number footprint correction. Scene-level composition tied a model-free rule. The old "-13% SAM 3D bias" was mostly a scale problem (visible-surface fit: -2.7%).
- Extra low-elevation views: low views alone make carving worse (25.7% to 35.5%); standard plus low is not significantly better (20.0% to 18.9%, [-3.4, +3.2]).

**Separating touching items.** Volume assigned to the wrong item across a boundary (median / 90th percentile of item volume): vertical columns 1.1 / 21.1%; SAM 3D 0.8 / 13.2%; nearest visible surface 1.0 / 8.9%. The typical boundary error is small under every rule; the nearest-surface rule mainly removes the tail. It is implemented in the real pipeline as opt-in `--partition nearest` (290 tests pass) but is not yet benchmarked there, and on the one real scan where it fired (two items side by side, not stacked) it made both worse (kiwi 11.5% to 28.2%).

### 4.4 What the literature says (research summary, `results/PLATED_RESEARCH.md`)

- Nobody verified reaches 5% per item on real plated multi-item meals. The frontier is about 15-25% per item (21% in MetaFood 2025; 19% for goFOOD with a reference card).
- The 1-3% results in the literature are one food object per scene.
- Dish-level mass by learned regression reaches 9-14% on Nutrition5k, against 41% for nutritionists and 53% for non-experts.
- The best systems rely on dish-level targets, a known scale, learned class priors and weighed before/after capture. None recovers the hidden base of a pile from geometry.
- Recommended target for plated meals: dish-total and per-food-class volume as the headline, per-item as a diagnostic, piles and leaves scored against bulk (envelope) volume.

## 5. Real scans

Two scans of one meal (kiwi 90.5 mL, sweet potato 252 mL; truth is mass divided by a handbook density).

| Poses | Variant | Kiwi 212836 | Sweet potato 212836 | Sweet potato 213105 | Kiwi 213105 | Median APE |
|---|---|---|---|---|---|---|
| Raw ARKit | carve stack only | +3.1% | +12.0% | +2.0% | +3.9% | 3.5% |
| Refined | carve stack only | +34.1% | +15.4% | +12.3% | +17.6% | 16.5% |
| Refined | + local support | +6.3% | -6.0% | -1.8% | +2.1% | 4.0% |
| Refined | + local support + halo fix | -1.0% | -6.6% | -4.8% | -1.4% | 3.1% |
| Final default | refinement + support + dish surface | +11.5% | +2.9% | +1.1% | +4.1% | 3.5% |
| Current HEAD (bowl guard, plate clip) | | | | | | 2.1% |

What was found: the food sits on a plate or towel 4-11 mm above the fitted table plane (3-7 mL per millimetre on these items); LiDAR depth bleeds 1-2 pixels past object edges; raw ARKit pose error erodes the object by about as much as those add, which is why the raw-pose result looked accurate. ARKit confidence maps carry no information about the bleed.

No accuracy figure on real data can be claimed: one meal, two scans, four items, truth from handbook density.

## 6. Mass and calories

MetaFood3D, 290 objects with weighed mass (`results/error_budget/MASS_BUDGET.md`):

| Configuration | Median mass error (held-out 147) |
|---|---|
| Full pipeline | 21.5% |
| True volume + correct name (density table alone) | 14.3% |
| True density (volume error alone) | 4.9% |

Share of mass-error variance: density table 57%, wrong name 39%, volume 4%. With perfect volume and names the floor from within-food density variation is about 10%. Names match 69% of the time; a wrong name costs a median 29% of mass. Calorie error is essentially mass error (about 30%). The largest remaining table bias is packing: whole produce is given cup-of-chunks densities. The leaf rule was switched from solid to bulk and eight density rows were added from published sources; held-out mass error did not change measurably. Real scans: mass within -0.8% to +6.2% on the four items.

## 7. External datasets (`results/DATASETS_SURVEY.md`)

Ranked: Madima23 (real iPhone LiDAR on 20 meals with per-item reference meshes); ARKitScenes (LiDAR paired with laser depth, for a fitted noise model); Nutrition5k overhead RGB-D (5,006 real plates with mass; already run once in October, `results/n5k/`); Foodkit/VolE (21 items with water-displacement volume, no depth); Food Portion Benchmark (weights, 138 classes). No public dataset has real orbit scans of plated food with measured per-item volume; the survey gives a 20-plate capture protocol.

## 8. Flags

| Flag | Effect | Status |
|---|---|---|
| (none) | Carve stack, pose refinement, local support, dish surface, view policy | Default |
| `--carve-legacy` | Pre-crash pipeline, exactly | Legacy |
| `--no-pose-refine`, `--no-support-local` | Switch those stages off | Off switches |
| `--pose-refine-kw '{"noise_adapt": true}'` (merged with the default kwargs) | Noise-adaptive refinement | Opt-in, verified; default pending |
| `--partition nearest` | Nearest-visible-surface split of hidden pile space | Opt-in, not benchmarked |
| `--amodal-fill CKPT` | Learned hidden-volume fill for touching items | Opt-in |
| `--sauce-layer-mm` | Sauces as a thin layer | Opt-in, unvalidated on real sauces |
| `--halo-fix`, `--mask-carve`, `--mask-evidence` | Depth-halo repair, silhouette carving | Opt-in; mask carving is fragile |
| `FOODSCAN_GRAVITY_GATE_MODE=shrink` (env) | Smooth gravity-levelling fallback instead of the 2-degree cliff | Opt-in; improves MF3D drifted, outside the no-regression band |
| `--carve-shell-mm`, `--carve-shell-taper-mm`, `--carve-margin-cap-mm`, `--carve-gate-centre all` | Legacy and diagnostic controls | Diagnostic |

Tests: `cd pipeline && python -m pytest tests -q` with the pyenv Python 3.10.9 gives 314 passed, 22 skipped at the last full run (2026-11-12). On this laptop run it through the shared capped runner; uncapped parallel suite runs overloaded the machine twice.

## 9. Caveats to carry into the thesis

- All benchmark evidence is simulated. The legacy simulator's depth noise is the wrong shape rather than simply too small: real noise is about 1.8 mm within a frame and smooth, the ~5 mm figure is mostly per-frame offset from pose error, and real depth bleeds at edges without being flagged (section 10a).
- Medians hide tails: 51-79% of single-item scans are individually under 5%, and the 90th percentile is 11-31%.
- The drifted gain is pose refinement. Local support, the dish surface and the view policy contribute 0 +/- 0.5 points on single-item benchmarks; the dish surface never fires there.
- The hidden-volume term is one fitted constant; fitting it on the held-out half alone and testing on dev was worse than the legacy default unless the procedural shapes were pooled in.
- The NV-3D dev/test split is by item, not category. NV-3D "volume" is mass divided by an assumed class density, so it cannot test density.
- Exclusions are inherited conventions: 9 MF3D bowls and 6 NV-3D open meshes.
- Synth v4 is not pristine; unmatched items are dropped from plated medians unless stated; about 46% of v4 items share procedural generators with training data.
- Runtime is about 2.3 minutes per real scan on one laptop core.

## 10. Results that landed after the sections above (2026-11-12)

These supersede the "pending" notes in sections 3.5, 4.1 and 4.3. The SAM 3 work and the v5 held-out run have since completed (subsections below and 10a). Sources: `results/error_budget/HONEST_METRIC.md`, `results/samlift_split/`, `results/samprompt/README.md`, `results/synth_v5/README.md`.

**Learned correction trained on real `run_meal` output** (`results/error_budget/RUNMEAL_LEARNED.md`). Trained on the real pipeline's output for 820 simulated scenes (SAM 3 masks), frozen, scored once on a freshly generated held-out set (new seed, 89 scenes, assets never used in training).

| Set | Items | `run_meal` | With correction | Change [95% CI] |
|---|---|---|---|---|
| Fresh held-out, per item | 245 | 25.2% | 17.2% [14.2, 20.9] | -8.0 [-14.6, -3.0] |
| Fresh, unseen categories | 81 | 20.8% | 17.2% | -3.6 [-12.1, +1.8] |
| v4 (not pristine) | 160 | 34.5% | 19.0% | -15.5 [-23.4, -4.8] |

Strict per-item rescore (`results/error_budget/HONEST_METRIC.md`; GT items with no own prediction counted as 100% error; % of GT items missed): fresh 31.7% -> 20.9% (7.9% missed; paired -10.8 [-16.5, -4.8]); fresh unseen categories 23.7% -> 21.5% (8.0% missed; -2.1 [-10.2, +3.9], not significant); v4 test 44.0% -> 21.6% (12.1% missed; -22.4 [-35.0, -13.0]). The published numbers above are group-sum per kept item, not oracle-allocated, so they were not inflated; the strict figures are higher because they charge the missed items.
| Fresh, per food class on the dish | - | 27.0% | 16.3% | -10.7 [-16.3, -3.3] |
| Fresh, dish total | 89 scenes | 11.4% | 9.6% | not significant |

Without the food name the gain is not significant (23.9%); names here are oracle names. Calibrated 80% intervals cover 79.5% out of fold and 86% on the fresh set; flagging the least certain 22% leaves 16.4% on the rest. Single-item scans are bit-identical with it enabled (gate: two or more items). It runs as a post-processor (`python -m synth_learn.apply`), is version-locked to the pipeline snapshot it was trained on, and has not been run on real plates. If each dish total were known exactly the per-item error would be 11.6%.

**Ceiling decomposition** (`results/amodal_scene/README.md`). The ground-truth-shape ceiling is 8.4% after a half-voxel bug fix. It is two opposite errors that cancel in the median but not per item: the measured top surface sits about 6.5% low and noise erodes 2.7% more, while the carve margin leaves a shell of about +8%. With true poses, noise-free depth, finer voxels and the true envelope together it is 5.1%. Benchmark labels are not the cause (mesh volume / stated volume has median 1.003). The dish is by far the largest term whenever it is not given (estimated flat dish in an otherwise all-oracle setting: 30%).

**SAM 3D on held-out plated data:** 19.6% (v3 test) and 17.2% (v4), against 13.4% and 14.4% for the learned model on the same items. Closed.

**Separating touching items.** The nearest-visible-surface rule helps items in a pile (51.7% to 11.1% on dev) and hurts items that only touch at the side (8.8% to 13.6%). In the real pipeline `--partition nearest` now fires only when two items overlap in plan view by at least 1.6 cm2 (set on v3). Result: per-item median neutral (v3 val+test 23.8% to 20.3%, CI touches zero; v4 -2.3 [-7.7, +1.1]), scene total slightly better (v4 19.2% to 17.0%). It stays opt-in. A learned separator (owner AUC 0.987) halved partition error on v4 but did not generalise on v3 test.

**Instance-aware merging** (`--merge instance`, opt-in). Touching same-name items stay separate when the 2D masks consistently show two instances. Matched items rise (v4: 162 to 172 with ground-truth masks, 117 to 125 with SAM 3) with almost no extra splits, but scene totals shift slightly on v3, so it is not the default. A bug was fixed on the way: `--sam-masks` runs had been loading ground-truth masks, so earlier "SAM 3" synth rungs through `run_meal` were ground-truth-lifted. (On the 174-scene dev set with replayed SAM 3 masks: 329 to 360 matched, median APE unchanged; see the SAM 3 segmentation subsection.)

**Final guarded plated numbers through `run_meal` (no flags):** v3 24.3% per item (16.1% scene total), v4 39.7% (19.3%); with unmatched items as 100% error, 25.0% and 43.5%. Strict per-item rescore (HONEST_METRIC.md) gives the same 25.0% and 43.5% (4.9% and 7.4% of GT items missed); the 24.3% and 39.7% are per-id numbers with no oracle allocation (no ids merged in these runs). The bowl wall guard and plate-clip gate leave all 551 MF3D and NV-3D scans bit-identical to the pre-bowl baseline, and analytic shapes return to baseline.

**Noise-adaptive refinement on real scans, and frame anchoring.** On real scan 212836 the adaptive mode exposed a bug: the refinement solve was free in a global rigid transform, and the whole camera set tilted 3.3 degrees off gravity, which switched carving off. Refined poses are now anchored to the input frame (default on, both modes; relative poses and simulated gains unchanged; 3 new tests). With carving working, the adaptive mode on that scan is 2.6-3.6 points worse than default (kiwi +12.8% vs +9.2%, sweet potato +5.1% vs +2.5%), while simulation says it is 3-5 points better under noise and drift. Four items cannot settle it, so `noise_adapt` stays opt-in.

**Test suite at the final commit (`82f80d95`):** 297 passed, 22 skipped.

**Dish decomposition and levelling (2026-11-12).**

Dish decomposition. Synth v3 val+test (dev data, not held-out), 50 scenes, 134 matched items, real `run_meal`; dish support swapped per variant. Median per-item APE (signed where given). R2 = current default; GTSURF/GTFLAT = oracle ground-truth dish surface (full / flat-bottom); RING, TABLE = no dish model. Output: Bouchet `resume_dish/out/head_v3`, aggregator `pipeline/eval/dish_decomp_report.py`.

| Dish type | n | Default | GT surface | GT flat | Ring | Table |
|---|---|---|---|---|---|---|
| Deep bowl | 37 | 26.9% (-4.1) | 29.9% | 30.0% | 58.4% | 58.4% |
| Shallow bowl | 11 | 13.8% (-12.7) | 9.9% | 6.8% | 74.2% | 74.2% |
| Round plate | 38 | 23.3% (-5.0) | 29.8% | 34.9% | 37.4% | 35.7% |
| Square plate | 38 | 31.2% (-8.0) | 28.1% | 29.7% | 40.9% | 44.1% |
| Scanned plate | 8 | 44.0% | 45.3% | 44.8% | 43.3% | 38.8% |
| Scanned bowl | 2 | 211.5% | 274.4% | 295.4% | 725.4% | 725.4% |
| All | 134 | 24.8% (-8.0) | 27.7% | 29.0% | 51.9% | 51.6% |

With the surface-of-revolution bowl fit, the dish model is no longer a major term in `run_meal`: an oracle dish surface does not beat the default overall (the earlier "dish is dominant" finding in 4.1 predates the bowl fit and is superseded for `run_meal`). The default beating the oracle on deep bowls and round plates with a negative signed error suggests remaining errors cancel against the dish estimate, so this does not show the default dish is exact. Only shallow bowls gain from an oracle (13.8% to 6.8%, n = 11). A symmetric dish model was therefore not built. The remaining plated gap is elsewhere (segmentation and per-item measurement of piles).

Levelling cliff. Below a 2-degree gravity tilt the frame was levelled and above it the code fell back abruptly. New `gate_mode` in `volume.py` (`hard` = old behaviour and default, `shrink`, `soft`, `fit`); opt-in via `FOODSCAN_GRAVITY_GATE_MODE=shrink` or `gate_mode=` (no `run_meal` flag). Median APE, default config:

| Set (n) | hard (default) | shrink | soft |
|---|---|---|---|
| NV-3D clean (99) | 2.173% | 2.173% | 2.173% |
| MF3D (290) | 3.924% | 3.924% | 3.924% |
| NV-3D drifted (99) | 4.231% | 4.263% | 3.936% |
| MF3D held-out, drifted (63) | 4.507% | 4.132% | 4.639% |

`shrink` improves MF3D drifted (mean 10.16% to 8.30%; one fallback scan moved 117 points) but moves the median more than the 0.1-point no-regression band, and it shifts refined poses slightly (a pose regression test pins `hard`), so it stays opt-in. `soft` regresses one drifted set. Output: Bouchet `resume_dish/lvl/out`. Tests at this point: 314 passed, 22 skipped.

**SAM 3 segmentation losses on plated scenes (2026-11-12, dev only).** Detections were dumped once per scene and replayed through `run_meal` (`--sam-replay`, `pipeline/foodscan/sam_replay.py`); replay reproduces live SAM per-item volumes exactly (8 scenes). Dev set: 174 scenes (training subset + v3 val), 552 scored items. v4 test and v4 novel are reserved: a default replay was run on them as a sealed baseline and not inspected.

| | Alone | Merged, same name | Merged, other name | Unmatched |
|---|---|---|---|---|
| SAM 3 masks | 329 | 48 | 166 | 9 |
| Ground-truth masks | 518 | 26 | 0 | 8 |

Almost all of the SAM loss is items merged with a differently named neighbour (one "white rice" item owning rice and dal; one "lasagna" item owning five items). A first check suggests the SAM masks already span several items in 2D, which would put the cause in prompting and masks rather than the 2D-to-3D linker; this is unconfirmed (job output not yet read).

| Variant (dev, 552 items) | Matched alone | Merged items | Median APE |
|---|---|---|---|
| Default | 329 | 214 | 23.8% |
| `--merge instance` | 360 | 183 | 24.4% |
| `--linker repair` | 306 | 238 | 23.4% |

No APE difference is significant (paired CIs span zero). The prompt-side split was tried (`--mask-split`, below) and did not help. Tools: `pipeline/eval/samlift_{dump,run,report,lost,merge,rawcheck}.py`.

**Correction (strict rescore, `results/error_budget/HONEST_METRIC.md`).** The earlier per-GT-item paired tables (samlift_report tables 3 and 4, samlift_freed 16.9 vs 33.7) used oracle proportional allocation of a merged item's volume to its GT members, which flatters merges. The per-kept-item medians in the table above (23.8 / 24.4 / 23.4) are group-sum and stand. Strict rescore on the same 174 dev scenes (each kept item scored in full against one GT item, unowned or blob-covered GT items = 100% error):

| Variant | Strict median APE | % GT missed | Predicted items only | Group-sum |
|---|---|---|---|---|
| Default | 44.2% [38.1, 54.6] | 23.9% | 27.6% | 23.8% |
| `--merge none` | 34.3% [29.8, 37.8] | 9.2% | 29.7% | 27.5% |

`--merge none` vs default, paired strict: -9.9 [-18.2, -5.6]. The win comes from missing fewer items, not from better volumes: on items that get a prediction it is worse (29.7 vs 27.6) and by group-sum it is worse (27.5 vs 23.8). The 2D pre-lift split (`--mask-split`, variants `sp_*`, `results/samlift_split/`) never beats default (best sp_mig +1.9 [-4.3, +7.0]; sp_msn +9.9 [+3.4, +22.2] worse). 2D split cues fail (splitcheck): depth splits 0 of 221 multi-item masks; colour separates at most 3% cleanly.

Recommendation: with SAM 3 masks, use `--merge none` if the metric is strict per-item error (opt-in, default unchanged); keep the caveat above, since it does not improve per-item volume or group-sum error.

**SAM 3 prompting (2026-11-12, dev only; `results/samprompt/README.md`).** Current setup: generic prompt "food" (kept at score >= 0.3), one prompt per item name simplified to its last two words (>= 0.2), aux plate/bowl/cup and cutlery prompts; the generic prompt does almost all the work (name prompts alone find 29% of items). 2D own-mask share (frame/item pairs where the dominant mask holds the item and nothing else), full dev 174 scenes: 76.8% with "food", 81.5% with "single food item" (+4.7 [+2.8, +6.7]). The prompt was chosen on a 40-scene subset of dev and then evaluated on all of dev, so this is not a clean estimate. A critic for "mask holds more than one food" reaches AUC 0.93 (learned, trained on synthetic training scenes) and 0.82 (Qwen2-VL-2B); re-prompting inside flagged masks adds about 1 point at best, so it is not worth its complexity.

Combo test through `run_meal` (dev, 552 items; fs = "single food item" dump, mn = `--merge none`, msn = `--merge samename`), median APE change vs default [95% CI]:

| Variant | Old metric | Strict | % GT missed |
|---|---|---|---|
| default | 23.8 | 44.2 | 23.9 |
| fs | 23.6 (-0.2 [-2.7, +1.5]) | 42.3 (-1.9 [-8.8, +3.4]) | 22.3 |
| mn | 27.8 (+4.0 [+0.4, +7.5]) | 34.3 (-9.9 [-18.2, -5.6]) | 9.2 |
| msn | 25.3 (+1.6 [-0.9, +3.8]) | 40.5 (-3.7 [-8.3, -0.8]) | 18.3 |
| fs+mn | 27.7 (+3.9 [+0.3, +7.7]) | 31.4 (-12.7 [-21.1, -7.8]) | 6.9 |
| fs+msn | 25.3 (+1.5 [-1.7, +4.4]) | 38.2 (-6.0 [-12.5, -1.3]) | 16.3 |

Best strict result is fs+mn at 31.4%. The gain comes from fewer missed items, not better volumes, and it leaves 195 orphan fragments (1569 mL) that dish totals do not assess. The prompt change alone is not significant under either metric. Cross-name merging is mostly not fixed by prompting (166 to 158 items merged with a differently named neighbour with fs). The sealed v4 test and novel sets have not been used for any of this.

Name-truncation bug, unfixed: `pipeline/foodscan/segment.py:92` (`simplify` keeps the last two words, so "mac and cheese" becomes "and cheese"). Whole-name prompting showed no significant 2D change (+1.1 own [-0.1, +3.4]) on the 40-scene subset.

Open decisions for the author:
- Freeze fs+mn and test it once on sealed v4.
- Fix `segment.py:92`.
- Retune iphone_v2 before trusting any stress number that uses it (10a).
- Consider fine-tuning SAM 3 on synthetic ground-truth masks (planned in `docs/model_survey.md`, never run).
- Whether to report dish totals and per-class volume as the plated headline; whether to capture about 20 real plates with measured volumes; which external datasets to bring in.

## 10a. Realistic phone depth noise and the v5 benchmark (2026-11-12)

Noise fit. Fitted on our 7 usable real scans (all iPad; scans 201428, 201507, 201530 dropped as mostly confidence 0), per frame against each frame's own RANSAC table plane. ARKitScenes was not used: its laser ground truth is room-scale (1-4 m) and does not transfer to 0.3-0.5 m tabletop noise.

| statistic | real (n=7) | legacy sim, v4 Blender (n=8) | `iphone_v1`, v5 smoke (n=5) |
|---|---|---|---|
| within-frame sigma (mm) | 1.78 | 3.16 | 2.47 |
| 3-pixel high-pass part (mm) | 0.24 | 1.44 | 0.30 |
| autocorrelation, lag 1 / lag 8 | 0.97 / 0.71 | 0.87 / 0.48 | 0.89 / 0.63 |
| confidence 0 / 1 / 2 share | .009 / .040 / .951 | .048 / .138 / .820 | .033 / .026 / .940 |
| edge ramp (bridged fraction) | 0.83 | 0.38 | 0.79 |
| edge bleed outside mask (px) | 0.33 | - | 1.12 |
| sigma against a global plane (mm, median over scans) | 5.14 | 5.61 | 4.7 |
| per-frame offset SD (mm, median over scans) | 3.36 | 2.53 | 3.28 |

The real values for the last two rows (5.14 and 3.36 mm) are reproduced by `pipeline/eval/global_plane_stats.py` (output `results/synth_v5/global_plane_stats.json`). The legacy values (5.61 and 2.53 mm) come from the 24-scene floor audit (`results/error_budget/floor/depthstats_synth_v4.json`), not from the 8 v4 scenes used in the other legacy rows.

Findings: real in-frame noise is a smooth field, not white; the "about 5 mm" real-noise figure used in sections 3.4, 3.5 and 9 is mostly per-frame offset and tilt from pose error measured against a global plane, with only about 1.8 mm within a frame. The legacy simulator had too much pixel-level noise and flagged object edges as confidence 0, which hid depth bleed from carving; real confidence does not flag edges. Noise grows with incidence angle (sigma = 2.0 mm x sqrt(1 + ((incidence - 45 deg)+ / 15.7 deg)^2)) and has no depth trend over 0.2-0.65 m. Remaining mismatches: edge bleed on rendered scenes is too wide (1.12 vs 0.33 px; `edge_sigma_px` likely needs about 1.0), confidence 0 is 3.3% vs 0.9%, and per-frame tilt from pose error is about half of real in the v5 smoke (median 0.56 vs 1.03 degrees). The split of noise into world-fixed / per-frame / image-fixed parts (0.3 / 0.4 / 0.3) is assumed, not identified by the data. Profile: `LidarParams.for_profile("legacy" | "iphone_v1")`, `synth.batch --noise-profile iphone_v1`; legacy output is bit-identical to before (golden test).

v5 split. No unused procedural generators existed (training used all 48), so 29 new generators (23 fills, 3 toppings, 3 greens) and 12 meal templates were added (`synth/foods_v5.py`, `--v5-foods`); they share geometry code families and consistency classes with training. Disjointness check against the 820 training scenes (`python -m eval.v5_split check --strict-generators --strict-templates`): 0 mesh, 0 generator and 0 template overlap. Meshes do overlap the earlier held-out sets (only 18 never-trained meshes exist; v4 and fresh used 17). HDRIs, tables and dish kinds are shared with training.

Smoke batch: 5 scenes, 16 items, rendered on one GPU in 28 minutes with no failures, and run through `run_meal` with ground-truth masks and with SAM 3 masks. Per-item errors 12-93% on ground-truth masks (per-scene medians); large SAM errors are mostly merged same-name items and thin soups. Five scenes say nothing about accuracy. Estimated cost: 150 held-out scenes about 14 GPU-hours plus 2.5 h of `run_meal`; 2,000 training scenes about 187 GPU-hours plus 30 h.

**`iphone_v2` and the 150-scene held-out v5 run** (`results/synth_v5/README.md`, `HELDOUT_V5.md`, `STRESS_IPHONE.md`, `sensor_table_v2.md`, `sensor_table_v2_150.md`). `iphone_v2` is `iphone_v1` with edge sigma 1.5 to 1.2 px, min range 0.18 to 0.12 m, dark/specular drop probability 0.3 to 0.1 and per-frame rotation step 0.05-0.2 to 0.3-0.9 deg rms; tuned on 5 scenes. The 150 held-out scenes (seed 5, 509 scored GT items) have 0 mesh, generator and template overlap with the 820 training scenes. A generator bug (`spec_hard.py`, eager default in `next(..., GREENS[3])`, 28 of 150 scenes) was fixed.

IMPORTANT CAVEAT: `iphone_v2` is NOT validated. The 150-scene check (`sensor_table_v2_150.md`) has 18 of 29 statistics inside the real range, and the tuned ones miss: per-frame tilt 1.72 deg vs real 1.03 (max 1.45); sigma against a global plane 8.3 mm vs real 5.14 (max 6.5); edge bleed 0.05 px vs real 0.25-0.40. It is too harsh on pose rotation (about 1.7x too much) and too sharp at edges. Every number below that uses `iphone_v2` is therefore a pessimistic bound, and the legacy 2 mm numbers (sections 3.1-3.4) are optimistic. Single-item accuracy under realistic noise lies between the two and is unresolved. It needs a retune (rotation step about 0.2-0.5 deg, edge sigma about 1.4) validated on scenes not used for tuning. It was not retuned because that would fit to the check.

Single-item stress test with `iphone_v2` (median APE, same objects and trajectories as the 2 mm scans; pessimistic bound, see caveat):

| Set | n | legacy 2 mm | `iphone_v2` default |
|---|---|---|---|
| NV-3D clean | 99 | 2.17% | 9.25% |
| NV-3D drifted | 99 | 4.06% | 7.82% |
| MF3D held-out clean | 63 | - | 5.33% |
| MF3D held-out drifted | 63 | 3.09% | 6.68% |

`noise_adapt` changes nothing (+0.00 to +0.08 points; the estimated noise is about 2.3 mm, below its 2.8 mm trigger). `shrink` is -0.29 [-2.13, +0.20] on MF3D drifted held-out, not significant.

Plated held-out, real `run_meal` default (no flags), 509 scored GT items, median item APE, scene-clustered 95% CI; strict = missed GT items count as 100% (largest-GT proxy):

| Masks | Old metric | Strict | Dish total |
|---|---|---|---|
| GT masks | 29.5% [25.1, 34.7] | 36.0% [30.2, 43.1] | 10.3% [8.4, 13.7] |
| SAM 3 masks | 25.3% [18.9, 30.8] | 80.0% [59.8, 98.2] | 11.4% [9.2, 15.7] |

With SAM 3, 33.2% of GT items are covered by merged blobs; items that got a prediction score 31.1%. Variants vs default (GT masks, paired): `noise_adapt` is worse (+2.6 [-0.0, +6.8] per item, strict +6.4 [+1.0, +9.9], dish total +2.9 [+0.5, +5.3]) and must not become the default; `shrink` -2.6 [-5.7, +0.1], not significant (strict -3.2 [-7.9, +0.4]). The learned correction on its own trained snapshot, GT masks: 30.3% to 21.1% (-9.2 [-12.6, -3.7]; strict 36.7% to 27.0%), dish total unchanged. It is refused on the current snapshot (code hash mismatch). The SAM 3 learned rows are invalid: the older snapshot's SAM runs kept 472 items and missed 7% of GT, identical to GT-mask runs, so they appear to have used ground-truth masks. There is no valid SAM 3 test of the learned correction on v5.

## 11. Where the detail is

| Topic | File |
|---|---|
| Carve pipeline reference | `results/CARVE_PIPELINE.md` |
| Error budget and oracle ladder | `results/error_budget/README.md` |
| Shell model, all views, gate centre | `results/error_budget/CARVE_FIXES.md` |
| Hidden-volume estimate | `results/error_budget/HULL_EXCESS.md` |
| Verification (carve stack; final default) | `results/error_budget/VERIFY.md`, `VERIFY_FINAL.md` |
| Final defaults | `results/error_budget/FINAL_DEFAULTS.md`, `REAL_AND_DEFAULTS.md` |
| Pose refinement, speed, noise robustness | `results/nv3d/e2e/POSE_REFINE.md`, `noise_adapt_final_tables.md` |
| Plated scenes in `run_meal`; partition | `results/error_budget/PLATED_RUNMEAL.md`, `PARTITION.md` |
| Synth harness, hidden volume | `results/error_budget/SYNTH_STACK.md`, `SYNTH_HIDDEN.md` |
| Learned model | `results/error_budget/synth_learn/` |
| Scene composition and separation | `results/amodal_scene/README.md` |
| SAM 3D | `results/sam3d_real/improvements/FILL_FIX.md`; SAM 3D fusion write-up in RESEARCH_HISTORY.md (tag `archive/pre-cleanup-2026-12-01`) |
| Mass budget | `results/error_budget/MASS_BUDGET.md` |
| Plated research and plan | `results/PLATED_RESEARCH.md` |
| Datasets | `results/DATASETS_SURVEY.md` |
| Phone noise model and v5 | `results/synth_v5/README.md`, `HELDOUT_V5.md`, `STRESS_IPHONE.md` |
| Honest (strict) per-item metric | `results/error_budget/HONEST_METRIC.md` |
| SAM 3 mask splitting | `results/samlift_split/` |
| SAM 3 prompting | `results/samprompt/README.md` |
| TrueDepth (front camera) odometry and volume path | `results/truedepth_odometry.md` |
| Merge of `resume-precrash` into `nov-checkpoint`, conflict log and reproduction | `results/main_path/MERGE_VERIFY.md` |
| Main path on Bouchet: oracle geometry gate (3.368 / 2.173 %, bit-identical with `poses=arkit`) and the two real scans end to end | `results/main_path/README.md` |
| Demo-day runbook (Duo, deploy, server, app, timeline, fallbacks, troubleshooting) | `docs/demo_runbook.md` |
| LiDAR vs TrueDepth mass error on weighed foods (**PENDING USER SCANS**, template only) | `results/main_path/MODES.md` |
| SAM 3 LoRA benchmark: README with the v5 confirmatory result (strict median APE paired +2.5 [-3.0, +5.8], merges roughly halved, DO NOT ADOPT), decision, failure analysis; pre-registration, stock baseline, training runs | `results/sam3_lora/README.md`, `PREREG.md`, `BASELINE.md`, `TRAINING.md` |
| E1 simulated user hints and clarification questions, MF3D held-out single items, CPU only (H1 names worse than H0 under assumed noise, +5.3 kcal APE [0.0, +12.8]; oracle-name gap n.s.; ask-when-uncertain beats random by -4.8 [-7.7, -0.4]; kcal GT circular; pre-registered) | `results/user_hints/E1_RESULTS.md`, `E1_PREREG.md`, `DESIGN.md` |
| E1b user-hint follow-up, dev-only development, MF3D single items, CPU only (generic-guard fusion removes E1's typed-name harm, +5.3 -> -0.6 kcal points held-out; question selection (VLM confidence, FNDDS margin, EVOI, top-k) gives no significant gain over never asking, pick -1.1 [-6.1, +4.6] on a held-out second look; hindsight 12.6 remains unreached; simulated users, kcal GT circular) | `results/user_hints/E1B_RESULTS.md`, `E1B_PLAN.md` |
| ADOPTED: E1b rule F1 (generic guard) in the app's rename path, ON by default, `SETTINGS["rename_fusion"]` switch (a generic or unresolvable rename keeps the VLM name for the density + nutrition lookup, display name stays the user's; shared code `pipeline/foodscan/name_fusion.py`, e1b imports it; evidence is simulated, single-item MF3D) | `results/user_hints/ADOPTED_F1.md` |
| Wrong-name signals for the clarification layer, MF3D 290 scans, Qwen3-VL-8B logprobs / 32 samples / per-view agreement / verifier (dev OOF AUROC of best set 0.791 vs B0 0.732, bar 0.832 NOT met; frozen model held-out 0.811 vs B0 0.739, third look descriptive; dev policy re-run no significant change; SigLIP not available, labels from this run's names after a control showed stored names are not reproducible) | `results/user_hints/NAMING_RESULTS.md`, `NAMING_PREREG.md` |
| Plated-scene VLM naming, naming only (no SAM), 174 dev scenes, first non-oracle plated naming, Qwen3-VL-8B (item recall 0.249 [0.205, 0.298], precision 0.308, first name correct 0.37 vs 0.68 on MF3D single items; names under-counted by 0.66; only 17.6% of VLM names replayable on the existing dev SAM dumps and those are almost all right names; frozen wrong-name detector out of domain AUROC 0.575 [0.495, 0.645], no transfer; 0.341 GPU-h; scorer is token-overlap on generator labels, so recall is a lower bound; no mass or seg claim) | `results/user_hints/PLATED_NAMING_RESULTS.md`, `PLATED_NAMING_PREREG.md` |
| Plated naming validation: semantic judge (kappa 0.907 vs hand labels), same-judge MF3D comparison (top name single-item plated 0.146 vs MF3D 0.479, lenient 0.562 vs 0.707), failure breakdown, 45-item recognizability audit, composed plated kcal with plated naming (C1 57.3 / 40.4), optimistic hint arm; 0.044 GPU-h | `results/user_hints/PLATED_NAMING_VALIDATE.md` |
| Plated naming improvement, NULL (pre-registered; 5 cheap variants dish / sv / desc / top3 / gcrop vs same-job base on 87 TUNE scenes, judged by the unchanged judge: base judge-yes recall 0.204, best variant top3 0.199, sv 0.186, dish 0.137, desc 0.035, gcrop 0.018; nothing beat base so no TEST run and nothing adopted; top3 alternatives lift top-3 recall to 0.252; judge and GT vocabulary limit what specific names can score; ~0.32 GPU-h) | `results/user_hints/NAMING_IMPROVE.md`, `NAMING_IMPROVE_PREREG.md` |
| Seg-upgrade C1 extra items diagnosed (EXPLORATORY, dev): 95 % are fragments / near-equal splits of a real item, only 2.6 % of dish volume, not the cause of the dish-total gap (oracle removal 16.00 vs C0 15.24); touching small-item floor `vt05` brings extras 1.11 -> 0.351 (< 0.405) keeping 81 % of the strict-median gain over C0 (-11.12 [-20.17, -5.59]) at +2.58 [+0.47, +4.44] vs C1 and own-item 79 % (selection optimism, not frozen) | `results/seg_upgrade/EXTRAS.md` |
| Robustness experiment 1, dev replays C0/C1/C3 stratified by scene condition (EXPLORATORY dev, CPU only): strict error driven by contact with a neighbour (C1 51.0 [43.1, 66.8] top vs 21.4 [18.8, 26.0] bottom touch tertile) and small items, not by item count, lighting or depth noise once adjusted; C1 gain over C0 concentrated in touching/small/heaped items (own-item +17 pts at 1-2 items to +40 at 7+), C3 gain small and uniform, on trained NV-3D meshes only; MODEL-BASED plated kcal estimate (independence assumed, MF3D density/name/kcal factors, not a measurement): C1 per item 52.3 % [44.9, 61.0], dish total 37.3 % [28.9, 46.7], perfect segmentation would save about 9 dish points, perfect density/name about 19 | `results/robustness/STRATA.md` |
| Generalization-safe settings grid (32 CPU-replay configs over 5 stages, grouped TUNE/TEST, worst-case rank + 1-SE vs default, TEST scored once; candidates only): only the seg arm C1 (single-food prompt, no merge) beat the default on every TUNE dataset by > 1 SE (-10.8 / -11.0 pp strict APE, SE 5.3), TEST -16.9 / -19.0 pp but CI includes 0 (few components), S not fresh, C1 adds ~1.09 extras/scene vs 0.17; V1 carve (AC-f), pose_refine on, mass (kind / 0.87 / 1.28), fusion F1 all stay; FLAT: shell model, view stride, S post rule, density fallback, F1 vs F2 vs F3; GPU knobs deferred, see the settings grid in RESEARCH_HISTORY.md (tag `archive/pre-cleanup-2026-12-01`) |
| Seg-upgrade v6 confirmatory (PRE-REGISTERED, sealed v6h, 150 scenes / 481 items, synthetic, oracle names; after Deviation 1, deploy omitted data/density, no score existed): Test A C1 vs C0 FAILS on A(c) extras +1.02/scene [+0.70, +1.38] vs bound +0.25 (own-item +0.362 [+0.298, +0.425], paired strict APE -38.95 [-64.99, -26.61], dish-total -2.89 all pass); Test B C3 vs C1 descriptive, all pass (extras -0.92, paired strict +1.14 [-4.02, +4.34]); strict median C0 73.8 / C1 34.8 / C3 36.0; own-item 44.3 / 80.5 / 90.9 %; verdict adopt C0, SETTINGS unchanged | `results/seg_upgrade/PREREG.md` |
| Food matching (name -> FNDDS entry, kcal/g, bulk density), NULL, nothing adopted (pre-registered; MF3D FNDDS-code retrieval + measured density + Nutrition5k text-only composites; TUNE 139 / TEST 151 category split; audit of 14 failure classes; opt-in bug-fix level L1 `SETTINGS["matching"]`, default stays L0: TEST VLM-name top-1 29.9 -> 29.9, density APE 14.7 -> 15.3 [+0.0, +1.2], downstream kcal mean 44.6 -> 37.9 but median -0.6 n.s.; idf scorer / state / composite levels worse; VLM arms V1 direct kcal +16.5 [+5.7, +28.3] worse, V2 retrieval + pick kcal 12.4 -> 9.3 n.s. (-3.2 [-8.5, +4.3]), V3 user hint n.s., V4 / V5 composition worse on single foods (+7.9 [+0.8, +16.0]); N5k dish kcal/g: lookup 17.6, V4 names-only worse 22.6, with true masses 13.5 vs 7.6 lookup arithmetic; no semantic embeddings available; 0.11 GPU-h; MF3D kcal GT circular; held-out half reused) | `results/food_matching/RESULTS.md`, `PREREG.md`, `AUDIT.md` |
| Food matching L1 ADOPTED as default `SETTINGS["matching"]="L1"` (a correctness fix to wrong table mappings, NOT a benchmark win: pre-registered rule not met; TEST VLM-name top-1 29.9 -> 29.9, density APE 14.7 -> 15.3 [+0.0, +1.2], kcal/100 g median +0.3 [+0.0, +5.5]; downstream MF3D TEST mass 19.6 -> 19.6, kcal mean 44.6 -> 37.9, median 27.1 -> 26.5 (-0.63 [-4.13, +0.00] n.s.); no regression with VLM names, oracle TUNE kcal mean 13.0 -> 17.2 only from the Corn_Stick label (dataset label = corn on the cob); fixed onion rings -> "Fried onion rings" 352, corn stick -> cornbread stick, donut / doughnut -> "Doughnut, NFS"; also fixed a stale `generic_per100g` cache across `set_level`: TUNE L1 downstream kcal 32.2 / 62.5 -> 30.3 / 61.7) | `results/food_matching/ADOPTED_L1.md`, `lookup_test_l1fixed.md` |
| Food matching L1b ADOPTED as default `SETTINGS["matching"]="L1b"` (generic FNDDS-lookup bug classes, pre-registered rules R1-R4 before scoring: substitute entries (meatless / imitation / substitute / vegetarian ...) and composite-dish entries for single-ingredient queries filtered, function words never the head noun, small common-food synonym table; fixes "chicken" -> "Chicken, meatless", "corn on the cob" -> "Ham sandwich on white", "bok choy" -> none, "squash" -> souffle, "sardines" -> sandwich; adoption rule = no regression vs L1 on MF3D oracle and VLM: TUNE VLM kcal/100 g median 16.7 -> 13.2 (-3.5 [-10.1, +2.8]), TEST VLM 12.4 -> 10.5 (-1.9 [-5.4, +0.0]), TEST top-5 oracle +2.7 [+0.0, +7.9] / VLM +1.4, top-1 and density unchanged, downstream kcal TEST median 26.5 -> 27.1 (+0.6 [-0.5, +4.2] n.s.), only 7 MF3D names change; TEST half reused; N5k ingredient APE TUNE 12.6 -> 12.6, TEST 10.5 -> 10.4, 16 names change, 3 worse (taco salad, mixed greens, pie crust), "chicken" now "Chicken, back" 298 (further from N5k 1.65); N5k decomposition database floor descriptive 11.1 -> 11.2 % median, unmatched rows 43 -> 37) | `results/food_matching/ADOPTED_L1B.md`, `L1B_PREREG.md`, `l1b_changes.md` |
| Measured density rows (level L1d, 15 rows from the FAO/INFOODS Density Database v2.0, per-row provenance; FAO has no entry for corn dog / taco / falafel / pancake / waffle / mango: D1 proxy names 285 -> 267 on N5k, 33 -> 32 on MF3D; PRE-REGISTERED, TEST once): NOT ADOPTED, opt-in `SETTINGS["matching"]="L1d"`: TEST VLM-name density APE 15.3 -> 16.4 (+1.2 [+0.0, +3.8]), downstream mass 19.6 -> 20.3 (+0.76 [+0.00, +5.71]); only 2 TEST categories touch a new row, one (cinnamon roll -> soft-roll 0.18) is a matcher mistake; TUNE no change | `results/food_matching/DENSITY_TABLE.md`, `DENSITY_PREREG.md` |
| Semantic FNDDS retrieval (all-MiniLM-L6-v2, precomputed description embeddings; arms S-b pure embedding, S-c L1 exact hits first + embedding, S-d + fixed rule rerank; PRE-REGISTERED, TUNE pick S-d, TEST once): NOT ADOPTED, opt-in module only. TEST VLM-name (MF3D, reused held-out) S-d vs L1: top-1 29.3 vs 29.9 (-0.7 [-5.3, +4.0]), kcal/100 g APE median 12.1 vs 12.4 (-0.3 [-4.6, +4.2]); oracle no regression; N5k TEST (primary held-out) median APE 11.3 vs 10.5 (+0.8 [-0.6, +2.4]), mean 42.3 vs 27.9 (+14.5 [+0.4, +36.7]); pure embedding is significantly worse (VLM top-1 -13.6 [-24.8, -2.8]); top-5 recall with VLM names 43.5 -> 43.5 | `results/food_matching/SEMANTIC.md`, `SEMANTIC_PREREG.md` |
| Name hedging (zero-shot: kcal/100 g and mass hedged over 8 joint samples + 3 per-view answers + stored top-1 instead of the top-1 name; arms H1 weighted median, H2 geomean, H3 mode entry, H4 median within 2x; PRE-REGISTERED, TUNE pick H4, TEST once): NOT ADOPTED, no code path changed. TEST VLM-name (MF3D, reused held-out) H4 vs top-1: e2e kcal APE median 26.5 vs 26.5 (+0.0 [-3.4, +2.4]), mean 37.9 vs 37.9 (+0.0 [-1.1, +1.1]); kcal/100 g median 12.4 -> 10.5, density APE median 15.3 -> 15.6 (all n.s.); the stored name is already the modal candidate for 91 % of objects; oracle-entry hit 49.7 -> 48.3; needs about 8x naming calls | `results/food_matching/HEDGE.md`, `HEDGE_PREREG.md` |
| Learned density / mass estimator vs the L1 table (PRE-REGISTERED, `PREREG.md` committed before any fit; MF3D 290 objects / 101 categories, ridge + gradient boosting with nested category-grouped CV, features = table density, kind, name words, pipeline shape, VLM density guess; oracle / VLM / F1-typed names): NULL, NOT ADOPTED, no switch added. Primary endpoint (mass at the pipeline volume, VLM names, ridge) median APE 19.9 table -> 23.4 learned, +3.5 [-0.7, +7.7]; GBM -0.3 [-5.5, +4.3]; density oracle names 14.2 -> 15.8 (ridge) / 15.0 (GBM), VLM names 16.4 -> 19.9 / 18.6, all CIs contain 0; mean APE of mass falls 1-5 points (post-hoc, 3 of 12 CIs exclude 0), median does not. Median < 10 % NOT reachable: floor at perfect name and volume 14 % (peer-mean category entry 10.0 %), deployed item mass 19.6-21 %, kcal 27-29 %; dish totals (model-based composition on C1 / fresh volumes) 22-26 % mass, 27-35 % kcal, learned density changes them by about 1 point (n.s.), and only perfect density plus the learned volume correction reaches 10.0 % mass / 10.2 % kcal | `results/mass_model/RESULTS.md`, `PREREG.md` |
| Zero-shot density improvements vs the L1 table (PRE-REGISTERED, `ZEROSHOT_PREREG.md` committed before any fit; MF3D TUNE 146 / TEST 155 category split, fitted arms out of fold on TUNE, TEST once; oracle and VLM names; D = density APE at measured volume, M = mass APE at the stored carved volume; median / mean / p90): Z2 packing-conditioned density for pieces / piles (fill ratio = hull fullness, gated by kind), Z3 multi-source table (USDA FNDDS volume-measure portion weights, 4,133 codes, + AUSNUT 2023 density, 3,609 rows, + FAO rows; matched only by the L1 exact-head rule; changes 68 / 101 MF3D oracle names and 337 / 551 N5k ingredients), Z4 offline global / per-kind scale: NULL, NOTHING ADOPTED, defaults unchanged. No arm beat L1 on TUNE out of fold (so no combinations, no decision arm). TEST (VLM names, M): L1 19.9 / 31.4 / 67.6; Z3f -0.5 [-3.5, +4.3] median, Z4g +0.5 [-1.5, +1.0], Z4k mean +6.4 [+2.1, +11.6] (worse), Z2 fitted to the identity; Z3 was significantly worse on TUNE oracle names (D median +6.0 [+0.7, +11.6]); only Z2 on the oracle-name M mean improved on TEST (-2.6 [-5.0, -0.6]) and TUNE does not support it. Parser bug (substring `ice` excluded diced / sliced) reported, corrected variant does not change the result. Opt-in matching levels L1z / L1dz / L1zf / L1zw (`SETTINGS["matching"]`) | `results/mass_model/ZEROSHOT.md`, `ZEROSHOT_PREREG.md` |
| SAM 3D on the real plated pipeline (`results/sam3d_plated/RESULTS.md`; 167 dev scenes, PRE-REGISTERED, TUNE 84 / TEST 83 scenes, strict per-item, ~3.3 GPU-h): NOT ADOPTED, NEGATIVE. S1 midterm method (3-view SAM 3D mesh extent-fitted, clipped at the table) TEST per-item median APE GT masks 27.3 -> 39.1 [+4.9, +18.6 worse], SAM masks 30.3 -> 41.7 [+5.4, +18.1 worse]; S2 SAM 3D allocation among touching items +3.6 [-1.1, +7.4] (GT) / +1.5 [-2.5, +5.7] (SAM), share error 9.0 -> 8.7 pp (no help); S3 features exported (`results/sam3d_plated/features/`), untested in the learned correction |
| Plated stack, v7h CONFIRMATORY TEST (sealed 120-scene synthetic set, novel meshes, ONE look; `results/v7/V7_RESULTS.md`; freeze 2bcbb5d3, code 8764833e, checkpoint 3c4b7ecd; oracle names, 0.77 GPU-h): per-item < 10 % claim NOT met. Per-item strict median APE A0 (C0 default) 25.7 [20.5, 32.4], A1 (C1) 30.7 [23.7, 35.2], A2 (C1 + learned correction) 28.0 [24.2, 31.8] vs predicted about 24; dish total 15.9 / 15.0 / 16.5 [13.1, 21.3] vs predicted 11-14. Paired: A2 - A1 -2.7 [-6.7, +2.9] per item, +1.5 [-2.5, +6.2] dish; A2 - A0 +2.3 [-4.4, +7.9] / +0.5 [-5.5, +6.4] (all n.s.). The dev gain of the correction did not replicate; v7h is spent. |
| GPT zero-shot split of touching-group volume (the pile-split study in RESEARCH_HISTORY.md (tag `archive/pre-cleanup-2026-12-01`); gpt-6.2-sol, 174 dev scenes, 139 groups, PRE-REGISTERED, TUNE 97 / TEST 77 scenes, oracle names, synthetic, 3 views, assumed cost $2.71, 437,862 in / 23,165 out tokens): NOT ADOPTED. TEST per-item strict median APE, GT masks: G0 24.6, G1 (GPT shares) 30.6 (+6.1 [+1.9, +11.6] worse), G2 (TUNE-frozen 0.4 blend) 24.4 (-0.2 [-3.2, +2.7]); C1 SAM masks: G0 32.0, G1 35.2 (+3.2 [-3.8, +9.4]), G2 27.1 (-4.9 [-9.5, -1.2], one look, GT arm does not reproduce); GT-share ceiling 19.7 / 19.4. Share error in groups 7.8 -> 5.7 pp (G1) but per-item APE does not follow; GPT proposed a question for 67 % of groups (mostly hidden-geometry). Rule needs both arms with CI excluding 0: fails |
| Plated stack ADOPTED for plated scans in the main path (`results/plated_volume/ADOPTED_STACK.md`; evidence v7h corrected strict: per item 39.5 -> 32.0, A2 - A1 -7.6 [-13.5, -1.2], dish totals tied; synthetic only, oracle names): `SETTINGS["plated_stack"]="auto"` routes scans with meta.json `scanMode` plated / meal through SAM 3 "single food item" + merge none + the frozen learned correction (sha256 3c4b7ecd verified); everything else, single-item scans included, is byte-identical to before. Fingerprint mismatch resolved without `--force`: 22 pool scenes replayed on HEAD, 2960 feature columns bit-identical except four wall-clock timing columns (which the checkpoint itself uses: corrected volumes move median 0.4 %, max 25 % with a 2x slower node). The capture app does not write `scanMode` yet. |
| Plated stack v2 (`results/plated_volume/ADOPTED_STACK.md`, update 2026-11-30): automatic gate (>= 2 distinct food items named after the naming stage, before segmentation; scanMode and flags override; sauce / garnish words not counted; decision in result.json `plated_gate`) and a timing-free retrain (4 wall-clock `s_rf_*` columns removed; same recipe, pool, split, R1). `stack_sam_v2.pkl` sha256 f190d385. Dev, SAM masks, per-item strict old -> new: TUNE OOF 25.4 -> 25.0, TEST (second look) 24.2 -> 25.2, pooled OOF 23.2 -> 23.2; dish 16.0 / 11.1 / 13.9 -> 17.1 / 12.3 / 14.4 (CIs overlap, adopted as within noise). Timings x2 / x0.1 / 0: new outputs identical, old up to 24 %. Post-hoc v7 second look (not confirmatory): strict A2 32.0 -> 31.8, group-sum 28.0 -> 27.7. |
| Agentic food step, zero-shot GPT (`results/agentic_food/RESULTS.md`; gpt-6.1-terra picked on TUNE from gpt-6.2-sol / gpt-6.1-terra x 2 prompts, two calls per item: name from crops, then chart pick from L1 candidates of its name + the VLM names; kind rules and density chart stay in our code; PRE-REGISTERED, TUNE 139 / TEST 151 once, reused held-out): NOT ADOPTED. TEST: name accuracy 66.2 -> 76.2 (+9.9 [+3.3, +17.8]), FNDDS top-1 29.9 -> 35.1 (+6.1 [+0.7, +12.8]), kcal/100 g APE median 10.5 -> 5.1 (-5.4 [-11.8, -0.8]); end-to-end mass median 19.6 -> 21.7 (+2.2 [-2.3, +11.5]) and kcal median 27.1 -> 31.7 (+4.6 [-5.6, +14.2]) not better (with the model kind overrides honored mass is significantly worse, +5.7 [+1.0, +21.3]); 37 density adjustments: 17 closer, 19 further. About $0.022 per item batch at assumed prices, $13 total. Contamination of MF3D not controlled. |
| GPT as the naming stage, zero-shot (`results/gpt_naming/RESULTS.md`; PRE-REGISTERED, TUNE pick gpt-6.2-sol over gpt-6.1-terra, plated dev TEST 87 scenes once, existing Qwen judge): plated micro item recall (judge-yes) 0.179 -> 0.330 (+0.152 [+0.092, +0.208]), precision 0.241 -> 0.326 (+0.085 [+0.017, +0.151]), top name 0.287 -> 0.402 (+0.115 [0.000, +0.218]), abs count error 0.78 -> 0.41; exact-match to dev SAM prompts 14 -> 12 %. Naming only, no SAM or volume run. MF3D TEST, gpt-6.2-sol as a second model on a reused TEST (descriptive, not a selection): name acc 76.8 (P0 66.2, terra 76.2), end-to-end mass and kcal not better than P0 (overrides ignored mass +2.5 [-3.6, +13.3]). About $7 at assumed prices. Recommendation: opt-in backend only; pipeline unchanged. |
| Decoupled hybrid, P0 mass x GPT-pick kcal/g (`results/agentic_food/HYBRID.md`; pre-registered, post-hoc motivated by the TEST of the full arm, TEST reused; stored answers, no API; TUNE pick gpt-6.2-sol, guard T=0.5 = HY): TEST e2e kcal APE median 27.1 -> 26.5 (-0.7 [-8.4, +5.4]), mean 44.6 -> 37.2 (-7.3 [-18.2, +2.0]), p90 86.0 -> 69.5 (-16.5 [-39.9, -2.0]); kcal/100 g median -5.3 [-12.0, -0.0]; mass identical by construction. Oracle kcal/g ceiling: median 19.6 (= mass error), mean 33.9. NOT an adoption candidate (CIs include 0); needs a fresh split and the user's OpenAI-photo consent. |
| GPT calorie-density assist in the main path (`results/agentic_food/GPT_ASSIST.md`; `foodscan/gpt_assist.py`, `SETTINGS["gpt_assist"]`, model gpt-6.2-sol): kcal/g only from GPT's FNDDS pick, mass/density/kind untouched, L1 fallback on no consent / no key / error / "none" / invalid id; per-item `kcal_source`. Opt-in, off by default, pending user consent; not confirmed on a fresh split (evidence = the HYBRID.md TEST above, CIs on mean include 0). About $0.02 per item. |
| First real end-to-end plated calorie benchmark, Nutrition5k overhead RGB-D, single frame, zero-shot (`results/n5k_e2e/RESULTS.md`; PRE-REGISTERED, TEST = N5k depth_test_ids once, 506 dishes): B0 median dish kcal APE 46.9 % [41.5, 51.6], mean 75.2 %, mass MAE/mean 38.9 %; 14 % of dishes within 10 %, so 4.7x above the < 10 % goal. Oracle decomposition: true mass -> 20.8 %, true kcal/g -> 35.0 %, true names -> no gain (51.0 %); GPT names and GPT kcal/g (TEST-G, 249 dishes) no significant gain (B1-B0 -7.8 mean [-20.2, +2.8]; B2-B1 -0.3 [-5.5, +5.1]). Levers by size: mass from one view, kcal/g composition, naming last. Single overhead view, not the iPhone orbit; N5k cafeteria domain. |
| Dish-mass lever on the N5k plated benchmark (`results/n5k_e2e/MASS_RESULTS.md`; PRE-REGISTERED, TUNE 100 dishes only, CPU, stored SAM 3 output): union volume (M1), mask cleanup (M2, 18-config grid), container check (M4) and combinations (M3, M5) do NOT move dish kcal: TUNE median kcal APE M0 52.5, M1 53.3, M2* 50.9, M3* 54.1, M4 51.0, M5* 51.9 (pre-registered pick threshold 2 points not met, so no arm adopted and TEST not re-scored; B0 TEST 46.9 % stands). Overlap double counting cannot occur (stored maps are disjoint); V_union / sum of item volumes = 1.026, the union is larger. Non-zero-shot diagnostic: a global mass scale 0.93 fit on N5k would give 52.5 to 48.0, scatter (log-ratio SD 0.57) not bias is the error. The 26-point mass lever is volume/density, not segmentation bookkeeping. |
| Single-view dish-mass scatter on N5k: diagnosis + fix (`results/n5k_e2e/SCATTER.md`; PRE-REGISTERED, TUNE 100 dishes, CPU, stored SAM 3 output; **TEST NOT scored: Bouchet Duo session denied before the TEST seg maps were copied, no TEST number for the fix**). The scatter (log mass ratio SD 0.57) is the support surface under the food, not calibration (camera to ring plane 35.5 cm vs paper 35.9 cm, units and f=465 consistent, no sensor column correlates), not density (true-mix density oracle: SD 0.57 to 0.51, median APE 31.9 to 32.7), not masks (SAM covers 94 % of the above-plate region). The ring plane is not the plate floor (only 46 % of ring pixels within 3 mm of it; 12 mm median food thickness vs +-6 mm height error). S1 = floor interpolated through the same ring pixels, zero-shot, no new constant: TUNE mass median APE 31.9 to 21.0 (paired median CI [-18.7, -1.9]), robust SD of log ratio 0.42 to 0.34, median dish kcal APE 52.5 to 42.3 (paired median CI [-21.5, +6.3], not significant; mean 73.3 to 77.0, driven by one glossy juice cup; without it 68.7 to 59.9). Control with floor left flat: no gain; stable across ring widths 15/25/40. After S1 mass is about 21 %, kcal/g and composition floor about 31 % on TUNE; < 10 % needs both. |
| N5k kcal/g and composition lever (`results/n5k_e2e/KCAL.md`; PRE-REGISTERED, TUNE 100 dishes, CPU, TEST not touched): decomposition of the true-mass dish kcal error (30.6 % median at S1; oracle ladder, GT diagnostic): database floor alone 11.1 % (true names + true masses through our L1 lookup; 10.6 % with L3/L4; several lookup mistakes, e.g. chicken to "Chicken, meatless", corn on the cob to "Ham sandwich"), ingredients with no segment of their own about 6 points, mass allocation + unnamed fragments about 6, naming about 5 (B0 30.6, unnamed dropped 27.5, ON 25.7, ON at N5k kcal/g 17.8, O1 17.5, KA 11.1); only 78 % of true mass is in ingredients that get their own segment (dishes under 70 % covered: 42.8 %, over 90 %: 16.5 %). Zero-shot arms NOT ADOPTED: K1 unnamed fragments priced at the dish's kcal/g, oracle-mass median 30.6 to 29.4 (gain 1.2 < 2), end-to-end S1 median 42.3 to 39.7 and mean 77.0 to 68.8 (CIs include 0); K2 size weights no better than K1; K3 shrink to generic 1.4 kcal/g worse (34.1). S1 + best kcal arm about 40 % on TUNE, goal < 10 %: database (11 %) and single-view mass (21 %) each still exceed it. |
