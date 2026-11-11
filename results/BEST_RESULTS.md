# Volume estimation: best results so far and how we got them

Status as of 2026-11-11, branch `resume-precrash`. Metric is median absolute percentage error (APE) of item volume unless stated. "Legacy" is the pipeline as it stood at the 2026-11-10 crash (`--carve-legacy` reproduces it exactly).

Two pieces of work are still running and are not included below: making pose refinement + local support the default, and a learned full-volume model for the synthetic plated benchmark.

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
